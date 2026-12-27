"""E2 (25/12/2026): facturas que se repiten, preparadas por el programa y aprobadas por una persona (GE2), y la
retención del 1 % en Presupuestos (GE10). D-062, propuesta.

Se comprueba que sin aprobar no hay factura; que cada periodo se factura una vez, por lo aceptado y con sus días,
también por la base; los meses de 28 a 31 días; al empezar y al acabar; saltar, terminar y rectificar; que un
presupuesto normal no pasa a cuotas ni al revés; que los presupuestos de antes se escriben igual; cobros, libros, PDF y
API. Todo inventado.
"""

import csv
import io
import shutil
import sqlite3
import subprocess
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import db, demo
from centros import gestion_cuentas as gc
from centros import gestion_cuotas as cu
from centros import gestion_factura as gf
from centros import presupuestos as pr
from centros import presupuestos_firma as pf
from centros.errores import DatoNoValido, NoEncontrado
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


def aceptado(c, cada="mes", contrato="empresa", **datos):
    pid = pr.crear(c, 1, {"titulo": "Mantenimiento", "contrato": contrato, "cada": cada,
                          "condiciones": "Un año. Se deja avisando con un mes.", **datos}, 1, AHORA)
    pr.anadir_linea(c, pid, {"descripcion": "Revisión", "cantidad_mil": 1000, "precio_cent": 10000}, AHORA)
    vid = pr.presentar(c, pid, 1, AHORA)
    pf.aceptar(c, vid, 1, "Ana Inventada", medio="papel", fecha_papel=DIA, momento=AHORA)
    return vid


def en_marcha(c, desde="2027-01-01", **k):
    vid = aceptado(c, k.pop("cada", "mes"))
    cu.empezar(c, vid, 1, desde, momento=AHORA, **k)
    return vid


def periodos(c, vid, hoy):
    return [x["periodo"] for x in cu.situacion(c, vid, hoy)["preparadas"]]


def a_las_nueve(dia):
    return datetime.fromisoformat(f"{dia}T09:00")


# --- Prepara el programa, aprueba una persona ----------------------------------------------------------------------

def test_sin_aprobar_no_hay_factura_y_cada_mes_se_factura_una_vez(conn):
    vid = en_marcha(conn)
    abril = date(2027, 4, 1)
    assert periodos(conn, vid, abril) == ["2027-01-01", "2027-02-01", "2027-03-01", "2027-04-01"]
    assert not conn.execute("SELECT 1 FROM factura").fetchone()
    momento = a_las_nueve("2027-04-01")
    fids = cu.facturar(conn, [(vid, "2027-01-01"), (vid, "2027-02-01")], 1, momento)
    assert periodos(conn, vid, abril) == ["2027-03-01", "2027-04-01"]
    f = gf.ver(conn, fids[1])
    assert f["integro"] and f["total_cent"] == 12100 and f["clase"] == "cuota" and f["fecha"] == "2027-04-01"
    assert "Servicio del 01/02/2027 al 28/02/2027" in f["documento"] and "Trabajo terminado" not in f["documento"]
    assert f["vencimiento"] == "2027-04-01"  # vencía antes de hacerla: hoy
    with pytest.raises(DatoNoValido, match="ya está hecha"):
        cu.facturar(conn, [(vid, "2027-03-01"), (vid, "2027-02-01")], 1, momento)
    assert periodos(conn, vid, abril) == ["2027-03-01", "2027-04-01"]  # todas o ninguna
    with pytest.raises(DatoNoValido, match="todavía no toca"):
        cu.facturar(conn, [(vid, "2027-05-01")], 1, momento)
    with pytest.raises(DatoNoValido, match="al menos una"):
        cu.facturar(conn, [], 1, momento)


def test_el_dia_31_no_se_pierde_en_febrero(conn):
    vid = en_marcha(conn, "2027-01-31")
    s = [(x["periodo"], x["hasta"]) for x in cu.situacion(conn, vid, date(2027, 5, 31))["preparadas"]]
    assert s == [("2027-01-31", "2027-02-27"), ("2027-02-28", "2027-03-30"), ("2027-03-31", "2027-04-29"),
                 ("2027-04-30", "2027-05-30"), ("2027-05-31", "2027-06-29")]


