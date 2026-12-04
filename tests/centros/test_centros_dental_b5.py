"""Dental terminado (B5): del odontograma al plan, aceptación del presupuesto firmada en la tablet con documento
y huellas, presupuesto imprimible, lo hecho y lo pendiente, fotos clínicas solo para el equipo clínico y demo
dental completa. Clínica y pacientes inventados."""

import base64
import sqlite3
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import db, demo, odontograma, perfiles, planes
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


def montar(sector, carpeta=None):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=date.today())
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=carpeta))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}

    def entrar(nombre):
        r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    return conn, http, entrar


FIRMA = base64.b64encode(demo.firma_demo(1)).decode("ascii")


@pytest.fixture
def dental():
    conn, http, entrar = montar("dental")
    yield conn, http, entrar
    conn.close()


def _propuestas():
    return {k: v.model_dump() for k, v in perfiles.cargar("dental").hallazgo_tratamiento.items()}


def _servicio(conn, nombre):
    return conn.execute("SELECT id FROM servicio WHERE nombre = ?", (nombre,)).fetchone()["id"]


def _hallazgos(conn, cliente=1, persona=3):
    for pieza, cara, estado in [(26, "O", "caries"), (26, "M", "caries"), (47, "D", "caries"), (38, "", "extraer"),
                                (14, "V", "fractura"), (16, "O", "obturacion"), (18, "", "ausente")]:
        odontograma.anotar(conn, cliente, persona, pieza, estado, cara=cara)


def test_del_odontograma_al_plan(dental):
    conn, _, _ = dental
    _hallazgos(conn)
    pid = planes.crear(conn, 1, 3, "Plan inventado")
    assert planes.desde_odontograma(conn, pid, _propuestas()) == 4
    lineas = {(ln["pieza"], ln["cara"]): ln for ln in planes.ver(conn, pid)["lineas"]}
    # Dos caras con caries en la 26: un solo empaste, sin cara; una cara en la 47: el empaste va en esa cara.
    assert set(lineas) == {(26, ""), (47, "D"), (38, ""), (14, "")}
    assert lineas[(38, "")]["fase"] == 1 and lineas[(14, "")]["fase"] == 2  # extraer antes; corona después
    assert lineas[(14, "")]["servicio_id"] == _servicio(conn, "Corona")
    # Lo ya tratado (obturación) y lo ausente no se proponen; repetir no duplica.
    assert planes.desde_odontograma(conn, pid, _propuestas()) == 0
    # Otro plan del mismo paciente no vuelve a proponer lo que ya está propuesto o pendiente en el primero.
    otro = planes.crear(conn, 1, 3, "Otro")
    assert planes.desde_odontograma(conn, otro, _propuestas()) == 0
    planes.presentar(conn, pid, 3)
    with pytest.raises(DatoNoValido):
        planes.desde_odontograma(conn, pid, _propuestas())


def test_aceptar_con_firma_guarda_documento_y_huellas(dental):
    conn, _, _ = dental
    _hallazgos(conn)
    pid = planes.crear(conn, 1, 3, "Plan inventado")
    planes.desde_odontograma(conn, pid, _propuestas())
    with pytest.raises(DatoNoValido):  # un borrador todavía no es un presupuesto
        planes.documento(conn, pid)
    numero = planes.presentar(conn, pid, 3)
    lineas = planes.ver(conn, pid)["lineas"]
    with pytest.raises(DatoNoValido):
        planes.aceptar_firmado(conn, pid, 2, [], FIRMA)
    with pytest.raises(DatoNoValido):
        planes.aceptar_firmado(conn, pid, 2, None, "no es una firma")
    assert planes.ver(conn, pid)["estado"] == "presupuestado"  # nada a medias
    momento = datetime.now().replace(microsecond=0)
    dos = [lineas[0]["id"], lineas[1]["id"]]
    assert planes.aceptar_firmado(conn, pid, 2, dos, FIRMA, momento=momento) == "aceptado"
    doc = planes.documento(conn, pid)
    a = doc["aceptacion"]
    assert a["integro"] and a["firma"].startswith("data:image/png;base64,") and a["persona"]
    assert numero in a["documento"] and "Acepta:" in a["documento"] and "No acepta por ahora:" in a["documento"]
    assert momento.strftime("%d/%m/%Y") in a["documento"] and "Paciente:" in a["documento"]
    assert [ln["estado"] for ln in doc["lineas"]].count("aceptada") == 2
    assert doc["centro"]["nombre"] and doc["cliente"]["id"] == 1 and doc["firmado"]["persona"] == a["persona"]
    # Lo firmado no se cambia ni se borra, y no se firma dos veces.
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("UPDATE presupuesto_aceptacion SET documento = 'otro' WHERE plan_id = ?", (pid,))
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM presupuesto_aceptacion WHERE plan_id = ?", (pid,))
    with pytest.raises(DatoNoValido):
        planes.aceptar_firmado(conn, pid, 2, None, FIRMA)


def test_no_se_firma_un_presupuesto_caducado(dental):
    conn, _, _ = dental
    pid = planes.crear(conn, 1, 3, "Viejo")
    planes.anadir_linea(conn, pid, _servicio(conn, "Limpieza dental"))
    hace = (datetime.now() - timedelta(days=40)).date().isoformat()
    planes.presentar(conn, pid, 3, dia=hace)
    with pytest.raises(DatoNoValido, match="caducó"):
        planes.aceptar_firmado(conn, pid, 2, None, FIRMA)
    assert planes.aceptacion(conn, pid) is None


