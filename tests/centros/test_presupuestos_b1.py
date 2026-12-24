"""B1 (22/12/2026): tarifas y presupuesto a mano del perfil `autonomo` (PR4 a PR8 de Empresas y autónomos).

Se comprueban las cuentas (descuento de línea y general, varios IVA, retención del RD 439/2007, art. 95.1), qué impide
presentar, el documento con su huella y las versiones que no cambian (lo protege la base), los textos del desistimiento
(RDLeg 1/2007, arts. 102.1 y 103.h y anexo I, copiados en `servicios/empresas-y-autonomos/presupuestos/normativa.md`),
caducar sin aceptar (art. 101.1), repetir con los precios de hoy y la API: sin caja ni facturas para nadie y el
colaborador solo con su agenda. Autónomo, clientes y precios inventados.
"""

import sqlite3
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import banco_precios, db, demo, exportar, perfiles
from centros import presupuestos as pr
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient
from pydantic import ValidationError

DIA = "2027-01-11"
HOY = date.fromisoformat(DIA)
AHORA = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def conn():
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "autonomo", hoy=HOY)
    pr.guardar_datos(c, "Ejemplo Instalaciones", "00000000T", "Calle Inventada 1, Ciudad Demo", "600000100")
    yield c
    c.close()


def _tarifa(c, descripcion="Punto de luz", precio=4500, unidad="ud"):
    return banco_precios.crear(c, {"codigo": banco_precios.codigo_libre(c), "descripcion": descripcion,
                                   "unidad": unidad, "precio_cent": precio}, momento=AHORA)


def _nuevo(c, **datos):
    return pr.crear(c, 1, {"titulo": "Cuadro eléctrico", "contrato": "empresa", **datos}, 1, AHORA)


def _presentado(c, **datos):
    pid = _nuevo(c, **datos)
    pr.anadir_linea(c, pid, {"partida_id": _tarifa(c), "cantidad_mil": 4000}, AHORA)
    return pid, pr.presentar(c, pid, 1, AHORA)


# --- Perfil ---

def test_el_perfil_autonomo_esta_preparado_pero_no_se_ofrece():
    p = perfiles.cargar("autonomo")
    assert p.familia == "empresas" and "caja" not in p.modulos and "presupuestos" in p.modulos
    assert "autonomo" not in perfiles.sectores()
    c = db.abrir(":memory:", hilos=True)
    http = TestClient(app_mod.crear_app(c))
    assert "autonomo" not in [s["sector"] for s in http.get("/api/estado").json()["sectores"]]
    r = http.post("/api/arranque", json={"sector": "autonomo", "nombre": "X", "equipo": [
        {"nombre": "Ana", "rol": "admin", "pin": "2580"}]})
    assert r.status_code == 404
    assert c.execute("SELECT COUNT(*) FROM centro").fetchone()[0] == 0


def test_un_perfil_de_presupuestos_no_puede_llevar_caja():
    datos = perfiles.cargar("autonomo").model_dump()
    datos["modulos"].append("caja")
    with pytest.raises(ValidationError, match="no lleva caja"):
        perfiles.Perfil.model_validate(datos)


# --- Cuentas ---

def test_cuentas_con_dos_ivas_descuentos_y_retencion():
    lineas = [{"importe_cent": pr.importe_linea(3000, 3333, 1000), "iva_bp": 2100},   # 99,99 − 10 % = 89,99
              {"importe_cent": pr.importe_linea(1500, 2001, 0), "iva_bp": 1000}]       # 30,015 → 30,02
    assert [x["importe_cent"] for x in lineas] == [8999, 3002]
    t = pr.totales(lineas, 500, 1500)
    # Base al 21 %: 89,99 − 4,50 = 85,49 → 17,95. Base al 10 %: 30,02 − 1,50 = 28,52 → 2,85.
    assert [(x["base_cent"], x["cuota_cent"]) for x in t["por_tipo"]] == [(8549, 1795), (2852, 285)]
    assert t["base_cent"] == 11401 and t["descuento_cent"] == 600 and t["total_cent"] == 13481
    assert t["retencion_cent"] == 1710 and t["a_cobrar_cent"] == 13481 - 1710  # 15 % de 114,01 = 17,10


