"""K3 (22/12/2026): señal, venta con su factura en REBU o en general, cobros, entrega, garantía y libro del REBU
(CO5, CO8, CO11, CO12 y CO13). Todo inventado. Normas en `servicios/oficios/concesionario/normativa.md`: Ley 37/1992,
arts. 75.Dos y 135 a 139; RD 1619/2012, art. 6.1.o; RD 1624/1992, art. 51.a; Ley 7/2012, art. 7; RDLeg 1/2007, arts.
115 ter.5, 120 a 123.
"""

import json
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import caja, coches, db, demo, facturacion, gastos, informes, verifactu
from centros import venta_coches as venta
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

HOY = date(2027, 1, 11)
AHORA = datetime(2027, 1, 11, 10, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
NORMATIVA = Path(__file__).resolve().parents[2] / "servicios" / "oficios" / "concesionario" / "normativa.md"
GENERAL = {"tributacion": "iva", "precio_cent": 968_000, "iva_cent": 168_000}


def _coche(conn, n=1, venta_cent=1_042_000, defectos=None, **compra):
    return coches.crear(conn, {"matricula": f"{n:04d}XXA", "marca": "Norvia", "modelo": "Ibis", "km": 90_000,
                               "estado": "a_la_venta", "precio_cent": venta_cent, "defectos": defectos},
                        {"fecha": "2026-12-01", "canal": "subasta", "tributacion": "rebu",
                         "vendedor_nombre": "Subastas Ejemplo", "documento_numero": f"S-{n}", "precio_cent": 800_000,
                         **compra}, 1, AHORA)


def _cliente(conn, nombre="Lucía", **extra):
    return crear_cliente(conn, nombre, "García Prieto", telefono="600000101", fiscal_nif="00000000T",
                         fiscal_direccion="Calle Inventada 1, Ejemplo", **extra)


def _venta(cliente, **extra):
    return {"cliente_id": cliente, "precio_cent": 1_042_000, "consumidor": True, "garantia_meses": 12,
            "garantia_pactada": True, **extra}


@pytest.fixture
def listo(conn):
    facturacion.datos_emisor(conn, "B00000000", "Calle Ejemplo 1")
    return conn


# --- La factura ---------------------------------------------------------------------------------------------------

def test_factura_en_rebu_con_su_mencion_y_sin_desglosar_ni_ensenar_el_margen(listo):
    conn = listo
    cid, cl = _coche(conn), _cliente(conn)
    fid = venta.vender(conn, cid, _venta(cl), 1, momento=AHORA)
    f = facturacion.factura_completa(conn, fid)
    assert (f["tipo"], f["rebu"], f["cuota_cent"], f["tipo_iva_bp"], f["total_cent"]) == ("completa", 1, 0, 0,
                                                                                         1_042_000)
    assert f["coche"]["mencion"] == "régimen especial de los bienes usados"
    assert f["coche"]["mencion"] in NORMATIVA.read_text(encoding="utf-8")
    assert "0001XXA" in f["lineas"][0]["descripcion"] and "90.000 km" in f["lineas"][0]["descripcion"]
    # La factura entera, tal como sale por la API, no lleva ni la compra, ni el margen, ni su base ni su cuota.
    texto = json.dumps(f, default=str)
    for secreto in ("800000", "242000", "200000", "42000,", '"compra', "Subastas Ejemplo"):
        assert secreto not in texto.replace("1042000", ""), secreto
    v = venta.venta_vigente(conn, cid)
    assert (v["base_cent"], v["cuota_cent"]) == (200_000, 42_000)  # la que se declara, art. 137.Uno
    assert coches._fila(conn, cid)["estado"] == "vendido"


def test_factura_en_general_desglosa_el_iva(listo):
    conn = listo
    fid = venta.vender(conn, _coche(conn, venta_cent=1_210_000, **GENERAL), _venta(_cliente(conn),
                                                                                    precio_cent=1_210_000), 1,
                       momento=AHORA)
    f = facturacion.factura_completa(conn, fid)
    assert (f["rebu"], f["base_cent"], f["cuota_cent"], f["coche"]["mencion"]) == (0, 1_000_000, 210_000, None)


def test_el_regimen_lo_decide_la_compra(listo):
    conn = listo
    cl = _cliente(conn)
    con_iva = _coche(conn, **GENERAL)
    with pytest.raises(DatoNoValido, match="No cabe el REBU"):
        venta.vender(conn, con_iva, _venta(cl, regimen="rebu"), 1, es_dueno=True, momento=AHORA)
    fuera = _coche(conn, 2, tributacion="fuera")
    with pytest.raises(DatoNoValido, match="fuera de España"):
        venta.vender(conn, fuera, _venta(cl), 1, momento=AHORA)
    cid = _coche(conn, 3)
    with pytest.raises(DatoNoValido, match="lo decide el dueño"):
        venta.vender(conn, cid, _venta(cl, regimen="general", motivo="Lo pide la empresa"), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="por qué"):
        venta.vender(conn, cid, _venta(cl, regimen="general"), 1, es_dueno=True, momento=AHORA)
    fid = venta.vender(conn, cid, _venta(cl, regimen="general", motivo="Lo pide la empresa"), 1, es_dueno=True,
                       momento=AHORA)
    assert facturacion.factura_completa(conn, fid)["cuota_cent"] == 180_843
    assert conn.execute("SELECT COUNT(*) FROM factura").fetchone()[0] == 1  # lo rechazado no gasta número


def test_la_renovacion_quita_el_rebu_al_vender(listo):
    conn = listo
    cid = _coche(conn, precio_cent=100_000)
    coches.apuntar_gasto(conn, cid, {"tipo": "taller", "concepto": "Motor", "fecha": "2026-12-20",
                                     "base_cent": 100_001, "iva_cent": 21_000}, 1, AHORA)
    fid = venta.vender(conn, cid, _venta(_cliente(conn)), 1, momento=AHORA)
    assert facturacion.factura_completa(conn, fid)["rebu"] == 0
    assert "136.Uno.1.º b)" in venta.venta_vigente(conn, cid)["norma"]


def test_vendido_con_perdida_en_rebu_cuota_cero(listo):
    conn = listo
    cid = _coche(conn)
    venta.vender(conn, cid, _venta(_cliente(conn), precio_cent=700_000), 1, momento=AHORA)
    v = venta.venta_vigente(conn, cid)
    assert (v["base_cent"], v["cuota_cent"]) == (0, 0)
    assert coches.ficha(conn, cid, HOY)["resultado"]["margen_neto_cent"] == -100_000


def test_la_base_de_datos_no_deja_una_factura_rebu_con_cuota_ni_una_venta_que_no_cuadra(listo):
    conn = listo
    cid, cl = _coche(conn), _cliente(conn)
    fid = venta.vender(conn, cid, _venta(cl), 1, momento=AHORA)
    cols = [c["name"] for c in conn.execute("PRAGMA table_info(factura)") if c["name"] != "id"]
    f = dict(conn.execute("SELECT * FROM factura WHERE id = ?", (fid,)).fetchone())
    f.update(numero=99, codigo="F-99", tipo_iva_bp=2100, cuota_cent=1, total_cent=f["total_cent"] + 1)
    with pytest.raises(sqlite3.IntegrityError, match="138"):
        conn.execute(f"INSERT INTO factura ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                     [f[c] for c in cols])
    for sql in ("UPDATE coche_venta SET cuota_cent = 0", "DELETE FROM coche_venta"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)
    cols = [c["name"] for c in conn.execute("PRAGMA table_info(coche_venta)") if c["name"] != "id"]
    v = dict(conn.execute("SELECT * FROM coche_venta").fetchone())
    for cambio in ({"precio_cent": 1}, {"garantia_meses": 6}, {"garantia_pactada": 0}, {"regimen": "general"}):
        x = {**v, **cambio}
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(f"INSERT INTO coche_venta ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                         [x[c] for c in cols])


def test_faltan_datos_del_comprador_o_del_concesionario(conn):
    cid = _coche(conn)
    cl = crear_cliente(conn, "Sin", "Datos")
    with pytest.raises(DatoNoValido, match="NIF y domicilio"):
        venta.vender(conn, cid, _venta(cl), 1, momento=AHORA)
    dest = {"nif": "00000000t", "direccion": "Calle Inventada 2"}
    with pytest.raises(DatoNoValido, match="NIF y la dirección del centro"):
        venta.vender(conn, cid, _venta(cl, destinatario=dest), 1, momento=AHORA)
    facturacion.datos_emisor(conn, "B00000000", "Calle Ejemplo 1")
    fid = venta.vender(conn, cid, _venta(cl, destinatario=dest), 1, momento=AHORA)
    f = facturacion.factura_completa(conn, fid)
    assert (f["destinatario_nombre"], f["destinatario_nif"]) == ("Sin Datos", "00000000T")


def test_rectificar_devuelve_el_coche_a_la_venta_y_lo_pagado_sigue(listo):
    conn = listo
    cid, cl = _coche(conn), _cliente(conn)
    fid = venta.vender(conn, cid, _venta(cl), 1, momento=AHORA)
    venta.cobrar(conn, cid, "transferencia", 500_000, 1, momento=AHORA)
    rid = facturacion.rectificar(conn, fid, "NIF mal escrito", 1, fecha="2027-01-11")  # por el camino común
    r = facturacion.factura_completa(conn, rid)
    assert (r["total_cent"], r["cuota_cent"], r["rebu"], r["coche"]["mencion"]) == (
        -1_042_000, 0, 1, "régimen especial de los bienes usados")
    assert coches._fila(conn, cid)["estado"] == "a_la_venta"
    with pytest.raises(DatoNoValido, match="ya está rectificada"):
        venta.rectificar(conn, fid, "Otra vez", 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="no puede ser de menos"):
        venta.vender(conn, cid, _venta(cl, precio_cent=400_000), 1, momento=AHORA)
    venta.vender(conn, cid, _venta(cl), 1, momento=AHORA)
    assert venta.de_coche(conn, cid, HOY)["venta"]["falta_cent"] == 542_000


def test_rectificada_se_devuelve_el_dinero_y_no_de_mas(listo):
    conn = listo
    cid, cl = _coche(conn), _cliente(conn)
    fid = venta.vender(conn, cid, _venta(cl), 1, momento=AHORA)
    venta.cobrar(conn, cid, "transferencia", 500_000, 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="en vigor"):
        venta.devolver(conn, cid, cl, "transferencia", 1, 1, momento=AHORA)
    venta.rectificar(conn, fid, "Se echa atrás", 1, momento=AHORA)
    assert venta.de_coche(conn, cid, HOY)["por_devolver"][0]["importe_cent"] == 500_000
    with pytest.raises(DatoNoValido, match="más de lo que ha pagado"):
        venta.devolver(conn, cid, cl, "transferencia", 500_001, 1, momento=AHORA)
    with pytest.raises(sqlite3.IntegrityError, match="No se devuelve"):
        conn.execute("INSERT INTO coche_cobro (coche_id, cliente_id, tipo, forma, importe_cent, persona_id, momento)"
                     " VALUES (?, ?, 'devolucion', 'tarjeta', 500001, 1, '2027-01-11T10:00:00')", (cid, cl))
    venta.devolver(conn, cid, cl, "transferencia", 500_000, 1, momento=AHORA)
    assert venta.de_coche(conn, cid, HOY)["por_devolver"] == []


# --- Efectivo (Ley 7/2012, art. 7) --------------------------------------------------------------------------------

def test_una_venta_de_mil_euros_o_mas_no_se_cobra_en_efectivo_ni_la_senal(listo):
    conn = listo
    cl = _cliente(conn)
    cid = _coche(conn)
    senal = {"cliente_id": cl, "precio_cent": 1_042_000, "senal_cent": 30_000, "forma": "efectivo",
             "hasta": "2027-01-20", "condiciones": "Se devuelve entera"}
    with pytest.raises(DatoNoValido, match="Ley 7/2012"):
        venta.reservar(conn, cid, senal, 1, momento=AHORA)
    assert coches._fila(conn, cid)["estado"] == "a_la_venta" and venta.reserva_viva(conn, cid) is None
    venta.vender(conn, cid, _venta(cl), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="Ley 7/2012"):
        venta.cobrar(conn, cid, "efectivo", 100, 1, momento=AHORA)


@pytest.mark.parametrize("precio,vale", [(99_999, True), (100_000, False)])
def test_el_limite_del_efectivo_es_desde_mil_euros_justos(listo, precio, vale):
    conn = listo
    cid = _coche(conn, venta_cent=precio, precio_cent=50_000)
    venta.vender(conn, cid, _venta(_cliente(conn), precio_cent=precio), 1, momento=AHORA)
    if vale:
        venta.cobrar(conn, cid, "efectivo", precio, 1, momento=AHORA)
    else:
        with pytest.raises(DatoNoValido):
            venta.cobrar(conn, cid, "efectivo", 1, 1, momento=AHORA)


def test_no_residente_en_efectivo_por_debajo_de_diez_mil_y_con_su_justificacion(listo):
    conn = listo
    cid = _coche(conn, venta_cent=999_999)
    venta.vender(conn, cid, _venta(_cliente(conn), precio_cent=999_999), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="cómo ha justificado"):
        venta.cobrar(conn, cid, "efectivo", 100, 1, no_residente=True, momento=AHORA)
    venta.cobrar(conn, cid, "efectivo", 100, 1, "Certificado de residencia fiscal inventado", True, AHORA)
    otro = _coche(conn, 2, venta_cent=1_000_000)
    venta.vender(conn, otro, _venta(_cliente(conn, "Ana"), precio_cent=1_000_000), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="10.000"):
        venta.cobrar(conn, otro, "efectivo", 100, 1, "Certificado", True, AHORA)


# --- Señal --------------------------------------------------------------------------------------------------------

def test_senal_reserva_cuenta_para_la_venta_y_solo_para_ese_cliente(listo):
    conn = listo
    cid, cl, otro = _coche(conn), _cliente(conn), _cliente(conn, "Ana")
    senal = {"cliente_id": cl, "precio_cent": 1_000_000, "senal_cent": 30_000, "forma": "tarjeta",
             "hasta": "2027-01-20", "condiciones": "Se devuelve si no pasa la revisión"}
    with pytest.raises(DatoNoValido, match="rebajarlo es de administración"):
        venta.reservar(conn, cid, senal, 1, puede_rebajar=False, momento=AHORA)
    venta.reservar(conn, cid, senal, 1, momento=AHORA)
    r = venta.de_coche(conn, cid, HOY)["reserva"]
    assert "75.Dos" in r["aviso"] and not r["vencida"]
    assert venta.de_coche(conn, cid, date(2027, 1, 21))["reserva"]["vencida"]
    with pytest.raises(DatoNoValido, match="Reservado|reservado"):
        venta.reservar(conn, cid, senal, 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="Está reservado para Lucía"):
        venta.vender(conn, cid, _venta(otro), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="antes hay que anular la reserva"):
        coches.mover(conn, cid, "preparacion")
    venta.vender(conn, cid, _venta(cl, precio_cent=1_000_000), 1, momento=AHORA)
    assert venta.de_coche(conn, cid, HOY)["venta"]["falta_cent"] == 970_000
    with pytest.raises(DatoNoValido, match="Pasa de lo que falta"):
        venta.cobrar(conn, cid, "transferencia", 970_001, 1, momento=AHORA)


def test_anular_la_reserva_devuelve_lo_que_diga_la_casa(listo):
    conn = listo
    cid, cl = _coche(conn), _cliente(conn)
    venta.reservar(conn, cid, {"cliente_id": cl, "precio_cent": 1_042_000, "senal_cent": 30_000, "forma": "bizum",
                               "hasta": "2027-01-20", "condiciones": "La mitad si se echa atrás"}, 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="No se devuelve más"):
        venta.anular_reserva(conn, cid, "Se echa atrás", 1, 30_001, "bizum", AHORA)
    assert venta.reserva_viva(conn, cid)  # todo o nada
    venta.anular_reserva(conn, cid, "Se echa atrás", 1, 15_000, "bizum", AHORA)
    assert coches._fila(conn, cid)["estado"] == "a_la_venta"
    assert venta.pagado(conn, cid, cl) == 15_000
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE coche_reserva SET estado = 'viva', anulada_por = NULL, anulada_en = NULL,"
                     " anulada_motivo = NULL")


# --- Garantía y entrega -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("extra,error", [
    ({"garantia_meses": 11}, "no puede bajar de un año"), ({"garantia_pactada": False}, "tres años de garantía"),
    ({"consumidor": None}, "particular o una empresa"), ({"garantia_meses": 61}, "de 0 a 60")])
