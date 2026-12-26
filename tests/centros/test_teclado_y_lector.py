"""Repaso del 26/12/2026: usar el programa sin ratón y con un lector de pantalla.

Sin navegador (Playwright no es una dependencia del programa): se mira el código de las pantallas para que no vuelva lo
que se arregló. El recorrido de verdad, con el árbol de accesibilidad de Chromium, está en el Registro (docs/21).
"""

import re
from pathlib import Path

import centros

WEB = Path(centros.__file__).parent / "web"
PANTALLAS = {p.name: p.read_text(encoding="utf-8") for p in sorted(WEB.glob("*.js"))}
APP = PANTALLAS["app.js"]


def funcion(nombre: str, texto: str = APP) -> str:
    """El cuerpo de una función de primer nivel (acaba en la primera llave sola al principio de una línea)."""
    return re.search(rf"^(?:async )?function {nombre}\(.*?^\}}", texto, re.S | re.M).group(0)


def test_la_cita_y_la_reserva_dicen_sus_avisos_de_salud():
    """Con `aria-label`, el lector no lee lo de dentro: la alergia se veía y no se oía."""
    etiqueta = re.search(r'"aria-label": `\$\{c\.inicio.*', funcion("tarjetaCita")).group(0)
    for dato in ("c.avisos", "c.alertas", "c.falta_consentimiento", "c.cobrada"):
        assert dato in etiqueta
    sala = PANTALLAS["sala.js"]
    assert "r.alergias" in re.search(r"^function dichoReserva.*", sala, re.M).group(0)
    assert sala.count('"aria-label": dichoReserva(r)') == 1  # la lista
    assert "r ? dichoReserva(r)" in sala  # el plano


def test_las_filas_de_hoy_se_leen_enteras():
    """El retraso, la incidencia o «Oculta: avisar» van dentro del botón: una etiqueta corta los callaba."""
    for linea in APP.splitlines():
        if re.search(r'class: ["`](fila-coche-hoy|coche-tablero|clase-tarjeta)', linea):
            boton = linea[re.search(r'class: ["`](fila-coche-hoy|coche-tablero|clase-tarjeta)', linea).start():]
            assert '"aria-label"' not in boton, boton[:160]


def test_intro_en_un_boton_de_una_fila_no_abre_tambien_la_fila():
    filas = 0
    for nombre, texto in PANTALLAS.items():
        for m in re.finditer(r'h\("tr", .*?onkeydown: \(ev\) => \{ if \((.*?)\) ', texto):
            filas += 1
            assert "ev.target === ev.currentTarget" in m.group(1), f"{nombre}: {m.group(0)[:160]}"
    assert filas >= 14


def test_la_ventana_tiene_nombre_y_los_avisos_se_oyen():
    assert 'd.setAttribute("aria-label"' in funcion("abreDialogo")
    avisa = funcion("avisa")
    assert '"alert"' in avisa and '"status"' in avisa
    # Un lector solo lee lo que cambia a la vista: primero se enseña y después se escribe.
    assert avisa.index("el.hidden = false") < avisa.index("el.replaceChildren(")


def test_no_se_pierde_el_sitio_ni_se_salta_a_la_fila_de_otra_persona():
    assert "vuelveAlSitio(sitio)" in funcion("pinta") and "vuelveAlSitio(sitio)" in funcion("intenta")
    vuelve = funcion("vuelveAlSitio")
    assert "lista.length === s.cuantos" in vuelve and "!s.enFila" in vuelve


def test_la_pestana_abierta_y_quien_entra_se_dicen_y_no_solo_se_ven():
    assert 'setAttribute("aria-current", "page")' in funcion("marcaVista")
    assert "aria-pressed" in funcion("pintaEntrar")