@pytest.mark.parametrize("cada, siguiente", [("mes", "2027-02-01"), ("trimestre", "2027-04-01"),
                                             ("semestre", "2027-07-01"), ("anio", "2028-01-01")])
def test_cada_cuanto(conn, cada, siguiente):
    vid = en_marcha(conn, cada=cada)
    s = cu.situacion(conn, vid, HOY)
    assert [x["periodo"] for x in s["preparadas"]] == ["2027-01-01"] and s["siguiente"] == siguiente


def test_al_acabar_el_periodo(conn):
    vid = en_marcha(conn, cobra="despues", plazo_dias=30, retencion_bp=1500)
    assert periodos(conn, vid, date(2027, 1, 30)) == [] and periodos(conn, vid, date(2027, 1, 31)) == ["2027-01-01"]
    fid = cu.facturar(conn, [(vid, "2027-01-01")], 1, a_las_nueve("2027-02-01"))[0]
    f = gf.ver(conn, fid)
    assert f["vencimiento"] == "2027-03-02" and f["retencion_cent"] == 1500
    assert gf.de_factura_id(conn, fid)["fecha_operacion"] == "2027-01-31"


# --- Saltar, terminar, rectificar ----------------------------------------------------------------------------------

def test_saltar_un_periodo(conn):
    vid = en_marcha(conn)
    with pytest.raises(DatoNoValido, match="por qué"):
        cu.saltar(conn, vid, "2027-01-01", 1, " ", AHORA)
    cu.saltar(conn, vid, "2027-01-01", 1, "Cerrado por obras", AHORA)
    assert periodos(conn, vid, date(2027, 2, 1)) == ["2027-02-01"]
    for hacer in (lambda: cu.saltar(conn, vid, "2027-01-01", 1, "Otra vez", AHORA),
                  lambda: cu.facturar(conn, [(vid, "2027-01-01")], 1, AHORA)):
        with pytest.raises(DatoNoValido, match="se saltó"):
            hacer()


def test_terminar(conn):
    vid = en_marcha(conn)
    cu.facturar(conn, [(vid, "2027-02-01")], 1, a_las_nueve("2027-02-01"))
    with pytest.raises(DatoNoValido, match="rectifica antes"):
        cu.terminar(conn, vid, 1, "2027-01-31", "Cierra", a_las_nueve("2027-02-02"))
    with pytest.raises(DatoNoValido, match="tiene cuotas en marcha"):
        pf.anular(conn, vid, 1, "acuerdo", momento=a_las_nueve("2027-02-02"))
    cu.terminar(conn, vid, 1, "2027-03-15", "Cierra el local", a_las_nueve("2027-02-02"))
    assert periodos(conn, vid, date(2027, 12, 1)) == ["2027-01-01", "2027-03-01"]
    assert cu.situacion(conn, vid, date(2027, 12, 1))["siguiente"] is None
    with pytest.raises(DatoNoValido, match="ya termina"):
        cu.terminar(conn, vid, 1, "2027-04-15", "Otra vez", a_las_nueve("2027-02-02"))


def test_rectificada_vuelve_a_salir_preparada(conn):
    vid = en_marcha(conn)
    fid = cu.facturar(conn, [(vid, "2027-01-01")], 1, AHORA)[0]
    rid = gf.rectificar(conn, fid, "La dirección estaba mal", 1, momento=AHORA)
    assert gf.verificar(conn, rid) and "Servicio del 01/01/2027 al 31/01/2027" in gf.ver(conn, rid)["documento"]
    assert periodos(conn, vid, HOY) == ["2027-01-01"]
    assert gf.verificar(conn, cu.facturar(conn, [(vid, "2027-01-01")], 1, AHORA)[0])


