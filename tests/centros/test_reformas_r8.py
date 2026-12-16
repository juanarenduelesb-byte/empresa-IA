"""R8 (16/12/2026): VERI*FACTU enchufado en las facturas de obra (RE7), como en centros y en el Taller (TA5).

No hay norma nueva: se usa lo ya leído y citado en `centros/verifactu.py` (RD 1007/2023, RRSIF; Orden HAC/1177/2024 y
su anexo, listas L2, L3 y L9, leídos en el BOE el 09/12 y el 15/12/2026). VERI*FACTU sigue **apagado** como en centros
(la base no deja encenderlo hasta la declaración responsable y los documentos de la AEAT que faltan: XSD, firma y
servicio web; `servicios/clinicas-y-centros/CIERRE.md`, D-052), así que aquí los registros se generan a mano, como en
`test_centros_verifactu.py` y `test_taller_t13.py`.

Se comprueba que emitir una certificación con VERI*FACTU apagado no genera nada; que la factura de una certificación
(completa, F1, con el NIF del cliente y S1 con su tipo y su cuota), la de una obra con inversión del sujeto pasivo (S2,
sin cuota) y sus rectificativas (R4, «I», con la factura que rectifican) entran en la **misma cadena** que una factura
de la caja y la cadena cuadra; y que el registro de una certificación **no lleva «FechaOperacion»** aunque la factura
diga el periodo de las obras: qué fecha va ahí (el último día del periodo, otra o ninguna) lo dice el asesor fiscal
(pregunta 19.h de docs/21), y el programa no lo decide solo. Empresas, obras y precios inventados.

BC3 (RE15) no se prueba: no se ha podido leer la especificación FIEBDC-3 en su fuente (fiebdc.es) y no se construye.
"""

import json
import sqlite3
from datetime import datetime, timedelta

import pytest
from centros import caja, db, demo, facturacion, verifactu
from centros import certificacion_obra as co
from test_reformas_r3 import DIA, HOY, MOMENTO, _datos_fiscales, _lineas, _obra_en_marcha, _oficina
from test_reformas_r6 import _apunta, _subcontrata

T0 = datetime(2027, 1, 11, 12, 0)


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "reformas", hoy=HOY)
    _datos_fiscales(c)
    return c


def _bloque(c, rid):
    return json.loads(c.execute("SELECT contenido FROM registro_facturacion WHERE id = ?", (rid,)).fetchone()[0])


def _certificada(c, hasta="2027-01-08", momento=MOMENTO):
    """Baño inventado: 1 m² de alicatado y 2 desmontajes hasta el 08/01/2027 (90 €, 10 % propuesto). Devuelve
    (certificación, factura)."""
    oid, _ = _obra_en_marcha(c)
    ids = _lineas(c, oid)
    cid = co.emitir(c, oid, _oficina(c), 1000, hasta, {ids["ALI-001"]: 1000, ids["DEM-003"]: 2000},
                    momento=momento)
    return cid, co.documento(c, cid)["factura_id"]


def _de_caja(c):
    """Una factura simplificada de la caja, como en centros: un cobro de 12,10 € con su factura."""
    pid = c.execute("INSERT INTO producto (nombre, precio_cent, stock) VALUES ('Producto inventado', 1210, 5)"
                    ).lastrowid
    t = caja.cobrar(c, f"{DIA}T10:00", _oficina(c), [caja.Linea("producto", pid, precio_unit_cent=1210)],
                    [caja.Pago("tarjeta", 1210)])
    return facturacion.emitir(c, t, _oficina(c), "simplificada", None)


def test_con_verifactu_apagado_certificar_no_genera_nada_y_no_se_enciende(conn):
    assert verifactu.estado(conn)["activo"] is False
    _certificada(conn)
    assert conn.execute("SELECT COUNT(*) FROM registro_facturacion").fetchone()[0] == 0
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE facturacion_config SET verifactu_activo = 1")
    with pytest.raises(verifactu.VerifactuNoDisponible):
        verifactu.activar(conn)


