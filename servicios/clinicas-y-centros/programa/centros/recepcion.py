"""Taller (T3, TA2 y TA11): recepción del coche en la tablet, con inspección, fotos, kilómetros, combustible y firma.

**Abrir la recepción** es abrir la orden de reparación del coche (número `OR-año-0001`, estado «En recepción»):
kilómetros del cuadro, nivel de combustible (o de batería) en cuartos, motivo de la visita y, si se sabe, la
entrega prevista. Los kilómetros quedan también en la ficha del vehículo (origen «Recepción de la orden»). Un coche
con una orden abierta no se recibe otra vez, ni uno dado de baja.

**Inspección.** Al abrir, se copian los puntos activos de la plantilla del taller (Gestión › Inspección): cambiar
la plantilla después no cambia las recepciones hechas. Cada punto se marca «bien», «vigilar» o «cambiar», con una
nota si hace falta; los que no se marcan salen en el documento como «sin revisar». Un punto en «cambiar» pasa al
presupuesto con un toque (`al_presupuesto`): un trabajo propuesto con el servicio elegido o con su precio.

**Fotos** de los daños que ya trae (o de un punto de la inspección), guardadas por su huella SHA-256 como las de
la ficha (`archivos.escribir`). Hasta firmar se pueden quitar; firmada, no.

**Firma.** El cliente firma con el dedo el documento de la recepción: taller, cliente, vehículo, kilómetros,
combustible, motivo, lo que deja en el coche, observaciones, la inspección y la huella de cada foto. Se guarda el
texto exacto, su huella, la firma PNG y su huella (`consentimientos.leer_firma` y `huella`). Si el cliente no está
(lo trae la grúa, lo deja fuera de horas), se apunta por qué no firma y sale en el documento. Firmada, la recepción
no cambia ni se borra (lo protege la base, migración 0034) y `verificar` recalcula todas las huellas, también las
de las fotos en el disco.

Este documento dice cómo entra el coche; **no es el presupuesto ni el resguardo de depósito** del RD 1457/1986
(llegan con T4). No se ha leído la norma de ninguna comunidad autónoma.
"""

from __future__ import annotations

import base64
import binascii
import sqlite3
from datetime import date, datetime
from pathlib import Path

from . import archivos, vehiculos, visto
from .consentimientos import AVISO_BORRADOR, huella, leer_firma
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

RESULTADOS = {"bien": "Bien", "vigilar": "Vigilar", "cambiar": "Cambiar"}
COMBUSTIBLE = {0: "En reserva", 1: "1/4", 2: "1/2", 3: "3/4", 4: "Lleno"}
MAX_FOTOS = 40
MAX_PUNTOS = 120


def _texto(valor, nombre: str, maximo: int, minimo: int = 1) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    valor = (valor or "").strip()
    if not valor:
        return None
    if len(valor) < minimo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} necesita al menos {minimo} caracteres.")
    if len(valor) > maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} tiene como mucho {maximo} caracteres.")
    return valor


def _cuando(momento: datetime | None) -> datetime:
    return momento or datetime.now()


