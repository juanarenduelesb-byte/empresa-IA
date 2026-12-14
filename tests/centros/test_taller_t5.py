"""T5 (13/12/2026): orden de reparación con sus estados (TA1, primera versión), aceptación por partes (TA8) y entrega
del coche con el resguardo de depósito (TA7).

Las pruebas de la entrega citan el apartado del Real Decreto 1457/1986, art. 14, que comprueban (texto consolidado
del BOE, BOE-A-1986-18896, última modificación 20/06/2020, leído el 12/12/2026; copia literal en
`servicios/oficios/taller/normativa.md`). La aceptación por partes no sale del RD: es como lo hacen los programas de
taller conocidos (Tekmetric); lo que sí sale del RD es que solo se trabaja en lo que el cliente acepta con su firma
(art. 14.5). Taller, clientes y matrículas inventados («Talleres Ejemplo», NIF B00000000, 0000AEI…).
"""

import base64
import sqlite3
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import db, demo, facturacion, orden_taller, perfiles, presupuesto_taller, recepcion, vehiculos
from centros.errores import DatoNoValido, NoEncontrado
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


def _persona(conn, rol="recepcion"):
    return conn.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()[0]


def _vehiculo(conn, matricula="0000AEI", km=98000):
    return vehiculos.crear(conn, 1, {"matricula": matricula, "marca": "Marca Inventada", "modelo": "Modelo Ejemplo",
                                     "km": km}, _persona(conn), momento=MOMENTO - timedelta(days=30))


def _orden(conn, vid=None, km=99000, momento=MOMENTO):
    vid = vid or _vehiculo(conn)
    return recepcion.abrir(conn, vid, _persona(conn), perfiles.cargar("taller"), km, combustible=2,
                           motivo="Ruido al frenar", momento=momento)


def _tres_trabajos(conn, oid, momento=MOMENTO):
    servicio = conn.execute("SELECT id FROM servicio WHERE nombre LIKE 'Cambio de pastillas%'").fetchone()[0]
    a = presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), servicio_id=servicio, momento=momento)
    b = presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), tipo="pieza", descripcion="Pastillas delanteras",
                                          cantidad=2, precio_unit_cent=3890, momento=momento)
    c = presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), tipo="pieza", descripcion="Escobillas",
                                          cantidad=1, precio_unit_cent=2500, momento=momento)
    return a, b, c


def _presentar(conn, oid, momento=MOMENTO):
    return presupuesto_taller.presentar(conn, oid, _persona(conn), FIRMA, entrega_dias_habiles=2,
                                        cliente_domicilio=DOMICILIO, momento=momento)


def _aceptar(conn, pid, trabajos=None, momento=MOMENTO + timedelta(minutes=10)):
    presupuesto_taller.aceptar(conn, pid, _persona(conn), FIRMA_CLIENTE, "Cliente Inventado", momento=momento,
                               trabajos=trabajos)


def _estado(conn, oid):
    return conn.execute("SELECT estado FROM orden WHERE id = ?", (oid,)).fetchone()[0]


def _en_taller(conn):
    """Una orden con el presupuesto aceptado entero: en el taller."""
    oid = _orden(conn)
    _tres_trabajos(conn, oid)
    _aceptar(conn, _presentar(conn, oid))
    return oid


# --- TA8: aceptación por partes -------------------------------------------------------------------------------------

def test_ta8_el_cliente_acepta_una_parte_y_la_orden_pasa_al_taller(taller):
    oid = _orden(taller)
    pastillas, piezas, escobillas = _tres_trabajos(taller, oid)
    pid = _presentar(taller, oid)
    _aceptar(taller, pid, trabajos=[pastillas, piezas])
    assert _estado(taller, oid) == "en_taller"  # con uno aceptado, al taller
    estados = dict(taller.execute("SELECT id, estado || '/' || IFNULL(rechazo, '') FROM orden_trabajo"
                                  " WHERE orden_id = ?", (oid,)).fetchall())
    assert estados == {pastillas: "aceptado/", piezas: "aceptado/", escobillas: "rechazado/cliente"}
    p = taller.execute("SELECT * FROM orden_presupuesto WHERE id = ?", (pid,)).fetchone()
    assert (p["total_cent"], p["aceptado_cent"]) == (4800 + 7780 + 2500, 4800 + 7780)
    doc = p["aceptacion_documento"]
    # El documento que firma dice qué acepta, qué no y el importe aceptado frente al del presupuesto.
    assert "Acepta:\n- Mano de obra: Cambio de pastillas" in doc and "- Pieza: Pastillas delanteras" in doc
    assert "No acepta (no se hace):\n- Pieza: Escobillas · 1 × 25,00 € = 25,00 €" in doc
    assert "Importe aceptado: 125,80 € (IVA incluido) de los 150,80 € del presupuesto." in doc
    assert "reparación de lo que acepta (RD 1457/1986, art. 14.5)" in doc
    assert presupuesto_taller.verificar_presupuesto(taller, pid)


