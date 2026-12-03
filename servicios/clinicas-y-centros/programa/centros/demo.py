"""Centro inventado para enseñar el programa (`python -m centros --demo`). Todo es ficticio.

Los PIN de la demo se imprimen en la consola al arrancar: no son secretos porque la base de la demo es de
usar y tirar y solo lleva datos inventados.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

from . import agenda, perfiles
from .clientes import crear_cliente

EQUIPO_DEMO = [
    {"nombre": "Admin Demo", "rol": "admin", "pin": "2580", "tiene_agenda": False},
    {"nombre": "Recepción Demo", "rol": "recepcion", "pin": "3691", "tiene_agenda": False},
    {"nombre": "Profesional Uno", "rol": "profesional", "pin": "4826", "comision_servicios_bp": 1000},
    {"nombre": "Profesional Dos", "rol": "profesional", "pin": "7395", "comision_servicios_bp": 1000},
]

CLIENTES_DEMO = [
    ("Cliente", "Inventado Uno", "600000001"),
    ("Cliente", "Inventado Dos", "600000002"),
    ("Cliente", "Inventado Tres", "600000003"),
    ("Cliente", "Inventado Cuatro", "600000004"),
    ("Cliente", "Inventado Cinco", "600000005"),
]

NOMBRES_DEMO = {
    "peluqueria": "Peluquería Demo (inventada)",
    "estetica": "Centro de Estética Demo (inventado)",
    "dental": "Clínica Dental Demo (inventada)",
}


def siguiente_dia_abierto(conn: sqlite3.Connection, desde: date) -> date:
    for d in range(8):
        dia = desde + timedelta(days=d)
        if agenda.tramos_del_dia(conn, dia):
            return dia
    return desde


def crear_demo(conn: sqlite3.Connection, sector: str = "peluqueria", hoy: date | None = None) -> dict:
    """Da de alta el centro de la demo con equipo, clientes, stock y unas citas. Devuelve un resumen."""
    hoy = hoy or datetime.now().date()
    equipo = [perfiles.PersonaAlta(**p) for p in EQUIPO_DEMO]
    perfil = perfiles.iniciar_centro(conn, sector, NOMBRES_DEMO.get(sector, f"Centro demo ({sector})"), equipo)
    conn.execute("UPDATE producto SET stock = 10")
    clientes = [crear_cliente(conn, n, a, telefono=t) for n, a, t in CLIENTES_DEMO]
    profesionales = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    salas = [f["id"] for f in conn.execute("SELECT id FROM sala ORDER BY id")]
    servicios = [f["id"] for f in conn.execute("SELECT id FROM servicio ORDER BY id")]
    dia = siguiente_dia_abierto(conn, hoy)
    citas = 0
    for i, (hora, prof, sala) in enumerate([("10:00", 0, 0), ("10:00", 1, 1), ("11:30", 0, 0), ("12:00", 1, 1)]):
        hueco = agenda.primer_hueco(conn, servicios[i % len(servicios)], f"{dia.isoformat()}T{hora}",
                                    persona_id=profesionales[prof], sala_id=salas[sala % len(salas)])
        if hueco:
            agenda.crear_cita(conn, clientes[i], hueco.persona_id, servicios[i % len(servicios)], hueco.inicio,
                              sala_id=hueco.sala_id)
            citas += 1
    return {"sector": perfil.sector, "dia": dia.isoformat(), "citas": citas, "clientes": len(clientes),
            "equipo": [(p["nombre"], p["rol"], p["pin"]) for p in EQUIPO_DEMO]}
