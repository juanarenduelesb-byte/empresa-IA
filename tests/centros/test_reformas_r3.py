"""R3 (15/12/2026): certificaciones a origen de la obra con su factura, su IVA y sus cobros (RE2, RE11 y RE12).

Se comprueba lo de a origen (lo de esta certificación es lo ejecutado hasta hoy menos lo ya certificado; nunca más de
lo presupuestado ni hacia atrás; la suma de todas da el presupuesto aceptado), que solo entran los capítulos
aceptados, la factura completa en la serie de la caja con lo que pide el RD 1619/2012, art. 6.1 (precio unitario sin
IVA, tipo, cuota aparte y periodo) y el art. 4.1 (nunca ticket), el IVA con la propuesta de la Ley 37/1992,
art. 91.Uno.2.10.º y el general del art. 90.Uno (leídos en el BOE en R0; copia en
`servicios/oficios/reformas/normativa.md`), el cobro con la condición del medio de pago del 91.Uno.2.10.º a), la
anulación de la última con una rectificativa, la migración 0049 (nada cambia ni se borra), la caja del día, la API con
sus permisos (el jefe de obra no ve facturas) y la demo. Empresa, clientes, obras y precios inventados.
"""

import base64
import sqlite3
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import banco_precios, caja, db, demo, facturacion, obras
from centros import certificacion_obra as co
from centros import presupuesto_obra as po
from centros.errores import CajaCerrada, DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"
HOY = date.fromisoformat(DIA)
MOMENTO = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
FIRMA = base64.b64encode(demo.firma_demo(1)).decode("ascii")


def _datos_fiscales(c):
    facturacion.datos_emisor(c, "B00000000", "Calle Inventada 12 · 28000 Ciudad Demo")
    c.execute("UPDATE cliente SET fiscal_nif = 'NIF-INVENTADO-1', fiscal_direccion = 'Calle Inventada 3 · 28000 Ciudad"
              " Demo' WHERE id = 1")


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "reformas", hoy=HOY)
    _datos_fiscales(c)
    return c