def test_ta8_aceptado_entero_dice_que_es_el_importe_del_presupuesto(taller):
    oid = _en_taller(taller)
    doc = taller.execute("SELECT aceptacion_documento FROM orden_presupuesto WHERE orden_id = ?", (oid,)).fetchone()[0]
    assert "Importe aceptado: 150,80 € (IVA incluido), el del presupuesto." in doc and "No acepta" not in doc


def test_ta8_sin_nada_aceptado_es_no_lo_acepta_y_solo_vale_lo_del_presupuesto(taller):
    oid = _orden(taller)
    a, _, _ = _tres_trabajos(taller, oid)
    pid = _presentar(taller, oid)
    with pytest.raises(DatoNoValido, match="no acepta el presupuesto"):
        _aceptar(taller, pid, trabajos=[])
    otra = _orden(taller, _vehiculo(taller, "0000AIU"))
    ajeno = presupuesto_taller.anadir_trabajo(taller, otra, _persona(taller), descripcion="Otra cosa",
                                              precio_unit_cent=100, mano_obra_decimas=5)
    with pytest.raises(DatoNoValido, match="Solo se aceptan trabajos del presupuesto"):
        _aceptar(taller, pid, trabajos=[a, ajeno])
    assert _estado(taller, oid) == "esperando_aceptacion"


def test_ta8_lo_quitado_despues_de_presentar_no_se_puede_aceptar(taller):
    oid = _orden(taller)
    a, b, _ = _tres_trabajos(taller, oid)
    pid = _presentar(taller, oid)
    presupuesto_taller.retirar_trabajo(taller, oid, b)
    with pytest.raises(DatoNoValido, match="se quitó después de presentar"):
        _aceptar(taller, pid)
    _aceptar(taller, pid, trabajos=[a])  # lo demás sí
    assert taller.execute("SELECT rechazo FROM orden_trabajo WHERE id = ?", (b,)).fetchone()[0] == "taller"
    assert presupuesto_taller.verificar_presupuesto(taller, pid)


def test_ta8_la_base_no_deja_cambiar_lo_decidido(taller):
    oid = _orden(taller)
    a, b, c = _tres_trabajos(taller, oid)
    pid = _presentar(taller, oid)
    _aceptar(taller, pid, trabajos=[a])
    with pytest.raises(sqlite3.IntegrityError, match="ya no cambia"):
        taller.execute("UPDATE orden_trabajo SET estado = 'propuesto' WHERE id = ?", (a,))
    with pytest.raises(sqlite3.IntegrityError, match="ya no cambia"):
        taller.execute("UPDATE orden_trabajo SET estado = 'aceptado', rechazo = NULL WHERE id = ?", (c,))
    with pytest.raises(sqlite3.IntegrityError, match="ya no cambia"):
        taller.execute("UPDATE orden_trabajo SET rechazo = 'taller' WHERE id = ?", (c,))
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        taller.execute("UPDATE orden_presupuesto SET aceptado_cent = 0 WHERE id = ?", (pid,))
    # Un aceptado sin importe aceptado no existe.
    otra = _orden(taller, _vehiculo(taller, "0000AIU"))
    _tres_trabajos(taller, otra)
    p2 = _presentar(taller, otra)
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("UPDATE orden_presupuesto SET estado = 'aceptado' WHERE id = ?", (p2,))


