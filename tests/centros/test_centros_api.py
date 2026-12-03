"""API e interfaz del programa de centros (C2) con TestClient. Todo inventado."""

import pytest
from centros import app as app_mod
from centros import db, demo
from centros.__main__ import host_para
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


class Reloj:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def reloj():
    return Reloj()


@pytest.fixture
def conn():
    c = db.abrir(":memory:", hilos=True)
    yield c
    c.close()


@pytest.fixture
def cliente_http(conn, reloj):
    return TestClient(app_mod.crear_app(conn, reloj=reloj))


@pytest.fixture
def centro(conn, cliente_http):
    """Centro de la demo (peluquería) con el día de las citas fijado en un lunes de 2027."""
    from datetime import date

    demo.crear_demo(conn, "peluqueria", hoy=date.fromisoformat(DIA))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    return cliente_http, ids


def entrar(http, ids, nombre):
    r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


# --- Arranque y entrada ---


def test_primer_arranque_una_sola_vez(cliente_http):
    est = cliente_http.get("/api/estado").json()
    assert est["iniciado"] is False
    assert {s["sector"] for s in est["sectores"]} >= {"peluqueria", "estetica", "dental"}
    alta = {"sector": "dental", "nombre": "Clínica Inventada", "equipo": [
        {"nombre": "Admin Prueba", "rol": "admin", "pin": "4821", "tiene_agenda": False},
        {"nombre": "Doctora Prueba", "rol": "profesional", "pin": "5937"}]}
    assert cliente_http.post("/api/arranque", json=alta).status_code == 201
    est = cliente_http.get("/api/estado").json()
    assert est["iniciado"] and est["centro"]["sector"] == "dental"
    assert "pin" not in str(est["equipo"]) and "hash" not in str(est["equipo"])
    # Un segundo arranque no puede pisar el centro ni su equipo.
    assert cliente_http.post("/api/arranque", json=alta).status_code == 403


def test_arranque_con_pin_trivial_no_deja_nada(cliente_http, conn):
    alta = {"sector": "peluqueria", "nombre": "X", "equipo": [{"nombre": "A", "rol": "admin", "pin": "1234"}]}
    r = cliente_http.post("/api/arranque", json=alta)
    assert r.status_code == 400 and "PIN" in r.json()["detalle"]
    assert conn.execute("SELECT COUNT(*) FROM centro").fetchone()[0] == 0


def test_sin_sesion_no_hay_datos(centro):
    http, _ = centro
    for ruta in ("/api/catalogo", f"/api/agenda?dia={DIA}", "/api/clientes", "/api/clientes/1", "/api/caja"):
        assert http.get(ruta).status_code == 401, ruta
    assert http.get("/api/catalogo", headers={"Authorization": "Bearer inventado"}).status_code == 401


def test_pin_incorrecto_y_bloqueo_por_intentos(centro, reloj):
    http, ids = centro
    persona = ids["Profesional Uno"]
    for _ in range(app_mod.MAX_INTENTOS):
        assert http.post("/api/sesion", json={"persona_id": persona, "pin": "9999"}).status_code == 401
    # Bloqueado: ni con el PIN bueno.
    r = http.post("/api/sesion", json={"persona_id": persona, "pin": PINES["Profesional Uno"]})
    assert r.status_code == 429
    reloj.t += app_mod.BLOQUEO_S + 1
    assert http.post("/api/sesion", json={"persona_id": persona, "pin": PINES["Profesional Uno"]}).status_code == 200


def test_bloqueo_por_dispositivo_aunque_cambie_de_persona(centro):
    http, ids = centro
    otras = [ids["Admin Demo"], ids["Recepción Demo"], ids["Profesional Dos"]]
    for i in range(app_mod.MAX_INTENTOS):
        http.post("/api/sesion", json={"persona_id": otras[i % 3], "pin": "9999"})
    r = http.post("/api/sesion", json={"persona_id": ids["Profesional Uno"], "pin": PINES["Profesional Uno"]})
    assert r.status_code == 429


def test_sesion_caduca_por_inactividad_y_salir(centro, reloj):
    http, ids = centro
    cab = entrar(http, ids, "Recepción Demo")
    assert http.get("/api/catalogo", headers=cab).status_code == 200
    reloj.t += app_mod.INACTIVIDAD_S + 1
    assert http.get("/api/catalogo", headers=cab).status_code == 401
    cab = entrar(http, ids, "Recepción Demo")
    assert http.delete("/api/sesion", headers=cab).status_code == 200
    assert http.get("/api/catalogo", headers=cab).status_code == 401


