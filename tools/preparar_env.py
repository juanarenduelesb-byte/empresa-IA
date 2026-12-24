"""Crea el `.env` del portátil a partir de `.env.example`, con las dos contraseñas y el secreto al azar.

Uso: python3 tools/preparar_env.py

Evita los dos tropiezos de hacerlo a mano (vistos el 24/12/2026 al arrancar con Docker): dejar el secreto de ejemplo,
con el que nadie puede entrar en la oficina, y poner una contraseña con @, / o #, que rompe la dirección de la base.
Si ya hay un `.env` no lo toca: la base de Docker guarda la contraseña con la que se creó. No enseña ningún valor.
"""

from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLOS = ("cambia-esta-contraseña", "cambia-esta-otra", "cambia-este-secreto-largo-y-aleatorio")


def preparar(texto: str) -> str:
    """El contenido del ejemplo con cada valor de muestra cambiado, el mismo en todas las líneas donde sale."""
    for ejemplo in EJEMPLOS:
        if ejemplo not in texto:
            raise ValueError(f".env.example ya no lleva «{ejemplo}»: hay que poner al día tools/preparar_env.py")
        texto = texto.replace(ejemplo, secrets.token_hex(32))
    return texto


def main(raiz: Path = RAIZ) -> int:
    destino = raiz / ".env"
    contenido = preparar((raiz / ".env.example").read_text(encoding="utf-8"))
    try:  # «x»: si ya existe, falla; 0600: solo lo lee quien lo crea
        with os.fdopen(os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
            f.write(contenido)
    except FileExistsError:
        print("Ya hay un .env: no se toca. Si quieres empezar de cero, bórralo y borra también la base de prueba"
              " (docker compose down -v).")
        return 1
    print("Hecho: .env creado con contraseñas y secreto al azar. No lo subas ni lo pegues en ningún chat.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
