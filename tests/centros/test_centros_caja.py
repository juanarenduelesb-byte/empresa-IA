"""Bonos y caja: venta y descuento de sesiones, cobro con ticket y cierre del día (C1)."""

import json

import pytest
from centros import agenda, bonos
from centros.caja import Linea, Pago, cerrar_caja, cobrar, resumen_dia
from centros.errores import BonoNoValido, CajaCerrada, DatoNoValido, SinStock
from conftest import LUNES

CORTE = "Corte de pelo"  # 18,00 € de ejemplo, 30 min


def cita(conn, ids, hora, cliente=0, servicio=CORTE, persona=0, sala=0, dia=LUNES):
    return agenda.crear_cita(conn, ids["c"][cliente], ids["p"][persona], ids["serv"][servicio], f"{dia}T{hora}",
                             sala_id=ids["s"][sala])


def vender_bono(conn, ids, sesiones=3, cliente=0, servicio=CORTE, caduca=None, hora="09:00"):
    tid = cobrar(conn, f"{LUNES}T{hora}", ids["admin"],
                 [Linea("bono", ids["serv"][servicio], sesiones=sesiones, precio_unit_cent=4500, caduca=caduca)],
                 [Pago("tarjeta", 4500)], cliente_id=ids["c"][cliente])
    return conn.execute("SELECT bono_id FROM linea_ticket WHERE ticket_id = ?", (tid,)).fetchone()["bono_id"]


# --- Bonos ---

def test_vender_bono_y_gastar_sesiones(conn, ids):
    bono = vender_bono(conn, ids, sesiones=2)
    assert bonos.restantes(conn, bono) == 2
    c1 = cita(conn, ids, "10:00")
    cobrar(conn, f"{LUNES}T10:30", ids["admin"], [Linea("servicio", ids["serv"][CORTE], cita_id=c1, bono_id=bono)],
           [], cliente_id=ids["c"][0])
    assert bonos.restantes(conn, bono) == 1
    c2 = cita(conn, ids, "11:00")
    cobrar(conn, f"{LUNES}T11:30", ids["admin"], [Linea("servicio", ids["serv"][CORTE], cita_id=c2, bono_id=bono)], [])
    assert bonos.restantes(conn, bono) == 0
    c3 = cita(conn, ids, "12:00")
    with pytest.raises(BonoNoValido, match="no le quedan"):
        cobrar(conn, f"{LUNES}T12:30", ids["admin"],
               [Linea("servicio", ids["serv"][CORTE], cita_id=c3, bono_id=bono)], [])
    assert conn.execute("SELECT estado FROM cita WHERE id = ?", (c3,)).fetchone()["estado"] == "pendiente"


def test_una_cita_no_descuenta_dos_veces(conn, ids):
    bono = vender_bono(conn, ids)
    c1 = cita(conn, ids, "10:00")
    bonos.descontar_sesion(conn, bono, c1)
    with pytest.raises(BonoNoValido, match="ya descontó"):
        bonos.descontar_sesion(conn, bono, c1)
    assert bonos.restantes(conn, bono) == 2


def test_bono_de_otro_cliente_o_de_otro_servicio(conn, ids):
    bono = vender_bono(conn, ids, cliente=0)
    de_otro = cita(conn, ids, "10:00", cliente=1)
    with pytest.raises(BonoNoValido, match="otro cliente"):
        bonos.descontar_sesion(conn, bono, de_otro)
    otro_servicio = cita(conn, ids, "11:00", servicio="Arreglo de barba")
    with pytest.raises(BonoNoValido, match="otro servicio"):
        bonos.descontar_sesion(conn, bono, otro_servicio)
    assert bonos.restantes(conn, bono) == 3


def test_bono_caducado(conn, ids):
    bono = vender_bono(conn, ids, caduca=LUNES)
    martes = cita(conn, ids, "10:00", dia="2027-01-12")
    with pytest.raises(BonoNoValido, match="caducó"):
        bonos.descontar_sesion(conn, bono, martes)
    el_mismo_dia = cita(conn, ids, "10:00")
    assert bonos.descontar_sesion(conn, bono, el_mismo_dia) == 2