def test_garantia_minima_de_un_consumidor(listo, extra, error):
    with pytest.raises(DatoNoValido, match=error):
        venta.vender(listo, _coche(listo), _venta(_cliente(listo), **extra), 1, momento=AHORA)


def test_sin_pacto_son_tres_anos_y_a_una_empresa_lo_que_se_pacte(listo):
    conn = listo
    a, b = _coche(conn), _coche(conn, 2)
    cl = _cliente(conn)
    venta.vender(conn, a, _venta(cl, garantia_meses=None, garantia_pactada=False), 1, momento=AHORA)
    venta.vender(conn, b, _venta(cl, consumidor=False, garantia_meses=None, garantia_pactada=False), 1, momento=AHORA)
    assert [venta.venta_vigente(conn, x)["garantia_meses"] for x in (a, b)] == [36, 0]


def test_la_garantia_corre_desde_la_entrega_y_se_para_en_el_arreglo(listo):
    conn = listo
    cid = _coche(conn)
    venta.vender(conn, cid, _venta(_cliente(conn)), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="menos kilómetros"):
        venta.entregar(conn, cid, {"fecha": "2027-01-11", "km": 89_999}, 1, AHORA)
    with pytest.raises(DatoNoValido, match="anterior a la factura"):
        venta.entregar(conn, cid, {"fecha": "2027-01-10", "km": 90_010}, 1, AHORA)
    venta.entregar(conn, cid, {"fecha": "2027-01-11", "km": 90_010}, 1, AHORA)
    with pytest.raises(DatoNoValido, match="ya está entregado"):
        venta.entregar(conn, cid, {"fecha": "2027-01-11", "km": 90_010}, 1, AHORA)
    g = venta.garantia(conn, venta.venta_vigente(conn, cid), HOY)
    assert g["hasta"] == "2028-01-11" and g["vigente"]
    dentro = AHORA + timedelta(days=100)
    venta.abrir_garantia(conn, cid, "No carga la batería", "2027-04-01", 1, dentro)
    with pytest.raises(DatoNoValido, match="abierto"):
        venta.abrir_garantia(conn, cid, "Otra cosa más", "2027-04-02", 1, dentro)
    venta.cerrar_garantia(conn, cid, "Alternador nuevo", "2027-04-11", dentro)
    g = venta.garantia(conn, venta.venta_vigente(conn, cid), dentro.date())
    assert (g["dias_parados"], g["hasta"]) == (10, "2028-01-21")  # art. 122.1 y 2
    assert g["casos"][0]["mismo_fallo_hasta"] == "2028-04-11"  # art. 122.3
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE coche_garantia SET solucion = 'Otra solución'")


