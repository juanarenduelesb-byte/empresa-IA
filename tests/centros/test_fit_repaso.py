"""Repaso de las cuotas de Fit (22/12/2026): dinero que se cobraba de más o que no se podía cobrar. Cada prueba fallaba
antes del arreglo. Todo inventado: los IBAN son de una entidad que no existe (9999) y nada se manda a ningún banco."""

from __future__ import annotations

from datetime import date, datetime

import pytest
from centros import clases, cuotas, db, demo, facturacion
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido

HOY = date(2027, 1, 11)
AHORA = datetime(2027, 1, 11, 9, 0)


def _iban(n: int) -> str:
    return cuotas.iban_con_control("ES", f"99990001{n:012d}")


@pytest.fixture
def fit():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "fit", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 1")
    cuotas.guardar_acreedor(conn, cuotas.identificador_acreedor("B00000000"), _iban(999))
    admin = conn.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()["id"]
    tarifa = cuotas.crear_tarifa(conn, "Ilimitada", 4900)
    socio = crear_cliente(conn, "Socia", "Inventada", telefono="600000991")
    cuotas.crear_mandato(conn, socio, "Socia Inventada", _iban(1), "2027-01-02", admin, HOY)
    cuotas.alta_cuota(conn, socio, tarifa, "2027-01-01", admin, HOY)
    yield conn, admin, tarifa, socio
    conn.close()


def _recibo(conn):
    return conn.execute("SELECT * FROM recibo").fetchone()


def test_cambiar_de_tarifa_no_cobra_dos_veces_el_mismo_mes(fit):
    conn, admin, tarifa, socio = fit
    otra = cuotas.crear_tarifa(conn, "2 días", 3500)
    cuotas.baja_cuota(conn, socio, "2027-01", HOY)
    with pytest.raises(DatoNoValido, match="empieza el 01/02/2027 o después"):
        cuotas.alta_cuota(conn, socio, otra, "2027-01-15", admin, HOY)
    cuotas.alta_cuota(conn, socio, otra, "2027-02-01", admin, HOY)
    assert cuotas.generar_mes(conn, "2027-01", admin, HOY)["total_cent"] == 4900
    assert cuotas.generar_mes(conn, "2027-02", admin, HOY)["total_cent"] == 3500


def test_el_recibo_pendiente_pasa_al_mandato_nuevo(fit):
    conn, admin, _, socio = fit
    cuotas.generar_mes(conn, "2027-01", admin, HOY)
    assert cuotas.revocar_mandato(conn, socio, admin, AHORA) == {"recibos_pendientes": 1}
    assert cuotas.remesables_todos(conn) == []
    r = cuotas.crear_mandato(conn, socio, "Socia Inventada", _iban(2), "2027-01-11", admin, HOY)
    assert r["recibos_pendientes"] == 1
    [linea] = cuotas.remesables_todos(conn)
    assert (linea["iban"], linea["referencia"]) == (_iban(2), r["referencia"])
    # Uno que ya fue al banco se queda con el mandato con el que se cobró.
    cuotas.crear_remesa(conn, "2027-01-15", admin, AHORA)
    assert _recibo(conn)["secuencia"] == "FRST"
    antes = _recibo(conn)["mandato_id"]
    cuotas.revocar_mandato(conn, socio, admin, AHORA)
    assert cuotas.crear_mandato(conn, socio, "Socia Inventada", _iban(3), "2027-01-11", admin,
                                HOY)["recibos_pendientes"] == 0
    assert _recibo(conn)["mandato_id"] == antes


def test_un_recibo_con_la_factura_rectificada_no_se_cobra(fit):
    conn, admin, _, socio = fit
    cuotas.generar_mes(conn, "2027-01", admin, HOY)
    facturacion.rectificar(conn, _recibo(conn)["factura_id"], "Alta por error", admin, fecha="2027-01-11")
    assert cuotas.remesables_todos(conn) == []
    with pytest.raises(DatoNoValido, match="No hay recibos"):
        cuotas.crear_remesa(conn, "2027-01-15", admin, AHORA)
    mes = cuotas.resumen_mes(conn, "2027-01", HOY)
    assert mes["recibos"][0]["rectificado"] is True and mes["totales"]["pendientes"] == 0


def test_no_se_rectifica_la_factura_de_un_recibo_que_el_banco_va_a_cargar(fit):
    conn, admin, _, _ = fit
    cuotas.generar_mes(conn, "2027-01", admin, HOY)
    rid = cuotas.crear_remesa(conn, "2027-01-15", admin, AHORA)["id"]
    factura = _recibo(conn)["factura_id"]
    with pytest.raises(DatoNoValido, match="se carga el 15/01: anula antes la remesa"):
        facturacion.rectificar(conn, factura, "Alta por error", admin, fecha="2027-01-11")
    cuotas.anular_remesa(conn, rid, "Alta por error", admin, AHORA)
    facturacion.rectificar(conn, factura, "Alta por error", admin, fecha="2027-01-11")


def test_un_recibo_devuelto_y_rectificado_deja_de_ser_deuda(fit):
    conn, admin, _, socio = fit
    cuotas.generar_mes(conn, "2027-01", admin, HOY)
    cuotas.crear_remesa(conn, "2027-01-15", admin, AHORA)
    r = _recibo(conn)
    cuotas.marcar_devuelto(conn, r["id"], "MD06", admin, datetime(2027, 1, 18, 9, 0))
    assert cuotas.de_cliente(conn, socio)["debe_cent"] == clases.pago_de(conn, socio, "2027-01-18")["debe_cent"] == 4900
    facturacion.rectificar(conn, r["factura_id"], "No tenía que pagar", admin, fecha="2027-01-18")
    assert cuotas.de_cliente(conn, socio)["debe_cent"] == 0 and cuotas.deudas(conn, "Fit Ejemplo") == []
    assert clases.pago_de(conn, socio, "2027-01-18")["debe_cent"] == 0
    with pytest.raises(DatoNoValido, match="ya no se debe"):
        cuotas.cobrar_deuda(conn, r["id"], "tarjeta", admin, datetime(2027, 1, 18, 10, 0))
