"""Conversaciones inventadas para la demo del recepcionista (C1). Las contesta el recepcionista de verdad, con la agenda
de la demo: aquí solo está lo que escribe cada cliente."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta

from . import recepcionista

NUEVA = ("Noa Prado Ejemplo", "600000181")


def _charla(conn: sqlite3.Connection, modulos: list[str], cuando: datetime, telefono: str | None, *textos: str) -> dict:
    cid = recepcionista.empieza(conn, modulos, telefono, cuando)
    v = recepcionista.ver(conn, cid)
    for i, texto in enumerate(textos, 1):
        if v["estado"] == "terminada":
            break
        v = recepcionista.recibe(conn, cid, texto, modulos, cuando + timedelta(seconds=40 * i))
    return v


def _con_cita(conn: sqlite3.Connection, ahora: datetime, cuantas: int) -> list[sqlite3.Row]:
    """Clientes de la demo con una sola cita pendiente, a más de dos días vista y sin cobrar."""
    return conn.execute(
        "SELECT cl.telefono, ci.inicio FROM cita ci JOIN cliente cl ON cl.id = ci.cliente_id"
        " WHERE ci.estado = 'pendiente' AND ci.inicio > :desde AND cl.telefono IS NOT NULL"
        " AND NOT EXISTS (SELECT 1 FROM linea_ticket l WHERE l.cita_id = ci.id)"
        " AND (SELECT COUNT(*) FROM cliente x WHERE x.telefono = cl.telefono) = 1"
        " AND (SELECT COUNT(*) FROM cita o WHERE o.cliente_id = cl.id AND o.estado = 'pendiente' AND"
        " o.inicio > :ayer) = 1"
        " ORDER BY ci.inicio, ci.id LIMIT :cuantas",
        {"desde": (ahora + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M"), "cuantas": cuantas,
         "ayer": (ahora - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")}).fetchall()


def crear(conn: sqlite3.Connection, modulos: list[str], ahora: datetime | None = None) -> None:
    ahora = (ahora or datetime.now()).replace(second=0, microsecond=0)
    recepcionista.poner(conn, modulos, ahora - timedelta(days=20))
    ayer = (ahora - timedelta(days=1)).replace(hour=22, minute=14)
    tarde = (ahora - timedelta(days=1)).replace(hour=23, minute=2)
    servicio = conn.execute("SELECT s.nombre FROM servicio s WHERE s.activo = 1 AND s.solo_caja = 0 AND s.quirofano = 0"
                            " ORDER BY s.id").fetchone()["nombre"]
    # Un recado ya atendido, para que se vea cómo queda.
    v = _charla(conn, modulos, ahora - timedelta(days=2, hours=1), None, "quiero hablar con una persona",
                "Es por una factura de noviembre", "Marcos Vidal Ejemplo 600 000 182")
    encargada = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion' AND activa = 1").fetchone()
    if encargada and v["recados"]:
        recepcionista.atender(conn, v["recados"][0]["id"], encargada["id"], "Le he mandado la factura por correo.",
                              ahora - timedelta(days=2))
    # De noche, con el centro cerrado: para eso está.
    nombre, telefono = NUEVA
    animales = "animales" in modulos
    _charla(conn, modulos, ayer, None, f"Hola, quería cita para {servicio.lower()} por la tarde", "la primera",
            f"{nombre}, {telefono}", *([] if animales else ["sí", "gracias"]))
    suyas = _con_cita(conn, ahora, 3)
    if suyas:
        _charla(conn, modulos, tarde, suyas[0]["telefono"], "¿Cuándo tengo cita?", "Gracias")
    if len(suyas) > 1:
        _charla(conn, modulos, ahora - timedelta(hours=1), suyas[1]["telefono"], "No puedo ir a la cita", "Cambiarla",
                "lo antes posible", "2", "sí")
    if len(suyas) > 2:
        _charla(conn, modulos, ahora - timedelta(minutes=48), suyas[2]["telefono"], "Quiero anular mi cita",
                "sí, anularla")
    if "ordenes" in modulos:
        for estado, hace in (("listo", 40), ("esperando_piezas", 32)):
            o = conn.execute("SELECT c.telefono FROM orden o JOIN cliente c ON c.id = o.cliente_id"
                             " WHERE o.estado = ? AND c.telefono IS NOT NULL ORDER BY o.id LIMIT 1",
                             (estado,)).fetchone()
            if o:
                _charla(conn, modulos, ahora - timedelta(minutes=hace), o["telefono"], "¿Cómo va mi coche?")
        _charla(conn, modulos, ahora - timedelta(minutes=9), None, "El coche no frena bien, ¿puedo ir así?",
                "Rosa Gil Ejemplo, 600000183")
    else:
        _charla(conn, modulos, ahora - timedelta(minutes=25), None, "¿Eres un robot?", "¿A qué hora abrís el sábado?")
        _charla(conn, modulos, ahora - timedelta(minutes=9), None,
                "Quiero poner una queja: me habéis cobrado dos veces",
                "Rosa Gil Ejemplo, 600000183")
