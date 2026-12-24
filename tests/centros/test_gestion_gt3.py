"""GT3 (24/12/2026): qué me deben, qué debo y los libros (GE4, GE5, GE9 y GEP1; D-062, propuesta).

Se comprueba que lo pendiente es el total menos la retención menos lo cobrado y nunca baja de cero; que los cobros
siguen al presupuesto si la factura se rectifica, y lo que sobra sale como dinero por devolver; el límite del
efectivo; que corregir un gasto conserva sus pagos; que no se cobra ni se paga de más, tampoco por detrás; el aviso de
cobro; las columnas de la Orden HAC/773/2019 y que sus sumas cuadran; «Hoy»; y quién entra. Todo inventado.
"""

import csv
import io
import sqlite3
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import db, demo
from centros import gestion_cuentas as gc
from centros import gestion_factura as gf
from centros import gestion_gasto as gg
from centros import presupuestos as pr
from centros import presupuestos_firma as pf
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

HOY = date(2027, 1, 20)
AHORA = datetime(2027, 1, 20, 9, 0)
DIA = HOY.isoformat()
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def conn(con_gestion):
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "gestion", hoy=HOY)
    pr.guardar_datos(c, "Ejemplo Instalaciones", "00000000T", "Calle Inventada 1, Ciudad Demo", "600000100")
    c.execute("UPDATE cliente SET fiscal_nombre = 'Taller Inventado SL', fiscal_nif = 'B00000000',"
              " fiscal_direccion = 'Calle Ficticia 2'")
    yield c
    c.close()


def aceptado(c, precio=50000, momento=AHORA):
    pid = pr.crear(c, 1, {"titulo": "Cuadro eléctrico", "contrato": "empresa"}, 1, momento)
    pr.anadir_linea(c, pid, {"descripcion": "Cuadro", "cantidad_mil": 1000, "precio_cent": precio}, momento)
    vid = pr.presentar(c, pid, 1, momento)
    pf.aceptar(c, vid, 1, "Ana Inventada", medio="papel", fecha_papel=momento.date().isoformat(), momento=momento)
    return vid


def facturado(c, precio=50000, momento=AHORA, **k):
    vid = aceptado(c, precio, momento)
    return vid, gf.facturar(c, vid, 1, momento.date().isoformat(), momento=momento, **k)


def cobra(c, vid, importe, forma="transferencia", **k):
    return gc.cobrar(c, vid, 1, DIA, importe, forma, momento=AHORA, **k)


def gasto(c, base=10000, **k):
    datos = {"proveedor": "Almacén Inventado", "nif": "B00000000", "numero": "1", "fecha": "2027-01-10",
             "categoria": "material", "lineas": [{"tipo_bp": 2100, "base_cent": base}], **k}
    return gg.apuntar(c, 1, momento=AHORA, **datos)


def paga(c, gid, importe, forma="transferencia"):
    return gc.pagar(c, gid, 1, DIA, importe, forma, momento=AHORA)


# --- Me deben ------------------------------------------------------------------------------------------------------

def test_cobros_a_medias_con_retencion(conn):
    vid, _ = facturado(conn, retencion_bp=1500)  # 500 + 105 de IVA − 75 de retención
    assert gc.cuenta(conn, vid)["pendiente_cent"] == 53000
    uno = cobra(conn, vid, 20000)
    assert gc.por_cobrar(conn, HOY)[0]["pendiente_cent"] == 33000
    with pytest.raises(DatoNoValido, match="Quedan 330,00 €"):
        cobra(conn, vid, 33001)
    cobra(conn, vid, 33000)
    assert gc.por_cobrar(conn, HOY) == [] and gc.cuenta(conn, vid)["pendiente_cent"] == 0
    gc.anular_movimiento(conn, "cobros", uno, 1, "Era de otro cliente", AHORA)
    assert gc.cuenta(conn, vid)["pendiente_cent"] == 20000
    with pytest.raises(DatoNoValido, match="ya está anulado"):
        gc.anular_movimiento(conn, "cobros", uno, 1, "Otra vez", AHORA)


def test_al_rectificar_lo_cobrado_no_se_pierde(conn):
    vid, fid = facturado(conn)
    cobra(conn, vid, 60500)
    gf.rectificar(conn, fid, "La dirección estaba mal", 1, momento=AHORA)
    assert gc.por_cobrar(conn, HOY) == [] and gc.por_devolver(conn)[0]["por_devolver_cent"] == 60500
    gf.facturar(conn, vid, 1, DIA, retencion_bp=1500, momento=AHORA)  # ahora con retención: han pagado 75 € de más
    assert gc.cuenta(conn, vid) == {"a_cobrar_cent": 53000, "cobrado_cent": 60500, "pendiente_cent": 0,
                                    "por_devolver_cent": 7500}
    cobra(conn, vid, 7500, tipo="devolucion")
    assert gc.por_devolver(conn) == [] and gc.cuenta(conn, vid)["pendiente_cent"] == 0


