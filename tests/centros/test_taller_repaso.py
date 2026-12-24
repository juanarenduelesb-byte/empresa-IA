"""Repaso del Taller (22/12/2026), hecho por una tanda que no lo construyó: cobros que se anulan, lo pagado con una
factura que luego se rectifica (RD 1457/1986, art. 16.7) y la estancia cuando el retraso es del taller (art. 15.2)."""

from __future__ import annotations

import sqlite3
from datetime import timedelta

import pytest
import test_taller_t10 as t10
import test_taller_t12 as t12
from centros import (
    caja,
    factura_taller,
    facturacion,
    garantia_taller,
    orden_taller,
    perfiles,
    presupuesto_taller,
    recambios_taller,
    recepcion,
    siniestro_taller,
)
from centros.errores import CajaCerrada, DatoNoValido, NoEncontrado
from test_taller_t13 import DIA, DOMICILIO, FIRMA, FIRMA_CLIENTE, _facturada, _h, _http, _nuevo, _persona


@pytest.fixture
def taller():
    return _nuevo()


def _cobra(conn, fid, forma, cent, hora=3):
    return factura_taller.cobrar(conn, fid, _persona(conn), [caja.Pago(forma, cent)], momento=_h(hora))[0]


def _otra(conn, oid, hora=5):
    return factura_taller.emitir(conn, oid, _persona(conn), FIRMA, "entregadas", momento=_h(hora))


# --- Anular un cobro ----------------------------------------------------------------------------------------------

def test_un_cobro_mal_apuntado_se_anula_y_deja_de_contar(taller):
    _, oid, fid = _facturada(taller)
    antes = caja.resumen_dia(taller, DIA)["por_forma"]
    mal = _cobra(taller, fid, "efectivo", 18000)
    assert factura_taller.pendiente(taller, fid) == 0
    with pytest.raises(DatoNoValido, match="por qué"):
        factura_taller.anular_cobro(taller, mal, _persona(taller), " ")
    assert factura_taller.anular_cobro(taller, mal, _persona(taller), "Pagó con tarjeta", momento=_h(4)) == oid
    assert factura_taller.pendiente(taller, fid) == 18000
    _cobra(taller, fid, "tarjeta", 18000, 4)
    r = caja.resumen_dia(taller, DIA)
    assert r["por_forma"]["efectivo"] == antes["efectivo"] and r["por_forma"]["tarjeta"] == antes["tarjeta"] + 18000
    assert r["facturas_taller_cobradas"]["cobros"] == 1
    c = factura_taller.cobros(taller, fid)
    assert [x["anulado"] for x in c] == [True, False] and c[0]["anulado_motivo"] == "Pagó con tarjeta"
    with pytest.raises(DatoNoValido, match="ya está anulado"):
        factura_taller.anular_cobro(taller, mal, _persona(taller), "Otra vez")
    with pytest.raises(NoEncontrado):
        factura_taller.anular_cobro(taller, 9999, _persona(taller), "No existe")
    for sql in ("UPDATE factura_cobro_anulado SET motivo = 'cambiado'", "DELETE FROM factura_cobro_anulado"):
        with pytest.raises(sqlite3.IntegrityError):
            taller.execute(sql)


def test_con_la_caja_cerrada_no_se_anula_tampoco_en_la_base(taller):
    _, _, fid = _facturada(taller)
    cobro = _cobra(taller, fid, "tarjeta", 5000)
    caja.cerrar_caja(taller, DIA, 0, _persona(taller, "admin"))
    with pytest.raises(CajaCerrada):
        factura_taller.anular_cobro(taller, cobro, _persona(taller), "Era otra factura")
    with pytest.raises(sqlite3.IntegrityError, match="cerrada"):
        taller.execute("INSERT INTO factura_cobro_anulado VALUES (?, 1, ?, 'Era otra factura')", (cobro, DIA))


# --- Rectificar una factura ya cobrada ------------------------------------------------------------------------------

