"""Bonos de N sesiones de un servicio: venta y descuento de una sesión por cita.

Reglas: el bono es del cliente de la cita y del mismo servicio; no está caducado el día de la cita; le quedan
sesiones; y una cita solo descuenta una vez (`bono_uso.cita_id` es único). Una cita anulada no descuenta.
"""

from __future__ import annotations

import sqlite3
from datetime import date

from .errores import BonoNoValido, DatoNoValido, NoEncontrado


def crear_bono(
    conn: sqlite3.Connection,
    cliente_id: int,
    servicio_id: int,
    sesiones: int,
    precio_cent: int,
    vendido: str,
    caduca: str | None = None,
) -> int:
    """Da de alta el bono. No cobra: el cobro va por `caja.cobrar` con una línea de tipo «bono»."""
    if sesiones <= 0:
        raise DatoNoValido("Un bono tiene al menos una sesión.")
    if precio_cent < 0:
        raise DatoNoValido("El precio no puede ser negativo.")
    if caduca is not None and date.fromisoformat(caduca) < date.fromisoformat(vendido[:10]):
        raise DatoNoValido("El bono caducaría antes de venderse.")
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    if not conn.execute("SELECT 1 FROM servicio WHERE id = ?", (servicio_id,)).fetchone():
        raise NoEncontrado(f"No existe el servicio {servicio_id}.")
    cur = conn.execute(
        "INSERT INTO bono (cliente_id, servicio_id, sesiones_total, precio_cent, vendido, caduca)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (cliente_id, servicio_id, sesiones, precio_cent, vendido, caduca),
    )
    return cur.lastrowid


def restantes(conn: sqlite3.Connection, bono_id: int) -> int:
    fila = conn.execute("SELECT sesiones_total - sesiones_usadas AS r FROM bono WHERE id = ?", (bono_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el bono {bono_id}.")
    return fila["r"]


def descontar_sesion(conn: sqlite3.Connection, bono_id: int, cita_id: int) -> int:
    """Descuenta una sesión por la cita. Devuelve las sesiones que quedan.

    No abre transacción propia: se llama desde `caja.cobrar`, que ya la tiene abierta, o dentro de una.
    """
    bono = conn.execute("SELECT * FROM bono WHERE id = ?", (bono_id,)).fetchone()
    if not bono:
        raise NoEncontrado(f"No existe el bono {bono_id}.")
    cita = conn.execute("SELECT * FROM cita WHERE id = ?", (cita_id,)).fetchone()
    if not cita:
        raise NoEncontrado(f"No existe la cita {cita_id}.")
    if cita["estado"] == "anulada":
        raise BonoNoValido("Una cita anulada no descuenta sesiones.")
    if bono["cliente_id"] != cita["cliente_id"]:
        raise BonoNoValido("El bono es de otro cliente.")
    if bono["servicio_id"] != cita["servicio_id"]:
        raise BonoNoValido("El bono es de otro servicio.")
    if bono["caduca"] is not None and cita["inicio"][:10] > bono["caduca"]:
        raise BonoNoValido(f"El bono caducó el {bono['caduca']}.")
    if conn.execute("SELECT 1 FROM bono_uso WHERE cita_id = ?", (cita_id,)).fetchone():
        raise BonoNoValido("Esa cita ya descontó una sesión.")
    cur = conn.execute(
        "UPDATE bono SET sesiones_usadas = sesiones_usadas + 1 WHERE id = ? AND sesiones_usadas < sesiones_total",
        (bono_id,),
    )
    if cur.rowcount != 1:
        raise BonoNoValido("Al bono no le quedan sesiones.")
    conn.execute("INSERT INTO bono_uso (bono_id, cita_id, fecha) VALUES (?, ?, ?)", (bono_id, cita_id, cita["inicio"]))
    return restantes(conn, bono_id)
