"""Repaso de L3 (22/12/2026): lo que su tabla de rutas no miraba.

L3 comprueba la puerta de cada ruta en los once perfiles activos. Aquí: los dos perfiles en preparación
(`concesionario` y `autonomo`), los secretos que no puede devolver ninguna lectura, los textos clínicos que no son
para recepción y los CSV, que no pueden llevar fórmulas. Todo inventado.
"""

import csv
import io
import re
import zipfile

import pytest
from centros import app as app_mod
from centros import clases, exportar, informes, perfiles
from recorrido_rutas import AHORA, ROLES, Recorrido
from test_permisos_rutas import pueden, tabla

# Cambian respecto a la tabla de L3, que es la de los once perfiles activos.
CERRADO_AL_COMERCIAL = {"POST /api/cobros", "GET /api/tickets/{ticket_id}", "GET /api/caja"}
ABIERTO_AL_COLABORADOR = {"GET /api/catalogo", "GET /api/agenda", "GET /api/espera", "GET /api/hoy"}
CLINICOS = {
    "fisio": ("historia_clinica", "nota_sesion", "plan_ejercicios", "plan_ejercicios_linea"),
    "psicologia": ("historia_clinica", "tarea_paciente"),
    "nutricion": ("historia_clinica", "medicion", "objetivo_nutricion", "plan_dieta"),
    "veterinaria": ("historia_animal",),
    "estetica": ("nota_sesion",),
}
TEXTOS_CLINICOS = {"motivo", "antecedentes", "alergias", "medicacion", "habitos", "exploracion", "objetivos", "texto",
                   "ajustes", "nota", "titulo", "indicaciones", "instrucciones", "descripcion"}