def test_descuento_del_cien_por_cien_y_sin_lineas():
    assert pr.importe_linea(1000, 999, 10000) == 0
    assert pr.totales([], 0, 1500)["total_cent"] == 0


# --- Borrador ---

def test_la_linea_copia_la_tarifa_y_el_cliente_no_puede_mandar_otro_precio(conn):
    t = _tarifa(conn)
    pid = _nuevo(conn)
    pr.anadir_linea(conn, pid, {"partida_id": t, "cantidad_mil": 2000, "precio_cent": 1}, AHORA)
    banco_precios.cambiar(conn, t, {"precio_cent": 9900})
    ln = pr.ver(conn, pid, HOY)["lineas"][0]
    assert ln["precio_cent"] == 4500 and ln["tarifa_cent"] == 9900 and ln["importe_cent"] == 9000


def test_no_se_presenta_con_algo_pendiente_y_lo_dice_todo_junto(conn):
    pid = pr.crear(conn, 1, {"titulo": "Prueba"}, 1, AHORA)
    conn.execute("UPDATE centro SET nif = NULL")
    pr.anadir_linea(conn, pid, {"descripcion": "Trabajo raro", "iva_bp": 0}, AHORA)
    falta = " ".join(pr.ver(conn, pid, HOY)["falta"])
    for trozo in ("la cantidad y el precio", "sin IVA: escribe por qué", "quién contrata", "NIF"):
        assert trozo in falta
    with pytest.raises(DatoNoValido, match="falta la cantidad y el precio"):
        pr.presentar(conn, pid, 1, AHORA)
    assert conn.execute("SELECT numero FROM pres WHERE id = ?", (pid,)).fetchone()[0] is None


def test_solo_opcionales_no_es_un_presupuesto_y_no_suman(conn):
    pid = _nuevo(conn)
    a = pr.anadir_linea(conn, pid, {"descripcion": "Extra", "cantidad_mil": 1000, "precio_cent": 5000,
                                    "opcional": True}, AHORA)
    with pytest.raises(DatoNoValido, match="opcionales"):
        pr.presentar(conn, pid, 1, AHORA)
    pr.anadir_linea(conn, pid, {"descripcion": "Base", "cantidad_mil": 1000, "precio_cent": 10000}, AHORA)
    v = pr.ver(conn, pid, HOY)
    assert v["totales"]["total_cent"] == 12100 and v["opcionales_cent"] == 5000
    pr.cambiar_linea(conn, a, {}, mover="abajo")
    assert [x["descripcion"] for x in pr.ver(conn, pid, HOY)["lineas"]] == ["Base", "Extra"]


@pytest.mark.parametrize("datos", [{"iva_bp": 1800}, {"retencion_bp": 1900}, {"descuento_bp": 10001},
                                   {"validez_dias": 0}, {"contrato": "otro"}, {"titulo": " "}, {"iva_bp": False}])
def test_datos_que_no_valen(conn, datos):
    pid = _nuevo(conn)
    with pytest.raises(DatoNoValido):
        pr.cambiar(conn, pid, datos)


# --- Presentar y versiones ---

def test_numeracion_por_anio_y_versiones(conn):
    a, va = _presentado(conn)
    b, vb = _presentado(conn)
    assert [pr.version(conn, x)["numero"] for x in (va, vb)] == ["P-2027-0001", "P-2027-0002"]
    pr.cambiar(conn, a, {"descuento_bp": 1000}, AHORA)
    assert pr.ver(conn, a, HOY)["sin_presentar"] is True
    v2 = pr.presentar(conn, a, 1, AHORA)
    v = pr.ver(conn, a, HOY)
    assert v["sin_presentar"] is False and v["numero"] == "P-2027-0001"
    assert [(x["version"], x["estado"]) for x in v["versiones"]] == [(2, "presentado"), (1, "sustituido")]
    c = pr.comparar(conn, va, v2)
    assert (c["total_antes_cent"], c["total_ahora_cent"]) == (21780, 19602) and not c["cambiadas"]
    assert "versión 2" in pr.version(conn, v2)["documento"]
    assert _nuevo(conn) and pr.presentar.__doc__