def _oficina(c):
    return c.execute("SELECT id FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()[0]


def _partida(c, codigo, capitulo, mo, mat, unidad="m2"):
    ya = c.execute("SELECT id FROM partida WHERE codigo = ?", (codigo,)).fetchone()
    if ya:
        return ya[0]
    return banco_precios.crear(c, {"codigo": codigo, "capitulo": capitulo, "descripcion": f"Partida {codigo}",
                                   "unidad": unidad, "mano_obra_cent": mo, "material_cent": mat,
                                   "maquinaria_cent": 0, "subcontrata_cent": 0}, momento=MOMENTO)


def _obra_en_marcha(c, capitulos=None, tipo_presupuesto=None, inicio="2027-01-04", **datos):
    """Baño inventado: alicatado 4,40 m² × 40 € (18 € de material) = 176 € y desmontaje 2 ud × 25 € = 50 €; base 226 €
    y 10 % propuesto. Presentado, aceptado y empezado el 04/01/2027."""
    base = {"nombre": "Reforma de baño", "direccion": "Calle Inventada 3", "codigo_postal": "28000",
            "municipio": "Ciudad Demo", "tipo": "vivienda_particular", "vivienda_terminada": "1998"}
    oid = obras.crear(c, 1, {**base, **datos}, _oficina(c), hoy=date(2027, 1, 2), momento=datetime(2027, 1, 2, 9))
    ali = _partida(c, "ALI-001", "Alicatados", 2200, 1800)
    dem = _partida(c, "DEM-003", "Demoliciones", 2500, 0, "ud")
    l1 = po.anadir_linea(c, oid, partida_id=ali, momento=MOMENTO)
    po.anadir_medicion(c, l1, "Pared norte", largo_mil=2500, alto_mil=2400)
    po.anadir_medicion(c, l1, "Hueco de la puerta", uds_mil=-1000, largo_mil=800, alto_mil=2000)
    po.anadir_linea(c, oid, partida_id=dem, cantidad_mil=2000, momento=MOMENTO)
    propuesto = po.ver(c, oid, date(2027, 1, 2))["iva"]["propuesto_bp"]
    tipo = tipo_presupuesto or propuesto
    pid = po.presentar(c, oid, _oficina(c), tipo, motivo_iva=None if tipo == propuesto else "Lo dice el asesor",
                       momento=datetime(2027, 1, 2, 10))
    po.aceptar(c, pid, _oficina(c), FIRMA, "Cliente Inventado Uno", capitulos=capitulos,
               momento=datetime(2027, 1, 3, 10))
    if inicio:
        obras.cambiar_estado(c, oid, "en_obra", _oficina(c), fecha=inicio, hoy=date.fromisoformat(inicio),
                             momento=datetime.fromisoformat(f"{inicio}T08:00"))
    return oid, pid


def _lineas(c, oid):
    """id de la línea del presupuesto aceptado por código."""
    return {ln["codigo"]: ln["linea_id"] for ln in co.calcular(c, oid, hoy=HOY)["lineas"]}


# --- A origen -------------------------------------------------------------------------------------------------

def test_la_primera_certificacion_es_lo_hecho_hasta_hoy(conn):
    oid, _ = _obra_en_marcha(conn)
    ids = _lineas(conn, oid)
    c = co.calcular(conn, oid, DIA, {ids["DEM-003"]: 2000, ids["ALI-001"]: 2200}, HOY)
    assert c["errores"] == [] and c["puede"]
    # 2 ud × 25 € = 50 €; 2,20 m² × 40 € = 88 €
    assert [(ln["codigo"], ln["esta_mil"], ln["importe_cent"]) for ln in c["lineas"]] == \
        [("ALI-001", 2200, 8800), ("DEM-003", 2000, 5000)]
    assert (c["origen_cent"], c["anterior_cent"], c["base_cent"]) == (13800, 0, 13800)
    assert (c["periodo_desde"], c["periodo_hasta"], c["numero"]) == ("2027-01-04", DIA, 1)
    assert c["cuotas"] == {"1000": 1380, "2100": 2898}


def test_la_segunda_resta_lo_ya_certificado_y_todas_suman_el_presupuesto(conn):
    oid, pid = _obra_en_marcha(conn)
    ids = _lineas(conn, oid)
    co.emitir(conn, oid, _oficina(conn), 1000, "2027-01-08", {ids["DEM-003"]: 2000, ids["ALI-001"]: 1333},
              momento=datetime(2027, 1, 8, 18))
    c = co.calcular(conn, oid, DIA, {ids["ALI-001"]: 4400}, HOY)
    ali = next(ln for ln in c["lineas"] if ln["codigo"] == "ALI-001")
    # A origen 4,40 m² = 176,00 €; antes 1,333 m² = 53,32 €; esta, 122,68 € (no 3,067 × 40 = 122,68 por casualidad:
    # se resta a origen, al céntimo).
    assert (ali["anterior_mil"], ali["esta_mil"], ali["anterior_cent"], ali["importe_cent"]) == \
        (1333, 3067, 5332, 12268)
    assert c["periodo_desde"] == "2027-01-09" and c["numero"] == 2
    co.emitir(conn, oid, _oficina(conn), 1000, DIA, {ids["ALI-001"]: 4400}, momento=MOMENTO)
    total = sum(x["base_cent"] for x in co.ver(conn, oid, HOY)["certificaciones"])
    assert total == po.documento(conn, pid, HOY)["aceptado_base_cent"] == 22600
    # Todo certificado: no queda nada nuevo.
    assert any("nada nuevo" in e for e in co.calcular(conn, oid, DIA, None, HOY)["errores"])


@pytest.mark.parametrize("origen, mensaje", [
    (4401, "pasa de lo presupuestado"),
    (-1, "no es una cantidad válida"),
])
def test_a_origen_no_pasa_de_lo_presupuestado(conn, origen, mensaje):
    oid, _ = _obra_en_marcha(conn)
    ids = _lineas(conn, oid)
    with pytest.raises(DatoNoValido, match=mensaje):
        co.emitir(conn, oid, _oficina(conn), 1000, DIA, {ids["ALI-001"]: origen}, momento=MOMENTO)


def test_a_origen_no_va_hacia_atras_ni_el_periodo(conn):
    oid, _ = _obra_en_marcha(conn)
    ids = _lineas(conn, oid)
    co.emitir(conn, oid, _oficina(conn), 1000, "2027-01-08", {ids["ALI-001"]: 3000, ids["DEM-003"]: 2000},
              momento=datetime(2027, 1, 8, 18))
    with pytest.raises(DatoNoValido, match="menos de lo ya certificado"):
        co.emitir(conn, oid, _oficina(conn), 1000, DIA, {ids["ALI-001"]: 2000}, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="no puede ser anterior"):
        co.emitir(conn, oid, _oficina(conn), 1000, "2027-01-07", {ids["ALI-001"]: 4000}, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="futura"):
        co.emitir(conn, oid, _oficina(conn), 1000, "2027-01-12", {ids["ALI-001"]: 4000}, momento=MOMENTO)


def test_solo_entran_los_capitulos_aceptados(conn):
    oid, pid = _obra_en_marcha(conn, capitulos=[1])  # acepta Alicatados, no Demoliciones
    c = co.calcular(conn, oid, DIA, None, HOY)
    assert [ln["codigo"] for ln in c["lineas"]] == ["ALI-001"]
    dem = conn.execute("SELECT l.id FROM obra_presupuesto_linea l JOIN obra_presupuesto_capitulo k"
                       " ON k.id = l.capitulo_id WHERE k.presupuesto_id = ? AND l.codigo = 'DEM-003'",
                       (pid,)).fetchone()[0]
    with pytest.raises(DatoNoValido, match="capítulos aceptados"):
        co.calcular(conn, oid, DIA, {dem: 1000}, HOY)


def test_solo_con_la_obra_en_marcha_y_no_para_otra_constructora(conn):
    oid, _ = _obra_en_marcha(conn, inicio=None)  # aceptada, sin empezar
    assert co.puede_certificar(conn, oid) == (False, co.puede_certificar(conn, oid)[1])
    assert "en obra, parada o terminada" in co.puede_certificar(conn, oid)[1]
    otra, _ = _obra_en_marcha(conn, tipo="otra_constructora", vivienda_terminada=None)
    ok, motivo = co.puede_certificar(conn, otra)
    assert not ok and "art. 84.Uno.2.º f" in motivo and "6.1.m" in motivo
    ids = _lineas(conn, otra)
    with pytest.raises(DatoNoValido, match="inversión del sujeto pasivo"):
        co.emitir(conn, otra, _oficina(conn), 2100, DIA, {ids["ALI-001"]: 1000}, momento=MOMENTO)


# --- Factura (RD 1619/2012, arts. 4.1 y 6.1) ------------------------------------------------------------------

def test_factura_completa_en_la_serie_de_la_caja_con_el_art_6_1(conn):
    oid, _ = _obra_en_marcha(conn)
    ids = _lineas(conn, oid)
    cid = co.emitir(conn, oid, _oficina(conn), 1000, DIA, {ids["DEM-003"]: 2000, ids["ALI-001"]: 2200},
                    momento=MOMENTO)
    d = co.documento(conn, cid)
    f = facturacion.factura_completa(conn, d["factura_id"])
    # 4.1: completa (nunca ticket), en la serie F de la caja y con su numeración (6.1.a y b).
    assert (f["tipo"], f["serie"], f["codigo"], f["fecha"]) == ("completa", "F", "F2027-00001", DIA)
    # 6.1.c, d y e: empresa y cliente con nombre, NIF y domicilio.
    assert (f["emisor_nif"], f["destinatario_nif"]) == ("B00000000", "NIF-INVENTADO-1")
    # 6.1.g y h: tipo y cuota aparte, sobre la base sin IVA.
    assert (f["tipo_iva_bp"], f["base_cent"], f["cuota_cent"], f["total_cent"]) == (1000, 13800, 1380, 15180)
    assert f["obra"]["certificacion"] == 1 and f["obra"]["periodo_desde"] == "2027-01-04"
    texto = d["documento"]
    # 6.1.f: precio unitario sin IVA; 6.1.i: periodo de las obras.
    assert "Precio: 40,00 €/m² · a origen 2,20 · anterior 0,00 · esta 2,20 m² = 88,00 €" in texto
    assert "Periodo de las obras que se facturan: del 04/01/2027 al 11/01/2027." in texto
    assert "IVA del 10 %: 13,80 €" in texto and "art. 91.Uno.2.10.º" in texto and "cheque nominativo" in texto
    assert d["integra"] and co.verificar(conn, cid)
    # En el libro para la gestoría, con su base, tipo y cuota.
    libro = facturacion.libro_csv(conn, DIA, DIA)
    assert "F2027-00001" in libro and "138,00;10,00;13,80" in libro


def test_la_factura_pide_nif_y_domicilio_del_cliente_y_de_la_empresa(conn):
    oid, _ = _obra_en_marcha(conn)
    ids = _lineas(conn, oid)
    conn.execute("UPDATE cliente SET fiscal_nif = NULL WHERE id = 1")
    with pytest.raises(DatoNoValido, match="6.1.c, d y e"):
        co.emitir(conn, oid, _oficina(conn), 1000, DIA, {ids["DEM-003"]: 2000}, momento=MOMENTO)
    assert conn.execute("SELECT COUNT(*) FROM factura").fetchone()[0] == 0  # todo o nada


def test_numeracion_correlativa_con_otras_facturas_de_la_serie(conn):
    uno, _ = _obra_en_marcha(conn)
    dos, _ = _obra_en_marcha(conn, nombre="Pintura del salón")
    co.emitir(conn, uno, _oficina(conn), 1000, "2027-01-08", {_lineas(conn, uno)["DEM-003"]: 2000},
              momento=datetime(2027, 1, 8, 18))
    with pytest.raises(DatoNoValido, match="fecha anterior"):  # la serie de la caja no va hacia atrás (N13)
        co.emitir(conn, dos, _oficina(conn), 1000, "2027-01-07", {_lineas(conn, dos)["DEM-003"]: 2000},
                  momento=datetime(2027, 1, 7, 18))
    cid = co.emitir(conn, dos, _oficina(conn), 1000, DIA, {_lineas(conn, dos)["DEM-003"]: 2000}, momento=MOMENTO)
    assert co.documento(conn, cid)["factura"] == "F2027-00002" and co.documento(conn, cid)["numero"] == 1


# --- IVA (Ley 37/1992, arts. 90.Uno y 91.Uno.2.10.º) ---------------------------------------------------------

def test_iva_propuesto_10_y_otro_tipo_con_motivo(conn):
    oid, _ = _obra_en_marcha(conn)
    ids = _lineas(conn, oid)
    todo = {ids["ALI-001"]: 4400, ids["DEM-003"]: 2000}
    c = co.calcular(conn, oid, DIA, todo, HOY)
    assert c["iva"]["propuesto_bp"] == 1000
    assert {r["letra"]: r["estado"] for r in c["iva"]["requisitos"]} == {"a": "cumple", "b": "cumple", "c": "cumple",
                                                                         "pago": "pendiente"}
    with pytest.raises(DatoNoValido, match="escribe por qué"):
        co.emitir(conn, oid, _oficina(conn), 2100, DIA, todo, momento=MOMENTO)
    cid = co.emitir(conn, oid, _oficina(conn), 2100, DIA, todo,
                    motivo_iva="El cliente usa la vivienda para su despacho", momento=MOMENTO)
    d = co.documento(conn, cid)
    assert (d["tipo_iva_bp"], d["iva_propuesto_bp"], d["cuota_cent"]) == (2100, 1000, 4746)
    assert "Tipo de IVA elegido por la empresa: El cliente usa la vivienda para su despacho" in d["documento"]
    assert "art. 91.Uno.2.10.º" not in d["documento"]
    with pytest.raises(DatoNoValido, match="10 % o del 21 %"):
        co.emitir(conn, oid, _oficina(conn), 400, DIA, {ids["DEM-003"]: 1000}, motivo_iva="Otro", momento=MOMENTO)


def test_el_40_de_materiales_se_mide_a_origen_art_91_uno_2_10_c(conn):
    """Una certificación de solo alicatado (45 % de material) no cambia la obra: a origen, con la demolición, no pasa
    del 40 %. Y una obra con más material que eso va al 21 %."""
    oid, _ = _obra_en_marcha(conn)
    ids = _lineas(conn, oid)
    solo_ali = co.calcular(conn, oid, DIA, {ids["ALI-001"]: 4400}, HOY)
    c = next(r for r in solo_ali["iva"]["requisitos"] if r["letra"] == "c")
    # 4,40 × 18 = 79,20 € de 176 € = 45 %: pasa del 40 % solo con esto a origen.
    assert (c["estado"], solo_ali["iva"]["propuesto_bp"]) == ("no_cumple", 2100) and "a origen" in c["texto"]
    con_dem = co.calcular(conn, oid, DIA, {ids["ALI-001"]: 4400, ids["DEM-003"]: 2000}, HOY)
    assert con_dem["iva"]["propuesto_bp"] == 1000 and con_dem["iva"]["material_bp"] == 3504


def test_iva_21_si_no_es_vivienda_art_91_uno_2_10_a(conn):
    oid, _ = _obra_en_marcha(conn, tipo="local", vivienda_terminada=None)
    ids = _lineas(conn, oid)
    c = co.calcular(conn, oid, DIA, {ids["ALI-001"]: 1000}, HOY)
    assert c["iva"]["propuesto_bp"] == 2100 and c["iva"]["requisitos"][0]["estado"] == "no_cumple"


def test_iva_21_si_la_vivienda_no_tiene_dos_anios_al_empezar_art_91_uno_2_10_b(conn):
    oid, _ = _obra_en_marcha(conn, vivienda_terminada="2025-06-01")
    ids = _lineas(conn, oid)
    c = co.calcular(conn, oid, DIA, {ids["ALI-001"]: 1000, ids["DEM-003"]: 2000}, HOY)
    b = next(r for r in c["iva"]["requisitos"] if r["letra"] == "b")
    assert (b["estado"], c["iva"]["propuesto_bp"]) == ("no_cumple", 2100)


# --- Cobro (art. 91.Uno.2.10.º a, párrafo tercero) -----------------------------------------------------------

def _emitida(c, tipo=1000):
    oid, _ = _obra_en_marcha(c)
    ids = _lineas(c, oid)
    motivo = None if tipo == 1000 else "Prueba del 21 %"
    return co.emitir(c, oid, _oficina(c), tipo, DIA, {ids["DEM-003"]: 2000, ids["ALI-001"]: 2200}, motivo_iva=motivo,
                     momento=MOMENTO)


def test_al_10_se_cobra_por_transferencia_tarjeta_o_cheque(conn):
    cid = _emitida(conn)
    f = co.documento(conn, cid)["factura_id"]
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago("transferencia", 10000), caja.Pago("cheque", 4000)],
              momento=MOMENTO)
    assert co.pendiente(conn, f) == 1180
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago("tarjeta", 1180)], momento=MOMENTO)
    d = co.documento(conn, cid)
    assert d["pendiente_cent"] == 0 and not d["fuera_de_condicion"]
    with pytest.raises(DatoNoValido, match="ya está cobrada"):
        co.cobrar(conn, cid, _oficina(conn), [caja.Pago("tarjeta", 1)], momento=MOMENTO)


