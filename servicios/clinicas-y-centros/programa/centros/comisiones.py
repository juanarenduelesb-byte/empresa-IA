"""Comisiones por persona sobre servicios y venta de producto.

Cada línea de ticket guarda la persona que hizo el servicio o vendió el producto y su porcentaje en ese momento
(`comision_bp`, en puntos básicos: 1000 = 10 %). Los bonos vendidos cuentan como servicio; la sesión gastada
de un bono vale 0 € en su ticket y no vuelve a generar comisión (ya la generó la venta del bono). Los tickets
anulados no cuentan.

Redondeo: la base se suma por persona, tipo y porcentaje, y la comisión se redondea al céntimo (la mitad hacia
arriba) una vez por grupo, no por línea, para que diez líneas de 0,05 € no se pierdan por el camino.
"""

from __future__ import annotations

import sqlite3
from datetime import date

from .errores import DatoNoValido


def _redondeo(base_cent: int, bp: int) -> int:
    return (base_cent * bp + 5000) // 10000


def calcular(conn: sqlite3.Connection, desde: str, hasta: str, persona_id: int | None = None) -> list[dict]:
    """Comisiones de cada persona entre dos días (incluidos), en céntimos."""
    try:
        d, h = date.fromisoformat(desde), date.fromisoformat(hasta)
    except (TypeError, ValueError):
        raise DatoNoValido("Las fechas van en formato AAAA-MM-DD.") from None
    if h < d:
        raise DatoNoValido("La fecha final es anterior a la inicial.")
    filtro, args = "", [d.isoformat(), h.isoformat()]
    if persona_id is not None:
        filtro, args = " AND l.persona_id = ?", [*args, persona_id]
    grupos = conn.execute(
        "SELECT l.persona_id, p.nombre, CASE WHEN l.tipo = 'producto' THEN 'productos' ELSE 'servicios' END AS clase,"
        " COALESCE(l.comision_bp, 0) AS bp, SUM(l.total_cent) AS base"
        " FROM linea_ticket l JOIN ticket t ON t.id = l.ticket_id JOIN persona p ON p.id = l.persona_id"
        " WHERE t.anulado = 0 AND substr(t.fecha, 1, 10) BETWEEN ? AND ?" + filtro +
        " GROUP BY l.persona_id, clase, bp ORDER BY p.nombre", args)
    por_persona: dict[int, dict] = {}
    for g in grupos:
        r = por_persona.setdefault(g["persona_id"], {
            "persona_id": g["persona_id"], "persona": g["nombre"], "base_servicios_cent": 0,
            "comision_servicios_cent": 0, "base_productos_cent": 0, "comision_productos_cent": 0})
        r[f"base_{g['clase']}_cent"] += g["base"]
        r[f"comision_{g['clase']}_cent"] += _redondeo(g["base"], g["bp"])
    for r in por_persona.values():
        r["total_cent"] = r["comision_servicios_cent"] + r["comision_productos_cent"]
    return sorted(por_persona.values(), key=lambda r: r["persona"])
