"""Repaso de Presupuestos por otra tanda (22/12/2026), que no los había construido. Cada prueba es un fallo encontrado.

- Lo aceptado no se podía anular: si el cliente desistía en plazo, seguía contando como ganado para siempre.
- Presentar dos veces lo mismo (un doble toque) hacía una versión 2 igual y daba la primera por sustituida.
- Si el cliente pedía que saliera su NIF, no había forma de volver a presentarlo.
- El PDF de una versión sustituida o perdida no decía que ya no vale.
- La aceptación en papel ponía en boca del cliente una petición que el programa no ha visto.
- El filtro de la descripción dejaba pasar un apellido suelto, el nombre sin tilde o un teléfono de otro país.
"""

import base64
import shutil
import sqlite3
import subprocess
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import db, demo
from centros import presupuestos as pr
from centros import presupuestos_firma as pf
from centros import presupuestos_ia as ia
from centros import presupuestos_seguimiento as seg
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"
HOY = date.fromisoformat(DIA)
AHORA = datetime.fromisoformat(f"{DIA}T09:00")
FIRMA = base64.b64encode(demo.firma_demo(1)).decode("ascii")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def conn():
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "autonomo", hoy=HOY)
    pr.guardar_datos(c, "Ejemplo Instalaciones", "00000000T", "Calle Inventada 1, Ciudad Demo", "600000100")
    yield c
    c.close()


def _presentado(c, contrato="fuera", **datos):
    pid = pr.crear(c, 1, {"titulo": "Cuadro eléctrico", "contrato": contrato, **datos}, 1, AHORA)
    pr.anadir_linea(c, pid, {"descripcion": "Cuadro", "cantidad_mil": 1000, "precio_cent": 40000}, AHORA)
    return pid, pr.presentar(c, pid, 1, AHORA)


def _aceptado(c, contrato="fuera", **datos):
    pid, vid = _presentado(c, contrato, **datos)
    pf.aceptar(c, vid, 1, "Ana Inventada", firma_base64=FIRMA, empezar_antes=False if contrato in pr.DESISTIMIENTO
               else None, momento=AHORA)
    return pid, vid


def _texto_pdf(datos, tmp_path):
    if not shutil.which("pdftotext"):
        pytest.skip("sin pdftotext en este ordenador")
    ruta = tmp_path / "p.pdf"
    ruta.write_bytes(datos)
    return subprocess.run(["pdftotext", "-layout", str(ruta), "-"], capture_output=True, check=True).stdout.decode()


# --- Anular lo aceptado ---

def test_si_el_cliente_desiste_en_plazo_deja_de_contar_como_aceptado(conn, tmp_path):
    pid, vid = _aceptado(conn)
    antes = pr.version(conn, vid)["aceptacion_documento"]
    luego = AHORA + timedelta(days=20)
    pf.anular(conn, vid, 1, "desistimiento", dia="2027-01-25", nota="Lo mandó por correo", momento=luego)  # último día
    v = pr.ver(conn, pid, luego.date())
    assert v["estado"] == "anulado" and not v["editable"] and not v["sin_presentar"]
    assert pr.lista(conn, luego.date(), "anulado")[0]["total_cent"] == 48400
    assert seg.hoy(conn, luego.date())["aceptados"] == []
    r = seg.como_van(conn, HOY, HOY, luego.date())
    assert r["grupos"]["anulado"] == {"n": 1, "cent": 48400} and r["decididos"] == 1 and r["aceptados_pct"] == 0
    d = pf.documento(conn, vid, luego.date())
    assert d["anulacion"]["devolver_hasta"] == "2027-02-08" and d["integro"] and d["aceptacion"] == antes
    assert "ANULADO el 25/01/2027" in _texto_pdf(pf.hacer_pdf(conn, vid)[1], tmp_path)


@pytest.mark.parametrize("contrato, datos, dice", [
    ("fuera", {"motivo": "desistimiento", "dia": "2027-01-26"}, "acabó el 25/01/2027"),
    ("empresa", {"motivo": "desistimiento", "dia": DIA}, "no tiene plazo para desistir"),
    ("urgente", {"motivo": "desistimiento", "dia": DIA}, "no tiene plazo para desistir"),
    ("fuera", {"motivo": "porque sí"}, "ha desistido en su plazo"),
    ("fuera", {"motivo": "acuerdo", "dia": "2027-01-10"}, "entre el día en que aceptó y hoy"),
    ("fuera", {"motivo": "acuerdo", "dia": "2027-03-01"}, "entre el día en que aceptó y hoy"),
    ("fuera", {"motivo": "acuerdo", "dia": "ayer"}, "no es válido"),
])
def test_cuando_no_se_anula(conn, contrato, datos, dice):
    pid, vid = _aceptado(conn, contrato)
    with pytest.raises(DatoNoValido, match=dice):
        pf.anular(conn, vid, 1, momento=AHORA + timedelta(days=30), **datos)
    assert pr.ver(conn, pid, HOY)["estado"] == "aceptado"


def test_solo_se_anula_lo_aceptado_una_vez_y_no_se_toca(conn):
    _, vid = _presentado(conn)
    with pytest.raises(DatoNoValido, match="perdido"):
        pf.anular(conn, vid, 1, "acuerdo", momento=AHORA)
    with pytest.raises(sqlite3.IntegrityError):  # la base tampoco deja
        conn.execute("INSERT INTO pres_anulacion VALUES (?, 'acuerdo', ?, NULL, ?, 1)", (vid, DIA, f"{DIA}T09:00:00"))
    pid, vid = _aceptado(conn, "empresa")
    pf.anular(conn, vid, 1, "acuerdo", momento=AHORA)
    with pytest.raises(DatoNoValido, match="ya está anulado"):
        pf.anular(conn, vid, 1, "acuerdo", momento=AHORA)
    for sql in ("UPDATE pres_anulacion SET nota = 'x'", "DELETE FROM pres_anulacion"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)
    assert pf.documento(conn, vid, HOY)["anulacion"]["devolver_hasta"] is None
    with pytest.raises(DatoNoValido, match="ya no se cambia"):
        pr.cambiar(conn, pid, {"titulo": "Otro"})
    assert pr.ver(conn, pr.repetir(conn, pid, 1, momento=AHORA)["id"], HOY)["estado"] == "borrador"