@pytest.mark.parametrize("forma", ["efectivo", "bizum"])
def test_al_10_en_efectivo_o_bizum_solo_con_el_aviso_y_queda_marcado(conn, forma):
    cid = _emitida(conn)
    with pytest.raises(DatoNoValido, match="art. 91.Uno.2.10.º"):
        co.cobrar(conn, cid, _oficina(conn), [caja.Pago(forma, 5000)], momento=MOMENTO)
    # Tampoco por la base, sin el aviso.
    f = co.documento(conn, cid)["factura_id"]
    with pytest.raises(sqlite3.IntegrityError, match="aviso"):
        conn.execute("INSERT INTO obra_cobro (factura_id, forma, importe_cent, persona_id, momento)"
                     " VALUES (?, ?, 100, ?, ?)", (f, forma, _oficina(conn), f"{DIA}T10:00:00"))
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago(forma, 5000)], aviso_aceptado=True, momento=MOMENTO)
    d = co.documento(conn, cid)
    assert d["fuera_de_condicion"] and d["cobros"][0]["fuera_de_condicion"] == 1
    assert ("Bizum" in co.aviso_cobro(1000, forma)) == (forma == "bizum")


def test_al_21_el_efectivo_no_avisa(conn):
    cid = _emitida(conn, tipo=2100)
    assert co.aviso_cobro(2100, "efectivo") is None
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago("efectivo", 1000)], momento=MOMENTO)
    assert not co.documento(conn, cid)["fuera_de_condicion"]


