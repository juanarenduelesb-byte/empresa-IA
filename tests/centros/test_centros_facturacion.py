"""Facturación (C5): series sin huecos, simplificada y completa, rectificativa, exención por servicio, libro CSV
y VERI*FACTU desactivado. Centro inventado de las pruebas (peluquería) y clínica dental de la demo."""

import csv
import io
import sqlite3
from datetime import date

import pytest
from centros import caja, db, demo, facturacion, verifactu
from centros.errores import DatoNoValido, NoEncontrado

LUNES = "2027-01-11"  # el mismo lunes que conftest

DEST = facturacion.Destinatario("Empresa Inventada SL", "B00000000", "Calle Ficticia 1, Ciudad Ejemplo")


@pytest.fixture
def fiscal(conn):
    with db.transaccion(conn):
        facturacion.datos_emisor(conn, "b11111111", "Calle Inventada 2,  Ciudad Ejemplo")
    return conn


def _producto(conn, ids, cuando=f"{LUNES}T10:00", precio=1210):
    pid = next(iter(ids["prod"].values()))
    conn.execute("UPDATE producto SET stock = 50 WHERE id = ?", (pid,))
    return caja.cobrar(conn, cuando, ids["admin"], [caja.Linea("producto", pid, precio_unit_cent=precio)],
                       [caja.Pago("efectivo", precio)])


def test_base_y_cuota_redondeo():
    assert facturacion.base_y_cuota(12100, 2100) == (10000, 2100)
    assert facturacion.base_y_cuota(1000, 2100) == (826, 174)  # 8,264… → 8,26
    assert facturacion.base_y_cuota(-1000, 2100) == (-826, -174)
    assert facturacion.base_y_cuota(0, 2100) == (0, 0)
    for total in range(0, 3000, 7):
        base, cuota = facturacion.base_y_cuota(total, 2100)
        assert base + cuota == total and abs(base * 1.21 - total) <= 0.61


def test_sin_nif_no_se_factura(conn, ids):
    t = _producto(conn, ids)
    with pytest.raises(DatoNoValido, match="NIF"):
        facturacion.emitir(conn, t, ids["admin"])


def test_simplificada_numera_sin_huecos_por_serie_y_anio(fiscal, ids):
    conn = fiscal
    t1, t2 = _producto(conn, ids), _producto(conn, ids, f"{LUNES}T11:00")
    f1 = facturacion.emitir(conn, t1, ids["admin"])
    f2 = facturacion.emitir(conn, t2, ids["admin"])
    c = [facturacion.factura_completa(conn, f)["codigo"] for f in (f1, f2)]
    assert c == ["T2027-00001", "T2027-00002"]
    # Otro año empieza en 1; la completa tiene su propia serie.
    t3 = _producto(conn, ids, "2028-01-03T10:00")
    assert facturacion.factura_completa(conn, facturacion.emitir(conn, t3, ids["admin"]))["codigo"] == "T2028-00001"
    t4 = _producto(conn, ids, "2028-01-04T10:00")
    f4 = facturacion.emitir(conn, t4, ids["admin"], "completa", DEST)
    assert facturacion.factura_completa(conn, f4)["codigo"] == "F2028-00001"


def test_la_fecha_no_va_hacia_atras_en_la_serie(fiscal, ids):
    conn = fiscal
    t1, t2 = _producto(conn, ids, f"{LUNES}T10:00"), _producto(conn, ids, "2027-01-12T10:00")
    facturacion.emitir(conn, t2, ids["admin"])
    with pytest.raises(DatoNoValido, match="fecha anterior"):
        facturacion.emitir(conn, t1, ids["admin"])
    with pytest.raises(DatoNoValido, match="anterior al cobro"):
        facturacion.emitir(conn, t1, ids["admin"], fecha="2027-01-10")


