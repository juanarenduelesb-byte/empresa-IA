"""E1 (25/12/2026): facturar una señal o una parte de un presupuesto, y el resto en la final (GE11; D-062, propuesta).

Se comprueba que entre todas las facturas suman lo aceptado, al céntimo y por cada tipo de IVA, también con importes al
azar; que la señal pide el día en que se cobró (Ley 37/1992, art. 75.Dos) y deja el cobro apuntado una sola vez; que no
se factura de más, tampoco por la base; que la final nombra y descuenta las anteriores y se rectifica la primera; el
cobro de cada una; la retención; los libros, el PDF y la API. Todo inventado.
"""

import csv
import io
import random
import shutil
import sqlite3
import subprocess
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import db, demo, facturacion, gastos, gestion_parte, verifactu
from centros import gestion_cuentas as gc
from centros import gestion_factura as gf
from centros import presupuestos as pr
from centros import presupuestos_firma as pf
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

HOY = date(2027, 1, 20)
AHORA = datetime(2027, 1, 20, 9, 0)
LUEGO = datetime(2027, 2, 25, 9, 0)
DIA = HOY.isoformat()
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
UNA = [{"descripcion": "Cuadro", "cantidad_mil": 1000, "precio_cent": 100000}]
DOS = [*UNA, {"descripcion": "Azulejos", "cantidad_mil": 1500, "precio_cent": 33333, "iva_bp": 1000}]


@pytest.fixture
def conn(con_gestion):
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "gestion", hoy=HOY)
    pr.guardar_datos(c, "Ejemplo Instalaciones", "00000000T", "Calle Inventada 1, Ciudad Demo", "600000100")
    c.execute("UPDATE cliente SET fiscal_nombre = 'Ana Inventada', fiscal_nif = '00000000T',"
              " fiscal_direccion = 'Calle Ficticia 1' WHERE id = 1")
    c.execute("UPDATE cliente SET fiscal_nombre = 'Taller Inventado SL', fiscal_nif = 'B00000000',"
              " fiscal_direccion = 'Calle Ficticia 2' WHERE id = 2")
    yield c
    c.close()


def aceptado(c, lineas=UNA, cliente=1, contrato="local", **datos):
    pid = pr.crear(c, cliente, {"titulo": "Reforma del aseo", "contrato": contrato, **datos}, 1, AHORA)
    for ln in lineas:
        pr.anadir_linea(c, pid, ln, AHORA)
    vid = pr.presentar(c, pid, 1, AHORA)
    pf.aceptar(c, vid, 1, "Ana Inventada", medio="papel", fecha_papel=DIA, momento=AHORA)
    return vid


def senal(c, vid, importe, momento=AHORA, **k):
    return gf.facturar(c, vid, 1, k.pop("dia", momento.date().isoformat()), momento=momento, clase="senal",
                       importe_cent=importe, forma=k.pop("forma", "transferencia"), **k)


def parte(c, vid, importe, momento=AHORA, concepto="Instalación del cuadro", **k):
    return gf.facturar(c, vid, 1, momento.date().isoformat(), momento=momento, clase="parte", importe_cent=importe,
                       concepto=concepto, **k)


def final(c, vid, momento=LUEGO, **k):
    return gf.facturar(c, vid, 1, momento.date().isoformat(), momento=momento, clase="final", **k)


def fila(c, fid):
    return c.execute("SELECT * FROM factura WHERE id = ?", (fid,)).fetchone()


def suma_por_tipo(c, fids):
    salida = {}
    for fid in fids:
        f = fila(c, fid)
        for bp, base, cuota in facturacion.tipos_iva(c, f):
            x = salida.setdefault(bp, [0, 0])
            x[0] += base
            x[1] += cuota
        if f["exento_cent"]:
            salida.setdefault(0, [0, 0])[0] += f["exento_cent"]
    return {bp: tuple(x) for bp, x in salida.items() if any(x)}


# --- Las cuentas ---------------------------------------------------------------------------------------------------