def test_ta8_si_se_toca_la_decision_la_aceptacion_ya_no_cuadra(taller):
    oid = _orden(taller)
    a, _, c = _tres_trabajos(taller, oid)
    pid = _presentar(taller, oid)
    _aceptar(taller, pid, trabajos=[a])
    assert presupuesto_taller.verificar_presupuesto(taller, pid)
    # Alguien quita los disparadores y cambia un trabajo rechazado a aceptado: la comprobación lo ve.
    taller.execute("DROP TRIGGER orden_trabajo_decidido")
    taller.execute("DROP TRIGGER orden_trabajo_rechazo_coherente")
    taller.execute("UPDATE orden_trabajo SET estado = 'aceptado', rechazo = NULL WHERE id = ?", (c,))
    assert not presupuesto_taller.verificar_presupuesto(taller, pid)


def test_ta8_lo_rechazado_se_ofrece_en_la_siguiente_visita_una_vez(taller):
    vid = _vehiculo(taller)
    oid = _orden(taller, vid)
    a, _, escobillas = _tres_trabajos(taller, oid)
    retirado = presupuesto_taller.anadir_trabajo(taller, oid, _persona(taller), descripcion="Lavado",
                                                 precio_unit_cent=900, mano_obra_decimas=3)
    presupuesto_taller.retirar_trabajo(taller, oid, retirado)  # lo quita el taller: no se ofrece
    pid = _presentar(taller, oid)
    _aceptar(taller, pid, trabajos=[a])
    entregado = _entregar_listo(taller, oid)
    assert entregado == "entregado"
    nueva = _orden(taller, vid, km=104000, momento=MOMENTO + timedelta(days=60))
    antes = presupuesto_taller.rechazados_antes(taller, nueva)
    nombres = {x["descripcion"] for x in antes}
    assert "Escobillas" in nombres and "Lavado" not in nombres
    assert "Cambio de pastillas de freno (un eje)" not in nombres
    pieza = next(x for x in antes if x["descripcion"] == "Escobillas")
    assert pieza["orden_numero"] == taller.execute("SELECT numero FROM orden WHERE id = ?", (oid,)).fetchone()[0]
    copia = presupuesto_taller.recuperar(taller, nueva, escobillas, _persona(taller),
                                         momento=MOMENTO + timedelta(days=60))
    t = taller.execute("SELECT * FROM orden_trabajo WHERE id = ?", (copia,)).fetchone()
    assert (t["estado"], t["descripcion"], t["precio_cent"], t["viene_de_trabajo_id"]) == (
        "propuesto", "Escobillas", 2500, escobillas)
    assert not any(x["id"] == escobillas for x in presupuesto_taller.rechazados_antes(taller, nueva))
    with pytest.raises(NoEncontrado, match="no está entre lo rechazado"):  # una sola vez
        presupuesto_taller.recuperar(taller, nueva, escobillas, _persona(taller))
    vista = presupuesto_taller.ver(taller, nueva, HOY + timedelta(days=60))
    assert next(x for x in vista["trabajos"] if x["id"] == copia)["viene_de_orden"] == pieza["orden_numero"]
    # Lo de la misma orden no se ofrece como «de otra visita».
    assert not presupuesto_taller.rechazados_antes(taller, oid) or all(
        x["orden_numero"] != pieza["orden_numero"] for x in presupuesto_taller.rechazados_antes(taller, oid))


def test_ta8_lo_de_otro_coche_no_se_ofrece(taller):
    oid = _orden(taller)
    a, _, c = _tres_trabajos(taller, oid)
    _aceptar(taller, _presentar(taller, oid), trabajos=[a])
    otra = _orden(taller, _vehiculo(taller, "0000AIU"))
    assert presupuesto_taller.rechazados_antes(taller, otra) == []
    with pytest.raises(NoEncontrado, match="no está entre lo rechazado"):
        presupuesto_taller.recuperar(taller, otra, c, _persona(taller))


# --- TA1: estados de la orden ---------------------------------------------------------------------------------------

def test_ta1_art_14_5_al_taller_solo_se_pasa_con_la_conformidad_firmada(taller):
    oid = _orden(taller)
    _tres_trabajos(taller, oid)
    _presentar(taller, oid)
    with pytest.raises(DatoNoValido, match=r"art\. 14\.5"):
        orden_taller.cambiar_estado(taller, oid, "en_taller", _persona(taller))
    with pytest.raises(DatoNoValido, match=r"art\. 14\.7\.2"):
        orden_taller.cambiar_estado(taller, oid, "entregado", _persona(taller))
    assert _estado(taller, oid) == "esperando_aceptacion"


