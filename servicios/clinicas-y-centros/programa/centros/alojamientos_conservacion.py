"""Alojamientos (A6, 18/12/2026; AL12): cuánto se guarda el parte y qué se propone hacer después.

Normas releídas en el BOE el 18/12/2026 (copia literal en `servicios/oficios/alojamientos/normativa.md`, §1 ter):

- **RD 933/2021, art. 5.3** (https://www.boe.es/buscar/act.php?id=BOE-A-2021-17461, sin modificaciones): «Los datos
  del registro informático deberán conservarse durante un plazo de tres años a contar desde la finalización del
  servicio o prestación contratada». La finalización es la **salida** de la reserva; en una anulada, la salida que
  tenía (no hubo servicio: es la fecha más tardía posible y la más prudente; lo confirma el abogado, pregunta 20.g).
- **RD 933/2021, art. 5.4**: el no profesional queda «exceptuado» del registro y de la conservación y solo comunica.
  Pregunta 20.b, sin contestar: ¿guarda los partes hasta comunicarlos y los borra después, o enseguida? Las dos
  respuestas dicen «después de comunicar»: el programa lo propone pasada la salida y con todo comunicado.
- **Código Civil, art. 5.1** (https://www.boe.es/buscar/act.php?id=BOE-A-1889-4763): los plazos por años «se
  computarán de fecha a fecha» y, si en el mes del vencimiento no hay día equivalente, «expira el último del mes».
  Salida el 14/01/2027: se conserva hasta el 14/01/2030 entero y se propone desde el 15/01/2030.
- **Reglamento (UE) 2016/679, art. 5.1.e** (BOE, DOUE-L-2016-80807): los datos se mantienen «durante no más tiempo
  del necesario». Por eso, pasado el plazo, el programa **propone** quitarlos; **nada se hace solo**: lo confirma el
  dueño.
- **Ley Orgánica 3/2018, art. 32** (https://www.boe.es/buscar/act.php?id=BOE-A-2018-16673): al suprimir, «estará
  obligado a bloquear los datos»; el bloqueo impide «su tratamiento, incluyendo su visualización», salvo para jueces,
  Fiscalía y autoridades, «solo por el plazo de prescripción»; después, «destrucción» (32.2). Si el sistema no permite
  bloquear, «copiado seguro» con evidencia de «la fecha del bloqueo y la no manipulación» (32.4). Así que «borrar» son
  dos pasos, los dos confirmados por el dueño:
  1. **Bloquear**: los datos de los viajeros, sus partes firmados (AL11, A8) y los del pago salen de la reserva y
     quedan en una copia cifrada con la clave del centro, con su huella SHA-256 y la fecha. El programa no la
     enseña; solo se abre para una autoridad, apuntando cuál y por qué.
  2. **Destruir** la copia pasado el plazo de prescripción. Cuál es no lo dice el art. 32; **propuesta: tres años**,
     el más largo de las infracciones de la propia ley (art. 72.1, «prescribirán a los tres años»). Lo confirma el
     abogado (pregunta 20.g); hasta entonces es una propuesta y se dice.

Lo que **no** se toca: la reserva (fechas, número, precio y titular), que es de la contabilidad y del cliente y tiene
sus propios plazos (no leídos aquí); las comunicaciones apuntadas (`parte_comunicado`, sin datos del viajero) y las
copias de seguridad, que guardan la base 30 días (las cinco últimas, más): un dato bloqueado hoy sigue en las copias de
estos días hasta que caducan (`copias.py`).
"""

from __future__ import annotations

import calendar
import hashlib
import json
import sqlite3
from datetime import date, datetime, timedelta

from . import alojamientos as al
from . import alojamientos_parte as ap
from . import cifrado
from .errores import DatoNoValido, NoEncontrado

ANIOS_CONSERVAR = 3  # RD 933/2021, art. 5.3: «durante un plazo de tres años»
ANIOS_BLOQUEO = 3  # propuesta: LO 3/2018, art. 72.1, «prescribirán a los tres años» (pregunta 20.g, abogado)
_COMUNICADOS = {"a tiempo", "fuera de plazo"}