def test_la_mitad_al_empezar_y_el_resto_al_acabar(conn):
    vid = aceptado(conn)  # 1.000 + 210 de IVA
    uno = senal(conn, vid, 60500)
    f = fila(conn, uno)
    assert (f["base_cent"], f["cuota_cent"], f["total_cent"]) == (50000, 10500, 60500) and f["tipo"] == "completa"
    p = next(x for x in gf.por_facturar(conn) if x["version_id"] == vid)
    assert (p["facturado_cent"], p["queda_cent"]) == (60500, 60500)
    dos = final(conn, vid)
    f = fila(conn, dos)
    assert (f["base_cent"], f["cuota_cent"], f["total_cent"]) == (50000, 10500, 60500)
    assert not [x for x in gf.por_facturar(conn) if x["version_id"] == vid]
    doc = gf.ver(conn, dos)
    assert doc["integro"] and "Cuadro: 1,00 ud × 1.000,00 €" in doc["documento"]
    assert "Ya facturado en F2027-00001 del 20/01/2027 (señal), con impuestos: -605,00 €" in doc["documento"]
    assert "De F2027-00001 se descuenta: Base al 21 %, -500,00 €; IVA, -105,00 €" in doc["documento"]
    assert "TOTAL: 605,00 €" in doc["documento"]
    # Las líneas de la factura común también suman la base que se factura, no el trabajo entero.
    assert conn.execute("SELECT SUM(total_cent) FROM linea_factura WHERE factura_id = ?", (dos,)).fetchone()[0] == 50000


def test_con_dos_iva_descuento_y_tres_facturas_suma_lo_aceptado(conn):
    vid = aceptado(conn, DOS, descuento_bp=500)
    esperado = {x["iva_bp"]: (x["base_cent"], x["cuota_cent"])
                for x in gf.propuesta(conn, vid, HOY)["totales"]["por_tipo"]}
    fids = [senal(conn, vid, 33333), parte(conn, vid, 77777), final(conn, vid)]
    assert suma_por_tipo(conn, fids) == esperado
    assert [fila(conn, x)["total_cent"] for x in fids[:2]] == [33333, 77777]
    assert sum(fila(conn, x)["total_cent"] for x in fids) == pr.version(conn, vid)["aceptado_total_cent"]
    assert all(gf.verificar(conn, x) for x in fids)


def test_repartir_al_azar_siempre_cuadra():
    azar, imposibles = random.Random(20261225), 0
    for _ in range(4000):
        queda = [gestion_parte._tipo(bp, b, pr._redondea(b * bp, 10000))
                 for bp in azar.sample([0, 400, 1000, 2100], azar.randint(1, 4)) if (b := azar.randint(100, 900000))]
        completo = gestion_parte.cuentas([dict(x) for x in queda], 0)
        antes = []
        for _ in range(azar.randint(1, 5)):
            total = sum(x["base_cent"] + x["cuota_cent"] for x in queda)
            if total < 300:
                break
            importe = azar.randint(100, total - 100)
            try:
                trozo = gestion_parte.repartir(queda, importe)
            except DatoNoValido:  # queda un tipo con un céntimo de base y otro de cuota: lo dice y no factura
                imposibles += 1
                break
            assert sum(x["base_cent"] + x["cuota_cent"] for x in trozo) == importe
            for x in trozo:  # la cuota es la de su tipo; el redondeo se lleva como mucho un par de céntimos
                assert x["base_cent"] > 0 <= x["cuota_cent"]
                assert abs(x["cuota_cent"] - x["base_cent"] * x["iva_bp"] / 10000) <= 3
            antes.append({"por_tipo": trozo})
            queda = gestion_parte.resto(completo, antes)
            assert all(x["base_cent"] > 0 and x["cuota_cent"] >= 0 for x in queda)
            assert all(abs(x["cuota_cent"] - x["base_cent"] * x["iva_bp"] / 10000) <= 6 for x in queda)
    assert imposibles <= 2


def test_exento_y_con_iva(conn):
    motivo = "Ley 37/1992, art. 20.Uno.9.º"
    vid = aceptado(conn, [{**UNA[0], "iva_bp": 0}, DOS[1]], sin_iva_motivo=motivo)
    fids = [senal(conn, vid, 50000), final(conn, vid)]
    assert suma_por_tipo(conn, fids) == {0: (100000, 0), 1000: (50000, 5000)}
    assert all(gf.verificar(conn, x) and f"Exento de IVA: {motivo}" in gf.ver(conn, x)["documento"] for x in fids)