def test_no_se_anula_un_cobro_que_ya_se_devolvio(conn):
    vid, fid = facturado(conn)
    uno = cobra(conn, vid, 60500)
    gf.rectificar(conn, fid, "Al final no se hizo", 1, momento=AHORA)
    dev = cobra(conn, vid, 60500, tipo="devolucion")
    with pytest.raises(DatoNoValido, match="devolución"):
        gc.anular_movimiento(conn, "cobros", uno, 1, "Por probar", AHORA)
    with pytest.raises(DatoNoValido, match="no se puede devolver más"):
        cobra(conn, vid, 1, tipo="devolucion")
    gc.anular_movimiento(conn, "cobros", dev, 1, "No llegó a salir", AHORA)
    assert gc.por_devolver(conn)[0]["por_devolver_cent"] == 60500


def test_sin_factura_no_hay_cobro(conn):
    with pytest.raises(DatoNoValido, match="no tiene factura"):
        cobra(conn, aceptado(conn), 100)


def test_el_efectivo_desde_mil_euros_no_vale_ni_en_parte(conn):
    vid, _ = facturado(conn, 82645)  # 1.000,00 € con IVA
    assert pr.version(conn, vid)["aceptado_total_cent"] == 100000
    with pytest.raises(DatoNoValido, match="efectivo"):
        cobra(conn, vid, 100, "efectivo")
    otro, _ = facturado(conn, 82644)  # 999,99 €
    cobra(conn, otro, 100, "efectivo")
    g = gasto(conn, 82645)
    with pytest.raises(DatoNoValido, match="efectivo"):
        paga(conn, g, 100, "efectivo")


def test_la_devolucion_en_efectivo_y_la_correccion_tienen_el_mismo_limite(conn):
    vid, fid = facturado(conn, 82645)  # 1.000,00 € con IVA
    cobra(conn, vid, 100000)
    gf.rectificar(conn, fid, "Al final no se hizo", 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="efectivo"):
        cobra(conn, vid, 100, "efectivo", tipo="devolucion")
    cobra(conn, vid, 100000, tipo="devolucion")
    g = gasto(conn)
    paga(conn, g, 5000, "efectivo")
    with pytest.raises(DatoNoValido, match="efectivo"):
        gasto(conn, 82645, corrige_id=g)
    gasto(conn, 82644, corrige_id=g)


def test_ni_anular_por_detras_ni_sustituir(conn):
    vid, fid = facturado(conn)
    uno = cobra(conn, vid, 60500)
    paga(conn, gasto(conn), 100)
    gf.rectificar(conn, fid, "Al final no se hizo", 1, momento=AHORA)
    cobra(conn, vid, 100, tipo="devolucion")
    fin = f"anulado_en = '{DIA}', anulado_por = 1, motivo = 'Porque sí'"
    for sql in (f"UPDATE gestion_cobro SET {fin} WHERE id = {uno}", f"UPDATE gestion_gasto SET {fin}",
                "INSERT OR REPLACE INTO gestion_factura SELECT factura_id, version_id, 0, 0, fecha_operacion,"
                " vencimiento, datos, 'otro', documento_sha256 FROM gestion_factura",
                "INSERT OR REPLACE INTO gestion_gasto SELECT * FROM gestion_gasto",
                "INSERT OR REPLACE INTO gestion_cobro SELECT * FROM gestion_cobro",
                "INSERT OR REPLACE INTO gestion_pago SELECT * FROM gestion_pago",
                "INSERT OR REPLACE INTO gestion_gasto_iva SELECT * FROM gestion_gasto_iva"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)


def test_vencidas_primero_y_el_aviso(conn):
    antes = datetime(2026, 11, 2, 9, 0)
    _, vieja = facturado(conn, momento=antes)  # vence el 02/12
    vid, nueva = facturado(conn)
    v = gc.por_cobrar(conn, HOY)
    assert [x["id"] for x in v] == [vieja, nueva] and v[0]["dias"] == 49 and v[0]["vencida"] and not v[1]["vencida"]
    cobra(conn, vid, 10000)
    a = gc.aviso(conn, vieja, HOY)
    assert a["texto"].startswith("Hola:")  # a una empresa no se le habla por su «nombre de pila»
    assert [x["estado"] for x in gc.facturas(conn, HOY)] == ["a_medias", "vencida"]
    assert "que venció el 02/12/2026" in a["texto"] and "605,00 €" in a["texto"] and "interés" not in a["texto"]
    b = gc.aviso(conn, nueva, HOY)["texto"]
    assert "vence el 19/02/2027" in b and "De los 605,00 € me han llegado 100,00 €. Quedan 505,00 €" in b
    cobra(conn, vid, 50500)
    with pytest.raises(DatoNoValido, match="nada pendiente"):
        gc.aviso(conn, nueva, HOY)