def sumar_anios(d: date, anios: int) -> date:
    """Código Civil, art. 5.1: «de fecha a fecha»; sin día equivalente en el mes, «el último del mes» (29/02)."""
    anio = d.year + anios
    return date(anio, d.month, min(d.day, calendar.monthrange(anio, d.month)[1]))


def conservar_hasta(salida: date) -> date:
    """Último día del plazo del art. 5.3 (tres años desde la salida, de fecha a fecha, art. 5.1 del Código Civil)."""
    return sumar_anios(salida, ANIOS_CONSERVAR)


def _tiene_datos(conn: sqlite3.Connection, reserva_id: int) -> tuple[int, bool]:
    n = conn.execute("SELECT COUNT(*) FROM viajero WHERE reserva_id = ?", (reserva_id,)).fetchone()[0]
    pago = conn.execute("SELECT 1 FROM reserva_pago WHERE reserva_id = ?", (reserva_id,)).fetchone() is not None
    return n, pago


def _bloqueo(conn: sqlite3.Connection, reserva_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM parte_bloqueo WHERE reserva_id = ?", (reserva_id,)).fetchone()


def estado(conn: sqlite3.Connection, reserva_id: int, hoy: date) -> dict:
    """Hasta cuándo se guarda el parte de la reserva y si hoy se propone bloquearlo, con el porqué y el artículo."""
    r = al._fila_reserva(conn, reserva_id)
    salida = date.fromisoformat(r["salida"])
    hasta = conservar_hasta(salida)
    b = _bloqueo(conn, reserva_id)
    n, pago = _tiene_datos(conn, reserva_id)
    e = {"reserva_id": reserva_id, "numero": r["numero"], "salida": r["salida"], "anulada": r["estado"] == "anulada",
         "conservar_hasta": hasta.isoformat(), "viajeros": n, "con_pago": pago, "bloqueado": b is not None,
         "propuesta": False, "motivo": None, "articulo": None}
    if b is not None or (n == 0 and not pago):
        return e
    profesional = al.es_profesional(conn)
    if profesional is None:
        return e
    if hoy > hasta:
        e.update(propuesta=True, articulo="RD 933/2021, art. 5.3",
                 motivo=f"Han pasado los tres años desde la salida ({al.fecha_larga(salida)}): se guardaba hasta el"
                        f" {al.fecha_larga(hasta)}.")
    elif not profesional and hoy > salida:
        plazos = ap.plazos(conn, reserva_id, datetime.combine(hoy, datetime.min.time()))
        if all(p["estado"] in _COMUNICADOS for p in plazos):
            e.update(propuesta=True, articulo="RD 933/2021, art. 5.4 (propuesta, pregunta 20.b)",
                     motivo="Alojamiento no profesional: no tiene que conservar el registro y todo está comunicado.")
    return e


def propuestas(conn: sqlite3.Connection, hoy: date) -> list[dict]:
    """Las reservas cuyo parte se propone bloquear hoy, la salida más antigua primero. Nada se bloquea solo."""
    lista = []
    for (rid,) in conn.execute("SELECT DISTINCT r.id FROM reserva r WHERE NOT EXISTS (SELECT 1 FROM parte_bloqueo b"
                               " WHERE b.reserva_id = r.id) AND (EXISTS (SELECT 1 FROM viajero v WHERE v.reserva_id ="
                               " r.id) OR EXISTS (SELECT 1 FROM reserva_pago p WHERE p.reserva_id = r.id))"
                               " ORDER BY r.salida, r.id"):
        e = estado(conn, rid, hoy)
        if e["propuesta"]:
            lista.append(e)
    return lista


def _copia(conn: sqlite3.Connection, reserva_id: int) -> str:
    viajeros = [dict(f) for f in conn.execute("SELECT * FROM viajero WHERE reserva_id = ? ORDER BY orden",
                                              (reserva_id,))]
    pago = conn.execute("SELECT * FROM reserva_pago WHERE reserva_id = ?", (reserva_id,)).fetchone()
    # AL11 (A8): los partes firmados se van con sus viajeros (texto e imagen ya cifrados, con sus huellas).
    firmas = [dict(f) for f in conn.execute("SELECT * FROM viajero_firma WHERE reserva_id = ? ORDER BY id",
                                            (reserva_id,))]
    return json.dumps({"reserva_id": reserva_id, "viajeros": viajeros, "pago": dict(pago) if pago else None,
                       "firmas": firmas}, ensure_ascii=False, sort_keys=True)


def bloquear(conn: sqlite3.Connection, reserva_id: int, persona_id: int, hoy: date,
             momento: datetime | None = None) -> dict:
    """El dueño confirma la propuesta: los datos de los viajeros y del pago se bloquean (LO 3/2018, art. 32). Solo si
    hoy se propone: antes del plazo del art. 5.3 no se puede."""
    e = estado(conn, reserva_id, hoy)
    if e["bloqueado"]:
        raise DatoNoValido(f"El parte de {e['numero']} ya está bloqueado.")
    if not e["propuesta"]:
        if e["viajeros"] == 0 and not e["con_pago"]:
            raise DatoNoValido(f"La reserva {e['numero']} no tiene datos de viajeros ni de pago que bloquear.")
        raise DatoNoValido(f"El parte de {e['numero']} se guarda hasta el"
                           f" {al.fecha_larga(date.fromisoformat(e['conservar_hasta']))} (RD 933/2021, art. 5.3):"
                           " antes no se bloquea.")
    texto = _copia(conn, reserva_id)
    destruir = sumar_anios(hoy, ANIOS_BLOQUEO) + timedelta(days=1)
    conn.execute("INSERT INTO parte_bloqueo (reserva_id, motivo, viajeros, con_pago, copia_cifrada, huella, bloqueado,"
                 " bloqueado_por, destruir_desde) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 (reserva_id, f"{e['motivo']} ({e['articulo']})"[:300], e["viajeros"], int(e["con_pago"]),
                  cifrado.cifrar_texto(texto, cifrado.clave_de(conn)), hashlib.sha256(texto.encode()).hexdigest(),
                  al._momento(momento), persona_id, destruir.isoformat()))
    # Una sola sentencia: el adulto que acompaña a un menor se va con él (la clave ajena se mira al final).
    conn.execute("DELETE FROM viajero_firma WHERE reserva_id = ?", (reserva_id,))
    conn.execute("DELETE FROM viajero WHERE reserva_id = ?", (reserva_id,))
    conn.execute("DELETE FROM reserva_pago WHERE reserva_id = ?", (reserva_id,))
    return bloqueo(conn, reserva_id, hoy)


