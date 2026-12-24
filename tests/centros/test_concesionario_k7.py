"""K7 (22/12/2026): los arreglos de la auditoría de Concesionario (K6), uno a uno. Todo inventado."""

import base64
import csv
import io
import json
import zipfile
from datetime import datetime
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import coches, db, demo, exportar, gastos
from centros import venta_coches as venta
from fastapi.testclient import TestClient

AHORA = datetime(2027, 1, 11, 9, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}
WEB = Path(app_mod.__file__).parent / "web"


@pytest.fixture
def api(monkeypatch, con_concesionario):
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "concesionario", ahora=AHORA)
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    yield http, cab, conn
    conn.close()


# --- F1: el comercial, sin caja ni tickets ------------------------------------------------------------------------

COBRO = {"lineas": [{"tipo": "producto", "ref_id": 1}], "pagos": [{"forma": "tarjeta", "importe_cent": 100}]}


@pytest.mark.parametrize("metodo,ruta", [("GET", "/api/caja"), ("GET", "/api/tickets/1"), ("POST", "/api/cobros")])
def test_f1_el_comercial_no_tiene_caja(api, metodo, ruta):
    http, cab, _ = api
    cuerpo = {"json": COBRO} if metodo == "POST" else {}
    r = http.request(metodo, ruta, headers=cab["profesional"], **cuerpo)
    assert r.status_code == 403 and "administración" in r.text
    assert http.request(metodo, ruta, headers=cab["recepcion"], **cuerpo).status_code != 403


def test_f1_el_comercial_sigue_viendo_clientes_y_coches(api):
    http, cab, _ = api
    for ruta in ("/api/clientes", "/api/clientes/1", "/api/coches", "/api/agenda", "/api/hoy"):
        assert http.get(ruta, headers=cab["profesional"]).status_code == 200, ruta


# --- F3: exportar -------------------------------------------------------------------------------------------------

def _hoja(z, nombre):
    return list(csv.DictReader(io.StringIO(z.read(nombre).decode("utf-8-sig")), delimiter=";"))


def test_f3_el_zip_lleva_los_coches_sus_ventas_y_los_lotes(api):
    http, cab, conn = api
    r = http.get("/api/exportar.zip", headers=cab["admin"])
    z = zipfile.ZipFile(io.BytesIO(r.content))
    stock, ventas, lotes = (_hoja(z, n) for n in ("coches.csv", "ventas_coches.csv", "lotes.csv"))
    assert len(stock) == conn.execute("SELECT COUNT(*) FROM coche").fetchone()[0]
    assert len(lotes) == conn.execute("SELECT COUNT(*) FROM lote").fetchone()[0]
    uno = next(c for c in stock if c["Modelo"] == "Terral")
    assert (uno["Precio de compra"], uno["IVA de la compra"], uno["Gastos sin IVA"]) == ("13310,00", "2310,00",
                                                                                         "820,00")
    # La venta con pérdida: 6.950 - 6.800 - 1.240 de taller - 26,03 de IVA del margen. Un número, no un texto.
    assert [v["Ha dejado"] for v in ventas if v["Modelo"] == "Bora"] == ["-1116,03"]
    assert "ventas_coches.csv" in z.read("LEEME.txt").decode()
    for rol in ("recepcion", "profesional"):
        assert http.get("/api/exportar.zip", headers=cab[rol]).status_code == 403


def test_f3_van_tambien_los_archivos_de_los_papeles(conn, tmp_path):
    cid = coches.crear(conn, {"matricula": "0001XXA", "marca": "Norvia", "modelo": "Ibis", "estado": "preparacion"},
                       {"fecha": "2027-01-02", "canal": "subasta", "tributacion": "rebu", "precio_cent": 800_000,
                        "vendedor_nombre": "Subastas Ejemplo", "documento_numero": "S-1"}, 1, AHORA)
    coches.apuntar_documento(conn, cid, {"tipo": "permiso", "fecha": "2027-01-02", "contenido_base64":
                                         base64.b64encode(b"%PDF-1.4 inventado").decode()}, 1, tmp_path, AHORA)
    huella = conn.execute("SELECT sha256 FROM coche_documento").fetchone()[0]
    _, contenido = exportar.exportar(conn, 1, tmp_path)
    assert f"archivos/{huella}" in zipfile.ZipFile(io.BytesIO(contenido)).namelist()


@pytest.mark.parametrize("valor,sale", [("-1116,03", "-1116,03"), ("-1+1", "'-1+1"), ("=1", "'=1"),
                                        ("-5,00\n=1", "'-5,00\n=1")])