def test_certificaciones_inversion_y_rectificativas_en_la_misma_cadena_que_la_caja(conn):
    verifactu.datos_sistema(conn, "Productor Inventado SL", "B99999999", "VC")
    cid, fid = _certificada(conn)
    sub = _subcontrata(conn)
    _apunta(conn, sub)
    isp_cid = co.emitir(conn, sub, _oficina(conn), co.INVERSION, DIA, {_lineas(conn, sub)["ALI-001"]: 2200},
                        momento=MOMENTO)
    fisp = co.documento(conn, isp_cid)["factura_id"]
    fcaja = _de_caja(conn)
    regs = {f: verifactu.generar_alta(conn, f, T0 + timedelta(seconds=10 * i))
            for i, f in enumerate((fid, fisp, fcaja))}

    b = _bloque(conn, regs[fid])  # certificación al 10 %: completa, con el cliente y su cuota
    assert b["TipoFactura"] == "F1"
    assert b["Destinatarios"][0]["IDDestinatario"]["NIF"] == "NIF-INVENTADO-1"
    assert b["Desglose"] == [{"Impuesto": "01", "ClaveRegimen": "01", "CalificacionOperacion": "S1",
                              "TipoImpositivo": "10.00", "BaseImponibleOimporteNoSujeto": "90.00",
                              "CuotaRepercutida": "9.00"}]
    assert (b["CuotaTotal"], b["ImporteTotal"]) == ("9.00", "99.00")

    b = _bloque(conn, regs[fisp])  # inversión del sujeto pasivo: S2 (lista L9), sin cuota
    assert b["TipoFactura"] == "F1"
    assert b["Desglose"][0]["CalificacionOperacion"] == "S2" and "CuotaRepercutida" not in b["Desglose"][0]
    assert b["CuotaTotal"] == "0.00"

    assert _bloque(conn, regs[fcaja])["TipoFactura"] == "F2"
    assert _bloque(conn, regs[fcaja])["Encadenamiento"]["RegistroAnterior"]["Huella"] == \
        _bloque(conn, regs[fisp])["Huella"]

    # Las dos rectificativas (una por obra; cada una es la última de su obra) van detrás, en la misma cadena.
    r1 = co.rectificar(conn, cid, "Mal medido el alicatado", _oficina(conn), fecha=DIA, momento=MOMENTO)
    r2 = co.rectificar(conn, isp_cid, "No era esta obra", _oficina(conn), fecha=DIA, momento=MOMENTO)
    b1 = _bloque(conn, verifactu.generar_alta(conn, r1, T0 + timedelta(minutes=1)))
    b2 = _bloque(conn, verifactu.generar_alta(conn, r2, T0 + timedelta(minutes=2)))
    assert (b1["TipoFactura"], b1["TipoRectificativa"]) == ("R4", "I")
    orig = conn.execute("SELECT codigo FROM factura WHERE id = ?", (fid,)).fetchone()[0]
    assert b1["FacturasRectificadas"][0]["IDFacturaRectificada"]["NumSerieFactura"] == orig
    assert (b1["CuotaTotal"], b1["ImporteTotal"]) == ("-9.00", "-99.00")
    assert b2["Desglose"][0]["CalificacionOperacion"] == "S2"  # la rectificativa lleva también la inversión

    assert verifactu.verificar_cadena(conn, ahora=T0 + timedelta(minutes=5)) == []
    assert conn.execute("SELECT COUNT(*) FROM registro_facturacion").fetchone()[0] == 5


def test_qr_de_la_factura_de_una_certificacion(conn):
    _, fid = _certificada(conn)
    qr = verifactu.datos_qr(facturacion.factura_completa(conn, fid))
    assert "B00000000" in qr and "99.00" in qr


def test_sin_fecha_de_operacion_hasta_que_lo_diga_el_asesor_19_h(conn):
    """La factura de la certificación dice el periodo («del 04/01 al 08/01/2027») y se expide el 11/01/2027. El
    registro solo pone «FechaOperacion» cuando el programa sabe qué fecha es (el cobro de la caja, RRSIF art. 10.1.e,
    ya citado en `verifactu.py`); en una certificación no la pone: pregunta 19.h del asesor fiscal."""
    verifactu.datos_sistema(conn, "Productor Inventado SL", "B99999999", "VC")
    cid, fid = _certificada(conn)
    d = co.documento(conn, cid)
    assert (d["periodo_hasta"], d["fecha"]) == ("2027-01-08", DIA)
    b = _bloque(conn, verifactu.generar_alta(conn, fid, T0))
    assert b["IDFactura"]["FechaExpedicionFactura"] == "11-01-2027"
    assert "FechaOperacion" not in b
