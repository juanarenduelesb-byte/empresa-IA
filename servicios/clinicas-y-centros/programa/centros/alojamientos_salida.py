"""Alojamientos (A4, 15/12/2026): lo que pasa con cada salida. Limpieza (AL4 y AL15) y petición de reseña (AL5).

Ninguna norma leída pide nada de esto: es del producto. El patrón sale de los tres programas leídos en A0 (14/12/2026,
fuentes en `servicios/oficios/TERMINADO.md`): Lodgify («asignación de limpieza» al hacer check-out, con app), Net2rent
(«Extranet para limpieza») y GuestReady («gestión de tareas»).

**Limpieza con cada salida (AL4).** La crea la base (migración 0051) al dar de alta cada reserva, para el día de la
salida, entre por donde entre la reserva (a mano o al completar un bloqueo de Airbnb, Booking o Vrbo, A3). Si la
reserva cambia de fechas o de unidad, la limpieza pendiente se mueve con ella; si se anula, la pendiente se anula. Se
pueden pedir más a mano (a mitad de estancia, una avería...) con su encargo.

**Quién la hace (AL15).** Dirección o recepción la asignan a una persona (el rol «profesional», que en el perfil de
alojamientos se llama Limpieza). Limpieza ve las suyas y las que no son de nadie, y puede quedarse una libre; no ve
las de otra persona. Lo que ve, en el móvil, es **la unidad, no los viajeros**: nombre y dirección de la unidad,
cuándo sale la reserva que se va y cuándo llega la siguiente (y para cuántas personas preparar), la lista de
comprobación y sus fotos. Ni nombres, ni teléfonos, ni importes, ni notas de la reserva (pueden llevar datos
personales), ni la plataforma de origen.

**Cómo se hace.** Empezar (no antes del día de la salida), marcar cada punto de la lista, añadir fotos (JPEG, PNG o
WebP, comprobado por los primeros bytes y guardado con su huella, como `archivos.py`) y terminar. Con puntos sin
marcar no se termina sin decir por qué (queda escrito). Lo que se encuentre (algo roto, algo olvidado) va en
«incidencia» y lo ve el dueño. Lo hecho no cambia ni se borra (la base lo impide).

**Estado de cada unidad** (para «Hoy», AP1): «limpiando» si alguien está en ello; «sucia» si la salida ya pasó (o es
hoy y ya es la hora de salida) y la limpieza sigue pendiente, salvo que después se haya hecho otra (una que se olvidó
marcar no deja la unidad sucia para siempre); «ocupada» si hay una estancia en curso; «lista» si no.
Si está sucia y hoy llega alguien, lo dice. Un bloqueo de Airbnb, Booking o Vrbo **sin completar** cuenta como
alguien que viene (para «ocupada» y para la siguiente llegada que ve Limpieza, con `sin_completar`) y se avisa: sin
reserva no hay limpieza ni parte (repaso del 15/12/2026).

**Petición de reseña (AL5).** Se prepara, **no se envía**: el programa no manda nada a nadie. Quien esté en recepción
la manda a mano (WhatsApp o correo desde su teléfono) y la marca, o la descarta. Va en su propia tabla y no en
`aviso`, porque lo de `aviso` puede salir solo por correo (`correo.enviar_automaticos`). Reglas:
- Empieza apagada; para encenderla hace falta el enlace de la ficha del alojamiento (https).
- Del día siguiente a la salida hasta tres días después (por si un día no se abre el programa); una por reserva.
- Solo al titular que ha aceptado comunicaciones comerciales (como la reseña de `avisos.py`; que la petición de
  reseña es comercial es una hipótesis para el abogado, la misma de centros) y con teléfono o correo.
- Solo de reservas directas o de «otra» procedencia. Las de Airbnb, Booking y Vrbo no: la plataforma tiene su propia
  reseña y el contacto que da del huésped es para esa estancia. Esto es una **decisión de producto (hipótesis)**, no
  una norma de las plataformas: sus condiciones sobre contactar fuera de la plataforma **no se han leído**.
- Como mucho una cada 180 días a la misma persona (repite huésped, no repite petición).
"""

from __future__ import annotations

import base64
import binascii
import re
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from . import alojamientos as al
from . import archivos
from .errores import DatoNoValido, NoEncontrado

