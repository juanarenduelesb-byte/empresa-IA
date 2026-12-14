"""T8 (13/12/2026): recambios del taller (TA14): proveedores, pedir la pieza desde la orden, «esperando piezas»,
entrada con la factura y el precio, y el margen de cada pieza.

Del Real Decreto 1457/1986 (texto consolidado del BOE, BOE-A-1986-18896, última modificación 20/06/2020, leído el
12/12/2026; copia literal en `servicios/oficios/taller/normativa.md`) solo se usa el art. 14.5: «Únicamente podrá
procederse a la prestación del servicio una vez el usuario, o persona autorizada, haya concedido su conformidad
mediante la firma del presupuesto o haya renunciado de forma fehaciente a la elaboración del mismo». Por eso solo se
pide una pieza aceptada (o con la renuncia firmada). El art. 9.6, en el que TA14 apoya la justificación del origen y
el precio de cada recambio, no se pudo leer en el BOE en T8; se leyó en T10 y se prueba en `test_taller_t10.py`. Lo
demás (pedido por pieza, «Waiting on Parts», margen) es como lo hace Tekmetric. Taller, proveedores, clientes y
matrículas inventados.
"""

import base64
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import (
    db,
    demo,
    facturacion,
    mecanico_taller,
    orden_taller,
    perfiles,
    presupuesto_taller,
    recambios_taller,
    recepcion,
    vehiculos,
)
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
HOY = date.fromisoformat(DIA)
MOMENTO = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
FIRMA = base64.b64encode(demo.firma_demo(1)).decode()
FIRMA_CLIENTE = base64.b64encode(demo.firma_demo(2)).decode()
DOMICILIO = "Calle Ficticia 1, 28000 Ciudad Demo"


@pytest.fixture
def taller():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "taller", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    return conn


def _persona(conn, rol="recepcion", n=0):
    return conn.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchall()[n][0]


def _m(minutos):
    return MOMENTO + timedelta(minutes=minutos)


def _orden(conn, matricula="0000AEI", cliente=1):
    datos = {"matricula": matricula, "marca": "Marca Inventada", "modelo": "Modelo Ejemplo", "km": 98000}
    vid = vehiculos.crear(conn, cliente, datos, _persona(conn), momento=MOMENTO - timedelta(days=30))
    return recepcion.abrir(conn, vid, _persona(conn), perfiles.cargar("taller"), 99000, combustible=2,
                           motivo="Pierde agua", momento=MOMENTO - timedelta(hours=1))


def _pieza(conn, oid, texto, precio, cantidad=1):
    return presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), tipo="pieza", descripcion=texto,
                                             precio_unit_cent=precio, cantidad=cantidad,
                                             momento=MOMENTO - timedelta(minutes=50))


def _con_piezas(conn, matricula="0000AEI", cliente=1, aceptar=True):
    """Orden con un trabajo de mano de obra y tres piezas escritas; el cliente acepta todo menos la tercera."""
    oid = _orden(conn, matricula, cliente)
    mano = presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), descripcion="Cambiar la bomba de agua",
                                             mano_obra_decimas=20, momento=MOMENTO - timedelta(minutes=50))
    bomba = _pieza(conn, oid, "Bomba de agua", 3890)
    liquido = _pieza(conn, oid, "Anticongelante (5 l)", 2490, 2)
    rechazada = _pieza(conn, oid, "Manguito superior", 1500)
    pid = presupuesto_taller.presentar(conn, oid, _persona(conn), FIRMA, entrega_dias_habiles=2,
                                       cliente_domicilio=DOMICILIO, momento=MOMENTO - timedelta(minutes=40))
    if aceptar:
        presupuesto_taller.aceptar(conn, pid, _persona(conn), FIRMA_CLIENTE, "Cliente Inventado",
                                   momento=MOMENTO - timedelta(minutes=30), trabajos=[mano, bomba, liquido])
    return oid, mano, bomba, liquido, rechazada


def _proveedor(conn, nombre="Recambios Inventados SL", nif="B00000011"):
    return recambios_taller.crear_proveedor(conn, nombre, _persona(conn, "admin"), nif=nif, momento=_m(-60))


def _estado(conn, oid):
    return conn.execute("SELECT estado FROM orden WHERE id = ?", (oid,)).fetchone()[0]


# --- Cuándo se pide (art. 14.5) -------------------------------------------------------------------------------------