def test_lo_pagado_con_la_factura_rectificada_cuenta_en_la_nueva(taller):
    _, oid, fid = _facturada(taller)
    _cobra(taller, fid, "tarjeta", 15000)
    facturacion.rectificar(taller, fid, "Datos del cliente equivocados", _persona(taller), fecha=DIA)
    nueva = _otra(taller, oid)
    assert factura_taller.pendiente(taller, nueva) == 3000 and factura_taller.pendiente(taller, fid) == 0
    vista = factura_taller.de_orden(taller, oid)["vigente"]
    assert (vista["cobrado_cent"], vista["pendiente_cent"], vista["a_devolver_cent"]) == (15000, 3000, 0)
    assert vista["cobros"][0]["de_factura"] == facturacion.factura_completa(taller, fid)["codigo"]
    assert [f["pendiente_cent"] for f in factura_taller.sin_cobrar(taller) if f["orden_id"] == oid] == [3000]
    with pytest.raises(DatoNoValido, match="faltan 30,00 €"):
        _cobra(taller, nueva, "tarjeta", 18000, 6)
    _cobra(taller, nueva, "tarjeta", 3000, 6)
    assert not [f for f in factura_taller.sin_cobrar(taller) if f["orden_id"] == oid]
    assert caja.resumen_dia(taller, DIA)["facturas_taller_cobradas"]["importe_cent"] == 18000  # una vez, no dos


def test_en_un_siniestro_lo_que_pago_el_cliente_no_paga_la_parte_de_la_aseguradora(taller):
    oid = t12._orden(taller, t12._vehiculo(taller))
    t12._siniestro(taller, oid, valoracion=40000)
    t12._forma(taller, "dos_facturas")
    t12._listo(taller, oid)
    fc = t12._emitir(taller, oid)
    fa = taller.execute("SELECT factura_id FROM siniestro_factura WHERE para = 'aseguradora'").fetchone()[0]
    del_cliente = factura_taller.pendiente(taller, fc)
    _cobra(taller, fc, "tarjeta", del_cliente)
    for f in (fc, fa):
        facturacion.rectificar(taller, f, "La franquicia era menor", _persona(taller), fecha=DIA)
    siniestro_taller.valorar(taller, oid, _persona(taller), 40000, 5000, momento=_h(4))
    fc2 = t12._emitir(taller, oid)
    vistas = {v["para"]: v for v in factura_taller.de_orden(taller, oid)["vigentes"]}
    assert (vistas["aseguradora"]["cobrado_cent"], vistas["aseguradora"]["pendiente_cent"]) == (0, 35000)
    # La franquicia era 5.000 y pagó 15.000: lo que pagó de más hay que devolvérselo (16.7).
    v = vistas["cliente"]
    assert (del_cliente, v["id"], v["total_cent"]) == (15000, fc2, 5000)
    assert (v["a_devolver_cent"], v["pendiente_cent"]) == (10000, 0)


# --- Estancia (art. 15.2) -------------------------------------------------------------------------------------------

def test_si_el_coche_vuelve_al_taller_el_aviso_de_recogerlo_deja_de_contar(taller):
    garantia_taller.guardar_ajustes(taller, estancia_precio_dia_cent=1000)
    oid, _, _ = t10._orden(taller, t10._vehiculo(taller))
    p = _persona(taller)
    orden_taller.cambiar_estado(taller, oid, "listo", p, momento=_h(1))
    garantia_taller.avisar(taller, oid, "recoger", p, "telefono", momento=_h(2))
    tarde = (_h(0) + timedelta(days=20)).date()
    assert garantia_taller.estancia(taller, oid, tarde)["dias"] > 10
    orden_taller.cambiar_estado(taller, oid, "en_taller", p, "Falta apretar una rueda", momento=_h(24))
    orden_taller.cambiar_estado(taller, oid, "listo", p, momento=_h(24 * 15))
    e = garantia_taller.estancia(taller, oid, tarde)
    assert e["dias"] == 0 and e["tramos"][0]["terminado_en"][:10] == _h(24).date().isoformat()
    garantia_taller.avisar(taller, oid, "recoger", p, "telefono", momento=_h(24 * 15))  # avisado otra vez
    assert 0 < garantia_taller.estancia(taller, oid, tarde + timedelta(days=10))["dias"] < 15


def test_si_el_taller_cambia_el_presupuesto_el_aviso_anterior_deja_de_contar(taller):
    garantia_taller.guardar_ajustes(taller, estancia_precio_dia_cent=1000)
    p = _persona(taller)
    oid = recepcion.abrir(taller, t10._vehiculo(taller), p, perfiles.cargar("taller"), 99000, combustible=2,
                          motivo="Pierde agua", momento=_h(0))
    presupuesto_taller.anadir_trabajo(taller, oid, p, descripcion="Cambiar la bomba", mano_obra_decimas=20,
                                      precio_unit_cent=9000, momento=_h(0.1))
    presenta = lambda h: presupuesto_taller.presentar(  # noqa: E731
        taller, oid, p, FIRMA, entrega_dias_habiles=2, cliente_domicilio=DOMICILIO, momento=_h(h))
    presenta(0.2)
    garantia_taller.avisar(taller, oid, "decidir", p, "telefono", momento=_h(1))
    dia = (_h(0) + timedelta(days=12)).date()
    assert garantia_taller.estancia(taller, oid, dia)["dias"] > 0
    presenta(24)
    assert garantia_taller.estancia(taller, oid, dia)["dias"] == 0


