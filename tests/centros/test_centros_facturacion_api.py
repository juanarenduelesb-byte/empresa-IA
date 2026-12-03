"""API de facturación (C5) con TestClient: permisos, emitir, rectificar, libro CSV y VERI*FACTU desactivado."""

from datetime import date

import pytest
from centros import app as app_mod
from centros import db, demo
from fastapi.testclient import TestClient

DIA = "2027-01-11"
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def api():
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "peluqueria", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn))
    personas = {f["rol"]: (f["id"], f["nombre"]) for f in conn.execute("SELECT id, rol, nombre FROM persona")}

    def entrar(rol):
        pid, nombre = personas[rol]
        r = http.post("/api/sesion", json={"persona_id": pid, "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    yield conn, http, entrar
    conn.close()


def _ticket(conn, http, cab):
    pid = conn.execute("SELECT id FROM producto WHERE stock > 0 LIMIT 1").fetchone()
    if pid is None:
        pid = conn.execute("SELECT id FROM producto LIMIT 1").fetchone()
        conn.execute("UPDATE producto SET stock = 10 WHERE id = ?", (pid["id"],))
    r = http.post("/api/cobros", headers=cab, json={
        "momento": f"{DIA}T10:00", "lineas": [{"tipo": "producto", "ref_id": pid["id"], "precio_unit_cent": 1210}],
        "pagos": [{"forma": "efectivo", "importe_cent": 1210}]})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_flujo_completo(api):
    conn, http, entrar = api
    admin = entrar("admin")
    assert http.get("/api/facturacion").status_code == 401
    estado = http.get("/api/facturacion", headers=admin).json()
    assert estado["verifactu"]["activo"] is False and len(estado["series"]) == 3
    t = _ticket(conn, http, admin)
    assert http.post("/api/facturas", headers=admin, json={"ticket_id": t}).status_code == 400  # sin NIF
    assert http.put("/api/facturacion/emisor", headers=admin,
                    json={"nif": "B33333333", "direccion": "Plaza Inventada 4"}).status_code == 200
    r = http.post("/api/facturas", headers=admin, json={"ticket_id": t})
    assert r.status_code == 201, r.text
    f = r.json()
    assert f["codigo"] == "T2027-00001" and f["cuota_cent"] == 210 and f["emisor_nif"] == "B33333333"
    r = http.post(f"/api/facturas/{f['id']}/rectificar", headers=admin,
                  json={"motivo": "Pide factura completa", "fecha": DIA})
    assert r.status_code == 201 and r.json()["codigo"] == "R2027-00001"
    r = http.post("/api/facturas", headers=admin, json={
        "ticket_id": t, "tipo": "completa", "fecha": DIA,
        "destinatario": {"nombre": "Empresa Inventada SL", "nif": "B00000000", "direccion": "Calle Ficticia 1"}})
    assert r.status_code == 201 and r.json()["codigo"] == "F2027-00001"
    lista = http.get("/api/facturas", headers=admin, params={"desde": DIA, "hasta": DIA}).json()["facturas"]
    assert [x["codigo"] for x in lista] == ["F2027-00001", "R2027-00001", "T2027-00001"]
    r = http.get("/api/facturas/libro.csv", headers=admin, params={"desde": DIA, "hasta": DIA})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    assert r.content.startswith(b"\xef\xbb\xbf") and len(r.text.strip().splitlines()) == 4
    assert http.get(f"/api/facturas/{f['id']}", headers=admin).json()["rectificada_por"] == "R2027-00001"
    assert http.get("/api/facturas/999", headers=admin).status_code == 404
    r = http.post("/api/facturacion/verifactu/activar", headers=admin)
    assert r.status_code == 400 and "declaración responsable" in r.json()["detalle"]


def test_permisos(api):
    conn, http, entrar = api
    prof = entrar("profesional")
    admin = entrar("admin")
    http.put("/api/facturacion/emisor", headers=admin, json={"nif": "B33333333", "direccion": "Plaza Inventada 4"})
    t = _ticket(conn, http, admin)
    assert http.post("/api/facturas", headers=prof, json={"ticket_id": t}).status_code == 403
    assert http.get("/api/facturas/libro.csv", headers=prof,
                    params={"desde": DIA, "hasta": DIA}).status_code == 403
    assert http.put("/api/facturacion/emisor", headers=prof,
                    json={"nif": "B1", "direccion": "x"}).status_code == 403
    assert http.post("/api/facturacion/series", headers=prof,
                     json={"codigo": "X", "tipo": "completa", "descripcion": "x"}).status_code == 403
    assert http.post("/api/facturacion/verifactu/activar", headers=prof).status_code == 403
    assert http.post("/api/facturas", headers=admin, json={"ticket_id": t, "tipo": "proforma"}).status_code == 422
