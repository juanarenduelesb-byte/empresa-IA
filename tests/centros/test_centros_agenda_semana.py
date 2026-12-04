"""B0: cita confirmada, agenda de semana con filtros, varios huecos y ficha con documentos. Todo inventado."""

from datetime import datetime

import pytest
from centros import agenda, db, demo, facturacion
from centros import app as app_mod
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

AHORA = datetime(2027, 1, 13, 12, 30)  # miércoles
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}


@pytest.fixture
def centro():
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "peluqueria", ahora=AHORA)
    http = TestClient(app_mod.crear_app(conn))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    tok = http.post("/api/sesion", json={"persona_id": ids["Sara Pons"], "pin": PINES["Sara Pons"]}).json()["token"]
    yield conn, http, {"Authorization": "Bearer " + tok}, ids
    conn.close()


def _pendiente_futura(conn):
    return conn.execute("SELECT id FROM cita WHERE estado = 'pendiente' AND llego_en IS NULL AND confirmada_en IS NULL"
                        " AND inicio > '2027-01-14' ORDER BY inicio LIMIT 1").fetchone()["id"]


def test_migracion_7_anade_confirmada():
    conn = db.abrir(":memory:")
    assert db.version(conn) >= 7
    assert "confirmada_en" in {f["name"] for f in conn.execute("PRAGMA table_info(cita)")}


def test_estado_visible():
    assert agenda.estado_visible("pendiente", None, None) == "pendiente"
    assert agenda.estado_visible("pendiente", None, "2027-01-12T10:00") == "confirmada"
    assert agenda.estado_visible("pendiente", "2027-01-13T10:00", "2027-01-12T10:00") == "en_centro"
    assert agenda.estado_visible("hecha", None, "x") == "hecha"
    assert agenda.estado_visible("no_vino", None, None) == "no_vino"


def test_confirmar_cita(centro):
    conn, http, cab, _ = centro
    cid = _pendiente_futura(conn)
    assert http.post(f"/api/citas/{cid}/confirmar", headers=cab).status_code == 200
    primera = conn.execute("SELECT confirmada_en FROM cita WHERE id = ?", (cid,)).fetchone()[0]
    assert primera
    # Volver a confirmar no cambia la hora apuntada.
    assert http.post(f"/api/citas/{cid}/confirmar", headers=cab).status_code == 200
    assert conn.execute("SELECT confirmada_en FROM cita WHERE id = ?", (cid,)).fetchone()[0] == primera
    # Sigue siendo pendiente: se puede mover y anular.
    assert conn.execute("SELECT estado FROM cita WHERE id = ?", (cid,)).fetchone()[0] == "pendiente"


def test_no_se_confirma_lo_hecho_ni_lo_que_ya_llego(centro):
    conn, http, cab, _ = centro
    hecha = conn.execute("SELECT id FROM cita WHERE estado = 'hecha' LIMIT 1").fetchone()[0]
    r = http.post(f"/api/citas/{hecha}/confirmar", headers=cab)
    assert r.status_code == 400 and "«hecha»" in r.json()["detalle"]
    llego = conn.execute("SELECT id FROM cita WHERE estado = 'pendiente' AND llego_en IS NOT NULL"
                         " LIMIT 1").fetchone()[0]
    with pytest.raises(DatoNoValido):
        agenda.marcar_confirmada(conn, llego, "2027-01-13T12:00")


def test_mensajes_de_estado_sin_nombres_tecnicos(centro):
    conn, http, cab, _ = centro
    cid = conn.execute("SELECT id FROM cita WHERE estado = 'no_vino' LIMIT 1").fetchone()[0]
    r = http.post(f"/api/citas/{cid}/anular", headers=cab)
    assert "no_vino" not in r.json()["detalle"] and "«no vino»" in r.json()["detalle"]


def test_agenda_semana_de_lunes_a_domingo(centro):
    _, http, cab, _ = centro
    r = http.get("/api/agenda?dia=2027-01-13&vista=semana", headers=cab).json()
    assert (r["desde"], r["hasta"]) == ("2027-01-11", "2027-01-17")
    assert [d["dia"] for d in r["dias"]][0] == "2027-01-11" and len(r["dias"]) == 7
    assert any(not d["tramos"] for d in r["dias"])  # el domingo cierra
    assert {c["inicio"][:10] for c in r["citas"]} <= {d["dia"] for d in r["dias"]}
    assert len({c["inicio"][:10] for c in r["citas"]}) >= 4
    assert all(c["estado"] != "anulada" for c in r["citas"])


def test_agenda_dia_sigue_igual(centro):
    _, http, cab, _ = centro
    r = http.get("/api/agenda?dia=2027-01-13", headers=cab).json()
    assert r["vista"] == "dia" and r["desde"] == r["hasta"] == "2027-01-13"
    assert r["tramos"] and r["columnas"]
    assert all(c["inicio"].startswith("2027-01-13") for c in r["citas"])