def test_ta14_solo_se_pide_una_pieza_aceptada_con_el_coche_en_el_taller(taller):
    prov = _proveedor(taller)
    oid, mano, bomba, liquido, rechazada = _con_piezas(taller, aceptar=False)
    ok, porque = recambios_taller.puede_pedir(taller, bomba)
    assert not ok and "esperando aceptación" in porque  # todavía no ha firmado
    with pytest.raises(DatoNoValido, match="esperando aceptación"):
        recambios_taller.pedir(taller, bomba, prov, _persona(taller), momento=_m(0))
    pid = presupuesto_taller._presentado(taller, oid)["id"]
    presupuesto_taller.aceptar(taller, pid, _persona(taller), FIRMA_CLIENTE, "Cliente Inventado",
                               momento=_m(-10), trabajos=[mano, bomba, liquido])
    with pytest.raises(DatoNoValido, match=r"no ha aceptado esta pieza"):
        recambios_taller.pedir(taller, rechazada, prov, _persona(taller), momento=_m(0))
    with pytest.raises(DatoNoValido, match="no la mano de obra"):
        recambios_taller.pedir(taller, mano, prov, _persona(taller), momento=_m(0))
    recambios_taller.pedir(taller, bomba, prov, _persona(taller), "BA-EJ-1", momento=_m(0))
    with pytest.raises(DatoNoValido, match="ya está pedida"):
        recambios_taller.pedir(taller, bomba, prov, _persona(taller), momento=_m(1))
    # La base tampoco deja pedir mano de obra ni una pieza rechazada, ni dos pedidos vivos de la misma pieza.
    for tid in (mano, rechazada, bomba):
        with pytest.raises(sqlite3.IntegrityError):
            taller.execute("INSERT INTO pedido_pieza (orden_id, trabajo_id, proveedor_id, cantidad, pedido_por,"
                           " pedido_en) VALUES (?, ?, ?, 1, ?, ?)",
                           (oid, tid, prov, _persona(taller), _m(2).isoformat()))


def test_ta14_con_la_renuncia_firmada_se_pide_lo_apuntado(taller):
    prov = _proveedor(taller)
    oid = _orden(taller)
    bateria = _pieza(taller, oid, "Batería 70 Ah", 11900)
    presupuesto_taller.renunciar(taller, oid, _persona(taller), "Cambiar la batería", "Cliente Inventado",
                                 FIRMA_CLIENTE, momento=_m(-20))
    recambios_taller.pedir(taller, bateria, prov, _persona(taller), momento=_m(0))
    assert recambios_taller.vivo(taller, bateria)["estado"] == "pedido"


def test_ta14_proveedor_de_baja_y_dia_de_llegada(taller):
    prov = _proveedor(taller)
    _, _, bomba, *_ = _con_piezas(taller)
    recambios_taller.cambiar_proveedor(taller, prov, False)
    with pytest.raises(DatoNoValido, match="de baja"):
        recambios_taller.pedir(taller, bomba, prov, _persona(taller), momento=_m(0))
    recambios_taller.cambiar_proveedor(taller, prov, True)
    with pytest.raises(DatoNoValido, match="anterior a hoy"):
        recambios_taller.pedir(taller, bomba, prov, _persona(taller), llegada_prevista="2027-01-10", momento=_m(0))
    with pytest.raises(DatoNoValido, match="AAAA-MM-DD"):
        recambios_taller.pedir(taller, bomba, prov, _persona(taller), llegada_prevista="mañana", momento=_m(0))
    with pytest.raises(DatoNoValido, match="Ya hay un proveedor"):
        _proveedor(taller, "recambios inventados sl")


# --- Esperando piezas ------------------------------------------------------------------------------------------------

