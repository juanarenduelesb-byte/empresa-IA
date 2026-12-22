"""B5 (22/12/2026): arreglos de la auditoría de Presupuestos (`presupuestos/AUDITORIA.md`), cada uno con su prueba.

F1: las tarifas se importan sin columna de código ni de unidad. F2 y F3: la ficha y Gestión no hablan de dinero gastado,
bonos ni ventas. F4: el colaborador no cambia la agenda (también en `test_presupuestos_b1.py`). Todo inventado.
"""

import re
from datetime import date
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import banco_precios, db, demo, importar, perfiles
from recorrido_rutas import AHORA, Recorrido

HOY = date.fromisoformat("2027-01-11")
WEB = Path(app_mod.__file__).parent / "web"
APP_JS = (WEB / "app.js").read_text(encoding="utf-8")


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "autonomo", hoy=HOY)
    yield c
    c.close()


FILAS = [["Trabajo", "Precio"], ["Poner un enchufe", "45,00"], ["Punto de luz", "48"], ["PONER UN ENCHUFE", "50"],
         ["", "10"], ["Hora", "caro"]]


def test_f1_tarifas_sin_codigo_ni_unidad(conn):
    perfil = perfiles.cargar("autonomo")
    banco_precios.crear(conn, {"codigo": "T-007", "descripcion": "Punto de luz", "unidad": "ud", "precio_cent": 1})
    columnas = {"descripcion": 0, "precio": 1}
    v = importar.vista(conn, "partidas", FILAS, columnas, perfil=perfil)
    estados = [f["estado"] for f in v["filas"]]
    assert estados == ["nueva", "repetida", "repetida", "error", "error"], v["filas"]
    persona = conn.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()[0]
    importar.importar(conn, "partidas", FILAS, columnas, "tarifas.csv", persona, perfil=perfil)
    f = conn.execute("SELECT codigo, unidad, precio_cent FROM partida WHERE descripcion = 'Poner un enchufe'"
                     ).fetchone()
    assert tuple(f) == ("T-008", "ud", 4500)
    obligatorias = {c["clave"] for c in importar.campos("partidas", perfil) if c["obligatorio"]}
    assert obligatorias == {"descripcion"}


def test_f1_en_reformas_el_codigo_sigue_siendo_obligatorio(conn):
    perfil = perfiles.cargar("reformas")
    obligatorias = {c["clave"] for c in importar.campos("partidas", perfil) if c["obligatorio"]}
    assert obligatorias == {"codigo", "descripcion", "unidad"}
    with pytest.raises(Exception, match="Código, Unidad"):
        importar.vista(conn, "partidas", FILAS, {"descripcion": 0, "precio": 1}, perfil=perfil)


def test_f2_f3_sin_dinero_gastado_ni_bonos_en_este_perfil():
    assert 'tieneModulo("presupuestos") ? null : dato("Gastado", euros(gastado))' in APP_JS
    assert 'tieneModulo("presupuestos") ? "Tipos de visita" : "Servicios y precios"' in APP_JS
    assert 'tieneModulo("presupuestos") ? null : h("ol", { class: "orden-importar' in APP_JS


# --- F4: permisos de todas las rutas en este perfil ------------------------------------------------------------------
# `test_permisos_rutas.py` (L3) recorre los perfiles activos; este está sin activar y se recorre aquí.

@pytest.fixture(scope="module")
def recorrido():
    with pytest.MonkeyPatch.context() as m:
        m.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
        r = Recorrido("autonomo")
        yield r
        r.cierra()


def test_f4_el_colaborador_solo_lee_su_agenda_y_nadie_mas_se_queda_fuera(recorrido):
    abiertas, fallos = set(), []
    for clave, ruta in recorrido.rutas().items():
        if "sesion" not in {d.call.__name__ for d in ruta.dependant.dependencies}:
            continue
        suya = re.search(r" /api/(presupuestos|mis-datos)(/|$)", clave)
        r = recorrido.llama(clave, ruta, "profesional")
        if r.status_code != 403:
            abiertas.add(clave)
        for rol in ("admin", "recepcion"):
            r = recorrido.llama(clave, ruta, rol)
            if r.status_code >= 500 or (suya and r.status_code in (403, 422)):
                fallos.append(f"{clave} como {rol}: {r.status_code} {r.text[:100]}")
    assert abiertas == {"GET /api/catalogo", "GET /api/hoy", "GET /api/agenda", "GET /api/espera"}
    assert not fallos, "\n".join(fallos)


def test_f4_lo_que_lee_el_colaborador_no_lleva_importes_ni_clientes_ajenos(recorrido):
    yo = recorrido.personas["profesional"]
    ajenos = [f["n"] for f in recorrido.conn.execute(
        "SELECT TRIM(nombre || ' ' || COALESCE(apellidos, '')) AS n FROM cliente WHERE id NOT IN"
        " (SELECT cliente_id FROM cita WHERE persona_id = ?)", (yo,))]
    assert len(ajenos) > 5
    for clave in ("GET /api/hoy", "GET /api/agenda", "GET /api/espera"):
        r = recorrido.llama(clave, recorrido.rutas()[clave], "profesional")
        assert not [n for n in ajenos if n in r.text], clave
        assert '_cent":' not in r.text.replace(" ", ""), clave
