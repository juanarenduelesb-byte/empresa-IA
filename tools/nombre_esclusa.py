"""«Varios» pasa a «Esclusa» en las instrucciones de los agentes (W14, D-059, docs/40).

Cambiar una letra de una ficha crea otra versión, y la oficina envía a cada agente la ficha que hay en
`tools/org_data/agentes.py`, esté activada o no. Por eso esto se hace en dos pasos:

  python3 tools/nombre_esclusa.py proponer   # guarda la versión nueva en cada historial; la ficha no cambia
  python3 tools/nombre_esclusa.py aplicar    # cambia los datos de las fichas; solo cuando un socio lo diga por escrito
  python3 tools/nombre_esclusa.py contar     # cuántas menciones quedan y en qué puestos

`proponer` no toca lo que recibe hoy ningún agente. `aplicar` deja las fichas exactamente como la versión propuesta
(lo comprueba tests/test_nombre_esclusa.py) y cambia además lo que ninguna versión recoge: la regla común de la oficina
y los textos de las habilidades. Después hay que regenerar (agentes_gen, org_gen y brain_build).

Solo cambia el nombre de la empresa. Se quedan «varios» en minúscula (rutas de código, identificador de una habilidad y
el adjetivo) y «VARIOS» en mayúsculas (referencias de ejemplo como VARIOS-001-1).
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from varios.agentes.versiones import CARPETA, Historial, agentes_actuales, huella, instrucciones_de  # noqa: E402

DATOS = RAIZ / "tools" / "org_data"
AUTOR = "claude"
MOTIVO = ("W14: la empresa se llama Esclusa (D-059). Solo cambia el nombre; sin examinar y sin activar")
# La marca vieja se citaba con su decisión y su carpeta: con el nombre nuevo, la referencia es otra.
FRASES = (("identidad de marca de Varios (D-007, site/)",
           "identidad de marca de Esclusa (D-059, docs/40-esclusa-y-empresa-ia.md)"),)


def con_esclusa(x):
    """El mismo dato con «Esclusa» donde decía «Varios» como nombre de la empresa."""
    if isinstance(x, str):
        for antes, despues in FRASES:
            x = x.replace(antes, despues)
        return re.sub(r"\bVarios\b(?! agentes pueden)", "Esclusa", x)
    if isinstance(x, dict):
        return {k: con_esclusa(v) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [con_esclusa(v) for v in x]
    return x


def pendientes(agentes: dict[str, dict] | None = None) -> dict[str, int]:
    """Puestos con historial cuya ficha de hoy dice «Varios», y cuántas veces."""
    agentes = agentes or agentes_actuales()
    n = {p.stem: len(re.findall(r"\bVarios\b", json.dumps(instrucciones_de(agentes[p.stem]), ensure_ascii=False)))
         for p in sorted(CARPETA.glob("*.jsonl"))}
    return {k: v for k, v in n.items() if v}


def proponer(carpeta: Path = CARPETA) -> dict[str, int]:
    """Guarda en el historial de cada puesto su ficha con el nombre nuevo. Si ya está guardada, no la repite."""
    agentes, hechas = agentes_actuales(), {}
    fecha = datetime.now(ZoneInfo("Europe/Madrid")).isoformat(timespec="minutes")
    for p in pendientes(agentes):
        ruta = carpeta / f"{p}.jsonl"
        h = Historial.cargar(ruta)
        nueva = con_esclusa(instrucciones_de(agentes[p]))
        if huella(nueva) in {h.version(v)["huella_instrucciones"] for v in h.versiones()}:
            continue
        hechas[p] = h.proponer(nueva, AUTOR, MOTIVO, fecha)
        h.guardar(ruta)
    return hechas


def aplicar(carpeta: Path = DATOS) -> list[str]:
    cambiados = []
    for nombre in ("agentes.py", "habilidades.py"):
        ruta = carpeta / nombre
        antes = ruta.read_text(encoding="utf-8")
        despues = con_esclusa(antes)
        if despues != antes:
            ruta.write_text(despues, encoding="utf-8")
            cambiados.append(nombre)
    return cambiados


def _main(args: list[str]) -> int:
    if args == ["proponer"]:
        for p, v in proponer().items():
            print(f"{p}: versión {v} propuesta, sin examinar y sin activar")
        return 0
    if args == ["aplicar"]:
        print("Cambiados:", ", ".join(aplicar()) or "ninguno", "· regenera con agentes_gen, org_gen y brain_build")
        return 0
    if args == ["contar"]:
        n = pendientes()
        print(f"{sum(n.values())} menciones en {len(n)} puestos: " + ", ".join(f"{k} {v}" for k, v in n.items()))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
