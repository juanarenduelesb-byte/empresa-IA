"""T16 (14/12/2026): arreglos de la auditoría del Taller (T15, `servicios/oficios/taller/AUDITORIA.md`).

- F1: el cierre de caja y «Cobrado hoy» de Caja suman lo que entra sin ser ticket (cobros de facturas del taller y
  recibos devueltos de Fit), no solo los tickets.
- F2: en el taller, el mecánico no ve clientes ni importes: ni en la orden (API), ni Clientes ni Caja, ni nombres en
  las citas de su «Hoy».
- F5 (y parte de F4): en el taller la caja solo vende productos; la mano de obra va en la factura de la orden.
- F6: la orden dice qué mano de obra aceptada nadie ha dado por terminada (para avisar en «Está listo»).
- F3, F8, F9, F10, F13, F15 y F16: en la web (se comprueba que el código está).

Del RD 1457/1986 (texto consolidado del BOE, copia literal en `servicios/oficios/taller/normativa.md`) solo se usa el
art. 15.1 («factura escrita, firmada y sellada, debidamente desglosada…», con «las operaciones realizadas, piezas o
elementos utilizados y horas de trabajo empleadas, señalando para cada concepto su importe»): por eso un trabajo del
taller no se cobra con un ticket de caja. Taller, clientes y matrículas inventados.
"""

from datetime import datetime
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import caja, db, demo
from fastapi.testclient import TestClient

AHORA = datetime(2026, 12, 14, 11, 0)  # lunes
HOY = AHORA.date().isoformat()
NORMATIVA = Path(__file__).resolve().parents[2] / "servicios" / "oficios" / "taller" / "normativa.md"
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}
WEB = Path(app_mod.__file__).parent / "web"


@pytest.fixture(scope="module")
def taller(tmp_path_factory):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "taller", ahora=AHORA, carpeta_archivos=tmp_path_factory.mktemp("archivos"))
    return conn


def _http(monkeypatch, conn, roles=("admin", "recepcion", "profesional")):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{HOY}T11:00")
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in roles:
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return http, cab


