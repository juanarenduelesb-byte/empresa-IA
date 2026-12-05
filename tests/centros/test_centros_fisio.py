"""Fisio (C5): historia clínica común (valoración por versiones y evolución con escala de dolor), agenda por box,
biblioteca de ejercicios y planes para casa imprimibles y por WhatsApp, consentimiento de punción seca y demo.
Todo inventado."""

import sqlite3
import tempfile
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote

import pytest
from centros import app as app_mod
from centros import db, demo, ejercicios, historia, perfiles, sesiones
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def fis(tmp_path, monkeypatch):
    """Clínica de fisio de la demo sencilla; «ahora» es el lunes 11/01/2027 a las 12:00."""
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fisio", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    serv = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM servicio")}

    def entrar(nombre):
        r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    yield conn, http, ids, serv, entrar
    conn.close()


# --- Perfil ---------------------------------------------------------------------------------------------------

def test_perfil_de_fisio_con_box_puncion_seca_y_exento():
    p = perfiles.cargar("fisio")
    assert (p.sala.singular, p.sala.plural, p.agenda_por) == ("box", "boxes", "profesional_y_sala")
    pide = {s.nombre: s.consentimiento for s in p.servicios}
    assert pide["Punción seca"] == "Punción seca" and pide["Suelo pélvico"] == "Suelo pélvico"
    assert all(s.exento_iva and s.precio_ejemplo for s in p.servicios)  # propuesta: lo confirma el asesor fiscal
    assert {"historia_clinica", "notas_sesion", "escala_dolor", "ejercicios", "bonos"} <= set(p.modulos)
    assert not [c for c in p.campos_ficha if c.sensible]  # lo de salud va en la historia, no en la ficha
    import json

    from centros import consentimientos
    textos = json.loads((Path(consentimientos.__file__).parent / "consentimientos.json").read_text(encoding="utf-8"))
    for nombre in p.consentimientos:  # punción seca, suelo pélvico y tratamiento: borrador para el abogado
        if nombre != "Comunicaciones comerciales":
            assert textos[nombre]["version"].startswith("borrador"), nombre


def test_agenda_por_box_sin_dobles_citas(fis):
    conn, http, ids, serv, entrar = fis
    h = entrar("Recepción Demo")
    cat = http.get("/api/catalogo", headers=h).json()
    box = cat["salas"][0]["id"]
    base = {"cliente_id": 1, "servicio_id": serv["Punción seca"], "inicio": f"{DIA}T16:00", "sala_id": box}
    assert http.post("/api/citas", headers=h, json={**base, "persona_id": ids["Profesional Uno"]}).status_code == 201
    r = http.post("/api/citas", headers=h, json={**base, "cliente_id": 2, "persona_id": ids["Profesional Dos"]})
    assert r.status_code == 409  # el mismo box a la misma hora
    r = http.get(f"/api/agenda?dia={DIA}&por=sala", headers=h)
    assert r.status_code == 200 and any(c["sala_id"] == box for c in r.json()["citas"])


# --- Historia clínica común ------------------------------------------------------------------------------------

def test_historia_por_versiones_sin_cambios_ni_borrado(fis):
    conn, http, ids, serv, entrar = fis
    prof = ids["Profesional Uno"]
    with pytest.raises(DatoNoValido, match="al menos un apartado"):
        historia.guardar(conn, 1, prof, {"motivo": "  "})
    with pytest.raises(DatoNoValido, match="no tiene el apartado"):
        historia.guardar(conn, 1, prof, {"diagnostico_secreto": "x"})
    v1 = historia.guardar(conn, 1, prof, {"motivo": "Dolor lumbar", "alergias": "Látex"})
    assert historia.guardar(conn, 1, prof, {"motivo": "Dolor lumbar", "alergias": "Látex"}) == v1  # igual: no versiona
    historia.guardar(conn, 1, prof, {"motivo": "Dolor lumbar", "alergias": "Látex", "objetivos": "Correr 5 km"})
    vs = historia.versiones(conn, 1)
    assert [v["version"] for v in vs] == [2, 1] and vs[0]["cambios"] == ["Objetivos"]
    assert historia.actual(conn, 1)["objetivos"] == "Correr 5 km"
    with pytest.raises(sqlite3.DatabaseError, match="no se modifica"):
        conn.execute("UPDATE historia_clinica SET alergias = NULL")
    with pytest.raises(sqlite3.DatabaseError, match="no se borra"):
        conn.execute("DELETE FROM historia_clinica")