def _dia(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def _km_texto(n: int) -> str:
    return f"{n:,}".replace(",", ".") + " km"


# --- Plantilla de inspección del taller ---------------------------------------------------------------------------

def asegurar_plantilla(conn: sqlite3.Connection, perfil, momento: datetime | None = None) -> None:
    """La primera vez, copia los puntos de ejemplo del perfil (cada taller los cambia después)."""
    if conn.execute("SELECT 1 FROM inspeccion_punto LIMIT 1").fetchone() or not perfil.inspeccion:
        return
    cuando = _cuando(momento).isoformat(timespec="seconds")
    conn.executemany("INSERT INTO inspeccion_punto (grupo, nombre, orden, ejemplo, creado) VALUES (?, ?, ?, 1, ?)",
                     [(p.grupo, p.nombre, (i + 1) * 10, cuando) for i, p in enumerate(perfil.inspeccion)])


def puntos(conn: sqlite3.Connection, todos: bool = False) -> list[dict]:
    """Puntos de la plantilla en su orden (los retirados, solo con `todos`)."""
    return [dict(f) for f in conn.execute(
        "SELECT id, grupo, nombre, orden, activo, ejemplo FROM inspeccion_punto"
        + ("" if todos else " WHERE activo = 1") + " ORDER BY orden, id")]


def nuevo_punto(conn: sqlite3.Connection, grupo: str, nombre: str, momento: datetime | None = None) -> int:
    grupo = _texto(" ".join((grupo or "").split()), "el grupo", 40)
    nombre = _texto(" ".join((nombre or "").split()), "el nombre del punto", 80)
    if not grupo or not nombre:
        raise DatoNoValido("Escribe el grupo (por ejemplo, «Frenos») y el nombre del punto.")
    if conn.execute("SELECT 1 FROM inspeccion_punto WHERE grupo = ? AND nombre = ?", (grupo, nombre)).fetchone():
        raise DatoNoValido(f"La plantilla ya tiene «{nombre}» en «{grupo}». Si está retirado, vuelve a usarlo.")
    if conn.execute("SELECT COUNT(*) FROM inspeccion_punto WHERE activo = 1").fetchone()[0] >= MAX_PUNTOS:
        raise DatoNoValido(f"La plantilla tiene como mucho {MAX_PUNTOS} puntos activos.")
    # Va al final de su grupo (o al final de todo si el grupo es nuevo).
    ultimo = conn.execute("SELECT MAX(orden) FROM inspeccion_punto WHERE grupo = ?", (grupo,)).fetchone()[0]
    if ultimo is None:
        ultimo = conn.execute("SELECT IFNULL(MAX(orden), 0) FROM inspeccion_punto").fetchone()[0] + 10
    else:
        ultimo += 1
        conn.execute("UPDATE inspeccion_punto SET orden = orden + 1 WHERE orden >= ? AND grupo != ?", (ultimo, grupo))
    return conn.execute("INSERT INTO inspeccion_punto (grupo, nombre, orden, creado) VALUES (?, ?, ?, ?)",
                        (grupo, nombre, ultimo, _cuando(momento).isoformat(timespec="seconds"))).lastrowid


def cambiar_punto(conn: sqlite3.Connection, punto_id: int, nombre: str | None = None,
                  activo: bool | None = None) -> None:
    """Cambia el nombre (deja de ser ejemplo) o lo retira o vuelve a usar. Las recepciones hechas no cambian."""
    f = conn.execute("SELECT * FROM inspeccion_punto WHERE id = ?", (punto_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el punto {punto_id}.")
    if nombre is not None:
        nombre = _texto(" ".join(nombre.split()), "el nombre del punto", 80)
        if not nombre:
            raise DatoNoValido("Escribe el nombre del punto.")
        if nombre != f["nombre"]:
            if conn.execute("SELECT 1 FROM inspeccion_punto WHERE grupo = ? AND nombre = ? AND id != ?",
                            (f["grupo"], nombre, punto_id)).fetchone():
                raise DatoNoValido(f"La plantilla ya tiene «{nombre}» en «{f['grupo']}».")
            conn.execute("UPDATE inspeccion_punto SET nombre = ?, ejemplo = 0 WHERE id = ?", (nombre, punto_id))
    if activo is not None:
        if not activo and f["activo"] and conn.execute(
                "SELECT COUNT(*) FROM inspeccion_punto WHERE activo = 1").fetchone()[0] <= 1:
            raise DatoNoValido("La plantilla se queda con un punto como mínimo.")
        conn.execute("UPDATE inspeccion_punto SET activo = ? WHERE id = ?", (int(activo), punto_id))


# --- Orden y recepción --------------------------------------------------------------------------------------------

def _orden(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM orden WHERE id = ?", (orden_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la orden {orden_id}.")
    return f


def _recepcion(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row:
    _orden(conn, orden_id)
    f = conn.execute("SELECT * FROM recepcion WHERE orden_id = ?", (orden_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"La orden {orden_id} no tiene recepción.")
    return f


def _abierta(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row:
    """La recepción, si todavía no está firmada (si no, error claro)."""
    r = _recepcion(conn, orden_id)
    if r["firmado_en"]:
        raise DatoNoValido("La recepción ya está firmada: no cambia. Lo nuevo se apunta en la orden.")
    o = _orden(conn, orden_id)
    if o["estado"] in vehiculos.ORDEN_CERRADA:  # entregado el coche, ya no hay entrada que apuntar ni que firmar
        raise DatoNoValido(f"La orden {o['numero']} está {vehiculos.ESTADOS_ORDEN[o['estado']].lower()}: la recepción"
                           " ya no cambia.")
    return r


def _aceptado(conn: sqlite3.Connection, orden_id: int) -> bool:
    return conn.execute("SELECT 1 FROM orden_presupuesto WHERE orden_id = ? AND estado = 'aceptado'",
                        (orden_id,)).fetchone() is not None


def _combustible(valor) -> int | None:
    if valor in (None, ""):
        return None
    if isinstance(valor, bool) or valor not in COMBUSTIBLE:
        raise DatoNoValido("El nivel de combustible va en cuartos: 0 (reserva), 1, 2, 3 o 4 (lleno).")
    return int(valor)


def _entrega(valor, entrada: date) -> str | None:
    if not valor:
        return None
    try:
        d = datetime.fromisoformat(valor) if "T" in str(valor) else datetime.fromisoformat(f"{valor}T00:00")
    except (TypeError, ValueError):
        raise DatoNoValido("La fecha de entrega prevista no es válida.") from None
    if d.date() < entrada:
        raise DatoNoValido("La entrega prevista no puede ser antes de la entrada.")
    return d.isoformat(timespec="minutes") if "T" in str(valor) else d.date().isoformat()


def _numero(conn: sqlite3.Connection, anio: int) -> str:
    ultimo = conn.execute("SELECT MAX(CAST(substr(numero, 9) AS INTEGER)) FROM orden WHERE numero GLOB ?",
                          (f"OR-{anio}-*",)).fetchone()[0] or 0
    return f"OR-{anio}-{ultimo + 1:04d}"


def abrir(conn: sqlite3.Connection, vehiculo_id: int, persona_id: int, perfil, km, combustible=None,
          motivo: str | None = None, entrega_prevista: str | None = None, nota_km: str | None = None,
          cita_id: int | None = None, momento: datetime | None = None) -> int:
    """Abre la orden del coche con su recepción (sin firmar) y copia la plantilla de inspección."""
    momento = _cuando(momento)
    v = conn.execute("SELECT * FROM vehiculo WHERE id = ?", (vehiculo_id,)).fetchone()
    if not v:
        raise NoEncontrado(f"No existe el vehículo {vehiculo_id}.")
    if v["baja"]:
        raise DatoNoValido(f"{vehiculos.describe(v)} está dado de baja: vuelve a darlo de alta antes de recibirlo.")
    abierta = conn.execute("SELECT numero FROM orden WHERE vehiculo_id = ? AND estado NOT IN (?, ?) ORDER BY id"
                           " LIMIT 1", (vehiculo_id, *vehiculos.ORDEN_CERRADA)).fetchone()
    if abierta:
        raise DatoNoValido(f"Este coche ya está en el taller con la orden {abierta['numero']}: ábrela en vez de"
                           " recibirlo otra vez.")
    if km in (None, ""):
        raise DatoNoValido("Apunta los kilómetros del cuadro.")
    nivel = _combustible(combustible)
    motivo = _texto(motivo, "el motivo de la visita", 1000)
    if not motivo:
        raise DatoNoValido("Escribe a qué viene el coche (lo que cuenta el cliente).")
    entrega = _entrega(entrega_prevista, momento.date())
    if cita_id is not None:
        cita = conn.execute("SELECT cliente_id FROM cita WHERE id = ?", (cita_id,)).fetchone()
        if not cita:
            raise NoEncontrado(f"No existe la cita {cita_id}.")
        if cita["cliente_id"] != v["cliente_id"]:
            raise DatoNoValido("La cita es de otro cliente.")
    with transaccion(conn):  # si los kilómetros no valen, no queda la orden a medias
        return _abrir(conn, v, persona_id, perfil, km, nivel, motivo, entrega, nota_km, cita_id, momento)


def _abrir(conn, v, persona_id, perfil, km, nivel, motivo, entrega, nota_km, cita_id, momento) -> int:
    vehiculo_id = v["id"]
    asegurar_plantilla(conn, perfil, momento)
    cuando = momento.isoformat(timespec="seconds")
    oid = conn.execute(
        "INSERT INTO orden (numero, vehiculo_id, cliente_id, cita_id, combustible_cuartos, motivo, entrada,"
        " entrega_prevista, persona_id, creado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (_numero(conn, momento.year), vehiculo_id, v["cliente_id"], cita_id, nivel, motivo, cuando, entrega,
         persona_id, cuando)).lastrowid
    lectura = vehiculos.apuntar_km(conn, vehiculo_id, persona_id, km, nota=nota_km, origen="orden", orden_id=oid,
                                   momento=momento)
    n = conn.execute("SELECT km FROM vehiculo_km WHERE id = ?", (lectura,)).fetchone()[0]
    conn.execute("UPDATE orden SET km_entrada = ? WHERE id = ?", (n, oid))
    conn.execute("INSERT INTO recepcion (orden_id, persona_id, creado) VALUES (?, ?, ?)", (oid, persona_id, cuando))
    conn.executemany("INSERT INTO recepcion_punto (orden_id, punto_id, grupo, nombre, orden) VALUES (?, ?, ?, ?, ?)",
                     [(oid, p["id"], p["grupo"], p["nombre"], p["orden"]) for p in puntos(conn)])
    return oid


def cambiar(conn: sqlite3.Connection, orden_id: int, persona_id: int, datos: dict,
            momento: datetime | None = None) -> None:
    """Antes de firmar: kilómetros (se corrige la lectura de la entrada), combustible, motivo, entrega prevista,
    lo que deja en el coche y observaciones. Todo o nada."""
    with transaccion(conn):
        _cambiar(conn, orden_id, persona_id, datos, _cuando(momento))


def _cambiar(conn: sqlite3.Connection, orden_id: int, persona_id: int, datos: dict, momento: datetime) -> None:
    _abierta(conn, orden_id)
    o = _orden(conn, orden_id)
    cambios_orden: dict = {}
    if "km" in datos and _aceptado(conn, orden_id):
        if datos["km"] != o["km_entrada"]:
            raise DatoNoValido("El cliente ya aceptó el presupuesto, que lleva los kilómetros (RD 1457/1986, art."
                               " 14.2): no se cambian desde la recepción.")
        datos = {k: v for k, v in datos.items() if k not in ("km", "nota_km")}
    if "km" in datos:
        lectura = conn.execute(
            "SELECT k.id FROM vehiculo_km k WHERE k.orden_id = ? AND NOT EXISTS"
            " (SELECT 1 FROM vehiculo_km c WHERE c.corrige_id = k.id) ORDER BY k.id DESC LIMIT 1",
            (orden_id,)).fetchone()
        nuevo = vehiculos.apuntar_km(conn, o["vehiculo_id"], persona_id, datos["km"], corrige_id=lectura["id"],
                                     nota=datos.get("nota_km") or "Corregido en la recepción", origen="orden",
                                     orden_id=orden_id, momento=momento)
        cambios_orden["km_entrada"] = conn.execute("SELECT km FROM vehiculo_km WHERE id = ?", (nuevo,)).fetchone()[0]
    if "combustible" in datos:
        cambios_orden["combustible_cuartos"] = _combustible(datos["combustible"])
    if "motivo" in datos:
        cambios_orden["motivo"] = _texto(datos["motivo"], "el motivo de la visita", 1000)
        if not cambios_orden["motivo"]:
            raise DatoNoValido("Escribe a qué viene el coche (lo que cuenta el cliente).")
    if "entrega_prevista" in datos:
        entrega = _entrega(datos["entrega_prevista"], date.fromisoformat(o["entrada"][:10]))
        if entrega != o["entrega_prevista"] and _aceptado(conn, orden_id):
            raise DatoNoValido("La fecha de entrega es la del presupuesto aceptado, que ha firmado el cliente "
                               "(RD 1457/1986, art. 14.2.f): no se cambia desde la recepción.")
        cambios_orden["entrega_prevista"] = entrega
    if cambios_orden:
        conn.execute("UPDATE orden SET " + ", ".join(f"{k} = ?" for k in cambios_orden) + " WHERE id = ?",
                     (*cambios_orden.values(), orden_id))
    cambios: dict = {}
    if "objetos" in datos:
        cambios["objetos"] = _texto(datos["objetos"], "lo que deja en el coche", 500)
    if "observaciones" in datos:
        cambios["observaciones"] = _texto(datos["observaciones"], "las observaciones", 2000)
    if cambios:
        conn.execute("UPDATE recepcion SET " + ", ".join(f"{k} = ?" for k in cambios) + " WHERE orden_id = ?",
                     (*cambios.values(), orden_id))


def marcar(conn: sqlite3.Connection, orden_id: int, recepcion_punto_id: int, resultado: str | None,
           persona_id: int, nota: str | None = None, momento: datetime | None = None) -> None:
    """Marca un punto de la inspección («bien», «vigilar», «cambiar» o vacío para desmarcarlo)."""
    _abierta(conn, orden_id)
    f = conn.execute("SELECT orden_id FROM recepcion_punto WHERE id = ?", (recepcion_punto_id,)).fetchone()
    if not f or f["orden_id"] != orden_id:
        raise NoEncontrado("Ese punto no es de esta recepción.")
    if resultado not in (None, "", *RESULTADOS):
        raise DatoNoValido("Cada punto es «bien», «vigilar» o «cambiar».")
    nota = _texto(nota, "la nota", 300)
    conn.execute("UPDATE recepcion_punto SET resultado = ?, nota = ?, persona_id = ?, momento = ? WHERE id = ?",
                 (resultado or None, nota, persona_id, _cuando(momento).isoformat(timespec="seconds"),
                  recepcion_punto_id))


def foto(conn: sqlite3.Connection, carpeta: Path, orden_id: int, contenido_base64: str, persona_id: int,
         zona: str | None = None, nota: str | None = None, recepcion_punto_id: int | None = None,
         momento: datetime | None = None) -> int:
    """Foto de la recepción (un daño que ya trae o un punto de la inspección): solo JPEG, PNG o WebP."""
    _abierta(conn, orden_id)
    return guardar_foto(conn, carpeta, orden_id, contenido_base64, persona_id, "recepcion", zona, nota,
                        recepcion_punto_id, momento)


def guardar_foto(conn: sqlite3.Connection, carpeta: Path, orden_id: int, contenido_base64: str, persona_id: int,
                 fase: str, zona: str | None = None, nota: str | None = None, recepcion_punto_id: int | None = None,
                 momento: datetime | None = None) -> int:
    """Guarda una foto de la orden por su huella (la de la recepción o, desde T6, la del trabajo en el taller)."""
    zona = _texto(zona, "la zona", 60)
    nota = _texto(nota, "la nota", 300)
    if recepcion_punto_id is not None:
        f = conn.execute("SELECT orden_id FROM recepcion_punto WHERE id = ?", (recepcion_punto_id,)).fetchone()
        if not f or f["orden_id"] != orden_id:
            raise NoEncontrado("Ese punto no es de esta recepción.")
    if conn.execute("SELECT COUNT(*) FROM orden_foto WHERE orden_id = ?", (orden_id,)).fetchone()[0] >= MAX_FOTOS:
        raise DatoNoValido(f"Una orden lleva como mucho {MAX_FOTOS} fotos.")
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
    return conn.execute(
        "INSERT INTO orden_foto (orden_id, fase, recepcion_punto_id, zona, nota, sha256, mime, tamano, persona_id,"
        " momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (orden_id, fase, recepcion_punto_id, zona, nota, sha, mime, len(datos), persona_id,
         _cuando(momento).isoformat(timespec="seconds"))).lastrowid


def quitar_foto(conn: sqlite3.Connection, orden_id: int, foto_id: int) -> None:
    """Quita una foto de la recepción antes de firmar (el archivo se queda en la carpeta por si otra lo usa)."""
    _abierta(conn, orden_id)
    f = conn.execute("SELECT orden_id, fase FROM orden_foto WHERE id = ?", (foto_id,)).fetchone()
    if not f or f["orden_id"] != orden_id:
        raise NoEncontrado("Esa foto no es de esta orden.")
    if f["fase"] != "recepcion":
        raise DatoNoValido("Las fotos del trabajo en el taller no se quitan: se quedan en la orden.")
    conn.execute("DELETE FROM orden_foto WHERE id = ?", (foto_id,))


def leer_foto(conn: sqlite3.Connection, carpeta: Path, orden_id: int, foto_id: int) -> tuple[dict, bytes]:
    f = conn.execute("SELECT * FROM orden_foto WHERE id = ?", (foto_id,)).fetchone()
    if not f or f["orden_id"] != orden_id:
        raise NoEncontrado("Esa foto no es de esta orden.")
    return dict(f), archivos.leer_huella(carpeta, f["sha256"])


def anular(conn: sqlite3.Connection, orden_id: int, persona_id: int, nota: str,
           momento: datetime | None = None) -> None:
    """Anula una orden abierta por error mientras está en recepción (los demás pasos de estado llegan con T5)."""
    o = _orden(conn, orden_id)
    if o["estado"] != "recepcion":
        raise DatoNoValido("Solo se anula aquí una orden que sigue en recepción.")
    nota = _texto(nota, "el motivo de la anulación", 300, minimo=5)
    if not nota:
        raise DatoNoValido("Escribe por qué se anula.")
    if conn.execute("SELECT 1 FROM orden_resguardo WHERE orden_id = ?", (orden_id,)).fetchone():
        # El cliente tiene un resguardo firmado: que se lleve el coche tiene que quedar apuntado (art. 14.7.2).
        raise DatoNoValido("Esta orden tiene un resguardo de depósito: no se anula. Si el cliente se lleva el coche,"
                           " apunta la entrega.")
    conn.execute("INSERT INTO orden_estado (orden_id, desde, hasta, persona_id, momento, nota)"
                 " VALUES (?, 'recepcion', 'anulada', ?, ?, ?)",
                 (orden_id, persona_id, _cuando(momento).isoformat(timespec="seconds"), nota))
    conn.execute("UPDATE orden SET estado = 'anulada' WHERE id = ?", (orden_id,))


# --- Del punto en «cambiar» al presupuesto ------------------------------------------------------------------------

def al_presupuesto(conn: sqlite3.Connection, orden_id: int, recepcion_punto_id: int, persona_id: int,
                   servicio_id: int | None = None, descripcion: str | None = None,
                   mano_obra_decimas: int | None = None, precio_cent: int | None = None,
                   momento: datetime | None = None) -> int:
    """Un toque: el punto en «cambiar» pasa al presupuesto como trabajo propuesto, con un servicio del taller (sus
    horas y su precio) o con su descripción y su precio (si solo se dan las horas, por el precio por hora)."""
    o = _orden(conn, orden_id)
    if o["estado"] in vehiculos.ORDEN_CERRADA:
        raise DatoNoValido("La orden está cerrada.")
    if _aceptado(conn, orden_id):  # la misma regla que `presupuesto_taller.anadir_trabajo`
        raise DatoNoValido("El presupuesto ya está aceptado. Lo que aparezca ahora es una avería oculta: se avisa al "
                           "cliente con su importe y solo se hace si da su conformidad (RD 1457/1986, art. 14.6): "
                           "apúntala en «Averías ocultas» de la orden.")
    p = conn.execute("SELECT * FROM recepcion_punto WHERE id = ?", (recepcion_punto_id,)).fetchone()
    if not p or p["orden_id"] != orden_id:
        raise NoEncontrado("Ese punto no es de esta recepción.")
    if p["resultado"] != "cambiar":
        raise DatoNoValido(f"«{p['nombre']}» no está en «cambiar»: solo esos pasan al presupuesto con un toque.")
    if conn.execute("SELECT 1 FROM orden_trabajo WHERE recepcion_punto_id = ? AND estado != 'rechazado'",
                    (recepcion_punto_id,)).fetchone():
        raise DatoNoValido(f"«{p['nombre']}» ya está en el presupuesto.")
    if servicio_id is not None:
        s = conn.execute("SELECT nombre, precio_cent, mano_obra_decimas, activo FROM servicio WHERE id = ?",
                         (servicio_id,)).fetchone()
        if not s or not s["activo"]:
            raise NoEncontrado("Ese servicio no existe o está retirado.")
        texto = _texto(descripcion, "la descripción", 300) or f"{s['nombre']} ({p['nombre'].lower()})"
        horas, precio = s["mano_obra_decimas"], s["precio_cent"]
    else:
        texto = _texto(descripcion, "la descripción", 300) or f"Cambiar: {p['nombre']}" + (
            f" ({p['nota']})" if p["nota"] else "")
        horas = mano_obra_decimas
        if horas is not None and not (isinstance(horas, int) and 1 <= horas <= 400):
            raise DatoNoValido("Las horas van en décimas: de 1 (6 minutos) a 400.")
        if precio_cent is None:
            hora = conn.execute("SELECT precio_hora_cent FROM centro").fetchone()[0]
            if horas is None or not hora:
                raise DatoNoValido("Elige un servicio del taller o escribe las horas o el precio.")
            precio = round(horas * hora / 10)
        else:
            if isinstance(precio_cent, bool) or not isinstance(precio_cent, int) or not 0 <= precio_cent <= 10**8:
                raise DatoNoValido("El precio no es válido.")
            precio = precio_cent
    return conn.execute(
        "INSERT INTO orden_trabajo (orden_id, servicio_id, descripcion, mano_obra_decimas, precio_cent, estado,"
        " creado, recepcion_punto_id) VALUES (?, ?, ?, ?, ?, 'propuesto', ?, ?)",
        (orden_id, servicio_id, texto[:300], horas, precio, _cuando(momento).isoformat(timespec="seconds"),
         recepcion_punto_id)).lastrowid


# --- Documento y firma --------------------------------------------------------------------------------------------

def _datos(conn: sqlite3.Connection, orden_id: int) -> dict:
    o = dict(_orden(conn, orden_id))
    r = dict(_recepcion(conn, orden_id))
    v = dict(conn.execute("SELECT * FROM vehiculo WHERE id = ?", (o["vehiculo_id"],)).fetchone())
    c = dict(conn.execute("SELECT id, nombre, apellidos, telefono FROM cliente WHERE id = ?",
                          (o["cliente_id"],)).fetchone())
    centro = dict(conn.execute("SELECT nombre, nif FROM centro").fetchone())
    lista = [dict(f) for f in conn.execute(
        "SELECT rp.id, rp.punto_id, rp.grupo, rp.nombre, rp.resultado, rp.nota, rp.momento, p.nombre AS persona"
        " FROM recepcion_punto rp LEFT JOIN persona p ON p.id = rp.persona_id WHERE rp.orden_id = ?"
        " ORDER BY rp.orden, rp.id", (orden_id,))]
    fotos = [dict(f) for f in conn.execute(
        "SELECT f.id, f.fase, f.recepcion_punto_id, f.zona, f.nota, f.sha256, f.mime, f.tamano, f.momento,"
        " p.nombre AS persona FROM orden_foto f JOIN persona p ON p.id = f.persona_id WHERE f.orden_id = ?"
        " AND f.fase = 'recepcion' ORDER BY f.id", (orden_id,))]  # las del trabajo (T6) no son de la recepción
    return {"orden": o, "recepcion": r, "vehiculo": v, "cliente": c, "centro": centro, "puntos": lista,
            "fotos": fotos}


def componer(d: dict, firmado_en: str, sin_firma_motivo: str | None, quien: str) -> str:
    """El documento exacto que se firma. Cambiar una coma cambia la huella."""
    o, r, v, c, centro = d["orden"], d["recepcion"], d["vehiculo"], d["cliente"], d["centro"]
    nombre = " ".join(x for x in (c["nombre"], c.get("apellidos")) if x)
    coche = " · ".join(x for x in (
        v["matricula"] and f"Matrícula {v['matricula']}", f"{v['marca']} {v['modelo']}",
        v["bastidor"] and f"Bastidor {v['bastidor']}",
        v["combustible"] and vehiculos.COMBUSTIBLES[v["combustible"]]) if x)
    lineas = [
        centro["nombre"] + (f" · NIF {centro['nif']}" if centro.get("nif") else ""),
        f"RECEPCIÓN DEL VEHÍCULO · Orden {o['numero']}",
        AVISO_BORRADOR,
        "",
        f"Cliente: {nombre} (ficha {c['id']})" + (f" · Teléfono {c['telefono']}" if c.get("telefono") else ""),
        f"Vehículo: {coche}",
        f"Entrada: {_dia(o['entrada'])} a las {o['entrada'][11:16]}",
        f"Kilómetros: {_km_texto(o['km_entrada'])}",
        "Combustible o batería: " + (COMBUSTIBLE[o["combustible_cuartos"]] if o["combustible_cuartos"] is not None
                                     else "sin apuntar"),
        f"A qué viene: {o['motivo']}",
    ]
    if o["entrega_prevista"]:
        e = o["entrega_prevista"]
        lineas.append(f"Entrega prevista: {_dia(e)}" + (f" a las {e[11:16]}" if len(e) > 10 else ""))
    lineas.append("Deja en el coche: " + (r["objetos"] or "nada apuntado"))
    if r["observaciones"]:
        lineas.append(f"Observaciones: {r['observaciones']}")
    lineas += ["", "Inspección a la entrada:"]
    grupo = None
    for p in d["puntos"]:
        if p["grupo"] != grupo:
            grupo = p["grupo"]
            lineas.append(f"{grupo}:")
        lineas.append(f"- {p['nombre']}: {RESULTADOS[p['resultado']] if p['resultado'] else 'sin revisar'}"
                      + (f" · {p['nota']}" if p["nota"] else ""))
    lineas += ["", f"Fotos a la entrada: {len(d['fotos']) or 'ninguna'}"]
    nombres_punto = {p["id"]: p["nombre"] for p in d["puntos"]}
    for i, f in enumerate(d["fotos"], start=1):
        que = " · ".join(x for x in (f["zona"], nombres_punto.get(f["recepcion_punto_id"]), f["nota"]) if x)
        lineas.append(f"{i}. {que + ' · ' if que else ''}huella SHA-256 {f['sha256']}")
    lineas += ["", "Este documento dice cómo entra el vehículo. No es un presupuesto ni un resguardo de depósito.", ""]
    if sin_firma_motivo:
        lineas.append(f"El cliente no firma: {sin_firma_motivo}. Lo apunta {quien} el {_dia(firmado_en)} a las "
                      f"{firmado_en[11:19]}.")
    else:
        lineas.append(f"Firmado por {nombre} en el taller el {_dia(firmado_en)} a las {firmado_en[11:19]}. Recibe "
                      f"el coche {quien}.")
    return "\n".join(lineas)


def _huella_vista(d: dict) -> str:
    """Todo lo que lleva el documento menos quién y cuándo: lo que el cliente tiene delante al firmar."""
    return visto.huella(componer(d, "2000-01-01T00:00:00", None, ""))


def firmar(conn: sqlite3.Connection, orden_id: int, persona_id: int, firma_base64: str | None = None,
           sin_firma_motivo: str | None = None, momento: datetime | None = None,
           huella_vista: str | None = None) -> None:
    """El cliente firma la recepción con el dedo (o se apunta por qué no firma). Después ya no cambia nada."""
    _abierta(conn, orden_id)
    motivo = _texto(sin_firma_motivo, "el motivo por el que no firma", 300, minimo=5)
    if motivo and firma_base64:
        raise DatoNoValido("O firma el cliente o se apunta por qué no firma, pero no las dos cosas.")
    firma = None if motivo else leer_firma(firma_base64 or "")
    quien = conn.execute("SELECT nombre FROM persona WHERE id = ?", (persona_id,)).fetchone()
    if not quien:
        raise NoEncontrado(f"No existe la persona {persona_id}.")
    firmado_en = _cuando(momento).isoformat(timespec="seconds")
    d = _datos(conn, orden_id)
    visto.comprobar(huella_vista, _huella_vista(d), "esta recepción", "firmarla")
    documento = componer(d, firmado_en, motivo, quien["nombre"])
    conn.execute(
        "UPDATE recepcion SET documento = ?, documento_sha256 = ?, firma_png = ?, firma_sha256 = ?,"
        " sin_firma_motivo = ?, firmado_en = ?, firmado_por = ? WHERE orden_id = ?",
        (documento, huella(documento.encode("utf-8")), firma, huella(firma) if firma else None, motivo, firmado_en,
         persona_id, orden_id))


def verificar(conn: sqlite3.Connection, orden_id: int, carpeta: Path | None = None) -> bool:
    """Recalcula la huella del documento y de la firma y, con la carpeta, la de cada foto en el disco."""
    r = _recepcion(conn, orden_id)
    if not r["firmado_en"]:
        return False
    if huella(r["documento"].encode("utf-8")) != r["documento_sha256"]:
        return False
    if r["firma_png"] is not None and huella(r["firma_png"]) != r["firma_sha256"]:
        return False
    fotos = [f["sha256"] for f in conn.execute("SELECT sha256 FROM orden_foto WHERE orden_id = ? AND fase ="
                                               " 'recepcion' ORDER BY id", (orden_id,))]
    if not all(f"huella SHA-256 {sha}\n" in r["documento"] for sha in fotos):
        return False
    if carpeta is not None:
        for sha in fotos:
            try:
                archivos.leer_huella(carpeta, sha)
            except (DatoNoValido, NoEncontrado):
                return False
    return True


# --- Consultas ----------------------------------------------------------------------------------------------------

def ver(conn: sqlite3.Connection, orden_id: int) -> dict:
    """La recepción entera para la tablet: orden, coche, cliente, inspección, fotos y lo que ya va al presupuesto."""
    d = _datos(conn, orden_id)
    a_la_vista = _huella_vista(d)
    o, r, v = d["orden"], d["recepcion"], d["vehiculo"]
    o["estado_texto"] = vehiculos.ESTADOS_ORDEN[o["estado"]]
    o["combustible_texto"] = COMBUSTIBLE.get(o["combustible_cuartos"]) if o["combustible_cuartos"] is not None \
        else None
    firmada = r["firmado_en"] is not None
    rec = {k: r[k] for k in ("objetos", "observaciones", "firmado_en", "sin_firma_motivo", "creado")}
    rec["firmada"] = firmada
    rec["con_firma"] = r["firma_png"] is not None
    rec["al_presupuesto"] = o["estado"] not in vehiculos.ORDEN_CERRADA and not _aceptado(conn, orden_id)
    trabajos = [dict(f) for f in conn.execute(
        "SELECT id, descripcion, mano_obra_decimas, precio_cent, estado, recepcion_punto_id FROM orden_trabajo"
        " WHERE orden_id = ? ORDER BY id", (orden_id,))]
    en_presupuesto = {t["recepcion_punto_id"] for t in trabajos if t["recepcion_punto_id"] and
                      t["estado"] != "rechazado"}
    for p in d["puntos"]:
        p["en_presupuesto"] = p["id"] in en_presupuesto
    cuenta = {k: sum(1 for p in d["puntos"] if p["resultado"] == k) for k in RESULTADOS}
    cuenta["sin_revisar"] = sum(1 for p in d["puntos"] if not p["resultado"])
    v["descripcion"] = vehiculos.describe(v)
    for f in d["fotos"]:
        f.pop("sha256")
    return {"orden": o, "huella": a_la_vista, "recepcion": rec, "vehiculo": {k: v[k] for k in (
        "id", "matricula", "bastidor", "marca", "modelo", "combustible", "descripcion")},
        "cliente": d["cliente"], "puntos": d["puntos"], "cuenta": cuenta, "fotos": d["fotos"],
        "trabajos": trabajos, "resultados": RESULTADOS, "combustibles": {str(k): t for k, t in COMBUSTIBLE.items()}}


def documento(conn: sqlite3.Connection, orden_id: int, carpeta: Path | None = None) -> dict:
    r = _recepcion(conn, orden_id)
    if not r["firmado_en"]:
        raise DatoNoValido("La recepción todavía no está firmada.")
    o = _orden(conn, orden_id)
    firma = ("data:image/png;base64," + base64.b64encode(r["firma_png"]).decode()) if r["firma_png"] else None
    return {"numero": o["numero"], "documento": r["documento"], "documento_sha256": r["documento_sha256"],
            "firma": firma, "firma_sha256": r["firma_sha256"], "sin_firma_motivo": r["sin_firma_motivo"],
            "firmado_en": r["firmado_en"], "integro": verificar(conn, orden_id, carpeta)}


def en_recepcion(conn: sqlite3.Connection) -> list[dict]:
    """Órdenes que siguen en recepción (firmadas o no), de la más reciente a la más antigua."""
    return [dict(f) for f in conn.execute(
        "SELECT o.id, o.numero, o.entrada, o.vehiculo_id, o.cliente_id, v.matricula, v.marca, v.modelo,"
        " TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente, r.firmado_en IS NOT NULL AS firmada"
        " FROM orden o JOIN vehiculo v ON v.id = o.vehiculo_id JOIN cliente c ON c.id = o.cliente_id"
        " JOIN recepcion r ON r.orden_id = o.id WHERE o.estado = 'recepcion' ORDER BY o.entrada DESC, o.id DESC")]