def test_ta14_esperando_piezas_al_pedir_y_vuelve_al_taller_con_la_ultima(taller):
    prov = _proveedor(taller)
    oid, mano, bomba, liquido, _ = _con_piezas(taller)
    mec = _persona(taller, "profesional")
    mecanico_taller.empezar(taller, mano, mec, momento=_m(0))
    p1 = recambios_taller.pedir(taller, bomba, prov, _persona(taller), llegada_prevista="2027-01-12", esperar=True,
                                momento=_m(10))
    p2 = recambios_taller.pedir(taller, liquido, prov, _persona(taller), momento=_m(11))
    assert _estado(taller, oid) == "esperando_piezas"
    paso = taller.execute("SELECT nota FROM orden_estado WHERE orden_id = ? ORDER BY id DESC", (oid,)).fetchone()[0]
    assert paso == "Pedido a Recambios Inventados SL: Bomba de agua, llega el 12/01/2027"
    assert mecanico_taller.en_marcha(taller, mec) is None  # el reloj se para al salir del taller (T7)
    recambios_taller.recibir(taller, p2, _persona(taller), "F-EJ-1", DIA, 1100, momento=_m(60))
    assert _estado(taller, oid) == "esperando_piezas"  # todavía falta la bomba
    recambios_taller.recibir(taller, p1, _persona(taller), "F-EJ-2", DIA, 2000, momento=_m(90))
    assert _estado(taller, oid) == "en_taller"
    paso = taller.execute("SELECT nota, persona_id FROM orden_estado WHERE orden_id = ? ORDER BY id DESC",
                          (oid,)).fetchone()
    assert paso["nota"] == "Han llegado las piezas (la última: Bomba de agua)"
    assert paso["persona_id"] == _persona(taller)


def test_ta14_anular_pide_motivo_y_se_puede_pedir_a_otro(taller):
    a, b = _proveedor(taller), _proveedor(taller, "Distribuciones Ficticias SA", None)
    _, _, bomba, *_ = _con_piezas(taller)
    pid = recambios_taller.pedir(taller, bomba, a, _persona(taller), momento=_m(0))
    with pytest.raises(DatoNoValido, match="por qué se anula"):
        recambios_taller.anular(taller, pid, _persona(taller), "  ", momento=_m(5))
    recambios_taller.anular(taller, pid, _persona(taller), "No la tienen", momento=_m(5))
    with pytest.raises(DatoNoValido, match="anulado: no se anula"):
        recambios_taller.anular(taller, pid, _persona(taller), "Otra vez", momento=_m(6))
    with pytest.raises(DatoNoValido, match="ya está anulado"):
        recambios_taller.recibir(taller, pid, _persona(taller), "F-1", DIA, 100, momento=_m(6))
    recambios_taller.pedir(taller, bomba, b, _persona(taller), momento=_m(10))
    linea = recambios_taller.de_orden(taller, taller.execute("SELECT orden_id FROM orden_trabajo WHERE id = ?",
                                                             (bomba,)).fetchone()[0])["piezas"][0]
    assert linea["pedido"]["proveedor"] == "Distribuciones Ficticias SA"
    assert [x["nota_anulacion"] for x in linea["anulados"]] == ["No la tienen"]


# --- Entrada con la factura y el precio -------------------------------------------------------------------------------

def test_ta14_la_entrada_pide_factura_fecha_y_coste(taller):
    prov = _proveedor(taller)
    _, _, bomba, *_ = _con_piezas(taller)
    pid = recambios_taller.pedir(taller, bomba, prov, _persona(taller), momento=_m(0))
    yo = _persona(taller)
    with pytest.raises(DatoNoValido, match="número de la factura"):
        recambios_taller.recibir(taller, pid, yo, "", DIA, 2000, momento=_m(30))
    with pytest.raises(DatoNoValido, match="posterior a hoy"):
        recambios_taller.recibir(taller, pid, yo, "F-1", "2027-01-12", 2000, momento=_m(30))
    with pytest.raises(DatoNoValido, match="anterior al pedido"):
        recambios_taller.recibir(taller, pid, yo, "F-1", "2027-01-10", 2000, momento=_m(30))
    for malo in (-1, 1.5, True, "20"):
        with pytest.raises(DatoNoValido, match="coste por unidad"):
            recambios_taller.recibir(taller, pid, yo, "F-1", DIA, malo, momento=_m(30))
    linea = recambios_taller.recibir(taller, pid, yo, "F-1", DIA, 2000, momento=_m(30))
    assert linea["origen"] == "proveedor"
    assert linea["pedido"]["factura_numero"] == "F-1" and linea["pedido"]["proveedor_nif"] == "B00000011"