def test_comparar_dice_que_se_quita_se_pone_y_cambia(conn):
    pid, v1 = _presentado(conn)
    ln = pr.ver(conn, pid, HOY)["lineas"][0]["id"]
    otra = pr.anadir_linea(conn, pid, {"descripcion": "Regata", "unidad": "m", "cantidad_mil": 5000,
                                       "precio_cent": 700}, AHORA)
    v2 = pr.presentar(conn, pid, 1, AHORA)
    pr.cambiar_linea(conn, ln, {"cantidad_mil": 6000})
    pr.quitar_linea(conn, otra)
    v3 = pr.presentar(conn, pid, 1, AHORA)
    assert [x["descripcion"] for x in pr.comparar(conn, v1, v2)["puestas"]] == ["Regata"]
    c = pr.comparar(conn, v2, v3)
    assert [x["descripcion"] for x in c["quitadas"]] == ["Regata"]
    assert c["cambiadas"][0]["campos"] == ["cantidad_mil", "importe_cent"]


def test_lo_presentado_no_cambia_ni_se_borra_y_se_comprueba(conn):
    pid, vid = _presentado(conn)
    assert pr.verificar(conn, vid)
    for sql in ("UPDATE pres_version SET total_cent = 1, base_cent = 1, cuota_cent = 0",
                "UPDATE pres_version SET datos = '{}'", "DELETE FROM pres_version",
                "UPDATE pres_version_linea SET precio_cent = 1", "DELETE FROM pres_version_linea",
                "UPDATE pres_version_linea SET elegida = 1",  # no es opcional
                "UPDATE pres SET numero = 'P-2027-0099'", "UPDATE pres SET cliente_id = 2", "DELETE FROM pres"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)
    with pytest.raises(DatoNoValido, match="no se borra"):
        pr.descartar(conn, pid)
    conn.execute("DROP TRIGGER pres_version_linea_fija")
    conn.execute("UPDATE pres_version_linea SET precio_cent = 1, importe_cent = 4")
    assert not pr.verificar(conn, vid)
    assert pr.documento(conn, vid, HOY)["integro"] is False


def test_caduca_y_callar_no_es_aceptar(conn):
    pid, _ = _presentado(conn, validez_dias=10)
    assert pr.ver(conn, pid, HOY + timedelta(days=10))["estado"] == "presentado"
    assert pr.ver(conn, pid, HOY + timedelta(days=11))["estado"] == "caducado"
    assert pr.lista(conn, HOY + timedelta(days=11), "caducado")[0]["id"] == pid
    assert pr.recuento(conn, HOY + timedelta(days=400))["aceptado"] == 0


def test_perdido_con_su_motivo_y_se_puede_volver_a_presentar(conn):
    pid, vid = _presentado(conn)
    with pytest.raises(DatoNoValido, match="por qué"):
        pr.rechazar(conn, vid, 1, "porque sí")
    pr.rechazar(conn, vid, 1, "precio", "Pedía 200 € menos", AHORA)
    assert pr.ver(conn, pid, HOY)["estado"] == "rechazado"
    with pytest.raises(DatoNoValido, match="perdido"):
        pr.rechazar(conn, vid, 1, "otro")
    pr.cambiar(conn, pid, {"descuento_bp": 1000})
    pr.presentar(conn, pid, 1, AHORA)
    assert pr.ver(conn, pid, HOY)["estado"] == "presentado"


def test_repetir_usa_los_precios_de_hoy_y_dice_cuales_cambian(conn):
    pid, _ = _presentado(conn, lugar="Calle Inventada 9")
    pr.anadir_linea(conn, pid, {"descripcion": "A mano", "cantidad_mil": 1000, "precio_cent": 100}, AHORA)
    banco_precios.cambiar(conn, 1, {"precio_cent": 5000})
    r = pr.repetir(conn, pid, 1, cliente_id=2, momento=AHORA)
    v = pr.ver(conn, r["id"], HOY)
    assert r["precios_cambiados"] == [{"descripcion": "Punto de luz", "antes_cent": 4500, "ahora_cent": 5000}]
    assert [x["precio_cent"] for x in v["lineas"]] == [5000, 100]
    assert v["numero"] is None and v["cliente_id"] == 2 and v["lugar"] is None and v["contrato"] is None
    pr.descartar(conn, r["id"])
    assert pr.ver(conn, pid, HOY)["versiones"]


# --- El documento y el desistimiento ---

