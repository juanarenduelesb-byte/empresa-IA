"""Pantalla «Hoy», llegada y «no vino», cobro repartido y demo completa del programa de centros. Todo inventado."""

from datetime import datetime

import pytest
from centros import agenda, db, demo
from centros import app as app_mod
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

AHORA = datetime(2027, 1, 13, 12, 30)  # miércoles, a media mañana
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}


@pytest.fixture
def centro():
    conn = db.abrir(":memory:", hilos=True)
    r = demo.crear_demo_completa(conn, "peluqueria", ahora=AHORA)
    http = TestClient(app_mod.crear_app(conn))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    tok = http.post("/api/sesion", json={"persona_id": ids["Sara Pons"], "pin": PINES["Sara Pons"]}).json()["token"]
    yield conn, http, {"Authorization": "Bearer " + tok}, r
    conn.close()


@pytest.mark.parametrize("sector", ["peluqueria", "estetica", "dental"])
def test_demo_completa_llena_semanas_de_actividad(sector):
    conn = db.abrir(":memory:")
    r = demo.crear_demo_completa(conn, sector, ahora=AHORA)
    assert r["clientes"] == 48 and r["citas"] > 200
    assert conn.execute("SELECT COUNT(*) FROM ticket").fetchone()[0] > 150
    assert conn.execute("SELECT COUNT(*) FROM cita WHERE estado = 'pendiente' AND inicio > ?",
                        (AHORA.isoformat(),)).fetchone()[0] > 20
    assert conn.execute("SELECT COUNT(*) FROM bono").fetchone()[0] == 4
    assert conn.execute("SELECT COUNT(*) FROM producto WHERE stock <= stock_minimo").fetchone()[0] >= 1
    nombres = {f[0] for f in conn.execute("SELECT nombre FROM persona")}
    assert {"Laura Méndez", "Sara Pons"} <= nombres


def test_demo_completa_es_reproducible():
    a, b = db.abrir(":memory:"), db.abrir(":memory:")
    demo.crear_demo_completa(a, "peluqueria", ahora=AHORA)
    demo.crear_demo_completa(b, "peluqueria", ahora=AHORA)
    q = "SELECT cliente_id, persona_id, servicio_id, inicio, estado FROM cita ORDER BY id"
    assert [tuple(x) for x in a.execute(q)] == [tuple(x) for x in b.execute(q)]


def test_hoy_resume_el_dia(centro):
    conn, http, cab, _ = centro
    r = http.get("/api/hoy?dia=2027-01-13", headers=cab).json()
    assert r["total_citas"] == len(r["citas"]) > 0
    assert r["atendidas"] == sum(1 for c in r["citas"] if c["estado"] == "hecha")
    assert r["caja"]["total_cent"] > 0
    assert len(r["cumpleanos"]) == 2
    assert any(p["stock"] <= p["stock_minimo"] for p in r["stock_bajo"])
    # Hay una cita con la llegada marcada y sin cobrar: aparece en «por cobrar».
    assert any(c["llego_en"] and not c["cobrada"] for c in r["sin_cobrar"])
    assert all(not c["cobrada"] for c in r["sin_cobrar"])


def test_hoy_pide_sesion(centro):
    _, http, _, _ = centro
    assert http.get("/api/hoy").status_code == 401


def _pendiente(conn):
    return conn.execute("SELECT id FROM cita WHERE estado = 'pendiente' AND llego_en IS NULL ORDER BY inicio DESC"
                        " LIMIT 1").fetchone()["id"]


def test_llegada_y_no_vino(centro):
    conn, http, cab, _ = centro
    cita = _pendiente(conn)
    assert http.post(f"/api/citas/{cita}/llegada", headers=cab).status_code == 200
    hora = conn.execute("SELECT llego_en FROM cita WHERE id = ?", (cita,)).fetchone()["llego_en"]
    assert hora
    # Marcar otra vez no cambia la hora; «no vino» ya no se puede.
    assert http.post(f"/api/citas/{cita}/llegada", headers=cab).status_code == 200
    assert conn.execute("SELECT llego_en FROM cita WHERE id = ?", (cita,)).fetchone()["llego_en"] == hora
    assert http.post(f"/api/citas/{cita}/no_vino", headers=cab).status_code == 400
    otra = _pendiente(conn)
    assert http.post(f"/api/citas/{otra}/no_vino", headers=cab).status_code == 200
    assert conn.execute("SELECT estado FROM cita WHERE id = ?", (otra,)).fetchone()["estado"] == "no_vino"
    with pytest.raises(DatoNoValido):
        agenda.marcar_llegada(conn, otra, "2027-01-13T12:00")


def test_cobro_repartido_entre_formas_de_pago(centro):
    conn, http, cab, _ = centro
    serv = conn.execute("SELECT id, precio_cent FROM servicio WHERE precio_cent > 1000 ORDER BY id").fetchone()
    mitad = serv["precio_cent"] // 2
    cuerpo = {"lineas": [{"tipo": "servicio", "ref_id": serv["id"], "cantidad": 1}],
              "pagos": [{"forma": "tarjeta", "importe_cent": mitad},
                        {"forma": "efectivo", "importe_cent": serv["precio_cent"] - mitad}],
              "momento": "2027-01-13T12:40"}
    r = http.post("/api/cobros", json=cuerpo, headers=cab)
    assert r.status_code == 201, r.text
    assert sorted(p["forma"] for p in r.json()["pagos"]) == ["efectivo", "tarjeta"]
    cuerpo["pagos"][1]["importe_cent"] -= 1  # no cuadra
    assert http.post("/api/cobros", json=cuerpo, headers=cab).status_code == 400
