"""Sesiones por videollamada (psicología, PS2; la usa también nutrición).

Cada profesional pone el enlace de su sala de videollamada (una dirección fija de un servicio externo que el
centro ya use). Las citas de un servicio marcado como online lo llevan en la ficha de la cita, en el botón
«Entrar a la videollamada», en el WhatsApp de la cita y en el recordatorio de la víspera.

El programa no conecta con ningún servicio de videollamada ni crea salas: solo guarda y enseña el enlace.
Qué servicio usar (y su contrato de encargado del tratamiento) lo decide el centro: ver la guía de psicología.
"""

from __future__ import annotations

import re
import sqlite3

from .errores import DatoNoValido, NoEncontrado

_ENLACE = re.compile(r"https://[^\s<>\"'{}|\\^`]{4,292}")


def validar(enlace: str | None) -> str | None:
    """Una dirección https sin espacios, con un dominio. Vacío quita el enlace."""
    enlace = (enlace or "").strip()
    if not enlace:
        return None
    dominio = enlace[8:].split("/")[0].split("?")[0]
    if not _ENLACE.fullmatch(enlace) or "." not in dominio or "@" in dominio:
        raise DatoNoValido("El enlace de la videollamada es una dirección que empieza por https:// "
                           "(cópiala de tu sala fija del servicio de videollamada que uséis).")
    return enlace


def cambiar(conn: sqlite3.Connection, persona_id: int, enlace: str | None) -> str | None:
    p = conn.execute("SELECT tiene_agenda FROM persona WHERE id = ?", (persona_id,)).fetchone()
    if not p:
        raise NoEncontrado(f"No existe la persona {persona_id}.")
    limpio = validar(enlace)
    if limpio and not p["tiene_agenda"]:
        raise DatoNoValido("Solo quien tiene agenda atiende sesiones online.")
    conn.execute("UPDATE persona SET enlace_video = ? WHERE id = ?", (limpio, persona_id))
    return limpio


def de_persona(conn: sqlite3.Connection, persona_id: int) -> str | None:
    f = conn.execute("SELECT enlace_video FROM persona WHERE id = ?", (persona_id,)).fetchone()
    return f["enlace_video"] if f else None