def test_terminar_y_saltar_por_error_se_pueden_deshacer(conn):
    vid = en_marcha(conn)
    cu.saltar(conn, vid, "2027-01-01", 1, "Por error", AHORA)
    cu.recuperar(conn, vid, "2027-01-01", 1, AHORA)
    assert periodos(conn, vid, HOY) == ["2027-01-01"]
    with pytest.raises(DatoNoValido, match="no está saltada"):
        cu.recuperar(conn, vid, "2027-01-01", 1, AHORA)
    cu.saltar(conn, vid, "2027-01-01", 1, "Ahora sí", AHORA)  # y se puede volver a saltar
    cu.terminar(conn, vid, 1, "2027-01-31", "Por error", AHORA)
    cu.reanudar(conn, vid)
    assert periodos(conn, vid, date(2027, 2, 1)) == ["2027-02-01"]
    with pytest.raises(DatoNoValido, match="no tiene último día"):
        cu.reanudar(conn, vid)


# --- Lo que encontró la revisión de otro agente --------------------------------------------------------------------

def test_un_anulado_no_atasca_a_los_demas(conn):
    vid, otro = en_marcha(conn), en_marcha(conn)
    cu.terminar(conn, vid, 1, "2027-12-31", "Se cambia de local", AHORA)
    pf.anular(conn, vid, 1, "acuerdo", momento=AHORA)
    x = cu.lista(conn, HOY)
    assert [y["version_id"] for y in x["preparadas"]] == [otro] and [y["version_id"] for y in x["cuotas"]] == [otro]
    with pytest.raises(DatoNoValido, match="anulado"):
        cu.reanudar(conn, vid)


def test_cada_cobro_es_de_su_mes_aunque_se_rectifique(conn):
    vid = en_marcha(conn)
    febrero = a_las_nueve("2027-02-01")
    uno, dos = cu.facturar(conn, [(vid, "2027-01-01"), (vid, "2027-02-01")], 1, febrero)
    cobra = {"persona_id": 1, "fecha": "2027-02-01", "forma": "transferencia", "momento": febrero}
    with pytest.raises(DatoNoValido, match="quedan 121,00 €: apunta el resto"):
        gc.cobrar(conn, vid, importe_cent=15000, factura_id=uno, **cobra)
    gc.cobrar(conn, vid, importe_cent=12100, factura_id=uno, **cobra)
    gf.rectificar(conn, uno, "La dirección estaba mal", 1, momento=febrero)
    tres = cu.facturar(conn, [(vid, "2027-01-01")], 1, febrero)[0]
    assert [x["id"] for x in gc.por_cobrar(conn, febrero.date())] == [dos]
    gc.cobrar(conn, vid, importe_cent=12100, factura_id=dos, **cobra)
    gc.cobrar(conn, vid, importe_cent=12100, factura_id=tres, tipo="devolucion", **cobra)  # el banco devuelve enero
    assert [x["id"] for x in gc.por_cobrar(conn, febrero.date())] == [tres]


def test_devuelta_y_rehecha_se_puede_volver_a_cobrar(conn):
    vid = en_marcha(conn)
    febrero = a_las_nueve("2027-02-01")
    uno, dos = cu.facturar(conn, [(vid, "2027-01-01"), (vid, "2027-02-01")], 1, febrero)
    cobra = {"persona_id": 1, "fecha": "2027-02-01", "importe_cent": 12100, "forma": "transferencia",
             "momento": febrero}
    for fid in (uno, dos):
        gc.cobrar(conn, vid, factura_id=fid, **cobra)
    gf.rectificar(conn, uno, "La dirección estaba mal", 1, momento=febrero)
    gc.cobrar(conn, vid, tipo="devolucion", **cobra)  # como lo manda la pantalla, sin factura
    tres = cu.facturar(conn, [(vid, "2027-01-01")], 1, febrero)[0]
    assert [x["id"] for x in gc.por_cobrar(conn, febrero.date())] == [tres]
    gc.cobrar(conn, vid, factura_id=tres, **cobra)
    assert gc.por_cobrar(conn, febrero.date()) == [] and gc.por_devolver(conn) == []


def test_varias_cuotas_de_golpe_en_efectivo_pasan_del_limite(conn):
    vid = en_marcha(conn)
    abril = a_las_nueve("2028-01-01")
    cu.facturar(conn, [(vid, x) for x in periodos(conn, vid, abril.date())], 1, abril)
    with pytest.raises(DatoNoValido, match="efectivo"):
        gc.cobrar(conn, vid, 1, "2028-01-01", 121000, "efectivo", momento=abril)


# --- Lo que no vale ------------------------------------------------------------------------------------------------

