"""K5 (22/12/2026): «Hoy» del concesionario por rol (CP1) y la demo que lo llena (CP3). Todo inventado."""

import json
from datetime import datetime

import pytest
from centros import app as app_mod
from centros import coches, db, demo, facturacion, hoy_coches
from centros import mesa_coches as mesa
from centros import venta_coches as venta
from centros.clientes import crear_cliente
from fastapi.testclient import TestClient

AHORA = datetime(2027, 1, 11, 9, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO + demo.EQUIPO_COMPLETO}
DE_GESTION = {"lotes_por_decidir", "lotes_sin_resultado", "sin_reglas", "stock", "parado_dias", "parados", "anio",
              "por_cobrar", "por_devolver"}


def claves(x):
    if isinstance(x, dict):
        return set(x) | {k for v in x.values() for k in claves(v)}
    return {k for v in x for k in claves(v)} if isinstance(x, list) else set()


def _coche(conn, n, fecha, estado="a_la_venta", venta_cent=1_000_000):
    return coches.crear(conn, {"matricula": f"{n:04d}XXA", "marca": "Norvia", "modelo": f"Ibis {n}", "km": 90_000,
                               "estado": estado, "precio_cent": venta_cent},
                        {"fecha": fecha, "canal": "subasta", "tributacion": "rebu", "precio_cent": 800_000,
                         "vendedor_nombre": "Subastas Ejemplo", "documento_numero": f"S-{n}"}, 1, AHORA)


@pytest.fixture
def listo(conn):
    facturacion.datos_emisor(conn, "B00000000", "Calle Ejemplo 1")
    return conn


def _cliente(conn, nombre):
    return crear_cliente(conn, nombre, "García Prieto", telefono="600000101", fiscal_nif="00000000T",
                         fiscal_direccion="Calle Inventada 1, Ejemplo")


def test_sin_nada_no_falla(conn):
    r = hoy_coches.resumen(conn, AHORA, True)
    assert r["stock"]["coches"] == 0 and r["sin_reglas"] and not r["lotes_por_decidir"] and not r["entregas"]


@pytest.mark.parametrize("comprado,parado,anio", [
    ("2026-10-14", False, None),  # 89 días
    ("2026-10-13", True, None),  # 90 días: parado
    ("2026-01-12", True, "pronto"),  # le queda un día
    ("2026-01-10", True, "pasado"),
])
def test_parados_y_el_anio(listo, comprado, parado, anio):
    _coche(listo, 1, comprado)
    r = hoy_coches.resumen(listo, AHORA, True)
    assert len(r["parados"]) == parado
    assert [x["situacion"] for x in r["anio"]] == ([anio] if anio else [])


def test_los_papeles_que_faltan_no_salen_de_un_coche_en_camino_y_va_primero_el_reservado(listo):
    _coche(listo, 1, "2027-01-02", "en_camino")
    _coche(listo, 2, "2027-01-02", "preparacion")
    tres = _coche(listo, 3, "2027-01-02")
    venta.reservar(listo, tres, {"cliente_id": _cliente(listo, "Lucía"), "precio_cent": 1_000_000, "senal_cent": 30_000,
                                 "forma": "tarjeta", "hasta": "2027-01-12",
                                 "condiciones": "Se devuelve entera."}, 1, momento=AHORA)
    r = hoy_coches.resumen(listo, AHORA, False)
    assert [x["modelo"] for x in r["papeles"]] == ["Ibis 3", "Ibis 2"]
    assert r["senales"][0]["vencida"] is False
    despues = hoy_coches.resumen(listo, datetime(2027, 1, 13, 9, 0), False)
    assert despues["senales"][0]["vencida"] is True


