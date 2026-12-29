"""R12 (29/12/2026): los colores de texto de la oficina llegan al contraste mínimo (4,5; WCAG 2.1, 1.4.3) en claro y en
oscuro, y las casillas tienen nombre. Pantalla a pantalla lo mide `tools/recorrido_oficina.mjs`."""

import re
from pathlib import Path

import pytest

OFICINA = Path(__file__).resolve().parents[1] / "oficina"
HTML = (OFICINA / "index.html").read_text(encoding="utf-8")
CSS = (OFICINA / "oficina.css").read_text(encoding="utf-8")


def _colores(bloque: str) -> dict[str, str]:
    return dict(re.findall(r"--([\w-]+):(#[0-9A-Fa-f]{6})", bloque))


CLARO = _colores(HTML.split(":root{", 1)[1].split("\n}", 1)[0])
OSCURO = CLARO | _colores(HTML.split(":root[data-theme=dark]{", 1)[1].split("}", 1)[0])
PARES = [(t, f) for t in ("ink", "ink-muted", "accent") for f in ("surface", "card", "paper")]
PARES += [(c, f"{c}-tint") for c in ("good", "warn", "crit", "ochre", "accent")] + [("on-accent", "accent")]


def _luz(color: str) -> float:
    canales = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canales)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


@pytest.mark.parametrize("tema", [CLARO, OSCURO], ids=["claro", "oscuro"])
def test_los_colores_de_texto_se_leen(tema):
    flojos = {}
    for texto, fondo in PARES:
        a, b = sorted((_luz(tema[texto]), _luz(tema[fondo])), reverse=True)
        if (a + 0.05) / (b + 0.05) < 4.5:
            flojos[f"{texto} sobre {fondo}"] = round((a + 0.05) / (b + 0.05), 2)
    assert flojos == {}


def test_el_estilo_de_los_retratos_no_alcanza_a_las_tarjetas_de_rutina():
    """`.rt` era el retrato grande y también la tarjeta de rutina: quedaba en un cuadro gris de 76 px, sin leerse."""
    assert '"tk rt"' in HTML and "img.rt{" in CSS and not re.search(r"(?<!img)\.rt\{", CSS)


def test_las_casillas_principales_tienen_nombre():
    for casilla in ("tTxt", "rev", "cin", "dTxt", "pjTxt", "nRule"):
        assert re.search(rf'<(?:input|textarea)[^>]*id="{casilla}"[^>]*aria-label=', HTML), casilla
