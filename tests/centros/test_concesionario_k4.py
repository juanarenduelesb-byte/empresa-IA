"""K4 (22/12/2026): lotes desde un archivo (CO2), búsquedas (CO3) y previsto contra real (CO6), en lo que no depende de
salir a internet. Todo inventado: ningún archivo imita el de una subasta de verdad."""

import base64
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import coches, db, demo, facturacion
from centros import lotes_coches as lotes
from centros import mesa_coches as mesa
from centros import venta_coches as venta
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

HOY = date(2027, 1, 11)
AHORA = datetime(2027, 1, 11, 9, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
REGLAS = {"transporte_cent": 20_000, "puesta_a_punto_cent": 50_000, "gestoria_cent": 10_000, "garantia_cent": 0,
          "comision_fija_cent": 0, "comision_bp": 0, "comision_en_precio": False, "imprevistos_bp": 0,
          "coste_dia_cent": 500, "dias_previstos": 40, "margen_min_cent": 100_000, "margen_min_bp": 0,
          "escalon_cent": 5_000}
CSV = """Lote;Marca;Modelo;Matrícula;Año;Km;Combustible;Precio salida;Cierre;Hora;IVA;PVP
A-1;Norvia;Lince;0101 XXA;2021;52.300 km;Gasolina;7.500,00 €;12/01/2027;18:30;REBU;12.400
A-2;Aldera;Terral;0102XXA;15/03/2020;96100;Diésel;9000;12/01/2027 12:00;;IVA;15.900
A-3;Tarsis;;0103XXA;2018;1;Gasolina;1;;;REBU;
A-4;Tarsis;Uno;0104XXA;2018;1;Vapor;1;;;REBU;
A-5;Tarsis;Uno;0105XXA;2018;1;GLP;1;;;IVA no deducible;
A-1;Norvia;Otro;0106XXA;2018;1;GLP;1;;;;
A-7;Tarsis;Dos;0107XXA;;;;;13/01/2027;25:00;;
A-8;Tarsis;Tres;;;;;;13/01/2027;;;
"""


def b64(texto, codec="utf-8"):
    return base64.b64encode(texto.encode(codec)).decode()


def _columnas(texto=CSV):
    return lotes.sugerir(texto.splitlines()[0].split(";"))


@pytest.fixture
def mesa_lista(conn):
    mesa.guardar_reglas(conn, REGLAS, 1, AHORA)
    facturacion.datos_emisor(conn, "B00000000", "Calle Ejemplo 1")
    return conn


# --- CO2: el archivo ----------------------------------------------------------------------------------------------

def test_propone_las_columnas_por_su_titulo():
    c = _columnas()
    assert c == {"numero": 0, "marca": 1, "modelo": 2, "matricula": 3, "matriculado": 4, "km": 5, "combustible": 6,
                 "salida": 7, "cierra": 8, "cierra_hora": 9, "iva": 10, "venta": 11}
    assert lotes.sugerir(["Precio", "Precio de salida", "Make"]) == {"salida": 1, "marca": 2}


def test_vista_previa_fila_a_fila_sin_guardar_nada(mesa_lista):
    conn = mesa_lista
    v = lotes.importar_lotes(conn, b64(CSV), "lotes.csv", "Subastas Ejemplo", _columnas(), "rebu", 1, momento=AHORA)
    assert [f["estado"] for f in v["filas"]] == ["entra", "entra", "error", "error", "error", "ya_esta", "error",
                                                 "entra"]
    assert v["cuantos"] == {"entra": 3, "ya_esta": 1, "error": 4} and not v["guardado"]
    motivos = [f["motivo"] for f in v["filas"]]
    assert "modelo" in motivos[2] and "Combustible" in motivos[3] and "IVA" in motivos[4] and "Hora" in motivos[6]
    assert v["filas"][0]["fila"] == 2 and v["filas"][0]["puja_maxima_cent"]
    assert conn.execute("SELECT COUNT(*) FROM lote").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM lote_plantilla").fetchone()[0] == 0


def test_guardar_da_de_alta_las_buenas_y_recuerda_las_columnas(mesa_lista):
    conn = mesa_lista
    v = lotes.importar_lotes(conn, b64(CSV), "lotes.csv", "Subastas Ejemplo", _columnas(), "rebu", 1, guardar=True,
                             momento=AHORA)
    x = {f["numero"]: f for f in mesa.lista(conn, ahora=AHORA)}
    assert set(x) == {"A-1", "A-2", "A-8"}
    assert (x["A-1"]["salida_cent"], x["A-1"]["km"], x["A-1"]["cierra"], x["A-1"]["tributacion"]) == (
        750_000, 52_300, "2027-01-12T18:30", "rebu")
    assert (x["A-2"]["cierra"], x["A-2"]["tributacion"], x["A-2"]["matriculado"]) == (
        "2027-01-12T12:00", "iva", "2020-03-15")
    assert x["A-8"]["cierra"] == "2027-01-13T23:59"
    assert x["A-1"]["puja_maxima_cent"] == v["filas"][0]["puja_maxima_cent"]
    # Solo el año: se marca, para no inventar un día en la ficha ni en la factura.
    assert (x["A-1"]["matriculado"], x["A-1"]["solo_anio"], x["A-2"]["solo_anio"]) == ("2021-01-01", 1, 0)
    # La segunda vez: recuerda las columnas de esa subasta y no repite lo que sigue abierto.
    a = lotes.analizar(conn, b64(CSV), "otro.csv", "Subastas Ejemplo")
    assert a["recordada"] and a["columnas"] == _columnas()
    assert not lotes.analizar(conn, b64(CSV), "otro.csv", "Otra Subasta")["recordada"]
    with pytest.raises(DatoNoValido, match="ningún lote nuevo"):
        lotes.importar_lotes(conn, b64(CSV), "lotes.csv", "Subastas Ejemplo", _columnas(), "rebu", 1, guardar=True)


def test_un_lote_cerrado_puede_volver_a_salir(mesa_lista):
    conn = mesa_lista
    pide = lambda: lotes.importar_lotes(conn, b64(CSV), "l.csv", "Subastas Ejemplo", _columnas(), "rebu", 1,  # noqa: E731
                                        guardar=True, momento=AHORA)
    pide()
    mesa.decidir(conn, 1, "perdido", 1)
    assert pide()["cuantos"]["entra"] == 1


@pytest.mark.parametrize("cambio,error", [
    ({"columnas": {"marca": 1}}, "cuál el modelo"), ({"columnas": {"marca": 1, "modelo": 1}}, "dos datos"),
    ({"columnas": {"marca": 1, "modelo": 2, "cuenta": 3}}, "no existe"), ({"origen": " "}, "subasta"),
    ({"tributacion": "nada"}, "IVA")])
def test_importar_con_datos_que_no_valen(mesa_lista, cambio, error):
    d = {"origen": "Subastas Ejemplo", "columnas": _columnas(), "tributacion": "rebu", **cambio}
    with pytest.raises(DatoNoValido, match=error):
        lotes.importar_lotes(mesa_lista, b64(CSV), "l.csv", persona_id=1, **d)


def test_archivo_sin_titulos_y_con_enlace_peligroso(mesa_lista):
    v = lotes.importar_lotes(mesa_lista, b64("Norvia;Uno;javascript:alert(1)\nNorvia;Dos;https://ejemplo.invalid/2"),
                             "l.csv", "Subastas Ejemplo", {"marca": 0, "modelo": 1, "enlace": 2}, "iva", 1,
                             con_titulos=False)
    assert [(f["fila"], f["estado"]) for f in v["filas"]] == [(1, "error"), (2, "entra")]


@pytest.mark.parametrize("texto,es", [("REBU", "rebu"), ("Régimen de margen", "rebu"), ("IVA 21 %", "iva"),
                                      ("VAT", "iva"), ("", "particular"), ("Régimen general", "iva")])
def test_como_va_el_iva(texto, es):
    assert lotes._tributacion(texto, "particular") == es


@pytest.mark.parametrize("texto", ["IVA no deducible", "Sin IVA", "no VAT", "¿?x"])
def test_si_el_iva_no_esta_claro_no_se_adivina(texto):
    with pytest.raises(DatoNoValido):
        lotes._tributacion(texto, "rebu")


# --- CO3: búsquedas -----------------------------------------------------------------------------------------------

def _lote(**extra):
    return {"marca": "Norvia", "modelo": "Ibis Familiar", "combustible": "hibrido", "cambio": None, "km": 74_000,
            "matriculado": "2022-04-05", "salida_cent": 900_000, "puja_maxima_cent": 950_000, **extra}


def _busca(**extra):
    return {"marcas": None, "modelos": None, "combustible": None, "cambio": None, "anio_min": None, "km_max": None,
            "salida_max_cent": None, "en_precio": 0, **extra}


@pytest.mark.parametrize("b,encaja", [
    ({"marcas": "aldera, NORVIA"}, True), ({"marcas": "Nor"}, False), ({"modelos": "ibis"}, True),
    ({"modelos": "ibi"}, False), ({"combustible": "diesel"}, False), ({"cambio": "manual"}, False),
    ({"anio_min": 2022}, True), ({"anio_min": 2023}, False), ({"km_max": 74_000}, True), ({"km_max": 73_999}, False),
    ({"salida_max_cent": 899_999}, False), ({"en_precio": 1}, True)])
def test_encaja(b, encaja):
    assert (lotes.encaja(_busca(**b), _lote()) is not None) == encaja


@pytest.mark.parametrize("b,falta", [({"anio_min": 2000}, "matriculado"), ({"km_max": 1_000_000}, "km"),
                                     ({"salida_max_cent": 10**9}, "salida_cent"), ({"en_precio": 1}, "salida_cent"),
                                     ({"en_precio": 1}, "puja_maxima_cent")])
def test_si_no_se_sabe_no_encaja(b, falta):
    assert lotes.encaja(_busca(**b), _lote(**{falta: None})) is None


def test_los_que_encajan_llevan_su_porque_y_el_texto_para_copiar(mesa_lista):
    conn = mesa_lista
    lotes.importar_lotes(conn, b64(CSV), "l.csv", "Subastas Ejemplo", _columnas(), "rebu", 1, guardar=True,
                         momento=AHORA)
    lotes.guardar_busqueda(conn, {"nombre": "Gasolina con pocos km", "combustible": "gasolina", "km_max": 60_000}, 1)
    x = lotes.que_encajan(conn, AHORA)
    assert len(x) == 1 and x[0]["busquedas"][0]["motivos"] == ["gasolina", "52.300 km"]
    assert "Norvia Lince" in x[0]["aviso"] and "Cierra el 12/01/2027 a las 18:30" in x[0]["aviso"]
    assert "Tu puja máxima" in x[0]["aviso"]
    assert lotes.que_encajan(conn, AHORA + timedelta(days=2)) == []  # ya ha cerrado
    lotes.guardar_busqueda(conn, {"nombre": "Gasolina con pocos km", "combustible": "gasolina", "activa": False}, 1, 1)
    assert lotes.que_encajan(conn, AHORA) == []


def test_una_busqueda_vacia_o_repetida_no_vale(conn):
    with pytest.raises(DatoNoValido, match="al menos una"):
        lotes.guardar_busqueda(conn, {"nombre": "Todo"}, 1)
    lotes.guardar_busqueda(conn, {"nombre": "Norvia", "marcas": "Norvia"}, 1)
    with pytest.raises(DatoNoValido, match="Ya hay"):
        lotes.guardar_busqueda(conn, {"nombre": "Norvia", "km_max": 1}, 1)
    with pytest.raises(NoEncontrado):
        lotes.guardar_busqueda(conn, {"nombre": "Otra", "km_max": 1}, 1, 99)
    lotes.borrar_busqueda(conn, 1)
    with pytest.raises(NoEncontrado):
        lotes.borrar_busqueda(conn, 1)


# --- CO6: lo aprendido --------------------------------------------------------------------------------------------

def _de_la_mesa_a_la_venta(conn, n, prevista, vendido, taller, dias=50):
    """Un lote ganado en 6.000 €, con su factura de taller, vendido `dias` días después."""
    compra = AHORA - timedelta(days=dias)
    lid = mesa.crear(conn, {"origen": "Subastas Ejemplo", "marca": "Norvia", "modelo": "Ibis", "tributacion": "rebu",
                            "venta_prevista_cent": prevista}, 1, compra)
    mesa.decidir(conn, lid, "ganado", 1, 600_000, momento=compra)
    cid = mesa.al_stock(conn, lid, {"matricula": f"{n:04d}XXA", "marca": "Norvia", "modelo": "Ibis",
                                    "estado": "a_la_venta", "precio_cent": vendido},
                        {"fecha": compra.date().isoformat(), "canal": "subasta", "tributacion": "rebu",
                         "vendedor_nombre": "Subastas Ejemplo", "documento_numero": str(n), "precio_cent": 600_000}, 1,
                        compra)
    coches.apuntar_gasto(conn, cid, {"tipo": "taller", "concepto": "Taller", "fecha": compra.date().isoformat(),
                                     "base_cent": taller, "iva_cent": 0}, 1, AHORA)
    cl = crear_cliente(conn, "Ana", str(n), fiscal_nif="00000000T", fiscal_direccion="Calle Inventada 1")
    venta.vender(conn, cid, {"cliente_id": cl, "precio_cent": vendido, "consumidor": False}, 1, momento=AHORA)


def test_previsto_y_real_y_ningun_consejo_con_pocas_ventas(mesa_lista):
    conn = mesa_lista
    assert lotes.previsto_y_real(conn, HOY)["resumen"] is None
    for n in range(4):
        _de_la_mesa_a_la_venta(conn, n, 1_000_000, 900_000, 100_000)
    r = lotes.previsto_y_real(conn, HOY)
    f = r["coches"][0]
    # Previsto sin los días en casa: 200 + 500 + 100 = 800 €; de verdad, 1.000 € de taller.
    assert (f["venta_pct"], f["gastos_previstos_cent"], f["gastos_de_mas_cent"], f["dias_de_mas"]) == (
        -10.0, 80_000, 20_000, 10)
    # Previsto: 10.000 − 694,21 de IVA − 6.000 − 800. Real: 9.000 − 520,66 − 6.000 − 1.000.
    assert (f["margen_previsto_cent"], f["margen_cent"]) == (250_579, 147_934)
    assert r["numero"] == 4 and r["consejos"] == []
    _de_la_mesa_a_la_venta(conn, 9, 1_000_000, 900_000, 100_000)
    c = " ".join(lotes.previsto_y_real(conn, HOY)["consejos"])
    assert "10 % por debajo" in c and "200,00 €" in c and "10 días más" in c


def test_si_las_reglas_aciertan_lo_dice_y_un_coche_raro_no_lo_mueve(mesa_lista):
    conn = mesa_lista
    for n in range(5):
        _de_la_mesa_a_la_venta(conn, n, 1_000_000, 1_000_000, 80_000, dias=42)
    _de_la_mesa_a_la_venta(conn, 8, 1_000_000, 610_000, 900_000, dias=300)
    assert lotes.previsto_y_real(conn, HOY)["consejos"] == [
        "Tus reglas aciertan: en tus 6 coches de la mesa, lo previsto y lo real van cerca."]


def test_un_coche_que_no_vino_de_la_mesa_o_rectificado_no_cuenta(mesa_lista):
    conn = mesa_lista
    _de_la_mesa_a_la_venta(conn, 1, 1_000_000, 900_000, 100_000)
    venta.rectificar(conn, venta.venta_vigente(conn, 1)["factura_id"], "Se echa atrás", 1, momento=AHORA)
    assert lotes.previsto_y_real(conn, HOY)["numero"] == 0
    assert lotes.vendidos_parecidos(conn, "Norvia", "Ibis")["numero"] == 0


def test_a_cuanto_se_vendieron_los_parecidos(mesa_lista):
    conn = mesa_lista
    for n, precio in enumerate((900_000, 1_100_000)):
        _de_la_mesa_a_la_venta(conn, n, 1_000_000, precio, 1)
    assert lotes.vendidos_parecidos(conn, "NORVIA", "ibis")["propuesta_cent"] is None  # con dos no se propone nada
    _de_la_mesa_a_la_venta(conn, 5, 1_000_000, 1_000_000, 1)
    p = lotes.vendidos_parecidos(conn, "NORVIA", "ibis")
    assert (p["numero"], p["propuesta_cent"]) == (3, 1_000_000)
    assert lotes.vendidos_parecidos(conn, "Norvia", "Ibis Familiar")["numero"] == 0


# --- API ----------------------------------------------------------------------------------------------------------

@pytest.fixture
def api(monkeypatch, con_concesionario):
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "concesionario", hoy=HOY)
    mesa.guardar_reglas(conn, REGLAS, 1, AHORA)
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    yield http, cab
    conn.close()