def test_ta14_lo_pedido_y_lo_recibido_no_cambian_ni_se_borran(taller):
    prov = _proveedor(taller)
    _, _, bomba, *_ = _con_piezas(taller)
    pid = recambios_taller.pedir(taller, bomba, prov, _persona(taller), "REF-1", momento=_m(0))
    with pytest.raises(sqlite3.IntegrityError, match="Lo pedido no cambia"):
        taller.execute("UPDATE pedido_pieza SET referencia = 'OTRA' WHERE id = ?", (pid,))
    with pytest.raises(sqlite3.IntegrityError):  # recibido sin factura
        taller.execute("UPDATE pedido_pieza SET estado = 'recibido' WHERE id = ?", (pid,))
    recambios_taller.recibir(taller, pid, _persona(taller), "F-1", DIA, 2000, momento=_m(30))
    with pytest.raises(sqlite3.IntegrityError, match="ya no cambia"):
        taller.execute("UPDATE pedido_pieza SET coste_unit_cent = 1 WHERE id = ?", (pid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM pedido_pieza WHERE id = ?", (pid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM proveedor WHERE id = ?", (prov,))
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        taller.execute("UPDATE proveedor SET nombre = 'Otro' WHERE id = ?", (prov,))


# --- Margen y origen --------------------------------------------------------------------------------------------------

def test_ta14_margen_por_pieza_sin_iva(taller):
    assert taller.execute("SELECT tipo_iva_bp FROM facturacion_config").fetchone()[0] == 2100
    # 38,90 € con IVA del 21 %: 32,15 € sin IVA; coste 20,00 € sin IVA → 12,15 € por unidad.
    m = recambios_taller.margen(3890, 2000, 1, 2100)
    assert m == {"venta_base_unit_cent": 3215, "margen_unit_cent": 1215, "margen_cent": 1215, "venta_base_cent": 3215,
                 "coste_cent": 2000, "margen_bp": 3779}
    # 24,90 € con IVA: 20,58 € sin IVA; coste 25,00 € → −4,42 € por unidad, dos unidades.
    assert recambios_taller.margen(2490, 2500, 2, 2100)["margen_cent"] == -884  # se vende por debajo del coste
    assert recambios_taller.margen(0, 0, 1, 2100)["margen_bp"] is None


def test_ta14_cada_pieza_dice_de_donde_sale_y_el_coste_solo_con_costes(taller):
    prov = _proveedor(taller)
    oid, _, bomba, liquido, _ = _con_piezas(taller)
    pid = recambios_taller.pedir(taller, bomba, prov, _persona(taller), "BA-EJ-1", momento=_m(0))
    recambios_taller.recibir(taller, pid, _persona(taller), "F-EJ-9", DIA, 2000, momento=_m(30))
    con = recambios_taller.de_orden(taller, oid, con_costes=True, dia=HOY)
    piezas = {p["trabajo_id"]: p for p in con["piezas"]}
    assert set(piezas) == {bomba, liquido}  # la rechazada no sale
    assert piezas[bomba]["origen"] == "proveedor" and piezas[bomba]["margen"]["margen_cent"] == 1215
    assert piezas[liquido]["origen"] == "sin_pedir" and piezas[liquido]["puede_pedir"]
    assert con["margen_cent"] == 1215 and con["coste_cent"] == 2000 and con["por_pedir"] == 1
    sin = recambios_taller.de_orden(taller, oid, dia=HOY)
    texto = repr(sin)
    for dato in ("coste_cent", "coste_unit_cent", "margen", "F-EJ-9", "B00000011", "precio_unit_cent"):
        assert dato not in texto, dato
    assert sin["piezas"][0]["pedido"]["proveedor"] == "Recambios Inventados SL"
    # La orden entera la lleva (sin costes, salvo que se pidan).
    assert "margen" not in repr(orden_taller.ver(taller, oid, HOY)["recambios"])
    assert orden_taller.ver(taller, oid, HOY, con_costes=True)["recambios"]["margen_cent"] == 1215


def test_ta14_recambios_por_llegar_por_pedir_y_margen_por_proveedor(taller):
    a, b = _proveedor(taller), _proveedor(taller, "Distribuciones Ficticias SA", None)
    _, _, bomba, liquido, _ = _con_piezas(taller)
    _, _, bomba2, liquido2, _ = _con_piezas(taller, "0001AEI", 2)
    p1 = recambios_taller.pedir(taller, bomba, a, _persona(taller), llegada_prevista=DIA, momento=_m(0))
    recambios_taller.pedir(taller, liquido, b, _persona(taller), momento=_m(1))
    recambios_taller.recibir(taller, p1, _persona(taller), "F-1", DIA, 2000, momento=_m(30))
    p3 = recambios_taller.pedir(taller, bomba2, a, _persona(taller), llegada_prevista=DIA, momento=_m(2))
    r = recambios_taller.recambios(taller, HOY, HOY, HOY + timedelta(days=1))
    assert [x["trabajo_id"] for x in r["pendientes"]] == [bomba2, liquido]
    assert r["pendientes"][0]["con_retraso"] and r["con_retraso"] == 1 and r["pendientes"][0]["dias_esperando"] == 1
    assert [x["trabajo_id"] for x in r["por_pedir"]] == [liquido2]
    assert r["total"]["piezas"] == 1 and r["total"]["margen_cent"] == 1215
    assert r["por_proveedor"] == [{"proveedor": "Recambios Inventados SL", "piezas": 1, "coste_cent": 2000,
                                   "venta_base_cent": 3215, "margen_cent": 1215, "dias_medios": 0.0,
                                   "margen_bp": 3779}]
    assert {p["nombre"]: p["pendientes"] for p in r["proveedores"]} == {"Recambios Inventados SL": 1,
                                                                        "Distribuciones Ficticias SA": 1}
    sin = recambios_taller.sin_costes(r)
    assert "recibidas" not in sin and "coste_unit_cent" not in repr(sin) and sin["pendientes"]
    assert p3
    with pytest.raises(DatoNoValido, match="92 días"):
        recambios_taller.recambios(taller, HOY - timedelta(days=100), HOY, HOY)


# --- La API ---------------------------------------------------------------------------------------------------------

def _http(monkeypatch, tmp_path, sector="taller", hora="09:00"):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T{hora}")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return conn, http, cab


def test_api_piden_y_reciben_recepcion_y_el_jefe_y_el_coste_solo_lo_ve_el_jefe(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    oid, _, bomba, liquido, _ = _con_piezas(conn)
    # El mecánico no pide, no ve proveedores ni la vista de recambios.
    r = http.post("/api/taller/proveedores", headers=cab["profesional"], json={"nombre": "Otro Inventado"})
    assert r.status_code == 403
    assert http.get("/api/taller/recambios", headers=cab["profesional"]).status_code == 403
    prov = http.post("/api/taller/proveedores", headers=cab["recepcion"],
                     json={"nombre": "Recambios Inventados SL", "nif": "B00000011"}).json()["id"]
    assert http.post(f"/api/taller/piezas/{bomba}/pedir", headers=cab["profesional"],
                     json={"proveedor_id": prov}).status_code == 403
    r = http.post(f"/api/taller/piezas/{bomba}/pedir", headers=cab["recepcion"],
                  json={"proveedor_id": prov, "referencia": "BA-1", "llegada_prevista": DIA, "esperar": True})
    assert r.status_code == 201, r.text
    assert r.json()["orden"]["estado"] == "esperando_piezas" and "margen_cent" not in r.json()["recambios"]
    pedido = recambios_taller.vivo(conn, bomba)["id"]
    r = http.post(f"/api/taller/pedidos/{pedido}/recibir", headers=cab["recepcion"],
                  json={"factura_numero": "F-EJ-1", "factura_fecha": DIA, "coste_unit_cent": 2000})
    assert r.status_code == 200, r.text
    assert r.json()["orden"]["estado"] == "en_taller"
    # La orden: el jefe ve el margen; recepción y el mecánico, no.
    assert http.get(f"/api/ordenes/{oid}", headers=cab["admin"]).json()["recambios"]["margen_cent"] == 1215
    for rol in ("recepcion", "profesional"):
        texto = http.get(f"/api/ordenes/{oid}", headers=cab[rol]).text
        assert "margen" not in texto and "coste_unit_cent" not in texto and "F-EJ-1" not in texto, rol
    # La vista de recambios: con costes para el jefe; para recepción, lo que falta y lo que hay por pedir.
    assert http.get("/api/taller/recambios", headers=cab["admin"]).json()["total"]["margen_cent"] == 1215
    r = http.get("/api/taller/recambios", headers=cab["recepcion"]).json()
    assert r["con_costes"] is False and "total" not in r and r["por_pedir"][0]["trabajo_id"] == liquido
    assert http.get("/api/taller/recambios?desde=ayer", headers=cab["admin"]).status_code == 400
    # Dar de baja a un proveedor, solo el jefe de taller.
    assert http.post(f"/api/taller/proveedores/{prov}/activo", headers=cab["recepcion"],
                     json={"activo": False}).status_code == 403
    assert http.post(f"/api/taller/proveedores/{prov}/activo", headers=cab["admin"],
                     json={"activo": False}).json()[0]["activo"] == 0
    accesos = conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE cliente_id = 1 AND accion = 'cambiar'"
                           ).fetchone()[0]
    assert accesos >= 2


def test_api_anular_pide_motivo(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    _, _, bomba, *_ = _con_piezas(conn)
    prov = _proveedor(conn)
    http.post(f"/api/taller/piezas/{bomba}/pedir", headers=cab["admin"], json={"proveedor_id": prov})
    pedido = recambios_taller.vivo(conn, bomba)["id"]
    assert http.post(f"/api/taller/pedidos/{pedido}/anular", headers=cab["admin"], json={"nota": ""}
                     ).status_code == 400
    assert http.post(f"/api/taller/pedidos/{pedido}/anular", headers=cab["admin"], json={"nota": "No la tienen"}
                     ).status_code == 200
    assert http.post("/api/taller/pedidos/999/anular", headers=cab["admin"], json={"nota": "No la tienen"}
                     ).status_code == 404


def test_api_otro_sector_y_la_pantalla_grande_no_tienen_recambios(monkeypatch, tmp_path):
    _, http, cab = _http(monkeypatch, tmp_path, "peluqueria")
    for metodo, ruta, datos in (("GET", "/api/taller/recambios", None), ("GET", "/api/taller/proveedores", None),
                                ("POST", "/api/taller/proveedores", {"nombre": "X Inventado"}),
                                ("POST", "/api/taller/piezas/1/pedir", {"proveedor_id": 1})):
        assert http.request(metodo, ruta, headers=cab["admin"], json=datos).status_code == 403, ruta
    _, http, cab = _http(monkeypatch, tmp_path)
    pantalla = {"Authorization": "Bearer " + http.post("/api/taller/pantalla", headers=cab["recepcion"]
                                                       ).json()["token"]}
    for metodo, ruta in (("GET", "/api/taller/recambios"), ("GET", "/api/taller/proveedores")):
        assert http.request(metodo, ruta, headers=pantalla).status_code == 403, ruta


# --- Demo y web -----------------------------------------------------------------------------------------------------

def test_la_demo_trae_proveedores_piezas_pedidas_con_retraso_recibidas_y_por_pedir(tmp_path):
    conn = db.abrir(":memory:")
    ahora = datetime(2026, 12, 11, 10, 0)
    demo.crear_demo_completa(conn, "taller", ahora=ahora, carpeta_archivos=tmp_path)
    r = recambios_taller.recambios(conn, (ahora - timedelta(days=30)).date(), ahora.date(), ahora.date())
    assert len(r["proveedores"]) == 2
    assert r["con_retraso"] >= 1 and all(p["estado_orden"] == "esperando_piezas" for p in r["pendientes"]
                                         if p["con_retraso"])
    assert r["total"]["piezas"] >= 2 and r["total"]["margen_cent"] > 0
    assert r["por_pedir"]
    assert conn.execute("SELECT COUNT(*) FROM pedido_pieza WHERE estado = 'anulado'").fetchone()[0] >= 1
    # El paso a «esperando piezas» de la demo sale del pedido, no de una nota escrita a mano.
    assert conn.execute("SELECT COUNT(*) FROM orden_estado WHERE hasta = 'esperando_piezas' AND nota LIKE 'Pedido a %'"
                        ).fetchone()[0] >= 1
    # Lo de T5 a T7 sigue cuadrando.
    for (oid,) in conn.execute("SELECT orden_id FROM orden_entrega"):
        assert orden_taller.verificar_entrega(conn, oid)
    for (oid,) in conn.execute("SELECT orden_id FROM recepcion WHERE firmado_en IS NOT NULL"):
        assert recepcion.verificar(conn, oid, Path(tmp_path))


def test_la_web_tiene_los_recambios():
    js = (Path(app_mod.__file__).parent / "web" / "app.js").read_text(encoding="utf-8")
    for trozo in ("async function pintaRecambios(", "function filaRecambio(", "async function dialogoPedir(",
                  "function dialogoRecibir(", "function dialogoAnularPedido(", "/api/taller/recambios?desde=",
                  "/api/taller/proveedores", "/pedir`", "/recibir`", "/anular`", '"Recambios"', '"Ha llegado"',
                  '"Pedir"', "sin IVA"):
        assert trozo in js, trozo
