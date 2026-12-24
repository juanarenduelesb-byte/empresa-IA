"""El catálogo (docs/37), que enseña el panel y lee su IA, dice lo mismo que las listas de terminado. Repaso del 24/12:
llevaba seis días de retraso y daba por no empezados Presupuestos y Gestión."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CATALOGO = (RAIZ / "docs" / "37-catalogo-herramientas.md").read_text(encoding="utf-8")


def _listas() -> dict[str, str]:
    """Por programa, los estados de su lista en orden (✔◐✘)."""
    salida: dict[str, str] = {}
    for p in sorted((RAIZ / "servicios").glob("*/TERMINADO.md")):
        nombre = ""
        for linea in p.read_text(encoding="utf-8").splitlines():
            if linea.startswith("## "):
                nombre = linea[3:].strip().split(" (")[0]
            c = [x.strip() for x in linea.split("|")]
            if nombre and len(c) > 3 and re.fullmatch(r"[A-Z]{1,3}\d+[a-z]?", c[1]) and c[-2][:1] in tuple("✔◐✘"):
                salida[nombre] = salida.get(nombre, "") + c[-2][0]
    return salida


def test_cada_punto_del_catalogo_tiene_el_estado_de_su_lista():
    detalle = CATALOGO.split("## Qué hace cada programa, punto por punto")[1].split("\n## ")[0]
    bloques = re.findall(r"^\*\*([^*]+)\*\*[^\n]*\n\n((?:- [^\n]*\n)+)", detalle, re.M)
    assert {n: "".join(x[2] for x in b.splitlines()) for n, b in bloques} == _listas()


def test_el_resumen_cuenta_lo_mismo():
    filas = {c[2].strip(): c[4].strip() for c in (f.split("|") for f in CATALOGO.splitlines()) if len(c) == 7}
    hosteleria = 0
    for nombre, est in _listas().items():
        hechos, medias = est.count("✔"), est.count("◐")
        if nombre not in filas:  # los módulos de Hostelería van juntos
            hosteleria += len(est)
            assert not hechos + medias, nombre
            continue
        assert filas[nombre] == f"{hechos} de {len(est)}" + (f" (+{medias} a medias)" if medias else ""), nombre
    assert filas["Hostelería (5 módulos)"] == f"0 de {hosteleria}"
