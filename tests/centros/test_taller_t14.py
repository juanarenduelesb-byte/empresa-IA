"""T14 (14/12/2026): la pantalla «Hoy» del taller (TP1) y la demo rica del taller (TP3).

«Hoy» del taller (`hoy_taller.py`): coches dentro por estado, entregas de hoy, averías ocultas con la cuenta atrás,
pendiente de cobrar y caja. El mecánico lo ve sin clientes ni importes (como en «Mi trabajo», T7).

Del RD 1457/1986 (texto consolidado del BOE, copia literal en `servicios/oficios/taller/normativa.md`) solo se usa:
- art. 14.2.f: «La fecha prevista de entrega del vehículo ya reparado, a partir de la aceptación del presupuesto», y
  art. 14.7.1.e: «Fecha prevista de entrega, bien del presupuesto solicitado, bien del vehículo reparado» → de ahí
  salen las «Entregas de hoy» (la misma fecha que usa el tablero, T6);
- art. 14.6: las averías ocultas «deberán ser puestos en conocimiento del usuario en el plazo máximo de cuarenta y
  ocho horas, con expresión de su importe, y solamente previa conformidad expresa del mismo podrá realizarse la
  reparación» → la cuenta atrás de las que no se han avisado y las que esperan respuesta.
Taller, clientes, matrículas, aseguradoras y proveedores inventados.
"""

from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import db, demo, factura_taller, hoy_taller, tablero_taller, vehiculos
from fastapi.testclient import TestClient

AHORA = datetime(2026, 12, 14, 11, 0)  # lunes
HOY = AHORA.date().isoformat()
NORMATIVA = Path(__file__).resolve().parents[2] / "servicios" / "oficios" / "taller" / "normativa.md"
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}


@pytest.fixture(scope="module")
def taller(tmp_path_factory):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "taller", ahora=AHORA, carpeta_archivos=tmp_path_factory.mktemp("archivos"))
    return conn


def _normativa() -> str:
    return " ".join(NORMATIVA.read_text(encoding="utf-8").split())


def test_las_citas_del_rd_estan_en_la_copia_del_boe():
    texto = _normativa()
    for cita in ("La fecha prevista de entrega del vehículo ya reparado, a partir de la aceptación del presupuesto",
                 "Fecha prevista de entrega, bien del presupuesto solicitado, bien del vehículo reparado",
                 "en el plazo máximo de cuarenta y ocho horas, con expresión de su importe, y solamente previa "
                 "conformidad expresa del mismo podrá realizarse la reparación"):
        assert cita in texto, cita
    codigo = " ".join(Path(hoy_taller.__file__).read_text(encoding="utf-8").split())
    for articulo in ("art. 14.2.f", "art. 14.7.1.e", "art. 14.6"):
        assert articulo in codigo


def test_hoy_tiene_los_coches_dentro_por_estado_y_ninguno_entregado(taller):
    r = hoy_taller.resumen(taller, AHORA)
    assert [c["estado"] for c in r["dentro"]] == list(hoy_taller.DENTRO)
    assert "entregado" not in hoy_taller.DENTRO
    # Los mismos coches que el tablero, sin los entregados; en cada estado hay al menos uno en la demo (TP3).
    t = tablero_taller.tablero(taller, AHORA)
    for c in r["dentro"]:
        assert c["coches"], c["estado"]
        assert {x["id"] for x in c["coches"]} == {x["id"] for col in t["columnas"] if col["estado"] == c["estado"]
                                                    for x in col["coches"]}
    assert r["total_dentro"] == sum(len(c["coches"]) for c in r["dentro"]) == t["total"]
    assert r["con_retraso"] == t["con_retraso"] >= 1


def test_entregas_de_hoy_por_la_fecha_prevista_del_presupuesto_o_del_resguardo(taller):
    r = hoy_taller.resumen(taller, AHORA)
    assert r["entregas_hoy"], "la demo trae entregas previstas para hoy"
    for x in r["entregas_hoy"]:
        assert x["entrega_prevista"] == HOY and x["estado"] != "entregado"
    # Primero los que ya están listos.
    estados = [x["estado"] == "listo" for x in r["entregas_hoy"]]
    assert estados == sorted(estados, reverse=True) and any(estados) and not all(estados)
    # Los entregados hoy, aparte (y solo los de hoy).
    assert r["entregados_hoy"]
    for x in r["entregados_hoy"]:
        e = taller.execute("SELECT momento FROM orden_estado WHERE orden_id = ? AND hasta = 'entregado'",
                           (x["id"],)).fetchone()["momento"]
        assert e[:10] == HOY
    # Mañana, lo que hoy está previsto para hoy ya no sale (pasa a ir con retraso en el tablero).
    manana = hoy_taller.resumen(taller, AHORA + timedelta(days=1))
    assert not {x["id"] for x in manana["entregas_hoy"]} & {x["id"] for x in r["entregas_hoy"]}


