"""D6 (07/12): arreglos de la auditoría de las noches 4 y 5 (siete sectores).

El recorrido con Playwright (tres roles, 1440 y 820) no dio errores de página ni textos rotos; a ojo salieron
incoherencias de la demo y dos huecos del programa:
- la demo ponía al mismo cliente en dos citas a la vez con dos profesionales (en los siete sectores) y, en
  psicología, a un paciente en tres sesiones la misma mañana;
- en veterinaria, el animal de baja («Fallecido») era el único del último cliente y se quedaba con todas sus
  citas, también las de después de morir, una cirugía y su autorización firmada;
- el programa no decía nada al dar cita a quien ya tiene otra a esa hora, ni al dar de baja un animal con citas
  pendientes. Ahora avisa (no bloquea: en peluquería puede ser a propósito).
Todo inventado.
"""
from datetime import date, datetime

import pytest
from centros import agenda, animales, db, demo, perfiles
from centros import app as app_mod
from fastapi.testclient import TestClient

AHORA = datetime(2026, 12, 7, 0, 50)  # de madrugada, como la tanda que lo encontró
DIA = "2027-01-11"  # lunes
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


def _demo(sector, ahora=AHORA):
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, sector, ahora=ahora)
    return conn


@pytest.mark.parametrize("sector", perfiles.sectores())
def test_demo_nadie_en_dos_citas_a_la_vez(sector):
    conn = _demo(sector)
    solapes = conn.execute(
        "SELECT a.id, b.id FROM cita a JOIN cita b ON a.cliente_id = b.cliente_id AND a.id < b.id"
        " WHERE a.estado != 'anulada' AND b.estado != 'anulada' AND a.inicio < b.fin AND b.inicio < a.fin").fetchall()
    assert not solapes
    if sector in ("fisio", "dental", "psicologia", "nutricion", "veterinaria"):
        mismo_dia = conn.execute(
            "SELECT COUNT(*) FROM cita a JOIN cita b ON a.cliente_id = b.cliente_id AND a.id < b.id"
            " WHERE a.estado != 'anulada' AND b.estado != 'anulada'"
            " AND substr(a.inicio, 1, 10) = substr(b.inicio, 1, 10)").fetchone()[0]
        assert mismo_dia == 0  # un paciente no va a dos sesiones el mismo día


@pytest.mark.parametrize("ahora", [AHORA, datetime(2026, 12, 7, 11, 0), datetime(2026, 12, 9, 19, 30)])
def test_demo_veterinaria_el_animal_de_baja_no_tiene_citas_despues(ahora):
    conn = _demo("veterinaria", ahora)
    baja = conn.execute("SELECT id, cliente_id, baja_fecha FROM animal WHERE baja IS NOT NULL").fetchall()
    assert len(baja) == 1
    a = baja[0]
    assert not conn.execute("SELECT 1 FROM cita WHERE animal_id = ? AND inicio >= ?",
                            (a["id"], a["baja_fecha"])).fetchone()
    # Su dueño sigue viniendo con su otro animal.
    otros = conn.execute("SELECT id FROM animal WHERE cliente_id = ? AND baja IS NULL", (a["cliente_id"],)).fetchall()
    assert otros


def test_fallecida_en_femenino():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "veterinaria", hoy=date.fromisoformat(DIA))
    cl = conn.execute("SELECT id FROM cliente ORDER BY id").fetchone()["id"]
    aid = animales.crear(conn, cl, {"nombre": "Kira", "especie": "perro", "sexo": "hembra"},
                         momento=datetime(2027, 1, 11, 10, 0))
    animales.cambiar(conn, aid, {"baja": "fallecido"}, date(2027, 1, 11))
    datos = next(x for x in animales.de_cliente(conn, cl, date(2027, 1, 11)) if x["id"] == aid)
    assert datos["baja_texto"] == "Fallecida"


@pytest.fixture
def http(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "peluqueria", hoy=date.fromisoformat(DIA))
    cliente = TestClient(app_mod.crear_app(conn))
    yo = conn.execute("SELECT id, nombre FROM persona WHERE rol = 'recepcion'").fetchone()
    tok = cliente.post("/api/sesion", json={"persona_id": yo["id"], "pin": PINES[yo["nombre"]]}).json()["token"]
    yield conn, cliente, {"Authorization": "Bearer " + tok}
    conn.close()