def test_ta1_esperando_piezas_listo_y_vuelta_con_su_nota_y_quien(taller):
    oid = _en_taller(taller)
    mecanico = _persona(taller, "profesional")
    with pytest.raises(DatoNoValido, match="qué pieza se espera"):
        orden_taller.cambiar_estado(taller, oid, "esperando_piezas", mecanico)
    orden_taller.cambiar_estado(taller, oid, "esperando_piezas", mecanico, "Pastillas pedidas al proveedor",
                                momento=MOMENTO + timedelta(hours=1))
    assert _estado(taller, oid) == "esperando_piezas"
    with pytest.raises(DatoNoValido, match="no se pasa"):
        orden_taller.cambiar_estado(taller, oid, "listo", mecanico)
    orden_taller.cambiar_estado(taller, oid, "en_taller", mecanico, momento=MOMENTO + timedelta(hours=5))
    orden_taller.cambiar_estado(taller, oid, "listo", mecanico, momento=MOMENTO + timedelta(hours=6))
    with pytest.raises(DatoNoValido, match="qué falta"):
        orden_taller.cambiar_estado(taller, oid, "en_taller", mecanico)
    orden_taller.cambiar_estado(taller, oid, "en_taller", mecanico, "Falta apretar las ruedas")
    historia = orden_taller.ver(taller, oid, HOY)["historia"]
    assert [x["hasta"] for x in historia] == ["esperando_aceptacion", "en_taller", "esperando_piezas", "en_taller",
                                              "listo", "en_taller"]
    assert historia[2]["nota"] == "Pastillas pedidas al proveedor" and historia[2]["quien"]
    assert historia[-1]["nota"] == "Falta apretar las ruedas"


def test_ta1_listo_pide_algo_aceptado_y_anular_solo_antes_de_trabajar(taller):
    oid = _en_taller(taller)
    with pytest.raises(DatoNoValido, match="no se anula"):
        orden_taller.cambiar_estado(taller, oid, "anulada", _persona(taller), "Se lo lleva")
    otra = _orden(taller, _vehiculo(taller, "0000AIU"))
    _tres_trabajos(taller, otra)
    _presentar(taller, otra)
    with pytest.raises(DatoNoValido, match="por qué se anula"):
        orden_taller.cambiar_estado(taller, otra, "anulada", _persona(taller))
    orden_taller.cambiar_estado(taller, otra, "anulada", _persona(taller), "El cliente se lo lleva a otro taller")
    assert _estado(taller, otra) == "anulada"
    with pytest.raises(DatoNoValido, match="ya no cambia"):
        orden_taller.cambiar_estado(taller, otra, "en_taller", _persona(taller))


def test_ta1_los_pasos_que_ofrece_la_orden_son_los_permitidos(taller):
    oid = _en_taller(taller)
    assert {p["hasta"] for p in orden_taller.pasos(taller, oid)} == {"esperando_piezas", "listo"}
    orden_taller.cambiar_estado(taller, oid, "esperando_piezas", _persona(taller), "Pieza pedida")
    assert [p["texto"] for p in orden_taller.pasos(taller, oid)] == ["Han llegado las piezas"]


# --- Entrega del coche: art. 14.7, 14.7.2, 14.7.3 y 14.4 -------------------------------------------------------------

def _entregar_listo(conn, oid, **extra):
    orden_taller.cambiar_estado(conn, oid, "listo", _persona(conn, "profesional"), momento=MOMENTO + timedelta(days=1))
    orden_taller.entregar(conn, oid, _persona(conn), "Cliente Inventado", FIRMA_CLIENTE,
                          momento=MOMENTO + timedelta(days=1, hours=2), **extra)
    return _estado(conn, oid)