def test_averias_ocultas_con_la_cuenta_atras_de_48_horas(taller):
    r = hoy_taller.resumen(taller, AHORA)
    sin_avisar = [a for a in r["ocultas"] if a["estado"] == "detectada"]
    esperando = [a for a in r["ocultas"] if a["estado"] == "avisada"]
    assert sin_avisar and esperando
    # Primero las que hay que avisar; después las que esperan respuesta.
    assert r["ocultas"].index(sin_avisar[-1]) < r["ocultas"].index(esperando[0])
    a = sin_avisar[0]
    detectada = datetime.fromisoformat(a["detectada_en"])
    assert datetime.fromisoformat(a["vence"]) == detectada + timedelta(hours=48)  # art. 14.6
    assert a["minutos_quedan"] == int((detectada + timedelta(hours=48) - AHORA).total_seconds() // 60)
    assert a["importe_cent"] > 0  # «con expresión de su importe»
    # Pasadas las 48 horas sigue saliendo, con el plazo pasado.
    tarde = hoy_taller.resumen(taller, detectada + timedelta(hours=49))
    b = next(x for x in tarde["ocultas"] if x["id"] == a["id"])
    assert b["minutos_quedan"] < 0 and b["fuera_de_plazo"]
    assert esperando[0]["estado_texto"] == "Esperando respuesta" and esperando[0]["minutos_quedan"] is None


def test_pendiente_de_cobrar_y_caja_con_las_facturas_del_taller(taller):
    r = hoy_taller.resumen(taller, AHORA)
    pendientes = factura_taller.sin_cobrar(taller)
    assert r["sin_cobrar"] == pendientes and len(pendientes) >= 3
    assert r["sin_cobrar_cliente_cent"] + r["sin_cobrar_aseguradora_cent"] == sum(f["pendiente_cent"]
                                                                                 for f in pendientes)
    # Una cobrada en parte: sale por lo que falta.
    assert any(0 < f["pendiente_cent"] < f["total_cent"] for f in pendientes)
    c = r["caja"]
    cobrado = taller.execute("SELECT IFNULL(SUM(importe_cent), 0), COUNT(*) FROM factura_cobro"
                             " WHERE substr(momento, 1, 10) = ?", (HOY,)).fetchone()
    assert c["facturas_cent"] == cobrado[0] > 0 and c["facturas_cobros"] == cobrado[1]
    assert c["total_cent"] == c["tickets_cent"] + c["facturas_cent"]  # antes «Cobrado hoy» solo contaba tickets
    assert sum(c["por_forma"].values()) == c["total_cent"]


def test_el_mecanico_lo_ve_sin_clientes_ni_importes(taller):
    m = hoy_taller.resumen(taller, AHORA, con_importes=False)
    assert not m["con_importes"]
    assert "sin_cobrar" not in m and "caja" not in m
    for x in (x for c in m["dentro"] for x in c["coches"]):
        assert "cliente" not in x and "aceptado_cent" not in x and "foto" not in x
    for a in m["ocultas"]:
        assert "importe_cent" not in a
    assert m["total_dentro"] == hoy_taller.resumen(taller, AHORA)["total_dentro"]


def test_la_demo_del_taller_es_rica_tp3(taller):
    hoy = AHORA.date()
    assert taller.execute("SELECT COUNT(*) FROM vehiculo").fetchone()[0] >= 55  # «unos 60 coches»
    estados = {f[0] for f in taller.execute("SELECT DISTINCT estado FROM orden")}
    assert set(vehiculos.ESTADOS_ORDEN) - {"anulada"} <= estados  # órdenes en todos los estados
    primera = taller.execute("SELECT MIN(entrada) FROM orden").fetchone()[0]
    assert date.fromisoformat(primera[:10]) <= hoy - timedelta(days=21)  # de varias semanas
    assert taller.execute("SELECT COUNT(*) FROM orden WHERE estado = 'entregado'").fetchone()[0] >= 15
    assert taller.execute("SELECT COUNT(DISTINCT aseguradora_id) FROM orden_siniestro").fetchone()[0] == 2
    assert taller.execute("SELECT COUNT(*) FROM orden_siniestro").fetchone()[0] == 2
    assert taller.execute("SELECT COUNT(*) FROM pedido_pieza WHERE estado = 'pedido'").fetchone()[0] >= 1
    assert taller.execute("SELECT COUNT(*) FROM orden_trabajo_garantia").fetchone()[0] >= 1  # un coche en garantía
    # Las facturas del taller, en orden de fecha y número, y su documento cuadra con su huella.
    facturas = taller.execute("SELECT f.id, f.serie, f.numero, f.fecha FROM orden_factura x"
                              " JOIN factura f ON f.id = x.factura_id ORDER BY f.serie, f.numero").fetchall()
    assert len(facturas) >= 15
    for a, b in zip(facturas, facturas[1:], strict=False):
        if a["serie"] == b["serie"]:
            assert a["fecha"] <= b["fecha"]
    assert all(factura_taller.verificar(taller, f["id"]) for f in facturas)
    # Ningún coche entregado del historial está sin cobrar si no es de los que pagan después.
    cobradas = taller.execute("SELECT COUNT(DISTINCT factura_id) FROM factura_cobro").fetchone()[0]
    assert cobradas >= len(facturas) - 4


@pytest.mark.parametrize("ahora", [datetime(2027, 1, 4, 9, 30), datetime(2026, 12, 12, 18, 0),
                                   datetime(2026, 12, 14, 3, 20)])
def test_la_demo_del_taller_se_monta_cualquier_dia(ahora, tmp_path):
    # En enero fallaba: un coche del año pasado dado de alta hace más de un año (repaso T14). También en sábado y de
    # madrugada (lo de hoy se queda a la hora de abrir la demo como mucho).
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "taller", ahora=ahora, carpeta_archivos=tmp_path)
    r = hoy_taller.resumen(conn, ahora)
    assert r["total_dentro"] >= 8 and r["ocultas"]
    assert conn.execute("SELECT MAX(creado) FROM orden_factura").fetchone()[0] <= ahora.isoformat()


