"""C6 (05/12): arreglos de la auditoría de la noche 3 que viven en la pantalla.

El comportamiento se comprobó con Playwright (barra de pestañas que no cabe, bloque de ejercicios e informes);
estas pruebas evitan que los textos y piezas arreglados vuelvan sin que nadie lo note.
"""
from pathlib import Path

WEB = Path(__file__).resolve().parents[2] / "servicios/clinicas-y-centros/programa/centros/web"


def test_barras_de_pestanas_que_no_caben_se_marcan():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    css = (WEB / "app.css").read_text(encoding="utf-8")
    assert "requestAnimationFrame(marcaPestanas)" in js
    assert ".pestanas.mas-derecha" in css and ".pestanas.mas-izquierda" in css
    assert "-webkit-mask-image" in css  # Safari del iPad


def test_informes_sin_textos_rotos():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert "`${cl.nuevos} nuevos" not in js  # salía «1 nuevos»
    assert "`frente a ${rangoFechas(" not in js  # salía «frente a del 26/11 al 30/11/2026»
    assert 'plural(cl.nuevos, "nuevo", "nuevos")' in js


def test_nuevo_plan_de_ejercicios_en_la_cabecera_del_bloque():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    trozo = js[js.index("function bloqueEjercicios("):js.index("async function dialogoPlanEjercicios(")]
    assert 'h("div", { class: "cabecera-bloque" }, h("h2", {}, "Ejercicios para casa"), nuevo)' in trozo
    assert trozo.count('"Nuevo plan"') == 1
