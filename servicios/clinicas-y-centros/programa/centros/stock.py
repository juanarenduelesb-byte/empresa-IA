"""Stock de productos: entradas, ajustes por recuento y aviso de mínimo.

Las ventas descuentan el stock en `caja.cobrar` y dejan su movimiento. Aquí van las entradas (llega un pedido)
y los ajustes (se cuenta la estantería y no cuadra). Cada movimiento queda apuntado y no se cambia ni se borra.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

MAX_NOTA = 300


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _producto(conn: sqlite3.Connection, producto_id: int) -> sqlite3.Row:
    fila = conn.execute("SELECT * FROM producto WHERE id = ?", (producto_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el producto {producto_id}.")
    return fila


def _nota(nota: str | None) -> str | None:
    if nota is not None and len(nota) > MAX_NOTA:
        raise DatoNoValido(f"La nota tiene como mucho {MAX_NOTA} caracteres.")
    return nota


def entrada(conn: sqlite3.Connection, producto_id: int, cantidad: int, persona_id: int,
            nota: str | None = None) -> int:
    """Suma `cantidad` unidades (llega mercancía). Devuelve el stock nuevo."""
    if not isinstance(cantidad, int) or isinstance(cantidad, bool) or not 1 <= cantidad <= 10000:
        raise DatoNoValido("La entrada es de 1 a 10.000 unidades.")
    with transaccion(conn):
        p = _producto(conn, producto_id)
        nuevo = p["stock"] + cantidad
        conn.execute("UPDATE producto SET stock = ? WHERE id = ?", (nuevo, producto_id))
        conn.execute(
            "INSERT INTO movimiento_stock (producto_id, cantidad, motivo, stock_despues, persona_id, nota, momento)"
            " VALUES (?, ?, 'entrada', ?, ?, ?, ?)", (producto_id, cantidad, nuevo, persona_id, _nota(nota), _ahora()))
    return nuevo


def ajuste(conn: sqlite3.Connection, producto_id: int, contado: int, persona_id: int,
           nota: str | None = None) -> int:
    """Deja el stock en lo `contado` y apunta la diferencia. Devuelve la diferencia (0 si cuadraba)."""
    if not isinstance(contado, int) or isinstance(contado, bool) or not 0 <= contado <= 100000:
        raise DatoNoValido("El recuento es un número de 0 a 100.000.")
    if not (nota or "").strip():
        raise DatoNoValido("Un ajuste de stock necesita una nota (por ejemplo, «rotura» o «recuento mensual»).")
    with transaccion(conn):
        p = _producto(conn, producto_id)
        diferencia = contado - p["stock"]
        if diferencia:
            conn.execute("UPDATE producto SET stock = ? WHERE id = ?", (contado, producto_id))
            conn.execute(
                "INSERT INTO movimiento_stock (producto_id, cantidad, motivo, stock_despues, persona_id, nota,"
                " momento) VALUES (?, ?, 'ajuste', ?, ?, ?, ?)",
                (producto_id, diferencia, contado, persona_id, _nota(nota), _ahora()))
    return diferencia


def bajo_minimo(conn: sqlite3.Connection) -> list[dict]:
    """Productos activos con el stock en el mínimo o por debajo, y cuánto falta para volver al mínimo."""
    return [dict(f) for f in conn.execute(
        "SELECT id, nombre, stock, stock_minimo, MAX(stock_minimo - stock, 0) AS faltan FROM producto"
        " WHERE activo = 1 AND stock_minimo > 0 AND stock <= stock_minimo ORDER BY stock - stock_minimo, nombre")]


def movimientos(conn: sqlite3.Connection, producto_id: int, limite: int = 100) -> list[dict]:
    _producto(conn, producto_id)
    return [dict(f) for f in conn.execute(
        "SELECT m.id, m.cantidad, m.motivo, m.stock_despues, m.nota, m.momento, m.ticket_id, p.nombre AS persona"
        " FROM movimiento_stock m JOIN persona p ON p.id = m.persona_id WHERE m.producto_id = ?"
        " ORDER BY m.id DESC LIMIT ?", (producto_id, max(1, min(limite, 500))))]