def test_desglose_iva_y_exencion(fiscal, ids):
    conn = fiscal
    serv = next(iter(ids["serv"].values()))
    conn.execute("UPDATE servicio SET exento_iva = 1 WHERE id = ?", (serv,))
    pid = next(iter(ids["prod"].values()))
    conn.execute("UPDATE producto SET stock = 5 WHERE id = ?", (pid,))
    t = caja.cobrar(conn, f"{LUNES}T10:00", ids["admin"],
                    [caja.Linea("servicio", serv, precio_unit_cent=5000, persona_id=ids["p"][0]),
                     caja.Linea("producto", pid, precio_unit_cent=1210)],
                    [caja.Pago("tarjeta", 6210)])
    # La marca de exento es la del cobro: cambiar el servicio después no cambia la factura.
    conn.execute("UPDATE servicio SET exento_iva = 0 WHERE id = ?", (serv,))
    f = facturacion.factura_completa(conn, facturacion.emitir(conn, t, ids["admin"]))
    assert (f["exento_cent"], f["base_cent"], f["cuota_cent"], f["total_cent"]) == (5000, 1000, 210, 6210)
    assert f["tipo_iva_bp"] == 2100 and "exenta" in f["texto_exencion"]
    assert f["emisor_nif"] == "B11111111" and f["emisor_direccion"] == "Calle Inventada 2, Ciudad Ejemplo"
    assert [ln["exento_iva"] for ln in f["lineas"]] == [1, 0]


def test_completa_pide_destinatario(fiscal, ids):
    t = _producto(fiscal, ids)
    with pytest.raises(DatoNoValido, match="destinatario"):
        facturacion.emitir(fiscal, t, ids["admin"], "completa")
    with pytest.raises(DatoNoValido, match="destinatario"):
        facturacion.emitir(fiscal, t, ids["admin"], "completa", facturacion.Destinatario(" ", "B1", "x"))
    with pytest.raises(DatoNoValido, match="tipo completa, no simplificada"):
        facturacion.emitir(fiscal, t, ids["admin"], serie="F")
    f = facturacion.factura_completa(fiscal, facturacion.emitir(fiscal, t, ids["admin"], "completa", DEST))
    assert f["destinatario_nif"] == "B00000000"


def test_un_ticket_una_factura_vigente_y_rectificativa(fiscal, ids):
    conn = fiscal
    t = _producto(conn, ids)
    f1 = facturacion.emitir(conn, t, ids["admin"])
    with pytest.raises(DatoNoValido, match="ya tiene la factura T2027-00001"):
        facturacion.emitir(conn, t, ids["admin"], "completa", DEST)
    with pytest.raises(DatoNoValido, match="motivo"):
        facturacion.rectificar(conn, f1, "", ids["admin"], fecha=LUNES)
    r = facturacion.factura_completa(conn, facturacion.rectificar(conn, f1, "El cliente pide factura completa",
                                                                   ids["admin"], fecha=LUNES))
    assert r["codigo"] == "R2027-00001" and r["rectifica_id"] == f1
    assert r["total_cent"] == -1210 and r["base_cent"] == -1000 and r["cuota_cent"] == -210
    assert "T2027-00001" in r["motivo"] and r["lineas"][0]["cantidad"] == -1
    assert facturacion.factura_completa(conn, f1)["rectificada_por"] == "R2027-00001"
    with pytest.raises(DatoNoValido, match="ya está rectificada"):
        facturacion.rectificar(conn, f1, "Otra vez lo mismo", ids["admin"], fecha=LUNES)
    with pytest.raises(DatoNoValido, match="no se rectifica"):
        facturacion.rectificar(conn, r["id"], "Rectificar la rectificativa", ids["admin"], fecha=LUNES)
    with pytest.raises(DatoNoValido, match="anterior a la factura"):
        facturacion.rectificar(conn, facturacion.emitir(conn, _producto(conn, ids, "2027-01-12T10:00"),
                                                        ids["admin"]), "Fecha mal", ids["admin"], fecha=LUNES)
    # Rectificada la simplificada, el ticket se puede facturar de nuevo como completa.
    f2 = facturacion.factura_completa(conn, facturacion.emitir(conn, t, ids["admin"], "completa", DEST,
                                                                fecha="2027-01-12"))
    assert f2["codigo"] == "F2027-00001" and f2["total_cent"] == 1210


def test_factura_no_se_cambia_ni_se_borra(fiscal, ids):
    conn = fiscal
    f = facturacion.emitir(conn, _producto(conn, ids), ids["admin"])
    for sql in ("UPDATE factura SET total_cent = 1 WHERE id = ?", "DELETE FROM factura WHERE id = ?",
                "UPDATE linea_factura SET total_cent = 1 WHERE factura_id = ?",
                "DELETE FROM linea_factura WHERE factura_id = ?"):
        with pytest.raises(sqlite3.IntegrityError, match="rectifica"):
            conn.execute(sql, (f,))


