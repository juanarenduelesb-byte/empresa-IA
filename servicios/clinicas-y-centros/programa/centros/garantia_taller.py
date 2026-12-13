"""Taller (T9, TA13 y TA16): garantía de cada reparación y días de estancia.

**Lo que no se ha leído.** TA13 apoya la garantía en el art. 16 del RD 1457/1986 y TA16 la estancia en el art. 15.2.
Ninguno de los dos se ha podido leer en el BOE (la lectura pidió un permiso que nadie podía dar de noche, apuntado en
«Pendiente de tu aprobación»). Por eso este módulo **no cita ni resume esos artículos ni trae ningún plazo, kilometraje
o precio de la norma**: los escribe el taller en Gestión › Garantía y estancia, y mientras no los escriba no hay
garantía ni estancia que contar. Cuando se lean, se copian en `servicios/oficios/taller/normativa.md` y se ajusta
esto a lo que digan (por ejemplo, un plazo mínimo que el taller no pueda bajar).

**Garantía (TA13).** Al entregar un coche reparado se copia el plazo del taller (meses, kilómetros o los dos) en la
orden: cambiarlo después no cambia las garantías ya dadas. Vence con lo primero que llegue (regla del programa, por
confirmar con la norma). Cuando el coche vuelve, la orden avisa de qué reparaciones siguen en garantía con los
kilómetros y el día de entrada; el trabajo en garantía se apunta **a 0 €** con la orden de la que es garantía y el
motivo (lo protege la base). Que una pieza tenga más garantía que la reparación no está.

**Estancia (TA16).** Se apunta cuándo se avisó al cliente para que decida el presupuesto o recoja el coche (el
programa no envía nada). Desde ese día, pasados los días hábiles del taller (sin sábados, domingos ni festivos, como el
presupuesto), el programa cuenta los días naturales que pasan hasta que decide o recoge (o hasta hoy) y **propone**
el cargo con el precio por día del taller. Nunca lo cobra solo: no hay ninguna función que lo cargue; lo decide una
persona al cobrar. Cómo se cuentan esos días lo dirá el art. 15 cuando se lea.

Borrador sin revisión legal.
"""

from __future__ import annotations

import calendar
import sqlite3
from datetime import date, datetime

from . import presupuesto_taller as pt
from .db import transaccion
from .errores import DatoNoValido
from .ocultas_taller import MEDIOS

NO_LEIDO = ("El RD 1457/1986, arts. 15 y 16, no se ha leído en el BOE: el plazo, los kilómetros y el precio los "
            "escribe el taller; el programa no trae ninguno.")
MOTIVOS_AVISO = {"decidir": "que decida el presupuesto", "recoger": "que recoja el coche"}


def _cuando(momento: datetime | None) -> datetime:
    return (momento or datetime.now()).replace(microsecond=0)


def _entero_o_nada(valor, nombre: str, minimo: int, maximo: int) -> int | None:
    if valor in (None, ""):
        return None
    if isinstance(valor, bool) or not isinstance(valor, int) or not minimo <= valor <= maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va de {minimo} a {maximo}, o vacío.")
    return valor


# --- Ajustes del taller -----------------------------------------------------------------------------------------------

def ajustes(conn: sqlite3.Connection) -> dict:
    c = conn.execute("SELECT garantia_meses, garantia_km, estancia_dias_habiles, estancia_precio_dia_cent"
                     " FROM centro").fetchone()
    return {**dict(c), "aviso_norma": NO_LEIDO}


def guardar_ajustes(conn: sqlite3.Connection, garantia_meses=None, garantia_km=None, estancia_dias_habiles=None,
                    estancia_precio_dia_cent=None) -> dict:
    valores = (_entero_o_nada(garantia_meses, "los meses de garantía", 1, 120),
               _entero_o_nada(garantia_km, "los kilómetros de garantía", 1, 1_000_000),
               _entero_o_nada(estancia_dias_habiles, "los días hábiles antes de contar estancia", 1, 60),
               _entero_o_nada(estancia_precio_dia_cent, "el precio por día de estancia (céntimos)", 0, 10**7))
    with transaccion(conn):
        conn.execute("UPDATE centro SET garantia_meses = ?, garantia_km = ?, estancia_dias_habiles = ?,"
                     " estancia_precio_dia_cent = ?", valores)
    return ajustes(conn)


# --- Garantía (TA13) --------------------------------------------------------------------------------------------------

def sumar_meses(dia: date, meses: int) -> date:
    m = dia.month - 1 + meses
    anio, mes = dia.year + m // 12, m % 12 + 1
    return date(anio, mes, min(dia.day, calendar.monthrange(anio, mes)[1]))


