"""Clientes del centro: alta básica. La ficha de cada sector (campos del perfil) va en `ficha` como JSON."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime

from .errores import DatoNoValido


def crear_cliente(
    conn: sqlite3.Connection,
    nombre: str,
    apellidos: str | None = None,
    telefono: str | None = None,
    email: str | None = None,
    fecha_nacimiento: str | None = None,
    acepta_comunicaciones: bool = False,
    avisos: str | None = None,
    ficha: dict | None = None,
) -> int:
    if not nombre or not nombre.strip():
        raise DatoNoValido("El cliente necesita al menos un nombre.")
    cur = conn.execute(
        "INSERT INTO cliente (nombre, apellidos, telefono, email, fecha_nacimiento, acepta_comunicaciones, avisos,"
        " ficha, creado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (nombre.strip(), apellidos, telefono, email, fecha_nacimiento, int(acepta_comunicaciones), avisos,
         json.dumps(ficha or {}, ensure_ascii=False), datetime.now().isoformat(timespec="seconds")),
    )
    return cur.lastrowid
