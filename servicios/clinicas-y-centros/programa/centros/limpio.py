"""Lo que se pega y no se ve (repaso del 26/12/2026).

Un teléfono copiado de los contactos, un correo de una web o un nombre de un PDF traen a veces caracteres invisibles:
marcas de dirección del texto, espacios de ancho cero, espacios duros. Se guardaban tal cual y el programa decía que un
correo bien escrito no valía, o tenía «Harina» dos veces y los alérgenos solo en una. Se quitan al entrar, en todas las
rutas y en los archivos que se importan. Tildes y emojis no se tocan.

Y lo que se teclea a medias: en el calendario del navegador, escribir «13/01/27» es el año 27, no el 2027. Así entraba
una fecha de nacimiento en un parte de viajeros, y un niño salía como mayor de edad.
"""

from __future__ import annotations

import re
import unicodedata

from pydantic import BaseModel, ConfigDict, model_validator

from .errores import DatoNoValido

MAX_FONDO = 20  # listas dentro de listas: más no manda ninguna pantalla
# Espacios que no son el normal, y saltos de línea raros (los deja Word).
_ESPACIOS = re.compile("[\u00a0\u1680\u2000-\u200a\u202f\u205f\u3000\x0b\x0c\x85\u2028\u2029]")
# De control (menos tabulador y saltos de línea), guion opcional, ancho cero, dirección del texto y medio emoji cortado.
# Los que unen emojis y letras (U+200C y U+200D) se quedan.
_NO_SE_VEN = re.compile("[\x00-\x08\x0e-\x1f\x7f-\x84\x86-\x9f\u00ad\u200b\u200e\u200f\u202a-\u202e\u2060-\u2064"
                        "\u2066-\u2069\ufeff\ud800-\udfff]")
_FECHA = re.compile(r"(\d{4})-(\d\d)-(\d\d)(T[\d:]+)?", re.ASCII)
ANIOS = range(1800, 2200)  # nada de lo que lleva el programa es de antes (la vivienda más vieja de una obra, 1800)


def texto(valor: str) -> str:
    valor = _NO_SE_VEN.sub("", _ESPACIOS.sub(" ", valor))
    # Una tilde puede ser un carácter o dos (así las escriben los Mac): se ven igual y son textos distintos.
    return valor if valor.isascii() else unicodedata.normalize("NFC", valor)


def _con_anio(valor: str) -> None:
    f = _FECHA.fullmatch(valor)
    if f and int(f[1]) not in ANIOS:
        raise DatoNoValido(f"El año de la fecha {f[3]}/{f[2]}/{f[1]} no puede ser: escríbelo con sus cuatro cifras,"
                           " como 2027.")


def todo(valor, fondo: int = 0):
    """Los textos de un dato que llega en JSON, estén donde estén."""
    if isinstance(valor, str):
        return texto(valor)
    if fondo < MAX_FONDO:
        if isinstance(valor, list):
            return [todo(v, fondo + 1) for v in valor]
        if isinstance(valor, dict):
            return {todo(k, fondo + 1): todo(v, fondo + 1) for k, v in valor.items()}
    return valor


class Entrada(BaseModel):
    """Lo que manda la pantalla: sin campos de más y con los textos limpios."""

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="before")
    @classmethod
    def _limpia(cls, datos):
        # Los modelos de dentro se limpian solos: aquí, lo suelto y lo que no tiene modelo.
        datos = todo(datos)
        for v in datos.values() if isinstance(datos, dict) else ():
            if isinstance(v, str):
                _con_anio(v)
        return datos