def _http(monkeypatch, taller, hora="11:00"):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{HOY}T{hora}")
    http = TestClient(app_mod.crear_app(taller))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = taller.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return http, cab


def test_api_hoy_del_taller_por_roles(monkeypatch, taller):
    http, cab = _http(monkeypatch, taller)
    for rol in ("admin", "recepcion"):
        r = http.get(f"/api/hoy?dia={HOY}", headers=cab[rol])
        assert r.status_code == 200, r.text
        t = r.json()["taller"]
        assert t["con_importes"] and t["caja"]["total_cent"] >= t["caja"]["facturas_cent"] > 0
        assert t["sin_cobrar"] and any("cliente" in x for c in t["dentro"] for x in c["coches"])
    r = http.get(f"/api/hoy?dia={HOY}", headers=cab["profesional"]).json()
    t = r["taller"]
    assert not t["con_importes"] and "caja" not in t and "sin_cobrar" not in t
    assert all("cliente" not in x for c in t["dentro"] for x in c["coches"])
    assert all("importe_cent" not in a for a in t["ocultas"])
    # Tampoco por el resto de «Hoy»: sin caja ni cobros pendientes ni precios en las citas.
    assert r["caja"] is None and r["sin_cobrar"] is None and r["sin_cobrar_anteriores"] is None
    assert all("precio_cent" not in c for c in r["citas"])
    # Otro día: el taller es lo de ahora, no se calcula para un día que no es hoy.
    assert http.get("/api/hoy?dia=2026-12-10", headers=cab["admin"]).json()["taller"] is None


def test_api_otro_sector_no_tiene_hoy_del_taller(monkeypatch, tmp_path):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{HOY}T11:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "peluqueria", ahora=AHORA)
    http = TestClient(app_mod.crear_app(conn))
    p = conn.execute("SELECT id, nombre FROM persona WHERE rol = 'profesional' ORDER BY id").fetchone()
    tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
    r = http.get(f"/api/hoy?dia={HOY}", headers={"Authorization": "Bearer " + tok}).json()
    assert r["taller"] is None
    assert r["caja"] is not None  # en centros la profesional sigue viendo lo de antes


def test_la_web_tiene_el_hoy_del_taller():
    web = Path(app_mod.__file__).parent / "web"
    js = (web / "app.js").read_text(encoding="utf-8")
    for trozo in ("function pintaHoyTaller(", "if (r.taller) return pintaHoyTaller(", "function cuentaAtrasOculta(",
                  '"Coches dentro"', '"Entregas de hoy"', '"Averías ocultas"', '"Pendiente de cobrar"', '"Caja de hoy"',
                  "art. 14.6", "art. 14.2.f"):
        assert trozo in js, trozo
    assert ".fila-coche-hoy" in (web / "app.css").read_text(encoding="utf-8")