def test_api_archivo_busquedas_y_permisos(api):
    http, cab = api
    ofi, com = cab["recepcion"], cab["profesional"]
    archivo = {"nombre": "lotes.csv", "contenido_base64": b64(CSV, "cp1252"), "origen": "Subastas Ejemplo"}
    a = http.post("/api/lotes/archivo", headers=ofi, json=archivo).json()
    assert a["columnas"]["marca"] == 1 and a["filas"] == 8
    pide = {**archivo, "columnas": a["columnas"], "tributacion": "rebu"}
    assert http.post("/api/lotes/importar", headers=ofi, json=pide).json()["guardado"] is False
    assert http.post("/api/lotes/importar", headers=ofi, json={**pide, "guardar": True}).json()["cuantos"]["entra"] == 3
    assert http.post("/api/lotes/importar", headers=ofi, json={**pide, "columnas": {"marca": -1, "modelo": 2}}
                     ).status_code == 400
    b = {"nombre": "Norvia", "marcas": "Norvia"}
    assert http.post("/api/lotes/busquedas", headers=ofi, json=b).status_code == 201
    assert len(http.get("/api/lotes/encajan", headers=ofi).json()["lotes"]) == 1
    assert http.put("/api/lotes/busquedas/1", headers=ofi, json={**b, "activa": False}).status_code == 200
    assert http.get("/api/lotes/aprendido", headers=ofi).json()["numero"] == 0
    assert http.get("/api/lotes/parecidos?marca=Norvia&modelo=Lince", headers=ofi).json()["numero"] == 0
    for metodo, ruta, cuerpo in [("post", "/api/lotes/archivo", archivo), ("post", "/api/lotes/importar", pide),
                                 ("get", "/api/lotes/encajan", None), ("get", "/api/lotes/aprendido", None),
                                 ("get", "/api/lotes/parecidos?marca=a&modelo=b", None),
                                 ("post", "/api/lotes/busquedas", b), ("put", "/api/lotes/busquedas/1", b),
                                 ("delete", "/api/lotes/busquedas/1", None)]:
        r = getattr(http, metodo)(ruta, headers=com, **({"json": cuerpo} if cuerpo else {}))
        assert r.status_code == 403, ruta
    assert http.delete("/api/lotes/busquedas/1", headers=ofi).json()["busquedas"] == []