ESTADOS = {"pendiente": "Pendiente", "limpiando": "Limpiando", "hecha": "Hecha", "anulada": "Anulada"}
ESTADOS_UNIDAD = {"lista": "Lista", "ocupada": "Ocupada", "sucia": "Sucia", "limpiando": "Limpiando"}
ROLES_QUE_ASIGNAN = ("admin", "recepcion")
ROL_LIMPIEZA = "profesional"  # en el perfil de alojamientos se ve como «Limpieza»
MAX_PUNTOS = 40
DIAS_RESENA = 3  # del día siguiente a la salida hasta tres días después
CADA_RESENA_DIAS = 180  # como mucho una petición por persona cada tanto
ORIGENES_RESENA = ("directa", "otra")
TEXTO_RESENA = ("Hola, {nombre}. Gracias por alojaros en {alojamiento}. Si queréis contarnos qué tal la estancia en "
                "{unidad}, vuestra opinión nos ayuda mucho: {enlace}")
HUECOS_RESENA = ("nombre", "alojamiento", "unidad", "enlace")
_HUECO = re.compile(r"\{([^{}]*)\}")


def _momento(m: datetime | None) -> datetime:
    return (m or datetime.now()).replace(microsecond=0)


def _iso(m: datetime) -> str:
    return m.isoformat(timespec="seconds")


def _persona(conn: sqlite3.Connection, persona_id: int) -> sqlite3.Row:
    p = conn.execute("SELECT id, nombre, rol, activa FROM persona WHERE id = ?", (persona_id,)).fetchone()
    if not p:
        raise NoEncontrado(f"No existe la persona {persona_id}.")
    if not p["activa"]:
        raise DatoNoValido(f"{p['nombre']} está de baja en el equipo.")
    return p


def _fila(conn: sqlite3.Connection, limpieza_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM limpieza WHERE id = ?", (limpieza_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la limpieza {limpieza_id}.")
    return f


def _puede_tocar(conn: sqlite3.Connection, f: sqlite3.Row, persona_id: int) -> sqlite3.Row:
    """Dirección y recepción tocan cualquiera; Limpieza, las suyas y las que no son de nadie."""
    p = _persona(conn, persona_id)
    if p["rol"] == ROL_LIMPIEZA and f["persona_id"] not in (None, p["id"]):
        raise DatoNoValido("Esa limpieza la tiene otra persona.")
    return p


def _abierta(f: sqlite3.Row) -> None:
    if f["estado"] in ("hecha", "anulada"):
        raise DatoNoValido(f"Esa limpieza ya está {ESTADOS[f['estado']].lower()}: no cambia.")


# --- Lista de comprobación del alojamiento -------------------------------------------------------------------------


def plantilla(conn: sqlite3.Connection) -> list[str]:
    return [f["texto"] for f in conn.execute(
        "SELECT texto FROM limpieza_plantilla WHERE activo = 1 ORDER BY orden, id")]


def cambiar_plantilla(conn: sqlite3.Connection, textos: list[str], persona_id: int) -> None:
    """Pone la lista nueva. Las limpiezas ya creadas se quedan con la suya; las nuevas copian esta."""
    if _persona(conn, persona_id)["rol"] != "admin":
        raise DatoNoValido("La lista de la limpieza la cambia el dueño.")
    if not isinstance(textos, list) or not textos:
        raise DatoNoValido("La lista lleva al menos un punto.")
    if len(textos) > MAX_PUNTOS:
        raise DatoNoValido(f"La lista lleva como mucho {MAX_PUNTOS} puntos.")
    limpios = [al._texto(t, "cada punto de la lista", 120, obligatorio=True) for t in textos]
    if len({t.casefold() for t in limpios}) != len(limpios):
        raise DatoNoValido("Hay un punto repetido en la lista.")
    conn.execute("UPDATE limpieza_plantilla SET activo = 0 WHERE activo = 1")
    conn.executemany("INSERT INTO limpieza_plantilla (orden, texto) VALUES (?, ?)",
                     [(i, t) for i, t in enumerate(limpios, start=1)])


# --- Pedir, asignar, hacer ---------------------------------------------------------------------------------------