# --- La señal ------------------------------------------------------------------------------------------------------

def test_la_senal_se_factura_cobrada_y_su_cobro_queda_apuntado(conn):
    vid = aceptado(conn)
    with pytest.raises(DatoNoValido, match="75.Dos"):
        senal(conn, vid, 10000, dia="2027-01-21")
    with pytest.raises(DatoNoValido, match="cómo te han pagado"):
        senal(conn, vid, 10000, forma=None)
    assert not gf.vigentes(conn, vid) and gc.cobrado(conn, vid) == 0  # sin la forma no queda ni factura ni cobro
    fid = senal(conn, vid, 36300, dia="2027-01-18")
    assert gc.cuenta(conn, vid) == {"a_cobrar_cent": 36300, "cobrado_cent": 36300, "pendiente_cent": 0,
                                    "por_devolver_cent": 0}
    m = gc.movimientos(conn, "cobros", vid)
    assert [(x["fecha"], x["importe_cent"], x["factura"]) for x in m] == [("2027-01-18", 36300, "F2027-00001")]
    doc = gf.ver(conn, fid)
    assert "Pago recibido el 18/01/2027" in doc["documento"] and "Vence" not in doc["documento"]
    assert "Señal a cuenta de «Reforma del aseo»" in doc["documento"]
    assert "Facturado hasta aquí, con esta: 363,00 €. Queda por facturar: 847,00 €." in doc["documento"]
    assert "el día en que la cobras" in doc["aviso_plazo"]  # a un particular, dos días tarde
    verifactu.datos_sistema(conn, "Productor Inventado", "B00000000", "VC")
    r = verifactu.bloque_alta(conn, fid, {"PrimerRegistro": "S"}, "2027-01-20T09:00:00+01:00")
    assert r["FechaOperacion"] == "18-01-2027"


def test_la_senal_en_efectivo_mira_el_trabajo_entero(conn):
    vid = aceptado(conn)  # 1.210 €: desde 1.000 € nada en efectivo, tampoco una parte (Ley 7/2012, art. 7.Uno)
    with pytest.raises(DatoNoValido, match="efectivo"):
        senal(conn, vid, 10000, forma="efectivo")
    assert not gf.vigentes(conn, vid)


def test_senal_por_todo_el_presupuesto(conn):
    vid = aceptado(conn, DOS)
    fid = senal(conn, vid, pr.version(conn, vid)["aceptado_total_cent"])
    assert gf.verificar(conn, fid) and not [x for x in gf.por_facturar(conn) if x["version_id"] == vid]
    with pytest.raises(DatoNoValido, match="ya está facturado"):
        final(conn, vid)


def test_senal_de_una_empresa_que_retiene(conn):
    vid = aceptado(conn, cliente=2, contrato="empresa")
    senal(conn, vid, 60500, retencion_bp=1500)
    assert gc.cobrado(conn, vid) == 53000  # 605 menos el 15 % de 500
    assert gf.propuesta(conn, vid, HOY)["retencion_bp"] == 1500  # la misma, propuesta para la siguiente
    dos = final(conn, vid, retencion_bp=1500)
    assert gc.cuenta(conn, vid)["pendiente_cent"] == 53000 and gf.ver(conn, dos)["retencion_cent"] == 7500


# --- No de más -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("cambio, error", [
    ({"importe_cent": 121001}, "Quedan 1.210,00 €"), ({"importe_cent": 99}, "al menos 1 €"),
    ({"importe_cent": None}, "al menos 1 €"), ({"importe_cent": True}, "al menos 1 €"),
    ({"importe_cent": 120950}, "menos de 1 €"), ({"importe_cent": 121000}, "todo lo que queda"),
    ({"concepto": " "}, "qué parte"), ({"concepto": "a\x00bcdef"}, "no se puede guardar"),
    ({"clase": "otra"}, "Se factura"), ({"clase": "final"}, "El importe solo"),
    ({"clase": "final", "importe_cent": None}, "No hay ninguna señal"), ({"clase": "total"}, "El importe solo")])
