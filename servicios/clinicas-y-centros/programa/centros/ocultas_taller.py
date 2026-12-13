"""Taller (T9, TA9): averías ocultas. Lo que aparece durante la reparación se apunta con su importe, se avisa al
cliente con la cuenta atrás de 48 horas a la vista y solo se repara con su conformidad expresa apuntada.

**La norma.** RD 1457/1986, **art. 14.6** (texto consolidado del BOE, leído el 12/12/2026; copia literal en
`servicios/oficios/taller/normativa.md`): «Las averías o defectos ocultos que eventualmente puedan aparecer durante la
reparación del vehículo deberán ser puestos en conocimiento del usuario en el plazo máximo de cuarenta y ocho horas,
con expresión de su importe, y solamente previa conformidad expresa del mismo podrá realizarse la reparación».

**Cómo lo hace el programa.**
- *Detectar*: con el coche en el taller o esperando piezas y la conformidad del primer encargo (presupuesto aceptado
  o renuncia firmada, art. 14.5), se apunta qué es (mano de obra o pieza), su importe con IVA y quién lo vio. Desde
  ahí corre la cuenta atrás de **48 horas** (14.6: «en el plazo máximo de cuarenta y ocho horas»).
- *Avisar*: se apunta quién avisó al cliente, cómo (en persona, teléfono, correo o mensaje) y cuándo, con el importe
  en el texto del aviso (14.6: «con expresión de su importe»). El programa no envía nada: apunta que se ha hecho. Si
  se avisa pasadas las 48 horas, el aviso queda marcado «fuera de plazo»; no se esconde.
- *Responder*: solo después del aviso. Se apunta quién da la respuesta, cómo y cuándo; si está delante puede firmar
  con el dedo. Si acepta (14.6: «solamente previa conformidad expresa»), y solo entonces, la avería pasa a ser un
  trabajo aceptado de la orden y el mecánico puede empezarlo (T7) o pedir la pieza (T8). Si no la acepta, queda
  apuntado y la orden lo enseña. Lo apuntado no cambia ni se borra (la base, migración 0040).
- Con una avería oculta sin responder, la orden no pasa a «listo»: falta saber si se repara.

**Lo que no hace.** TA9 dice también que lo rechazado «consta en la factura» y lo apoya en el art. 16.6, que **no se
ha leído en el BOE** (la lectura pidió un permiso que nadie podía dar de noche): no se cita ni se resume aquí, y la
factura del taller (TA12) no existe todavía. Cómo contar las 48 horas (de reloj, como aquí, o de otra forma) lo dirá
el abogado. Borrador sin revisión legal.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta

from . import presupuesto_taller as pt
from .consentimientos import huella, leer_firma
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

PLAZO_AVISO = timedelta(hours=48)  # art. 14.6: «en el plazo máximo de cuarenta y ocho horas»
ESTADOS_ORDEN = ("en_taller", "esperando_piezas")
MEDIOS = {"en_persona": "en persona", "telefono": "por teléfono", "correo": "por correo", "mensaje": "por mensaje"}
ESTADOS = {"detectada": "Sin avisar", "avisada": "Esperando respuesta", "aceptada": "Aceptada",
           "rechazada": "No la acepta"}


def _cuando(momento: datetime | None) -> datetime:
    return (momento or datetime.now()).replace(microsecond=0)


def _texto(valor, nombre: str, maximo: int, minimo: int = 1) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    valor = " ".join((valor or "").split())
    if not valor:
        return None
    if not minimo <= len(valor) <= maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va de {minimo} a {maximo} caracteres.")
    return valor


def _oculta(conn: sqlite3.Connection, oculta_id: int) -> sqlite3.Row:
    a = conn.execute("SELECT * FROM averia_oculta WHERE id = ?", (oculta_id,)).fetchone()
    if not a:
        raise NoEncontrado(f"No existe la avería oculta {oculta_id}.")
    return a


def _medio(medio: str) -> str:
    if medio not in MEDIOS:
        raise DatoNoValido("Di cómo: en persona, por teléfono, por correo o por mensaje.")
    return medio


def detectar(conn: sqlite3.Connection, orden_id: int, persona_id: int, descripcion: str, importe_cent: int,
             tipo: str = "mano_obra", mano_obra_decimas: int | None = None, cantidad: int = 1,
             momento: datetime | None = None) -> int:
    """Apunta una avería oculta con su importe (IVA incluido). Empieza la cuenta atrás de 48 horas (art. 14.6)."""
    momento = _cuando(momento)
    with transaccion(conn):
        o = pt._orden(conn, orden_id)
        if o["estado"] not in ESTADOS_ORDEN:
            raise DatoNoValido("Una avería oculta aparece durante la reparación: con el coche en el taller o "
                               "esperando piezas. Antes, va al presupuesto.")
        ok, porque = pt.puede_trabajar(conn, orden_id)
        if not ok:
            raise DatoNoValido(porque)
        if tipo not in ("mano_obra", "pieza"):
            raise DatoNoValido("La avería oculta es mano de obra o una pieza.")
        descripcion = _texto(descripcion, "la descripción", 300, minimo=3)
        if not descripcion:
            raise DatoNoValido("Escribe qué se ha encontrado (por ejemplo, «Junta de culata con fuga»).")
        if importe_cent is None or isinstance(importe_cent, bool) or not isinstance(importe_cent, int):
            raise DatoNoValido("Escribe su importe: hay que decírselo al cliente (RD 1457/1986, art. 14.6).")
        if not 0 <= importe_cent <= 10**8:
            raise DatoNoValido("El importe va de 0 a 1.000.000 €.")
        if mano_obra_decimas is not None and (tipo != "mano_obra" or not 1 <= mano_obra_decimas <= 400):
            raise DatoNoValido("Las horas (en décimas, de 1 a 400) solo van en la mano de obra.")
        if not isinstance(cantidad, int) or not 1 <= cantidad <= 999:
            raise DatoNoValido("La cantidad va de 1 a 999.")
        if tipo == "pieza" and importe_cent % cantidad:
            raise DatoNoValido("El importe de las piezas tiene que repartirse igual entre la cantidad.")
        return conn.execute(
            "INSERT INTO averia_oculta (orden_id, tipo, descripcion, mano_obra_decimas, cantidad, importe_cent,"
            " detectada_por, detectada_en) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (orden_id, tipo, descripcion, mano_obra_decimas, cantidad if tipo == "pieza" else 1, importe_cent,
             persona_id, momento.isoformat(timespec="seconds"))).lastrowid


def texto_aviso(a: sqlite3.Row | dict) -> str:
    """Lo que se le dice al cliente: qué es y su importe (art. 14.6: «con expresión de su importe»)."""
    return (f"Durante la reparación ha aparecido: {a['descripcion']}. Importe: {pt._eur(a['importe_cent'])} "
            "(IVA incluido). Solo se repara si usted da su conformidad (RD 1457/1986, art. 14.6).")


def avisar(conn: sqlite3.Connection, oculta_id: int, persona_id: int, medio: str, nota: str | None = None,
           momento: datetime | None = None) -> dict:
    """Apunta que se ha avisado al cliente, cómo y cuándo. Pasadas las 48 horas se apunta igual, como fuera de plazo."""
    momento = _cuando(momento)
    with transaccion(conn):
        a = _oculta(conn, oculta_id)
        if a["estado"] != "detectada":
            raise DatoNoValido("El aviso de esta avería oculta ya está apuntado.")
        conn.execute("UPDATE averia_oculta SET estado = 'avisada', avisado_por = ?, avisado_en = ?, aviso_medio = ?,"
                     " aviso_nota = ? WHERE id = ?",
                     (persona_id, momento.isoformat(timespec="seconds"), _medio(medio),
                      _texto(nota, "la nota", 300), oculta_id))
    return ver(conn, oculta_id, momento)


def responder(conn: sqlite3.Connection, oculta_id: int, persona_id: int, acepta: bool, quien: str, medio: str,
              nota: str | None = None, firma_base64: str | None = None, momento: datetime | None = None) -> dict:
    """La respuesta del cliente, después del aviso. Solo con su conformidad expresa se repara (art. 14.6): entonces, y
    solo entonces, la avería pasa a ser un trabajo aceptado de la orden."""
    momento = _cuando(momento)
    cuando = momento.isoformat(timespec="seconds")
    with transaccion(conn):
        a = _oculta(conn, oculta_id)
        if a["estado"] == "detectada":
            raise DatoNoValido("Primero se avisa al cliente con el importe; luego se apunta su respuesta "
                               "(RD 1457/1986, art. 14.6).")
        if a["estado"] != "avisada":
            raise DatoNoValido("La respuesta a esta avería oculta ya está apuntada.")
        quien = _texto(quien, "quién responde", 120, minimo=2)
        if not quien:
            raise DatoNoValido("Escribe quién da la respuesta: la conformidad tiene que ser expresa (art. 14.6).")
        firma = leer_firma(firma_base64) if firma_base64 else None
        trabajo_id = None
        if acepta:
            o = pt._orden(conn, a["orden_id"])
            if o["estado"] not in ESTADOS_ORDEN:
                raise DatoNoValido("La orden ya no está en el taller: la avería oculta no se puede reparar en ella.")
            unidad = a["importe_cent"] // a["cantidad"] if a["tipo"] == "pieza" else None
            trabajo_id = conn.execute(
                "INSERT INTO orden_trabajo (orden_id, descripcion, mano_obra_decimas, precio_cent, estado, creado,"
                " tipo, cantidad, precio_unit_cent) VALUES (?, ?, ?, ?, 'aceptado', ?, ?, ?, ?)",
                (a["orden_id"], f"Avería oculta: {a['descripcion']}"[:300], a["mano_obra_decimas"],
                 a["importe_cent"], cuando, a["tipo"], a["cantidad"], unidad)).lastrowid
        conn.execute(
            "UPDATE averia_oculta SET estado = ?, respuesta_por = ?, respuesta_en = ?, respuesta_quien = ?,"
            " respuesta_medio = ?, respuesta_nota = ?, firma_png = ?, firma_sha256 = ?, trabajo_id = ? WHERE id = ?",
            ("aceptada" if acepta else "rechazada", persona_id, cuando, quien, _medio(medio),
             _texto(nota, "la nota", 300), firma, huella(firma) if firma else None, trabajo_id, oculta_id))
    return ver(conn, oculta_id, momento)


def plazo(a: sqlite3.Row | dict, ahora: datetime) -> dict:
    """La cuenta atrás de las 48 horas (art. 14.6): hasta cuándo, cuánto queda y si el aviso llegó a tiempo."""
    detectada = datetime.fromisoformat(a["detectada_en"])
    vence = detectada + PLAZO_AVISO
    if a["avisado_en"]:
        avisado = datetime.fromisoformat(a["avisado_en"])
        return {"vence": vence.isoformat(timespec="seconds"), "avisado_a_tiempo": avisado <= vence,
                "minutos_quedan": None, "fuera_de_plazo": avisado > vence}
    quedan = int((vence - ahora).total_seconds() // 60)
    return {"vence": vence.isoformat(timespec="seconds"), "avisado_a_tiempo": None, "minutos_quedan": quedan,
            "fuera_de_plazo": quedan < 0}


def ver(conn: sqlite3.Connection, oculta_id: int, ahora: datetime | None = None) -> dict:
    a = _oculta(conn, oculta_id)
    return _dict(conn, a, _cuando(ahora))


def _dict(conn: sqlite3.Connection, a: sqlite3.Row, ahora: datetime) -> dict:
    d = {k: a[k] for k in a.keys() if k != "firma_png"}
    d["estado_texto"] = ESTADOS[a["estado"]]
    d["con_firma"] = a["firma_png"] is not None
    d["aviso_texto"] = texto_aviso(a)
    d["aviso_medio_texto"] = MEDIOS.get(a["aviso_medio"]) if a["aviso_medio"] else None
    d["respuesta_medio_texto"] = MEDIOS.get(a["respuesta_medio"]) if a["respuesta_medio"] else None
    for campo in ("detectada_por", "avisado_por", "respuesta_por"):
        d[campo.replace("_por", "_quien_taller")] = pt._persona(conn, a[campo]) if a[campo] else None
    d.update(plazo(a, ahora))
    return d


def de_orden(conn: sqlite3.Connection, orden_id: int, ahora: datetime | None = None) -> list[dict]:
    ahora = _cuando(ahora)
    return [_dict(conn, a, ahora) for a in conn.execute(
        "SELECT * FROM averia_oculta WHERE orden_id = ? ORDER BY id", (orden_id,))]


def sin_responder(conn: sqlite3.Connection, orden_id: int) -> int:
    return conn.execute("SELECT COUNT(*) FROM averia_oculta WHERE orden_id = ? AND estado IN ('detectada', 'avisada')",
                        (orden_id,)).fetchone()[0]


def pendientes(conn: sqlite3.Connection, ahora: datetime | None = None) -> list[dict]:
    """Las averías ocultas sin avisar de todo el taller, con su cuenta atrás (para el tablero)."""
    ahora = _cuando(ahora)
    filas = conn.execute(
        "SELECT a.*, o.numero FROM averia_oculta a JOIN orden o ON o.id = a.orden_id WHERE a.estado = 'detectada'"
        " ORDER BY a.detectada_en")
    return [{"orden_id": f["orden_id"], "numero": f["numero"], "descripcion": f["descripcion"], **plazo(f, ahora)}
            for f in filas]