def test_historia_solo_profesionales_y_direccion_con_registro_de_acceso(fis):
    conn, http, ids, serv, entrar = fis
    hp, hr, ha = entrar("Profesional Uno"), entrar("Recepción Demo"), entrar("Admin Demo")
    r = http.post("/api/clientes/1/historia", headers=hp, json={"motivo": "Hombro derecho", "medicacion": "Ninguna"})
    assert r.status_code == 201 and r.json()["actual"]["version"] == 1
    assert http.get("/api/clientes/1/historia", headers=hr).status_code == 403
    assert http.post("/api/clientes/1/historia", headers=hr, json={"motivo": "x"}).status_code == 403
    r = http.get("/api/clientes/1/historia", headers=ha)
    assert r.status_code == 200 and [c["clave"] for c in r.json()["campos"]][:4] == [
        "motivo", "antecedentes", "alergias", "medicacion"]
    accesos = http.get("/api/clientes/1/accesos", headers=ha).json()["accesos"]
    assert {(a["persona"], a["accion"]) for a in accesos} >= {("Profesional Uno", "cambiar"), ("Admin Demo", "ver")}
    assert http.post("/api/clientes/1/historia", headers=hp, json={"motivo": "x" * 1001}).status_code == 422
    assert http.get("/api/clientes/999/historia", headers=hp).status_code == 404


def test_alergias_de_la_historia_avisan_en_la_cita_tambien_a_recepcion(fis):
    conn, http, ids, serv, entrar = fis
    hr = entrar("Recepción Demo")
    cita_de = {c["cliente_id"]: c for c in http.get(f"/api/agenda?dia={DIA}", headers=hr).json()["citas"]}
    uno, otro = sorted(cita_de)[:2]
    historia.guardar(conn, uno, ids["Profesional Uno"],
                     {"alergias": "Látex", "medicacion": "Anticoagulante (inventado)"})
    historia.guardar(conn, otro, ids["Profesional Uno"], {"alergias": "Ninguna conocida", "medicacion": "No"})
    conn.commit()
    cita_de = {c["cliente_id"]: c for c in http.get(f"/api/agenda?dia={DIA}", headers=hr).json()["citas"]}
    assert cita_de[uno]["alertas"] == ["Alergias: Látex", "Medicación: Anticoagulante (inventado)"]
    assert cita_de[otro]["alertas"] == []  # «Ninguna conocida» no es una alarma


