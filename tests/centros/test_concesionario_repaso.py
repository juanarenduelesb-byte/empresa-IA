"""Repaso crítico de Concesionario (22/12/2026, tras K7): tres fallos de dinero encontrados probando. Todo inventado."""

from datetime import datetime

import pytest
from centros import caja, coches, facturacion, hoy_coches
from centros import venta_coches as venta
from centros.clientes import crear_cliente
from centros.errores import CajaCerrada, DatoNoValido

AHORA = datetime(2027, 1, 11, 10, 0)
LUEGO = datetime(2027, 1, 12, 10, 0)


@pytest.fixture
def uno(conn):
    """Un coche a la venta por 1.200 € y un cliente con sus datos fiscales."""
    facturacion.datos_emisor(conn, "B00000000", "Calle Ejemplo 1")
    cid = coches.crear(conn, {"matricula": "0001XXA", "marca": "Norvia", "modelo": "Ibis", "km": 90_000,
                              "estado": "a_la_venta", "precio_cent": 120_000},
                       {"fecha": "2026-12-01", "canal": "subasta", "tributacion": "rebu", "precio_cent": 50_000,
                        "vendedor_nombre": "Subastas Ejemplo", "documento_numero": "S-1"}, 1, AHORA)
    cl = crear_cliente(conn, "Lucía", "García Prieto", telefono="600000101", fiscal_nif="00000000T",
                       fiscal_direccion="Calle Inventada 1, Ejemplo")
    return conn, cid, cl


def _reserva(conn, cid, cl, precio, senal, forma, **extra):
    venta.reservar(conn, cid, {"cliente_id": cl, "precio_cent": precio, "senal_cent": senal, "forma": forma,
                               "hasta": "2027-01-20", "condiciones": "La casa decide", **extra}, 1, momento=AHORA)


def _vende(conn, cid, cl, precio):
    return venta.vender(conn, cid, {"cliente_id": cl, "precio_cent": precio, "consumidor": True, "garantia_meses": 36},
                        1, momento=AHORA)


def test_el_efectivo_de_la_senal_cuenta_si_la_venta_acaba_en_mil_euros_o_mas(uno):
    conn, cid, cl = uno
    _reserva(conn, cid, cl, 90_000, 50_000, "efectivo")
    with pytest.raises(DatoNoValido, match="art. 7.Uno.1 y 2"):
        _vende(conn, cid, cl, 100_000)
    assert conn.execute("SELECT COUNT(*) FROM factura").fetchone()[0] == 0
    venta.anular_reserva(conn, cid, "Se cobra de otra forma", 1, 50_000, "efectivo", AHORA)
    assert _vende(conn, cid, cl, 100_000)


def test_por_debajo_de_mil_euros_el_efectivo_vale(uno):
    conn, cid, cl = uno
    _reserva(conn, cid, cl, 90_000, 50_000, "efectivo")
    assert _vende(conn, cid, cl, 99_999)


@pytest.mark.parametrize("precio,vale", [(999_999, True), (1_000_000, False)])
def test_el_no_residente_justificado_hasta_diez_mil(uno, precio, vale):
    conn, cid, cl = uno
    _reserva(conn, cid, cl, 120_000, 50_000, "efectivo", no_residente=True, nota="Certificado inventado")
    if vale:
        assert _vende(conn, cid, cl, precio)
    else:
        with pytest.raises(DatoNoValido, match="efectivo"):
            _vende(conn, cid, cl, precio)


def test_con_la_caja_cerrada_no_se_cobra_ni_se_devuelve_un_coche(uno):
    conn, cid, cl = uno
    _reserva(conn, cid, cl, 120_000, 30_000, "tarjeta")
    caja.cerrar_caja(conn, "2027-01-11", 0, 1)
    with pytest.raises(CajaCerrada, match="11/01/2027"):
        venta.anular_reserva(conn, cid, "Se echa atrás", 1, 30_000, "tarjeta", AHORA)
    assert venta.reserva_viva(conn, cid)  # todo o nada
    _vende(conn, cid, cl, 120_000)  # facturar no toca la caja
    with pytest.raises(CajaCerrada):
        venta.cobrar(conn, cid, "tarjeta", 90_000, 1, momento=AHORA)
    venta.cobrar(conn, cid, "tarjeta", 90_000, 1, momento=LUEGO)
    assert venta.pagado(conn, cid, cl) == 120_000


@pytest.mark.parametrize("devuelto", [0, 10_000, 30_000])
def test_la_senal_que_la_casa_se_queda_no_sale_como_dinero_por_devolver(uno, devuelto):
    conn, cid, cl = uno
    _reserva(conn, cid, cl, 120_000, 30_000, "tarjeta")
    venta.anular_reserva(conn, cid, "Se echa atrás", 1, devuelto, "tarjeta" if devuelto else None, LUEGO)
    assert hoy_coches.resumen(conn, LUEGO, True)["por_devolver"] == []
    ficha = venta.de_coche(conn, cid, LUEGO.date())["por_devolver"]
    assert [x["retenido_cent"] for x in ficha] == ([30_000 - devuelto] if devuelto < 30_000 else [])


def test_lo_pagado_de_una_factura_rectificada_si_se_debe(uno):
    conn, cid, cl = uno
    fid = _vende(conn, cid, cl, 120_000)
    venta.cobrar(conn, cid, "tarjeta", 40_000, 1, momento=AHORA)
    venta.rectificar(conn, fid, "Se deshace la venta", 1, momento=AHORA)
    assert [x["importe_cent"] for x in hoy_coches.resumen(conn, AHORA, True)["por_devolver"]] == [40_000]
