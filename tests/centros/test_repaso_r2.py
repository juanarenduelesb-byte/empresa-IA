"""Lo que salió al repasar los guiones de demo y la guía (R2, 27/12/2026). Todo inventado."""

import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import pytest
from centros import caja, carta, comisiones, db, demo, hosteleria_demo

APP_JS = Path(db.__file__).parent / "web" / "app.js"
AHORA = datetime(2026, 12, 23, 11, 20)


@pytest.fixture(scope="module")
def peluqueria():
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "peluqueria", ahora=AHORA)
    return conn


@pytest.fixture
def bar(con_hosteleria):
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "hosteleria", ahora=AHORA)
    return conn


def test_lo_que_se_frie_avisa_de_la_harina_de_la_freidora(bar):
    """Con gluten marcado, las patatas con alioli y los huevos rotos salían en «No lo lleva»."""
    platos = {p["nombre"]: p for p in carta.consulta(bar, [1, 7])["platos"]}
    for nombre in ("Patatas con alioli", "Huevos rotos con jamón"):
        assert platos[nombre]["estado"] == "puede", nombre
        assert "freidora" in platos[nombre]["puede"][0]["motivos"][0]
    assert platos["Patatas bravas"]["estado"] == "preguntar"  # nadie ha revisado la salsa: eso manda


def test_ningun_plato_de_la_demo_dice_que_puede_llevar_lo_que_ya_lleva(bar):
    for p in carta.consulta(bar, list(carta.ALERGENOS))["platos"]:
        suyos = next(x[5] for x in hosteleria_demo.PLATOS if x[1] == p["nombre"])
        assert not {c for c, _ in suyos} & {a["codigo"] for a in p["lleva"]}, p["nombre"]


def test_hoy_ningun_cliente_viene_dos_veces_a_la_peluqueria(peluqueria):
    repes = peluqueria.execute(
        "SELECT cliente_id FROM cita WHERE inicio < '2026-12-24' GROUP BY cliente_id, substr(inicio, 1, 10)"
        " HAVING count(*) > 1").fetchall()
    assert not repes


def test_el_producto_es_de_quien_se_elige_y_no_de_quien_cobra(peluqueria):
    ids = {f["nombre"].split()[0]: f["id"] for f in peluqueria.execute("SELECT id, nombre FROM persona")}
    prod = peluqueria.execute("SELECT id, precio_cent FROM producto WHERE stock > 1 ORDER BY id LIMIT 1").fetchone()

    def de(quien):
        r = comisiones.calcular(peluqueria, "2026-12-23", "2026-12-23", ids[quien])
        return r[0]["base_productos_cent"] if r else 0

    antes = de("Marta"), de("Sara")
    caja.cobrar(peluqueria, "2026-12-23T11:21", ids["Sara"],
                [caja.Linea("producto", prod["id"], persona_id=ids["Marta"])],
                [caja.Pago("tarjeta", prod["precio_cent"])])
    assert (de("Marta"), de("Sara")) == (antes[0] + prod["precio_cent"], antes[1])


def test_la_caja_manda_tambien_quien_vendio_el_producto():
    """La pantalla preguntaba «Quién lo ha hecho o vendido» y con un producto no hacía caso."""
    fuente = APP_JS.read_text(encoding="utf-8")
    linea = next(x for x in fuente.splitlines() if x.lstrip().startswith("const sinQuien ="))
    assert "producto" not in linea
    assert "persona_id: sinQuien(l)" in fuente


@pytest.mark.skipif(not shutil.which("node"), reason="sin Node no se puede ejecutar la pantalla")
def test_una_pantalla_lenta_no_se_pinta_encima_de_la_siguiente():
    """S10: se tocaba «Caja» mientras cargaba «Hoy» y, al llegar, «Hoy» se pintaba encima con el menú en «Caja»."""
    app = APP_JS.read_text(encoding="utf-8")
    pide = app[app.index("async function api("):app.index("// Envuelve una acción")]
    desde = app.index("  estado.vista = vista;\n  for (const b of")
    muestra = app[desde:app.index("\n// ---------- agenda ----------", desde)]
    muestra = muestra.replace("const f = {", "const f = DE || {", 1)
    codigo = """
    const estado = { token: "t" }, salirSesion = () => {}, apartaLoEscrito = () => {};
    const pintado = [], avisos = [];
    const pinta = (x) => pintado.push(x), pantallaCargando = () => "cargando", pantallaError = () => "error";
    const avisa = (m) => avisos.push(m), marcaVista = () => {};
    globalThis.document = { querySelectorAll: () => [] };
    """ + pide + "let DE = null;\nfunction muestra(vista) {\n" + muestra + """
    const tarda = { lenta: 60, rapida: 5, dato: 5 };
    globalThis.fetch = (ruta) => new Promise((ok) => setTimeout(() => ok({ ok: true, status: 200,
      json: async () => ruta }), tarda[ruta]));
    const abre = (v) => { DE = async () => pinta(await api("GET", v)); muestra(v); };
    const espera = (ms) => new Promise((ok) => setTimeout(ok, ms));
    (async () => {
      abre("lenta"); await espera(10); abre("rapida"); await espera(400); const cambio = pintado.splice(0);
      abre("lenta"); await espera(100); const sola = pintado.splice(0);
      const suelto = api("GET", "dato"); abre("rapida"); const llega = await suelto; await espera(50);
      console.log(JSON.stringify({ cambio, sola, llega, avisos }));
    })();
    """
    r = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, timeout=60, check=False)
    assert r.returncode == 0, r.stderr[-800:]
    v = json.loads(r.stdout)
    # La lenta no pisa a la rápida, ni queda un «Cargando…» suelto; sola, se pinta; y lo que no pide una pantalla llega.
    assert v == {"cambio": ["rapida"], "sola": ["lenta"], "llega": "dato", "avisos": []}