def test_catalogo_no_expone_pin(centro):
    http, ids = centro
    cat = http.get("/api/catalogo", headers=entrar(http, ids, "Profesional Uno")).json()
    assert cat["perfil"]["sala"]["singular"] == "puesto"
    assert all("pin_hash" not in p for p in cat["personas"])
    assert all(s["precio_ejemplo"] == 1 for s in cat["servicios"])


# --- Agenda ---


def _servicio(http, cab, nombre):
    return next(s for s in http.get("/api/catalogo", headers=cab).json()["servicios"] if s["nombre"] == nombre)


def test_agenda_crear_solape_mover_y_anular(centro):
    http, ids = centro
    cab = entrar(http, ids, "Recepción Demo")
    ag = http.get(f"/api/agenda?dia={DIA}", headers=cab).json()
    assert ag["columnas_por"] == "persona" and len(ag["citas"]) == 4
    assert [t["abre"] for t in ag["tramos"]] == ["09:30", "16:00"]
    corte = _servicio(http, cab, "Corte de pelo")
    p1 = ids["Profesional Uno"]
    nueva = {"cliente_id": 5, "persona_id": p1, "servicio_id": corte["id"], "sala_id": 3, "inicio": f"{DIA}T17:00"}
    r = http.post("/api/citas", json=nueva, headers=cab)
    assert r.status_code == 201
    cita = r.json()["id"]
    # La misma persona a la misma hora: solape, con la cita que estorba.
    r = http.post("/api/citas", json={**nueva, "sala_id": 2, "cliente_id": 4}, headers=cab)
    assert r.status_code == 409 and r.json()["citas"] == [cita]
    # Fuera de horario.
    assert http.post("/api/citas", json={**nueva, "inicio": f"{DIA}T14:45"}, headers=cab).status_code == 400
    # Mover y anular.
    assert http.patch(f"/api/citas/{cita}", json={"inicio": f"{DIA}T18:00"}, headers=cab).status_code == 200
    citas = {c["id"]: c for c in http.get(f"/api/agenda?dia={DIA}", headers=cab).json()["citas"]}
    assert citas[cita]["inicio"] == f"{DIA}T18:00" and citas[cita]["fin"] == f"{DIA}T18:30"
    assert http.post(f"/api/citas/{cita}/anular", headers=cab).status_code == 200
    assert cita not in {c["id"] for c in http.get(f"/api/agenda?dia={DIA}", headers=cab).json()["citas"]}
    assert http.post(f"/api/citas/{cita}/anular", headers=cab).status_code == 400


def test_primer_hueco_por_la_api(centro):
    http, ids = centro
    cab = entrar(http, ids, "Recepción Demo")
    corte = _servicio(http, cab, "Corte de pelo")
    r = http.get(f"/api/hueco?servicio_id={corte['id']}&desde={DIA}T10:00&persona_id={ids['Profesional Uno']}",
                 headers=cab).json()["hueco"]
    assert r["inicio"] == f"{DIA}T10:30"  # a las 10:00 tiene la cita de la demo
    assert r["persona_id"] == ids["Profesional Uno"] and r["sala_id"] is not None


# --- Clientes ---


