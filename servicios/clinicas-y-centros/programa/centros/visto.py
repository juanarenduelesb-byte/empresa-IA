"""Dos personas con lo mismo abierto (repaso del 25/12/2026).

Muchas pantallas mandan la ficha entera al guardar. Si otra persona la ha cambiado desde que se abrió, el último que
guarda borra lo del primero sin que nadie lo vea: una alergia recién apuntada en una reserva, un ingrediente nuevo en
una receta. Quien lee se lleva la huella de lo que vio y la devuelve al guardar; si ya no es la misma, no se guarda.
Es lo que la ficha del cliente hacía desde el principio (`clientes.huella_ficha`).
"""

from __future__ import annotations

import hashlib
import json
import sqlite3

from . import limpio
from .errores import Cambiado


def huella(*datos) -> str:
    """Resumen de lo que enseña un formulario: solo lo que se puede cambiar en él."""
    return hashlib.sha256(json.dumps(datos, ensure_ascii=False, default=str).encode()).hexdigest()[:16]


def comprobar(vista: str | None, ahora: str, que: str, antes_de: str | None = None) -> None:
    """`vista`: la que se llevó la pantalla. Sin ella (algo que no sale de una pantalla) no se comprueba. `antes_de`:
    lo que se iba a hacer cuando no es un formulario que cerrar («presentarlo», «firmarlo»)."""
    if vista is not None and vista != ahora:
        raise Cambiado(f"Otra persona ha cambiado {que} mientras lo tenías abierto. No se ha guardado nada: "
                       + (f"mira cómo está ahora antes de {antes_de}." if antes_de else
                          "cierra, mira cómo está ahora y repite tu cambio."))


def campos(vistos: dict | None, ahora: sqlite3.Row | dict, cambios: dict, que: str,
           antes_de: str = "cambiarlo") -> None:
    """Para lo que se guarda campo a campo: `vistos` trae lo que había en la pantalla en cada campo que se cambia. Que
    otra persona haya cambiado otro distinto no estorba."""
    if any(k in cambios and v != limpio.todo(ahora[k]) for k, v in (vistos or {}).items()):
        comprobar("", "otra", que, antes_de)


def cobro(vista: int | None, ahora: int) -> None:
    """Lo que ya iba pagado al abrir la pantalla. Un pago a medias cabe dos veces en lo que falta: si otra persona acaba
    de apuntar uno, puede ser el mismo."""
    if vista is not None and vista != ahora:
        raise Cambiado("Mientras lo tenías abierto ha cambiado lo pagado: ahora van"
                       f" {ahora // 100},{ahora % 100:02d} €. No se ha apuntado nada: mira si ya está"
                       " ese pago antes de apuntarlo.")