def test_lo_que_no_vale(conn, cambio, error):
    vid = aceptado(conn)
    datos = {"clase": "parte", "importe_cent": 50000, "concepto": "El cuadro", **cambio}
    with pytest.raises(DatoNoValido, match=error):
        gf.facturar(conn, vid, 1, DIA, momento=AHORA, **datos)
    assert not conn.execute("SELECT 1 FROM factura").fetchone()


def test_con_una_senal_no_se_factura_el_trabajo_entero(conn):
    vid = aceptado(conn)
    senal(conn, vid, 60500)
    with pytest.raises(DatoNoValido, match="factura final"):
        gf.facturar(conn, vid, 1, DIA, momento=AHORA)
    with pytest.raises(DatoNoValido, match="Quedan 605,00 €"):
        parte(conn, vid, 60501)
    with pytest.raises(DatoNoValido, match=r"\(F2027-00001\): rectifica antes"):
        pf.anular(conn, vid, 1, "acuerdo", momento=AHORA)


def _cola(conn, vid, total, clase, numero=90, rectifica="NULL"):
    """Mete por detrás una factura con ese total; devuelve la orden que la engancha al presupuesto."""
    tipo = "completa" if rectifica == "NULL" else "rectificativa"
    conn.execute("INSERT INTO factura (serie, anio, numero, codigo, tipo, fecha, rectifica_id, emisor_nombre,"
                 " emisor_nif, emisor_direccion, destinatario_nombre, destinatario_nif, destinatario_direccion,"
                 " emitida_por, emitida_en, tipo_iva_bp, base_cent, cuota_cent, exento_cent, total_cent)"
                 f" SELECT serie, anio, {numero}, 'X{numero}', '{tipo}', fecha, {rectifica}, emisor_nombre, emisor_nif,"
                 f" emisor_direccion, destinatario_nombre, destinatario_nif, destinatario_direccion, emitida_por,"
                 f" emitida_en, tipo_iva_bp, 0, 0, {total}, {total} FROM factura WHERE id = 1")
    fid = conn.execute("SELECT MAX(id) FROM factura").fetchone()[0]
    if clase:
        conn.execute("INSERT INTO gestion_parcial VALUES (?, ?)", (fid, clase))
    return (f"INSERT INTO gestion_factura SELECT {fid}, {vid}, 0, 0, fecha_operacion, NULL, datos, documento,"
            " documento_sha256 FROM gestion_factura WHERE factura_id = 1")


@pytest.mark.parametrize("total, clase, error", [
    (60501, "parte", "pasan de lo que"), (60499, "final", "no cierra"), (0, "parte", "pasan de lo que"),
    (100, None, "ya está facturado")])
def test_la_base_tampoco_deja_facturar_de_mas(conn, total, clase, error):
    vid = aceptado(conn)
    senal(conn, vid, 60500)
    with pytest.raises(sqlite3.IntegrityError, match=error):
        conn.execute(_cola(conn, vid, total, clase))


def test_por_la_base_ni_cambios_ni_cobros_de_mas(conn):
    vid = aceptado(conn)
    uno = senal(conn, vid, 60500)
    parte(conn, vid, 12100)
    for sql in ("UPDATE gestion_parcial SET clase = 'parte'", "DELETE FROM gestion_parcial",
                f"INSERT OR REPLACE INTO gestion_parcial VALUES ({uno}, 'final')",
                f"INSERT INTO gestion_cobro VALUES (9, {vid}, 'cobro', '{DIA}', 12101, 'tarjeta', NULL, 1, '{DIA}',"
                " NULL, NULL, NULL)"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)
    gc.cobrar(conn, vid, 1, DIA, 12100, "tarjeta", momento=AHORA)  # lo justo, sí
    final(conn, vid)
    with pytest.raises(sqlite3.IntegrityError, match="antes la factura final"):
        conn.execute(_cola(conn, vid, -60500, "senal", rectifica=uno))


# --- Rectificar ----------------------------------------------------------------------------------------------------