def test_cita_anulada_no_descuenta(conn, ids):
    bono = vender_bono(conn, ids)
    c1 = cita(conn, ids, "10:00")
    agenda.anular_cita(conn, c1)
    with pytest.raises(BonoNoValido):
        bonos.descontar_sesion(conn, bono, c1)


# --- Cobro ---

def test_cobro_con_servicio_y_producto(conn, ids):
    conn.execute("UPDATE producto SET stock = 5")
    c1 = cita(conn, ids, "10:00")
    champu = ids["prod"]["Champú de uso diario"]  # 12,00 € de ejemplo
    tid = cobrar(conn, f"{LUNES}T10:30", ids["admin"],
                 [Linea("servicio", ids["serv"][CORTE], cita_id=c1), Linea("producto", champu, cantidad=2)],
                 [Pago("efectivo", 2000), Pago("tarjeta", 2200)], cliente_id=ids["c"][0])
    t = conn.execute("SELECT * FROM ticket WHERE id = ?", (tid,)).fetchone()
    assert t["total_cent"] == 1800 + 2 * 1200
    assert t["numero"] == "T2027-00001"
    assert conn.execute("SELECT stock FROM producto WHERE id = ?", (champu,)).fetchone()["stock"] == 3
    assert conn.execute("SELECT estado FROM cita WHERE id = ?", (c1,)).fetchone()["estado"] == "hecha"
    linea = conn.execute("SELECT persona_id FROM linea_ticket WHERE cita_id = ?", (c1,)).fetchone()
    assert linea["persona_id"] == ids["p"][0]  # para las comisiones (C3)


def test_pagos_que_no_cuadran_no_dejan_nada(conn, ids):
    conn.execute("UPDATE producto SET stock = 5")
    c1 = cita(conn, ids, "10:00")
    champu = ids["prod"]["Champú de uso diario"]
    with pytest.raises(DatoNoValido, match="suman"):
        cobrar(conn, f"{LUNES}T10:30", ids["admin"],
               [Linea("servicio", ids["serv"][CORTE], cita_id=c1), Linea("producto", champu)],
               [Pago("efectivo", 1000)])
    assert conn.execute("SELECT COUNT(*) FROM ticket").fetchone()[0] == 0
    assert conn.execute("SELECT stock FROM producto WHERE id = ?", (champu,)).fetchone()["stock"] == 5
    assert conn.execute("SELECT estado FROM cita WHERE id = ?", (c1,)).fetchone()["estado"] == "pendiente"


def test_sin_stock_no_se_vende(conn, ids):
    champu = ids["prod"]["Champú de uso diario"]
    conn.execute("UPDATE producto SET stock = 1 WHERE id = ?", (champu,))
    with pytest.raises(SinStock):
        cobrar(conn, f"{LUNES}T10:30", ids["admin"], [Linea("producto", champu, cantidad=2)], [Pago("efectivo", 2400)])
    assert conn.execute("SELECT stock FROM producto WHERE id = ?", (champu,)).fetchone()["stock"] == 1


def test_un_fallo_con_bono_deshace_la_sesion_gastada(conn, ids):
    bono = vender_bono(conn, ids)
    c1 = cita(conn, ids, "10:00")
    champu = ids["prod"]["Champú de uso diario"]  # stock 0
    with pytest.raises(SinStock):
        cobrar(conn, f"{LUNES}T10:30", ids["admin"],
               [Linea("servicio", ids["serv"][CORTE], cita_id=c1, bono_id=bono), Linea("producto", champu)],
               [Pago("efectivo", 1200)])
    assert bonos.restantes(conn, bono) == 3
    assert conn.execute("SELECT COUNT(*) FROM bono_uso").fetchone()[0] == 0


def test_una_cita_no_se_cobra_dos_veces(conn, ids):
    c1 = cita(conn, ids, "10:00")
    cobrar(conn, f"{LUNES}T10:30", ids["admin"], [Linea("servicio", ids["serv"][CORTE], cita_id=c1)],
           [Pago("bizum", 1800)])
    with pytest.raises(DatoNoValido, match="ya está cobrada"):
        cobrar(conn, f"{LUNES}T10:31", ids["admin"], [Linea("servicio", ids["serv"][CORTE], cita_id=c1)],
               [Pago("bizum", 1800)])