def pedir(conn: sqlite3.Connection, unidad_id: int, dia: str, encargo: str, persona_id: int,
          momento: datetime | None = None) -> int:
    """Una limpieza a mano (a mitad de estancia, una avería...). Las de cada salida las crea la base."""
    if _persona(conn, persona_id)["rol"] not in ROLES_QUE_ASIGNAN:
        raise DatoNoValido("Las limpiezas a mano las piden el dueño o recepción.")
    u = al.unidad(conn, unidad_id)
    if u["baja_fecha"]:
        raise DatoNoValido(f"La unidad «{u['nombre']}» está de baja.")
    m = _momento(momento)
    d = al._fecha(dia, "El día de la limpieza")
    if d < m.date():
        raise DatoNoValido("Una limpieza se pide para hoy o más adelante.")
    encargo = al._texto(encargo, "qué hay que hacer", 300, obligatorio=True)
    return conn.execute("INSERT INTO limpieza (unidad_id, dia, motivo, encargo, creado) VALUES (?, ?, 'a_mano', ?, ?)",
                        (unidad_id, d.isoformat(), encargo, _iso(m))).lastrowid


def asignar(conn: sqlite3.Connection, limpieza_id: int, a_quien: int | None, persona_id: int) -> None:
    """Dirección o recepción la dan a una persona (o la dejan sin nadie con `None`)."""
    if _persona(conn, persona_id)["rol"] not in ROLES_QUE_ASIGNAN:
        raise DatoNoValido("Las limpiezas las asignan el dueño o recepción.")
    f = _fila(conn, limpieza_id)
    _abierta(f)
    if f["estado"] == "limpiando" and a_quien != f["persona_id"]:
        raise DatoNoValido("Ya la está haciendo alguien: no se cambia de persona a mitad.")
    if a_quien is not None:
        _persona(conn, a_quien)
    conn.execute("UPDATE limpieza SET persona_id = ? WHERE id = ?", (a_quien, limpieza_id))


def quedarse(conn: sqlite3.Connection, limpieza_id: int, persona_id: int) -> None:
    """Limpieza se queda una que no es de nadie."""
    f = _fila(conn, limpieza_id)
    _abierta(f)
    _persona(conn, persona_id)
    if f["persona_id"] is not None and f["persona_id"] != persona_id:
        raise DatoNoValido("Esa limpieza ya la tiene otra persona.")
    conn.execute("UPDATE limpieza SET persona_id = ? WHERE id = ?", (persona_id, limpieza_id))


def empezar(conn: sqlite3.Connection, limpieza_id: int, persona_id: int, momento: datetime | None = None) -> None:
    m = _momento(momento)
    f = _fila(conn, limpieza_id)
    _abierta(f)
    p = _puede_tocar(conn, f, persona_id)
    if f["estado"] == "limpiando":
        raise DatoNoValido("Esa limpieza ya está empezada.")
    if date.fromisoformat(f["dia"]) > m.date():
        raise DatoNoValido(f"Esa limpieza es del {al.fecha_larga(date.fromisoformat(f['dia']))}: todavía no se"
                           " empieza.")
    conn.execute("UPDATE limpieza SET estado = 'limpiando', empezada = ?, persona_id = COALESCE(persona_id, ?)"
                 " WHERE id = ?", (_iso(m), p["id"], limpieza_id))


def marcar_punto(conn: sqlite3.Connection, limpieza_id: int, punto_id: int, hecho: bool, persona_id: int,
                 momento: datetime | None = None) -> None:
    f = _fila(conn, limpieza_id)
    _abierta(f)
    _puede_tocar(conn, f, persona_id)
    if f["estado"] != "limpiando":
        raise DatoNoValido("Empieza la limpieza antes de marcar la lista.")
    if not isinstance(hecho, bool):
        raise DatoNoValido("Cada punto está hecho o no.")
    punto = conn.execute("SELECT limpieza_id FROM limpieza_punto WHERE id = ?", (punto_id,)).fetchone()
    if not punto or punto["limpieza_id"] != limpieza_id:
        raise NoEncontrado("Ese punto no es de esta limpieza.")
    conn.execute("UPDATE limpieza_punto SET hecho = ?, persona_id = ?, momento = ? WHERE id = ?",
                 (int(hecho), persona_id if hecho else None, _iso(_momento(momento)) if hecho else None, punto_id))


