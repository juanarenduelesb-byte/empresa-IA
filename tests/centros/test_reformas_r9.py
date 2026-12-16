"""R9 (16/12/2026): la pantalla «Hoy» de la empresa de reformas (RP1) y la demo rica de Reformas (RP3).

«Hoy» (`hoy_obras.py`): obras abiertas por estado, partes de hoy y los que faltan, certificaciones por emitir este mes,
obras con desvío, pendiente de cobrar y caja. El jefe de obra lo ve sin importes de facturas ni de cobros (RP1), con
sus obras primero y marcadas, y también así en la API.

No hay norma nueva. Lo único legal que dice «Hoy» ya estaba leído en el BOE (copia literal en
`servicios/oficios/reformas/normativa.md`):
- Ley 37/1992, art. 91.Uno.2.10.º a), párrafo tercero (redacción del RDL 29/2026): el 10 % queda condicionado a que la
  obra se pague «mediante tarjeta de crédito o débito, transferencia bancaria, cheque nominativo o ingreso en cuentas
  en entidades de crédito» → la nota de las facturas al 10 % pendientes de cobrar;
- Ley 37/1992, art. 84.Uno.2.º f) → las de inversión del sujeto pasivo van sin cuota.
La demo (RP3) usa además el 91.Uno.2.10.º c) («su coste no exceda del 40 por ciento de la base imponible»): la cocina
con muebles y electrodomésticos no llega al 10 %.
Empresa, clientes, obras, constructora y precios inventados.
"""

from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import certificacion_obra as co
from centros import coste_obra, db, demo, hoy_obras, obras
from centros import partes_obra as pa
from fastapi.testclient import TestClient

AHORA = datetime(2027, 1, 11, 11, 0)  # lunes
HOY = AHORA.date()
NORMATIVA = Path(__file__).resolve().parents[2] / "servicios" / "oficios" / "reformas" / "normativa.md"
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}


@pytest.fixture(scope="module")
def reformas(tmp_path_factory):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "reformas", ahora=AHORA, carpeta_archivos=tmp_path_factory.mktemp("archivos"))
    return conn


def _id(conn, nombre):
    return conn.execute("SELECT id FROM obra WHERE nombre = ?", (nombre,)).fetchone()["id"]


def _jefe(conn, oid):
    return conn.execute("SELECT jefe_id FROM obra WHERE id = ?", (oid,)).fetchone()["jefe_id"]


def test_las_citas_estan_en_la_copia_del_boe_y_en_el_codigo():
    texto = " ".join(NORMATIVA.read_text(encoding="utf-8").split())
    assert hoy_obras.COBRO_DEL_10 in texto  # art. 91.Uno.2.10.º a), párrafo tercero, literal
    assert "su coste no exceda del 40 por ciento de la base imponible de la operación" in texto  # 91.Uno.2.10.º c)
    codigo = " ".join(Path(hoy_obras.__file__).read_text(encoding="utf-8").split())
    for articulo in ("art. 91.Uno.2.10.º a), párrafo tercero", "art. 84.Uno.2.º f"):
        assert articulo in codigo
    assert "art. 91.Uno.2.10.º a, párrafo tercero" in hoy_obras.NOTA_COBRO_10
    assert "art. 84.Uno.2.º f" in hoy_obras.NOTA_ISP


# --- Obras por estado ----------------------------------------------------------------------------------------------

def test_obras_abiertas_por_estado_como_la_lista(reformas):
    r = hoy_obras.resumen(reformas, AHORA)
    assert [g["estado"] for g in r["por_estado"]] == list(hoy_obras.ORDEN)
    assert set(hoy_obras.ORDEN) == set(obras.ABIERTAS)  # ni cerradas ni anuladas
    lista = obras.lista(reformas, "abiertas", hoy=HOY)
    assert r["total_abiertas"] == len(lista) == sum(len(g["obras"]) for g in r["por_estado"])
    for g in r["por_estado"]:
        assert g["obras"], g["estado"]  # la demo (RP3) trae obras en todos los estados abiertos
        assert {o["id"] for o in g["obras"]} == {o["id"] for o in lista if o["estado"] == g["estado"]}
    assert r["en_obra"] == len(next(g for g in r["por_estado"] if g["estado"] == "en_obra")["obras"]) >= 3
    assert r["retrasadas"] == sum(1 for o in lista if o["retrasada"])