def test_api_de_anular_por_rol(conn, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
    http = TestClient(app_mod.crear_app(conn))
    _, vid = _aceptado(conn)
    codigos = {}
    for rol in ("profesional", "recepcion"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        r = http.post(f"/api/presupuestos/versiones/{vid}/anular", json={"motivo": "desistimiento"},
                      headers={"Authorization": "Bearer " + tok})
        codigos[rol] = r.status_code
    assert codigos == {"profesional": 403, "recepcion": 200} and r.json()["estado_visible"] == "anulado"


# --- Presentar ---

def test_presentar_dos_veces_lo_mismo_no_hace_otra_version(conn):
    pid, v1 = _presentado(conn)
    with pytest.raises(DatoNoValido, match="ya está presentado hoy así"):
        pr.presentar(conn, pid, 1, AHORA + timedelta(minutes=1))
    assert pr.version(conn, v1)["estado"] == "presentado"
    # Otro día sí: es la forma de alargar la validez.
    v2 = pr.presentar(conn, pid, 1, AHORA + timedelta(days=1))
    assert pr.version(conn, v2)["valido_hasta"] == "2027-02-11" and pr.version(conn, v1)["estado"] == "sustituido"


def test_si_cambian_los_datos_del_cliente_o_los_mios_se_puede_volver_a_presentar(conn):
    pid, _ = _presentado(conn)
    assert not pr.ver(conn, pid, HOY)["sin_presentar"]
    conn.execute("UPDATE cliente SET fiscal_nombre = 'Ana Inventada SL', fiscal_nif = 'B00000000' WHERE id = 1")
    assert pr.ver(conn, pid, HOY)["sin_presentar"]
    v2 = pr.presentar(conn, pid, 1, AHORA)
    assert "Ana Inventada SL · NIF B00000000" in pr.version(conn, v2)["documento"]
    pr.guardar_datos(conn, "Ejemplo Nuevo", "00000000T", "Calle Inventada 1, Ciudad Demo", "600000100")
    assert "Ejemplo Nuevo" in pr.version(conn, pr.presentar(conn, pid, 1, AHORA))["documento"]


def test_el_pdf_de_lo_que_ya_no_vale_lo_dice(conn, tmp_path):
    pid, v1 = _presentado(conn)
    assert "ya no vale" not in _texto_pdf(pf.hacer_pdf(conn, v1)[1], tmp_path)
    pr.cambiar(conn, pid, {"descuento_bp": 1000}, AHORA)
    v2 = pr.presentar(conn, pid, 1, AHORA)
    assert "SUSTITUIDO por otra versión" in _texto_pdf(pf.hacer_pdf(conn, v1)[1], tmp_path)
    pr.rechazar(conn, v2, 1, "precio", momento=AHORA)
    assert "NO ACEPTADO" in _texto_pdf(pf.hacer_pdf(conn, v2)[1], tmp_path)


def test_en_papel_el_programa_no_habla_por_el_cliente(conn):
    _, vid = _presentado(conn)
    pf.aceptar(conn, vid, 1, "Ana Inventada", medio="papel", fecha_papel=DIA, empezar_antes=True, momento=AHORA)
    doc = pr.version(conn, vid)["aceptacion_documento"]
    assert "Se apunta que en el papel pide expresamente" in doc and "Pido" not in doc and pf.verificar(conn, vid)


# --- Lo que saldría hacia un modelo ---

CLIENTE = {"nombre": "María José", "apellidos": "Garrido del Peñón", "nombre_completo": "María José Garrido del Peñón",
           "fiscal_nombre": "Inventos Garrido SL", "fiscal_nif": "X-0000-T",
           "fiscal_direccion": "Calle Ficticia 9, 2.º B",
           "telefono": "+33 6 00 00 01 02", "email": "mj@interno"}


@pytest.mark.parametrize("texto, no_sale", [
    ("En casa de Garrido, 3 enchufes", "garrido"), ("Para maria jose, 3 enchufes", "maria"),
    ("La señora Peñon quiere 3 enchufes", "peñon"), ("Factura a INVENTOS GARRIDO SL", "inventos"),
    ("Llamar al +33 600000102 antes", "600000102"), ("Llamar al 33-6-00-00-01-02 antes", "01-02"),
    ("Su NIF es X-0000-T, 3 enchufes", "x-0000-t"), ("Está en calle ficticia 9, 2.º b y es un bajo", "ficticia"),
    ("Escribir a mj@interno con 3 fotos", "mj@"),
    ("Mari\u0301a Jose\u0301 quiere 3 enchufes", "jos"),  # tildes sueltas, como las pega un Mac
])
def test_la_descripcion_sale_sin_lo_que_sabe_la_ficha(texto, no_sale):
    limpio = ia.limpiar(texto, CLIENTE)
    assert no_sale not in limpio.lower() and "[" in limpio


def test_limpiar_no_estropea_lo_demas():
    texto = "Instalación del salón: 12,5 m de línea, 3 enchufes y un cuadro. Año 2027, ref. 600"
    assert ia.limpiar(texto, CLIENTE) == texto
    assert ia.limpiar("Pintar la comunidad", {"nombre": "Comunidad Calle Ficticia 8"}) == "Pintar la comunidad"
