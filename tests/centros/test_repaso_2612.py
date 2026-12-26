"""Repaso del 26/12/2026: los precios con tres decimales, al importar una tarifa. Todo inventado."""

import json
import re
import shutil
import subprocess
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


@pytest.mark.skipif(not shutil.which("node"), reason="sin Node no se puede ejecutar la pantalla")
def test_lo_que_se_escribe_en_la_pantalla():
    """Una caja de «6.000» gramos entraba como de seis; cuatro piezas y media, como una; 20.000 km, como veinte."""
    web = Path(importar.__file__).parent / "web"
    texto = {f: (web / f).read_text("utf-8") for f in ("app.js", "hosteleria.js", "almacen.js")}

    def funcion(archivo, nombre):
        t = texto[archivo]
        desde = t.index(f"function {nombre}(")
        una = t[desde:t.index("\n", desde)]
        return una if una.endswith("}") else t[desde:t.index("\n}", desde) + 2]

    codigo = "\n".join([
        *(funcion("app.js", f) for f in ("aCent", "aEntero")),
        *(funcion("hosteleria.js", f) for f in ("aDecimas", "leeGramos")),
        re.search(r"const UNIDAD_GRANDE = .*", texto["almacen.js"])[0],
        re.search(r"const VECES = .*", texto["almacen.js"])[0], funcion("almacen.js", "leeCantidadAlmacen"),
        """console.log(JSON.stringify([
          ["12.50", "12,50", "1.234,50", "8.450", "0.350", "12 €", ""].map(aCent),
          ["20.000", "3", " 1.234.567 ", "4,5", "4.5", "", "x", "-1"].map(aEntero),
          ["6.000", "1.500,5", "200", "2,5", "2.5", "0.125", ""].map(leeGramos),
          [["1.500", "kg"], ["1.500", "ud"], ["2,5", "g"], ["1.500", "g"], ["12", "racion"]].map(([t, u]) =>
            u === "kg" ? null : leeCantidadAlmacen(t, u, "")),
        ]))"""])
    r = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, timeout=60, check=True)
    dinero, enteros, gramos, almacen = json.loads(r.stdout)
    assert dinero == [1250, 1250, 123450, 845000, 35, 1200, None]
    assert enteros == [20000, 3, 1234567, None, None, None, None, None]
    assert gramos == [60000, 15005, 2000, 25, 25, 1, None]
    assert almacen == [None, 15000, 25000, 15000, 120]
