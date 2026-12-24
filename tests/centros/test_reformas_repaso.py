"""Repaso de Reformas (22/12/2026), hecho por una tanda que no lo construyó: límite del efectivo (Ley 7/2012, art. 7),
derecho a desistir de quien firma fuera del local (RDLeg 1/2007), periodo de una obra terminada e inicio de la obra."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime

import pytest
import test_taller_t13 as tt
from centros import (
    caja,
    db,
    demo,
    factura_taller,
    facturacion,
    obras,
    orden_taller,
    perfiles,
    presupuesto_taller,
    recepcion,
)
from centros import certificacion_obra as co
from centros import partes_obra as pa
from centros import presupuesto_obra as po
from centros.errores import DatoNoValido
from test_reformas_r3 import DIA, FIRMA, HOY, MOMENTO, _datos_fiscales, _emitida, _lineas, _obra_en_marcha, _oficina

PRESENTA, ACEPTA = datetime(2027, 1, 2, 10), datetime(2027, 1, 3, 10)


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "reformas", hoy=HOY)
    _datos_fiscales(c)
    return c


# --- Efectivo (Ley 7/2012, art. 7.Uno) --------------------------------------------------------------------------

def _obra_de(c, precio_cent: int, **datos):
    """Una obra de una sola partida escrita (sin descompuesto: 21 %), aceptada y en obra desde el 04/01/2027."""
    oid = obras.crear(c, 1, {"nombre": "Obra inventada", "direccion": "Calle Inventada 3",
                             "tipo": "vivienda_particular", "vivienda_terminada": "1998", **datos}, _oficina(c),
                      hoy=date(2027, 1, 2), momento=PRESENTA)
    cap = po.nuevo_capitulo(c, oid, "Obra")
    po.anadir_linea(c, oid, capitulo_id=cap, descripcion="Trabajo inventado", unidad="ud",
                    precio_cent=precio_cent, cantidad_mil=1000, momento=PRESENTA)
    pid = po.presentar(c, oid, _oficina(c), 2100, momento=PRESENTA)
    po.aceptar(c, pid, _oficina(c), FIRMA, "Cliente Inventado Uno", momento=ACEPTA)
    obras.cambiar_estado(c, oid, "en_obra", _oficina(c), fecha="2027-01-04", hoy=date(2027, 1, 4),
                         momento=datetime(2027, 1, 4, 8))
    return oid


def _certifica(c, oid, mil=100):
    linea = co.calcular(c, oid, DIA, None, HOY)["lineas"][0]["linea_id"]
    return co.emitir(c, oid, _oficina(c), 2100, DIA, {linea: mil}, momento=MOMENTO)


def test_una_obra_de_mil_euros_no_se_cobra_en_efectivo_ni_por_partes(conn):
    # 826,45 € + 21 % = 1.000,00 €: justo «igual o superior». Una certificación de 100 € es un pago fraccionado.
    oid = _obra_de(conn, 82645)
    cid = _certifica(conn, oid)
    assert "efectivo" not in co.documento(conn, cid)["formas"]
    with pytest.raises(DatoNoValido, match="Ley 7/2012, art. 7.Uno"):
        co.cobrar(conn, cid, _oficina(conn), [caja.Pago("efectivo", 100)], aviso_aceptado=True, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="1.000,00 €"):  # ni escondido entre dos formas
        co.cobrar(conn, cid, _oficina(conn), [caja.Pago("tarjeta", 100), caja.Pago("efectivo", 100)], momento=MOMENTO)
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago("transferencia", 100)], momento=MOMENTO)


def test_por_debajo_de_mil_euros_el_efectivo_sigue_valiendo(conn):
    cid = _certifica(conn, _obra_de(conn, 82600))  # 999,46 € con IVA
    assert "efectivo" in co.documento(conn, cid)["formas"]
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago("efectivo", 100)], momento=MOMENTO)


def test_un_ticket_de_mil_euros_tampoco():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "peluqueria", hoy=HOY)
    producto = conn.execute("SELECT id FROM producto WHERE activo = 1 AND stock >= 1 ORDER BY id").fetchone()[0]
    oficina = _oficina(conn)
    for precio, vale in ((100_000, False), (99_999, True)):
        linea = caja.Linea("producto", producto, precio_unit_cent=precio)
        try:
            conn.execute("UPDATE producto SET precio_cent = ? WHERE id = ?", (precio, producto))
            caja.cobrar(conn, f"{DIA}T10:00", oficina, [linea], [caja.Pago("efectivo", precio)])
            assert vale
        except DatoNoValido as e:
            assert not vale and "Ley 7/2012" in str(e)


def test_en_el_taller_una_factura_de_mil_euros_tampoco():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "taller", hoy=HOY)
    facturacion.datos_emisor(c, "B00000000", "Calle Inventada 12 · 28000 Ciudad Demo")
    for matricula, mano_obra, vale in (("0000TCX", 92_000, False), ("0000TCY", 91_999, True)):
        cliente = tt._cliente(c, telefono="600000015")
        vid = tt._vehiculo(c, cliente, matricula)
        persona, momento = _oficina(c), tt.MOMENTO
        oid = recepcion.abrir(c, vid, persona, perfiles.cargar("taller"), 51000, combustible=2, motivo="Ruido",
                              momento=momento)
        ids = [presupuesto_taller.anadir_trabajo(c, oid, persona, descripcion="Cambiar la correa",
                                                 mano_obra_decimas=20, precio_unit_cent=mano_obra, momento=momento),
               presupuesto_taller.anadir_trabajo(c, oid, persona, tipo="pieza", descripcion="Correa",
                                                 precio_unit_cent=8000, momento=momento)]
        pid = presupuesto_taller.presentar(c, oid, persona, FIRMA, entrega_dias_habiles=2,
                                           cliente_domicilio=tt.DOMICILIO, momento=momento)
        presupuesto_taller.aceptar(c, pid, persona, tt.FIRMA_CLIENTE, "Cliente Inventado T13", momento=momento,
                                   trabajos=ids)
        orden_taller.cambiar_estado(c, oid, "listo", persona, momento=tt._h(1))
        fid = factura_taller.emitir(c, oid, persona, FIRMA, "entregadas", momento=tt._h(2))
        assert facturacion.factura_completa(c, fid)["total_cent"] == mano_obra + 8000
        if vale:
            factura_taller.cobrar(c, fid, persona, [caja.Pago("efectivo", 5000)], momento=tt._h(3))
        else:
            with pytest.raises(DatoNoValido, match="Ley 7/2012"):
                factura_taller.cobrar(c, fid, persona, [caja.Pago("efectivo", 5000)], momento=tt._h(3))
            factura_taller.cobrar(c, fid, persona, [caja.Pago("tarjeta", 5000)], momento=tt._h(3))


# --- Derecho a desistir (RDLeg 1/2007) --------------------------------------------------------------------------

def _presentada(c, contrato, **datos):
    oid = obras.crear(c, 1, {"nombre": "Baño inventado", "direccion": "Calle Inventada 3",
                             "tipo": "vivienda_particular", "vivienda_terminada": "1998", **datos}, _oficina(c),
                      hoy=date(2027, 1, 2), momento=PRESENTA)
    cap = po.nuevo_capitulo(c, oid, "Obra")
    po.anadir_linea(c, oid, capitulo_id=cap, descripcion="Trabajo inventado", unidad="ud", precio_cent=50000,
                    cantidad_mil=1000, momento=PRESENTA)
    return oid, po.presentar(c, oid, _oficina(c), 2100, momento=PRESENTA, contrato=contrato)


@pytest.mark.parametrize("contrato, plazo, dice", [
    ("fuera", "2027-01-17", "catorce días"), ("visita", "2027-02-02", "treinta días"), ("urgente", None, "103.h"),
    ("local", None, None), ("sustancial", None, None), ("empresa", None, None), (None, None, None)])
def test_el_documento_dice_su_derecho_a_desistir_segun_quien_contrata(conn, contrato, plazo, dice):
    oid, pid = _presentada(conn, contrato)
    d = po.documento(conn, pid, ACEPTA.date())
    assert d["integro"] and d["desistir_hasta"] == plazo
    if dice is None:
        assert "DESISTIMIENTO" not in d["documento"] and d["desistimiento"] == []
    else:
        assert dice in d["documento"] and "\n".join(d["desistimiento"]) in d["documento"]
    assert ("MODELO DE FORMULARIO" in d["documento"]) == (plazo is not None)


def test_al_firmar_se_pregunta_si_se_empieza_antes_y_queda_en_lo_firmado(conn):
    oid, pid = _presentada(conn, "fuera")
    with pytest.raises(DatoNoValido, match="99.3"):
        po.aceptar(conn, pid, _oficina(conn), FIRMA, "Cliente Inventado Uno", momento=ACEPTA)
    po.aceptar(conn, pid, _oficina(conn), FIRMA, "Cliente Inventado Uno", momento=ACEPTA, empezar_antes=True)
    d = po.documento(conn, pid, HOY)
    assert "Pide expresamente que la obra empiece antes" in d["aceptacion_documento"] and d["integro"]
    assert "17/01/2027" in d["aceptacion_documento"]
    obras.cambiar_estado(conn, oid, "en_obra", _oficina(conn), hoy=date(2027, 1, 4), momento=datetime(2027, 1, 4, 8))
    # Ni lo que se le dijo ni lo que pidió cambian después; con otra respuesta, lo firmado ya no cuadraría.
    for campo, valor in (("contrato", "local"), ("desistimiento", "x" * 30), ("empezar_antes", 0)):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(f"UPDATE obra_presupuesto SET {campo} = ? WHERE id = ?", (valor, pid))  # noqa: S608


def test_lo_presentado_tampoco_cambia_antes_de_firmar(conn):
    _, pid = _presentada(conn, "fuera")
    for campo, valor in (("contrato", "local"), ("desistimiento", "x" * 30), ("empezar_antes", 1)):
        with pytest.raises(sqlite3.IntegrityError, match="derecho a desistir no cambia"):
            conn.execute(f"UPDATE obra_presupuesto SET {campo} = ? WHERE id = ?", (valor, pid))  # noqa: S608


def test_sin_pedirlo_no_se_empieza_hasta_que_pasa_el_plazo_o_se_escribe_como_lo_pidio(conn):
    oid, pid = _presentada(conn, "fuera")
    po.aceptar(conn, pid, _oficina(conn), FIRMA, "Cliente Inventado Uno", momento=ACEPTA, empezar_antes=False)
    assert "No pide que la obra empiece antes" in po.documento(conn, pid, HOY)["aceptacion_documento"]
    assert obras.ficha(conn, oid, "profesional", date(2027, 1, 17))["esperar_hasta"] == "2027-01-17"
    assert obras.ficha(conn, oid, "profesional", date(2027, 1, 18))["esperar_hasta"] is None
    with pytest.raises(DatoNoValido, match="17/01/2027"):
        obras.cambiar_estado(conn, oid, "en_obra", _oficina(conn), hoy=date(2027, 1, 17))
    obras.cambiar_estado(conn, oid, "en_obra", _oficina(conn), hoy=date(2027, 1, 18))
    otra, pid = _presentada(conn, "fuera")
    po.aceptar(conn, pid, _oficina(conn), FIRMA, "Cliente Inventado Uno", momento=ACEPTA, empezar_antes=False)
    obras.cambiar_estado(conn, otra, "en_obra", _oficina(conn), nota="Correo del 05/01: que empecemos ya",
                         hoy=date(2027, 1, 5))


def test_una_subcontrata_no_es_un_consumidor_y_un_dato_inventado_no_vale(conn):
    with pytest.raises(DatoNoValido, match="una empresa"):
        _presentada(conn, "fuera", tipo="otra_constructora", vivienda_terminada=None)
    with pytest.raises(DatoNoValido, match="Di quién contrata"):
        _presentada(conn, "vecino")


# --- Fechas de la obra ------------------------------------------------------------------------------------------

def test_una_obra_terminada_se_certifica_hasta_el_dia_en_que_termino(conn):
    oid, _ = _obra_en_marcha(conn)
    obras.cambiar_estado(conn, oid, "terminada", _oficina(conn), fecha="2027-01-08", hoy=HOY, momento=MOMENTO)
    assert co.ver(conn, oid, HOY)["siguiente"]["periodo_hasta"] == "2027-01-08"
    origen = {_lineas(conn, oid)["DEM-003"]: 2000}
    assert any("terminó el 08/01/2027" in e for e in co.calcular(conn, oid, DIA, origen, HOY)["errores"])
    cid = co.emitir(conn, oid, _oficina(conn), 1000, None, origen, momento=MOMENTO)
    assert "al 08/01/2027" in co.documento(conn, cid)["documento"]


def test_si_el_fin_se_apunta_antes_de_lo_certificado_el_resto_se_puede_facturar(conn):
    oid, _ = _obra_en_marcha(conn)
    ids = _lineas(conn, oid)
    co.emitir(conn, oid, _oficina(conn), 1000, "2027-01-09", {ids["DEM-003"]: 1000}, momento=datetime(2027, 1, 9, 9))
    obras.cambiar_estado(conn, oid, "terminada", _oficina(conn), fecha="2027-01-08", hoy=HOY, momento=MOMENTO)
    assert co.calcular(conn, oid, DIA, {ids["DEM-003"]: 2000}, HOY)["errores"] == []


def test_el_inicio_no_se_mueve_por_delante_de_lo_ya_hecho(conn):
    oid, _ = _obra_en_marcha(conn)  # en obra desde el 04/01/2027
    pa.crear(conn, oid, _oficina(conn), "Se desmonta el baño", "2027-01-05", hoy=HOY, momento=MOMENTO)
    for malo in (None, "2027-01-06", "2027-02-01"):
        with pytest.raises(DatoNoValido):
            obras.cambiar(conn, oid, {"inicio": malo}, hoy=HOY)
    obras.cambiar(conn, oid, {"inicio": "2027-01-05"}, hoy=HOY)
    obras.cambiar(conn, oid, {"inicio": "2027-01-05", "notas": "Nada que ver con el inicio"}, hoy=HOY)


def test_la_rectificativa_de_una_certificacion_no_lleva_fecha_futura(conn):
    cid = _emitida(conn)
    with pytest.raises(DatoNoValido, match="futura"):
        co.rectificar(conn, cid, "Mal medido", _oficina(conn), fecha="2027-01-12", momento=MOMENTO)
    assert co.rectificar(conn, cid, "Mal medido", _oficina(conn), fecha=DIA, momento=MOMENTO)
