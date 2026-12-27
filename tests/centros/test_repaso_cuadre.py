"""Repaso del 26/12/2026: las mismas ventas en Caja, Facturas, Impuestos, Informes y «Hoy». Todo inventado."""

import csv
import io
from datetime import date, datetime

import pytest
from centros import caja, cuotas, db, demo, facturacion, gastos, informes
from centros.clientes import crear_cliente


@pytest.fixture
def centro(conn):
    facturacion.datos_emisor(conn, "00000000T", "Calle Inventada 1")
    return conn


def _cobra(conn, ids, momento, cent):
    return caja.cobrar(conn, momento, ids["admin"], [caja.Linea("servicio", ids["serv"]["Corte de pelo"],
                       precio_unit_cent=cent)], [caja.Pago("tarjeta", cent)])


def _cent(texto):
    return round(float(texto.replace(",", ".")) * 100)


def _libro(conn, d, h):
    filas = csv.DictReader(io.StringIO(facturacion.libro_csv(conn, d, h)), delimiter=";")
    return sum(_cent(f["Total"]) for f in filas)


def _ventas(r):
    return r["ventas"]["con_iva_cent"] + r["ventas"]["exento_cent"]


T1, T2 = ("2027-01-01", "2027-03-31"), ("2027-04-01", "2027-06-30")


def test_lo_que_solo_tiene_ticket_se_dice_y_explica_la_diferencia_con_el_libro(centro, ids):
    con = _cobra(centro, ids, "2027-01-11T10:00", 2500)
    _cobra(centro, ids, "2027-01-12T10:00", 3000)
    despues = _cobra(centro, ids, "2027-03-31T19:00", 4000)
    facturacion.emitir(centro, con, ids["admin"])
    facturacion.emitir(centro, despues, ids["admin"], fecha="2027-04-01")
    r = gastos.resumen_trimestre(centro, 2027, 1)
    s = r["sin_factura"]
    assert s == {"tickets": 1, "total_cent": 3000, "despues": 1, "despues_cent": 4000, "ultimo": "2027-01-12"}
    assert _ventas(r) == 9500 == _libro(centro, *T1) + s["total_cent"] + s["despues_cent"]
    texto = gastos.resumen_csv(centro, 2027, 1)
    assert "De esas ventas, 1 con ticket y sin factura" in texto and "30,00" in texto
    assert "De esas ventas, 1 con factura de fecha posterior" in texto


def test_rectificada_sin_otra_factura_vuelve_a_faltar_y_un_anulado_no(centro, ids):
    a, b = _cobra(centro, ids, "2027-01-11T10:00", 2500), _cobra(centro, ids, "2027-01-11T11:00", 3000)
    fa = facturacion.emitir(centro, a, ids["admin"])
    facturacion.emitir(centro, b, ids["admin"])
    assert facturacion.sin_factura(centro, *T1)["tickets"] == 0
    assert "sin factura" not in gastos.resumen_csv(centro, 2027, 1)
    facturacion.rectificar(centro, fa, "Datos equivocados", ids["admin"], fecha="2027-01-12")
    caja.anular(centro, b, "Cobrado por error", ids["admin"], "2027-01-12T10:00")
    assert facturacion.sin_factura(centro, *T1)["total_cent"] == 2500


def test_anular_en_abril_una_factura_de_marzo_no_cambia_el_trimestre_ya_presentado(centro, ids):
    t = _cobra(centro, ids, "2027-03-30T10:00", 12100)
    facturacion.emitir(centro, t, ids["admin"])
    antes = gastos.resumen_trimestre(centro, 2027, 1)
    caja.anular(centro, t, "Devuelto en abril", ids["admin"], "2027-04-05T10:00")
    primero, segundo = gastos.resumen_trimestre(centro, 2027, 1), gastos.resumen_trimestre(centro, 2027, 2)
    assert primero["ventas"] == antes["ventas"] and primero["ventas"]["cuota_cent"] == 2100
    assert segundo["ventas"]["base_cent"] == -10000 and segundo["ventas"]["cuota_cent"] == -2100
    assert _ventas(primero) == _libro(centro, *T1) and _ventas(segundo) == _libro(centro, *T2)
    assert segundo["acumulado"]["ingresos_cent"] == 0


def test_sin_factura_o_en_el_mismo_trimestre_anular_sigue_dejandolo_a_cero(centro, ids):
    a, b = _cobra(centro, ids, "2027-01-11T10:00", 2500), _cobra(centro, ids, "2027-01-11T11:00", 3000)
    facturacion.emitir(centro, a, ids["admin"])
    caja.anular(centro, a, "Cobrado por error", ids["admin"], "2027-01-12T10:00")
    caja.anular(centro, b, "Cobrado por error", ids["admin"], "2027-04-02T10:00")
    for q in (1, 2):
        assert _ventas(gastos.resumen_trimestre(centro, 2027, q)) == 0
    assert informes.resumen(centro, *T1)["total_cent"] == 0


def test_hoy_ensena_del_ultimo_dia_lo_mismo_que_su_caja():
    """En Fit, un recibo devuelto que se cobra en recepción entra en la caja, y al día siguiente «Hoy» no lo contaba."""
    conn = db.abrir(":memory:")
    hoy, ahora = date(2027, 1, 11), datetime(2027, 1, 11, 9, 0)
    demo.crear_demo(conn, "fit", hoy=hoy)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 1")
    cuotas.guardar_acreedor(conn, cuotas.identificador_acreedor("B00000000"),
                            cuotas.iban_con_control("ES", "99990001000000000999"))
    admin = conn.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()["id"]
    socio = crear_cliente(conn, "Socia", "Inventada", telefono="600000991")
    cuotas.crear_mandato(conn, socio, "Socia Inventada", cuotas.iban_con_control("ES", "99990001000000000001"),
                         "2027-01-02", admin, hoy)
    cuotas.alta_cuota(conn, socio, cuotas.crear_tarifa(conn, "Ilimitada", 4900), "2027-01-01", admin, hoy)
    cuotas.generar_mes(conn, "2027-01", admin, hoy)
    cuotas.crear_remesa(conn, "2027-01-15", admin, ahora)
    recibo = conn.execute("SELECT id FROM recibo").fetchone()["id"]
    cuotas.marcar_devuelto(conn, recibo, "MD06", admin, datetime(2027, 1, 18, 9, 0))
    cuotas.cobrar_deuda(conn, recibo, "efectivo", admin, datetime(2027, 1, 18, 10, 0))
    r = caja.ultimo_dia_con_cobros(conn, "2027-01-19")
    assert r == {"dia": "2027-01-18", "tickets": 0, "total_cent": 4900}
    assert r["total_cent"] == caja.resumen_dia(conn, "2027-01-18")["cobrado_cent"]
    conn.close()