def test_avisa_si_el_cliente_ya_tiene_otra_cita_a_esa_hora(http):
    conn, cliente, cab = http
    pros = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    serv = conn.execute("SELECT id FROM servicio WHERE activo = 1 ORDER BY id").fetchone()["id"]
    cl = conn.execute("SELECT id, nombre FROM cliente ORDER BY id DESC").fetchone()
    salas = [f["id"] for f in conn.execute("SELECT id FROM sala ORDER BY id")]
    r1 = cliente.post("/api/citas", headers=cab, json={
        "cliente_id": cl["id"], "persona_id": pros[0], "sala_id": salas[0], "servicio_id": serv,
        "inicio": f"{DIA}T17:00"})
    assert r1.status_code == 201 and r1.json()["aviso"] is None, r1.text
    r2 = cliente.post("/api/citas", headers=cab, json={
        "cliente_id": cl["id"], "persona_id": pros[1], "sala_id": salas[1], "servicio_id": serv,
        "inicio": f"{DIA}T17:00"})
    assert r2.status_code == 201  # no se prohíbe: manicura mientras actúa el tinte
    assert cl["nombre"] in r2.json()["aviso"] and "17:00" in r2.json()["aviso"]
    # Al moverla a otra hora, ya no coincide.
    r3 = cliente.patch(f"/api/citas/{r2.json()['id']}", headers=cab, json={"inicio": f"{DIA}T18:30"})
    assert r3.status_code == 200 and r3.json()["aviso"] is None
    r4 = cliente.patch(f"/api/citas/{r2.json()['id']}", headers=cab, json={"inicio": f"{DIA}T17:00"})
    assert r4.json()["aviso"]
    # Una anulada no cuenta.
    agenda.anular_cita(conn, r1.json()["id"])
    assert agenda.coincide_cliente(conn, r2.json()["id"]) is None


def test_veterinaria_cuenta_el_animal_no_el_dueno():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "veterinaria", hoy=date.fromisoformat(DIA))
    cl = conn.execute("SELECT id FROM cliente ORDER BY id").fetchone()["id"]
    momento = datetime(2027, 1, 11, 8, 0)
    luna = animales.crear(conn, cl, {"nombre": "Luna", "especie": "perro"}, momento=momento)
    coco = animales.crear(conn, cl, {"nombre": "Coco", "especie": "gato"}, momento=momento)
    pros = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    serv = conn.execute("SELECT id FROM servicio WHERE nombre = 'Consulta'").fetchone()["id"]
    salas = [f["id"] for f in conn.execute("SELECT id FROM sala WHERE quirofano = 0 ORDER BY id")]
    a = agenda.crear_cita(conn, cl, pros[0], serv, f"{DIA}T17:00", sala_id=salas[0], animal_id=luna)
    b = agenda.crear_cita(conn, cl, pros[1], serv, f"{DIA}T17:00", sala_id=salas[1], animal_id=coco)
    assert agenda.coincide_cliente(conn, b) is None  # dos animales del mismo dueño, a la vez: normal
    agenda.mover_cita(conn, b, f"{DIA}T18:00")
    c = agenda.crear_cita(conn, cl, pros[1], serv, f"{DIA}T17:00", sala_id=salas[1], animal_id=luna)
    assert "Luna" in agenda.coincide_cliente(conn, c)
    assert agenda.coincide_cliente(conn, a)


def test_baja_con_citas_pendientes_lo_dice(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "veterinaria", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn))
    yo = conn.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    cab = {"Authorization": "Bearer " + http.post("/api/sesion", json={"persona_id": yo["id"],
                                                                       "pin": PINES[yo["nombre"]]}).json()["token"]}
    cl = conn.execute("SELECT id FROM cliente ORDER BY id").fetchone()["id"]
    luna = animales.crear(conn, cl, {"nombre": "Luna", "especie": "perro"}, momento=datetime(2027, 1, 11, 8, 0))
    pro = conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id").fetchone()["id"]
    serv = conn.execute("SELECT id FROM servicio WHERE nombre = 'Consulta'").fetchone()["id"]
    sala = conn.execute("SELECT id FROM sala WHERE quirofano = 0 ORDER BY id").fetchone()["id"]
    cita = agenda.crear_cita(conn, cl, pro, serv, "2027-01-13T17:00", sala_id=sala, animal_id=luna)
    r = http.patch(f"/api/animales/{luna}", headers=cab, json={"baja": "no_viene"})
    assert r.status_code == 200, r.text
    assert [x["id"] for x in r.json()["citas_pendientes"]] == [cita]
    assert conn.execute("SELECT estado FROM cita WHERE id = ?", (cita,)).fetchone()["estado"] == "pendiente"
    r = http.patch(f"/api/animales/{luna}", headers=cab, json={"notas": "Texto inventado"})
    assert r.json()["citas_pendientes"] == []


def test_pantalla_avisa_y_no_anuncia_dosis_de_un_animal_de_baja():
    from pathlib import Path

    js = (Path(__file__).resolve().parents[2] / "servicios/clinicas-y-centros/programa/centros/web/app.js").read_text(
        encoding="utf-8")
    # cita nueva, cita movida y cita desde la lista de espera enseñan el aviso (repaso del 07/12, en ámbar)
    assert js.count("r.aviso].filter(Boolean)") == 3
    assert "De baja: ya no se le avisa de ninguna dosis." in js
    assert 'esClinico() && !a.baja ? h("button", { type: "button", class: "pequeno", onclick: () => dialogoPeso(' in js
    assert "res.citas_pendientes" in js