def test_el_cobro_entra_en_la_caja_del_dia_y_no_con_la_caja_cerrada(conn):
    cid = _emitida(conn)
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago("transferencia", 10000), caja.Pago("cheque", 5180)],
              momento=MOMENTO)
    r = caja.resumen_dia(conn, DIA)
    assert r["facturas_obra_cobradas"] == {"cobros": 2, "importe_cent": 15180}
    assert r["por_forma"]["transferencia"] == 10000 and r["por_forma"]["cheque"] == 5180
    assert r["cobrado_cent"] == 15180
    caja.cerrar_caja(conn, "2027-01-12", 0, _oficina(conn))
    otro = _emitida(conn)
    with pytest.raises(CajaCerrada):
        co.cobrar(conn, otro, _oficina(conn), [caja.Pago("tarjeta", 100)], momento=datetime(2027, 1, 12, 10))


def test_no_se_cobra_mas_de_lo_que_falta_tampoco_en_la_base(conn):
    cid = _emitida(conn)
    with pytest.raises(DatoNoValido, match="faltan"):
        co.cobrar(conn, cid, _oficina(conn), [caja.Pago("tarjeta", 15181)], momento=MOMENTO)
    f = co.documento(conn, cid)["factura_id"]
    with pytest.raises(sqlite3.IntegrityError, match="más de lo que falta"):
        conn.execute("INSERT INTO obra_cobro (factura_id, forma, importe_cent, persona_id, momento)"
                     " VALUES (?, 'tarjeta', 15181, ?, ?)", (f, _oficina(conn), f"{DIA}T10:00:00"))


