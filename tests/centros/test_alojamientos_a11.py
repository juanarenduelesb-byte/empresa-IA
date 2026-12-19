"""A11 (19/12/2026): arreglos de la auditoría de Alojamientos (A10, `servicios/oficios/alojamientos/AUDITORIA.md`).

Sin norma nueva. Lo que se cita está leído en el BOE y copiado en `servicios/oficios/alojamientos/normativa.md`:
RD 933/2021, art. 6.3 a) y b) (plazo de 24 horas desde la anulación y desde la llegada) y anexo I A.3 (datos del
viajero: A.3.h nacionalidad, A.3.j residencia, A.3.n número de viajeros); RD 1619/2012, art. 15 (rectificativas).
Todo inventado: el alojamiento, los huéspedes y sus documentos.

- F1: Limpieza no ve ni toca la lista de espera (clientes con su teléfono), ni recibe sus candidatos al anular.
- F2: Informes suman las facturas de estancia (y restan sus rectificativas) y dan la ocupación de las unidades.
- F3 y F7: la demo de alojamientos no trae citas, tickets, bonos ni lista de espera de un centro; su agenda son las
  entregas de llaves de las llegadas de verdad, y la cita no lleva «Ha llegado» (eso es de la reserva, art. 6.3 b).
- F4: la caja del alojamiento solo vende productos.
- F5, F6, F9 y F11: pantalla. F8 y F10: demo.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest
from centros import alojamientos as al
from centros import alojamientos_factura as af
from centros import alojamientos_parte as ap
from centros import app as app_mod
from centros import db, demo, espera, informes
from fastapi.testclient import TestClient

DIA = "2027-01-11"
AHORA = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}
WEB = Path(__file__).resolve().parents[2] / "servicios" / "clinicas-y-centros" / "programa" / "centros" / "web"
APP_JS = (WEB / "app.js").read_text(encoding="utf-8")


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


# --- F1: la lista de espera no es de Limpieza -----------------------------------------------------------------------

def test_f1_limpieza_no_ve_ni_toca_la_lista_de_espera(api):
    conn, http, cab = api
    servicio = conn.execute("SELECT id FROM servicio ORDER BY id").fetchone()["id"]
    cli = conn.execute("SELECT id FROM cliente ORDER BY id").fetchone()["id"]
    recep = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion'").fetchone()["id"]
    eid = espera.apuntar(conn, cli, servicio, recep, DIA, nota="Quiere venir antes (inventado)")
    conn.commit()
    limp = cab["profesional"]
    assert http.get("/api/espera", headers=limp).json() == {"espera": []}
    vista = http.get("/api/espera", headers=cab["recepcion"]).json()["espera"]
    assert [e["id"] for e in vista] == [eid]  # recepción y el dueño sí la llevan
    r = http.post("/api/espera", headers=limp, json={"cliente_id": cli, "servicio_id": servicio, "desde": DIA})
    assert r.status_code == 403 and "recepción" in r.text
    for ruta in ("avisado", "quitar"):
        assert http.post(f"/api/espera/{eid}/{ruta}", headers=limp).status_code == 403
    assert http.post(f"/api/espera/{eid}/citar", headers=limp,
                     json={"persona_id": recep, "inicio": f"{DIA}T17:00"}).status_code in (403, 422)
    assert conn.execute("SELECT COUNT(*) FROM espera").fetchone()[0] == 1  # nada cambió
    # Sin el botón en su agenda.
    assert "if (!esJefeObra() && !esLimpieza()) filtros.append(" in APP_JS


def test_f1_al_anular_una_cita_limpieza_no_recibe_candidatos_de_la_espera(api):
    conn, http, cab = api
    cita = conn.execute("SELECT id, inicio, persona_id FROM cita WHERE estado = 'pendiente' ORDER BY inicio"
                        ).fetchone()
    servicio = conn.execute("SELECT servicio_id FROM cita WHERE id = ?", (cita["id"],)).fetchone()[0]
    cli = conn.execute("SELECT id FROM cliente ORDER BY id DESC").fetchone()["id"]
    recep = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion'").fetchone()["id"]
    espera.apuntar(conn, cli, servicio, recep, cita["inicio"][:10])
    conn.commit()
    r = http.post(f"/api/citas/{cita['id']}/anular", headers=cab["profesional"])
    assert r.status_code == 200 and r.json()["espera"] == []


# --- F2: Informes desde las estancias y ocupación de las unidades ---------------------------------------------------

def test_f2_informes_suman_las_estancias_y_restan_sus_rectificativas(api):
    conn, http, cab = api
    assert http.get(f"/api/informes?desde={DIA}&hasta={DIA}", headers=cab["recepcion"]).status_code == 403
    r = http.get(f"/api/informes?desde=2027-01-01&hasta={DIA}", headers=cab["admin"]).json()
    facturas = conn.execute(f"SELECT COUNT(*), COALESCE(SUM(total_cent), 0) FROM factura f WHERE "  # noqa: S608
                            f"{af.FACTURAS_ESTANCIA} AND substr(f.fecha, 1, 10) BETWEEN '2027-01-01' AND ?",
                            (DIA,)).fetchone()
    assert facturas[0] >= 1  # la demo factura estancias de la última semana (A9)
    assert r["estancias"] == facturas[0] and r["estancias_cent"] == facturas[1]
    assert r["tickets"] == 0 and r["total_cent"] == facturas[1]  # F3: sin tickets de centro
    assert sum(p["total_cent"] for p in r["serie"]["puntos"]) == facturas[1]
    # La rectificativa (RD 1619/2012, art. 15) resta, y no cuenta como otra estancia.
    fid = conn.execute("SELECT factura_id FROM reserva_factura ORDER BY id").fetchone()[0]
    total = conn.execute("SELECT total_cent FROM factura WHERE id = ?", (fid,)).fetchone()[0]
    dueno = conn.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()["id"]
    af.rectificar(conn, fid, "Precio mal apuntado (inventado)", dueno, momento=AHORA)
    conn.commit()
    r2 = http.get(f"/api/informes?desde=2027-01-01&hasta={DIA}", headers=cab["admin"]).json()
    assert r2["estancias"] == r["estancias"] and r2["estancias_cent"] == r["estancias_cent"] - total


def test_f2_ocupacion_de_las_unidades_por_noches(api):
    conn, http, _cab = api
    o = informes.ocupacion_unidades(conn, datetime(2027, 1, 1).date(), datetime(2027, 1, 10).date())
    unidades = al.unidades(conn)
    assert {u["unidad"] for u in o["unidades"]} == {u["nombre"] for u in unidades}
    assert o["noches_posibles"] == 10 * len(unidades)
    # Cada unidad, contada a mano con las reservas confirmadas (la anulada no cuenta).
    for u in o["unidades"]:
        noches = set()
        for f in conn.execute("SELECT llegada, salida FROM reserva WHERE unidad_id = ? AND estado = 'confirmada'",
                              (u["unidad_id"],)):
            d = datetime.fromisoformat(f["llegada"]).date()
            while d < datetime.fromisoformat(f["salida"]).date():
                if "2027-01-01" <= d.isoformat() <= "2027-01-10":
                    noches.add(d)
                d = d.fromordinal(d.toordinal() + 1)
        assert u["noches_ocupadas"] == len(noches), u["unidad"]
    assert o["ocupacion_pct"] == round(100 * o["noches_ocupadas"] / o["noches_posibles"])


def test_f2_sin_unidades_los_informes_no_cambian():
    conn = db.abrir(":memory:")
    r = informes.resumen(conn, "2027-01-01", DIA)
    assert r["ocupacion_unidades"] is None and r["estancias"] == 0 and r["estancias_cent"] == 0
    conn.close()


def test_f2_la_pantalla_de_informes_del_alojamiento():
    assert '"Estancias facturadas"' in APP_JS and '"Ocupación de las unidades"' in APP_JS
    assert "function ocupacionUnidades(r)" in APP_JS and '"Ocupación por unidad"' in APP_JS
    # Ni «Por profesional» (Limpieza no factura) ni servicios ni ocupación de la agenda.
    assert ('tieneModulo("reservas") ? h("div", { class: "columnas-informe" }, ocupacionUnidades(r), '
            'h("div", { class: "pila" }, clientes, productos))') in APP_JS


# --- F3 y F7: la demo de alojamientos sin agenda ni caja de centro --------------------------------------------------

def test_f3_la_demo_no_trae_tickets_bonos_ni_espera_y_su_agenda_son_las_llegadas(api):
    conn, _http, _cab = api
    for tabla in ("ticket", "bono", "espera"):
        assert conn.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0] == 0, tabla  # noqa: S608
    citas = conn.execute("SELECT c.*, s.nombre AS servicio FROM cita c JOIN servicio s ON s.id = c.servicio_id"
                         " ORDER BY c.inicio").fetchall()
    assert citas
    for c in citas:
        assert c["servicio"] == "Entrega de llaves y bienvenida" and c["estado"] == "pendiente"
        r = conn.execute("SELECT * FROM reserva WHERE estado = 'confirmada' AND cliente_id = ? AND llegada = ?",
                         (c["cliente_id"], c["inicio"][:10])).fetchone()
        assert r is not None, c["inicio"]  # cada cita es la llegada de una reserva de su titular
        assert c["inicio"][11:16] >= r["hora_llegada"] and c["inicio"] >= f"{DIA}T09:00"
    # Ninguna limpieza repetida en la agenda: van en su módulo.
    assert not [c for c in citas if "impieza" in c["servicio"] or "ropa" in c["servicio"]]


def test_f7_la_cita_no_lleva_ha_llegado_ni_cobrar_en_el_alojamiento():
    assert 'pendiente && !c.llego_en && !tieneModulo("reservas") ? h("button"' in APP_JS
    assert 'c.estado === "pendiente" && !c.llego_en && !tieneModulo("reservas") ? h("button"' in APP_JS
    assert '!tieneModulo("ordenes") && !tieneModulo("reservas") && !c.cobrada' in APP_JS


# --- F4: la caja del alojamiento solo vende productos --------------------------------------------------------------

def test_f4_la_caja_no_vende_servicios_ni_bonos(api):
    conn, http, cab = api
    servicio = conn.execute("SELECT id FROM servicio WHERE precio_cent > 0 ORDER BY id").fetchone()["id"]
    r = http.post("/api/cobros", headers=cab["recepcion"], json={
        "lineas": [{"tipo": "servicio", "ref_id": servicio, "precio_unit_cent": 4000}],
        "pagos": [{"forma": "efectivo", "importe_cent": 4000}]})
    assert r.status_code == 400 and "desde su reserva" in r.text
    r = http.post("/api/cobros", headers=cab["recepcion"], json={
        "lineas": [{"tipo": "bono", "ref_id": servicio, "sesiones": 5, "precio_unit_cent": 16000}],
        "pagos": [{"forma": "efectivo", "importe_cent": 16000}]})
    assert r.status_code == 400
    assert conn.execute("SELECT COUNT(*) FROM ticket").fetchone()[0] == 0
    # Un extra dado de alta como producto sí se vende.
    pid = conn.execute("INSERT INTO producto (nombre, precio_cent, stock) VALUES ('Saco de leña (inventado)', 800, 5)"
                       ).lastrowid
    conn.commit()
    r = http.post("/api/cobros", headers=cab["recepcion"], json={
        "lineas": [{"tipo": "producto", "ref_id": pid}], "pagos": [{"forma": "efectivo", "importe_cent": 800}]})
    assert r.status_code in (200, 201), r.text
    assert 'tieneModulo("reservas") ? "Aquí se venden los extras como productos sueltos' in APP_JS


# --- F5: menos teclas en la llegada --------------------------------------------------------------------------------

def test_f5_atajos_del_titular_y_de_la_residencia_en_el_parte():
    assert "El titular es el primer viajero: ${p.estancia.titular}" in APP_JS
    assert "Misma residencia y nacionalidad que ${" in APP_JS
    # Solo copia nacionalidad (A.3.h) y residencia (A.3.j), y no guarda: se revisa con el documento delante.
    assert 'filter((k) => k === "nacionalidad" || k.startsWith("residencia_"))' in APP_JS


# --- F6, F9 y F11: textos y pantalla -------------------------------------------------------------------------------

def test_f6_f9_f11_textos_del_alojamiento():
    assert 'tieneModulo("reservas") ? "alojamiento" : "centro"' in APP_JS
    assert ('tieneModulo("reservas") ? null : h("span", { class: "etiqueta gris" }, `${euros(gastado)} en total`)'
            in APP_JS)
    assert "faltan los partes de ${m[1]} de los ${m[2]} viajeros" in APP_JS
    assert ".campo-fecha.mes-entero .f-mes { min-width: 128px; }" in (WEB / "app.css").read_text(encoding="utf-8")


def test_f9_el_texto_de_viajeros_que_faltan_es_el_del_modulo(api):
    conn, _http, _cab = api
    manana = conn.execute("SELECT r.id FROM reserva r WHERE r.llegada = '2027-01-12' AND r.estado = 'confirmada'"
                          " AND r.viajeros > 1 AND EXISTS (SELECT 1 FROM viajero v WHERE v.reserva_id = r.id)"
                          ).fetchone()
    if manana is None:
        pytest.skip("La demo no tiene mañana una reserva de varios con el parte a medias")
    f = ap.faltan(conn, manana["id"])[0]
    assert f["campo"] == "viajeros" and f["texto"].startswith("Faltan ")  # lo que lee textoFaltanParte


# --- F8 y F10: la demo ---------------------------------------------------------------------------------------------

def test_f8_la_baja_de_la_anulada_se_ve_pendiente_al_arrancar(api):
    conn, _http, _cab = api
    rid = conn.execute("SELECT id FROM reserva WHERE estado = 'anulada'").fetchone()["id"]
    plazos = [p for p in ap.plazos(conn, rid, AHORA) if p["tipo"] == "anulacion"]
    assert plazos and plazos[0]["estado"] == "pendiente"  # art. 6.3 a): 24 horas desde la anulación


def test_f10_en_la_demo_el_titular_es_el_primer_viajero(api):
    conn, _http, _cab = api
    filas = conn.execute(
        "SELECT c.nombre, c.apellidos, v.nombre AS vn, v.apellido1 AS va FROM reserva r"
        " JOIN cliente c ON c.id = r.cliente_id JOIN viajero v ON v.reserva_id = r.id AND v.orden = 1").fetchall()
    assert filas
    for f in filas:
        assert f["vn"] == f["nombre"] and f["apellidos"].startswith(f["va"])