def test_primero_se_rectifica_la_final_y_la_senal_se_rehace_sin_cobrarla_otra_vez(conn):
    vid = aceptado(conn)
    uno = senal(conn, vid, 60500)
    dos = final(conn, vid)
    with pytest.raises(DatoNoValido, match="rectifica primero la final"):
        gf.rectificar(conn, uno, "La dirección estaba mal", 1, momento=LUEGO)
    r2 = facturacion.rectificar(conn, dos, "La dirección estaba mal", 1, fecha="2027-02-25")
    r1 = gf.rectificar(conn, uno, "La dirección estaba mal", 1, momento=LUEGO)
    assert suma_por_tipo(conn, [uno, dos, r1, r2]) == {} and all(gf.verificar(conn, x) for x in (uno, dos, r1, r2))
    assert "Ya facturado en F2027-00001 del 20/01/2027 (señal), con impuestos: 605,00 €" in gf.ver(conn, r2)[
        "documento"]
    assert gc.por_devolver(conn)[0]["por_devolver_cent"] == 60500
    with pytest.raises(DatoNoValido, match="si es el mismo dinero"):  # no lo adivina: lo pregunta
        senal(conn, vid, 60500, LUEGO, dia=DIA)
    suelta = gc.senales_sueltas(conn, vid)["cobros"][0]
    otra = senal(conn, vid, 60500, LUEGO, dia=DIA, cobro_ids=[suelta["id"]])
    assert gc.cobrado(conn, vid) == 60500 and gc.por_devolver(conn) == []
    assert gf.verificar(conn, otra) and gf.verificar(conn, final(conn, vid))


def test_si_no_se_hace_la_senal_queda_por_devolver_y_se_puede_anular(conn):
    vid = aceptado(conn)
    gf.rectificar(conn, senal(conn, vid, 30000), "Al final no se hace", 1, momento=AHORA)
    pf.anular(conn, vid, 1, "acuerdo", momento=AHORA)
    assert gc.por_devolver(conn)[0]["por_devolver_cent"] == 30000


# --- Lo que encontró la revisión de otro agente (25/12/2026) ---

def test_rehacer_una_senal_con_otra_parte_sin_cobrar_no_apunta_el_dinero_dos_veces(conn):
    vid = aceptado(conn)
    uno = parte(conn, vid, 30000)
    dos = senal(conn, vid, 20000)
    gf.rectificar(conn, dos, "La dirección estaba mal", 1, momento=AHORA)
    assert gc.por_devolver(conn) == [] and gc.por_factura(conn, vid)[uno]["pendiente_cent"] == 10000
    s = gc.senales_sueltas(conn, vid)
    ids = [x["id"] for x in s["cobros"]]
    assert s["queda_cent"] == 20000
    with pytest.raises(DatoNoValido, match="faltan 50,00 €"):
        senal(conn, vid, 25000, cobro_ids=ids)
    tres = senal(conn, vid, 25000, cobro_ids=ids, cobro_nuevo=True)  # el mismo dinero y 50 € más
    assert gc.cobrado(conn, vid) == 25000 and gc.senales_sueltas(conn, vid)["cobros"] == []
    est = gc.por_factura(conn, vid)
    assert est[tres]["pendiente_cent"] == 0 and est[uno]["pendiente_cent"] == 30000
    with pytest.raises(DatoNoValido, match="ya está en otra factura"):
        senal(conn, vid, 20000, cobro_ids=ids)


def test_otro_pago_distinto_se_apunta_o_se_dice(conn):
    vid = aceptado(conn)
    uno = parte(conn, vid, 30000)
    gc.cobrar(conn, vid, 1, DIA, 30000, "tarjeta", momento=AHORA, factura_id=uno)
    gf.rectificar(conn, uno, "No era esa parte", 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="no se pierde ningún pago"):  # 300 de más y 300 nuevos: no caben
        senal(conn, vid, 30000, forma="bizum")
    with pytest.raises(DatoNoValido, match="efectivo"):  # el límite se mira siempre
        senal(conn, vid, 30000, forma="efectivo")
    gc.cobrar(conn, vid, 1, DIA, 30000, "tarjeta", tipo="devolucion", momento=AHORA)
    dos = senal(conn, vid, 30000, forma="bizum")
    assert gc.cobrado(conn, vid) == 30000 and gc.por_factura(conn, vid)[dos]["pendiente_cent"] == 0