def test_vendido_pasa_de_entrega_a_por_cobrar_y_anulado_a_por_devolver(listo):
    cid, cl = _coche(listo, 1, "2027-01-02"), _cliente(listo, "Lucía")
    v = venta.vender(listo, cid, {"cliente_id": cl, "precio_cent": 1_000_000, "consumidor": True, "garantia_meses": 12,
                                  "garantia_pactada": True}, 1, momento=AHORA)
    venta.cobrar(listo, cid, "transferencia", 400_000, 1, momento=AHORA)
    r = hoy_coches.resumen(listo, AHORA, True)
    assert [(x["falta_cent"], x["cliente"]) for x in r["entregas"]] == [(600_000, "Lucía García Prieto")]
    assert not r["por_cobrar"] and not r["por_devolver"] and r["stock"]["coches"] == 0
    factura = listo.execute("SELECT factura_id FROM coche_venta").fetchone()[0]
    assert v
    venta.rectificar(listo, factura, "El cliente se echa atrás", 1, momento=AHORA)
    r = hoy_coches.resumen(listo, AHORA, True)
    assert not r["entregas"] and [x["importe_cent"] for x in r["por_devolver"]] == [400_000]


def test_entregado_sin_pagar_del_todo_sale_por_cobrar(listo):
    cid, cl = _coche(listo, 1, "2027-01-02"), _cliente(listo, "Lucía")
    venta.vender(listo, cid, {"cliente_id": cl, "precio_cent": 1_000_000, "consumidor": True, "garantia_meses": 12,
                              "garantia_pactada": True}, 1, momento=AHORA)
    venta.entregar(listo, cid, {"fecha": "2027-01-11", "km": 90_010}, 1, AHORA)
    r = hoy_coches.resumen(listo, AHORA, True)
    assert not r["entregas"] and [x["falta_cent"] for x in r["por_cobrar"]] == [1_000_000]


def test_un_lote_cerrado_sin_apuntar_no_se_mezcla_con_los_que_se_pueden_pujar(listo):
    for n, cierra in enumerate(("2027-01-11T08:59", "2027-01-11T18:30"), 1):
        mesa.crear(listo, {"origen": "Subastas Ejemplo", "numero": f"A-{n}", "marca": "Norvia", "modelo": "Lince",
                           "tributacion": "rebu", "cierra": cierra}, 1, AHORA)
    r = hoy_coches.resumen(listo, AHORA, True)
    assert [x["numero"] for x in r["lotes_sin_resultado"]] == ["A-1"]
    assert [x["numero"] for x in r["lotes_por_decidir"]] == ["A-2"]


# --- API, con la demo ---------------------------------------------------------------------------------------------

@pytest.fixture
def api(monkeypatch, con_concesionario):
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "concesionario", ahora=AHORA)
    http = TestClient(app_mod.crear_app(conn))
    salida = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        salida[rol] = http.get("/api/hoy", headers={"Authorization": "Bearer " + tok}).json()
    yield salida
    conn.close()


def test_la_demo_llena_cada_tarjeta_del_dueno(api):
    r = api["admin"]["coches"]
    for clave in ("lotes_por_decidir", "parados", "anio", "papeles", "senales", "entregas", "garantias", "a_la_venta"):
        assert r[clave], f"la demo no enseña nada en «{clave}»"
    assert r["stock"]["coste_cent"] > 0 and api["admin"]["caja"] is not None


def test_el_comercial_no_recibe_compra_margen_lotes_ni_caja(api):
    r = api["profesional"]
    assert not DE_GESTION & set(r["coches"])
    prohibidas = {"coste_cent", "margen_cent", "puja_maxima_cent", "salida_cent", "resultado", "compra", "gastos"}
    assert not prohibidas & claves(r["coches"])
    assert r["caja"] is None and r["caja_anterior"] is None and r["caja_cerrada"] is None
    assert r["copias"] is None and r["avisos_por_mandar"] is None
    parado = api["admin"]["coches"]["parados"][0]
    assert str(parado["coste_cent"]) not in json.dumps(r)
    assert r["coches"]["a_la_venta"] and r["coches"]["entregas"] and r["coches"]["senales"]


def test_administracion_ve_lo_mismo_que_el_dueno_y_las_visitas_no_se_cobran(api):
    assert api["recepcion"]["coches"] == api["admin"]["coches"]
    for r in api.values():
        assert r["sin_cobrar"] == [] and r["sin_cobrar_anteriores"] == []


def test_otro_sector_no_trae_coches():
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "peluqueria")
    http = TestClient(app_mod.crear_app(conn))
    p = conn.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
    r = http.get("/api/hoy", headers={"Authorization": "Bearer " + tok}).json()
    conn.close()
    assert "coches" not in r and r["caja"] is not None