def test_el_jefe_de_obra_ve_sus_obras_primero_y_marcadas(reformas):
    oid = _id(reformas, "Reforma integral del piso")
    jefe = _jefe(reformas, oid)
    r = hoy_obras.resumen(reformas, AHORA, con_importes=False, persona_id=jefe)
    for g in r["por_estado"]:
        marcas = [o["mia"] for o in g["obras"]]
        assert marcas == sorted(marcas, reverse=True)  # las suyas, primero
        for o in g["obras"]:
            assert o["mia"] == (o["jefe_id"] == jefe)
    assert any(o["mia"] for g in r["por_estado"] for o in g["obras"])


# --- Partes ---------------------------------------------------------------------------------------------------------

def test_partes_de_hoy_los_que_faltan_y_los_abiertos_de_otros_dias(reformas):
    r = hoy_obras.resumen(reformas, AHORA)
    p = r["partes"]
    hoy = HOY.isoformat()
    assert p["hoy"] and all(x["fecha"] == hoy and x["estado"] != "anulado" for x in p["hoy"])
    assert {x["estado"] for x in p["hoy"]} == {"abierto", "cerrado"}
    assert any(x["firmado"] for x in p["hoy"])
    # Los que faltan: la misma regla que la ficha de la obra («falta_hoy»), en obra y sin parte de hoy.
    en_obra = [o for g in r["por_estado"] for o in g["obras"] if g["estado"] == "en_obra"]
    for o in en_obra:
        falta = pa.de_obra(reformas, o["id"], HOY)["falta_hoy"]
        assert falta == (o["id"] in {x["id"] for x in p["faltan"]}), o["nombre"]
    assert [o["nombre"] for o in p["faltan"]] == ["Cocina con electrodomésticos"]
    # Abiertos de otros días: siguen abiertos y no son de hoy.
    assert p["abiertos_antes"] and all(x["fecha"] < hoy and x["estado"] == "abierto" for x in p["abiertos_antes"])
    # Mañana el de hoy ya no es de hoy, y la reforma integral (con el de hoy cerrado) vuelve a faltar.
    manana = hoy_obras.resumen(reformas, AHORA + timedelta(days=1))
    assert "Reforma integral del piso" in {o["nombre"] for o in manana["partes"]["faltan"]}
    assert not manana["partes"]["hoy"]


def test_un_parte_anulado_no_cuenta_y_vuelve_a_faltar(tmp_path):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "reformas", ahora=AHORA, carpeta_archivos=tmp_path)
    oid = _id(conn, "Reforma integral del piso")
    parte = conn.execute("SELECT id FROM obra_parte WHERE obra_id = ? AND fecha = ?", (oid, HOY.isoformat())
                         ).fetchone()["id"]
    oficina = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion'").fetchone()["id"]
    pa.anular(conn, parte, oficina, "Era de otra obra", momento=AHORA)
    r = hoy_obras.resumen(conn, AHORA)
    assert parte not in {x["id"] for x in r["partes"]["hoy"]}
    assert oid in {o["id"] for o in r["partes"]["faltan"]}


# --- Certificaciones por emitir, desvíos, cobros y caja ------------------------------------------------------------