def test_la_senal_devuelta_ya_no_se_ofrece_y_otro_pago_se_apunta(conn):
    vid = aceptado(conn)
    gf.rectificar(conn, senal(conn, vid, 20000), "Lo dejamos para luego", 1, momento=AHORA)
    dev = gc.cobrar(conn, vid, 1, DIA, 20000, "transferencia", tipo="devolucion", momento=AHORA)
    assert gc.senales_sueltas(conn, vid)["cobros"] == []
    gc.anular_movimiento(conn, "cobros", dev, 1, "No salió", AHORA)
    parte(conn, vid, 30000)
    senal(conn, vid, 10000, cobro_nuevo=True)  # es otro pago: 200 de antes y 100 nuevos
    assert gc.cobrado(conn, vid) == 30000


def test_dos_veces_rehecha_no_inventa_dinero(conn):
    """Segunda revisión: 200 y 100 € en dos cobros; la tercera señal, de 300, es ese dinero."""
    vid = aceptado(conn)
    parte(conn, vid, 30000)
    gf.rectificar(conn, senal(conn, vid, 20000), "Estaba mal", 1, momento=AHORA)
    ids = [x["id"] for x in gc.senales_sueltas(conn, vid)["cobros"]]
    gf.rectificar(conn, senal(conn, vid, 30000, cobro_ids=ids, cobro_nuevo=True), "Otra vez mal", 1, momento=AHORA)
    ids = [x["id"] for x in gc.senales_sueltas(conn, vid)["cobros"]]
    assert len(ids) == 2
    senal(conn, vid, 30000, cobro_ids=ids)
    assert gc.cobrado(conn, vid) == 30000


def test_lo_devuelto_se_descuenta_una_vez(conn):
    vid = aceptado(conn)
    uno, dos = senal(conn, vid, 20000), senal(conn, vid, 30000)
    for fid in (uno, dos):
        gf.rectificar(conn, fid, "Estaba mal", 1, momento=AHORA)
    gc.cobrar(conn, vid, 1, DIA, 20000, "transferencia", tipo="devolucion", momento=AHORA)
    parte(conn, vid, 30000)
    s = gc.senales_sueltas(conn, vid)
    assert s["queda_cent"] == 30000
    senal(conn, vid, 30000, cobro_ids=[s["cobros"][1]["id"]])
    assert gc.cobrado(conn, vid) == 30000


def test_un_envio_repetido_no_hace_dos_senales(conn):
    vid = aceptado(conn)
    senal(conn, vid, 30000, facturado_cent=0)
    with pytest.raises(DatoNoValido, match="ya van 300,00 €"):
        senal(conn, vid, 30000, facturado_cent=0)
    assert gc.cobrado(conn, vid) == 30000 and len(gf.vigentes(conn, vid)) == 1


def test_todas_al_mismo_nif(conn):
    vid = aceptado(conn)
    senal(conn, vid, 30000)
    conn.execute("UPDATE cliente SET fiscal_nif = '00.000.000-t' WHERE id = 1")
    assert not gf.propuesta(conn, vid, HOY)["falta"]  # el mismo, escrito de otra manera
    conn.execute("UPDATE cliente SET fiscal_nif = 'B99999999' WHERE id = 1")
    with pytest.raises(DatoNoValido, match="NIF del cliente ha cambiado desde F2027-00001"):
        final(conn, vid)
    conn.execute("UPDATE cliente SET fiscal_nif = '00000000T' WHERE id = 1")
    conn.execute("UPDATE centro SET nif = '99999999R'")
    with pytest.raises(DatoNoValido, match="NIF tuyo ha cambiado"):
        final(conn, vid)


def test_si_la_senal_no_llego_se_reclama_la_senal_y_no_la_parte(conn):
    vid = aceptado(conn)
    uno = parte(conn, vid, 30000, vencimiento="2027-01-25")
    gc.cobrar(conn, vid, 1, DIA, 30000, "tarjeta", momento=AHORA, factura_id=uno)
    dos = senal(conn, vid, 30000)
    mov = next(m for m in gc.movimientos(conn, "cobros", vid) if m["factura"] == "F2027-00002")
    gc.anular_movimiento(conn, "cobros", mov["id"], 1, "No llegó", AHORA)
    assert [x["id"] for x in gc.por_cobrar(conn, HOY)] == [dos]


