"""API de los módulos de Peluquería y Estética (C3) con TestClient: permisos, módulos por sector, fotos con
consentimiento y registro de accesos. Todo inventado (centros de la demo)."""

import base64
from datetime import date

import pytest
from centros import app as app_mod
from centros import db, demo
from fastapi.testclient import TestClient
from test_centros_sector import FIRMA, JPEG

DIA = "2027-01-11"  # lunes
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


def montar(sector, carpeta):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=carpeta))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}

    def entrar(nombre):
        r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    return conn, http, ids, entrar


@pytest.fixture
def pelu(tmp_path):
    conn, http, ids, entrar = montar("peluqueria", tmp_path)
    yield conn, http, ids, entrar
    conn.close()


@pytest.fixture
def estetica(tmp_path):
    conn, http, ids, entrar = montar("estetica", tmp_path)
    yield conn, http, ids, entrar
    conn.close()


def test_sin_sesion_no_hay_nada(pelu):
    _, http, _, _ = pelu
    for ruta in ("/api/stock", "/api/comisiones?desde=2027-01-01&hasta=2027-01-31", "/api/avisos",
                 "/api/clientes/1/formulas", "/api/consentimientos/plantillas"):
        assert http.get(ruta).status_code == 401, ruta


def test_modulos_segun_el_sector(pelu, estetica):
    _, http_p, _, entrar_p = pelu
    _, http_e, _, entrar_e = estetica
    hp, he = entrar_p("Profesional Uno"), entrar_e("Profesional Uno")
    assert http_p.get("/api/clientes/1/formulas", headers=hp).status_code == 200
    assert http_e.get("/api/clientes/1/formulas", headers=he).status_code == 403  # estética: sin fórmula
    assert http_p.get("/api/clientes/1/archivos", headers=hp).status_code == 403  # peluquería: sin fotos
    assert http_e.get("/api/clientes/1/archivos", headers=he).status_code == 200


def test_formula_por_api_y_registro_de_accesos(pelu):
    conn, http, _, entrar = pelu
    h = entrar("Profesional Uno")
    r = http.post("/api/clientes/1/formulas", headers=h,
                  json={"marca": "Marca Inventada", "tono": "7.1", "oxidante": "20 vol", "tiempo_min": 30})
    assert r.status_code == 201, r.text
    assert http.post("/api/clientes/1/formulas", headers=h, json={"marca": "X", "tono": "1", "otro": 1}
                     ).status_code == 422
    assert http.get("/api/clientes/1/formulas", headers=h).json()["formulas"][0]["tono"] == "7.1"
    acciones = [f[0] for f in conn.execute("SELECT accion FROM acceso_ficha WHERE cliente_id = 1 ORDER BY id")]
    assert acciones == ["cambiar", "ver"]


def test_stock_solo_recepcion_o_admin_y_aviso_de_minimo(pelu):
    _, http, _, entrar = pelu
    champu = next(p for p in http.get("/api/stock", headers=entrar("Recepción Demo")).json()["productos"]
                  if p["nombre"] == "Champú de uso diario")
    assert http.post(f"/api/stock/{champu['id']}/entrada", headers=entrar("Profesional Uno"),
                     json={"cantidad": 5}).status_code == 403
    rec = entrar("Recepción Demo")
    assert http.post(f"/api/stock/{champu['id']}/ajuste", headers=rec,
                     json={"contado": 2, "nota": "recuento inventado"}).json()["diferencia"] == -8
    assert champu["id"] in [p["id"] for p in http.get("/api/stock", headers=rec).json()["bajo_minimo"]]
    assert http.post(f"/api/stock/{champu['id']}/entrada", headers=rec, json={"cantidad": 5}).json()["stock"] == 7
    movs = http.get(f"/api/stock/{champu['id']}/movimientos", headers=rec).json()["movimientos"]
    assert [m["motivo"] for m in movs] == ["entrada", "ajuste"]


def test_comisiones_cada_cual_ve_las_suyas(pelu):
    conn, http, ids, entrar = pelu
    rec = entrar("Recepción Demo")
    citas = [f["id"] for f in conn.execute("SELECT id FROM cita WHERE estado = 'pendiente' ORDER BY id")]
    for cita_id in citas:
        c = conn.execute("SELECT cliente_id, servicio_id FROM cita WHERE id = ?", (cita_id,)).fetchone()
        precio = conn.execute("SELECT precio_cent FROM servicio WHERE id = ?", (c["servicio_id"],)).fetchone()[0]
        r = http.post("/api/cobros", headers=rec, json={
            "cliente_id": c["cliente_id"], "momento": f"{DIA}T13:00",
            "lineas": [{"tipo": "servicio", "ref_id": c["servicio_id"], "cita_id": cita_id}],
            "pagos": [{"forma": "tarjeta", "importe_cent": precio}]})
        assert r.status_code == 201, r.text
    q = f"/api/comisiones?desde={DIA}&hasta={DIA}"
    todas = http.get(q, headers=entrar("Admin Demo")).json()["comisiones"]
    assert {c["persona"] for c in todas} == {"Profesional Uno", "Profesional Dos"}
    suyas = http.get(q, headers=entrar("Profesional Uno")).json()["comisiones"]
    assert [c["persona_id"] for c in suyas] == [ids["Profesional Uno"]]
    assert suyas[0]["comision_servicios_cent"] == (suyas[0]["base_servicios_cent"] * 1000 + 5000) // 10000