def test_certificaciones_por_emitir_este_mes(reformas):
    r = hoy_obras.resumen(reformas, AHORA)
    por = {c["nombre"]: c for c in r["por_certificar"]}
    mes = HOY.replace(day=1).isoformat()
    for c in r["por_certificar"]:
        assert co.puede_certificar(reformas, c["obra_id"])[0]
        assert c["certificado_cent"] < c["presupuestado_cent"] and c["falta_cent"] > 0
        assert c["ultima_hasta"] is None or c["ultima_hasta"] < mes
    # La reforma integral: la última certificación es de diciembre. La promoción, con inversión del sujeto pasivo y
    # dos certificaciones de diciembre (cambiado con la aprobación de Juan del 16/12, docs/21).
    assert por["Reforma integral del piso"]["ultima_hasta"] < mes and por["Reforma integral del piso"]["pct"] > 0
    isp = por["Albañilería de una promoción de viviendas"]
    assert isp["inversion_sp"] and isp["certificaciones"] == 2 and isp["certificado_cent"] > 0
    # Ni la oficina (certificada entera), ni la cocina (certificada este mes), ni las que no se pueden certificar.
    assert "Reforma de oficina" not in por and "Cocina con electrodomésticos" not in por
    assert "Portal y escalera de la comunidad" not in por  # aceptada, aún no empezada
    # En febrero la cocina ya sale (su última certificación es de enero).
    febrero = hoy_obras.resumen(reformas, datetime(2027, 2, 1, 9, 0))
    assert "Cocina con electrodomésticos" in {c["nombre"] for c in febrero["por_certificar"]}


def test_desvios_cobros_y_caja(reformas):
    r = hoy_obras.resumen(reformas, AHORA)
    assert r["desvios"] == coste_obra.con_desvio(reformas)
    assert "Reforma de baño" in {d["nombre"] for d in r["desvios"]}
    pendientes = co.sin_cobrar(reformas)
    assert [f["id"] for f in r["sin_cobrar"]] == [f["id"] for f in pendientes]
    assert r["sin_cobrar_cent"] == sum(f["pendiente_cent"] for f in pendientes) > 0
    for f in r["sin_cobrar"]:
        assert f["dias"] == (HOY - date.fromisoformat(f["fecha"][:10])).days >= 0
        if f["tipo_iva_bp"] == 1000:
            assert f["nota"] == hoy_obras.NOTA_COBRO_10  # art. 91.Uno.2.10.º a), párrafo tercero
        elif not f["inversion_sp"]:
            assert f["nota"] is None
    assert {f["tipo_iva_bp"] for f in r["sin_cobrar"]} >= {1000, 2100}
    # La caja: la certificación de la oficina se cobra hoy por transferencia.
    c = r["caja"]
    cobrado = reformas.execute("SELECT IFNULL(SUM(importe_cent), 0), COUNT(*) FROM obra_cobro"
                               " WHERE substr(momento, 1, 10) = ?", (HOY.isoformat(),)).fetchone()
    assert c["obras_cent"] == cobrado[0] > 0 and c["cobros"] == cobrado[1] >= 1
    assert c["por_forma"]["transferencia"] >= c["obras_cent"] and c["total_cent"] == sum(c["por_forma"].values())
    assert c["cerrada"] is False


def test_el_jefe_de_obra_lo_ve_sin_importes(reformas):
    m = hoy_obras.resumen(reformas, AHORA, con_importes=False)
    assert not m["con_importes"]
    for clave in ("por_certificar", "desvios", "sin_cobrar", "sin_cobrar_cent", "caja"):
        assert clave not in m
    todo = hoy_obras.resumen(reformas, AHORA)
    assert m["total_abiertas"] == todo["total_abiertas"] and m["partes"] == todo["partes"]
    texto = repr(m)
    assert "_cent" not in texto


# --- API ------------------------------------------------------------------------------------------------------------

def test_api_hoy_por_rol(monkeypatch, tmp_path):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="minutes"))
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "reformas", ahora=AHORA, carpeta_archivos=tmp_path)
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = ({"Authorization": "Bearer " + tok}, p["id"])
    for rol in ("admin", "recepcion"):
        r = http.get("/api/hoy", headers=cab[rol][0])
        assert r.status_code == 200, r.text
        t = r.json()["reformas"]
        assert t["con_importes"] and t["sin_cobrar"] and t["caja"]["obras_cent"] > 0 and t["por_certificar"]
    r = http.get("/api/hoy", headers=cab["profesional"][0])
    assert r.status_code == 200
    j = r.json()
    t = j["reformas"]
    assert not t["con_importes"] and "sin_cobrar" not in t and "caja" not in t and "desvios" not in t
    assert j["caja"] is None and j["sin_cobrar"] is None  # como desde R1
    assert "_cent" not in repr(t)
    mias = [o for g in t["por_estado"] for o in g["obras"] if o["mia"]]
    assert mias and all(o["jefe_id"] == cab["profesional"][1] for o in mias)
    # Otro día no es «Hoy»: no se calcula.
    assert http.get("/api/hoy?dia=2027-01-04", headers=cab["admin"][0]).json()["reformas"] is None
    conn.close()


