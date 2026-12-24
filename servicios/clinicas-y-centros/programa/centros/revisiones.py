"""Próxima revisión y su recordatorio (nutrición, NU4; sirve a cualquier sector con el módulo «revisiones»).

En cada consulta, la profesional apunta cuándo le toca volver al cliente («en 3 semanas») o recepción lo apunta
al cobrar. Vale la última; quitarla es apuntar una vacía. Nada se cambia ni se borra.

El aviso «revision» (`avisos.py`) se prepara `dias` antes de la fecha (3 por defecto) para quien **no tiene
ninguna cita después de que se apuntara la revisión** (ni pendiente ni hecha): si ya ha pedido hueco o ya ha
vuelto, no se le molesta. Como el recordatorio de la víspera, es parte del servicio y no pide aceptar
comunicaciones comerciales (hipótesis: que lo confirme el abogado antes de vender). Una revisión que pasó hace
más de `CADUCA_DIAS` sin aviso preparado ya no se avisa (alguien que dejó de venir no es una revisión).
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

from .errores import DatoNoValido, NoEncontrado

SEMANAS = (1, 2, 3, 4, 6, 8, 12)  # los botones rápidos de la pantalla
CADUCA_DIAS = 30


def apuntar(conn: sqlite3.Connection, cliente_id: int, persona_id: int, para_dia: str | None,
            con_persona_id: int | None = None, nota: str | None = None, momento: datetime | None = None,
            hoy: date | None = None) -> int:
    """Apunta la próxima revisión (o la quita con `para_dia=None`). Devuelve su id."""
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    momento = momento or datetime.now()
    hoy = hoy or momento.date()
    if para_dia:
        try:
            dia = date.fromisoformat(para_dia)
        except ValueError:
            raise DatoNoValido("La fecha de la revisión va así: 2027-03-01.") from None
        if dia <= hoy:
            raise DatoNoValido("La próxima revisión es una fecha a partir de mañana.")
        if dia > hoy + timedelta(days=730):
            raise DatoNoValido("La próxima revisión es como mucho dentro de dos años.")
        para_dia = dia.isoformat()
    else:
        para_dia = None
        if not actual(conn, cliente_id):
            raise DatoNoValido("Este cliente no tiene ninguna revisión prevista.")
    if con_persona_id is not None:
        p = conn.execute("SELECT tiene_agenda, activa FROM persona WHERE id = ?", (con_persona_id,)).fetchone()
        if not p or not p["tiene_agenda"] or not p["activa"]:
            raise DatoNoValido("La revisión es con alguien del equipo que tiene agenda.")
    nota = (nota or "").strip() or None
    if nota and len(nota) > 200:
        raise DatoNoValido("La nota de la revisión tiene como mucho 200 caracteres.")
    return conn.execute(
        "INSERT INTO revision (cliente_id, persona_id, con_persona_id, momento, para_dia, nota)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (cliente_id, persona_id, con_persona_id if para_dia else None, momento.isoformat(timespec="seconds"),
         para_dia, nota if para_dia else None)).lastrowid


def _cita_despues(conn: sqlite3.Connection, cliente_id: int, momento: str) -> sqlite3.Row | None:
    """Primera cita (pendiente o hecha) de un día posterior al que se apuntó la revisión: la consulta de ese mismo
    día, en la que se apunta, no la cubre."""
    return conn.execute(
        "SELECT ci.id, ci.inicio, ci.estado, se.nombre AS servicio, pe.nombre AS persona FROM cita ci"
        " JOIN servicio se ON se.id = ci.servicio_id JOIN persona pe ON pe.id = ci.persona_id"
        " WHERE ci.cliente_id = ? AND ci.estado IN ('pendiente', 'hecha') AND substr(ci.inicio, 1, 10) > ?"
        " ORDER BY ci.inicio LIMIT 1", (cliente_id, momento[:10])).fetchone()


def actual(conn: sqlite3.Connection, cliente_id: int) -> dict | None:
    """La revisión prevista que vale (la última apuntada), con la cita que la cubre si ya la tiene."""
    r = conn.execute(
        "SELECT r.*, pe.nombre AS apuntada_por, cp.nombre AS con_persona FROM revision r"
        " JOIN persona pe ON pe.id = r.persona_id LEFT JOIN persona cp ON cp.id = r.con_persona_id"
        " WHERE r.cliente_id = ? ORDER BY r.momento DESC, r.id DESC LIMIT 1", (cliente_id,)).fetchone()
    if not r or not r["para_dia"]:
        return None
    cita = _cita_despues(conn, cliente_id, r["momento"])
    return {**dict(r), "cita": dict(cita) if cita else None}


def por_avisar(conn: sqlite3.Connection, hoy: date, dias: int) -> list[dict]:
    """Revisiones vigentes cuya fecha cae en los próximos `dias` (o pasó hace poco) y sin cita después."""
    hasta = (hoy + timedelta(days=dias)).isoformat()
    desde = (hoy - timedelta(days=CADUCA_DIAS)).isoformat()
    filas = conn.execute(
        "SELECT r.id AS revision_id, r.momento, r.para_dia, cp.nombre AS con_persona, cl.* FROM revision r"
        " JOIN cliente cl ON cl.id = r.cliente_id LEFT JOIN persona cp ON cp.id = r.con_persona_id"
        " WHERE r.para_dia IS NOT NULL AND r.para_dia <= ? AND r.para_dia >= ?"
        " AND r.id = (SELECT u.id FROM revision u WHERE u.cliente_id = r.cliente_id"
        "             ORDER BY u.momento DESC, u.id DESC LIMIT 1)"
        " ORDER BY r.para_dia, r.id", (hasta, desde)).fetchall()
    return [dict(f) for f in filas if _cita_despues(conn, f["id"], f["momento"]) is None]
