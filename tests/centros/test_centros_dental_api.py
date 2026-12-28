"""API de Dental (C4) con TestClient: odontograma, plan y presupuesto, permisos por rol, módulos por sector,
registro de accesos y avisos de alergias y anticoagulantes en la agenda. Clínica inventada de la demo."""

from datetime import date

import pytest
from centros import app as app_mod
from centros import db, demo
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


def montar(sector):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}

    def entrar(nombre):
        r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    return conn, http, entrar


@pytest.fixture
def dental():
    conn, http, entrar = montar("dental")
    yield conn, http, entrar
    conn.close()


def _servicio(conn, nombre):
    return conn.execute("SELECT id FROM servicio WHERE nombre = ?", (nombre,)).fetchone()["id"]


def test_sin_sesion_nada(dental):
    _, http, _ = dental
    for ruta in ("/api/odontograma/leyenda", "/api/clientes/1/odontograma", "/api/clientes/1/planes",
                 "/api/planes/1"):
        assert http.get(ruta).status_code == 401, ruta
    assert http.post("/api/clientes/1/odontograma", json={"pieza": 11, "estado": "ausente"}).status_code == 401


def test_modulos_dentales_solo_en_dental():
    conn, http, entrar = montar("peluqueria")
    h = entrar("Profesional Uno")
    assert http.get("/api/clientes/1/odontograma", headers=h).status_code == 403
    assert http.get("/api/clientes/1/planes", headers=h).status_code == 403
    assert http.post("/api/clientes/1/planes", json={"titulo": "x"}, headers=h).status_code == 403
    conn.close()


def test_odontograma_por_api_y_registro_de_accesos(dental):
    conn, http, entrar = dental
    prof, recep, admin = entrar("Profesional Uno"), entrar("Recepción Demo"), entrar("Admin Demo")
    leyenda = http.get("/api/odontograma/leyenda", headers=prof).json()
    assert len(leyenda["permanentes"]) == 32 and len(leyenda["temporales"]) == 20
    r = http.post("/api/clientes/1/odontograma", json={"pieza": 26, "cara": "D", "estado": "caries"}, headers=prof)
    assert r.status_code == 201, r.text
    assert http.post("/api/clientes/1/odontograma", json={"pieza": 26, "cara": "D", "estado": "caries"},
                     headers=recep).status_code == 403  # recepción ve, no anota
    assert http.post("/api/clientes/1/odontograma", json={"pieza": 29, "estado": "ausente"},
                     headers=prof).status_code == 400
    assert http.post("/api/clientes/99/odontograma", json={"pieza": 11, "estado": "ausente"},
                     headers=prof).status_code == 404
    v = http.get("/api/clientes/1/odontograma", headers=recep).json()
    assert v["piezas"]["26"]["caras"] == {"D": "caries"} and v["historial"][0]["persona"] == "Profesional Uno"
    accesos = http.get("/api/clientes/1/accesos", headers=admin).json()["accesos"]
    acciones = {(a["persona"], a["accion"]) for a in accesos}
    assert ("Profesional Uno", "cambiar") in acciones and ("Recepción Demo", "ver") in acciones