def test_hecho_y_pendiente(dental):
    conn, _, _ = dental
    pid = planes.crear(conn, 1, 3, "Plan")
    a = planes.anadir_linea(conn, pid, _servicio(conn, "Empaste"), pieza=36, cara="O")
    planes.anadir_linea(conn, pid, _servicio(conn, "Corona"), fase=2, pieza=36)
    planes.anadir_linea(conn, pid, _servicio(conn, "Blanqueamiento"), fase=2)
    planes.presentar(conn, pid, 3)
    lineas = [ln["id"] for ln in planes.ver(conn, pid)["lineas"]]
    planes.aceptar_firmado(conn, pid, 3, lineas[:2], FIRMA)
    planes.marcar_hecha(conn, a, 3, estado_odontograma="obturacion")
    t = planes.tratamientos(conn, 1)
    assert [x["id"] for x in t["hechos"]] == [a] and t["hechos"][0]["hecha_por"]
    assert len(t["pendientes"]) == 1 and t["pendiente_cent"] == 40000 and t["hecho_cent"] == 6000
    assert planes.de_cliente(conn, 1)[0]["hecho_cent"] == 6000 and planes.de_cliente(conn, 1)[0]["firmado_en"]


def test_api_de_b5(dental):
    conn, http, entrar = dental
    prof, recep = entrar("Profesional Uno"), entrar("Recepción Demo")
    _hallazgos(conn)
    pid = http.post("/api/clientes/1/planes", json={"titulo": "Plan API"}, headers=prof).json()["id"]
    assert http.post(f"/api/planes/{pid}/desde_odontograma", headers=recep).status_code == 403
    r = http.post(f"/api/planes/{pid}/desde_odontograma", headers=prof)
    assert r.status_code == 201 and r.json()["anadidas"] == 4 and len(r.json()["plan"]["lineas"]) == 4
    assert http.get(f"/api/planes/{pid}/documento", headers=recep).status_code == 400
    http.post(f"/api/planes/{pid}/presentar", json={}, headers=recep)
    r = http.post(f"/api/planes/{pid}/aceptar_firmado", json={"firma_png_base64": FIRMA}, headers=recep)
    assert r.status_code == 201 and r.json()["estado"] == "aceptado" and r.json()["firmado"]
    doc = http.get(f"/api/planes/{pid}/documento", headers=recep).json()
    assert doc["aceptacion"]["integro"] and doc["sumas_cent"]["aceptado"] == doc["sumas_cent"]["total"]
    t = http.get("/api/clientes/1/tratamientos", headers=recep).json()
    assert len(t["pendientes"]) == 4 and t["hechos"] == []
    acciones = {f["accion"] for f in conn.execute("SELECT accion FROM acceso_ficha WHERE cliente_id = 1")}
    assert {"ver", "cambiar"} <= acciones
    cat = http.get("/api/catalogo", headers=recep).json()["perfil"]
    assert cat["hallazgo_tratamiento"]["caries"]["servicio"] == "Empaste" and "Sonrisa" in cat["zonas_fotos"]
    # Los tratamientos dentales que lo necesitan piden su consentimiento (la cita avisa si falta).
    pide = dict(conn.execute("SELECT nombre, consentimiento FROM servicio").fetchall())
    assert pide["Extracción simple"] == "Extracción" and pide["Implante"] == "Implante" and pide["Empaste"] is None


def test_fotos_clinicas_solo_para_el_equipo_clinico(tmp_path):
    conn, http, entrar = montar("dental", tmp_path)
    prof, recep = entrar("Profesional Uno"), entrar("Recepción Demo")
    foto = base64.b64encode(demo.foto_dental_demo(1, "Sonrisa")).decode("ascii")
    datos = {"tipo": "foto_antes", "contenido_base64": foto, "zona": "Sonrisa"}
    assert http.post("/api/clientes/1/archivos", json=datos, headers=recep).status_code == 403
    r = http.post("/api/clientes/1/archivos", json=datos, headers=prof)  # sin consentimiento de fotos en dental
    assert r.status_code == 201, r.text
    assert http.get("/api/clientes/1/archivos", headers=recep).status_code == 403
    assert http.get(f"/api/archivos/{r.json()['id']}", headers=recep).status_code == 403
    assert http.get(f"/api/archivos/{r.json()['id']}", headers=prof).status_code == 200
    conn.close()


def test_demo_dental_completa(tmp_path):
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "dental", ahora=datetime(2027, 1, 13, 12, 0), carpeta_archivos=tmp_path)
    estados = {f["estado"] for f in conn.execute("SELECT estado FROM plan_tratamiento")}
    assert estados == {"borrador", "presupuestado", "aceptado", "rechazado", "terminado"}
    firmados = [f["plan_id"] for f in conn.execute("SELECT plan_id FROM presupuesto_aceptacion")]
    assert len(firmados) >= 5 and all(planes.aceptacion(conn, p)["integro"] for p in firmados)
    assert conn.execute("SELECT COUNT(DISTINCT cliente_id) FROM odontograma").fetchone()[0] >= 20
    assert conn.execute("SELECT COUNT(*) FROM archivo_cliente").fetchone()[0] >= 6
    assert conn.execute("SELECT COUNT(*) FROM consentimiento").fetchone()[0] > 0
    pendientes = conn.execute("SELECT COUNT(*) FROM plan_linea WHERE estado = 'aceptada'").fetchone()[0]
    hechas = conn.execute("SELECT COUNT(*) FROM plan_linea WHERE estado = 'hecha'").fetchone()[0]
    assert pendientes > 0 and hechas > 0
    conn.close()