def test_art_14_7_2_se_entrega_con_el_resguardo_a_la_vista(taller):
    oid = _en_taller(taller)
    ok, motivo, _ = orden_taller.puede_entregarse(taller, oid, HOY)
    assert not ok and "cuando está listo" in motivo  # todavía en el taller
    assert _entregar_listo(taller, oid) == "entregado"
    e = taller.execute("SELECT * FROM orden_entrega WHERE orden_id = ?", (oid,)).fetchone()
    numero = taller.execute("SELECT numero FROM orden_presupuesto WHERE orden_id = ?", (oid,)).fetchone()[0]
    assert e["acredita"] == "documento" and e["deposito_numero"] == numero and not e["sin_reparar"]
    assert f"enseña el presupuesto firmado {numero} (art. 14.7.2)" in e["documento"]
    assert "Trabajos hechos (los aceptados):" in e["documento"]
    assert "Recoge el vehículo: Cliente Inventado" in e["documento"]
    assert e["firma_png"].startswith(b"\x89PNG") and orden_taller.verificar_entrega(taller, oid)
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        taller.execute("UPDATE orden_entrega SET recoge_nombre = 'Otra Persona' WHERE orden_id = ?", (oid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        taller.execute("DELETE FROM orden_entrega WHERE orden_id = ?", (oid,))
    with pytest.raises(DatoNoValido, match="entregado"):  # no se entrega dos veces
        orden_taller.entregar(taller, oid, _persona(taller), "Cliente Inventado", FIRMA_CLIENTE)


def test_art_14_7_3_sin_resguardo_quien_lo_recoge_se_identifica_y_se_apunta(taller):
    oid = _en_taller(taller)
    orden_taller.cambiar_estado(taller, oid, "listo", _persona(taller))
    with pytest.raises(DatoNoValido, match=r"art\. 14\.7\.3"):
        orden_taller.entregar(taller, oid, _persona(taller), "Persona Autorizada Inventada", FIRMA_CLIENTE,
                              acredita="identificacion")
    orden_taller.entregar(taller, oid, _persona(taller), "Persona Autorizada Inventada", FIRMA_CLIENTE,
                          acredita="identificacion", identificacion="Enseña su DNI y coincide con la ficha",
                          autorizado=True, momento=MOMENTO + timedelta(days=1))
    e = taller.execute("SELECT * FROM orden_entrega WHERE orden_id = ?", (oid,)).fetchone()
    assert e["deposito_numero"] is None and e["identificacion"].startswith("Enseña su DNI")
    assert "no tiene el resguardo y se identifica así: Enseña su DNI y coincide con la ficha (art. 14.7.3)" in \
        e["documento"]
    assert "Persona Autorizada Inventada, en nombre de" in e["documento"]


def test_art_14_7_sin_resguardo_emitido_no_se_entrega(taller):
    oid = _orden(taller)
    presupuesto_taller.renunciar(taller, oid, _persona(taller), "Cambiar las pastillas delanteras",
                                 "Cliente Inventado", FIRMA_CLIENTE, momento=MOMENTO)
    orden_taller.cambiar_estado(taller, oid, "listo", _persona(taller))  # con la renuncia vale como conformidad
    ok, motivo, _ = orden_taller.puede_entregarse(taller, oid, HOY)
    assert not ok and "art. 14.7" in motivo
    with pytest.raises(DatoNoValido, match=r"art\. 14\.7"):
        orden_taller.entregar(taller, oid, _persona(taller), "Cliente Inventado", FIRMA_CLIENTE)
    # Con el resguardo para la reparación, sí.
    presupuesto_taller.emitir_resguardo(taller, oid, _persona(taller), "reparacion", DIA, FIRMA,
                                        cliente_domicilio=DOMICILIO, momento=MOMENTO)
    orden_taller.entregar(taller, oid, _persona(taller), "Cliente Inventado", FIRMA_CLIENTE, momento=MOMENTO)
    doc = taller.execute("SELECT documento FROM orden_entrega WHERE orden_id = ?", (oid,)).fetchone()[0]
    assert "enseña el resguardo de depósito RD-2027-0001" in doc and "Según la renuncia firmada" in doc


def test_art_14_4_si_no_acepta_se_devuelve_sin_reparar(taller):
    oid = _orden(taller)
    _tres_trabajos(taller, oid)
    presupuesto_taller.emitir_resguardo(taller, oid, _persona(taller), "presupuesto", DIA, FIRMA,
                                        cliente_domicilio=DOMICILIO, momento=MOMENTO)
    pid = _presentar(taller, oid)
    ok, motivo, _ = orden_taller.puede_entregarse(taller, oid, HOY)
    assert not ok and "por decidir" in motivo  # con el presupuesto vigente, primero que decida
    presupuesto_taller.rechazar(taller, pid, _persona(taller), "Lo piensa", momento=MOMENTO + timedelta(hours=1))
    ok, motivo, sin = orden_taller.puede_entregarse(taller, oid, HOY)
    assert ok and sin and "art. 14.4" in motivo
    orden_taller.entregar(taller, oid, _persona(taller), "Cliente Inventado", FIRMA_CLIENTE,
                          momento=MOMENTO + timedelta(hours=2))
    e = taller.execute("SELECT sin_reparar, documento FROM orden_entrega WHERE orden_id = ?", (oid,)).fetchone()
    assert e[0] == 1 and "Se devuelve sin reparar" in e[1] and "(art. 14.4)" in e[1]
    assert _estado(taller, oid) == "entregado"
    nota = taller.execute("SELECT nota FROM orden_estado WHERE orden_id = ? ORDER BY id DESC", (oid,)).fetchone()[0]
    assert nota == "Entregado sin reparar"


def test_art_14_4_un_presupuesto_caducado_sin_decidir_tambien_deja_devolverlo(taller):
    oid = _orden(taller)
    _tres_trabajos(taller, oid)
    presupuesto_taller.emitir_resguardo(taller, oid, _persona(taller), "presupuesto", DIA, FIRMA,
                                        cliente_domicilio=DOMICILIO, momento=MOMENTO)
    _presentar(taller, oid)
    assert orden_taller.puede_entregarse(taller, oid, date(2027, 1, 28))[0]  # validez hasta el 27/01


# --- La API --------------------------------------------------------------------------------------------------------

def _http(monkeypatch, tmp_path, sector="taller"):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=HOY)
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return conn, http, cab


def test_api_acepta_por_partes_mueve_el_trabajo_y_entrega(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    oid = _orden(conn)
    a, b, c = _tres_trabajos(conn, oid)
    pid = _presentar(conn, oid)
    r = http.post(f"/api/presupuestos-taller/{pid}/aceptar", headers=cab["recepcion"],
                  json={"firma_png_base64": FIRMA_CLIENTE, "firmante_nombre": "Cliente Inventado", "trabajos": [a, b]})
    assert r.status_code == 200, r.text
    assert r.json()["total_aceptado_cent"] == 4800 + 7780 and r.json()["presupuestos"][0]["aceptado_cent"] == 12580
    # El mecánico mueve el trabajo, pero no anula ni entrega.
    r = http.post(f"/api/ordenes/{oid}/estado", headers=cab["profesional"],
                  json={"hasta": "esperando_piezas", "nota": "Pastillas pedidas"})
    assert r.status_code == 200 and r.json()["orden"]["estado"] == "esperando_piezas"
    for paso in ({"hasta": "en_taller"}, {"hasta": "listo"}):
        assert http.post(f"/api/ordenes/{oid}/estado", headers=cab["profesional"], json=paso).status_code == 200
    r = http.post(f"/api/ordenes/{oid}/entrega", headers=cab["profesional"],
                  json={"recoge_nombre": "Cliente Inventado", "firma_png_base64": FIRMA_CLIENTE})
    assert r.status_code == 403
    assert http.post(f"/api/ordenes/{oid}/estado", headers=cab["profesional"],
                     json={"hasta": "anulada", "nota": "Lo que sea"}).status_code == 403
    v = http.get(f"/api/ordenes/{oid}", headers=cab["profesional"]).json()
    assert v["puede_entregarse"] and v["deposito"]["tipo"] == "presupuesto"
    # T16 (F2 de la auditoría): el importe aceptado lo ve recepción; el mecánico, sin importes (TA15).
    assert "aceptado_cent" not in v
    v = http.get(f"/api/ordenes/{oid}", headers=cab["recepcion"]).json()
    assert v["puede_entregarse"] and v["aceptado_cent"] == 12580
    r = http.post(f"/api/ordenes/{oid}/entrega", headers=cab["recepcion"],
                  json={"recoge_nombre": "Cliente Inventado", "firma_png_base64": FIRMA_CLIENTE})
    assert r.status_code == 201, r.text
    assert r.json()["orden"]["estado"] == "entregado" and r.json()["documento"]["integro"]
    assert http.get(f"/api/ordenes/{oid}/entrega/documento", headers=cab["profesional"]).json()["integro"]
    accesos = conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE cliente_id = 1").fetchone()[0]
    assert accesos >= 5


def test_api_recupera_lo_rechazado_en_otra_visita(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    vid = _vehiculo(conn)
    oid = _orden(conn, vid, momento=MOMENTO - timedelta(days=20))
    a, _, c = _tres_trabajos(conn, oid, momento=MOMENTO - timedelta(days=20))
    _aceptar(conn, _presentar(conn, oid, momento=MOMENTO - timedelta(days=20)), trabajos=[a],
             momento=MOMENTO - timedelta(days=20))
    orden_taller.cambiar_estado(conn, oid, "listo", _persona(conn))
    orden_taller.entregar(conn, oid, _persona(conn), "Cliente Inventado", FIRMA_CLIENTE)
    nueva = _orden(conn, vid, km=101000)
    r = http.get(f"/api/ordenes/{nueva}/presupuesto", headers=cab["recepcion"]).json()
    assert {x["id"] for x in r["rechazados_antes"]} >= {c}
    assert http.post(f"/api/ordenes/{nueva}/trabajos/recuperar", headers=cab["profesional"],
                     json={"trabajo_id": c}).status_code == 403
    r = http.post(f"/api/ordenes/{nueva}/trabajos/recuperar", headers=cab["recepcion"], json={"trabajo_id": c})
    assert r.status_code == 201 and any(t["viene_de_trabajo_id"] == c for t in r.json()["trabajos"])


def test_api_fuera_del_taller_no_hay_ordenes(monkeypatch, tmp_path):
    _, http, cab = _http(monkeypatch, tmp_path, sector="peluqueria")
    assert http.get("/api/ordenes/1", headers=cab["recepcion"]).status_code == 403
    assert http.post("/api/ordenes/1/estado", headers=cab["recepcion"], json={"hasta": "listo"}).status_code == 403


# --- Demo y web -----------------------------------------------------------------------------------------------------

def test_la_demo_trae_coches_en_varios_estados_y_todo_cuadra(tmp_path):
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "taller", ahora=datetime(2026, 12, 11, 10, 0), carpeta_archivos=tmp_path)
    estados = [f[0] for f in conn.execute("SELECT estado FROM orden")]
    assert {"recepcion", "esperando_aceptacion", "en_taller", "esperando_piezas", "listo", "entregado"} <= set(estados)
    assert estados.count("entregado") >= 2
    # Una aceptada en parte, con lo rechazado guardado, y un coche al que se le ofrece lo que rechazó la otra vez.
    assert conn.execute("SELECT 1 FROM orden_presupuesto WHERE estado = 'aceptado' AND aceptado_cent < total_cent"
                        ).fetchone()
    abiertas = [f[0] for f in conn.execute("SELECT id FROM orden WHERE estado NOT IN ('entregado', 'anulada')")]
    assert any(presupuesto_taller.rechazados_antes(conn, x) for x in abiertas)
    assert conn.execute("SELECT 1 FROM orden_entrega WHERE sin_reparar = 1").fetchone()
    assert conn.execute("SELECT 1 FROM orden_entrega WHERE acredita = 'identificacion'").fetchone()
    for (pid,) in conn.execute("SELECT id FROM orden_presupuesto"):
        assert presupuesto_taller.verificar_presupuesto(conn, pid)
    for (oid,) in conn.execute("SELECT orden_id FROM orden_entrega"):
        assert orden_taller.verificar_entrega(conn, oid)
    for (oid,) in conn.execute("SELECT id FROM orden WHERE estado IN ('en_taller', 'esperando_piezas', 'listo')"):
        assert presupuesto_taller.puede_trabajar(conn, oid)[0]
    for (vid,) in conn.execute("SELECT id FROM vehiculo"):  # las lecturas siguen subiendo
        serie = [k["km"] for k in vehiculos.kms(conn, vid)]
        assert serie == sorted(serie)


def test_la_web_tiene_la_orden_la_aceptacion_por_partes_y_la_entrega():
    from pathlib import Path

    web = Path(app_mod.__file__).parent / "web"
    js = (web / "app.js").read_text(encoding="utf-8")
    for trozo in ("async function pantallaOrden(", "function dialogoEntrega(", '"Entregar el coche"',
                  '"Lo ha perdido y se identifica"', "trabajos: elegidos", '"Rechazado en otras visitas"',
                  "/trabajos/recuperar", "/entrega/documento"):
        assert trozo in js, trozo
    css = (web / "app.css").read_text(encoding="utf-8")
    assert ".historia-orden" in css and ".acepta-linea" in css