def test_hoy_de_otros_perfiles_no_cambia(tmp_path):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "taller", hoy=HOY)
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    p = conn.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": {x["nombre"]: x["pin"] for x in
                                                                        demo.EQUIPO_DEMO}[p["nombre"]]}).json()["token"]
    assert http.get("/api/hoy", headers={"Authorization": "Bearer " + tok}).json()["reformas"] is None
    conn.close()


# --- Demo rica (RP3) ------------------------------------------------------------------------------------------------

def test_la_demo_de_reformas_es_rica_rp3(reformas):
    c = reformas
    assert c.execute("SELECT COUNT(*) FROM obra").fetchone()[0] >= 12  # «unas 12 obras»
    assert {f[0] for f in c.execute("SELECT estado FROM obra")} == set(obras.ESTADOS)  # en todos los estados
    assert c.execute("SELECT COUNT(*) FROM partida").fetchone()[0] >= 150  # «banco de unas 150 partidas»
    # Certificaciones de varios meses.
    meses = {f[0][:7] for f in c.execute("SELECT periodo_hasta FROM obra_certificacion")}
    assert len(meses) >= 3
    # Partes con fotos y firma, pedidos y una obra con desvío.
    assert c.execute("SELECT COUNT(*) FROM obra_parte").fetchone()[0] >= 20
    assert c.execute("SELECT COUNT(*) FROM obra_parte_foto").fetchone()[0] >= 5
    assert c.execute("SELECT COUNT(*) FROM obra_parte WHERE firma_cliente_png IS NOT NULL").fetchone()[0] >= 10
    assert c.execute("SELECT COUNT(*) FROM obra_pedido").fetchone()[0] >= 5
    assert coste_obra.con_desvio(c)
    # Una al 10 % y una que no llega al 10 % porque los materiales pasan del 40 % (art. 91.Uno.2.10.º c).
    integral = _id(c, "Reforma integral del piso")
    cocina = _id(c, "Cocina con electrodomésticos")
    assert {f[0] for f in c.execute("SELECT tipo_iva_bp FROM obra_certificacion WHERE obra_id = ?", (integral,))} \
        == {1000}
    assert {f[0] for f in c.execute("SELECT tipo_iva_bp FROM obra_certificacion WHERE obra_id = ?", (cocina,))} \
        == {2100}
    req = {x["letra"]: x["estado"] for x in co.calcular(c, cocina, HOY, None, HOY)["iva"]["requisitos"]}
    assert req["a"] == "cumple" and req["b"] == "cumple" and req["c"] == "no_cumple"
    # Y una de subcontratista con inversión del sujeto pasivo, apuntada con la declaración firmada del destinatario
    # antes de empezar (RIVA art. 24 quater.6 y 7); su certificación saldría sin cuota.
    promo = _id(c, "Albañilería de una promoción de viviendas")
    isp = co.isp_vigente(c, promo)
    o = c.execute("SELECT * FROM obra WHERE id = ?", (promo,)).fetchone()
    assert o["tipo"] == "otra_constructora" and isp["aplica"] and isp["forma"] == "declaracion_firmada"
    assert isp["relacion"] == "contratista_principal" and isp["comunicado_el"] < o["inicio"]
    siguiente = co.calcular(c, promo, HOY, None, HOY)
    assert siguiente["iva"]["propuesto_bp"] == co.INVERSION and siguiente["iva"]["inversion_sp"]
    # Todo íntegro.
    for (cid,) in c.execute("SELECT id FROM obra_certificacion").fetchall():
        assert co.verificar(c, cid)
    for (pid,) in c.execute("SELECT id FROM obra_parte").fetchall():
        assert pa.verificar(c, pid)
