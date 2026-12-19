"""A9 (19/12/2026): «Hoy» del alojamiento por rol (AP1).

Sin norma nueva: lo que se cita (RD 933/2021, arts. 4.2, 5.3 y 6.3 y anexo I) está leído en el BOE y copiado en
`servicios/oficios/alojamientos/normativa.md` (A0, A2, A6 y A8). Lo que se prueba es quién ve qué: el dueño y
recepción, los huéspedes, los partes y los importes; Limpieza, la unidad y sus limpiezas, sin viajeros ni importes
(AL15). Todo inventado (la demo de alojamientos y una reserva de prueba).
"""

import json
from datetime import datetime
from pathlib import Path

import pytest
from centros import alojamientos as al
from centros import alojamientos_factura as af
from centros import app as app_mod
from centros import db, demo, hoy_alojamientos, perfiles
from centros.clientes import crear_cliente
from fastapi.testclient import TestClient

DIA = "2027-01-11"
AHORA = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}
WEB = Path(app_mod.__file__).parent / "web"


@pytest.fixture
def api(monkeypatch, tmp_path):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "alojamientos", ahora=AHORA)
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path / "archivos"))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    yield conn, http, cab
    conn.close()


def _hoy(http, cab, rol):
    r = http.get("/api/hoy", headers=cab[rol])
    assert r.status_code == 200, r.text
    return r.json()["alojamiento"]


def test_el_dueno_ve_llegadas_salidas_partes_firmas_e_importes(api):
    conn, http, cab = api
    t = _hoy(http, cab, "admin")
    assert t["rol"] == "dueno" and t["con_huespedes"] and t["con_importes"]
    # La demo: en el Ático sale una y llega otra hoy; la de hoy trae el parte completo sin firmar (art. 4.2).
    atico = next(x for x in t["llegadas"] if x["unidad"] == "Ático")
    # Aprobado por Juan, 19/12 (A12): la firma que falta cuenta en «Falta» (antes, faltan == 0).
    assert atico["faltan"] == 1 and atico["primera_falta"]["inciso"] == "art. 4.2"
    assert atico["firmas_pendientes"] == 1 and atico["titular"] and atico["numero"]
    assert atico["llegada_apuntada"] is False and atico["unidad_estado"] == "ocupada"  # el de antes sale a las 11:00
    # Una llegada con el parte incompleto dice cuántos datos faltan y el primero con su inciso del anexo I.
    incompleta = next(x for x in t["llegadas"] if x["faltan"] and x["unidad"] != "Ático")
    assert incompleta["primera_falta"]["inciso"].startswith(("A.", "B."))
    assert {x["unidad"] for x in t["salidas"]} >= {"Ático"}
    assert all(x["limpieza"] and "persona" in x["limpieza"] and "factura" in x for x in t["salidas"])
    assert t["firmas"] and any(f["reserva_id"] == atico["reserva_id"] for f in t["firmas"])
    assert t["comunicar"]["vencidos"] >= 1  # la estancia vencida de la demo (art. 6.3 b)
    assert t["partes_incompletos"] >= 1 and t["resenas"] >= 1
    assert t["total_unidades"] == 6 and 0 < t["mes"]["noches_ocupadas"] <= t["mes"]["noches_posibles"]
    assert t["mes"]["vendido_cent"] > 0
    # Solo el dueño: los partes que se proponen bloquear (AL12, art. 5.3). En la demo, ninguno todavía.
    assert t["conservacion"] == 0


def test_recepcion_lo_ve_todo_menos_la_conservacion(api):
    conn, http, cab = api
    t = _hoy(http, cab, "recepcion")
    assert t["rol"] == "recepcion" and t["con_importes"] and "conservacion" not in t
    assert t["llegadas"] and all("titular" in x for x in t["llegadas"])


def test_limpieza_ve_la_unidad_y_no_los_viajeros_ni_importes(api):
    conn, http, cab = api
    hoy = http.get("/api/hoy", headers=cab["profesional"]).json()
    t = hoy["alojamiento"]
    assert t["rol"] == "limpieza" and not t["con_huespedes"] and not t["con_importes"]
    assert t["llegadas"] and t["salidas"] and t["unidades"]
    texto = json.dumps(t, ensure_ascii=False)
    for clave in ("titular", "numero", "reserva_id", "origen_texto", "precio_cent", "vendido_cent", "factura",
                  "comunicar", "firmas", "sin_factura", "faltan", "conservacion", "resenas"):
        assert f'"{clave}"' not in texto, clave
    # Ningún nombre de huésped (los titulares de las reservas) en lo que recibe.
    for (nombre,) in conn.execute("SELECT DISTINCT c.nombre || ' ' || c.apellidos FROM reserva r"
                                  " JOIN cliente c ON c.id = r.cliente_id"):
        assert nombre not in texto
    # Las limpiezas: no ve quién lleva las de otra persona, y solo puede abrir las suyas o las libres.
    for x in t["salidas"]:
        assert "persona" not in x["limpieza"]
        assert ("id" in x["limpieza"]) == (x["limpieza"]["mia"] or x["limpieza"]["libre"])
    yo = conn.execute("SELECT id FROM persona WHERE rol = 'profesional' ORDER BY id").fetchone()[0]
    assert all(x["persona_id"] in (None, yo) for x in t["limpiezas"])
    assert all("reserva" not in x for x in t["limpiezas"])
    assert hoy["caja"] is None and hoy["sin_cobrar"] is None