def _claves(x, camino=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield f"{camino}.{k}"
            yield from _claves(v, f"{camino}.{k}")
    elif isinstance(x, list):
        for v in x:
            yield from _claves(v, camino + "[]")


def test_el_art_15_1_esta_en_la_copia_del_boe_y_en_el_codigo():
    texto = " ".join(NORMATIVA.read_text(encoding="utf-8").split())
    for cita in ("factura escrita, firmada y sellada, debidamente desglosada",
                 "horas de trabajo empleadas, señalando para cada concepto su importe"):
        assert cita in texto, cita
    codigo = " ".join(Path(app_mod.__file__).read_text(encoding="utf-8").split())
    assert "RD 1457/1986, arts. 14 y 15.1" in codigo and "(art. 15.1)" in codigo


# --- F1: lo cobrado de verdad ----------------------------------------------------------------------------------------

def test_f1_el_resumen_del_dia_suma_los_cobros_de_facturas_del_taller(taller):
    r = caja.resumen_dia(taller, HOY)
    ft = r["facturas_taller_cobradas"]
    assert ft["cobros"] >= 1 and ft["importe_cent"] > 0, "la demo cobra hoy alguna factura del taller"
    assert r["cobrado_cent"] == sum(r["por_forma"].values())
    assert r["cobrado_cent"] == r["total_cent"] + ft["importe_cent"] + r["recibos_devueltos_cobrados"]["importe_cent"]
    assert r["cobrado_cent"] > r["total_cent"]  # antes la cabecera y el cierre enseñaban solo `total_cent`


def test_f1_el_cierre_guarda_lo_cobrado_y_no_solo_los_tickets(tmp_path):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "taller", ahora=AHORA, carpeta_archivos=tmp_path)
    r = caja.resumen_dia(conn, HOY)
    jefe = conn.execute("SELECT id FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()["id"]
    c = caja.cerrar_caja(conn, HOY, r["por_forma"]["efectivo"], jefe)
    assert c["diferencia_cent"] == 0 and c["cobrado_cent"] == r["cobrado_cent"]
    guardado = conn.execute("SELECT total_cent FROM cierre_caja WHERE fecha = ?", (HOY,)).fetchone()["total_cent"]
    assert guardado == r["cobrado_cent"]


def test_f1_la_api_de_caja_trae_lo_cobrado(monkeypatch, taller):
    http, cab = _http(monkeypatch, taller, ("recepcion",))
    r = http.get(f"/api/caja?dia={HOY}", headers=cab["recepcion"]).json()
    assert r["cobrado_cent"] == sum(r["por_forma"].values()) > r["total_cent"]


# --- F2: el mecánico, sin clientes ni importes -----------------------------------------------------------------------

def test_f2_la_orden_del_mecanico_no_trae_cliente_ni_importes(monkeypatch, taller):
    http, cab = _http(monkeypatch, taller)
    oid = taller.execute("SELECT o.id FROM orden o WHERE o.estado = 'listo' AND EXISTS (SELECT 1 FROM orden_factura x"
                         " WHERE x.orden_id = o.id) ORDER BY o.id").fetchone()["id"]
    jefe = http.get(f"/api/ordenes/{oid}", headers=cab["admin"]).json()
    assert jefe["cliente"]["nombre"] and jefe["cliente"]["telefono"] and jefe["factura"]["vigente"]
    assert not jefe.get("sin_importes")
    m = http.get(f"/api/ordenes/{oid}", headers=cab["profesional"])
    assert m.status_code == 200, m.text
    m = m.json()
    assert m["sin_importes"] is True and m["cliente"] == {"id": jefe["cliente"]["id"]} and m["factura"] is None
    assert not [k for k in _claves(m) if k.endswith("_cent")]
    assert all(o["aviso_texto"] is None for o in m["ocultas"])
    # Lo de trabajar sigue: el coche, los trabajos con sus horas y los recambios.
    assert m["vehiculo"]["matricula"] == jefe["vehiculo"]["matricula"]
    assert [t["descripcion"] for t in m["trabajos"]] == [t["descripcion"] for t in jefe["trabajos"]]


def test_f2_el_mecanico_no_tiene_clientes_ni_caja(monkeypatch, taller):
    http, cab = _http(monkeypatch, taller)
    cliente = taller.execute("SELECT id FROM cliente ORDER BY id").fetchone()["id"]
    producto = taller.execute("SELECT id FROM producto WHERE stock > 0 ORDER BY id").fetchone()["id"]
    cobro = {"lineas": [{"tipo": "producto", "ref_id": producto}], "pagos": [{"forma": "efectivo", "importe_cent": 1}]}
    for metodo, ruta, cuerpo in (("GET", "/api/clientes?q=a", None), ("GET", f"/api/clientes/{cliente}", None),
                                 ("POST", "/api/cobros", cobro)):
        r = http.request(metodo, ruta, headers=cab["profesional"], json=cuerpo)
        assert r.status_code == 403, (ruta, r.status_code, r.text)
        assert http.request("GET", ruta, headers=cab["recepcion"]).status_code in (200, 405), ruta
    assert http.get("/api/clientes?q=a", headers=cab["recepcion"]).json()["clientes"]


def test_f2_las_citas_del_hoy_del_mecanico_sin_nombres(monkeypatch, taller):
    http, cab = _http(monkeypatch, taller)
    rec = http.get(f"/api/hoy?dia={HOY}", headers=cab["recepcion"]).json()
    m = http.get(f"/api/hoy?dia={HOY}", headers=cab["profesional"]).json()
    assert len(m["citas"]) == len(rec["citas"])
    assert all(c["cliente"] == "Cita" and "telefono" not in c and "precio_cent" not in c for c in m["citas"])
    assert m["cumpleanos"] == []


def test_f2_en_otro_sector_la_profesional_sigue_igual(monkeypatch):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "peluqueria", ahora=AHORA)
    http, cab = _http(monkeypatch, conn, ("profesional",))
    assert http.get("/api/clientes?q=a", headers=cab["profesional"]).status_code == 200
    r = http.get(f"/api/hoy?dia={HOY}", headers=cab["profesional"]).json()
    assert any(c["cliente"] != "Cita" for c in r["citas"])


# --- F5: la caja del taller solo vende productos ---------------------------------------------------------------------

def test_f5_en_el_taller_la_caja_no_cobra_mano_de_obra(monkeypatch, tmp_path):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "taller", ahora=AHORA, carpeta_archivos=tmp_path)
    http, cab = _http(monkeypatch, conn, ("recepcion",))
    servicio = conn.execute("SELECT id, precio_cent FROM servicio ORDER BY id").fetchone()
    r = http.post("/api/cobros", headers=cab["recepcion"], json={
        "lineas": [{"tipo": "servicio", "ref_id": servicio["id"]}],
        "pagos": [{"forma": "efectivo", "importe_cent": servicio["precio_cent"]}]})
    assert r.status_code == 400 and "factura de su orden" in r.json()["detalle"]
    p = conn.execute("SELECT id, precio_cent FROM producto WHERE stock > 0 ORDER BY id").fetchone()
    r = http.post("/api/cobros", headers=cab["recepcion"], json={
        "lineas": [{"tipo": "producto", "ref_id": p["id"]}],
        "pagos": [{"forma": "efectivo", "importe_cent": p["precio_cent"]}]})
    assert r.status_code == 201, r.text


# --- F6: mano de obra sin terminar -----------------------------------------------------------------------------------

def test_f6_la_orden_dice_que_trabajos_aceptados_estan_sin_terminar(monkeypatch, taller):
    http, cab = _http(monkeypatch, taller, ("admin",))
    for f in taller.execute("SELECT id FROM orden WHERE estado IN ('en_taller', 'listo')"):
        r = http.get(f"/api/ordenes/{f['id']}", headers=cab["admin"]).json()
        esperado = [x["descripcion"] for x in taller.execute(
            "SELECT descripcion FROM orden_trabajo WHERE orden_id = ? AND estado = 'aceptado' AND tipo = 'mano_obra'"
            " AND terminado_en IS NULL ORDER BY id", (f["id"],))]
        assert r["sin_terminar"] == esperado