def test_el_documento_lleva_el_total_con_impuestos_y_no_dice_que_sea_factura(conn):
    _, vid = _presentado(conn, retencion_bp=1500, condiciones="50 % al empezar\nResto al acabar")
    doc = pr.version(conn, vid)["documento"]
    for trozo in ("Presupuesto. No es una factura.", "TOTAL con impuestos: 217,80 €", "NIF 00000000T", "600000100",
                  "Retención de IRPF prevista del 15 %: −27,00 €. A pagar: 190,80 €", "50 % al empezar\nResto",
                  "Si no hay respuesta, no se entiende aceptado", "Válido hasta el 10/02/2027"):
        assert trozo in doc, trozo
    assert "DESISTIMIENTO" not in doc  # contrata una empresa


@pytest.mark.parametrize("contrato, dice, calla", [
    ("fuera", "catorce días naturales sin necesidad de justificación", "treinta"),
    ("distancia", "catorce días naturales sin necesidad de justificación", "treinta"),
    ("visita", "treinta días naturales sin necesidad de justificación", "catorce"),
    ("urgente", "art. 103.h", "MODELO DE FORMULARIO"),
])
def test_desistimiento_segun_quien_contrata_y_donde_firma(conn, contrato, dice, calla):
    _, vid = _presentado(conn, contrato=contrato)
    d = pr.documento(conn, vid, HOY)
    texto = "\n".join(d["desistimiento"])
    assert dice in texto and calla not in texto and texto in d["documento"]
    if contrato != "urgente":
        assert "MODELO DE FORMULARIO DE DESISTIMIENTO" in texto and "Calle Inventada 1" in texto


def test_firmar_en_el_local_no_lleva_desistimiento(conn):
    _, vid = _presentado(conn, contrato="local")
    assert pr.documento(conn, vid, HOY)["desistimiento"] == []


# --- API ---

@pytest.fixture
def api(conn, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return http, cab


def test_api_de_cero_a_presentado(api, conn):
    http, cab = api
    adm = cab["recepcion"]
    t = http.post("/api/partidas", headers=adm, json={"descripcion": "Enchufe", "unidad": "ud", "precio_cent": 3000})
    assert t.status_code == 201 and t.json()["codigo"] == "T-001"
    p = http.post("/api/presupuestos", headers=adm, json={"cliente_id": 1, "titulo": "Enchufes de la cocina"}).json()
    r = http.post(f"/api/presupuestos/{p['id']}/lineas", headers=adm,
                  json={"partida_id": t.json()["id"], "cantidad_mil": 3000})
    assert r.status_code == 201 and r.json()["totales"]["total_cent"] == 10890
    assert http.post(f"/api/presupuestos/{p['id']}/presentar", headers=adm).status_code == 400
    http.patch(f"/api/presupuestos/{p['id']}", headers=adm, json={"contrato": "fuera"})
    r = http.post(f"/api/presupuestos/{p['id']}/presentar", headers=adm).json()
    assert r["numero"] == "P-2027-0001" and r["estado"] == "presentado"
    d = http.get(f"/api/presupuestos/versiones/{r['version_id']}", headers=adm).json()
    assert d["integro"] and d["desistimiento"]
    accesos = conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE cliente_id = 1").fetchone()[0]
    assert accesos >= 5
    # Una línea: vaciar el precio vale (se queda en borrador); el resto de `null` se ignora.
    ln = r["lineas"][0]["id"]
    r = http.patch(f"/api/presupuestos/lineas/{ln}", headers=adm, json={"precio_cent": None, "unidad": None}).json()
    assert r["lineas"][0]["falta"] == "Falta el precio." and r["lineas"][0]["unidad"] == "ud" and r["sin_presentar"]


def test_el_colaborador_no_ve_nada_de_dinero_ni_clientes(api, conn):
    http, cab = api
    _presentado(conn)
    rutas = ["/api/presupuestos", "/api/presupuestos/1", "/api/presupuestos/versiones/1", "/api/partidas",
             "/api/partidas.csv", "/api/clientes", "/api/clientes/1", "/api/gestion", "/api/exportar.zip"]
    for ruta in rutas:
        assert http.get(ruta, headers=cab["profesional"]).status_code == 403, ruta
    assert http.get("/api/espera", headers=cab["profesional"]).json() == {"espera": []}
    assert http.post("/api/espera", headers=cab["profesional"], json={"cliente_id": 1, "servicio_id": 1,
                                                                      "desde": DIA}).status_code == 403
    hoy = http.get("/api/hoy", headers=cab["profesional"])
    assert hoy.status_code == 200 and hoy.json()["caja"] is None
    assert http.get("/api/agenda", headers=cab["profesional"]).status_code == 200


@pytest.mark.parametrize("rol", ["admin", "recepcion", "profesional"])
def test_nadie_factura_ni_cobra_con_este_perfil(api, conn, rol):
    """Recorre las rutas de verdad: si mañana hay otra de facturas o de caja, también tiene que estar cerrada."""
    http, cab = api
    vistas = 0
    for r in http.app.routes:
        ruta = getattr(r, "path", "")
        trozo = ruta.removeprefix("/api/").split("/")[0].removesuffix(".csv")
        # Las de otros módulos (cobros-obra, facturas-estancia, gastos-obra) ya las cierra `modulo(...)`.
        if trozo not in ("caja", "cobros", "tickets", "facturas", "facturacion", "impuestos", "gastos", "informes"):
            continue
        for metodo in r.methods - {"HEAD", "OPTIONS"}:
            x = http.request(metodo, ruta.replace("{", "").replace("}", ""), headers=cab[rol])
            assert x.status_code == 403 and "no factura" in x.json()["detalle"], (metodo, ruta, x.status_code)
            vistas += 1
    assert vistas > 15
    assert conn.execute("SELECT (SELECT COUNT(*) FROM factura) + (SELECT COUNT(*) FROM ticket)").fetchone()[0] == 0


def test_otros_sectores_no_tienen_presupuestos(monkeypatch):
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "peluqueria", hoy=HOY)
    http = TestClient(app_mod.crear_app(c))
    p = c.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
    cab = {"Authorization": "Bearer " + tok}
    for ruta in ("/api/presupuestos", "/api/presupuestos/1", "/api/partidas"):
        assert http.get(ruta, headers=cab).status_code == 403
    assert http.get("/api/caja", headers=cab).status_code == 200


