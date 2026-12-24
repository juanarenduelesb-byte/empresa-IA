"""Repaso del tablero, la recepción y los resguardos del Taller (24/12/2026), por una tanda que no los construyó."""

from __future__ import annotations

from datetime import timedelta

import pytest
import test_taller_t3 as t3
from centros import orden_taller, presupuesto_taller, recepcion, tablero_taller
from centros.errores import DatoNoValido
from test_taller_t6 import (
    DOMICILIO,
    FIRMA,
    FIRMA_CLIENTE,
    MOMENTO,
    _en_taller,
    _orden,
    _persona,
    _tarjeta,
)
from test_taller_t6 import taller as _taller

taller = _taller


def _dia(n):
    return (MOMENTO + timedelta(days=n)).date().isoformat()


def _punto_en_cambiar(conn, oid):
    p = conn.execute("SELECT id FROM recepcion_punto WHERE orden_id = ? ORDER BY id", (oid,)).fetchone()["id"]
    recepcion.marcar(conn, oid, p, "cambiar", _persona(conn), momento=MOMENTO)
    return p


def test_con_el_presupuesto_aceptado_un_punto_no_entra_como_trabajo_es_una_averia_oculta(taller):
    """RD 1457/1986, art. 14.6: lo que aparece después se avisa al cliente con su importe. «Averías ocultas» lo exige y
    el toque de la inspección se lo saltaba."""
    oid = _en_taller(taller)
    p = _punto_en_cambiar(taller, oid)
    with pytest.raises(DatoNoValido, match="avería oculta"):
        recepcion.al_presupuesto(taller, oid, p, _persona(taller), precio_cent=9900, momento=MOMENTO)
    assert not taller.execute("SELECT 1 FROM orden_trabajo WHERE orden_id = ? AND estado = 'propuesto'",
                              (oid,)).fetchone()


def test_sin_firmar_la_recepcion_no_cambia_la_fecha_del_presupuesto_aceptado(taller):
    """La fecha del presupuesto aceptado la ha firmado el cliente (art. 14.2.f): nadie la mueve desde la recepción."""
    oid = _en_taller(taller, entrega=2)
    firmada = taller.execute("SELECT entrega_prevista FROM orden WHERE id = ?", (oid,)).fetchone()[0]
    with pytest.raises(DatoNoValido, match="presupuesto aceptado"):
        recepcion.cambiar(taller, oid, _persona(taller), {"entrega_prevista": _dia(30)}, momento=MOMENTO)
    # Reenviar la misma fecha con otro cambio no molesta: la tablet manda el formulario entero.
    recepcion.cambiar(taller, oid, _persona(taller), {"entrega_prevista": firmada, "objetos": "Gafas"}, momento=MOMENTO)
    assert taller.execute("SELECT entrega_prevista FROM orden WHERE id = ?", (oid,)).fetchone()[0] == firmada
    assert recepcion.ver(taller, oid)["recepcion"]["objetos"] == "Gafas"


def test_entregado_el_coche_la_recepcion_sin_firmar_ya_no_se_toca_ni_se_firma(taller):
    oid = _en_taller(taller)
    p = _punto_en_cambiar(taller, oid)
    orden_taller.cambiar_estado(taller, oid, "listo", _persona(taller), momento=MOMENTO + timedelta(hours=2))
    orden_taller.entregar(taller, oid, _persona(taller), "Cliente Inventado", FIRMA_CLIENTE,
                          momento=MOMENTO + timedelta(hours=3))
    for accion in (lambda: recepcion.cambiar(taller, oid, _persona(taller), {"km": 99500}, momento=MOMENTO),
                   lambda: recepcion.marcar(taller, oid, p, "bien", _persona(taller), momento=MOMENTO),
                   lambda: recepcion.firmar(taller, oid, _persona(taller), FIRMA_CLIENTE, momento=MOMENTO)):
        with pytest.raises(DatoNoValido, match="entregado"):
            accion()


