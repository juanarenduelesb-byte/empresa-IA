"""A1 (16/12/2026): perfil `alojamientos` activo, API y pantalla de unidades y reservas (AL7 y AL8).

Juan aprobó el 15/12 a las 23:27 añadir `alojamientos` a OFICIOS en la prueba de T1. Aquí se comprueba el perfil
(Dueño, Recepción y Limpieza, de la familia de oficios), la demo `--sector alojamientos` (A4, AP3) y la API con sus
permisos: recepción y el dueño apuntan reservas; las unidades y los datos del alojamiento los cambia el dueño; el
número de documento del titular no profesional (RD 933/2021, anexo I B.1.e) solo lo ve el dueño; Limpieza no ve
huéspedes, titulares ni importes. La salida no inclusiva es la de `DTEND` en RFC 5545, §3.6.1. Los plazos de 24 horas
de la ficha son los del art. 6.3 del RD 933/2021. Norma leída en el BOE el 14/12/2026 (ver
`servicios/oficios/alojamientos/normativa.md`). Todo inventado: «Apartamentos Ejemplo», documento 00000000T.
"""

from datetime import datetime
from pathlib import Path

import pytest
from centros import alojamientos as al
from centros import app as app_mod
from centros import db, demo, perfiles
from fastapi.testclient import TestClient

DIA = "2027-01-11"
AHORA = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}
WEB = Path(app_mod.__file__).parent / "web"


# --- Perfil -----------------------------------------------------------------------------------------------------

def test_perfil_alojamientos_es_de_oficios_con_dueno_recepcion_y_limpieza():
    p = perfiles.cargar("alojamientos")
    assert p.familia == "oficios"
    assert p.roles.model_dump() == {"admin": "Dueño", "recepcion": "Recepción", "profesional": "Limpieza"}
    assert {"unidades", "reservas"} <= set(p.modulos)
    assert not {"ordenes", "obras", "bonos", "comisiones"} & set(p.modulos)
    # El IVA de las estancias se cita con su artículo (Ley 37/1992, arts. 20.Uno.23.º e') y 91.Uno.2.2.º).
    assert "20.Uno.23.º e')" in p.nota_iva and "91.Uno.2.2.º" in p.nota_iva
    assert all(s.precio_ejemplo for s in p.servicios)


def test_el_primer_arranque_ofrece_alojamientos_en_oficios():
    conn = db.abrir(":memory:", hilos=True)
    est = TestClient(app_mod.crear_app(conn)).get("/api/estado").json()
    x = next(s for s in est["sectores"] if s["sector"] == "alojamientos")
    assert x["familia"] == "oficios" and x["roles"]["profesional"] == "Limpieza"


# --- API ----------------------------------------------------------------------------------------------------------

@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "alojamientos", ahora=AHORA)
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    yield conn, http, cab
    conn.close()


def _unidad_libre(http, cab, nombre="Prueba A1"):
    r = http.post("/api/unidades", headers=cab["admin"], json={"nombre": nombre, "tipo": "apartamento", "plazas": 3})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_la_demo_de_alojamientos_arranca_con_el_perfil(api):
    conn, http, cab = api
    r = http.get("/api/reservas?desde=2027-01-05&dias=14", headers=cab["recepcion"])
    assert r.status_code == 200
    d = r.json()
    assert len(d["unidades"]) == 6 and d["reservas"] and d["profesional"] is True
    assert 0 < d["noches_ocupadas"] <= d["noches_posibles"] == 14 * 6
    assert set(d["origenes"]) == set(al.ORIGENES)


def test_reserva_por_la_api_sin_solapes_con_la_salida_no_inclusiva(api):
    conn, http, cab = api
    uid = _unidad_libre(http, cab)
    rec = cab["recepcion"]
    datos = {"unidad_id": uid, "llegada": "2027-02-03", "salida": "2027-02-06", "viajeros": 2, "precio_cent": 30000,
             "origen": "directa", "fecha_contrato": DIA}
    r = http.post("/api/clientes/1/reservas", headers=rec, json=datos)
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    assert r.json()["noches"] == 3 and r.json()["numero"].startswith("RS-2027-")
    # RFC 5545, §3.6.1: DTEND no inclusivo. Del 6 al 8 cabe (la noche del 6 está libre); del 5 al 7, no.
    assert http.post("/api/clientes/2/reservas", headers=rec,
                     json={**datos, "llegada": "2027-02-06", "salida": "2027-02-08"}).status_code == 201
    r = http.post("/api/clientes/2/reservas", headers=rec,
                  json={**datos, "llegada": "2027-02-05", "salida": "2027-02-07"})
    assert r.status_code == 400 and "La salida no cuenta como noche" in r.json()["detalle"]
    # Más viajeros de los que caben, no.
    r = http.post("/api/clientes/3/reservas", headers=rec,
                  json={**datos, "llegada": "2027-03-01", "salida": "2027-03-02", "viajeros": 4})
    assert r.status_code == 400 and "caben 3" in r.json()["detalle"]
    # La ficha trae los dos plazos de 24 horas del art. 6.3 (a: reserva; b: llegada) y los solapes con plataformas.
    f = http.get(f"/api/reservas/{rid}", headers=rec).json()
    assert [p["articulo"] for p in f["plazos"]] == ["art. 6.3 a)", "art. 6.3 b)"]
    assert f["solapes"] == []
    # Cambiar deja su motivo en la historia; anular, también, y la unidad queda libre.
    r = http.patch(f"/api/reservas/{rid}", headers=rec, json={"viajeros": 3, "motivo": "Viene uno más"})
    assert r.status_code == 200 and r.json()["viajeros"] == 3
    assert r.json()["historia"][-1]["motivo"] == "Viene uno más" and r.json()["historia"][-1]["cambia"] == ["viajeros"]
    assert http.post(f"/api/reservas/{rid}/anular", headers=rec, json={"motivo": "Cancela"}).json()["estado"] \
        == "anulada"
    assert http.post("/api/clientes/2/reservas", headers=rec,
                     json={**datos, "llegada": "2027-02-04", "salida": "2027-02-06"}).status_code == 201
    # Ver la reserva deja rastro en los accesos de la ficha del titular.
    assert conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE cliente_id = 1").fetchone()[0] >= 3
    assert any(x["id"] == rid for x in http.get("/api/clientes/1/reservas", headers=rec).json()["reservas"])