# --- Anular (rectificativa) y lo que no cambia -----------------------------------------------------------------

def test_anular_la_ultima_con_rectificativa_y_se_vuelve_a_certificar(conn):
    oid, _ = _obra_en_marcha(conn)
    ids = _lineas(conn, oid)
    uno = co.emitir(conn, oid, _oficina(conn), 1000, "2027-01-08", {ids["ALI-001"]: 1000, ids["DEM-003"]: 2000},
                    momento=datetime(2027, 1, 8, 18))
    dos = co.emitir(conn, oid, _oficina(conn), 1000, DIA, {ids["ALI-001"]: 3000}, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="Solo se anula la última"):
        co.rectificar(conn, uno, "Mal medido", _oficina(conn), momento=MOMENTO)
    # Desde la caja, la rectificativa de una certificación la hace su módulo.
    fdos = co.documento(conn, dos)["factura_id"]
    rid = facturacion.rectificar(conn, fdos, "Mal medido el alicatado", _oficina(conn), fecha=DIA)
    r = conn.execute("SELECT * FROM factura WHERE id = ?", (rid,)).fetchone()
    assert (r["tipo"], r["rectifica_id"], r["tipo_iva_bp"], r["base_cent"], r["cuota_cent"]) == \
        ("rectificativa", fdos, 1000, -8000, -800)
    assert "certificación n.º 2" in r["motivo"]
    assert co.documento(conn, dos)["anulada"] and co.documento(conn, dos)["pendiente_cent"] == 0
    with pytest.raises(DatoNoValido, match="rectificada"):
        co.cobrar(conn, dos, _oficina(conn), [caja.Pago("tarjeta", 100)], momento=MOMENTO)
    # La siguiente parte de la n.º 1 y lleva el número 3 (la 2 queda anulada, no se reutiliza).
    c = co.calcular(conn, oid, DIA, {ids["ALI-001"]: 2500}, HOY)
    assert (c["numero"], c["anterior_cent"], c["periodo_desde"]) == (3, 9000, "2027-01-09")