def test_meses_de_fecha_a_fecha():
    assert venta.mas_meses(date(2028, 2, 29), 12) == date(2029, 2, 28)
    assert venta.mas_meses(date(2027, 8, 31), 6) == date(2028, 2, 29)
    assert venta.mas_meses(date(2027, 12, 31), 36) == date(2030, 12, 31)
    assert venta.mas_meses(date(2027, 1, 31), 11) == date(2027, 12, 31)


def test_los_defectos_conocidos_los_acepta_aparte_un_consumidor(listo):
    conn = listo
    cid = _coche(conn, defectos="La capota no cierra bien")
    venta.vender(conn, cid, _venta(_cliente(conn)), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="115 ter.5"):
        venta.entregar(conn, cid, {"fecha": "2027-01-11", "km": 90_000}, 1, AHORA)
    venta.entregar(conn, cid, {"fecha": "2027-01-11", "km": 90_000, "defectos_aceptados": True}, 1, AHORA)
    assert venta.de_coche(conn, cid, HOY)["venta"]["entrega"]["defectos_aceptados"] == 1


# --- Libro del REBU, caja, impuestos e informes -------------------------------------------------------------------

def test_libro_del_rebu_con_sus_siete_datos(listo):
    conn = listo
    cl = _cliente(conn)
    a, b, c, _sin_vender = _coche(conn), _coche(conn, 2), _coche(conn, 3), _coche(conn, 4)
    _coche(conn, 5, **GENERAL)  # comprado con IVA: no es de este libro
    fid = venta.vender(conn, a, _venta(cl), 1, momento=AHORA)
    venta.vender(conn, b, _venta(cl, regimen="general", motivo="Lo pide la empresa"), 1, es_dueno=True, momento=AHORA)
    venta.rectificar(conn, venta.vender(conn, c, _venta(cl), 1, momento=AHORA), "Se echa atrás", 1, momento=AHORA)
    filas = venta.libro_rebu(conn, "2027-01-01", "2027-03-31")
    assert [(f["factura"] and f["factura"][:1], f["venta_cent"], f["iva_cent"], f["general"]) for f in filas] == [
        ("F", 1_042_000, 42_000, False), ("F", 1_042_000, 180_843, True), ("F", 1_042_000, 42_000, False),
        ("R", -1_042_000, -42_000, False)]
    assert filas[0]["documento"] == "S-1" and "0001XXA" in filas[0]["descripcion"]
    # Las compras del cuarto trimestre: los cuatro coches, y los dos que siguen en casa sin factura de venta.
    antes = venta.libro_rebu(conn, "2026-10-01", "2026-12-31")
    assert {f["coche_id"] for f in antes} == {1, 2, 3, 4} and sum(f["factura"] is None for f in antes) == 2
    csv = venta.libro_csv(conn, "2027-01-01", "2027-03-31").splitlines()
    assert csv[0].split(";") == list(venta.COLUMNAS_LIBRO)
    assert csv[1].endswith(f"{facturacion.factura_completa(conn, fid)['codigo']};11/01/2027;10.420,00;420,00;")