# --- Debo ----------------------------------------------------------------------------------------------------------

def test_pagos_a_medias_y_al_corregir_se_conservan(conn):
    g = gasto(conn)
    paga(conn, g, 5000)
    assert gc.por_pagar(conn, HOY)[0]["pendiente_cent"] == 7100
    dos = gasto(conn, 20000, corrige_id=g)
    assert gg.ver(conn, dos)["pendiente_cent"] == 24200 - 5000
    with pytest.raises(DatoNoValido, match="ya has pagado 50,00 €"):
        gasto(conn, 4000, corrige_id=dos)
    with pytest.raises(DatoNoValido, match="anúlalos antes"):
        gg.anular(conn, dos, 1, "Repetido", AHORA)
    with pytest.raises(DatoNoValido, match="Quedan 192,00 €"):
        paga(conn, dos, 19201)
    gc.anular_movimiento(conn, "pagos", 1, 1, "No salió", AHORA)
    gg.anular(conn, dos, 1, "Repetido", AHORA)
    assert gc.por_pagar(conn, HOY) == []


@pytest.mark.parametrize("cambio, error", [
    ({"importe_cent": 0}, "mayor que cero"), ({"forma": "oro"}, "cómo se ha pagado"),
    ({"fecha": "2027-01-21"}, "posterior"), ({"fecha": "x"}, "no es válida"), ({"fecha": "1999-01-01"}, "seis años"),
    ({"nota": "a\x00b"}, "no se puede guardar")])
def test_movimientos_que_no_valen(conn, cambio, error):
    vid, _ = facturado(conn)
    datos = {"fecha": DIA, "importe_cent": 100, "forma": "tarjeta", **cambio}
    with pytest.raises(DatoNoValido, match=error):
        gc.cobrar(conn, vid, 1, momento=AHORA, **datos)
    with pytest.raises(DatoNoValido, match=error):
        gc.pagar(conn, gasto(conn), 1, momento=AHORA, **datos)


def test_ni_de_mas_ni_cambios_por_la_base(conn):
    vid, _ = facturado(conn)
    cobra(conn, vid, 100)
    paga(conn, gasto(conn), 100)
    cola = f"'{DIA}', 9999999, 'tarjeta', NULL, 1, '{DIA}T09:00:00', NULL, NULL, NULL)"
    for sql in (f"INSERT INTO gestion_cobro VALUES (9, {vid}, 'cobro', {cola}",
                f"INSERT INTO gestion_cobro VALUES (9, {vid}, 'devolucion', {cola}",
                f"INSERT INTO gestion_pago VALUES (9, 'G2027-0001', {cola}", "UPDATE gestion_cobro SET importe_cent ="
                    " 1",
                "UPDATE gestion_pago SET importe_cent = 1", "DELETE FROM gestion_cobro", "DELETE FROM gestion_pago"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)


# --- Libros y Hoy --------------------------------------------------------------------------------------------------

def _lee(texto):
    return list(csv.DictReader(io.StringIO(texto), delimiter=";"))


def _cent(texto):
    return round(float(texto.replace(",", ".")) * 100) if texto else 0


def test_el_libro_de_ingresos(conn):
    vid, fid = facturado(conn, retencion_bp=1500)
    gf.rectificar(conn, fid, "La dirección estaba mal", 1, momento=AHORA)
    gf.facturar(conn, vid, 1, "2027-01-18", retencion_bp=1500, momento=AHORA)
    filas = _lee(gc.libro_ingresos(conn, "2027-01-01", "2027-03-31"))
    assert tuple(filas[0]) == gc.INGRESOS
    assert [(f["Número"], f["Base imponible"], f["Cuota de IVA"], f["Retención"], f["Total"], f["Rectifica"])
            for f in filas] == [("F2027-00001", "500,00", "105,00", "75,00", "605,00", ""),
                                ("F2027-00002", "500,00", "105,00", "75,00", "605,00", ""),
                                ("R2027-00001", "-500,00", "-105,00", "-75,00", "-605,00", "F2027-00001")]
    assert filas[1]["Fecha de la operación"] == "18/01/2027" and filas[0]["Fecha de la operación"] == ""
    assert filas[0]["NIF del cliente"] == "B00000000" and filas[0]["Concepto del modelo (la pone la gestoría)"] == ""