def test_forma_de_pago_e_importes_raros(conn, ids):
    linea = [Linea("servicio", ids["serv"][CORTE])]
    with pytest.raises(DatoNoValido):
        cobrar(conn, f"{LUNES}T10:30", ids["admin"], linea, [Pago("cripto", 1800)])
    with pytest.raises(DatoNoValido):
        cobrar(conn, f"{LUNES}T10:30", ids["admin"], linea, [Pago("efectivo", 2800), Pago("tarjeta", -1000)])
    with pytest.raises(DatoNoValido):
        cobrar(conn, f"{LUNES}T10:30", ids["admin"], [Linea("servicio", ids["serv"][CORTE], precio_unit_cent=-5)], [])


def test_numeracion_de_tickets_correlativa_por_año(conn, ids):
    linea = [Linea("servicio", ids["serv"][CORTE])]
    numeros = [conn.execute("SELECT numero FROM ticket WHERE id = ?", (
        cobrar(conn, momento, ids["admin"], linea, [Pago("efectivo", 1800)]),)).fetchone()["numero"]
        for momento in (f"{LUNES}T10:00", f"{LUNES}T11:00", "2028-01-03T10:00")]
    assert numeros == ["T2027-00001", "T2027-00002", "T2028-00001"]


# --- Cierre de caja ---

def test_cierre_de_caja_del_dia(conn, ids):
    corte = ids["serv"][CORTE]
    cobrar(conn, f"{LUNES}T10:00", ids["admin"], [Linea("servicio", corte)], [Pago("efectivo", 1800)])
    cobrar(conn, f"{LUNES}T11:00", ids["admin"], [Linea("servicio", corte)], [Pago("tarjeta", 1800)])
    cobrar(conn, f"{LUNES}T12:00", ids["admin"], [Linea("servicio", corte, precio_unit_cent=2000)],
           [Pago("efectivo", 500), Pago("bizum", 1500)])
    cobrar(conn, "2027-01-12T10:00", ids["admin"], [Linea("servicio", corte)], [Pago("efectivo", 1800)])  # otro día
    cierre = cerrar_caja(conn, LUNES, efectivo_contado_cent=7200, cerrado_por=ids["admin"], fondo_inicial_cent=5000)
    assert cierre["tickets"] == 3
    assert cierre["total_cent"] == 5600
    assert cierre["por_forma"] == {"efectivo": 2300, "tarjeta": 1800, "bizum": 1500, "transferencia": 0}
    assert cierre["efectivo_esperado_cent"] == 7300
    assert cierre["diferencia_cent"] == -100  # falta un euro
    guardado = conn.execute("SELECT * FROM cierre_caja WHERE fecha = ?", (LUNES,)).fetchone()
    assert json.loads(guardado["por_forma"]) == cierre["por_forma"]
    assert guardado["diferencia_cent"] == -100


def test_caja_cerrada_no_admite_cobros_ni_otro_cierre(conn, ids):
    cerrar_caja(conn, LUNES, 0, ids["admin"])
    with pytest.raises(CajaCerrada):
        cobrar(conn, f"{LUNES}T19:00", ids["admin"], [Linea("servicio", ids["serv"][CORTE])], [Pago("efectivo", 1800)])
    with pytest.raises(CajaCerrada):
        cerrar_caja(conn, LUNES, 0, ids["admin"])
    # El día siguiente sigue abierto.
    cobrar(conn, "2027-01-12T10:00", ids["admin"], [Linea("servicio", ids["serv"][CORTE])], [Pago("efectivo", 1800)])


def test_el_cobro_con_bono_no_suma_dinero_en_caja(conn, ids):
    bono = vender_bono(conn, ids)  # 45,00 € con tarjeta
    c1 = cita(conn, ids, "10:00")
    cobrar(conn, f"{LUNES}T10:30", ids["admin"], [Linea("servicio", ids["serv"][CORTE], cita_id=c1, bono_id=bono)], [])
    r = resumen_dia(conn, LUNES)
    assert r["total_cent"] == 4500
    assert r["por_forma"]["tarjeta"] == 4500
    assert r["tickets"] == 2


def test_cierre_con_fecha_mal_escrita(conn, ids):
    with pytest.raises(DatoNoValido):
        cerrar_caja(conn, "11/01/2027", 0, ids["admin"])