# --- Las piezas del almacén bajan del stock (TA14) ------------------------------------------------------------------

def _orden_con_piezas(conn, cantidades, pedir=False):
    """Una orden aceptada con líneas de la misma pieza del almacén, que tiene 5 unidades."""
    producto = conn.execute("SELECT id FROM producto WHERE activo = 1 ORDER BY id").fetchone()[0]
    conn.execute("UPDATE producto SET stock = 5 WHERE id = ?", (producto,))
    p = _persona(conn)
    oid = recepcion.abrir(conn, t10._vehiculo(conn), p, perfiles.cargar("taller"), 99000, combustible=2,
                          motivo="Pierde agua", momento=_h(0))
    ids = [presupuesto_taller.anadir_trabajo(conn, oid, p, tipo="pieza", producto_id=producto, cantidad=n,
                                             momento=_h(0.1)) for n in cantidades]
    pid = presupuesto_taller.presentar(conn, oid, p, FIRMA, entrega_dias_habiles=2, cliente_domicilio=DOMICILIO,
                                       momento=_h(0.2))
    presupuesto_taller.aceptar(conn, pid, p, FIRMA_CLIENTE, "Cliente Inventado", momento=_h(0.3))
    if pedir:
        pr = recambios_taller.crear_proveedor(conn, "Recambios Inventados del Repaso", p)
        recambios_taller.pedir(conn, ids[0], pr, p, momento=_h(0.4))
    return oid, producto


def _stock(conn, producto):
    return conn.execute("SELECT stock FROM producto WHERE id = ?", (producto,)).fetchone()[0]


def test_la_pieza_del_almacen_baja_del_stock_una_vez_al_estar_listo(taller):
    oid, producto = _orden_con_piezas(taller, [2])
    p = _persona(taller)
    assert _stock(taller, producto) == 5  # aceptada, pero todavía no montada
    orden_taller.cambiar_estado(taller, oid, "listo", p, momento=_h(1))
    assert _stock(taller, producto) == 3
    m = taller.execute("SELECT * FROM movimiento_stock WHERE producto_id = ? ORDER BY id DESC", (producto,)).fetchone()
    assert (m["cantidad"], m["stock_despues"]) == (-2, 3) and m["nota"].startswith("Montado en la orden OR-")
    orden_taller.cambiar_estado(taller, oid, "en_taller", p, "Falta apretar una rueda", momento=_h(2))
    orden_taller.cambiar_estado(taller, oid, "listo", p, momento=_h(3))
    assert _stock(taller, producto) == 3


def test_si_el_stock_dice_que_no_hay_tantas_no_se_para_el_coche_y_pide_recuento(taller):
    oid, producto = _orden_con_piezas(taller, [4, 3])  # siete montadas y el stock dice cinco
    orden_taller.cambiar_estado(taller, oid, "listo", _persona(taller), momento=_h(1))
    assert _stock(taller, producto) == 0
    notas = [f[0] for f in taller.execute("SELECT nota FROM movimiento_stock WHERE producto_id = ? AND motivo ="
                                          " 'ajuste' ORDER BY id DESC LIMIT 2", (producto,))]
    assert "se montaron 3 y el stock decía 1. Haz un recuento" in notas[0] and "recuento" not in notas[1]


def test_una_pieza_pedida_para_el_coche_no_sale_del_almacen(taller):
    oid, producto = _orden_con_piezas(taller, [2], pedir=True)
    orden_taller.cambiar_estado(taller, oid, "listo", _persona(taller), momento=_h(1))
    assert _stock(taller, producto) == 5


# --- La API ---------------------------------------------------------------------------------------------------------

def test_api_anular_cobro_solo_gestion(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    _, oid, fid = _facturada(conn)
    cobro = _cobra(conn, fid, "tarjeta", 5000)
    url, cuerpo = f"/api/cobros-taller/{cobro}/anular", {"motivo": "Era otra factura"}
    assert http.post(url, headers=cab["profesional"], json=cuerpo).status_code == 403
    r = http.post(url, headers=cab["recepcion"], json=cuerpo)
    assert r.status_code == 200, r.text
    assert r.json()["factura"]["vigente"]["pendiente_cent"] == 18000
