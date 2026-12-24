"""GT1 (24/12/2026): del presupuesto aceptado a la factura, sin volver a teclear (GE1, GE6, GE7 y GE10; D-062,
propuesta).

Se comprueba que la factura lleva base, tipo y cuota de cada IVA y suma, al céntimo, lo aceptado; que la leen igual el
libro, el resumen de impuestos y el registro de VERI*FACTU; que no se factura dos veces y la rectificativa la deja
libre; que sin NIF o domicilio no sale; quién retiene; los plazos de cobro; lo que se para (inversión del sujeto
pasivo); que lo guardado no cambia; y que el perfil de presupuestos sigue sin poder facturar. Todo inventado.
"""

import csv
import io
import shutil
import sqlite3
import subprocess
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import db, demo, facturacion, gastos, perfiles, verifactu
from centros import gestion_factura as gf
from centros import presupuestos as pr
from centros import presupuestos_firma as pf
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

HOY = date(2027, 1, 20)
AHORA = datetime(2027, 1, 20, 9, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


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


LINEAS = [{"descripcion": "Cuadro", "cantidad_mil": 1500, "precio_cent": 3333, "descuento_bp": 1000},
          {"descripcion": "Azulejos", "cantidad_mil": 1000, "precio_cent": 10001, "iva_bp": 1000},
          {"descripcion": "Enchufe", "cantidad_mil": 1000, "precio_cent": 5555, "opcional": True},
          {"descripcion": "No lo quiso", "cantidad_mil": 1000, "precio_cent": 99900, "opcional": True}]


def aceptado(c, cliente=1, contrato="local", lineas=LINEAS, opcionales=(3,), **datos):
    pid = pr.crear(c, cliente, {"titulo": "Reforma del aseo", "contrato": contrato, "descuento_bp": 500, **datos}, 1,
                   AHORA)
    for ln in lineas:
        pr.anadir_linea(c, pid, ln, AHORA)
    vid = pr.presentar(c, pid, 1, AHORA)
    pf.aceptar(c, vid, 1, "Ana Inventada", medio="papel", fecha_papel=HOY.isoformat(), opcionales=list(opcionales),
               momento=AHORA)
    return vid


def factura(c, vid, **k):
    return gf.facturar(c, vid, 1, k.pop("operacion", HOY.isoformat()), momento=AHORA, **k)


def fila(c, fid):
    return c.execute("SELECT * FROM factura WHERE id = ?", (fid,)).fetchone()


# --- Lo facturado es lo aceptado -----------------------------------------------------------------------------------

def test_la_factura_lleva_cada_iva_por_separado_y_suma_lo_aceptado(conn):
    vid = aceptado(conn)
    fid = factura(conn, vid)
    f = fila(conn, fid)
    # A mano: 1,5 × 33,33 = 50,00 (49,995) − 10 % = 45,00; más 55,55 = 100,55; − 5 % (5,03) = 95,52; IVA 21 % = 20,06.
    # 100,01 − 5 % (5,00) = 95,01; IVA 10 % = 9,50.
    assert facturacion.tipos_iva(conn, f) == [(2100, 9552, 2006), (1000, 9501, 950)]
    assert (f["base_cent"], f["cuota_cent"], f["exento_cent"], f["total_cent"]) == (19053, 2956, 0, 22009)
    assert f["total_cent"] == pr.version(conn, vid)["aceptado_total_cent"]
    assert f["tipo"] == "completa" and f["codigo"] == "F2027-00001" and f["destinatario_nif"] == "00000000T"
    lineas = conn.execute("SELECT SUM(total_cent) FROM linea_factura WHERE factura_id = ?", (fid,)).fetchone()[0]
    assert lineas == f["base_cent"]
    doc = gf.ver(conn, fid)
    assert doc["integro"] and "No lo quiso" not in doc["documento"] and "Enchufe" in doc["documento"]
    assert "Base al 21 %: 95,52 € · IVA 20,06 €" in doc["documento"]
    assert "Base al 10 %: 95,01 € · IVA 9,50 €" in doc["documento"]


def test_con_un_solo_iva_se_guarda_como_las_demas(conn):
    fid = factura(conn, aceptado(conn, lineas=LINEAS[:1], opcionales=()))
    f = fila(conn, fid)
    assert f["tipo_iva_bp"] == 2100 and facturacion.tipos_iva(conn, f) == [(2100, f["base_cent"], f["cuota_cent"])]
    assert not conn.execute("SELECT 1 FROM factura_iva").fetchone() and gf.verificar(conn, fid)


def test_el_libro_el_resumen_y_verifactu_leen_lo_mismo(conn):
    f = fila(conn, factura(conn, aceptado(conn)))
    filas = list(csv.DictReader(io.StringIO(facturacion.libro_csv(conn, "2027-01-01", "2027-03-31")), delimiter=";"))
    assert [(x["Número"], x["Base imponible"], x["Tipo IVA %"], x["Cuota IVA"], x["Total"]) for x in filas] == [
        ("F2027-00001", "95,52", "21,00", "20,06", "115,58"), ("F2027-00001", "95,01", "10,00", "9,50", "104,51")]
    v = gastos._ventas(conn, "2027-01-01", "2027-03-31")
    assert {(x["tipo_iva_bp"], x["base_cent"], x["cuota_cent"]) for x in v["por_tipo"]} == {
        (2100, 9552, 2006), (1000, 9501, 950)}
    d = verifactu._desglose(f, facturacion.tipos_iva(conn, f))
    assert [(x["TipoImpositivo"], x["BaseImponibleOimporteNoSujeto"], x["CuotaRepercutida"]) for x in d] == [
        ("21.00", "95.52", "20.06"), ("10.00", "95.01", "9.50")]
    assert facturacion.factura_completa(conn, f["id"])["tipos_iva"][1] == {"tipo_bp": 1000, "base_cent": 9501,
                                                                          "cuota_cent": 950}


def test_el_registro_de_verifactu_lleva_los_dos_tipos_y_el_dia_del_trabajo(conn):
    fid = factura(conn, aceptado(conn), operacion="2027-01-18")
    verifactu.datos_sistema(conn, "Productor Inventado", "B00000000", "VC")
    r = verifactu.bloque_alta(conn, fid, {"PrimerRegistro": "S"}, "2027-01-20T09:00:00+01:00")
    assert len(r["Desglose"]) == 2 and r["FechaOperacion"] == "18-01-2027"


# --- Una vez, y corregir -------------------------------------------------------------------------------------------

def test_no_se_factura_dos_veces_y_la_rectificativa_lo_deja_libre(conn):
    vid = aceptado(conn)
    fid = factura(conn, vid)
    with pytest.raises(DatoNoValido, match="ya está facturado"):
        factura(conn, vid)
    with pytest.raises(DatoNoValido, match="rectifica antes"):
        pf.anular(conn, vid, 1, "acuerdo", momento=AHORA)
    rid = facturacion.rectificar(conn, fid, "La dirección estaba mal", 1, fecha=HOY.isoformat())  # por la puerta común
    f, r = fila(conn, fid), fila(conn, rid)
    assert r["codigo"] == "R2027-00001" and r["rectifica_id"] == fid
    assert facturacion.tipos_iva(conn, r) == [(2100, -9552, -2006), (1000, -9501, -950)]
    assert r["total_cent"] == -f["total_cent"] and gf.verificar(conn, rid) and gf.verificar(conn, fid)
    assert "Rectifica la factura F2027-00001 del 20/01/2027: La dirección estaba mal" in gf.ver(conn, rid)["documento"]
    assert "TOTAL: -220,09 €" in gf.ver(conn, rid)["documento"]
    assert not [x for x in gastos._ventas(conn, "2027-01-01", "2027-03-31")["por_tipo"] if x["base_cent"]]
    assert any(x["version_id"] == vid for x in gf.por_facturar(conn))
    assert fila(conn, factura(conn, vid))["codigo"] == "F2027-00002"
    for otra in (fid, rid):
        with pytest.raises(DatoNoValido, match="rectifica"):
            gf.rectificar(conn, otra, "Otra vez, por probar", 1, momento=AHORA)


def test_rectificada_se_puede_anular_el_presupuesto_y_ya_no_se_factura(conn):
    vid = aceptado(conn)
    gf.rectificar(conn, factura(conn, vid), "Al final no se hace", 1, momento=AHORA)
    pf.anular(conn, vid, 1, "acuerdo", momento=AHORA)
    with pytest.raises(DatoNoValido, match="sin anular"):
        factura(conn, vid)


def test_lo_guardado_no_cambia_ni_por_la_base(conn):
    vid = aceptado(conn)
    fid = factura(conn, vid)
    for sql in ("UPDATE factura_iva SET cuota_cent = 0", "DELETE FROM factura_iva", "UPDATE gestion_factura SET datos"
        " = ''",
                "DELETE FROM gestion_factura", f"INSERT INTO factura_iva VALUES ({fid}, 400, 100, 4)",
                f"INSERT INTO pres_anulacion VALUES ({vid}, 'acuerdo', '2027-01-20', NULL, '2027-01-20T10:00:00', 1)",
                f"INSERT INTO gestion_factura SELECT 999, version_id, 0, 0, fecha_operacion, NULL, datos, documento,"
                f" documento_sha256 FROM gestion_factura WHERE factura_id = {fid}"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)


def test_solo_lo_aceptado(conn):
    pid = pr.crear(conn, 1, {"titulo": "Otro", "contrato": "local"}, 1, AHORA)
    pr.anadir_linea(conn, pid, LINEAS[0], AHORA)
    with pytest.raises(DatoNoValido, match="Solo se factura un presupuesto aceptado"):
        factura(conn, pr.presentar(conn, pid, 1, AHORA))


# --- Lo que falta y lo que se para ---------------------------------------------------------------------------------

def test_sin_nif_o_domicilio_no_sale_y_no_gasta_numero(conn):
    vid = aceptado(conn)
    conn.execute("UPDATE cliente SET fiscal_nif = NULL, fiscal_direccion = NULL WHERE id = 1")
    assert "Falta el NIF y la dirección del cliente" in gf.propuesta(conn, vid, HOY)["falta"][0]
    with pytest.raises(DatoNoValido, match="6.1"):
        factura(conn, vid)
    assert not conn.execute("SELECT 1 FROM factura").fetchone()


@pytest.mark.parametrize("motivo, error", [
    ("Inversión del sujeto pasivo, art. 84.Uno.2.º f", "asesor fiscal"), ("Operación no sujeta, art. 7", "asesor"
        " fiscal"),
    ("Porque me lo ha dicho", "no dice el artículo"), ("Cliente francés, art. 69 de la Ley 37/1992", "solo admite las"),
    ("Artículo 7 de la Ley del IVA", "solo admite las"), ("art. 200", "solo admite las")])
def test_sin_iva_solo_exento_con_su_articulo(conn, motivo, error):
    vid = aceptado(conn, lineas=[{**LINEAS[0], "iva_bp": 0}], opcionales=(), sin_iva_motivo=motivo)
    with pytest.raises(DatoNoValido, match=error):
        factura(conn, vid)


def test_exento_y_con_iva_en_la_misma_factura(conn):
    motivo = "Ley 37/1992, art. 20.Uno.9.º"
    fid = factura(conn, aceptado(conn, lineas=[{**LINEAS[0], "iva_bp": 0}, LINEAS[1]], opcionales=(),
                                 sin_iva_motivo=motivo))
    f = fila(conn, fid)
    assert f["exento_cent"] == 4275 and f["tipo_iva_bp"] == 1000 and f["base_cent"] == 9501
    assert f"Exento de IVA: {motivo}" in gf.ver(conn, fid)["documento"] and gf.verificar(conn, fid)


# --- Retención y plazos --------------------------------------------------------------------------------------------

def test_la_retencion_no_cambia_el_total_y_un_particular_no_retiene(conn):
    vid = aceptado(conn, retencion_bp=1500)
    p = gf.propuesta(conn, vid, HOY)
    assert p["retencion_bp"] == 0 and "un particular no retiene" in p["retencion_no"]
    with pytest.raises(DatoNoValido, match="76.1"):
        factura(conn, vid, retencion_bp=1500)
    fid = factura(conn, aceptado(conn, cliente=2, contrato="empresa"), retencion_bp=100)  # en módulos: art. 95.6
    doc = gf.ver(conn, fid)
    assert doc["total_cent"] == 22009 and doc["retencion_cent"] == 191
    assert "Retención de IRPF del 1 %: -1,91 €. A pagar: 218,18 €" in doc["documento"]
    with pytest.raises(DatoNoValido, match="15, del 7 o del 1"):
        factura(conn, vid, retencion_bp=200)


def test_una_comunidad_de_propietarios_retiene_aunque_sea_consumidora():
    assert gf.puede_retener("local", "H00000000") and gf.puede_retener("empresa", "00000000T")
    assert not gf.puede_retener("local", "00000000T") and not gf.puede_retener("local", "X0000000T")
    assert not gf.puede_retener("local", None)


def test_vencimiento_entre_empresas(conn):
    vid = aceptado(conn, cliente=2, contrato="empresa")
    with pytest.raises(DatoNoValido, match="60 días"):
        factura(conn, vid, vencimiento="2027-03-22")  # el 61.º día desde el 20/01
    with pytest.raises(DatoNoValido, match="anterior a la factura"):
        factura(conn, vid, vencimiento="2027-01-19")
    with pytest.raises(DatoNoValido, match="no puede terminar después de hoy"):
        factura(conn, vid, operacion="2027-01-21")
    with pytest.raises(DatoNoValido, match="seis años"):
        factura(conn, vid, operacion="1900-01-01")
    with pytest.raises(DatoNoValido, match="no es una fecha válida"):
        factura(conn, vid, operacion="ayer")
    assert gf.ver(conn, factura(conn, vid))["vencimiento"] == "2027-02-19"


def test_aviso_de_factura_tarde():
    assert gf.aviso_plazo(True, "2027-12-05", "2028-01-15") is None
    assert "antes del día 16" in gf.aviso_plazo(True, "2027-12-05", "2028-01-16")
    assert gf.aviso_plazo(False, "2027-01-20", "2027-01-20") is None
    assert "particular" in gf.aviso_plazo(False, "2027-01-19", "2027-01-20")


# --- PDF, API y el perfil que no factura ---------------------------------------------------------------------------

def test_el_pdf_dice_lo_mismo(conn, tmp_path):
    if not shutil.which("pdftotext"):
        pytest.skip("sin pdftotext en este ordenador")
    fid = factura(conn, aceptado(conn, cliente=2, contrato="empresa"), retencion_bp=1500)
    rid = gf.rectificar(conn, fid, "La dirección estaba mal", 1, momento=AHORA)
    for x, esperado in ((fid, ("F2027-00001", "Trabajo terminado el 20/01/2027", "Vence el 19/02/2027", "95,52",
                               "20,06", "95,01", "9,50", "220,09", "Taller Inventado SL", "VERI*FACTU")),
                        (rid, ("Factura rectificativa", "R2027-00001", "Rectifica la factura F2027-00001", "-220,09"))):
        nombre, datos = gf.hacer_pdf(conn, x)
        (tmp_path / nombre).write_bytes(datos)
        r = subprocess.run(["pdftotext", "-layout", str(tmp_path / nombre), "-"], capture_output=True, check=True)
        texto = r.stdout.decode("utf-8")
        assert not r.stderr and all(e in texto for e in esperado), texto
        assert "Válido hasta" not in texto and "prevista" not in texto


def _entra(conn, nombre):
    c = TestClient(app_mod.crear_app(conn), base_url="http://127.0.0.1")
    fila_p = conn.execute("SELECT id FROM persona WHERE nombre = ?", (nombre,)).fetchone()
    r = c.post("/api/sesion", json={"persona_id": fila_p[0], "pin": PINES[nombre]})
    assert r.status_code == 200, r.text
    c.headers["Authorization"] = "Bearer " + r.json()["token"]
    return c


def test_por_la_api_de_principio_a_fin(conn, monkeypatch):
    titular, colaborador = (next(p["nombre"] for p in demo.EQUIPO_DEMO if p["rol"] == rol)
                            for rol in ("admin", "profesional"))
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
    vid = aceptado(conn)
    c = _entra(conn, titular)
    assert c.get(f"/api/facturas-gestion/propuesta/{vid}").json()["totales"]["total_cent"] == 22009
    r = c.post("/api/facturas-gestion", json={"version_id": vid, "fecha_operacion": "2027-01-20"})
    assert r.status_code == 201 and r.json()["codigo"] == "F2027-00001"
    fid = r.json()["id"]
    assert c.get(f"/api/facturas-gestion/{fid}/pdf").content.startswith(b"%PDF")
    r = c.post(f"/api/facturas-gestion/{fid}/rectificar", json={"motivo": "La dirección estaba mal"})
    assert r.status_code == 201 and r.json()["total_cent"] == -22009
    lista = c.get("/api/facturas-gestion").json()
    assert [x["codigo"] for x in lista["facturas"]] == ["R2027-00001", "F2027-00001"]
    r = c.get("/api/facturas")
    assert r.status_code == 403 and "presupuesto aceptado" in r.text  # la facturación de caja sigue cerrada
    c = _entra(conn, colaborador)
    for metodo, ruta in (("GET", "/api/facturas-gestion"), ("GET", f"/api/facturas-gestion/{fid}"),
                         ("POST", f"/api/facturas-gestion/{fid}/rectificar")):
        assert c.request(metodo, ruta, json={"motivo": "Por probar"} if metodo == "POST" else None).status_code == 403


def test_el_perfil_de_presupuestos_sigue_sin_facturar():
    assert "gestion" not in perfiles.cargar("autonomo").modulos
    assert "gestion" not in perfiles.sectores() and "gestion" not in perfiles.en_preparacion()


def test_un_perfil_de_gestion_sin_presupuestos_no_vale(con_gestion):
    p = perfiles.cargar("gestion").model_dump()
    p["modulos"].remove("presupuestos")
    with pytest.raises(ValueError, match="necesita el módulo de presupuestos"):
        perfiles.Perfil.model_validate(p)