def test_ficha_valida_campos_del_perfil_y_registra_accesos(centro, conn):
    http, ids = centro
    cab = entrar(http, ids, "Profesional Uno")
    r = http.post("/api/clientes", json={"nombre": "Cliente Nuevo", "apellidos": "Inventado",
                                        "ficha": {"tipo_cabello": "liso"}}, headers=cab)
    assert r.status_code == 201
    cid = r.json()["id"]
    assert http.post("/api/clientes", json={"nombre": "Otro", "ficha": {"grupo_sanguineo": "A+"}},
                     headers=cab).status_code == 400
    assert http.patch(f"/api/clientes/{cid}", json={"ficha": {"prueba_alergia_fecha": "ayer"}},
                      headers=cab).status_code == 400
    assert http.patch(f"/api/clientes/{cid}", json={"avisos": "Alergia inventada",
                                                   "ficha": {"prueba_alergia_fecha": "2027-01-04"}},
                      headers=cab).status_code == 200
    d = http.get(f"/api/clientes/{cid}", headers=cab).json()
    assert d["cliente"]["ficha"] == {"prueba_alergia_fecha": "2027-01-04"}
    assert d["cliente"]["avisos"] == "Alergia inventada"
    assert [c["nombre"] for c in http.get("/api/clientes?q=nuevo", headers=cab).json()["clientes"]] == ["Cliente Nuevo"]
    # Registro de accesos: crear, cambiar y ver, de quien lo hizo; solo lo consulta admin; no se borra.
    acciones = [f["accion"] for f in conn.execute(
        "SELECT accion FROM acceso_ficha WHERE cliente_id = ? AND persona_id = ? ORDER BY id",
        (cid, ids["Profesional Uno"]))]
    assert acciones == ["crear", "cambiar", "ver"]
    assert http.get(f"/api/clientes/{cid}/accesos", headers=cab).status_code == 403
    adm = entrar(http, ids, "Admin Demo")
    assert len(http.get(f"/api/clientes/{cid}/accesos", headers=adm).json()["accesos"]) == 3
    import sqlite3

    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM acceso_ficha")


def test_cambio_fallido_no_deja_acceso_a_medias(centro, conn):
    http, ids = centro
    cab = entrar(http, ids, "Profesional Uno")
    antes = conn.execute("SELECT COUNT(*) FROM acceso_ficha").fetchone()[0]
    assert http.patch("/api/clientes/1", json={"ficha": {"inventado": 1}}, headers=cab).status_code == 400
    assert conn.execute("SELECT COUNT(*) FROM acceso_ficha").fetchone()[0] == antes


# --- Caja ---


def test_cobro_de_cita_ticket_y_cierre(centro):
    http, ids = centro
    cab = entrar(http, ids, "Recepción Demo")
    cita = http.get(f"/api/agenda?dia={DIA}", headers=cab).json()["citas"][0]
    champu = next(p for p in http.get("/api/catalogo", headers=cab).json()["productos"]
                  if p["nombre"].startswith("Champú"))
    total = cita["precio_cent"] + champu["precio_cent"]
    cobro = {"cliente_id": cita["cliente_id"], "momento": f"{DIA}T10:35",
             "lineas": [{"tipo": "servicio", "ref_id": cita["servicio_id"], "cita_id": cita["id"]},
                        {"tipo": "producto", "ref_id": champu["id"]}],
             "pagos": [{"forma": "efectivo", "importe_cent": total}]}
    r = http.post("/api/cobros", json=cobro, headers=cab)
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["numero"] == "T2027-00001" and t["total_cent"] == total and len(t["lineas"]) == 2
    assert t["cobrado_por_nombre"] == "Recepción Demo" and "No es factura" in t["aviso"]
    assert http.get(f"/api/tickets/{t['id']}", headers=cab).json()["numero"] == "T2027-00001"
    # Cobrar dos veces la misma cita no vale.
    assert http.post("/api/cobros", json={**cobro, "lineas": cobro["lineas"][:1],
                                          "pagos": [{"forma": "tarjeta", "importe_cent": cita["precio_cent"]}]},
                     headers=cab).status_code == 400
    citas = {c["id"]: c for c in http.get(f"/api/agenda?dia={DIA}", headers=cab).json()["citas"]}
    assert citas[cita["id"]]["cobrada"] == 1 and citas[cita["id"]]["estado"] == "hecha"
    caja = http.get(f"/api/caja?dia={DIA}", headers=cab).json()
    assert caja["tickets"] == 1 and caja["por_forma"]["efectivo"] == total and not caja["cerrada"]
    # Profesional no cierra caja; recepción sí, con descuadre.
    pro = entrar(http, ids, "Profesional Uno")
    cierre = {"dia": DIA, "efectivo_contado_cent": total + 5000 - 100, "fondo_inicial_cent": 5000}
    assert http.post("/api/caja/cierre", json=cierre, headers=pro).status_code == 403
    r = http.post("/api/caja/cierre", json=cierre, headers=cab)
    assert r.status_code == 201 and r.json()["diferencia_cent"] == -100
    assert http.post("/api/caja/cierre", json=cierre, headers=cab).status_code == 409
    nuevo = {**cobro, "cliente_id": None, "lineas": cobro["lineas"][1:],
             "pagos": [{"forma": "efectivo", "importe_cent": champu["precio_cent"]}]}
    assert http.post("/api/cobros", json=nuevo, headers=cab).status_code == 409


