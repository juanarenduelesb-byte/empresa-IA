"""Valida una remesa SEPA (pain.008.001.02) contra el esquema XSD oficial de ISO 20022 (G2, D-049).

Uso:
    python3 tools/sepa_validar.py <remesa.xml> [--xsd ruta/al/pain.008.001.02.xsd]

Sale con 0 si cumple el esquema, 1 si no lo cumple y 2 si no se ha podido validar (falta el esquema oficial en
docs/fuentes/sepa/, el archivo no es el de pain.008.001.02 o falta la librería de D-049). Qué subir y cómo
activarlo: docs/fuentes/sepa/README.md. No envía nada a ningún sitio.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "servicios" / "clinicas-y-centros" / "programa"))

from centros import sepa_esquema  # noqa: E402

SALIDA = {"valida": 0, "no_valida": 1, "sin_validar": 2}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Valida una remesa pain.008.001.02 contra el XSD oficial.")
    ap.add_argument("remesa", type=Path, help="fichero XML de la remesa (el que descarga el programa)")
    ap.add_argument("--xsd", type=Path, default=None, help=f"esquema (por defecto {sepa_esquema.ruta_xsd()})")
    a = ap.parse_args(argv)
    try:
        xml = a.remesa.read_text(encoding="utf-8")
    except OSError as e:
        print(f"No se puede leer {a.remesa}: {e.strerror}.", file=sys.stderr)
        return 2
    r = sepa_esquema.validar(xml, a.xsd)
    print(r.motivo)
    for err in r.errores:
        print(f"  - {err}")
    return SALIDA[r.estado]


if __name__ == "__main__":
    sys.exit(main())
