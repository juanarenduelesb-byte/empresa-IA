"""Ficha técnica de color (peluquería): la fórmula de cada visita para poder repetirla.

Marca y tono son obligatorios; el resto (oxidante, proporción, tiempo, zona y resultado) es opcional. Si se
indica la cita, tiene que ser del mismo cliente y no estar anulada; la fecha es la de la cita.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime

from .errores import DatoNoValido, NoEncontrado

CORTOS = {"zona": 60, "marca": 60, "tono": 60, "oxidante": 30, "proporcion": 30}
MAX_RESULTADO = 500


def registrar(
    conn: sqlite3.Connection,
    cliente_id: int,
    persona_id: int,
    marca: str,
    tono: str,
    fecha: str | None = None,
    cita_id: int | None = None,
    zona: str | None = None,
    oxidante: str | None = None,
    proporcion: str | None = None,
    tiempo_min: int | None = None,
    resultado: str | None = None,
) -> int:
    textos = {"zona": zona, "marca": marca, "tono": tono, "oxidante": oxidante, "proporcion": proporcion}
    for clave, valor in textos.items():
        if valor is not None and (not isinstance(valor, str) or len(valor) > CORTOS[clave]):
            raise DatoNoValido(f"«{clave}» tiene como mucho {CORTOS[clave]} caracteres.")
    if not (marca or "").strip() or not (tono or "").strip():
        raise DatoNoValido("La fórmula necesita al menos la marca y el tono.")
    if resultado is not None and len(resultado) > MAX_RESULTADO:
        raise DatoNoValido(f"El resultado tiene como mucho {MAX_RESULTADO} caracteres.")
    if tiempo_min is not None and (isinstance(tiempo_min, bool) or not 1 <= tiempo_min <= 240):
        raise DatoNoValido("El tiempo de exposición va de 1 a 240 minutos.")
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    if cita_id is not None:
        cita = conn.execute("SELECT cliente_id, inicio, estado FROM cita WHERE id = ?", (cita_id,)).fetchone()
        if not cita:
            raise NoEncontrado(f"No existe la cita {cita_id}.")
        if cita["cliente_id"] != cliente_id:
            raise DatoNoValido("La cita es de otro cliente.")
        if cita["estado"] == "anulada":
            raise DatoNoValido("La cita está anulada.")
        fecha = cita["inicio"][:10]
    try:
        fecha = date.fromisoformat(fecha).isoformat() if fecha else date.today().isoformat()
    except ValueError:
        raise DatoNoValido("La fecha va en formato AAAA-MM-DD.") from None
    return conn.execute(
        "INSERT INTO formula_color (cliente_id, cita_id, persona_id, fecha, zona, marca, tono, oxidante, proporcion,"
        " tiempo_min, resultado, creado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (cliente_id, cita_id, persona_id, fecha, zona, marca.strip(), tono.strip(), oxidante, proporcion,
         tiempo_min, resultado, datetime.now().isoformat(timespec="seconds")),
    ).lastrowid


def de_cliente(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    """Fórmulas del cliente, la última primero (la que se suele repetir)."""
    return [dict(f) for f in conn.execute(
        "SELECT f.id, f.fecha, f.cita_id, f.zona, f.marca, f.tono, f.oxidante, f.proporcion, f.tiempo_min,"
        " f.resultado, p.nombre AS persona FROM formula_color f JOIN persona p ON p.id = f.persona_id"
        " WHERE f.cliente_id = ? ORDER BY f.fecha DESC, f.id DESC", (cliente_id,))]