def test_uno_normal_no_pasa_a_cuotas_ni_al_reves(conn):
    normal, repite = aceptado(conn, cada=None), aceptado(conn)
    with pytest.raises(DatoNoValido, match="cada cuánto"):
        cu.empezar(conn, normal, 1, DIA, momento=AHORA)
    with pytest.raises(DatoNoValido, match="se cobra cada mes"):
        gf.facturar(conn, repite, 1, DIA, momento=AHORA)
    assert [x["version_id"] for x in gf.por_facturar(conn)] == [normal]
    assert [x["version_id"] for x in cu.por_empezar(conn)] == [repite]
    with pytest.raises(NoEncontrado):
        cu.terminar(conn, normal, 1, DIA, "Por probar", AHORA)
    cu.empezar(conn, repite, 1, DIA, momento=AHORA)
    with pytest.raises(DatoNoValido, match="Solo se pone en marcha"):
        cu.empezar(conn, repite, 1, DIA, momento=AHORA)


@pytest.mark.parametrize("cambio, error", [
    ({"desde": "ayer"}, "no es una fecha"), ({"desde": "2026-12-19"}, "más de un mes antes"),
    ({"cobra": "luego"}, "al empezar"), ({"plazo_dias": 61}, "0 a 60"),
    ({"plazo_dias": True}, "0 a 60"), ({"retencion_bp": 200}, "no vale")])
def test_ponerla_en_marcha_con_datos_malos(conn, cambio, error):
    vid = aceptado(conn)
    with pytest.raises(DatoNoValido, match=error):
        cu.empezar(conn, vid, 1, **{"desde": DIA, "momento": AHORA, **cambio})


def test_un_particular_no_retiene(conn):
    vid = aceptado(conn, contrato="local")
    conn.execute("UPDATE cliente SET fiscal_nif = '00000000T' WHERE id = 1")
    with pytest.raises(DatoNoValido, match="76.1"):
        cu.empezar(conn, vid, 1, DIA, retencion_bp=1500, momento=AHORA)


def test_sin_nif_no_sale_ninguna(conn):
    uno, dos = en_marcha(conn), en_marcha(conn)
    conn.execute("UPDATE cliente SET fiscal_nif = NULL WHERE id = 1")
    with pytest.raises(DatoNoValido, match="Falta el NIF"):
        cu.facturar(conn, [(uno, "2027-01-01"), (dos, "2027-01-01")], 1, AHORA)
    assert not conn.execute("SELECT 1 FROM factura").fetchone()


def test_lo_que_se_repite_dice_cuanto_dura(conn):
    pid = pr.crear(conn, 1, {"titulo": "Mantenimiento", "contrato": "empresa", "cada": "mes", "condiciones": None}, 1,
                   AHORA)
    pr.anadir_linea(conn, pid, {"descripcion": "Revisión", "cantidad_mil": 1000, "precio_cent": 10000}, AHORA)
    with pytest.raises(DatoNoValido, match="cuánto dura y cómo se deja"):
        pr.presentar(conn, pid, 1, AHORA)
    with pytest.raises(DatoNoValido, match="Se cobra una vez"):
        pr.cambiar(conn, pid, {"cada": "semana"}, AHORA)


def test_por_la_base_tampoco(conn):
    vid = en_marcha(conn)
    fid = cu.facturar(conn, [(vid, "2027-01-01")], 1, AHORA)[0]
    cu.saltar(conn, vid, "2027-02-01", 1, "Vacaciones", a_las_nueve("2027-02-01"))
    normal = aceptado(conn, cada=None)
    g = ("INSERT INTO gestion_factura SELECT 999, version_id, 0, 0, fecha_operacion, NULL, datos, documento,"
         f" documento_sha256 FROM gestion_factura WHERE factura_id = {fid}")
    for sql in ("UPDATE gestion_cuota SET plazo_dias = 5", "DELETE FROM gestion_cuota", g,
                f"INSERT INTO gestion_cuota_factura VALUES (999, {vid}, '2027-01-01')",
                "UPDATE gestion_cuota_factura SET periodo = '2027-03-01'", "DELETE FROM gestion_cuota_factura",
                "UPDATE gestion_cuota_salto SET motivo = 'otro'", "DELETE FROM gestion_cuota_salto",
                f"INSERT INTO gestion_cuota_salto VALUES ({vid}, '2027-01-01', 'Por probar', 1, '{DIA}', NULL, NULL)",
                f"INSERT INTO pres_anulacion VALUES ({vid}, 'acuerdo', '{DIA}', NULL, '{DIA}T10:00:00', 1)",
                f"INSERT INTO gestion_cuota VALUES ({normal}, 'mes', '{DIA}', 'antes', 0, 0, 1, '{DIA}', NULL, NULL,"
                " NULL, NULL)"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)