def test_fechas_de_la_senal(conn):
    vid = aceptado(conn)
    with pytest.raises(DatoNoValido, match="un año antes"):
        senal(conn, vid, 10000, dia="2026-01-19")
    senal(conn, vid, 10000, dia="2027-01-18")
    with pytest.raises(DatoNoValido, match="pago anticipado"):
        gf.facturar(conn, vid, 1, "2027-01-05", momento=AHORA, clase="final")


def test_muchas_partes_caben_en_el_pdf(conn, tmp_path):
    if not shutil.which("pdftotext"):
        pytest.skip("sin pdftotext en este ordenador")
    vid = aceptado(conn)
    for _ in range(60):
        parte(conn, vid, 1000)
    nombre, datos = gf.hacer_pdf(conn, final(conn, vid))
    (tmp_path / nombre).write_bytes(datos)
    texto = subprocess.run(["pdftotext", "-layout", str(tmp_path / nombre), "-"], capture_output=True,
                           check=True).stdout.decode("utf-8")
    assert texto.count("Ya facturado en") == 60


def test_la_union_de_cobro_y_factura_no_se_toca_por_la_base(conn):
    vid, otro = aceptado(conn), aceptado(conn)
    uno, dos = senal(conn, vid, 10000), senal(conn, otro, 10000)
    for sql in (f"INSERT INTO gestion_cobro_factura VALUES (1, {dos})", "DELETE FROM gestion_cobro_factura",
                f"UPDATE gestion_cobro_factura SET factura_id = {dos}",
                f"INSERT OR REPLACE INTO gestion_cobro_factura VALUES (1, {uno})"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)
    parte(conn, vid, 5000)
    with pytest.raises(DatoNoValido, match="no es de una factura vigente"):
        gc.cobrar(conn, vid, 1, DIA, 1, "tarjeta", momento=AHORA, factura_id=dos)


# --- Cobros, libros, PDF y API -------------------------------------------------------------------------------------

def test_cada_factura_sabe_lo_que_le_falta(conn):
    vid = aceptado(conn)
    uno, dos = parte(conn, vid, 30000, vencimiento="2027-01-25"), senal(conn, vid, 20000)
    tres = final(conn, vid, vencimiento="2027-03-20")
    est = gc.por_factura(conn, vid)
    assert [est[x]["pendiente_cent"] for x in (uno, dos, tres)] == [30000, 0, 71000]
    assert {x["id"]: x["estado"] for x in gc.facturas(conn, LUEGO.date())} == {
        uno: "vencida", dos: "cobrada", tres: "pendiente"}
    assert [x["pendiente_cent"] for x in gc.por_cobrar(conn, LUEGO.date())] == [30000, 71000]
    gc.cobrar(conn, vid, 1, "2027-02-25", 40000, "transferencia", momento=LUEGO)
    assert [x["id"] for x in gc.por_cobrar(conn, LUEGO.date())] == [tres]
    assert "De los 710,00 € me han llegado 100,00 €. Quedan 610,00 €" in gc.aviso(conn, tres, LUEGO.date())["texto"]
    assert gc.cuenta(conn, vid)["pendiente_cent"] == 61000


def test_el_libro_y_el_resumen_suman_lo_aceptado(conn):
    vid = aceptado(conn, DOS)
    senal(conn, vid, 50000)
    final(conn, vid)
    filas = list(csv.DictReader(io.StringIO(gc.libro_ingresos(conn, "2027-01-01", "2027-03-31")), delimiter=";"))
    assert [f["Descripción"].split(":")[0] for f in filas] == ["Señal", "Señal", "Factura final", "Factura final"]
    total = sum(round(float(f["Total"].replace(",", ".")) * 100) for f in filas if f["Total"])
    assert total == pr.version(conn, vid)["aceptado_total_cent"]
    v = gastos._ventas(conn, "2027-01-01", "2027-03-31")
    assert {(x["tipo_iva_bp"], x["base_cent"], x["cuota_cent"]) for x in v["por_tipo"]} == {
        (2100, 100000, 21000), (1000, 50000, 5000)}


