"""K2 (22/12/2026): la mesa de compra (CO1). Todo inventado. Normas en `test_concesionario_k1.py`."""

import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import coches, db, demo
from centros import mesa_coches as mesa
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

AHORA = datetime(2027, 1, 11, 9, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
REGLAS = {"transporte_cent": 20_000, "puesta_a_punto_cent": 50_000, "gestoria_cent": 10_000, "garantia_cent": 15_000,
          "comision_fija_cent": 5_000, "comision_bp": 200, "comision_en_precio": False, "imprevistos_bp": 300,
          "coste_dia_cent": 500, "dias_previstos": 60, "margen_min_cent": 100_000, "margen_min_bp": 0,
          "escalon_cent": 5_000}


def lote(**extra):
    return {"origen": "Subastas Ejemplo", "marca": "Norvia", "modelo": "Ibis", "tributacion": "rebu",
            "venta_prevista_cent": 1_200_000, **extra}


# --- La cuenta, a mano --------------------------------------------------------------------------------------------

def test_la_cuenta_en_rebu_linea_a_linea():
    # Puja 8.000. Comisión 50 + 2 % = 210; imprevistos 3 % = 240; 60 días a 5 € = 300.
    # Gastos: 200 + 500 + 100 + 150 + 210 + 240 + 300 = 1.700. Margen 4.000: base 3.305,79, cuota 694,21.
    c = mesa.cuenta(lote(), REGLAS, 800_000)
    assert c["gastos_cent"] == 170_000 and c["iva_venta_cent"] == 69_421
    assert c["margen_neto_cent"] == 1_200_000 - 69_421 - 800_000 - 170_000
    assert sum(g["cent"] for g in c["gastos_detalle"]) == c["gastos_cent"]


def test_la_cuenta_con_iva_la_puja_va_sin_el_y_se_deduce():
    # Puja 8.000 sin IVA: se pagan 9.680 y se deducen 1.680. Venta 12.100: 2.100 de IVA.
    c = mesa.cuenta(lote(tributacion="iva", venta_prevista_cent=1_210_000), REGLAS, 800_000)
    assert (c["regimen"], c["compra_cent"], c["iva_compra_deducible_cent"]) == ("general", 968_000, 168_000)
    assert c["margen_neto_cent"] == 1_000_000 - 800_000 - 170_000
    # La misma puja con el IVA ya dentro cuesta menos.
    dentro = mesa.cuenta(lote(tributacion="iva", venta_prevista_cent=1_210_000, puja_con_iva=1), REGLAS, 968_000)
    assert dentro["coste_compra_cent"] == 800_000


def test_la_comision_de_quien_vende_baja_el_margen_del_rebu():
    r = {**REGLAS, "comision_en_precio": True}
    c, sin = mesa.cuenta(lote(), r, 800_000), mesa.cuenta(lote(), REGLAS, 800_000)
    assert c["compra_cent"] == 800_000 + 25_410  # 210 € y su IVA, que en REBU no se deduce (art. 139)
    assert c["gastos_cent"] == sin["gastos_cent"] - 21_000 and c["iva_venta_cent"] < sin["iva_venta_cent"]
    con_iva = mesa.cuenta(lote(tributacion="iva"), r, 800_000)
    assert con_iva["coste_compra_cent"] == 821_000  # con factura con IVA, el de la comisión sí se deduce


def test_los_gastos_del_lote_mandan_sobre_las_reglas_tambien_a_cero():
    assert mesa.cuenta(lote(puesta_a_punto_cent=0), REGLAS, 800_000)["gastos_cent"] == 120_000
    assert mesa.cuenta(lote(puesta_a_punto_cent=90_000), REGLAS, 800_000)["gastos_cent"] == 210_000


# --- La puja máxima -----------------------------------------------------------------------------------------------

def _a_lo_bruto(x, r, regimen=None):
    paso = r["escalon_cent"]
    buenas = [n * paso for n in range(1, x["venta_prevista_cent"] // paso + 1)
              if mesa.cuenta(x, r, n * paso, regimen)["cumple"]]
    return max(buenas) if buenas else None


@pytest.mark.parametrize("x", [
    {}, {"tributacion": "iva"}, {"tributacion": "iva", "puja_con_iva": 1}, {"tributacion": "particular"},
    {"venta_prevista_cent": 350_000}, {"venta_prevista_cent": 200_000}, {"puesta_a_punto_cent": 400_000},
    {"puesta_a_punto_cent": 700_000}, {"puesta_a_punto_cent": 690_000, "venta_prevista_cent": 1_111_100},
    {"venta_prevista_cent": 4_999}])
@pytest.mark.parametrize("r", [{}, {"margen_min_bp": 1500}, {"comision_en_precio": True}, {"escalon_cent": 100_000}])
def test_la_puja_maxima_es_la_que_sale_probandolas_todas(x, r):
    a, b = lote(**x), {**REGLAS, **r}
    assert mesa.puja_maxima(a, b) == _a_lo_bruto(a, b)
    if a["tributacion"] != "iva":
        assert mesa.puja_maxima(a, b, "general") == _a_lo_bruto(a, b, "general")


def test_el_margen_minimo_es_el_mayor_de_los_dos():
    c = mesa.cuenta(lote(), {**REGLAS, "margen_min_bp": 1500}, 800_000)
    assert c["margen_minimo_cent"] == 180_000
    assert mesa.cuenta(lote(), {**REGLAS, "margen_min_bp": 100}, 800_000)["margen_minimo_cent"] == 100_000


def test_puesta_a_punto_mas_cara_que_la_puja_cuenta_sin_rebu():
    x = lote(puesta_a_punto_cent=400_000)
    assert mesa.cuenta(x, REGLAS, 395_000)["regimen"] == "general"  # art. 136.Uno.1.º b)
    assert mesa.cuenta(x, REGLAS, 400_000)["regimen"] == "rebu"


def test_calcular_ensena_el_otro_regimen_y_que_pasa_si_se_vende_mas_barato(conn):
    with pytest.raises(DatoNoValido, match="el dueño tiene que poner las reglas"):
        mesa.calcular(conn, lote())
    mesa.guardar_reglas(conn, REGLAS, 1, AHORA)
    c = mesa.calcular(conn, lote(), 900_000)
    assert c["cuenta_maxima"]["cumple"] and not mesa.cuenta(lote(), REGLAS, c["puja_maxima_cent"] + 5_000)["cumple"]
    assert c["otro_regimen"]["puja_maxima_cent"] < c["puja_maxima_cent"]
    assert c["mas_barato"]["venta_cent"] == 1_140_000
    assert c["mas_barato"]["puja_maxima_cent"] < c["puja_maxima_cent"]
    assert c["cuenta_puja"]["puja_cent"] == 900_000
    nada = mesa.calcular(conn, lote(venta_prevista_cent=200_000))
    assert nada["puja_maxima_cent"] is None and "Ninguna puja" in nada["por_que_no"]
    with pytest.raises(DatoNoValido, match="a cuánto crees"):
        mesa.calcular(conn, lote(venta_prevista_cent=None))
    with pytest.raises(DatoNoValido, match="fuera de España"):
        mesa.calcular(conn, lote(tributacion="fuera"))


def test_reglas_con_historia_y_con_margen(conn):
    with pytest.raises(DatoNoValido, match="margen mínimo"):
        mesa.guardar_reglas(conn, {**REGLAS, "margen_min_cent": 0}, 1, AHORA)
    with pytest.raises(DatoNoValido, match="no tiene sentido"):
        mesa.guardar_reglas(conn, {**REGLAS, "comision_bp": 9000}, 1, AHORA)
    mesa.guardar_reglas(conn, REGLAS, 1, AHORA)
    mesa.guardar_reglas(conn, REGLAS, 1, AHORA)  # iguales: no repite
    mesa.guardar_reglas(conn, {**REGLAS, "transporte_cent": 30_000}, 1, AHORA)
    assert conn.execute("SELECT COUNT(*) FROM mesa_reglas").fetchone()[0] == 2
    assert mesa.reglas(conn)["transporte_cent"] == 30_000


# --- Los lotes ----------------------------------------------------------------------------------------------------

@pytest.fixture
def con_reglas(conn):
    mesa.guardar_reglas(conn, REGLAS, 1, AHORA)
    return conn


def test_pujar_guarda_la_foto_de_la_cuenta(con_reglas):
    conn = con_reglas
    lid = mesa.crear(conn, lote(), 1, AHORA)
    mesa.decidir(conn, lid, "pujado", 1, 800_000, momento=AHORA)
    d = mesa.ficha(conn, lid, AHORA)["decisiones"][0]
    assert (d["puja_cent"], d["gastos_cent"], d["dias_previstos"]) == (800_000, 170_000, 60)
    mesa.guardar_reglas(conn, {**REGLAS, "transporte_cent": 99_000}, 1, AHORA)
    assert mesa.ficha(conn, lid, AHORA)["decisiones"][0]["gastos_cent"] == 170_000  # la foto no cambia
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE lote_calculo SET margen_cent = 0")


def test_pasar_de_la_maxima_es_del_dueno_y_con_motivo(con_reglas):
    conn = con_reglas
    lid = mesa.crear(conn, lote(), 1, AHORA)
    pasada = mesa.ficha(conn, lid, AHORA)["puja_maxima_cent"] + 5_000
    with pytest.raises(DatoNoValido, match="solo la decide el dueño"):
        mesa.decidir(conn, lid, "pujado", 1, pasada, "Lo quiero", momento=AHORA)
    with pytest.raises(DatoNoValido, match="escribe por qué"):
        mesa.decidir(conn, lid, "pujado", 1, pasada, es_dueno=True, momento=AHORA)
    assert conn.execute("SELECT COUNT(*) FROM lote_calculo").fetchone()[0] == 0
    mesa.decidir(conn, lid, "pujado", 1, pasada, "Ya tengo comprador", es_dueno=True, momento=AHORA)
    assert mesa.ficha(conn, lid, AHORA)["estado"] == "pujado"
    with pytest.raises(sqlite3.IntegrityError):  # la base tampoco deja guardarla sin motivo
        conn.execute("INSERT INTO lote_calculo SELECT NULL, lote_id, reglas_id, accion, puja_cent, puja_maxima_cent,"
                     " venta_prevista_cent, gastos_cent, dias_previstos, margen_cent, regimen, cuenta, NULL,"
                     " persona_id, momento FROM lote_calculo")


def test_ganado_pasa_al_stock_una_vez(con_reglas):
    conn = con_reglas
    lid = mesa.crear(conn, lote(), 1, AHORA)
    coche = {"matricula": "0010XXA", "marca": "Norvia", "modelo": "Ibis"}
    compra = {"fecha": "2027-01-11", "canal": "subasta", "tributacion": "rebu", "vendedor_nombre": "Subastas Ejemplo",
              "documento_numero": "S-1", "precio_cent": 790_000}
    with pytest.raises(DatoNoValido, match="lote ganado"):
        mesa.al_stock(conn, lid, coche, compra, 1, AHORA)
    mesa.decidir(conn, lid, "ganado", 1, 790_000, momento=AHORA)
    cid = mesa.al_stock(conn, lid, coche, compra, 1, AHORA)
    assert coches.ficha(conn, cid, AHORA.date())["compra"]["precio_cent"] == 790_000
    for hacer in (lambda: mesa.al_stock(conn, lid, {**coche, "matricula": "0011XXA"}, compra, 1, AHORA),
                  lambda: mesa.decidir(conn, lid, "estudio", 1), lambda: mesa.cambiar(conn, lid, {"km": 1})):
        with pytest.raises(DatoNoValido):
            hacer()
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE lote SET remate_cent = 1 WHERE id = ?", (lid,))


def test_perdido_descartado_y_volver_a_abrir(con_reglas):
    conn = con_reglas
    lid = mesa.crear(conn, lote(), 1, AHORA)
    with pytest.raises(DatoNoValido, match="por qué se descarta"):
        mesa.decidir(conn, lid, "descartado", 1)
    mesa.decidir(conn, lid, "descartado", 1, motivo="Demasiados daños")
    mesa.decidir(conn, lid, "estudio", 1)
    mesa.decidir(conn, lid, "perdido", 1, 950_000)
    f = mesa.ficha(conn, lid, AHORA)
    assert (f["estado"], f["remate_cent"]) == ("perdido", 950_000)
    with pytest.raises(DatoNoValido, match="está perdido"):
        mesa.decidir(conn, lid, "ganado", 1, 1)


def test_la_lista_va_por_la_hora_en_que_cierran_y_marca_lo_fuera_de_precio(con_reglas):
    conn = con_reglas
    mesa.crear(conn, lote(modelo="Sin hora"), 1, AHORA)
    mesa.crear(conn, lote(modelo="Tarde", cierra="2027-01-12T18:00", salida_cent=1_100_000), 1, AHORA)
    mesa.crear(conn, lote(modelo="Pronto", cierra="2027-01-11T08:59", salida_cent=100_000), 1, AHORA)
    x = mesa.lista(conn, ahora=AHORA)
    assert [(v["modelo"], v["cerrado"], v["fuera_de_precio"]) for v in x] == [
        ("Pronto", True, False), ("Tarde", False, True), ("Sin hora", False, False)]


@pytest.mark.parametrize("mal", [{"enlace": "javascript:alert(1)"}, {"tributacion": "otra"}, {"marca": " "},
                                 {"cierra": "mañana"}, {"venta_prevista_cent": 0}])
def test_datos_del_lote_no_validos(con_reglas, mal):
    with pytest.raises(DatoNoValido):
        mesa.crear(con_reglas, lote(**mal), 1, AHORA)


# --- API ----------------------------------------------------------------------------------------------------------

@pytest.fixture
def api(monkeypatch, con_concesionario):
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "concesionario", hoy=AHORA.date())
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    yield http, cab
    conn.close()


def test_api_de_las_reglas_al_stock(api):
    http, cab = api
    ofi = cab["recepcion"]
    assert http.put("/api/mesa/reglas", headers=ofi, json=REGLAS).status_code == 403  # las reglas, el dueño
    assert http.put("/api/mesa/reglas", headers=cab["admin"], json=REGLAS).status_code == 200
    r = http.post("/api/mesa/cuenta", headers=ofi, json={"tributacion": "rebu", "venta_prevista_cent": 1_200_000,
                                                         "puja_cent": 800_000})
    maxima = r.json()["puja_maxima_cent"]
    assert r.json()["cuenta_puja"]["gastos_cent"] == 170_000 and maxima
    r = http.post("/api/lotes", headers=ofi, json=lote(cierra="2027-01-11T18:00"))
    assert r.status_code == 201 and r.json()["calculo"]["puja_maxima_cent"] == maxima
    lid = r.json()["id"]
    assert http.patch(f"/api/lotes/{lid}", headers=ofi, json={"km": 50_000}).json()["km"] == 50_000
    r = http.post(f"/api/lotes/{lid}/decision", headers=ofi, json={"accion": "pujado", "importe_cent": maxima + 5_000,
                                                                   "motivo": "Por si acaso"})
    assert r.status_code == 400 and "dueño" in r.json()["detalle"]
    assert http.post(f"/api/lotes/{lid}/decision", headers=ofi,
                     json={"accion": "ganado", "importe_cent": 700_000}).json()["estado"] == "ganado"
    r = http.post(f"/api/lotes/{lid}/stock", headers=ofi, json={
        "matricula": "0012XXA", "marca": "Norvia", "modelo": "Ibis", "compra": {
            "fecha": "2027-01-11", "canal": "subasta", "tributacion": "rebu", "vendedor_nombre": "Subastas Ejemplo",
            "documento_numero": "S-2", "precio_cent": 700_000}})
    assert r.status_code == 201 and r.json()["referencia"] == "C2027-0001"
    assert http.get("/api/lotes", headers=ofi).json()["lotes"] == []
    assert json.dumps(http.get("/api/lotes?filtro=ganado", headers=ofi).json()).count('"coche_id": 1') == 1


def test_api_el_comercial_no_entra_en_la_mesa(api):
    http, cab = api
    http.put("/api/mesa/reglas", headers=cab["admin"], json=REGLAS)
    http.post("/api/lotes", headers=cab["admin"], json=lote())
    com = cab["profesional"]
    for metodo, ruta, cuerpo in [("get", "/api/mesa/reglas", None), ("put", "/api/mesa/reglas", REGLAS),
                                 ("post", "/api/mesa/cuenta", {"tributacion": "rebu", "venta_prevista_cent": 1}),
                                 ("get", "/api/lotes", None), ("post", "/api/lotes", lote()),
                                 ("get", "/api/lotes/1", None), ("patch", "/api/lotes/1", {"km": 1}),
                                 ("post", "/api/lotes/1/decision", {"accion": "perdido"}),
                                 ("post", "/api/lotes/1/stock", {"marca": "x", "modelo": "y", "compra": {
                                     "fecha": "2027-01-11", "canal": "subasta", "tributacion": "rebu",
                                     "vendedor_nombre": "Ej", "documento_numero": "1", "precio_cent": 1}})]:
        r = getattr(http, metodo)(ruta, headers=com, **({"json": cuerpo} if cuerpo is not None else {}))
        assert r.status_code == 403, ruta


def test_las_pantallas_de_coches_no_pisan_funciones_de_app_js():
    """Los dos archivos comparten el mismo espacio de nombres: una función repetida en `coches.js` cambia la de todos
    los sectores (pasó con `porcentaje`, que dejó «Impuestos» sin abrirse; visto antes de subirlo)."""
    web = Path(app_mod.__file__).parent / "web"
    patron = re.compile(r"^(?:async )?function (\w+)|^(?:const|let|var) (\w+)", re.M)
    nombres = {f: {a or b for a, b in patron.findall((web / f).read_text(encoding="utf-8"))}
               for f in ("app.js", "coches.js")}
    assert len(nombres["app.js"]) > 100 and len(nombres["coches.js"]) > 20
    assert not nombres["app.js"] & nombres["coches.js"]