def test_la_exportacion_lleva_tarifas_y_presupuestos(conn):
    _presentado(conn)
    hojas = exportar._hojas(conn, {})
    assert "Punto de luz" in hojas["tarifas.csv"].decode("utf-8")
    assert "P-2027-0001;1;" in hojas["presupuestos.csv"].decode("utf-8")


def test_la_demo_completa_trae_tarifas_y_presupuestos_en_todos_los_estados():
    c = db.abrir(":memory:")
    r = demo.crear_demo_completa(c, "autonomo", ahora=AHORA)
    assert r["sector"] == "autonomo" and r["citas"] >= 5
    cuenta = pr.recuento(c, HOY)
    assert sum(cuenta.values()) == 25 and all(cuenta[k] for k in ("borrador", "presentado", "caducado", "rechazado"))
    assert c.execute("SELECT COUNT(*) FROM partida WHERE precio_ejemplo = 1").fetchone()[0] >= 40
    assert all(pr.verificar(c, f[0]) for f in c.execute("SELECT id FROM pres_version"))
    assert c.execute("SELECT (SELECT COUNT(*) FROM factura) + (SELECT COUNT(*) FROM ticket)").fetchone()[0] == 0


def test_el_colaborador_mira_su_agenda_pero_no_la_cambia(api, conn):
    http, cab = api
    col = cab["profesional"]
    cita = conn.execute("SELECT id FROM cita").fetchone()[0]
    cuerpo = {"cliente_id": 1, "persona_id": 1, "servicio_id": 1, "inicio": f"{DIA}T12:00"}
    assert http.post("/api/citas", headers=col, json=cuerpo).status_code == 403
    assert http.patch(f"/api/citas/{cita}", headers=col, json={"inicio": f"{DIA}T12:00"}).status_code == 403
    assert http.post(f"/api/citas/{cita}/anular", headers=col).status_code == 403
    assert conn.execute("SELECT estado FROM cita WHERE id = ?", (cita,)).fetchone()[0] == "pendiente"
    assert http.delete("/api/sesion", headers=col).status_code == 200
