"""VERI*FACTU: interfaz preparada y desactivada (C5).

Lo que falta y por qué: el formato de la huella encadenada y el contenido del QR los fija la AEAT en sus
especificaciones técnicas. La tanda nocturna del 03/12/2026 no pudo leerlas (la web de la AEAT no deja leerlas
de forma automática), así que no se ha escrito ningún formato de memoria. Hasta implementarlo con el documento
oficial delante y probarlo con sus ejemplos:

- `facturacion_config.verifactu_activo` solo admite 0 (lo impone la base de datos);
- `registrar` no escribe nada en `registro_facturacion` y `huella` y `datos_qr` fallan con un aviso claro;
- nada se envía a la AEAT.

Aunque se implemente, no se puede dar a clientes hasta tener la declaración responsable del productor.
"""

from __future__ import annotations

import sqlite3

from .errores import ErrorCentro

AVISO = "No apto para clientes hasta la declaración responsable."
PENDIENTE = (
    "VERI*FACTU no está implementado: falta leer la especificación oficial de la AEAT (huella encadenada y QR)."
)


class VerifactuNoDisponible(ErrorCentro):
    pass


def activo(conn: sqlite3.Connection) -> bool:
    return bool(conn.execute("SELECT verifactu_activo FROM facturacion_config").fetchone()[0])


def estado(conn: sqlite3.Connection) -> dict:
    return {"activo": activo(conn), "implementado": False, "aviso": AVISO, "pendiente": PENDIENTE,
            "envio_aeat": False}


def activar(conn: sqlite3.Connection) -> None:
    raise VerifactuNoDisponible(f"{PENDIENTE} {AVISO}")


def huella(registro: dict, huella_anterior: str | None) -> str:
    """Huella del registro de facturación según la especificación oficial (pendiente)."""
    raise VerifactuNoDisponible(PENDIENTE)


def datos_qr(factura: dict) -> str:
    """Contenido del QR de cotejo según la especificación oficial (pendiente)."""
    raise VerifactuNoDisponible(PENDIENTE)


def registrar(conn: sqlite3.Connection, factura_id: int, tipo: str = "alta") -> None:
    """Punto donde cada factura emitida dejará su registro encadenado. Desactivado: no hace nada."""
    if not activo(conn):
        return
    raise VerifactuNoDisponible(PENDIENTE)  # inalcanzable mientras la base solo admita verifactu_activo = 0