def bloqueo(conn: sqlite3.Connection, reserva_id: int, hoy: date) -> dict | None:
    """El rastro del bloqueo, sin ningún dato del viajero: cuándo, quién, cuántos, la huella y cuándo se destruye."""
    b = _bloqueo(conn, reserva_id)
    if b is None:
        return None
    d = dict(b)
    d.pop("copia_cifrada")
    d["con_pago"] = bool(d["con_pago"])
    d["puede_destruir"] = d["destruido"] is None and hoy >= date.fromisoformat(d["destruir_desde"])
    d["accesos"] = conn.execute("SELECT COUNT(*) FROM parte_bloqueo_acceso WHERE reserva_id = ?",
                                (reserva_id,)).fetchone()[0]
    return d


def bloqueados(conn: sqlite3.Connection, hoy: date) -> list[dict]:
    lista = []
    for f in conn.execute("SELECT b.reserva_id, r.numero, r.salida FROM parte_bloqueo b JOIN reserva r ON"
                          " r.id = b.reserva_id ORDER BY b.destruir_desde, b.reserva_id"):
        lista.append({**bloqueo(conn, f["reserva_id"], hoy), "numero": f["numero"], "salida": f["salida"]})
    return lista


def destruir(conn: sqlite3.Connection, reserva_id: int, persona_id: int, hoy: date,
             momento: datetime | None = None) -> dict:
    """Pasado el plazo de prescripción (propuesta de tres años), el dueño confirma y se borra la copia (art. 32.2)."""
    b = _bloqueo(conn, reserva_id)
    if b is None:
        raise NoEncontrado("El parte de esa reserva no está bloqueado.")
    if b["destruido"]:
        raise DatoNoValido("Esa copia ya está destruida.")
    if hoy < date.fromisoformat(b["destruir_desde"]):
        raise DatoNoValido(f"La copia bloqueada se guarda hasta que prescriban las responsabilidades (LO 3/2018, art."
                           f" 32.2; propuesta de tres años, art. 72.1): se puede destruir desde el"
                           f" {al.fecha_larga(date.fromisoformat(b['destruir_desde']))}.")
    conn.execute("UPDATE parte_bloqueo SET copia_cifrada = NULL, destruido = ?, destruido_por = ? WHERE reserva_id = ?",
                 (al._momento(momento), persona_id, reserva_id))
    return bloqueo(conn, reserva_id, hoy)