def test_el_pdf_de_cada_una(conn, tmp_path):
    if not shutil.which("pdftotext"):
        pytest.skip("sin pdftotext en este ordenador")
    vid = aceptado(conn, DOS, cliente=2, contrato="empresa", descuento_bp=500)
    fids = [senal(conn, vid, 50000), parte(conn, vid, 30000, concepto="Tabiques levantados"), final(conn, vid)]
    fids.append(gf.rectificar(conn, fids[2], "La dirección estaba mal", 1, momento=LUEGO))
    esperados = [("Pago recibido el 20/01/2027", "Señal a cuenta de", "500,00", "Queda por facturar"),
                 ("Esta parte, terminada el", "Tabiques levantados", "300,00", "Vence el"),
                 ("Trabajo entero, con impuestos", "Ya facturado en F2027-00001", "-500,00", "-300,00"),
                 ("Factura rectificativa", "Rectifica la factura F2027-00003")]
    for fid, esperado in zip(fids, esperados, strict=True):
        nombre, datos = gf.hacer_pdf(conn, fid)
        (tmp_path / nombre).write_bytes(datos)
        r = subprocess.run(["pdftotext", "-layout", str(tmp_path / nombre), "-"], capture_output=True, check=True)
        texto = r.stdout.decode("utf-8")
        assert not r.stderr and all(x in texto for x in esperado), texto


def test_una_factura_entera_se_escribe_igual_que_antes(conn):
    fid = gf.facturar(conn, aceptado(conn), 1, DIA, momento=AHORA)
    g = gf.de_factura_id(conn, fid)
    assert "clase" not in g["datos"] and "Trabajo terminado el 20/01/2027" in g["documento"]
    assert not conn.execute("SELECT 1 FROM gestion_parcial").fetchone()


def test_por_la_api(conn, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("admin", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    vid = aceptado(conn)
    datos = {"version_id": vid, "fecha_operacion": DIA, "clase": "senal", "importe_cent": 60500, "forma": "bizum"}
    assert http.post("/api/facturas-gestion", headers=cab["profesional"], json=datos).status_code == 403
    r = http.post("/api/facturas-gestion", headers=cab["admin"], json=datos)
    assert r.status_code == 201 and r.json()["clase"] == "senal" and r.json()["integro"]
    p = http.get(f"/api/facturas-gestion/propuesta/{vid}", headers=cab["admin"]).json()
    assert p["queda"]["total_cent"] == 60500 and p["anteriores"][0]["codigo"] == "F2027-00001" and p["formas"]
    r = http.post("/api/facturas-gestion", headers=cab["admin"],
                  json={"version_id": vid, "fecha_operacion": DIA, "clase": "final"})
    assert r.status_code == 201 and r.json()["datos"]["deducido"][0]["codigo"] == "F2027-00001"
    r = http.get(f"/api/cobros-gestion/{vid}", headers=cab["admin"]).json()
    assert [(x["clase"], x["pendiente_cent"]) for x in r["facturas"]] == [("senal", 0), ("final", 60500)]
    for importe in (10**30, "x"):
        assert http.post("/api/facturas-gestion", headers=cab["admin"],
                         json={**datos, "importe_cent": importe}).status_code in (400, 422)


def test_se_puede_ver_el_reparto_antes_de_hacerla(conn):
    vid = aceptado(conn, DOS)
    t = gf.probar(conn, vid, "senal", 50000, HOY)
    assert t["total_cent"] == 50000 and len(t["por_tipo"]) == 2 and not gf.vigentes(conn, vid)
    with pytest.raises(DatoNoValido, match="solo se escribe"):
        gf.probar(conn, vid, "final", 50000, HOY)


@pytest.mark.parametrize("ahora", [datetime(2027, 1, 20, 9), datetime(2026, 12, 25, 9), datetime(2027, 3, 1, 9)])
def test_la_demo_ensena_una_senal_por_acabar_y_otra_cerrada(con_gestion, tmp_path, ahora):
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "gestion", ahora=ahora, carpeta_archivos=tmp_path)
    assert sorted(x["facturado_cent"] > 0 for x in gf.por_facturar(c)) == [False, True]
    assert sorted(x["clase"] for x in gf.lista(c) if x["clase"] in gestion_parte.CLASES) == ["final", "senal", "senal"]
    assert all(x["estado"] == "cobrada" for x in gc.facturas(c, ahora.date()) if x["clase"])
    c.close()