def test_errores_de_entrada(fiscal, ids):
    with pytest.raises(NoEncontrado):
        facturacion.emitir(fiscal, 999, ids["admin"])
    with pytest.raises(DatoNoValido, match="Tipo de factura"):
        facturacion.emitir(fiscal, 1, ids["admin"], "proforma")
    with pytest.raises(NoEncontrado):
        facturacion.rectificar(fiscal, 999, "No existe esta", ids["admin"])
    with pytest.raises(DatoNoValido):
        facturacion.crear_serie(fiscal, "T1", "simplificada", "Mal")
    facturacion.crear_serie(fiscal, "b", "simplificada", "Segunda sede inventada")
    t = _producto(fiscal, ids)
    assert facturacion.factura_completa(fiscal, facturacion.emitir(fiscal, t, ids["admin"], serie="B"))[
        "codigo"] == "B2027-00001"


def test_libro_csv(fiscal, ids):
    conn = fiscal
    f1 = facturacion.emitir(conn, _producto(conn, ids), ids["admin"])
    facturacion.emitir(conn, _producto(conn, ids, "2027-01-12T10:00"), ids["admin"], "completa",
                       facturacion.Destinatario("=HIPERVINCULO(\"x\")", "B00000000", "Calle Ficticia 1"))
    facturacion.rectificar(conn, f1, "Error en el importe", ids["admin"], fecha="2027-01-12")
    facturacion.emitir(conn, _producto(conn, ids, "2027-02-01T10:00"), ids["admin"])  # fuera del periodo
    filas = list(csv.reader(io.StringIO(facturacion.libro_csv(conn, LUNES, "2027-01-31")), delimiter=";"))
    assert filas[0] == list(facturacion.COLUMNAS_LIBRO)
    assert [f[1] for f in filas[1:]] == ["T2027-00001", "F2027-00001", "R2027-00001"]
    assert filas[1][7:] == ["10,00", "21,00", "2,10", "0,00", "12,10"]
    assert filas[2][6].startswith("'=")  # no se cuela como fórmula en la hoja de cálculo
    assert filas[3][4] == "T2027-00001" and filas[3][11] == "-12,10"
    with pytest.raises(DatoNoValido):
        facturacion.libro_csv(conn, "2027-02-01", LUNES)
    with pytest.raises(DatoNoValido):
        facturacion.libro_csv(conn, "ayer", LUNES)


def test_verifactu_desactivado_y_sin_formato_inventado(fiscal, ids):
    conn = fiscal
    e = verifactu.estado(conn)
    assert e["activo"] is False and e["implementado"] is False and e["envio_aeat"] is False
    assert e["aviso"] == "No apto para clientes hasta la declaración responsable."
    with pytest.raises(verifactu.VerifactuNoDisponible):
        verifactu.activar(conn)
    # G3: huella y QR ya siguen los documentos de la AEAT (ver test_centros_verifactu.py); lo que falta sigue sin
    # formato inventado.
    for hueco in (verifactu.xml_registro, verifactu.firmar, verifactu.remitir):
        with pytest.raises(verifactu.VerifactuNoDisponible):
            hueco({})
    with pytest.raises(sqlite3.IntegrityError):  # la base tampoco deja activarlo a mano
        conn.execute("UPDATE facturacion_config SET verifactu_activo = 1")
    facturacion.emitir(conn, _producto(conn, ids), ids["admin"])
    assert conn.execute("SELECT COUNT(*) FROM registro_facturacion").fetchone()[0] == 0
    assert facturacion.factura_completa(conn, 1)["verifactu"]["activo"] is False


def test_dental_exento_por_perfil_en_la_factura():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "dental", hoy=date.fromisoformat(LUNES))
    facturacion.datos_emisor(conn, "B22222222", "Avenida Inventada 3")
    admin = conn.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()["id"]
    limpieza = conn.execute("SELECT id FROM servicio WHERE nombre = 'Limpieza dental'").fetchone()["id"]
    blanq = conn.execute("SELECT id FROM servicio WHERE nombre = 'Blanqueamiento'").fetchone()["id"]
    t = caja.cobrar(conn, f"{LUNES}T18:00", admin, [caja.Linea("servicio", limpieza, precio_unit_cent=5000),
                                                     caja.Linea("servicio", blanq, precio_unit_cent=12100)],
                    [caja.Pago("tarjeta", 17100)])
    f = facturacion.factura_completa(conn, facturacion.emitir(conn, t, admin))
    assert (f["exento_cent"], f["base_cent"], f["cuota_cent"]) == (5000, 10000, 2100)
    conn.close()
