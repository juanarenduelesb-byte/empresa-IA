"""Bonos de N sesiones de un servicio: venta y descuento de una sesión por cita o desde la caja.

Reglas: el bono es del cliente (el de la cita, o el del ticket si se gasta sin cita) y del mismo servicio (o de
uno que gasta sus sesiones, `servicio.bono_servicio_id`: la consulta online de nutrición gasta el bono de
«Revisión»); no
está caducado ese día ni anulado; le quedan sesiones; y una cita solo descuenta una vez (`bono_uso.cita_id` es
único). Una cita anulada no descuenta. Si el ticket que gastó la sesión se anula, la sesión vuelve al bono.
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
    if caduca is not None:
        try:
            fin = date.fromisoformat(caduca)
        except ValueError:
            raise DatoNoValido("La caducidad del bono no es una fecha válida.") from None
        if fin < date.fromisoformat(vendido[:10]):
            raise DatoNoValido("El bono caducaría antes de venderse.")
        caduca = fin.isoformat()  # se compara como texto: «20270201» no serviría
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


def vale_para(conn: sqlite3.Connection, servicio_del_bono: int, servicio_id: int) -> bool:
    """El servicio gasta sesiones del bono de otro (D4: la consulta online, del bono de «Revisión»)."""
    f = conn.execute("SELECT bono_servicio_id FROM servicio WHERE id = ?", (servicio_id,)).fetchone()
    return bool(f) and f["bono_servicio_id"] == servicio_del_bono


def restantes(conn: sqlite3.Connection, bono_id: int) -> int:
    fila = conn.execute("SELECT sesiones_total - sesiones_usadas AS r FROM bono WHERE id = ?", (bono_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el bono {bono_id}.")
    return fila["r"]


def descontar_sesion(
    conn: sqlite3.Connection,
    bono_id: int,
    cita_id: int | None = None,
    cliente_id: int | None = None,
    servicio_id: int | None = None,
    fecha: str | None = None,
) -> int:
    """Descuenta una sesión por la cita (o, sin cita, para el cliente y servicio que se dicen). Devuelve las
    sesiones que quedan. El uso queda en `bono_uso`; `caja.cobrar` le apunta después el ticket.

    No abre transacción propia: se llama desde `caja.cobrar`, que ya la tiene abierta, o dentro de una.
    """
    bono = conn.execute("SELECT * FROM bono WHERE id = ?", (bono_id,)).fetchone()
    if not bono:
        raise NoEncontrado(f"No existe el bono {bono_id}.")
    if bono["anulado"]:
        raise BonoNoValido("Ese bono está anulado.")
    if cita_id is not None:
        cita = conn.execute("SELECT * FROM cita WHERE id = ?", (cita_id,)).fetchone()
        if not cita:
            raise NoEncontrado(f"No existe la cita {cita_id}.")
        if cita["estado"] == "anulada":
            raise BonoNoValido("Una cita anulada no descuenta sesiones.")
        cliente_id, servicio_id, fecha = cita["cliente_id"], cita["servicio_id"], cita["inicio"]
    elif cliente_id is None or servicio_id is None or fecha is None:
        raise DatoNoValido("Para gastar una sesión sin cita hacen falta el cliente, el servicio y la fecha.")
    if bono["cliente_id"] != cliente_id:
        raise BonoNoValido("El bono es de otro cliente.")
    if bono["servicio_id"] != servicio_id and not vale_para(conn, bono["servicio_id"], servicio_id):
        raise BonoNoValido("El bono es de otro servicio.")
    if bono["caduca"] is not None and fecha[:10] > bono["caduca"]:
        raise BonoNoValido(f"El bono caducó el {bono['caduca'][8:10]}/{bono['caduca'][5:7]}/{bono['caduca'][:4]}.")
    if cita_id is not None and conn.execute("SELECT 1 FROM bono_uso WHERE cita_id = ?", (cita_id,)).fetchone():
        raise BonoNoValido("Esa cita ya descontó una sesión.")
    cur = conn.execute(
        "UPDATE bono SET sesiones_usadas = sesiones_usadas + 1 WHERE id = ? AND sesiones_usadas < sesiones_total",
        (bono_id,),
    )
    if cur.rowcount != 1:
        raise BonoNoValido("Al bono no le quedan sesiones.")
    conn.execute("INSERT INTO bono_uso (bono_id, cita_id, fecha) VALUES (?, ?, ?)", (bono_id, cita_id, fecha))
    return restantes(conn, bono_id)


def devolver_sesiones_del_ticket(conn: sqlite3.Connection, ticket_id: int) -> int:
    """Devuelve a sus bonos las sesiones que gastó un ticket (al anularlo). Devuelve cuántas.

    Se borra el uso (así la cita puede volver a cobrarse); la prueba queda en el ticket anulado, cuyas líneas
    guardan el bono. No abre transacción propia: se llama desde `caja.anular`.
    """
    usos = conn.execute("SELECT id, bono_id FROM bono_uso WHERE ticket_id = ?", (ticket_id,)).fetchall()
    for u in usos:
        conn.execute("UPDATE bono SET sesiones_usadas = sesiones_usadas - 1 WHERE id = ?", (u["bono_id"],))
        conn.execute("DELETE FROM bono_uso WHERE id = ?", (u["id"],))
    return len(usos)