# --- F12: la demo, creíble -------------------------------------------------------------------------------------------

def test_f12_ningun_model_3_anterior_a_2019_si_el_alta_lo_permite(taller):
    for v in taller.execute("SELECT v.anio, c.creado FROM vehiculo v JOIN cliente c ON c.id = v.cliente_id"
                            " WHERE v.modelo = 'Model 3'"):
        assert v["anio"] >= min(2019, int(v["creado"][:4]) + 1)


# --- La web ----------------------------------------------------------------------------------------------------------

def test_la_web_tiene_los_arreglos():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    for trozo in ("function esMecanicoTaller(", "function otrosCobrosCaja(", "function avisosEntrega(",
                  "resumen.cobrado_cent", "r.cobrado_cent", '"Entregar igual"', "r.sin_terminar", '"Sí, está listo"',
                  "const restoBien = ",
                  "String(v.km.fecha).slice(0, 10) === hoyISO()", '"Hacer o elegir foto"',
                  "function palabraCentro(", '"Recibir el coche")',
                  "Los trabajos del taller se cobran en la factura de su orden (art. 15.1)"):
        assert trozo in js, trozo
    assert "el cobro de la factura todavía no están" not in js  # F10: el cobro está desde T13
    assert "pedida hace ${plural(x.dias_esperando" not in js  # F15: «pedida hoy», no «hace 0 días»
    assert ".boton-archivo" in (WEB / "app.css").read_text(encoding="utf-8")


def test_repaso_el_mecanico_tampoco_ve_facturas_ni_caja(monkeypatch, taller):
    """Repaso (15/12): F2 cerró Clientes, la ficha y `/api/cobros`, pero `/api/caja`, `/api/facturas`,
    `/api/facturas/{id}` y `/api/tickets/{id}` seguían dando al mecánico importes y nombres y NIF de clientes."""
    http, cab = _http(monkeypatch, taller)
    factura = taller.execute("SELECT id, fecha FROM factura ORDER BY id").fetchone()
    assert factura, "la demo del taller trae facturas"
    rutas = [f"/api/facturas?desde={factura['fecha']}&hasta={HOY}", f"/api/facturas/{factura['id']}",
             f"/api/caja?dia={HOY}"]
    ticket = taller.execute("SELECT id FROM ticket ORDER BY id").fetchone()
    if ticket:
        rutas.append(f"/api/tickets/{ticket['id']}")
    for ruta in rutas:
        r = http.get(ruta, headers=cab["profesional"])
        assert r.status_code == 403, (ruta, r.status_code, r.text[:200])
        assert http.get(ruta, headers=cab["recepcion"]).status_code == 200, ruta


def test_repaso_en_otro_sector_la_profesional_sigue_viendo_la_caja(monkeypatch):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "peluqueria", ahora=AHORA)
    http, cab = _http(monkeypatch, conn, ("profesional",))
    assert http.get(f"/api/caja?dia={HOY}", headers=cab["profesional"]).status_code == 200
    factura = conn.execute("SELECT id FROM factura ORDER BY id").fetchone()
    assert http.get(f"/api/facturas/{factura['id']}", headers=cab["profesional"]).status_code == 200


def test_repaso_el_tablero_del_mecanico_sin_cliente_ni_importes(monkeypatch, taller):
    """Repaso (15/12): el tablero daba al mecánico el nombre del cliente y el importe aceptado de cada coche (y dejaba
    buscar por el nombre). El jefe de taller y recepción lo siguen viendo."""
    http, cab = _http(monkeypatch, taller)
    jefe = http.get("/api/taller/tablero", headers=cab["recepcion"]).json()
    coches = [t for col in jefe["columnas"] for t in col["coches"]]
    assert coches and all("cliente" in t and "aceptado_cent" in t for t in coches)
    m = http.get("/api/taller/tablero", headers=cab["profesional"]).json()
    claves = set(_claves(m))
    assert not any(k.endswith(".cliente") or k.endswith("_cent") for k in claves), sorted(claves)
    assert sum(len(col["coches"]) for col in m["columnas"]) == len(coches)
    nombre = next(t["cliente"] for t in coches if t["cliente"])
    buscado = nombre.split()[0]
    assert http.get("/api/taller/tablero", headers=cab["recepcion"], params={"texto": buscado}).json()["total"] >= 1
    solo_nombre = [t for t in coches if buscado.lower() in t["cliente"].lower()
                   and not any(buscado.lower() in (t[k] or "").lower() for k in ("matricula", "numero", "coche"))]
    if solo_nombre:
        r = http.get("/api/taller/tablero", headers=cab["profesional"], params={"texto": buscado}).json()
        ids = {t["id"] for col in r["columnas"] for t in col["coches"]}
        assert not ids & {t["id"] for t in solo_nombre}