def test_pagos_que_no_cuadran_no_dejan_ticket(centro, conn):
    http, ids = centro
    cab = entrar(http, ids, "Recepción Demo")
    champu = next(p for p in http.get("/api/catalogo", headers=cab).json()["productos"]
                  if p["nombre"].startswith("Champú"))
    r = http.post("/api/cobros", json={"momento": f"{DIA}T11:00",
                                       "lineas": [{"tipo": "producto", "ref_id": champu["id"]}],
                                       "pagos": [{"forma": "tarjeta", "importe_cent": 1}]}, headers=cab)
    assert r.status_code == 400
    assert conn.execute("SELECT COUNT(*) FROM ticket").fetchone()[0] == 0
    assert conn.execute("SELECT stock FROM producto WHERE id = ?", (champu["id"],)).fetchone()[0] == champu["stock"]


def test_venta_de_bono_y_cita_pagada_con_bono_sin_pagos(centro):
    http, ids = centro
    cab = entrar(http, ids, "Recepción Demo")
    cita = http.get(f"/api/agenda?dia={DIA}", headers=cab).json()["citas"][0]
    r = http.post("/api/cobros", json={"cliente_id": cita["cliente_id"], "momento": f"{DIA}T09:40",
                                       "lineas": [{"tipo": "bono", "ref_id": cita["servicio_id"], "sesiones": 5,
                                                   "precio_unit_cent": 8000}],
                                       "pagos": [{"forma": "bizum", "importe_cent": 8000}]}, headers=cab)
    assert r.status_code == 201
    bono = http.get(f"/api/clientes/{cita['cliente_id']}", headers=cab).json()["bonos"][0]
    r = http.post("/api/cobros", json={"cliente_id": cita["cliente_id"], "momento": f"{DIA}T10:35",
                                       "lineas": [{"tipo": "servicio", "ref_id": cita["servicio_id"],
                                                   "cita_id": cita["id"], "bono_id": bono["id"]}]}, headers=cab)
    assert r.status_code == 201 and r.json()["total_cent"] == 0
    bono = http.get(f"/api/clientes/{cita['cliente_id']}", headers=cab).json()["bonos"][0]
    assert bono["sesiones_usadas"] == 1


def test_entrada_con_campos_de_mas_se_rechaza(centro):
    http, ids = centro
    cab = entrar(http, ids, "Recepción Demo")
    r = http.post("/api/citas", json={"cliente_id": 1, "persona_id": 3, "servicio_id": 1, "inicio": f"{DIA}T17:00",
                                      "forzar_horario": True}, headers=cab)
    assert r.status_code == 422  # forzar el horario no se puede pedir desde fuera


# --- Interfaz y arranque ---


def test_interfaz_servida_con_cabeceras_de_seguridad(cliente_http):
    r = cliente_http.get("/")
    assert r.status_code == 200 and "<title>" in r.text and "/web/app.js" in r.text
    csp = r.headers["content-security-policy"]
    assert "script-src 'self'" in csp and "frame-ancestors 'none'" in csp and "unsafe-inline" not in csp
    assert r.headers["x-content-type-options"] == "nosniff"
    js = cliente_http.get("/web/app.js")
    assert js.status_code == 200 and "innerHTML" not in js.text  # todo el texto va con textContent
    assert cliente_http.get("/web/app.css").status_code == 200
    assert cliente_http.get("/docs").status_code == 404


def test_solo_escucha_en_la_red_si_se_pide():
    assert host_para(False) == "127.0.0.1"
    assert host_para(True) == "0.0.0.0"


def test_demo_crea_un_centro_inventado(conn):
    from datetime import date

    r = demo.crear_demo(conn, "dental", hoy=date.fromisoformat("2027-01-16"))  # sábado: abre por la mañana
    assert r["citas"] == 4 and r["clientes"] == 5 and r["dia"] == "2027-01-16"
    assert all(n.startswith("Cliente") for (n,) in conn.execute("SELECT nombre FROM cliente"))
    assert conn.execute("SELECT COUNT(*) FROM servicio WHERE precio_ejemplo = 0").fetchone()[0] == 0