# --- El presupuesto ------------------------------------------------------------------------------------------------

def test_el_presupuesto_dice_cada_cuanto_y_los_de_siempre_no_cambian(conn):
    vid, normal = aceptado(conn), aceptado(conn, cada=None)
    frase = "ese total se factura cada mes mientras dure"
    v, n = pr.version(conn, vid), pr.version(conn, normal)
    assert frase in v["documento"] and "121,00 €, cada mes" in v["aceptacion_documento"] and pf.verificar(conn, vid)
    assert "se repite" not in n["documento"] and '"cada"' not in n["datos"]
    nuevo = pr.repetir(conn, v["pres_id"], 1, momento=AHORA)["id"]
    assert pr.ver(conn, nuevo, HOY)["cada"] == "mes"


def test_quitar_lo_de_cada_mes_pide_presentarlo_otra_vez(conn):
    pid = pr.crear(conn, 1, {"titulo": "Mantenimiento", "contrato": "empresa", "cada": "mes",
                             "condiciones": "Un año."}, 1, AHORA)
    pr.anadir_linea(conn, pid, {"descripcion": "Revisión", "cantidad_mil": 1000, "precio_cent": 10000}, AHORA)
    pr.presentar(conn, pid, 1, AHORA)
    assert not pr.ver(conn, pid, HOY)["sin_presentar"]
    pr.cambiar(conn, pid, {"cada": None}, AHORA)
    assert pr.ver(conn, pid, HOY)["sin_presentar"]


def test_la_retencion_del_uno_por_ciento_llega_a_la_factura(conn):
    """RD 439/2007, art. 95.6: quien está en módulos y trabaja para una empresa."""
    vid = aceptado(conn, cada=None, retencion_bp=100)
    assert "Retención de IRPF prevista del 1 %: −1,00 €" in pr.version(conn, vid)["documento"]
    assert gf.propuesta(conn, vid, HOY)["retencion_bp"] == 100
    with pytest.raises(DatoNoValido, match="del 15, del 7 o del 1 %"):
        pr.crear(conn, 1, {"titulo": "Otro", "retencion_bp": 200}, 1, AHORA)


# --- Cobros, libros, PDF, Hoy y API --------------------------------------------------------------------------------

def test_cada_cuota_se_cobra_por_su_lado_y_sale_en_el_libro(conn, tmp_path):
    vid = en_marcha(conn)
    febrero = a_las_nueve("2027-02-01")
    uno, dos = cu.facturar(conn, [(vid, "2027-01-01"), (vid, "2027-02-01")], 1, febrero)
    gc.cobrar(conn, vid, 1, "2027-02-01", 12100, "transferencia", momento=febrero, factura_id=dos)
    assert [x["id"] for x in gc.por_cobrar(conn, febrero.date())] == [uno]
    filas = list(csv.DictReader(io.StringIO(gc.libro_ingresos(conn, "2027-01-01", "2027-03-31")), delimiter=";"))
    assert filas[0]["Descripción"] == "Del 01/01/2027 al 31/01/2027: Mantenimiento"
    if not shutil.which("pdftotext"):
        pytest.skip("sin pdftotext en este ordenador")
    nombre, datos = gf.hacer_pdf(conn, uno)
    (tmp_path / nombre).write_bytes(datos)
    texto = subprocess.run(["pdftotext", "-layout", str(tmp_path / nombre), "-"], capture_output=True,
                           check=True).stdout.decode("utf-8")
    assert "Servicio del 01/01/2027 al 31/01/2027" in texto