def test_con_cobros_no_se_anula_sola(conn):
    cid = _emitida(conn)
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago("efectivo", 100)], aviso_aceptado=True, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="19.a"):
        co.rectificar(conn, cid, "Cobrada en efectivo", _oficina(conn), momento=MOMENTO)


def test_lo_emitido_no_cambia_ni_se_borra_y_la_huella_lo_ve(conn):
    cid = _emitida(conn)
    for sql in ("UPDATE obra_certificacion SET base_cent = 1 WHERE id = ?",
                "DELETE FROM obra_certificacion WHERE id = ?",
                "UPDATE obra_certificacion_linea SET origen_mil = 0 WHERE certificacion_id = ?",
                "DELETE FROM obra_certificacion_linea WHERE certificacion_id = ?"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql, (cid,))
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago("tarjeta", 100)], momento=MOMENTO)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM obra_cobro")
    # Una certificación que no cuadra con su factura no entra.
    f = co.documento(conn, cid)["factura_id"]
    fila = dict(conn.execute("SELECT * FROM obra_certificacion WHERE id = ?", (cid,)).fetchone())
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO obra_certificacion (obra_id, presupuesto_id, numero, factura_id, periodo_desde,"
                     " periodo_hasta, origen_cent, anterior_cent, base_cent, tipo_iva_bp, cuota_cent, total_cent,"
                     " iva_propuesto_bp, requisitos, material_cent, documento, documento_sha256, persona_id, creado)"
                     " VALUES (?, ?, 9, ?, ?, ?, 1, 0, 1, 1000, 0, 1, 1000, '[]', 0, 'x', ?, ?, ?)",
                     (fila["obra_id"], fila["presupuesto_id"], f, DIA, DIA, "0" * 64, _oficina(conn), DIA))
    # La huella ve un documento cambiado a escondidas (sin los disparadores).
    conn.execute("DROP TRIGGER obra_certificacion_sin_cambios")
    conn.execute("UPDATE obra_certificacion SET documento = documento || ' ' WHERE id = ?", (cid,))
    assert not co.verificar(conn, cid)


# --- API y permisos -------------------------------------------------------------------------------------------

def _http(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "reformas", hoy=HOY)
    _datos_fiscales(c)
    http = TestClient(app_mod.crear_app(c))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = c.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return c, http, cab