def test_el_libro_comun_no_ensena_base_ni_cuota_de_una_factura_rebu(listo):
    conn = listo
    venta.vender(conn, _coche(conn), _venta(_cliente(conn)), 1, momento=AHORA)
    fila = facturacion.libro_csv(conn, "2027-01-01", "2027-12-31").splitlines()[1]
    assert "REBU: ver su libro" in fila and "10420,00" in fila and "2000,00" not in fila


def test_caja_impuestos_e_informes_cuentan_los_coches(listo):
    conn = listo
    cl = _cliente(conn)
    a, b = _coche(conn), _coche(conn, 2, venta_cent=1_210_000, **GENERAL)
    coches.apuntar_gasto(conn, a, {"tipo": "taller", "concepto": "Frenos", "fecha": "2027-01-05", "base_cent": 40_000,
                                   "iva_cent": 8_400}, 1, AHORA)
    venta.vender(conn, a, _venta(cl), 1, momento=AHORA)
    venta.vender(conn, b, _venta(cl, precio_cent=1_210_000), 1, momento=AHORA)
    venta.cobrar(conn, a, "financiera", 900_000, 1, momento=AHORA)
    venta.cobrar(conn, b, "transferencia", 10_000, 1, momento=AHORA)
    d = caja.resumen_dia(conn, "2027-01-11")
    assert d["por_forma"]["financiera"] == 900_000 and d["cobrado_cent"] == 910_000
    assert d["coches_cobrados"] == {"cobros": 2, "importe_cent": 910_000}
    r = gastos.resumen_trimestre(conn, 2027, 1)
    assert r["iva_repercutido_cent"] == 42_000 + 210_000 and r["iva_soportado_cent"] == 8_400
    # La diferencia es lo que dejan los dos coches: 2.000 − 400 y 2.000.
    assert r["diferencia_cent"] == 160_000 + 200_000
    assert gastos.resumen_trimestre(conn, 2026, 4)["iva_soportado_cent"] == 168_000  # la compra con IVA, en diciembre
    assert informes._totales(conn, "2027-01-01", "2027-01-31")["coches_cent"] == 2_252_000
    v = venta.lista(conn, "2027-01-01", "2027-01-31", HOY)
    assert v["totales"]["margen_cent"] == 360_000 and v["totales"]["numero"] == 2 and v["ventas"][0]["dias"] == 41