def abrir_para_autoridad(conn: sqlite3.Connection, reserva_id: int, autoridad: str, motivo: str, persona_id: int,
                         momento: datetime | None = None) -> dict:
    """LO 3/2018, art. 32.2: los datos bloqueados solo se ponen a disposición de jueces, Fiscalía o autoridades. Se
    apunta cuál y por qué, y se comprueba la huella (32.4: «no manipulación»)."""
    b = _bloqueo(conn, reserva_id)
    if b is None:
        raise NoEncontrado("El parte de esa reserva no está bloqueado.")
    if b["destruido"]:
        raise DatoNoValido("La copia bloqueada ya se destruyó: no queda nada que entregar.")
    autoridad = al._texto(autoridad, "la autoridad que lo pide", 120, obligatorio=True)
    motivo = al._texto(motivo, "el motivo (número de diligencia, de expediente…)", 300, obligatorio=True)
    if len(autoridad) < 3 or len(motivo) < 3:
        raise DatoNoValido("Escribe qué autoridad lo pide y por qué (art. 32.2): queda apuntado.")
    clave = cifrado.clave_de(conn)
    texto = cifrado.descifrar_texto(b["copia_cifrada"], clave)
    if hashlib.sha256(texto.encode()).hexdigest() != b["huella"]:
        raise DatoNoValido("La copia bloqueada no coincide con su huella: no se entrega. Avisa a Esclusa.")
    conn.execute("INSERT INTO parte_bloqueo_acceso (reserva_id, autoridad, motivo, momento, persona_id)"
                 " VALUES (?, ?, ?, ?, ?)", (reserva_id, autoridad, motivo, al._momento(momento), persona_id))
    datos = json.loads(texto)
    for v in datos["viajeros"]:
        for c in ("documento", "soporte"):
            guardado = v.pop(f"{c}_cifrado", None)
            v[c] = cifrado.descifrar_texto(guardado, clave) if guardado else None
        v["no_consta"] = json.loads(v["no_consta"])
    for f in datos.get("firmas", []):  # los bloqueados antes de A8 no llevan firmas
        f["documento"] = cifrado.descifrar_texto(f.pop("documento_cifrado"), clave)
        f["firma"] = "data:image/png;base64," + cifrado.descifrar_texto(f.pop("firma_cifrada"), clave)
    p = datos["pago"]
    if p:
        guardado = p.pop("medio_cifrado", None)
        p.update(json.loads(cifrado.descifrar_texto(guardado, clave)) if guardado else {"medio": None,
                                                                                         "caducidad": None})
    return {**datos, "huella": b["huella"], "bloqueado": b["bloqueado"]}