def test_f3_solo_un_importe_negativo_deja_de_ir_como_texto(valor, sale):
    assert exportar._texto(valor) == sale


# --- F4: la caja solo vende productos -----------------------------------------------------------------------------

def test_f4_la_caja_no_vende_visitas_ni_bonos(api):
    http, cab, _ = api
    r = http.post("/api/cobros", headers=cab["admin"], json={
        "lineas": [{"tipo": "servicio", "ref_id": 1}],
        "pagos": [{"forma": "tarjeta", "importe_cent": 100}]})
    assert r.status_code == 400 and "ficha" in r.text


# --- F5: los coches del cliente -----------------------------------------------------------------------------------

def test_f5_la_ficha_del_cliente_trae_sus_coches_sin_compra_ni_margen(api):
    http, cab, conn = api
    comprador = conn.execute("SELECT cliente_id FROM coche_venta ORDER BY id DESC").fetchone()[0]
    r = http.get(f"/api/clientes/{comprador}/coches", headers=cab["profesional"])
    (x,) = r.json()["coches"]
    assert x["que"] == "comprado" and x["falta_cent"] == 1_540_000 and not x["entregado"]
    assert not {"compra", "coste_cent", "margen_cent", "resultado"} & set(x)
    apartado = conn.execute("SELECT cliente_id FROM coche_reserva WHERE estado = 'viva'").fetchone()[0]
    (y,) = http.get(f"/api/clientes/{apartado}/coches", headers=cab["profesional"]).json()["coches"]
    assert y["que"] == "reservado" and y["senal_cent"] == 30_000
    assert http.get("/api/clientes/9999/coches", headers=cab["admin"]).status_code == 404


def test_f5_una_reserva_anulada_ya_no_sale(api):
    _, _, conn = api
    f = conn.execute("SELECT coche_id, cliente_id FROM coche_reserva WHERE estado = 'viva'").fetchone()
    venta.anular_reserva(conn, f["coche_id"], "Se lo ha pensado", 1, 30_000, "tarjeta", AHORA)
    assert venta.de_cliente(conn, f["cliente_id"], AHORA.date()) == []


# --- F6, F8 y F10 -------------------------------------------------------------------------------------------------

def test_f6_la_mesa_recuerda_la_ultima_subasta(api):
    http, cab, _ = api
    assert http.get("/api/lotes", headers=cab["admin"]).json()["ultimo_origen"] == "Subastas Ejemplo"


def test_f8_la_nota_de_impuestos_explica_los_coches(api):
    _, _, conn = api
    assert "art. 137.Uno" in gastos.resumen_trimestre(conn, 2026, 4)["nota"]


def test_f8_sin_coches_la_nota_no_habla_de_ellos(conn):
    assert "coches" not in gastos.resumen_trimestre(conn, 2026, 4)["nota"]


def test_f10_la_ficha_guarda_lo_que_se_calculo_en_la_mesa(api):
    http, cab, conn = api
    f = conn.execute("SELECT l.coche_id, x.margen_cent, x.cuenta FROM lote l JOIN lote_calculo x ON x.lote_id = l.id"
                     " WHERE l.coche_id IS NOT NULL AND x.accion = 'ganado' ORDER BY l.id").fetchone()
    p = http.get(f"/api/coches/{f['coche_id']}", headers=cab["admin"]).json()["previsto"]
    assert p["margen_cent"] == f["margen_cent"] and p["gastos_cent"] == json.loads(f["cuenta"])["gastos_cent"] > 0
    assert "previsto" not in http.get(f"/api/coches/{f['coche_id']}", headers=cab["profesional"]).json()
    sin_lote = conn.execute("SELECT id FROM coche WHERE id NOT IN (SELECT coche_id FROM lote WHERE coche_id IS NOT"
                            " NULL)").fetchone()[0]
    assert http.get(f"/api/coches/{sin_lote}", headers=cab["admin"]).json()["previsto"] is None


# --- F2 y F7: la pantalla (lo demás se mira con `auditoria/recorrido.py`) -------------------------------------------

def test_la_pantalla_quita_la_caja_al_comercial_y_usa_su_informe():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert 'if (vista === "caja" && esComercial()) vista = "hoy";' in js
    assert 'if (tieneModulo("coches")) return informeCoches(' in js
    assert "async function informeCoches(" in (WEB / "coches.js").read_text(encoding="utf-8")