def test_rectificada_deja_los_impuestos_a_cero(listo):
    conn = listo
    fid = venta.vender(conn, _coche(conn), _venta(_cliente(conn)), 1, momento=AHORA)
    venta.rectificar(conn, fid, "Se echa atrás", 1, momento=AHORA)
    r = gastos.resumen_trimestre(conn, 2027, 1)
    assert (r["iva_repercutido_cent"], r["ingresos_cent"], r["diferencia_cent"]) == (0, 0, 0)
    assert venta.lista(conn, "2027-01-01", "2027-01-31", HOY)["totales"]["numero"] == 0


def test_verifactu_lleva_la_clave_03_y_no_inventa_importes(listo):
    conn = listo
    fid = venta.vender(conn, _coche(conn), _venta(_cliente(conn)), 1, momento=AHORA)
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (fid,)).fetchone()
    assert verifactu._desglose(f) == [{"Impuesto": "01", "ClaveRegimen": "03", "CalificacionOperacion": "S1"}]
    assert not verifactu.activo(conn)


# --- API ----------------------------------------------------------------------------------------------------------

@pytest.fixture
def api(monkeypatch, con_concesionario):
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T10:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "concesionario", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Ejemplo 1")
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    yield http, cab, conn
    conn.close()


def test_api_de_la_senal_a_la_garantia(api):
    http, cab, conn = api
    cid, cl = _coche(conn), _cliente(conn)
    com, ofi = cab["profesional"], cab["recepcion"]
    senal = {"cliente_id": cl, "precio_cent": 1_042_000, "senal_cent": 30_000, "forma": "tarjeta",
             "hasta": "2027-01-20", "condiciones": "Se devuelve entera"}
    assert http.post(f"/api/coches/{cid}/reserva", headers=com, json={**senal, "precio_cent": 1}).status_code == 400
    r = http.post(f"/api/coches/{cid}/reserva", headers=com, json=senal)  # la señal la toma el comercial
    assert r.status_code == 201 and r.json()["estado"] == "reservado" and "resultado" not in r.json()
    for ruta, cuerpo in (("venta", _venta(cl)), ("cobros", {"forma": "tarjeta", "importe_cent": 1}),
                         ("reserva/anular", {"motivo": "Porque sí"}),
                         ("devoluciones", {"cliente_id": cl, "forma": "tarjeta", "importe_cent": 1}),
                         ("garantia/cerrar", {"solucion": "Arreglado", "devuelto": "2027-01-11"})):
        assert http.post(f"/api/coches/{cid}/{ruta}", headers=com, json=cuerpo).status_code == 403, ruta
    r = http.post(f"/api/coches/{cid}/venta", headers=ofi, json=_venta(cl))
    assert r.status_code == 201 and r.json()["resultado"]["margen_neto_cent"] == 200_000
    fid = r.json()["factura_id"]
    assert http.post(f"/api/coches/{cid}/cobros", headers=ofi, json={
        "forma": "transferencia", "importe_cent": 1_012_000}).json()["comercial"]["venta"]["falta_cent"] == 0
    r = http.post(f"/api/coches/{cid}/entrega", headers=com, json={"fecha": "2027-01-11", "km": 90_005})
    assert r.json()["comercial"]["venta"]["garantia"]["hasta"] == "2028-01-11"
    r = http.post(f"/api/coches/{cid}/garantia", headers=com, json={"aviso": "Ruido al frenar",
                                                                    "recibido": "2027-01-11"})
    assert r.status_code == 201
    # El comercial ve la venta y la factura, pero nada dice cuánto gana la casa.
    for ruta in (f"/api/coches/{cid}", "/api/coches?filtro=todos", f"/api/facturas/{fid}", "/api/facturas?desde="
                 "2027-01-01&hasta=2027-01-31", "/api/hoy"):
        t = http.get(ruta, headers=com)
        assert t.status_code == 200, ruta
        for secreto in ("800000", "242000", "200000", "42000", "compra_cent", "margen_neto"):
            assert secreto not in t.text.replace("1042000", ""), (ruta, secreto)
    for ruta in ("/api/ventas-coches?desde=2027-01-01&hasta=2027-01-31", "/api/libro-rebu?desde=2027-01-01&hasta="
                 "2027-01-31", "/api/libro-rebu.csv?desde=2027-01-01&hasta=2027-01-31"):
        assert http.get(ruta, headers=com).status_code == 403, ruta
        assert http.get(ruta, headers=ofi).status_code == 200, ruta
    assert http.get("/api/libro-rebu?desde=2027-02-01&hasta=2027-01-31", headers=ofi).status_code == 400
    assert http.get("/api/libro-rebu?desde=x&hasta=y", headers=ofi).status_code == 400