def test_la_fecha_del_resguardo_de_reparacion_manda_sobre_la_apuntada_al_entrar(taller):
    """Art. 14.7.1.e: la fecha que tiene el cliente en la mano es la del resguardo, no la que se apuntó al recibirlo."""
    oid = _orden(taller)
    recepcion.cambiar(taller, oid, _persona(taller), {"entrega_prevista": _dia(0)}, momento=MOMENTO)
    presupuesto_taller.renunciar(taller, oid, _persona(taller), "Cambiar la batería", "Cliente Inventado",
                                 FIRMA_CLIENTE, momento=MOMENTO)
    presupuesto_taller.emitir_resguardo(taller, oid, _persona(taller), "reparacion", _dia(4), FIRMA, DOMICILIO,
                                        momento=MOMENTO)
    c = _tarjeta(tablero_taller.tablero(taller, MOMENTO + timedelta(days=2)), oid)
    assert c["entrega_prevista"] == _dia(4) and c["retraso_dias"] == 0


def test_el_resguardo_de_reparacion_dice_lo_que_el_cliente_encargo(taller):
    """Art. 14.7.1.d: «Descripción sucinta de la reparación». Con la renuncia y sin líneas apuntadas, el resguardo
    salía sin decir qué se iba a reparar."""
    oid = _orden(taller)
    presupuesto_taller.renunciar(taller, oid, _persona(taller), "Cambiar la batería", "Cliente Inventado",
                                 FIRMA_CLIENTE, momento=MOMENTO)
    rid = presupuesto_taller.emitir_resguardo(taller, oid, _persona(taller), "reparacion", _dia(2), FIRMA, DOMICILIO,
                                              momento=MOMENTO)
    d = presupuesto_taller.documento(taller, oid, "resguardo", rid)
    assert "Lo que encarga: Cambiar la batería" in d["documento"] and "sin conocer" in d["documento"] and d["integro"]


def test_el_tablero_encuentra_al_cliente_sin_escribir_las_tildes(taller):
    oid = _orden(taller)
    taller.execute("UPDATE cliente SET nombre = 'Begoña', apellidos = 'Gutiérrez Inventada' WHERE id = 1")
    for texto in ("begona", "GUTIERREZ", "Gutiérrez inv", "0000-aei"):
        t = tablero_taller.tablero(taller, MOMENTO, texto=texto)
        assert [c["id"] for col in t["columnas"] for c in col["coches"]] == [oid], texto
    assert tablero_taller.tablero(taller, MOMENTO, texto="otra")["total"] == 0


def test_los_coches_de_quien_se_ha_ido_se_ven_en_el_tablero(taller):
    oid = _orden(taller)
    mecanico = _persona(taller, "profesional")
    tablero_taller.asignar(taller, oid, mecanico, _persona(taller), momento=MOMENTO)
    taller.execute("UPDATE persona SET activa = 0 WHERE id = ?", (mecanico,))
    t = tablero_taller.tablero(taller, MOMENTO)
    aviso = next(a for a in _tarjeta(t, oid)["avisos"] if a["texto"] == "Sin quien lo lleve")
    assert "ya no está en el equipo" in aviso["detalle"]
    ido = next(r for r in t["responsables"] if r["id"] == mecanico)
    assert ido["coches"] == 1 and ido["activa"] is False
    assert all(r["activa"] for r in t["responsables"] if r["id"] != mecanico)
    assert mecanico not in {p["id"] for p in tablero_taller.quien_puede_llevar(taller)}


def test_el_mecanico_no_pone_el_precio_de_un_trabajo_que_no_ve(monkeypatch, tmp_path):
    conn, http, cab = t3._http(monkeypatch, tmp_path)
    vid = http.post("/api/clientes/1/vehiculos", headers=cab["recepcion"], json={
        "matricula": "0000AEI", "marca": "Marca Inventada", "modelo": "Modelo Ejemplo", "km": 98000}).json()["id"]
    r = http.post(f"/api/vehiculos/{vid}/recepcion", headers=cab["profesional"], json={
        "km": 99000, "motivo": "Ruido al frenar"}).json()
    oid, p = r["id"], r["puntos"][0]["id"]
    http.put(f"/api/ordenes/{oid}/recepcion/puntos/{p}", headers=cab["profesional"], json={"resultado": "cambiar"})
    url = f"/api/ordenes/{oid}/recepcion/puntos/{p}/presupuesto"
    assert http.post(url, headers=cab["profesional"], json={"precio_cent": 1}).status_code == 403
    assert not conn.execute("SELECT 1 FROM orden_trabajo WHERE orden_id = ?", (oid,)).fetchone()
    assert http.post(url, headers=cab["profesional"], json={"mano_obra_decimas": 10}).status_code == 201