@pytest.mark.usefixtures("lunes_a_las_ocho")
def test_plan_completo_por_api(dental):
    conn, http, entrar = dental
    prof, recep = entrar("Profesional Uno"), entrar("Recepción Demo")
    assert http.post("/api/clientes/1/planes", json={"titulo": "x"}, headers=recep).status_code == 403
    plan = http.post("/api/clientes/1/planes", json={"titulo": "Plan inventado"}, headers=prof).json()
    pid = plan["id"]
    empaste, blanq = _servicio(conn, "Empaste"), _servicio(conn, "Blanqueamiento")
    r = http.post(f"/api/planes/{pid}/lineas", json={"servicio_id": empaste, "pieza": 36, "cara": "O"}, headers=prof)
    assert r.status_code == 201, r.text
    r = http.post(f"/api/planes/{pid}/lineas", json={"servicio_id": blanq, "fase": 2}, headers=prof)
    lineas = r.json()["lineas"]
    assert [ln["exento_iva"] for ln in lineas] == [True, False]
    assert http.post(f"/api/planes/{pid}/lineas", json={"servicio_id": empaste}, headers=recep).status_code == 403
    # Recepción presenta el presupuesto y registra lo que acepta el cliente.
    r = http.post(f"/api/planes/{pid}/presentar", json={"dia": DIA}, headers=recep)
    assert r.status_code == 201 and r.json()["presupuesto_numero"] == "P2027-00001"
    assert http.post(f"/api/planes/{pid}/lineas", json={"servicio_id": empaste}, headers=prof).status_code == 400
    assert http.delete(f"/api/planes/lineas/{lineas[0]['id']}", headers=prof).status_code == 400
    assert http.post(f"/api/planes/{pid}/decidir", json={"aceptadas": [lineas[0]["id"]], "rechazar": True},
                     headers=recep).status_code == 400
    r = http.post(f"/api/planes/{pid}/decidir", json={"aceptadas": [lineas[0]["id"]]}, headers=recep)
    assert r.status_code == 201 and r.json()["sumas_cent"]["pendiente"] == 6000
    # Marcar hecho es del profesional, y anota el odontograma.
    hecha = f"/api/planes/lineas/{lineas[0]['id']}/hecha"
    assert http.post(hecha, json={}, headers=recep).status_code == 403
    r = http.post(hecha, json={"estado_odontograma": "obturacion"}, headers=prof)
    assert r.status_code == 201 and r.json()["estado"] == "terminado"
    assert http.get("/api/clientes/1/odontograma", headers=prof).json()["piezas"]["36"]["caras"] == {"O": "obturacion"}
    lista = http.get("/api/clientes/1/planes", headers=recep).json()["planes"]
    assert lista[0]["estado"] == "terminado" and lista[0]["pendiente_cent"] == 0
    assert http.get("/api/planes/999", headers=prof).status_code == 404


def test_rechazar_por_api(dental):
    conn, http, entrar = dental
    prof = entrar("Profesional Uno")
    pid = http.post("/api/clientes/2/planes", json={"titulo": "Otro"}, headers=prof).json()["id"]
    http.post(f"/api/planes/{pid}/lineas", json={"servicio_id": _servicio(conn, "Implante"), "pieza": 46},
              headers=prof)
    http.post(f"/api/planes/{pid}/presentar", json={"dia": DIA}, headers=prof)
    r = http.post(f"/api/planes/{pid}/decidir", json={"rechazar": True}, headers=prof)
    assert r.json()["estado"] == "rechazado"


def test_agenda_avisa_de_alergias_y_anticoagulantes(dental):
    conn, http, entrar = dental
    recep = entrar("Recepción Demo")
    cita = conn.execute("SELECT cliente_id, substr(inicio, 1, 10) AS dia FROM cita ORDER BY id").fetchone()
    r = http.patch(f"/api/clientes/{cita['cliente_id']}", headers=recep,
                   json={"ficha": {"alergias": "Alergia inventada B", "anticoagulantes": True}})
    assert r.status_code == 200, r.text
    citas = http.get(f"/api/agenda?dia={cita['dia']}", headers=recep).json()["citas"]
    por_cliente = {c["cliente_id"]: c for c in citas}
    assert por_cliente[cita["cliente_id"]]["alertas"] == ["Alergias: Alergia inventada B", "Toma anticoagulantes"]
    assert all("ficha" not in c for c in citas)  # la ficha entera no sale en la agenda
    assert all(c["alertas"] == [] for c in citas if c["cliente_id"] != cita["cliente_id"])


def test_catalogo_lleva_la_exencion_y_la_nota(dental):
    _, http, entrar = dental
    cat = http.get("/api/catalogo", headers=entrar("Admin Demo")).json()
    assert {s["nombre"]: s["exento_iva"] for s in cat["servicios"]}["Blanqueamiento"] == 0
    assert "asesor fiscal" in cat["perfil"]["nota_iva"]
    assert "odontograma" in cat["perfil"]["modulos"]


def test_plantillas_dentales_en_borrador(dental):
    _, http, entrar = dental
    r = http.get("/api/consentimientos/plantillas", headers=entrar("Profesional Uno")).json()
    assert {"Extracción", "Implante", "Endodoncia", "Blanqueamiento"} <= {p["nombre"] for p in r["plantillas"]}
    assert r["sin_texto"] == [] and "BORRADOR" in r["aviso"]