def anadir_foto(conn: sqlite3.Connection, carpeta: Path, limpieza_id: int, contenido_base64: str, persona_id: int,
                nota: str | None = None, momento: datetime | None = None) -> int:
    f = _fila(conn, limpieza_id)
    _abierta(f)
    _puede_tocar(conn, f, persona_id)
    nota = al._texto(nota, "la nota de la foto", 300)
    try:
        datos = base64.b64decode(contenido_base64 or "", validate=True)
    except (binascii.Error, ValueError):
        raise DatoNoValido("La foto no llega bien (base64 no válido).") from None
    if not datos:
        raise DatoNoValido("La foto está vacía.")
    if len(datos) > archivos.MAX_BYTES:
        raise DatoNoValido(f"La foto pasa de {archivos.MAX_BYTES // (1024 * 1024)} MB.")
    mime = archivos.tipo_mime(datos)
    if mime is None or not mime.startswith("image/"):
        raise DatoNoValido("Solo se guardan fotos JPEG, PNG o WebP.")
    sha = archivos.escribir(carpeta, datos)
    return conn.execute("INSERT INTO limpieza_foto (limpieza_id, sha256, mime, tamano, nota, persona_id, momento)"
                        " VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (limpieza_id, sha, mime, len(datos), nota, persona_id, _iso(_momento(momento)))).lastrowid


def leer_foto(conn: sqlite3.Connection, carpeta: Path, foto_id: int, persona_id: int) -> tuple[dict, bytes]:
    foto = conn.execute("SELECT * FROM limpieza_foto WHERE id = ?", (foto_id,)).fetchone()
    if not foto:
        raise NoEncontrado(f"No existe la foto {foto_id}.")
    _puede_tocar(conn, _fila(conn, foto["limpieza_id"]), persona_id)
    return dict(foto), archivos.leer_huella(carpeta, foto["sha256"])


def terminar(conn: sqlite3.Connection, limpieza_id: int, persona_id: int, incidencia: str | None = None,
             sin_hacer_motivo: str | None = None, momento: datetime | None = None) -> None:
    """Hecha. Con puntos sin marcar, solo diciendo por qué. Lo encontrado (roto, olvidado) va en `incidencia`."""
    m = _momento(momento)
    f = _fila(conn, limpieza_id)
    _abierta(f)
    _puede_tocar(conn, f, persona_id)
    if f["estado"] != "limpiando":
        raise DatoNoValido("Empieza la limpieza antes de darla por hecha.")
    incidencia = al._texto(incidencia, "lo que has encontrado", 1000)
    sin_hacer_motivo = al._texto(sin_hacer_motivo, "por qué queda algo sin hacer", 300)
    sin_hacer = [p["texto"] for p in conn.execute(
        "SELECT texto FROM limpieza_punto WHERE limpieza_id = ? AND hecho = 0 ORDER BY orden", (limpieza_id,))]
    if sin_hacer and not sin_hacer_motivo:
        raise DatoNoValido(f"Falta por marcar: {', '.join(sin_hacer)}. Márcalo o di por qué se queda sin hacer.")
    if not sin_hacer:
        sin_hacer_motivo = None
    conn.execute("UPDATE limpieza SET estado = 'hecha', terminada = ?, hecha_por = ?, incidencia = ?,"
                 " sin_hacer_motivo = ? WHERE id = ?", (_iso(m), persona_id, incidencia, sin_hacer_motivo, limpieza_id))


def anular(conn: sqlite3.Connection, limpieza_id: int, motivo: str, persona_id: int) -> None:
    if _persona(conn, persona_id)["rol"] not in ROLES_QUE_ASIGNAN:
        raise DatoNoValido("Las limpiezas las anulan el dueño o recepción.")
    f = _fila(conn, limpieza_id)
    _abierta(f)
    if f["estado"] != "pendiente":
        raise DatoNoValido("Ya la está haciendo alguien: no se anula a mitad.")
    motivo = al._texto(motivo, "el motivo", 300, obligatorio=True)
    conn.execute("UPDATE limpieza SET estado = 'anulada', anulada_motivo = ? WHERE id = ?", (motivo, limpieza_id))


# --- Lo que se ve ------------------------------------------------------------------------------------------------


# Bloqueos de Airbnb, Booking o Vrbo que el dueño aún no ha completado (A3): son huéspedes que vienen aunque todavía no
# tengan reserva. Los marcados «no es un problema» no son huéspedes (el dueño dijo que no falta ninguna reserva).
_SIN_COMPLETAR = ("SELECT b.llegada, b.salida FROM bloqueo_externo b"
                  " JOIN calendario_externo c ON c.id = b.calendario_id WHERE c.unidad_id = ?"
                  " AND b.estado = 'activo' AND b.reserva_id IS NULL AND b.ignorado_motivo IS NULL")


def _siguiente(conn: sqlite3.Connection, unidad_id: int, desde: str) -> sqlite3.Row | None:
    """La próxima llegada a la unidad el día `desde` o después: una reserva confirmada o un bloqueo de plataforma sin
    completar (a la hora de llegada de la unidad y sin saber cuántos vienen; `sin_completar` lo dice)."""
    return conn.execute(
        "SELECT llegada, hora_llegada, viajeros, 0 AS sin_completar FROM reserva WHERE unidad_id = ?"
        " AND estado = 'confirmada' AND llegada >= ?"
        " UNION ALL SELECT x.llegada, u.hora_llegada, NULL, 1 FROM (" + _SIN_COMPLETAR + ") x"  # noqa: S608 (fijo)
        " JOIN unidad u ON u.id = ? WHERE x.llegada >= ?"
        " ORDER BY llegada, hora_llegada, sin_completar LIMIT 1",
        (unidad_id, desde, unidad_id, unidad_id, desde)).fetchone()


def _llegada(sig: sqlite3.Row | None, personas: bool) -> dict | None:
    """La siguiente llegada para la pantalla. Si es de un bloqueo sin completar lo dice (`sin_completar`), porque la
    hora es la de la unidad y no se sabe para cuántas personas preparar."""
    if sig is None:
        return None
    d = {"dia": sig["llegada"], "hora": sig["hora_llegada"]}
    if personas:
        d["personas"] = sig["viajeros"]
    if sig["sin_completar"]:
        d["sin_completar"] = True
    return d


def _presenta(conn: sqlite3.Connection, f: sqlite3.Row, para_limpieza: bool) -> dict:
    """Una limpieza para la pantalla. `para_limpieza`: lo que ve Limpieza en el móvil (la unidad, no los viajeros)."""
    u = conn.execute("SELECT nombre, direccion, localidad FROM unidad WHERE id = ?", (f["unidad_id"],)).fetchone()
    sale = (conn.execute("SELECT salida, hora_salida FROM reserva WHERE id = ?", (f["reserva_id"],)).fetchone()
            if f["reserva_id"] else None)
    sig = _siguiente(conn, f["unidad_id"], f["dia"])
    persona = (conn.execute("SELECT nombre FROM persona WHERE id = ?", (f["persona_id"],)).fetchone()
               if f["persona_id"] else None)
    puntos = [{"id": p["id"], "texto": p["texto"], "hecho": bool(p["hecho"])} for p in conn.execute(
        "SELECT id, texto, hecho FROM limpieza_punto WHERE limpieza_id = ? ORDER BY orden", (f["id"],))]
    fotos = [{"id": x["id"], "nota": x["nota"], "momento": x["momento"]} for x in conn.execute(
        "SELECT id, nota, momento FROM limpieza_foto WHERE limpieza_id = ? ORDER BY id", (f["id"],))]
    d = {"id": f["id"], "unidad_id": f["unidad_id"], "unidad": u["nombre"],
         "direccion": ", ".join(x for x in (u["direccion"], u["localidad"]) if x) or None,
         "dia": f["dia"], "motivo": f["motivo"], "encargo": f["encargo"], "estado": f["estado"],
         "estado_texto": ESTADOS[f["estado"]], "persona_id": f["persona_id"],
         "persona": persona["nombre"] if persona else None,
         "sale_a_las": sale["hora_salida"] if sale and sale["salida"] == f["dia"] else None,
         "siguiente_llegada": _llegada(sig, personas=True),
         "llega_hoy": bool(sig and sig["llegada"] == f["dia"]),
         "puntos": puntos, "hechos": sum(p["hecho"] for p in puntos), "fotos": fotos,
         "empezada": f["empezada"], "terminada": f["terminada"], "incidencia": f["incidencia"],
         "sin_hacer_motivo": f["sin_hacer_motivo"]}
    if not para_limpieza:
        r = (conn.execute("SELECT numero FROM reserva WHERE id = ?", (f["reserva_id"],)).fetchone()
             if f["reserva_id"] else None)
        d.update({"reserva_id": f["reserva_id"], "reserva": r["numero"] if r else None,
                  "anulada_motivo": f["anulada_motivo"]})
    return d


def ficha(conn: sqlite3.Connection, limpieza_id: int, persona_id: int) -> dict:
    f = _fila(conn, limpieza_id)
    p = _puede_tocar(conn, f, persona_id)
    return _presenta(conn, f, p["rol"] == ROL_LIMPIEZA)


def para_mi(conn: sqlite3.Connection, persona_id: int, hoy: date, dias: int = 2) -> list[dict]:
    """El móvil de Limpieza: las suyas y las libres, de hoy a `dias` días, y las atrasadas sin hacer."""
    p = _persona(conn, persona_id)
    if not 1 <= dias <= 14:
        raise DatoNoValido("La lista enseña de 1 a 14 días.")
    hasta = (hoy + timedelta(days=dias - 1)).isoformat()
    filas = conn.execute(
        "SELECT * FROM limpieza WHERE estado IN ('pendiente', 'limpiando') AND dia <= ?"
        " AND (persona_id IS NULL OR persona_id = ?) ORDER BY dia, id", (hasta, p["id"])).fetchall()
    return [_presenta(conn, f, para_limpieza=p["rol"] == ROL_LIMPIEZA) for f in filas]


def lista(conn: sqlite3.Connection, desde: date, hasta: date, persona_id: int) -> list[dict]:
    """Para el dueño o recepción: todas las de esos días (y las atrasadas sin hacer), con quién las lleva."""
    if _persona(conn, persona_id)["rol"] not in ROLES_QUE_ASIGNAN:
        raise DatoNoValido("La lista de todas las limpiezas es del dueño y de recepción.")
    if hasta < desde or (hasta - desde).days > 62:
        raise DatoNoValido("Elige de 1 a 62 días.")
    filas = conn.execute(
        "SELECT * FROM limpieza WHERE (dia BETWEEN ? AND ?) OR (dia < ? AND estado IN ('pendiente', 'limpiando'))"
        " ORDER BY dia, id", (desde.isoformat(), hasta.isoformat(), desde.isoformat())).fetchall()
    return [_presenta(conn, f, para_limpieza=False) for f in filas]


def estado_unidades(conn: sqlite3.Connection, ahora: datetime) -> list[dict]:
    """Cómo está cada unidad ahora: limpiando, sucia, ocupada o lista (para «Hoy», AP1)."""
    hoy = ahora.date().isoformat()
    hora = ahora.strftime("%H:%M")
    salida = []
    for u in al.unidades(conn):
        limpiando = conn.execute("SELECT id FROM limpieza WHERE unidad_id = ? AND estado = 'limpiando' LIMIT 1",
                                 (u["id"],)).fetchone()
        sucias = [f for f in conn.execute(
            "SELECT l.id, l.dia, r.hora_salida FROM limpieza l LEFT JOIN reserva r ON r.id = l.reserva_id"
            " WHERE l.unidad_id = ? AND l.estado = 'pendiente' AND l.dia <= ? AND NOT EXISTS (SELECT 1 FROM limpieza h"
            " WHERE h.unidad_id = l.unidad_id AND h.estado = 'hecha' AND h.dia > l.dia) ORDER BY l.dia", (u["id"], hoy))
            if f["dia"] < hoy or f["hora_salida"] is None or f["hora_salida"] <= hora]
        en_curso = conn.execute("SELECT 1 FROM reserva WHERE unidad_id = ? AND estado = 'confirmada' AND llegada <= ?"
                                " AND salida > ? LIMIT 1", (u["id"], hoy, hoy)).fetchone()
        sale_hoy = conn.execute("SELECT 1 FROM reserva WHERE unidad_id = ? AND estado = 'confirmada' AND salida = ?"
                                " AND hora_salida > ? LIMIT 1", (u["id"], hoy, hora)).fetchone()
        # Un huésped de plataforma sin completar: no tiene reserva, así que tampoco limpieza (la crea la reserva).
        sin_completar = conn.execute("SELECT x.llegada, x.salida FROM (" + _SIN_COMPLETAR + ") x"  # noqa: S608
                                     " WHERE x.llegada <= ? AND x.salida >= ? ORDER BY x.salida LIMIT 1",
                                     (u["id"], hoy, hoy)).fetchone()
        dentro = bool(sin_completar and (sin_completar["salida"] > hoy or u["hora_salida"] > hora))
        if limpiando:
            estado = "limpiando"
        elif sucias:
            estado = "sucia"
        elif en_curso or sale_hoy or dentro:
            estado = "ocupada"
        else:
            estado = "lista"
        sig = _siguiente(conn, u["id"], hoy)
        avisos = []
        if estado in ("sucia", "limpiando") and sig and sig["llegada"] == hoy:
            como = "se está limpiando" if limpiando else "está sin limpiar"
            avisos.append(f"Llega una reserva hoy a las {sig['hora_llegada']} y {como}.")
        if sin_completar:
            avisos.append(f"Hay un huésped de plataforma sin completar ({sin_completar['llegada']} a"
                          f" {sin_completar['salida']}): sin reserva no hay limpieza ni parte de viajeros."
                          " Complétalo en el calendario.")
        salida.append({"unidad_id": u["id"], "unidad": u["nombre"], "estado": estado,
                       "estado_texto": ESTADOS_UNIDAD[estado], "aviso": " ".join(avisos) or None,
                       "siguiente_llegada": _llegada(sig, personas=False)})
    return salida


# --- Petición de reseña (AL5): se prepara, no se envía -------------------------------------------------------


def config_resena(conn: sqlite3.Connection) -> dict:
    f = conn.execute("SELECT resena_activa, resena_enlace, resena_texto FROM alojamiento WHERE id = 1").fetchone()
    if f is None:
        return {"activa": False, "enlace": None, "texto": None, "texto_programa": TEXTO_RESENA,
                "huecos": list(HUECOS_RESENA)}
    return {"activa": bool(f["resena_activa"]), "enlace": f["resena_enlace"], "texto": f["resena_texto"],
            "texto_programa": TEXTO_RESENA, "huecos": list(HUECOS_RESENA)}


def cambiar_resena(conn: sqlite3.Connection, persona_id: int, activa: bool | None = None, enlace: str | None = None,
                   texto: str | None = None) -> None:
    """Enciende o apaga la petición de reseña, pone el enlace y, si quiere, su texto (`texto=""` vuelve al del
    programa; `None` lo deja). Con el texto, solo los huecos de `HUECOS_RESENA`."""
    if _persona(conn, persona_id)["rol"] != "admin":
        raise DatoNoValido("La petición de reseña la configura el dueño.")
    if conn.execute("SELECT 1 FROM alojamiento WHERE id = 1").fetchone() is None:
        raise DatoNoValido("Antes, da de alta los datos del alojamiento.")
    if enlace is not None:
        from .avisos import validar_enlace

        conn.execute("UPDATE alojamiento SET resena_enlace = ? WHERE id = 1", (validar_enlace(enlace),))
    if texto is not None:
        limpio = al._texto(texto, "el texto de la petición", 500)
        if limpio:
            raros = sorted(set(_HUECO.findall(limpio)) - set(HUECOS_RESENA))
            if raros:
                raise DatoNoValido(f"El texto usa huecos que no existen: {', '.join('{' + r + '}' for r in raros)}."
                                   f" Valen: {', '.join('{' + h + '}' for h in HUECOS_RESENA)}.")
        conn.execute("UPDATE alojamiento SET resena_texto = ? WHERE id = 1", (limpio,))
    if activa is not None:
        if not isinstance(activa, bool):
            raise DatoNoValido("La petición de reseña está encendida o apagada.")
        conn.execute("UPDATE alojamiento SET resena_activa = ? WHERE id = 1", (int(activa),))
    c = config_resena(conn)
    if c["activa"] and "{enlace}" in (c["texto"] or TEXTO_RESENA) and not c["enlace"]:
        raise DatoNoValido("Para pedir reseñas, pon antes el enlace de la ficha del alojamiento (https://...).")


def preparar_resenas(conn: sqlite3.Connection, hoy: date) -> list[int]:
    """Prepara las peticiones de reseña de las salidas de los últimos días. Preparar dos veces no duplica."""
    c = config_resena(conn)
    if not c["activa"]:
        return []
    datos = al.datos(conn) or {}
    nombre_alojamiento = (datos.get("denominacion") or datos.get("titular")
                          or conn.execute("SELECT nombre FROM centro").fetchone()["nombre"])
    desde = (hoy - timedelta(days=DIAS_RESENA)).isoformat()
    hace = (hoy - timedelta(days=CADA_RESENA_DIAS)).isoformat()
    nuevos = []
    for r in conn.execute(
            "SELECT r.id, r.salida, r.cliente_id, u.nombre AS unidad, cl.nombre, cl.telefono, cl.email FROM reserva r"
            " JOIN unidad u ON u.id = r.unidad_id JOIN cliente cl ON cl.id = r.cliente_id"
            f" WHERE r.estado = 'confirmada' AND r.origen IN ({', '.join('?' for _ in ORIGENES_RESENA)})"  # noqa: S608
            " AND r.salida >= ? AND r.salida < ? AND cl.acepta_comunicaciones = 1"
            " AND NOT EXISTS (SELECT 1 FROM resena_estancia e WHERE e.reserva_id = r.id) ORDER BY r.salida, r.id",
            (*ORIGENES_RESENA, desde, hoy.isoformat())).fetchall():
        if conn.execute("SELECT 1 FROM resena_estancia WHERE cliente_id = ? AND para_dia > ?",
                        (r["cliente_id"], hace)).fetchone():
            continue
        if r["telefono"]:
            canal, destino = "telefono", r["telefono"]
        elif r["email"]:
            canal, destino = "email", r["email"]
        else:
            continue
        texto = (c["texto"] or TEXTO_RESENA)
        for h, v in {"nombre": r["nombre"], "alojamiento": nombre_alojamiento, "unidad": r["unidad"],
                     "enlace": c["enlace"] or ""}.items():
            texto = texto.replace("{" + h + "}", v)
        nuevos.append(conn.execute(
            "INSERT INTO resena_estancia (reserva_id, cliente_id, para_dia, canal, destino, texto, generado_en)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (r["id"], r["cliente_id"], hoy.isoformat(), canal, destino, texto, _iso(_momento(None)))).lastrowid)
    return nuevos


def resenas(conn: sqlite3.Connection, estado: str | None = "preparada") -> list[dict]:
    sql = ("SELECT e.*, r.numero AS reserva, cl.nombre || COALESCE(' ' || cl.apellidos, '') AS titular"
           " FROM resena_estancia e JOIN reserva r ON r.id = e.reserva_id JOIN cliente cl ON cl.id = e.cliente_id")
    args: tuple = ()
    if estado is not None:
        sql += " WHERE e.estado = ?"
        args = (estado,)
    return [dict(f) for f in conn.execute(sql + " ORDER BY e.para_dia DESC, e.id", args)]


def marcar_resena(conn: sqlite3.Connection, resena_id: int, estado: str, persona_id: int,
                  momento: datetime | None = None) -> None:
    """Recepción la ha mandado a mano (`hecha_a_mano`) o no la manda (`descartada`). No se deshace."""
    if estado not in ("hecha_a_mano", "descartada"):
        raise DatoNoValido("La petición se marca como mandada a mano o descartada.")
    if _persona(conn, persona_id)["rol"] not in ROLES_QUE_ASIGNAN:
        raise DatoNoValido("Las peticiones de reseña las manda el dueño o recepción.")
    f = conn.execute("SELECT estado FROM resena_estancia WHERE id = ?", (resena_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la petición de reseña {resena_id}.")
    if f["estado"] != "preparada":
        raise DatoNoValido("Esa petición ya se mandó o se descartó.")
    conn.execute("UPDATE resena_estancia SET estado = ?, persona_id = ?, marcado_en = ? WHERE id = ?",
                 (estado, persona_id, _iso(_momento(momento)), resena_id))
