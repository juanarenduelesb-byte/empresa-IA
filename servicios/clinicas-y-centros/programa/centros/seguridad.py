"""PIN de cada persona del equipo, guardado con hash (nunca en claro).

scrypt (biblioteca estándar) con sal aleatoria por persona y comparación en tiempo constante. Parámetros
N=2**14, r=8, p=1: el mínimo que da la hoja de almacenamiento de contraseñas de OWASP para scrypt es N=2**17;
aquí se usa menos porque se comprueba en el ordenador de recepción en cada cambio de persona. Un PIN de 4 a 8
cifras se adivina rápido aunque lleve hash si alguien se lleva el archivo: por eso las copias van cifradas (D0,
`cifrado.py`), falta cifrar la base del ordenador (D-042, con el instalador) y se limitan los intentos (C2).
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

from .errores import DatoNoValido

_N, _R, _P = 2**14, 8, 1


def validar_pin(pin: str) -> None:
    if not (isinstance(pin, str) and pin.isdigit() and pin.isascii() and 4 <= len(pin) <= 8):
        raise DatoNoValido("El PIN tiene que tener entre 4 y 8 cifras.")
    if len(set(pin)) == 1 or pin in "0123456789" or pin in "9876543210":
        raise DatoNoValido("El PIN es demasiado fácil (todo igual o seguido).")


def _derivar(pin: str, sal: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(pin.encode(), salt=sal, n=n, r=r, p=p, dklen=32)


def hash_pin(pin: str) -> str:
    validar_pin(pin)
    sal = secrets.token_bytes(16)
    return f"scrypt${_N}${_R}${_P}${sal.hex()}${_derivar(pin, sal, _N, _R, _P).hex()}"


def comprobar_pin(pin: str, guardado: str) -> bool:
    try:
        nombre, n, r, p, sal, esperado = guardado.split("$")
        if nombre != "scrypt":
            return False
        obtenido = _derivar(pin, bytes.fromhex(sal), int(n), int(r), int(p))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(obtenido, bytes.fromhex(esperado))