def test_filtro_por_profesional(centro):
    _, http, cab, ids = centro
    marta = ids["Marta Ruiz"]
    r = http.get(f"/api/agenda?dia=2027-01-13&vista=semana&persona_id={marta}", headers=cab).json()
    assert r["citas"] and all(c["persona_id"] == marta for c in r["citas"])
    assert [c["id"] for c in r["columnas"]] == [marta]
    assert http.get("/api/agenda?persona_id=9999", headers=cab).status_code == 404


def test_filtro_por_estado_y_recuento(centro):
    _, http, cab, _ = centro
    todo = http.get("/api/agenda?dia=2027-01-13&vista=semana", headers=cab).json()
    rec = todo["recuento"]
    assert rec["confirmada"] > 0 and rec["hecha"] > 0 and rec["en_centro"] > 0
    assert sum(v for k, v in rec.items() if k != "anulada") == len(todo["citas"])
    for est in ("confirmada", "en_centro", "hecha", "pendiente"):
        r = http.get(f"/api/agenda?dia=2027-01-13&vista=semana&estado={est}", headers=cab).json()
        assert len(r["citas"]) == rec[est]
        assert all(c["estado_visible"] == est for c in r["citas"])
    r = http.get("/api/agenda?dia=2027-01-13&estado=raro", headers=cab)
    assert r.status_code == 400
    assert http.get("/api/agenda?vista=mes", headers=cab).status_code == 400


def test_anuladas_solo_con_su_filtro(centro):
    conn, http, cab, _ = centro
    cid = _pendiente_futura(conn)
    dia = conn.execute("SELECT substr(inicio, 1, 10) FROM cita WHERE id = ?", (cid,)).fetchone()[0]
    agenda.anular_cita(conn, cid)
    r = http.get(f"/api/agenda?dia={dia}", headers=cab).json()
    assert cid not in {c["id"] for c in r["citas"]}
    r = http.get(f"/api/agenda?dia={dia}&estado=anulada", headers=cab).json()
    assert cid in {c["id"] for c in r["citas"]}


def test_varios_huecos_repartidos(centro):
    conn, http, cab, ids = centro
    servicio = conn.execute("SELECT id, duracion_min FROM servicio ORDER BY id LIMIT 1").fetchone()
    r = http.get(f"/api/huecos?servicio_id={servicio['id']}&desde=2027-01-14T09:00&cuantos=6", headers=cab).json()
    lista = r["huecos"]
    assert 1 <= len(lista) <= 6
    assert len({h["inicio"][:13] for h in lista}) == len(lista)  # uno por hora como mucho
    assert [h["inicio"] for h in lista] == sorted(h["inicio"] for h in lista)
    for h in lista:  # cada hueco está libre de verdad para esa persona
        assert not agenda.solapes(conn, h["inicio"], h["fin"], persona_id=h["persona_id"])
        assert h["persona"]
    # Con profesional elegido, todos son suyos; y el primero coincide con el primer hueco de siempre.
    marta = ids["Marta Ruiz"]
    r = http.get(f"/api/huecos?servicio_id={servicio['id']}&desde=2027-01-14T09:00&persona_id={marta}",
                 headers=cab).json()["huecos"]
    assert r and all(h["persona_id"] == marta for h in r)
    primero = agenda.primer_hueco(conn, servicio["id"], "2027-01-14T09:00", persona_id=marta)
    assert r[0]["inicio"] == primero.inicio


def test_huecos_valida_el_numero():
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "peluqueria", ahora=AHORA)
    with pytest.raises(DatoNoValido):
        agenda.huecos(conn, 1, "2027-01-14T09:00", limite=0)


def test_ficha_con_linea_de_tiempo_y_documentos(centro):
    conn, http, cab, _ = centro
    cli = conn.execute("SELECT cliente_id FROM ticket WHERE cliente_id IS NOT NULL GROUP BY cliente_id"
                       " ORDER BY COUNT(*) DESC LIMIT 1").fetchone()[0]
    d = http.get(f"/api/clientes/{cli}", headers=cab).json()
    assert d["citas"] and all("estado_visible" in c and "fin" in c for c in d["citas"])
    assert any(c["ticket_numero"] for c in d["citas"] if c["estado"] == "hecha")
    assert d["tickets"] and all(t["concepto"] and t["formas"] for t in d["tickets"])
    antes = len(d["documentos"])  # la demo ya trae facturas emitidas (B1)
    assert all(x["tipo"] == "factura" for x in d["documentos"])
    # Una factura nueva del cliente aparece como documento, la primera de la lista.
    t = next(t for t in d["tickets"] if facturacion.factura_vigente(conn, t["id"]) is None)
    # Con fecha de hoy, como hace la pantalla (un ticket de otro día no puede ir hacia atrás en la serie).
    r = http.post("/api/facturas", headers=cab, json={"ticket_id": t["id"], "tipo": "simplificada",
                                                      "fecha": AHORA.date().isoformat()})
    assert r.status_code == 201, r.text
    docs = http.get(f"/api/clientes/{cli}", headers=cab).json()["documentos"]
    assert len(docs) == antes + 1 and r.json()["codigo"] in [x["titulo"][8:] for x in docs]
    nueva = next(x for x in docs if x["titulo"] == "Factura " + r.json()["codigo"])
    assert nueva["tipo"] == "factura" and nueva["importe_cent"] == t["total_cent"]
