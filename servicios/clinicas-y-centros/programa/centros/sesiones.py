"""Notas de cada sesión: qué se hizo, en qué zona, con qué ajustes y cómo respondió. En estética, la piel; en
fisio son la evolución de la historia clínica, con la escala de dolor de 0 a 10.

Las escribe y las lee el equipo que atiende (dirección y profesionales); recepción no, porque pueden llevar
datos de salud. No se cambian ni se borran (disparadores en la base): para corregir una nota se escribe otra
que apunta a la que corrige, y la ficha enseña las dos.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from .errores import DatoNoValido, NoEncontrado

MAX_TEXTO, MAX_ZONA, MAX_AJUSTES = 2000, 60, 300


def _limpio(valor: str | None, nombre: str, maximo: int, obligatorio: bool = False) -> str | None:
    valor = " ".join((valor or "").split()) if nombre != "la nota" else (valor or "").strip()
    if not valor:
        if obligatorio:
            raise DatoNoValido(f"Escribe {nombre}.")
        return None
    if len(valor) > maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} tiene como mucho {maximo} caracteres.")
    return valor


def escribir(conn: sqlite3.Connection, cliente_id: int, persona_id: int, texto: str, cita_id: int | None = None,
             zona: str | None = None, ajustes: str | None = None, corrige_id: int | None = None,
             momento: datetime | None = None, dolor: int | None = None) -> int:
    if dolor is not None and not (isinstance(dolor, int) and 0 <= dolor <= 10):
        raise DatoNoValido("La escala de dolor va de 0 (nada) a 10 (el peor imaginable).")
    texto = _limpio(texto, "la nota", MAX_TEXTO, obligatorio=True)
    zona = _limpio(zona, "la zona", MAX_ZONA)
    ajustes = _limpio(ajustes, "los ajustes", MAX_AJUSTES)
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    if cita_id is not None:
        cita = conn.execute("SELECT cliente_id, estado FROM cita WHERE id = ?", (cita_id,)).fetchone()
        if not cita:
            raise NoEncontrado(f"No existe la cita {cita_id}.")
        if cita["cliente_id"] != cliente_id:
            raise DatoNoValido("Esa cita es de otro cliente.")
        if cita["estado"] in ("anulada", "no_vino"):
            raise DatoNoValido("Esa cita no se hizo: no lleva nota de sesión.")
    if corrige_id is not None:
        otra = conn.execute("SELECT cliente_id FROM nota_sesion WHERE id = ?", (corrige_id,)).fetchone()
        if not otra:
            raise NoEncontrado(f"No existe la nota {corrige_id}.")
        if otra["cliente_id"] != cliente_id:
            raise DatoNoValido("La nota que corriges es de otro cliente.")
        if conn.execute("SELECT 1 FROM nota_sesion WHERE corrige_id = ?", (corrige_id,)).fetchone():
            raise DatoNoValido("Esa nota ya está corregida: corrige la última.")
    return conn.execute(
        "INSERT INTO nota_sesion (cliente_id, cita_id, persona_id, momento, zona, ajustes, texto, corrige_id, dolor)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (cliente_id, cita_id, persona_id, (momento or datetime.now()).isoformat(timespec="seconds"), zona,
         ajustes, texto, corrige_id, dolor)).lastrowid


def de_cliente(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    """Notas del cliente, la más reciente primero, con el servicio y el día de su cita y si alguien la corrigió."""
    notas = [dict(f) for f in conn.execute(
        "SELECT n.id, n.cita_id, n.momento, n.zona, n.ajustes, n.texto, n.corrige_id, n.dolor, p.nombre AS persona,"
        " ci.inicio AS cita_inicio, se.nombre AS servicio, sa.nombre AS sala"
        " FROM nota_sesion n JOIN persona p ON p.id = n.persona_id LEFT JOIN cita ci ON ci.id = n.cita_id"
        " LEFT JOIN servicio se ON se.id = ci.servicio_id LEFT JOIN sala sa ON sa.id = ci.sala_id"
        " WHERE n.cliente_id = ? ORDER BY COALESCE(ci.inicio, n.momento) DESC, n.id DESC", (cliente_id,))]
    corregidas = {n["corrige_id"]: n["id"] for n in notas if n["corrige_id"]}
    for n in notas:
        n["corregida_por"] = corregidas.get(n["id"])
    return notas


def citas_para_nota(conn: sqlite3.Connection, cliente_id: int, hasta: str) -> list[dict]:
    """Sesiones del cliente a las que se les puede poner nota: hechas o en curso, hasta `hasta`, las últimas 20."""
    return [dict(f) for f in conn.execute(
        "SELECT ci.id, ci.inicio, se.nombre AS servicio, EXISTS (SELECT 1 FROM nota_sesion n WHERE n.cita_id = ci.id)"
        " AS con_nota FROM cita ci JOIN servicio se ON se.id = ci.servicio_id WHERE ci.cliente_id = ?"
        " AND ci.estado NOT IN ('anulada', 'no_vino') AND ci.inicio <= ? ORDER BY ci.inicio DESC LIMIT 20",
        (cliente_id, hasta))]