def test_fotos_piden_consentimiento_firmado(estetica, tmp_path):
    conn, http, _, entrar = estetica
    h = entrar("Profesional Uno")
    foto = {"tipo": "foto_antes", "contenido_base64": base64.b64encode(JPEG).decode(), "zona": "rostro"}
    r = http.post("/api/clientes/1/archivos", headers=h, json=foto)
    assert r.status_code == 403 and "Fotos antes y después" in r.json()["detalle"]
    plantillas = http.get("/api/consentimientos/plantillas", headers=h).json()
    assert "Fotos antes y después" in {p["nombre"] for p in plantillas["plantillas"]} and not plantillas["sin_texto"]
    firmado = http.post("/api/clientes/1/consentimientos", headers=h,
                        json={"plantilla": "Fotos antes y después", "firma_png_base64": FIRMA})
    assert firmado.status_code == 201, firmado.text
    assert firmado.json()["integro"] is True and "firma_png" not in firmado.json()
    r = http.post("/api/clientes/1/archivos", headers=h, json=foto)
    assert r.status_code == 201, r.text
    bajada = http.get(f"/api/archivos/{r.json()['id']}", headers=h)
    assert bajada.status_code == 200 and bajada.content == JPEG and bajada.headers["content-type"] == "image/jpeg"
    assert http.get(f"/api/archivos/{r.json()['id']}").status_code == 401
    # Retirar el consentimiento: solo recepción o admin; después no se pueden subir más fotos.
    cid = firmado.json()["id"]
    assert http.post(f"/api/consentimientos/{cid}/retirar", headers=h, json={}).status_code == 403
    assert http.post(f"/api/consentimientos/{cid}/retirar", headers=entrar("Recepción Demo"),
                     json={"motivo": "lo pide"}).status_code == 201
    assert http.post("/api/clientes/1/archivos", headers=h, json=foto).status_code == 403
    assert {f[0] for f in conn.execute("SELECT accion FROM acceso_ficha WHERE cliente_id = 1")} == {"ver", "cambiar"}


def test_consentimiento_que_el_sector_no_tiene(pelu):
    _, http, _, entrar = pelu
    r = http.post("/api/clientes/1/consentimientos", headers=entrar("Profesional Uno"),
                  json={"plantilla": "Fotodepilación", "firma_png_base64": FIRMA, "explicacion": "x"})
    assert r.status_code == 400


def test_avisos_interruptores_y_permisos(pelu):
    conn, http, _, entrar = pelu
    adm, rec, pro = entrar("Admin Demo"), entrar("Recepción Demo"), entrar("Profesional Uno")
    assert http.patch("/api/avisos/config/recordatorio", headers=rec, json={"activo": True}).status_code == 403
    assert http.post("/api/avisos/generar?dia=2027-01-10", headers=pro).status_code == 403
    vacio = http.post("/api/avisos/generar?dia=2027-01-10", headers=rec).json()
    assert vacio["nuevos"] == 0  # todo apagado al empezar
    r = http.patch("/api/avisos/config/recordatorio", headers=adm, json={"activo": True})
    assert {t["tipo"]: t["activo"] for t in r.json()["tipos"]}["recordatorio"] is True
    hecho = http.post("/api/avisos/generar?dia=2027-01-10", headers=rec).json()
    citas_lunes = conn.execute("SELECT COUNT(*) FROM cita WHERE substr(inicio, 1, 10) = ?", (DIA,)).fetchone()[0]
    assert hecho["nuevos"] == citas_lunes > 0  # los clientes de la demo tienen teléfono
    aviso_id = hecho["avisos"][0]["id"]
    assert http.post(f"/api/avisos/{aviso_id}/estado", headers=rec, json={"estado": "enviado"}).status_code == 422
    assert http.post(f"/api/avisos/{aviso_id}/estado", headers=rec, json={"estado": "descartado"}).status_code == 200
    assert len(http.get("/api/avisos?dia=2027-01-10&estado=preparado", headers=rec).json()["avisos"]) == \
        citas_lunes - 1
