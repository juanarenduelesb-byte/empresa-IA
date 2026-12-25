"""Repaso del 26/12/2026: los precios con tres decimales, al importar una tarifa. Todo inventado."""

import re
from pathlib import Path

import pytest
from centros import db, importar, lotes_coches, perfiles


@pytest.fixture
def centro():
    c = db.abrir()
    perfiles.iniciar_centro(c, "peluqueria", "Centro inventado", [
        perfiles.PersonaAlta(nombre="Dueña Inventada", rol="admin", pin="2580")])
    yield c
    c.close()


@pytest.mark.parametrize(("texto", "cent"), [
    ("0,350", 35), ("0.350", 35), ("12,350", 1235), ("12,3456", 1235), ("1.234,567", 123457),
    ("1.200", 120000), ("1.234.567", None), ("1,234.50", 123450), ("1,234,567.80", None), ("12.50", 1250)])
def test_tres_decimales_no_son_miles(texto, cent):
    """«0,350» entraba como 350 euros: una tarifa de materiales salía mil veces más cara."""
    assert importar.centimos(texto, "Precio", 10**9) == (cent if cent is not None else {
        "1.234.567": 123456700, "1,234,567.80": 123456780}[texto])


def _vista(conn, precios):
    filas = [["Producto", "Precio"], *[[f"Cosa {i}", p] for i, p in enumerate(precios)]]
    v = importar.vista(conn, "productos", filas, {"nombre": 0, "precio": 1})
    return [f["datos"]["precio_cent"] for f in v["filas"]], [f["celdas"]["precio"] for f in v["filas"]]


def test_si_el_punto_son_decimales_lo_es_en_todo_el_archivo(centro):
    assert _vista(centro, ["12.500", "3.25", "0.180"]) == ([1250, 325, 18], ["12,50 €", "3,25 €", "0,18 €"])
    assert _vista(centro, ["1.500", "300", "12,50"]) == ([150000, 30000, 1250], ["1.500,00 €", "300,00 €", "12,50 €"])


def test_en_una_subasta_la_coma_si_son_miles():
    assert [lotes_coches._miles(t) for t in ("12,500", "12,500 €", "12.500", "950,50")] == [
        "12500", "12500", "12.500", "950,50"]


def test_los_importes_escritos_se_leen_todos_igual():
    """La pieza de una orden del taller y el cobro de una certificación quitaban el punto a mano: «12.50», como sale
    del teclado numérico, eran 1.250 euros. Toda la pantalla lee el dinero con `aCent`."""
    web = Path(importar.__file__).parent / "web"
    a_mano = [(f.name, n) for f in sorted(web.glob("*.js")) for n, x in enumerate(f.read_text("utf-8").splitlines(), 1)
              if re.search(r"\* 100\)", x) and re.search(r"""replace\(["/]""", x)]
    assert a_mano == []