def fijar(conn: sqlite3.Connection, orden_id: int, entregado_en: str) -> bool:
    """Al entregar una reparación, copia el plazo de garantía del taller en la orden. Lo llama `orden_taller.entregar`
    dentro de su transacción. Sin plazo apuntado, o devuelto sin reparar, no hay garantía."""
    a = ajustes(conn)
    if not a["garantia_meses"] and not a["garantia_km"]:
        return False
    o = pt._orden(conn, orden_id)
    desde = date.fromisoformat(entregado_en[:10])
    hasta_dia = sumar_meses(desde, a["garantia_meses"]).isoformat() if a["garantia_meses"] else None
    hasta_km = o["km_entrada"] + a["garantia_km"] if a["garantia_km"] and o["km_entrada"] is not None else None
    if hasta_dia is None and hasta_km is None:
        return False
    conn.execute("INSERT INTO orden_garantia (orden_id, meses, km, desde, km_desde, hasta_dia, hasta_km, creado)"
                 " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 (orden_id, a["garantia_meses"], a["garantia_km"], desde.isoformat(), o["km_entrada"], hasta_dia,
                  hasta_km, entregado_en))
    return True


def garantia(conn: sqlite3.Connection, orden_id: int) -> dict | None:
    g = conn.execute("SELECT * FROM orden_garantia WHERE orden_id = ?", (orden_id,)).fetchone()
    return dict(g) if g else None


def en_garantia(conn: sqlite3.Connection, vehiculo_id: int, dia: date, km: int | None,
                sin_orden: int | None = None) -> list[dict]:
    """Las reparaciones de este coche que siguen en garantía el `dia` con `km`: vence con lo primero que llegue."""
    filas = conn.execute(
        "SELECT g.*, o.numero, o.motivo FROM orden_garantia g JOIN orden o ON o.id = g.orden_id"
        " WHERE o.vehiculo_id = ? AND o.id IS NOT ? ORDER BY g.desde DESC", (vehiculo_id, sin_orden))
    fuera = []
    for g in filas:
        if g["hasta_dia"] and dia.isoformat() > g["hasta_dia"]:
            continue
        if g["hasta_km"] is not None and km is not None and km > g["hasta_km"]:
            continue
        trabajos = [t[0] for t in conn.execute(
            "SELECT descripcion FROM orden_trabajo WHERE orden_id = ? AND estado = 'aceptado' ORDER BY id",
            (g["orden_id"],))]
        fuera.append({**dict(g), "trabajos": trabajos,
                      "dias_quedan": (date.fromisoformat(g["hasta_dia"]) - dia).days if g["hasta_dia"] else None,
                      "km_quedan": g["hasta_km"] - km if g["hasta_km"] is not None and km is not None else None})
    return fuera


def de_orden(conn: sqlite3.Connection, orden_id: int) -> list[dict]:
    """Aviso de la recepción: lo que sigue en garantía de este coche el día y con los kilómetros con que entró."""
    o = pt._orden(conn, orden_id)
    return en_garantia(conn, o["vehiculo_id"], date.fromisoformat(o["entrada"][:10]), o["km_entrada"], orden_id)


def anadir_en_garantia(conn: sqlite3.Connection, orden_id: int, de_orden_id: int, persona_id: int, descripcion: str,
                       motivo: str, tipo: str = "mano_obra", mano_obra_decimas: int | None = None, cantidad: int = 1,
                       momento: datetime | None = None) -> int:
    """Un trabajo en garantía de una reparación anterior de este coche: a 0 €, con la orden y el motivo. Va al
    presupuesto como cualquier otro trabajo y el cliente lo acepta igual (art. 14.5)."""
    momento = _cuando(momento)
    motivo = " ".join((motivo or "").split())
    if not 3 <= len(motivo) <= 300:
        raise DatoNoValido("Escribe el motivo de la garantía (de 3 a 300 caracteres): qué falló de lo reparado.")
    with transaccion(conn):
        vigentes = {g["orden_id"]: g for g in de_orden(conn, orden_id)}
        if de_orden_id not in vigentes:
            raise DatoNoValido("Esa reparación no está en garantía con el día y los kilómetros con que ha entrado el "
                               "coche (o no es de este coche).")
        g = vigentes[de_orden_id]
        texto = " ".join((descripcion or "").split())
        if not texto:
            raise DatoNoValido("Escribe qué se hace en garantía.")
        tid = pt.anadir_trabajo(conn, orden_id, persona_id, tipo=tipo, descripcion=f"En garantía de {g['numero']}: "
                                f"{texto}"[:300], mano_obra_decimas=mano_obra_decimas, cantidad=cantidad,
                                precio_unit_cent=0, momento=momento)
        conn.execute("INSERT INTO orden_trabajo_garantia (trabajo_id, de_orden_id, motivo, persona_id, creado)"
                     " VALUES (?, ?, ?, ?, ?)", (tid, de_orden_id, motivo, persona_id,
                                                 momento.isoformat(timespec="seconds")))
        return tid