def test_otro_dia_no_trae_el_hoy_del_alojamiento_y_otros_perfiles_tampoco(api, monkeypatch):
    conn, http, cab = api
    assert http.get("/api/hoy?dia=2027-01-12", headers=cab["admin"]).json()["alojamiento"] is None
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(c, "peluqueria", ahora=AHORA)
    h2 = TestClient(app_mod.crear_app(c))
    p = c.execute("SELECT id, nombre FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()
    tok = h2.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
    assert h2.get("/api/hoy", headers={"Authorization": "Bearer " + tok}).json()["alojamiento"] is None


def test_lo_facturado_sale_de_sin_factura_y_la_salida_dice_su_factura(api):
    conn, http, cab = api
    t = _hoy(http, cab, "admin")
    assert t["sin_factura_dias"] == 7 and t["sin_factura"]
    assert all(DIA >= x["salida"] > "2027-01-04" for x in t["sin_factura"])
    x = next(x for x in t["sin_factura"] if x["precio_cent"] <= af.MAX_SIMPLIFICADA_CENT)
    duena = conn.execute("SELECT id FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()[0]
    af.emitir(conn, x["reserva_id"], duena, af.propuesta(conn, x["reserva_id"])["regimen"], momento=AHORA)
    t2 = _hoy(http, cab, "admin")
    assert x["reserva_id"] not in {y["reserva_id"] for y in t2["sin_factura"]}
    if x["salida"] == DIA:
        assert next(y for y in t2["salidas"] if y["reserva_id"] == x["reserva_id"])["factura"]


def test_lo_vendido_del_mes_reparte_el_precio_por_noches():
    conn = db.abrir(":memory:")
    perfiles.iniciar_centro(conn, "peluqueria", "Apartamentos Ejemplo (inventados)",
                            [perfiles.PersonaAlta(nombre="Dueña Inventada", rol="admin", pin="2580")])
    al.guardar_alojamiento(conn, {"profesional": True}, 1, AHORA)
    uid = al.crear_unidad(conn, {"nombre": "Ático", "tipo": "apartamento", "plazas": 4}, AHORA)
    cid = crear_cliente(conn, "Lucía", "García Inventada", telefono="600000901")
    # Tres noches, dos en enero (30 y 31) y una en febrero: de 300 €, 200 € son de enero.
    al.crear_reserva(conn, cid, {"unidad_id": uid, "llegada": "2027-01-30", "salida": "2027-02-02", "viajeros": 2,
                                 "precio_cent": 30000, "origen": "directa"}, 1, AHORA)
    t = hoy_alojamientos.resumen(conn, AHORA, "admin", 1)
    assert t["mes"] == {"mes": "2027-01", "noches_ocupadas": 2, "noches_posibles": 31, "vendido_cent": 20000}
    assert t["llegadas"] == [] and t["salidas"] == [] and t["ocupadas_esta_noche"] == 0
    # Cualquier rol que no sea el dueño ni recepción, como Limpieza: sin importes.
    assert "vendido_cent" not in hoy_alojamientos.resumen(conn, AHORA, "otro", None)["mes"]
    assert hoy_alojamientos.rol_de("otro") == "limpieza"


def test_la_pantalla_hoy_del_alojamiento():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert "function pintaHoyAlojamiento(" in js
    assert "if (r.alojamiento) return pintaHoyAlojamiento(r, filas, avisos, kpi);" in js
    # La tarjeta «Para hoy» (A5) sigue: lo que vence del art. 6.3, partes incompletos y solapes.
    assert 'tieneModulo("reservas") && esGestion() ? bloqueAvisosAlojamiento(' in js
    a = js.index("function pintaHoyAlojamiento(")
    cuerpo = js[a:js.index("// ---------- clases (fit", a)]
    for cita in ("art. 4.2", "art. 5.3", "art. 6.3", "pregunta 20.e"):
        assert cita in cuerpo, cita
