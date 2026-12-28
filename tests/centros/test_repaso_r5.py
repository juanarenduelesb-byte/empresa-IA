"""Repaso de los arreglos de la noche del 26 al 27/12/2026 (R5), por una tanda que no los hizo. Todo inventado."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from centros import db, importar
from test_primer_dia_n2 import negocio, trae

WEB = Path(db.__file__).parent / "web"
APP = (WEB / "app.js").read_text(encoding="utf-8")


def _trozo(desde: str, hasta: str) -> str:
    i = APP.index(desde)
    return APP[i:APP.index(hasta, i)]


# ---------- la pantalla que llega tarde ----------

def test_cada_seccion_del_menu_coge_turno():
    """La lista de `conTurno` y la de `muestra` son la misma, y cada una tiene su función."""
    vistas = json.loads(re.search(r"const VISTAS = (\[.*?\]);", APP).group(1))
    mapa = re.search(r"const f = \{ (hoy: pintaHoy.*?) \}\[vista\];", APP).group(1)
    assert [f"{v}: pinta{v[0].upper()}{v[1:]}" for v in vistas] == mapa.split(", ")
    todo = "".join(p.read_text(encoding="utf-8") for p in WEB.glob("*.js"))
    for v in vistas:
        assert re.search(rf"^(async )?function pinta{v[0].upper()}{v[1:]}\(", todo, re.M), v


@pytest.mark.skipif(not shutil.which("node"), reason="sin Node no se puede ejecutar la pantalla")
def test_una_pestana_o_un_guardado_que_tarda_no_se_pinta_encima():
    """Se tocaba «Tickets» o «Ha llegado», se pasaba a otra sección y la de antes salía encima al llegar."""
    codigo = """
    const estado = { token: "t", vista: "caja" }, salirSesion = () => {}, apartaLoEscrito = () => {};
    const pintado = [], pinta = (x) => pintado.push(x);
    """ + _trozo("async function api(", "// Envuelve una acción") + """
    const tarda = { caja: 60, hoy: 5, uno: 60, dos: 5, resumen: 5, lista: 60 };
    globalThis.fetch = (ruta) => new Promise((ok) => setTimeout(() => ok({ ok: true, status: 200,
      json: async () => ruta }), tarda[ruta]));
    const espera = (ms) => new Promise((ok) => setTimeout(ok, ms));
    const caja = conTurno("caja", async (ruta) => pinta(await api("GET", ruta)));
    const hoy = conTurno("hoy", async () => pinta(await api("GET", "hoy")));
    (async () => {
      caja("caja"); await espera(10); estado.vista = "hoy"; hoy(); await espera(150); const otra = pintado.splice(0);
      estado.vista = "caja"; caja("uno"); await espera(5); caja("dos"); await espera(150);
      const pestana = pintado.splice(0);
      await hoy(); await espera(50); const trasIrse = pintado.splice(0);
      estado.token = null; caja("dos"); await espera(50); const trasSalir = pintado.splice(0);
      console.log(JSON.stringify({ otra, pestana, trasIrse, trasSalir }));
    })();
    """
    r = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, timeout=60, check=False)
    assert r.returncode == 0, r.stderr[-800:]
    assert json.loads(r.stdout) == {"otra": ["hoy"], "pestana": ["dos"], "trasIrse": [], "trasSalir": []}


def test_lo_que_pide_dos_cosas_seguidas_mira_el_turno_antes_de_pintar():
    """Con la segunda petición ya no basta lo que hace `api`: la ficha de un cliente salía encima de la caja."""
    for desde, hasta in (("async function pintaCaja(", "\n}\n"), ("async function pintaGestion(", "\n}\n"),
                         ("async function abreFicha(", "\n}\n"), ("async function pintaInformes(", "\n}\n")):
        assert re.search(r"va [!=]== pantalla\.va", _trozo(desde, hasta)), desde


def test_irse_de_informes_no_deja_la_pagina_marcada_como_ocupada():
    """`aria-busy` se quedaba puesto en todo el programa: un lector de pantalla puede callarse la página entera."""
    assert 'removeAttribute("aria-busy")' in _trozo("function pinta(...nodos)", "\n}\n")


# ---------- traer lo suyo ----------

def _clientes(texto: str) -> dict:
    conn, perfil = negocio("peluqueria")
    trae(conn, perfil, "Nombre;Teléfono;Fecha nacimiento;Observaciones\n" + texto)
    return {f["nombre"]: dict(f) for f in conn.execute("SELECT * FROM cliente")}


def test_un_telefono_que_excel_guardo_como_cuenta_no_entra_estropeado():
    c = _clientes("Ana;6,11223344E+08;;\nEva;6,11E+08;;\nLuz;6,11E+08;;\n")
    assert c["Ana"]["telefono"] == "611223344"
    # Sin todas las cifras no hay teléfono; antes Luz se daba por repetida de Eva y no entraba
    for quien in ("Eva", "Luz"):
        assert c[quien]["telefono"] is None and "6,11E+08" in c[quien]["notas"]


def test_una_intolerancia_en_las_notas_tambien_sale_en_la_agenda():
    c = _clientes("Ana;611000001;;intolerante al amoniaco\nEva;611000002;;Reacción al tinte en 2019\n"
                  "Luz;611000003;;Sin alergias ni intolerancias\nSol;611000004;;Alérgica: no\n")
    assert (c["Ana"]["avisos"], c["Eva"]["avisos"]) == ("intolerante al amoniaco", "Reacción al tinte en 2019")
    assert (c["Luz"]["avisos"], c["Sol"]["avisos"]) == (None, None)


def test_fechas_precios_y_duraciones_como_se_escriben_a_mano():
    for texto, sale in (("12-mar-88", "1988-03-12"),
                        ("1 de abril de 1990", "1990-04-01"), ("3 sept 2001", "2001-09-03")):
        assert importar.fecha(texto, "Fecha") == sale
    with pytest.raises(importar.DatoNoValido):
        importar.fecha("31-feb-90", "Fecha")
    assert [importar.centimos(x, "Precio") for x in ("25'50 €", "25´5", "1.250'50")] == [2550, 2550, 125050]
    assert [importar.minutos(x) for x in ("hora y media", "dos horas", "una hora", "tres cuartos de hora")] == [
        90, 120, 60, 45]


# ---------- la caja ----------

def test_elegir_el_cliente_no_cambia_como_se_paga_ni_quien_vendio():
    """Con «Efectivo» y otra persona puestos, elegir el cliente devolvía «Tarjeta» y a quien cobra."""
    cobrar = _trozo("async function vistaCobrar(", "\n// Ticket (justificante interno)")
    assert "let pagos = elige.pagos ||" in cobrar and "elige.pagos = pagos" in cobrar
    assert "elige.quien = Number(quien.value) || null" in cobrar and "elige.quien !== undefined ? elige.quien" in cobrar
    assert "if (!estado.caja.length) estado.eligeCaja = {};" in cobrar, "no pasa al ticket siguiente"
    assert "estado.eligeCaja = {}" in _trozo("function cobrarCita(", "\n}\n")
