"""G2 (FT3): validar la remesa SEPA (pain.008.001.02) contra el esquema XSD oficial de ISO 20022.

Listo para enchufar: el programa no trae el esquema ni el validador.

- **El esquema** es el archivo oficial `pain.008.001.02.xsd` del archivo de mensajes de iso20022.org. Se pone en
  `docs/fuentes/sepa/` (o donde diga la variable de entorno `CENTROS_SEPA_XSD`). Cómo bajarlo:
  `docs/fuentes/sepa/README.md`. Aquí no se escribe ni se copia ningún esquema: sin el archivo oficial no se valida.
- **El validador** es la librería `xmlschema` (D-049, en propuesta), declarada como dependencia opcional
  (`pip install -e ".[sepa]"`). No está en el núcleo.

Con las dos cosas, cada remesa se valida al prepararla (si no cumple el esquema no se crea) y otra vez antes de
descargarla (si no cumple no se descarga). Sin alguna de las dos no se rompe nada: la remesa se prepara y se descarga
como hasta ahora y la pantalla dice «Remesa sin validar con el esquema oficial».

Un archivo con otro espacio de nombres (otra versión del mensaje, por ejemplo pain.008.001.08) no se usa: el
programa genera la 02 y validar con otra versión daría por buena o por mala una remesa sin motivo.
"""

from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

NS = "urn:iso:std:iso:20022:tech:xsd:pain.008.001.02"
XSD_NOMBRE = "pain.008.001.02.xsd"
# centros → programa → clinicas-y-centros → servicios → raíz del repositorio. Instalado (N1) no hay tantas carpetas
# por encima («C:\\Esclusa\\programa\\centros»): entonces no hay esquema y la remesa sale «sin validar».
_AQUI = Path(__file__).resolve()
CARPETA_FUENTES = (_AQUI.parents[4] if len(_AQUI.parents) > 4 else _AQUI.parent) / "docs" / "fuentes" / "sepa"
SIN_VALIDAR = "Remesa sin validar con el esquema oficial"
MAX_ERRORES = 5


@dataclass
class Resultado:
    estado: str  # "valida", "no_valida" o "sin_validar"
    motivo: str
    errores: list[str] = field(default_factory=list)

    @property
    def valida(self) -> bool:
        return self.estado == "valida"


def ruta_xsd() -> Path:
    """Dónde se busca el esquema: `CENTROS_SEPA_XSD` si está puesta; si no, `docs/fuentes/sepa/`."""
    propia = os.environ.get("CENTROS_SEPA_XSD")
    return Path(propia) if propia else CARPETA_FUENTES / XSD_NOMBRE


def _libreria():
    try:
        import xmlschema  # noqa: PLC0415 (opcional, D-049)
    except ImportError:
        return None
    return xmlschema


def _espacio_de_nombres(xsd: Path) -> str | None:
    try:
        return ET.parse(xsd).getroot().get("targetNamespace")
    except (ET.ParseError, OSError):
        return None


def estado(xsd: Path | None = None) -> dict:
    """Si se puede validar y, si no, por qué, en palabras para la pantalla.

    `estado`: "listo", "sin_esquema", "esquema_ajeno" o "sin_libreria"."""
    xsd = xsd or ruta_xsd()
    if not xsd.is_file():
        return {"estado": "sin_esquema", "texto": f"{SIN_VALIDAR}: falta el archivo {XSD_NOMBRE} en"
                f" docs/fuentes/sepa (ver su README).", "xsd": str(xsd)}
    ns = _espacio_de_nombres(xsd)
    if ns != NS:
        return {"estado": "esquema_ajeno", "texto": f"{SIN_VALIDAR}: el archivo {xsd.name} no es el esquema de"
                f" pain.008.001.02 (su espacio de nombres es «{ns or 'ninguno'}»).", "xsd": str(xsd)}
    if _libreria() is None:
        return {"estado": "sin_libreria", "texto": f"{SIN_VALIDAR}: el esquema está, pero falta el validador"
                " (D-049). Actívalo con: pip install -e \".[sepa]\".", "xsd": str(xsd)}
    return {"estado": "listo", "texto": "Cada remesa se comprueba con el esquema oficial pain.008.001.02 antes de"
            " prepararse y antes de descargarse.", "xsd": str(xsd)}


@lru_cache(maxsize=4)
def _esquema(ruta: str, cambiado: float):
    return _libreria().XMLSchema(ruta)


def validar(xml: str, xsd: Path | None = None) -> Resultado:
    """Valida el texto de una remesa. Nunca lanza por falta de esquema o de librería: devuelve «sin_validar»."""
    xsd = xsd or ruta_xsd()
    e = estado(xsd)
    if e["estado"] != "listo":
        return Resultado("sin_validar", e["texto"])
    esquema = _esquema(str(xsd), xsd.stat().st_mtime)
    errores = []
    for err in esquema.iter_errors(xml):
        donde = getattr(err, "path", None)
        razon = getattr(err, "reason", None) or str(err)
        errores.append(f"{donde}: {razon}" if donde else str(razon))
        if len(errores) >= MAX_ERRORES:
            break
    if errores:
        return Resultado("no_valida", "La remesa no cumple el esquema oficial pain.008.001.02.", errores)
    return Resultado("valida", "La remesa cumple el esquema oficial pain.008.001.02.")