def test_hoy_y_la_lista(conn):
    en_marcha(conn)
    aceptado(conn)
    h = gc.hoy(conn, HOY)
    assert len(h["cuotas"]) == 1 and h["cuotas_por_empezar"] == 1 and h["por_facturar"] == []
    x = cu.lista(conn, HOY + timedelta(days=365))
    assert len(x["preparadas"]) == 13 and x["cuotas"][0]["preparadas"] == 13


def test_por_la_api(conn, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("admin", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    vid = aceptado(conn)
    base = "/api/cuotas-gestion"
    assert http.get(f"{base}/{vid}", headers=cab["admin"]).json()["cada_texto"] == "cada mes"
    r = http.post(f"{base}/{vid}", headers=cab["admin"], json={"desde": "2027-01-01", "plazo_dias": 30})
    assert r.status_code == 201 and r.json()["preparadas"][0]["periodo"] == "2027-01-01"
    cuales = {"cuotas": [{"version_id": vid, "periodo": "2027-01-01"}]}
    r = http.post(f"{base}/facturas", headers=cab["admin"], json=cuales)
    assert r.status_code == 201 and r.json()["facturas"][0]["codigo"] == "F2027-00001"
    assert http.post(f"{base}/facturas", headers=cab["admin"], json=cuales).status_code == 400  # pulsar dos veces
    r = http.post(f"{base}/{vid}/terminar", headers=cab["admin"], json={"hasta": "2027-06-30", "motivo": "Cierra"})
    assert r.status_code == 200 and r.json()["cuotas"][0]["hasta"] == "2027-06-30"
    for metodo, ruta, cuerpo in (("GET", base, None), ("GET", f"{base}/{vid}", None),
                                 ("POST", f"{base}/facturas", cuales),
                                 ("POST", f"{base}/{vid}/saltar", {"periodo": "2027-01-01", "motivo": "Por probar"})):
        assert http.request(metodo, ruta, headers=cab["profesional"], json=cuerpo).status_code == 403


def test_una_base_de_antes_conserva_sus_presupuestos(tmp_path, con_gestion, monkeypatch):
    """La migración rehace `pres`: lo que había sigue igual y sus protecciones, también."""
    todas = db.migraciones()
    corte = next(n for n, r in todas if r.name.endswith("gestion_cuotas.sql"))
    monkeypatch.setattr(db, "migraciones", lambda: [x for x in todas if x[0] < corte])
    ruta = tmp_path / "antes.sqlite"
    c = db.abrir(ruta)
    c.execute("INSERT INTO persona (id, nombre, rol, pin_hash) VALUES (1, 'Ana', 'admin', 'x')")
    c.execute("INSERT INTO cliente (id, nombre, creado) VALUES (1, 'Nora', '2027-01-01')")
    c.execute("INSERT INTO pres (id, numero, cliente_id, titulo, retencion_bp, persona_id, creado, cambiado)"
              " VALUES (7, 'P-2027-0001', 1, 'Cuadro', 700, 1, '2027-01-01', '2027-01-01')")
    c.close()
    monkeypatch.setattr(db, "migraciones", lambda: todas)
    c = db.abrir(ruta)
    assert c.execute("PRAGMA foreign_key_check").fetchall() == []
    fila = c.execute("SELECT id, numero, titulo, retencion_bp, cada FROM pres").fetchone()
    assert tuple(fila) == (7, "P-2027-0001", "Cuadro", 700, None)
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        c.execute("DELETE FROM pres")
    nombres = {x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE tbl_name = 'pres'")}
    assert {"pres", "pres_cliente", "pres_numero_fijo", "pres_cliente_fijo", "pres_sin_borrar"} <= nombres
    c.close()


@pytest.mark.parametrize("ahora", [datetime(2027, 1, 20, 9), datetime(2026, 12, 25, 9), datetime(2027, 3, 1, 9)])
def test_la_demo_trae_una_cuota_preparada(con_gestion, tmp_path, ahora):
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "gestion", ahora=ahora, carpeta_archivos=tmp_path)
    x = cu.lista(c, ahora.date())
    assert len(x["preparadas"]) == 1 and x["cuotas"][0]["hechas"] == 2 and x["cuotas"][0]["siguiente"]
    c.close()