def test_api_certificar_cobrar_y_anular(monkeypatch):
    c, api, cab = _http(monkeypatch)
    ofi, jefe = cab["recepcion"], cab["profesional"]
    oid, _ = _obra_en_marcha(c)
    ids = _lineas(c, oid)
    v = api.get(f"/api/obras/{oid}/certificaciones", headers=ofi)
    assert v.status_code == 200 and v.json()["puede"] and v.json()["siguiente"]["numero"] == 1
    origen = {str(ids["DEM-003"]): 2000, str(ids["ALI-001"]): 2200}
    r = api.post(f"/api/obras/{oid}/certificaciones/calcular", headers=ofi, json={"hasta": DIA, "origen": origen})
    assert r.status_code == 200 and r.json()["base_cent"] == 13800
    # El jefe de obra no ve ni emite facturas.
    assert api.get(f"/api/obras/{oid}/certificaciones", headers=jefe).status_code == 403
    assert api.post(f"/api/obras/{oid}/certificaciones", headers=jefe,
                    json={"hasta": DIA, "origen": origen, "tipo_iva_bp": 1000}).status_code == 403
    r = api.post(f"/api/obras/{oid}/certificaciones", headers=ofi,
                 json={"hasta": DIA, "origen": origen, "tipo_iva_bp": 1000})
    assert r.status_code == 201, r.text
    cid = r.json()["id"]
    assert r.json()["documento"]["factura"] == "F2027-00001"
    assert api.get(f"/api/certificaciones-obra/{cid}", headers=jefe).status_code == 403
    # Efectivo al 10 %: sin el aviso, 400 con el texto; con el aviso, se apunta.
    r = api.post(f"/api/certificaciones-obra/{cid}/cobros", headers=ofi,
                 json={"pagos": [{"forma": "efectivo", "importe_cent": 1000}]})
    assert r.status_code == 400 and "91.Uno.2.10.º" in r.text
    r = api.post(f"/api/certificaciones-obra/{cid}/cobros", headers=ofi,
                 json={"pagos": [{"forma": "transferencia", "importe_cent": 15180}]})
    assert r.status_code == 201, r.text
    assert r.json()["pendiente_cent"] == 0
    # Con cobros no se anula; la factura sale también en Caja con lo de la obra.
    r = api.post(f"/api/certificaciones-obra/{cid}/rectificar", headers=ofi, json={"motivo": "Mal medido"})
    assert r.status_code == 400
    fid = c.execute("SELECT factura_id FROM obra_certificacion WHERE id = ?", (cid,)).fetchone()[0]
    assert api.get(f"/api/facturas/{fid}", headers=ofi).json()["obra"]["certificacion"] == 1
    accesos = api.get("/api/clientes/1/accesos", headers=cab["admin"]).json()["accesos"]
    oficina = c.execute("SELECT nombre FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()[0]
    assert any(a["persona"] == oficina for a in accesos)
    c.close()


def test_api_no_existe_en_otros_sectores(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "taller", hoy=HOY)
    http = TestClient(app_mod.crear_app(c))
    p = c.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
    assert http.get("/api/obras/1/certificaciones", headers={"Authorization": "Bearer " + tok}).status_code == 403
    c.close()


# --- Demo -----------------------------------------------------------------------------------------------------

def test_demo_completa_trae_certificaciones_integras():
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "reformas", ahora=datetime(2027, 1, 11, 11, 0))
    certs = c.execute("SELECT id, tipo_iva_bp FROM obra_certificacion").fetchall()
    # Cambiado con la aprobación de Juan del 16/12 (docs/21): la demo trae certificaciones sin cuota (tipo 0) de la
    # obra con la inversión del sujeto pasivo apuntada (R6, R9).
    assert len(certs) >= 3 and {t for _, t in certs} == {0, 1000, 2100}
    for cid, _ in certs:
        assert co.verificar(c, cid), cid
    # Ninguna de otra constructora sin la inversión del sujeto pasivo apuntada, y alguna por cobrar.
    for (oid,) in c.execute("SELECT DISTINCT x.obra_id FROM obra_certificacion x JOIN obra o ON o.id = x.obra_id"
                            " WHERE o.tipo = 'otra_constructora'").fetchall():
        assert co.isp_vigente(c, oid)["aplica"], oid
    assert co.sin_cobrar(c) and c.execute("SELECT COUNT(*) FROM obra_cobro").fetchone()[0] >= 1
    assert not c.execute("SELECT 1 FROM obra_cobro WHERE fuera_de_condicion = 1").fetchone()


# --- Repaso (15/12): el jefe de obra tampoco ve las facturas ni la caja por la puerta de Caja -----------------------

def test_repaso_el_jefe_de_obra_no_ve_facturas_ni_caja_por_las_rutas_de_caja(monkeypatch):
    """R1 dice que el jefe de obra no ve facturas ni cobros (`es_jefe_obra`): las de las certificaciones llevan
    importes, y nombre, NIF y domicilio del cliente. `/api/facturas`, `/api/facturas/{id}`, `/api/caja` y
    `/api/tickets/{id}` no lo miraban y se las daban. La oficina las sigue viendo."""
    c, api, cab = _http(monkeypatch)
    ofi, jefe = cab["recepcion"], cab["profesional"]
    oid, _ = _obra_en_marcha(c)
    ids = _lineas(c, oid)
    origen = {str(ids["DEM-003"]): 2000, str(ids["ALI-001"]): 2200}
    r = api.post(f"/api/obras/{oid}/certificaciones", headers=ofi,
                 json={"hasta": DIA, "origen": origen, "tipo_iva_bp": 1000})
    assert r.status_code == 201, r.text
    fid = c.execute("SELECT factura_id FROM obra_certificacion WHERE id = ?", (r.json()["id"],)).fetchone()[0]
    ticket = c.execute("SELECT id FROM ticket ORDER BY id").fetchone()
    rutas = [f"/api/facturas?desde={DIA}&hasta={DIA}", f"/api/facturas/{fid}", f"/api/caja?dia={DIA}"]
    if ticket:
        rutas.append(f"/api/tickets/{ticket[0]}")
    for ruta in rutas:
        r = api.get(ruta, headers=jefe)
        assert r.status_code == 403, (ruta, r.status_code, r.text[:200])
        assert api.get(ruta, headers=ofi).status_code == 200, ruta
    assert api.get(f"/api/facturas/{fid}", headers=ofi).json()["destinatario_nif"]
    c.close()


# --- Repaso (15/12): un cobro apuntado por error se anula con el motivo ------------------------------------------