def test_unidades_y_datos_del_alojamiento_los_cambia_el_dueno(api):
    conn, http, cab = api
    rec, dueno = cab["recepcion"], cab["admin"]
    assert http.post("/api/unidades", headers=rec, json={"nombre": "X", "tipo": "casa", "plazas": 2}).status_code == 403
    uid = _unidad_libre(http, cab)
    # Datos del inmueble del anexo I A.4.c (el demo es profesional): dirección, habitaciones e Internet.
    falta = {f["inciso"] for f in http.get("/api/unidades", headers=rec).json()["unidades"]
             if f["id"] == uid for f in f["faltan"]}
    assert falta == {"A.4.c"}
    assert http.patch(f"/api/unidades/{uid}", headers=rec, json={"plazas": 4}).status_code == 403
    r = http.patch(f"/api/unidades/{uid}", headers=dueno, json={"direccion": "Calle Inventada 1", "habitaciones": 1,
                                                                 "internet": True, "hora_llegada": None})
    assert r.status_code == 200 and r.json()["faltan"] == [] and r.json()["hora_llegada"] == "16:00"
    assert http.post(f"/api/unidades/{uid}/baja", headers=dueno, json={"motivo": "Se deja de alquilar"}).json()[
        "baja_fecha"] == DIA
    assert uid not in {u["id"] for u in http.get("/api/unidades", headers=rec).json()["unidades"]}
    # Datos del alojamiento: recepción los ve sin poder cambiarlos; pasar a no profesional pide B.1 (art. 5.4).
    assert http.get("/api/alojamiento", headers=rec).json()["faltan"] == []
    assert http.put("/api/alojamiento", headers=rec, json={"profesional": False}).status_code == 403
    r = http.put("/api/alojamiento", headers=dueno, json={"profesional": False, "nombre": "Titular", "apellido1":
                                                          "Inventado", "documento": "00000000-t"})
    assert r.status_code == 200
    assert r.json()["alojamiento"]["documento"] == "00000000T"
    assert {f["inciso"] for f in r.json()["faltan"]} >= {"B.1.d", "B.1.f", "B.1.h"}
    # El número de documento (B.1.e) va cifrado en la base y solo lo ve el dueño.
    guardado = conn.execute("SELECT documento_cifrado FROM alojamiento").fetchone()[0]
    assert guardado and "00000000T" not in str(guardado)
    assert http.get("/api/alojamiento", headers=rec).json()["alojamiento"]["documento"] is None


def test_limpieza_no_ve_huespedes_titulares_ni_importes(api):
    conn, http, cab = api
    limp = cab["profesional"]
    rid = conn.execute("SELECT id FROM reserva ORDER BY id LIMIT 1").fetchone()[0]
    for metodo, ruta in [("GET", "/api/reservas"), ("GET", f"/api/reservas/{rid}"), ("GET", "/api/clientes"),
                         ("GET", "/api/clientes/1/reservas"), ("GET", "/api/unidades"), ("GET", "/api/alojamiento"),
                         ("GET", "/api/caja"), ("POST", f"/api/reservas/{rid}/anular")]:
        r = http.request(metodo, ruta, headers=limp, json={"motivo": "x"} if metodo == "POST" else None)
        assert r.status_code == 403, (ruta, r.status_code)
    hoy = http.get("/api/hoy", headers=limp).json()
    assert hoy["caja"] is None and hoy["sin_cobrar"] is None and hoy["cumpleanos"] == []
    assert all(c["cliente"] == "Cita" and "telefono" not in c for c in hoy["citas"])
    citas = http.get(f"/api/agenda?dia={DIA}&vista=semana", headers=limp).json()["citas"]
    assert citas and all(c["cliente"] == "Cita" and "precio_cent" not in c and "telefono" not in c for c in citas)
    # El dueño sí ve a quién viene.
    assert any(c["cliente"] != "Cita" for c in http.get(f"/api/agenda?dia={DIA}&vista=semana",
                                                       headers=cab["admin"]).json()["citas"])


def test_la_pantalla_tiene_la_pestana_de_reservas_solo_para_recepcion_y_el_dueno():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert 'data-vista="reservas" hidden' in html
    assert 'data-vista="reservas"]\').hidden = !tieneModulo("reservas") || !esGestion()' in js
    assert "reservas: pintaReservas" in js and "function esLimpieza()" in js
    assert "RFC 5545, §3.6.1" in js and "art. 6.3" in js and "art. 5.4" in js