@pytest.fixture
def centro(request, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
    r = Recorrido(request.param)
    r.sector = request.param
    yield r
    r.cierra()


def _quien_abre(centro) -> dict[str, set[str]]:
    """De cada ruta con sesión, los roles a los que no les cierra la puerta (403)."""
    permisos, abiertas = tabla(), {}
    for clave, ruta in centro.rutas().items():
        if permisos[clave][1] == "sin sesion":
            continue
        codigos = {rol: centro.llama(clave, ruta, rol).status_code for rol in ROLES}
        assert not {c for c in codigos.values() if c == 422 or c >= 500}, f"{clave}: {codigos}"
        abiertas[clave] = {rol for rol, c in codigos.items() if c != 403}
    return abiertas


def test_los_perfiles_en_preparacion_son_los_que_se_prueban_aqui():
    assert perfiles.en_preparacion() == ["autonomo", "concesionario"]


@pytest.mark.parametrize("centro", ["concesionario"], indirect=True)
def test_puertas_del_concesionario(centro):
    modulos, permisos = perfiles.cargar("concesionario").modulos, tabla()
    for clave, abre in _quien_abre(centro).items():
        modulo, quien = permisos[clave]
        debe = pueden("concesionario", quien) if not modulo or modulo in modulos else set()
        if clave in CERRADO_AL_COMERCIAL:  # K7: la caja la llevan administración y el dueño
            debe = debe - {"profesional"}
        assert abre == debe, f"{clave}: abre a {sorted(abre)} y debería a {sorted(debe)}"


@pytest.mark.parametrize("centro", ["autonomo"], indirect=True)
def test_puertas_del_autonomo(centro):
    permisos, abiertas = tabla(), _quien_abre(centro)
    for clave, abre in abiertas.items():
        # Nunca más abierto que en los demás sectores: el autónomo solo cierra (ni factura, ni cobra).
        assert abre <= pueden("autonomo", permisos[clave][1]), f"{clave}: abre a {sorted(abre)}"
    colaborador = {c for c, abre in abiertas.items() if "profesional" in abre}
    assert colaborador == ABIERTO_AL_COLABORADOR


# --- Secretos ---


def test_ninguna_huella_ni_contrasena_sale_en_la_exportacion():
    """Si alguien añade otra columna de PIN o de contraseña, tiene que decir aquí que no sale."""
    r = Recorrido("fit")
    try:
        secretas = {(t, c["name"]) for t in exportar.tablas(r.conn) for c in r.conn.execute(f"PRAGMA table_info({t})")
                    if re.search("pin_hash|contrasena", c["name"])}
        assert ("cliente", "socio_pin_hash") in secretas and secretas <= exportar.OCULTAS
    finally:
        r.cierra()


@pytest.mark.parametrize("centro", ["fit"], indirect=True)
def test_la_huella_del_pin_del_socio_no_sale_del_programa(centro):
    """La ficha del cliente se la daba a los tres roles y la exportación la llevaba: con seis cifras, el PIN se
    adivina probándolas todas fuera del programa, sin el límite de intentos."""
    socio = centro.conn.execute("SELECT id FROM cliente WHERE socio_pin_hash IS NULL ORDER BY id").fetchone()["id"]
    codigo = clases.dar_acceso(centro.conn, socio)["codigo"]
    huella = centro.conn.execute("SELECT socio_pin_hash FROM cliente WHERE id = ?", (socio,)).fetchone()[0]
    assert huella.startswith("scrypt$")
    for rol in ROLES:
        r = centro.http.get(f"/api/clientes/{socio}", headers=centro.sesion(rol))
        assert r.status_code == 200 and r.json()["cliente"]["socio_codigo"] == codigo
        assert "socio_pin_hash" not in r.text and "scrypt$" not in r.text, rol
    r = centro.http.get("/api/exportar.zip", headers=centro.sesion("admin"))
    assert r.status_code == 200
    z = zipfile.ZipFile(io.BytesIO(r.content))
    assert codigo in z.read("tablas/cliente.csv").decode("utf-8-sig")
    for nombre in z.namelist():
        assert b"scrypt$" not in z.read(nombre), nombre


@pytest.mark.parametrize("centro", ["peluqueria"], indirect=True)
def test_el_servidor_de_correo_del_centro_no_es_para_el_profesional(centro):
    centro.conn.execute("UPDATE correo_config SET servidor = 'smtp.inventado.invalid', usuario = 'buzon-inventado',"
                        " remitente = 'centro@inventado.invalid'")
    centro.conn.commit()
    leido = {rol: centro.http.get("/api/avisos/config", headers=centro.sesion(rol)) for rol in ROLES}
    assert all(r.status_code == 200 for r in leido.values())
    assert "inventado" not in leido["profesional"].text and leido["profesional"].json()["correo"]["modo"] == "prueba"
    assert all("smtp.inventado.invalid" in leido[rol].text for rol in ("admin", "recepcion"))


@pytest.mark.parametrize("centro", ["peluqueria"], indirect=True)
def test_ningun_csv_lleva_formulas(centro):
    """Un proveedor o un producto (que puede venir de un archivo importado) no llega a la hoja de la gestoría como una
    fórmula. El libro de facturas ya lo evitaba; el de gastos y los informes, no."""
    conn, cab = centro.conn, centro.sesion("admin")
    for (disparador,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'").fetchall():
        conn.execute(f'DROP TRIGGER "{disparador}"')
    for t, campo in (("gasto", "proveedor"), ("gasto", "concepto"), ("gasto", "numero_factura"),
                     ("servicio", "nombre"), ("producto", "nombre"), ("persona", "nombre"),
                     ("linea_ticket", "descripcion"), ("factura", "destinatario_nombre")):
        conn.execute(f"UPDATE {t} SET {campo} = '=1+1 ' || {campo} WHERE {campo} IS NOT NULL")
    conn.commit()
    fechas = {"desde": "2026-11-01", "hasta": "2027-01-31"}
    rutas = ["/api/gastos.csv", "/api/facturas/libro.csv"] + [f"/api/informes/{t}.csv" for t in informes.TABLAS_CSV]
    protegidas = {}
    for ruta in rutas:
        r = centro.http.get(ruta, params=fechas, headers=cab)
        assert r.status_code == 200, ruta
        celdas = [c for fila in csv.reader(io.StringIO(r.text.lstrip("\ufeff")), delimiter=";") for c in fila]
        assert not [c for c in celdas if c.startswith("=")], ruta
        protegidas[ruta] = sum(c.startswith("'=") for c in celdas)
    assert {r for r, n in protegidas.items() if not n} <= {"/api/informes/dias.csv", "/api/facturas/libro.csv"}


# --- Textos clínicos ---


@pytest.mark.parametrize("centro", sorted(CLINICOS), indirect=True)
def test_recepcion_solo_lee_alergias_y_medicacion_de_lo_clinico(centro):
    """Marca cada texto clínico y lee todo lo que recepción puede leer. Quien trata sí los ve: si no, no probaría
    nada. A recepción solo le llegan las alergias y la medicación, como aviso de la cita (FI1) y de la ficha del animal
    (VE1): si también debe ser así en psicología, es la pregunta 23.c de docs/21. Dental no está por lo mismo:
    recepción ve allí el odontograma."""
    conn = centro.conn
    for (disparador,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'").fetchall():
        conn.execute(f'DROP TRIGGER "{disparador}"')  # lo clínico no se puede cambiar: aquí solo para marcarlo
    for t in CLINICOS[centro.sector]:
        columnas = {c["name"] for c in conn.execute(f"PRAGMA table_info({t})")} & TEXTOS_CLINICOS
        assert columnas, t
        for c in sorted(columnas):
            assert conn.execute(f"UPDATE {t} SET {c} = COALESCE({c}, '') || 'MARCA-{t}.{c}-MARCA'").rowcount, t
    conn.commit()
    leidas, vistas = 0, {"recepcion": {}, "profesional": {}}
    for clave, ruta in centro.rutas().items():
        if not clave.startswith("GET ") or tabla()[clave][1] == "sin sesion":
            continue
        for rol, vista in vistas.items():
            respuestas = [centro.llama(clave, ruta, rol, n) for n in (range(1, 13) if "{" in ruta.path else (1,))]
            if ruta.path == "/api/agenda":  # sin día sale la de hoy, que en la demo no tiene citas
                respuestas.append(centro.http.get("/api/agenda", params={"dia": "2027-01-13", "vista": "semana"},
                                                  headers=centro.sesion(rol)))
                assert respuestas[-1].json()["citas"]
            for r in respuestas:
                leidas += rol == "recepcion" and r.status_code == 200
                for campo in re.findall("MARCA-([a-z_.]+)-MARCA", r.text):
                    vista.setdefault(campo, set()).add(ruta.path)
    assert leidas > 50
    assert {campo.split(".")[0] for campo in vistas["profesional"]} == set(CLINICOS[centro.sector])
    avisos = {}
    if centro.sector in ("fisio", "psicologia", "nutricion"):
        avisos = {f"historia_clinica.{c}": {"/api/agenda"} for c in ("alergias", "medicacion")}
    if centro.sector == "veterinaria":
        avisos = {f"historia_animal.{c}": {"/api/agenda", "/api/animales/{animal_id}"}
                  for c in ("alergias", "medicacion")}
    assert vistas["recepcion"] == avisos