def trabajos_en_garantia(conn: sqlite3.Connection, orden_id: int) -> dict[int, dict]:
    return {f["trabajo_id"]: dict(f) for f in conn.execute(
        "SELECT x.trabajo_id, x.motivo, o.numero AS de_orden FROM orden_trabajo_garantia x"
        " JOIN orden_trabajo t ON t.id = x.trabajo_id JOIN orden o ON o.id = x.de_orden_id WHERE t.orden_id = ?",
        (orden_id,))}


# --- Estancia (TA16) --------------------------------------------------------------------------------------------------

def avisar(conn: sqlite3.Connection, orden_id: int, motivo: str, persona_id: int, medio: str, nota: str | None = None,
           momento: datetime | None = None) -> int:
    """Apunta que se ha avisado al cliente para que decida el presupuesto o recoja el coche. No envía nada."""
    momento = _cuando(momento)
    if motivo not in MOTIVOS_AVISO:
        raise DatoNoValido("El aviso es para que decida el presupuesto o para que recoja el coche.")
    if medio not in MEDIOS:
        raise DatoNoValido("Di cómo se avisó: en persona, por teléfono, por correo o por mensaje.")
    nota = " ".join((nota or "").split()) or None
    if nota and len(nota) > 300:
        raise DatoNoValido("La nota va hasta 300 caracteres.")
    with transaccion(conn):
        o = pt._orden(conn, orden_id)
        if motivo == "decidir" and not (o["estado"] == "esperando_aceptacion" and pt._presentado(conn, orden_id)):
            raise DatoNoValido("Se avisa para decidir con el presupuesto presentado y sin decidir.")
        if motivo == "recoger":
            from .orden_taller import puede_entregarse
            ok, porque, _ = puede_entregarse(conn, orden_id, momento.date())
            if not ok:
                raise DatoNoValido(f"Todavía no se puede recoger: {porque}")
        return conn.execute("INSERT INTO orden_aviso (orden_id, motivo, medio, nota, avisado_en, persona_id)"
                            " VALUES (?, ?, ?, ?, ?, ?)",
                            (orden_id, motivo, medio, nota, momento.isoformat(timespec="seconds"),
                             persona_id)).lastrowid


def _fin(conn: sqlite3.Connection, orden_id: int, motivo: str, desde: str) -> str | None:
    if motivo == "decidir":
        f = conn.execute("SELECT MIN(decidido_en) FROM orden_presupuesto WHERE orden_id = ? AND estado IN"
                         " ('aceptado', 'rechazado') AND decidido_en >= ?", (orden_id, desde)).fetchone()[0]
    else:
        f = conn.execute("SELECT entregado_en FROM orden_entrega WHERE orden_id = ?", (orden_id,)).fetchone()
        f = f[0] if f else None
    return f


def estancia(conn: sqlite3.Connection, orden_id: int, dia: date | None = None) -> dict:
    """Por cada aviso (el último de cada motivo): hasta cuándo no corre la estancia, los días que pasan y el cargo
    **propuesto**. Nunca se cobra solo: es una propuesta para quien cobra."""
    dia = dia or date.today()
    a = ajustes(conn)
    avisos = [dict(f) for f in conn.execute(
        "SELECT x.*, p.nombre AS quien FROM orden_aviso x JOIN persona p ON p.id = x.persona_id WHERE x.orden_id = ?"
        " ORDER BY x.id", (orden_id,))]
    tramos = []
    for motivo in MOTIVOS_AVISO:
        ultimo = next((x for x in reversed(avisos) if x["motivo"] == motivo), None)
        if not ultimo:
            continue
        t = {"motivo": motivo, "motivo_texto": MOTIVOS_AVISO[motivo], "avisado_en": ultimo["avisado_en"],
             "medio_texto": MEDIOS[ultimo["medio"]], "quien": ultimo["quien"], "libre_hasta": None, "dias": None,
             "propuesta_cent": None}
        fin = _fin(conn, orden_id, motivo, ultimo["avisado_en"])
        t["terminado_en"] = fin
        if a["estancia_dias_habiles"]:
            libre = pt.sumar_habiles(conn, date.fromisoformat(ultimo["avisado_en"][:10]), a["estancia_dias_habiles"])
            hasta = date.fromisoformat(fin[:10]) if fin else dia
            t["libre_hasta"] = libre.isoformat()
            t["dias"] = max(0, (hasta - libre).days)
            if a["estancia_precio_dia_cent"] is not None:
                t["propuesta_cent"] = t["dias"] * a["estancia_precio_dia_cent"]
        tramos.append(t)
    dias = sum(t["dias"] or 0 for t in tramos)
    propuesta = sum(t["propuesta_cent"] or 0 for t in tramos) if any(t["propuesta_cent"] is not None
                                                                     for t in tramos) else None
    return {"avisos": avisos, "tramos": tramos, "dias": dias, "propuesta_cent": propuesta,
            "con_plazo": bool(a["estancia_dias_habiles"]), "se_cobra_solo": False, "aviso_norma": NO_LEIDO}