def test_el_libro_de_gastos_con_varios_iva_suma_lo_mismo(conn):
    gasto(conn, retencion_bp=1500, concepto="=1+1", lineas=[{"tipo_bp": 2100, "base_cent": 10001},
                                                            {"tipo_bp": 1000, "base_cent": 5555}])
    gg.anular(conn, gasto(conn, numero="2"), 1, "Repetido", AHORA)
    gasto(conn, numero=None, nif=None, proveedor="Bar Inventado", categoria="otros")
    filas = _lee(gc.libro_gastos(conn, "2027-01-01", "2027-03-31"))
    assert tuple(filas[0]) == gc.GASTOS
    assert [f["Recepción"] for f in filas] == ["G2027-0001", "G2027-0001", "G2027-0003"]
    assert [f["Tipo de IVA %"] for f in filas] == ["21,00", "10,00", "21,00"]
    r = gg.lista(conn, "2027-01-01", "2027-03-31")["totales"]
    for columna, clave in (("Base imponible", "base_cent"), ("Cuota de IVA", "cuota_cent"), ("Total", "total_cent"),
                           ("Retención", "retencion_cent")):
        assert sum(_cent(f[columna]) for f in filas) == r[clave]
    assert filas[0]["Descripción"] == "Material y piezas: =1+1" and filas[0]["Justificante"] == "no"
    assert all(f["Importe que es gasto en el IRPF (la pone la gestoría)"] == "" for f in filas)


def test_hoy(conn):
    facturado(conn, momento=datetime(2026, 11, 2, 9, 0))
    aceptado(conn)
    gasto(conn, vencimiento=(HOY + timedelta(days=7)).isoformat())
    gasto(conn, numero="2", vencimiento=(HOY + timedelta(days=8)).isoformat())
    h = gc.hoy(conn, HOY)
    assert len(h["por_facturar"]) == 1 and len(h["vencidas"]) == 1 and h["vencido_cent"] == 60500
    assert [x["recepcion"] for x in h["pagos_semana"]] == ["G2027-0001"] and h["sin_completar"] == 2


def test_por_la_api_y_quien_entra(conn, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("admin", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    vid, fid = facturado(conn)
    gid = gasto(conn)
    mov = {"fecha": DIA, "importe_cent": 100, "forma": "bizum"}
    r = http.post(f"/api/cobros-gestion/{vid}", headers=cab["admin"], json=mov)
    assert r.status_code == 201 and r.json()["pendiente_cent"] == 60400 and r.json()["movimientos"][0]["forma_texto"]
    r = http.post(f"/api/cobros-gestion/{r.json()['movimientos'][0]['id']}/anular", headers=cab["admin"],
                  json={"motivo": "Por probar"})
    assert r.json()["pendiente_cent"] == 60500
    assert http.post(f"/api/pagos-gestion/{gid}", headers=cab["admin"], json=mov).json()["pendiente_cent"] == 12000
    r = http.post("/api/pagos-gestion/1/anular", headers=cab["admin"], json={"motivo": "Por probar"})
    assert r.status_code == 200
    r = http.get("/api/libros-gestion/ingresos.csv?desde=2027-01-01&hasta=2027-03-31", headers=cab["admin"])
    assert r.status_code == 200 and r.text.startswith("\ufeffNúmero;") and "libro-ingresos" in r.headers[
        "content-disposition"]
    assert http.get("/api/libros-gestion/otro.csv?desde=2027-01-01&hasta=2027-03-31",
                    headers=cab["admin"]).status_code == 404
    assert http.get("/api/hoy", headers=cab["admin"]).json()["gestion"]["cobrar_cent"] == 60500
    assert http.get("/api/hoy", headers=cab["profesional"]).json()["gestion"] is None
    for ruta in (f"/api/facturas-gestion/{10**30}", f"/api/cobros-gestion/{10**30}", f"/api/gastos-gestion/{10**30}"):
        assert http.get(ruta, headers=cab["admin"]).status_code == 400  # no cabe en la base: no es un fallo
    for ruta in ("/api/cuentas-gestion", f"/api/cobros-gestion/{vid}", f"/api/pagos-gestion/{gid}",
                 f"/api/facturas-gestion/{fid}/aviso",
                 "/api/libros-gestion/gastos.csv?desde=2027-01-01&hasta=2027-03-31"):
        assert http.get(ruta, headers=cab["profesional"]).status_code == 403
        assert http.get(ruta, headers=cab["admin"]).status_code == 200