def test_estetica_no_tiene_historia_ni_escala_de_dolor(tmp_path, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "estetica", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    pid = conn.execute("SELECT id FROM persona WHERE nombre = 'Profesional Uno'").fetchone()["id"]
    h = {"Authorization": "Bearer " + http.post("/api/sesion", json={"persona_id": pid, "pin": "4826"}).json()["token"]}
    assert http.get("/api/clientes/1/historia", headers=h).status_code == 403
    r = http.post("/api/clientes/1/notas", headers=h, json={"texto": "Bien", "dolor": 3})
    assert r.status_code == 400 and "escala de dolor" in r.json()["detalle"]


# --- Evolución con escala de dolor ------------------------------------------------------------------------------

def test_escala_de_dolor_de_0_a_10_y_grafica_sin_notas_corregidas(fis):
    conn, http, ids, serv, entrar = fis
    hp = entrar("Profesional Uno")
    for dolor in (-1, 11):
        assert http.post("/api/clientes/1/notas", headers=hp, json={"texto": "x", "dolor": dolor}).status_code == 422
    with pytest.raises(DatoNoValido, match="de 0"):
        sesiones.escribir(conn, 1, ids["Profesional Uno"], "x", dolor=12)
    medidas = [(7, "2027-01-04T10:00"), (5, "2027-01-07T10:00"), (9, "2027-01-08T10:00")]
    nota_ids = [sesiones.escribir(conn, 1, ids["Profesional Uno"], "Sesión", dolor=d, zona="Lumbar",
                                  momento=datetime.fromisoformat(m)) for d, m in medidas]
    sesiones.escribir(conn, 1, ids["Profesional Uno"], "Era un 4, no un 9", dolor=4, corrige_id=nota_ids[2],
                      momento=datetime.fromisoformat("2027-01-08T10:05"))
    sesiones.escribir(conn, 1, ids["Profesional Uno"], "Sin medir hoy",
                      momento=datetime.fromisoformat("2027-01-09T10:00"))
    conn.commit()
    assert [p["dolor"] for p in historia.evolucion_dolor(conn, 1)] == [7, 5, 4]
    r = http.post("/api/clientes/1/notas", headers=hp, json={"texto": "Mejor", "dolor": 2, "zona": "Lumbar"})
    assert r.status_code == 201 and r.json()["notas"][0]["dolor"] == 2
    r = http.get("/api/clientes/1/historia", headers=hp).json()
    assert [p["dolor"] for p in r["dolor"]] == [7, 5, 4, 2]


# --- Ejercicios ---------------------------------------------------------------------------------------------------

def test_biblioteca_y_plan_guardan_la_copia_entregada(fis):
    conn, http, ids, serv, entrar = fis
    prof = ids["Profesional Uno"]
    puente = ejercicios.crear(conn, "Puente de glúteo", "Sube la cadera despacio y baja sin prisa.", prof,
                              zona="Lumbar", series=3, repeticiones="10 repeticiones")
    gato = ejercicios.crear(conn, "Gato y camello", "Redondea y hunde la espalda despacio.", prof, zona="Lumbar")
    with pytest.raises(DatoNoValido, match="Ya hay"):
        ejercicios.crear(conn, "puente de GLÚTEO", "Otro", prof)
    with pytest.raises(DatoNoValido, match="al menos un ejercicio"):
        ejercicios.entregar(conn, 1, prof, "Casa", [])
    with pytest.raises(DatoNoValido, match="dos veces"):
        ejercicios.entregar(conn, 1, prof, "Casa", [{"ejercicio_id": puente}, {"ejercicio_id": puente}])
    pid = ejercicios.entregar(conn, 1, prof, "Lumbar · semana 1",
                              [{"ejercicio_id": puente, "frecuencia": "Todos los días"},
                               {"ejercicio_id": gato, "series": 2, "repeticiones": "8 repeticiones",
                                "nota": "Sin forzar"}],
                              indicaciones="Hazlos sin dolor.")
    ejercicios.cambiar(conn, puente, descripcion="Texto nuevo de la biblioteca", series=4)
    ejercicios.cambiar(conn, gato, activo=False)
    plan = ejercicios.plan(conn, pid)
    assert [(x["nombre"], x["series"], x["repeticiones"]) for x in plan["lineas"]] == [
        ("Puente de glúteo", 3, "10 repeticiones"), ("Gato y camello", 2, "8 repeticiones")]
    assert plan["lineas"][0]["descripcion"] == "Sube la cadera despacio y baja sin prisa."  # lo que se entregó
    with pytest.raises(DatoNoValido, match="retirado"):
        ejercicios.entregar(conn, 1, prof, "Casa", [{"ejercicio_id": gato}])
    assert [e["nombre"] for e in ejercicios.biblioteca(conn)] == ["Puente de glúteo"]
    assert len(ejercicios.biblioteca(conn, todos=True)) == 2
    for sql in ("UPDATE plan_ejercicios SET titulo = 'x'", "DELETE FROM plan_ejercicios_linea",
                "DELETE FROM plan_ejercicios", "DELETE FROM ejercicio"):
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute(sql)
    texto = ejercicios.texto_whatsapp(plan, "Clínica Demo")
    assert texto.startswith("Hola, Cliente.") and "1. Puente de glúteo — 3 × 10 repeticiones · Todos los días" in texto
    assert "Importante: Sin forzar" in texto and "Hazlos sin dolor." in texto


def test_planes_por_la_api_con_documento_y_whatsapp(fis):
    conn, http, ids, serv, entrar = fis
    hp, hr = entrar("Profesional Uno"), entrar("Recepción Demo")
    r = http.post("/api/ejercicios", headers=hp, json={"nombre": "Péndulo de hombro", "zona": "Hombro",
                                                       "descripcion": "Deja colgar el brazo y haz círculos.",
                                                       "repeticiones": "1 minuto"})
    assert r.status_code == 201
    eid = r.json()["id"]
    assert http.post("/api/ejercicios", headers=hr, json={"nombre": "x", "descripcion": "y"}).status_code == 403
    assert http.get("/api/ejercicios", headers=hr).status_code == 403
    r = http.post("/api/clientes/1/ejercicios", headers=hp, json={
        "titulo": "Hombro", "lineas": [{"ejercicio_id": eid, "frecuencia": "Mañana y noche"}]})
    assert r.status_code == 201
    plan_id = r.json()["id"]
    assert http.get("/api/clientes/1/ejercicios", headers=hr).status_code == 403
    assert http.get(f"/api/planes-ejercicios/{plan_id}/documento", headers=hr).status_code == 403
    planes = http.get("/api/clientes/1/ejercicios", headers=hp).json()["planes"]
    assert planes[0]["vigente"] and "Péndulo de hombro — 1 minuto · Mañana y noche" in planes[0]["whatsapp"]
    doc = http.get(f"/api/planes-ejercicios/{plan_id}/documento", headers=hp).json()
    assert doc["centro"]["nombre"] and doc["telefono"] == "600000001" and doc["lineas"][0]["orden"] == 1
    assert http.patch(f"/api/ejercicios/{eid}", headers=hp, json={"activo": False}).status_code == 200
    r = http.post("/api/clientes/1/ejercicios", headers=hp, json={"titulo": "Otra", "lineas": [{"ejercicio_id": eid}]})
    assert r.status_code == 400 and "retirado" in r.json()["detalle"]
    r = http.post("/api/clientes/1/ejercicios", headers=hp, json={
        "titulo": "Larga", "lineas": [{"ejercicio_id": eid}] * 16})
    assert r.status_code == 422
    # El enlace de WhatsApp que monta la pantalla lleva el texto tal cual (nada se envía solo).
    assert quote(planes[0]["whatsapp"])


# --- Demo completa ------------------------------------------------------------------------------------------------

def test_demo_completa_de_fisio():
    conn = db.abrir(":memory:")
    with tempfile.TemporaryDirectory() as carpeta:
        r = demo.crear_demo_completa(conn, "fisio", ahora=datetime(2027, 1, 13, 11, 30), carpeta_archivos=Path(carpeta))
    assert r["sector"] == "fisio" and r["clientes"] == 48
    contar = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    assert contar("SELECT COUNT(DISTINCT cliente_id) FROM historia_clinica") == contar(
        "SELECT COUNT(DISTINCT cliente_id) FROM cita")
    assert contar("SELECT COUNT(*) FROM nota_sesion WHERE dolor IS NOT NULL") > 100
    assert contar("SELECT COUNT(*) FROM ejercicio") >= 10 and contar("SELECT COUNT(*) FROM plan_ejercicios") >= 10
    assert contar("SELECT COUNT(*) FROM consentimiento WHERE plantilla = 'Punción seca'") >= 1
    # La escala de dolor baja con las sesiones en la mayoría de pacientes (se ve en la gráfica).
    bajan = 0
    for (cl,) in conn.execute("SELECT DISTINCT cliente_id FROM nota_sesion"):
        serie = [p["dolor"] for p in historia.evolucion_dolor(conn, cl)]
        bajan += len(serie) >= 2 and serie[-1] < serie[0]
    assert bajan >= 20
    # Algún paciente con alergia de verdad para que se vea el aviso en la agenda.
    assert contar("SELECT COUNT(*) FROM historia_clinica WHERE alergias = 'Látex'") >= 1
    conn.close()