def test_repaso_un_cobro_por_error_se_anula_y_deja_de_contar(conn):
    """Antes no había forma: el cobro no cambia ni se borra (la base), así que 1.000 € apuntados por 100 € dejaban la
    factura cobrada, la caja del día con ese dinero y la certificación sin poder rectificarse. Ahora se anula con el
    motivo, como un ticket: no se borra, deja de contar y se puede cobrar lo bueno o anular la certificación."""
    cid = _emitida(conn)  # 151,80 € al 10 %
    f = co.documento(conn, cid)["factura_id"]
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago("transferencia", 15180)], momento=MOMENTO)
    cobro = co.documento(conn, cid)["cobros"][0]["id"]
    assert caja.resumen_dia(conn, DIA)["cobrado_cent"] == 15180
    with pytest.raises(DatoNoValido, match="por qué se anula"):
        co.anular_cobro(conn, cobro, _oficina(conn), "no", momento=MOMENTO)
    assert co.anular_cobro(conn, cobro, _oficina(conn), "Era de otra obra", momento=MOMENTO) == cid
    d = co.documento(conn, cid)
    assert d["pendiente_cent"] == 15180 and d["cobrado_cent"] == 0
    assert d["cobros"][0]["anulado"] and d["cobros"][0]["anulado_motivo"] == "Era de otra obra"
    assert caja.resumen_dia(conn, DIA)["facturas_obra_cobradas"] == {"cobros": 0, "importe_cent": 0}
    assert co.sin_cobrar(conn)[0]["factura_id"] == f
    with pytest.raises(DatoNoValido, match="ya está anulado"):
        co.anular_cobro(conn, cobro, _oficina(conn), "Otra vez", momento=MOMENTO)
    # Se puede apuntar el bueno (la base ya no cuenta el anulado) y, sin cobros vigentes, rectificar.
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago("tarjeta", 15180)], momento=MOMENTO)
    assert co.pendiente(conn, f) == 0
    co.anular_cobro(conn, co.documento(conn, cid)["cobros"][1]["id"], _oficina(conn), "Tampoco era",
                    momento=MOMENTO)
    co.rectificar(conn, cid, "Mal medido el alicatado", _oficina(conn), momento=MOMENTO)
    # La anulación no cambia ni se borra; el cobro sigue guardado.
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        conn.execute("UPDATE obra_cobro_anulado SET motivo = 'Otro motivo' WHERE cobro_id = ?", (cobro,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        conn.execute("DELETE FROM obra_cobro_anulado WHERE cobro_id = ?", (cobro,))
    assert conn.execute("SELECT COUNT(*) FROM obra_cobro WHERE factura_id = ?", (f,)).fetchone()[0] == 2


def test_repaso_no_se_anula_un_cobro_con_la_caja_de_su_dia_cerrada(conn):
    cid = _emitida(conn)
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago("tarjeta", 1000)], momento=MOMENTO)
    cobro = co.documento(conn, cid)["cobros"][0]["id"]
    caja.cerrar_caja(conn, DIA, 0, _oficina(conn))
    with pytest.raises(CajaCerrada):
        co.anular_cobro(conn, cobro, _oficina(conn), "Era de otra obra", momento=datetime(2027, 1, 12, 9))
    with pytest.raises(sqlite3.IntegrityError, match="cerrada"):
        conn.execute("INSERT INTO obra_cobro_anulado (cobro_id, persona_id, momento, motivo) VALUES (?, ?, ?, ?)",
                     (cobro, _oficina(conn), "2027-01-12T09:00:00", "Era de otra obra"))


def test_repaso_api_anular_cobro_dueno_y_oficina_no_el_jefe(monkeypatch):
    c, api, cab = _http(monkeypatch)
    ofi, jefe = cab["recepcion"], cab["profesional"]
    cid = _emitida(c)
    r = api.post(f"/api/certificaciones-obra/{cid}/cobros", headers=ofi,
                 json={"pagos": [{"forma": "transferencia", "importe_cent": 15180}]})
    assert r.status_code == 201, r.text
    cobro = r.json()["cobros"][0]["id"]
    assert api.post(f"/api/cobros-obra/{cobro}/anular", headers=jefe, json={"motivo": "Era de otra obra"}
                    ).status_code == 403
    assert api.post(f"/api/cobros-obra/{cobro}/anular", headers=ofi, json={"motivo": "no"}).status_code == 422
    r = api.post(f"/api/cobros-obra/{cobro}/anular", headers=ofi, json={"motivo": "Era de otra obra"})
    assert r.status_code == 200, r.text
    assert r.json()["pendiente_cent"] == 15180 and r.json()["cobros"][0]["anulado"]
    assert api.post("/api/cobros-obra/99999/anular", headers=ofi, json={"motivo": "Era de otra obra"}
                    ).status_code == 404
    c.close()
