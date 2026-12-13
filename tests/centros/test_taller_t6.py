"""T6 (13/12/2026): el tablero del taller (TA1 completo): todos los coches por estado, quién lleva cada uno, fotos del
trabajo, filtros y la pantalla grande.

Los avisos del tablero citan el apartado del Real Decreto 1457/1986, art. 14, que comprueban (texto consolidado del
BOE, BOE-A-1986-18896, última modificación 20/06/2020, leído el 12/12/2026; copia literal en
`servicios/oficios/taller/normativa.md`): 14.1 (validez del presupuesto), 14.2.f (fecha prevista de entrega del
presupuesto aceptado), 14.7 (resguardo de depósito) y 14.7.1.e (fecha prevista de entrega del resguardo). Las
columnas, quién lo lleva y la pantalla grande no salen del RD: es como lo hacen los programas de taller conocidos
(Tekmetric, con su tablero de órdenes y el «Tech Board»). Taller, clientes y matrículas inventados.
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
    orden_taller,
    perfiles,
    presupuesto_taller,
    recepcion,
    tablero_taller,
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
FOTO = base64.b64encode(demo.foto_coche_demo(3, True)).decode()
DOMICILIO = "Calle Ficticia 1, 28000 Ciudad Demo"


@pytest.fixture
def taller():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "taller", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    return conn


def _persona(conn, rol="recepcion", n=0):
    return conn.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchall()[n][0]


def _vehiculo(conn, matricula="0000AEI", cliente=1):
    datos = {"matricula": matricula, "marca": "Marca Inventada", "modelo": "Modelo Ejemplo", "km": 98000}
    return vehiculos.crear(conn, cliente, datos, _persona(conn), momento=MOMENTO - timedelta(days=30))


def _orden(conn, matricula="0000AEI", momento=MOMENTO, cliente=1):
    return recepcion.abrir(conn, _vehiculo(conn, matricula, cliente), _persona(conn), perfiles.cargar("taller"),
                           99000, combustible=2, motivo="Ruido al frenar", momento=momento)


def _presentar(conn, oid, momento=MOMENTO, entrega=2):
    presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), descripcion="Cambiar pastillas", tipo="pieza",
                                      cantidad=1, precio_unit_cent=3890, momento=momento)
    return presupuesto_taller.presentar(conn, oid, _persona(conn), FIRMA, entrega_dias_habiles=entrega,
                                        cliente_domicilio=DOMICILIO, momento=momento)


def _en_taller(conn, matricula="0000AEI", momento=MOMENTO, entrega=2, cliente=1):
    oid = _orden(conn, matricula, momento, cliente)
    pid = _presentar(conn, oid, momento, entrega)
    presupuesto_taller.aceptar(conn, pid, _persona(conn), FIRMA_CLIENTE, "Cliente Inventado",
                               momento=momento + timedelta(minutes=10))
    return oid


def _coches(t, estado=None):
    return [c for col in t["columnas"] if estado in (None, col["estado"]) for c in col["coches"]]


def _tarjeta(t, oid):
    return next(c for c in _coches(t) if c["id"] == oid)


# --- Columnas -------------------------------------------------------------------------------------------------------

def test_ta1_el_tablero_tiene_una_columna_por_estado_sin_anuladas_y_entregados_recientes(taller):
    assert [c["estado"] for c in tablero_taller.tablero(taller, MOMENTO)["columnas"]] == [
        "recepcion", "esperando_aceptacion", "en_taller", "esperando_piezas", "listo", "entregado"]
    en_recepcion = _orden(taller, "0000AEI")
    anulada = _orden(taller, "0000AIU", cliente=2)
    recepcion.anular(taller, anulada, _persona(taller), "Se lo ha pensado", momento=MOMENTO)
    viejo = _en_taller(taller, "0000AOU", MOMENTO - timedelta(days=20), cliente=3)
    orden_taller.cambiar_estado(taller, viejo, "listo", _persona(taller), momento=MOMENTO - timedelta(days=19))
    orden_taller.entregar(taller, viejo, _persona(taller), "Cliente Inventado", FIRMA_CLIENTE,
                          momento=MOMENTO - timedelta(days=19))
    reciente = _en_taller(taller, "0000AUU", MOMENTO - timedelta(days=3), cliente=4)
    orden_taller.cambiar_estado(taller, reciente, "listo", _persona(taller), momento=MOMENTO - timedelta(days=2))
    orden_taller.entregar(taller, reciente, _persona(taller), "Cliente Inventado", FIRMA_CLIENTE,
                          momento=MOMENTO - timedelta(days=2))
    t = tablero_taller.tablero(taller, MOMENTO)
    ids = {c["id"] for c in _coches(t)}
    assert en_recepcion in ids and reciente in ids and anulada not in ids and viejo not in ids
    assert [c["id"] for c in _coches(t, "entregado")] == [reciente]
    assert t["total"] == 1  # los entregados no cuentan como «en el taller»
    assert viejo in {c["id"] for c in _coches(tablero_taller.tablero(taller, MOMENTO, dias_entregados=30))}
    with pytest.raises(DatoNoValido):
        tablero_taller.tablero(taller, MOMENTO, dias_entregados=61)


def test_ta1_cada_coche_dice_desde_cuando_esta_en_ese_estado_y_que_pieza_espera(taller):
    oid = _en_taller(taller)
    orden_taller.cambiar_estado(taller, oid, "esperando_piezas", _persona(taller, "profesional"),
                                "Pastillas pedidas al proveedor", momento=MOMENTO + timedelta(hours=1))
    c = _tarjeta(tablero_taller.tablero(taller, MOMENTO + timedelta(days=1, hours=1)), oid)
    assert c["estado"] == "esperando_piezas" and c["horas_en_estado"] == 24
    assert c["espera"] == "Pastillas pedidas al proveedor"
    assert c["matricula"] == "0000AEI" and c["coche"] == "Marca Inventada Modelo Ejemplo"
    assert c["aceptado_cent"] == 3890 and c["cliente"]


# --- Avisos con su artículo ------------------------------------------------------------------------------------------

def test_art_14_2_f_retraso_frente_a_la_fecha_prevista_del_presupuesto_aceptado(taller):
    oid = _en_taller(taller, entrega=2)
    prevista = presupuesto_taller.sumar_habiles(taller, HOY, 2)
    assert taller.execute("SELECT entrega_prevista FROM orden WHERE id = ?", (oid,)).fetchone()[0] == \
        prevista.isoformat()
    a_tiempo = _tarjeta(tablero_taller.tablero(taller, datetime.combine(prevista, datetime.min.time())), oid)
    assert a_tiempo["retraso_dias"] == 0 and not a_tiempo["avisos"]
    tarde = datetime.combine(prevista + timedelta(days=3), datetime.min.time())
    t = tablero_taller.tablero(taller, tarde)
    c = _tarjeta(t, oid)
    assert c["retraso_dias"] == 3 and t["con_retraso"] == 1
    assert c["avisos"][0]["texto"] == "Con retraso: 3 días"
    assert "presupuesto aceptado (art. 14.2.f)" in c["avisos"][0]["detalle"]
    # Listo: ya no va con retraso (está esperando a que lo recojan).
    orden_taller.cambiar_estado(taller, oid, "listo", _persona(taller), momento=tarde)
    assert _tarjeta(tablero_taller.tablero(taller, tarde), oid)["retraso_dias"] == 0


def test_art_14_7_1_e_sin_presupuesto_el_retraso_sale_de_la_fecha_del_resguardo(taller):
    oid = _orden(taller)
    presupuesto_taller.renunciar(taller, oid, _persona(taller), "Cambiar la batería", "Cliente Inventado",
                                 FIRMA_CLIENTE, momento=MOMENTO)
    presupuesto_taller.emitir_resguardo(taller, oid, _persona(taller), "reparacion", DIA, FIRMA, DOMICILIO,
                                        momento=MOMENTO)
    c = _tarjeta(tablero_taller.tablero(taller, MOMENTO + timedelta(days=2)), oid)
    assert c["entrega_prevista"] == DIA and c["retraso_dias"] == 2
    assert "resguardo de depósito (art. 14.7.1.e)" in c["avisos"][0]["detalle"]


def test_art_14_1_esperando_aceptacion_dice_hasta_cuando_vale_el_presupuesto_y_si_ha_caducado(taller):
    oid = _orden(taller)
    pid = _presentar(taller, oid)
    hasta = taller.execute("SELECT valido_hasta FROM orden_presupuesto WHERE id = ?", (pid,)).fetchone()[0]
    assert hasta == presupuesto_taller.sumar_habiles(taller, HOY, 12).isoformat()  # 12 días hábiles (14.1)
    c = _tarjeta(tablero_taller.tablero(taller, MOMENTO), oid)
    vale = next(a for a in c["avisos"] if a["texto"].startswith("Vale hasta"))
    assert vale["texto"] == f"Vale hasta el {hasta[8:10]}/{hasta[5:7]}" and "(art. 14.1)" in vale["detalle"]
    despues = datetime.fromisoformat(hasta) + timedelta(days=1)
    c = _tarjeta(tablero_taller.tablero(taller, despues), oid)
    caducado = next(a for a in c["avisos"] if a["texto"] == "Presupuesto caducado")
    assert caducado["clase"] == "mal" and "(art. 14.1): hay que hacer otro" in caducado["detalle"]


def test_art_14_7_avisa_del_coche_que_se_queda_sin_resguardo(taller):
    oid = _orden(taller)
    c = _tarjeta(tablero_taller.tablero(taller, MOMENTO), oid)
    assert any(a["texto"] == "Sin resguardo" and "(art. 14.7)" in a["detalle"] for a in c["avisos"])
    presupuesto_taller.emitir_resguardo(taller, oid, _persona(taller), "presupuesto", DIA, FIRMA, DOMICILIO,
                                        momento=MOMENTO)
    assert not any(a["texto"] == "Sin resguardo"
                   for a in _tarjeta(tablero_taller.tablero(taller, MOMENTO), oid)["avisos"])
    # El presupuesto aceptado, firmado por los dos, hace de resguardo (14.7): tampoco avisa.
    otra = _en_taller(taller, "0000AIU", cliente=2)
    assert not any(a["texto"] == "Sin resguardo"
                   for a in _tarjeta(tablero_taller.tablero(taller, MOMENTO), otra)["avisos"])


# --- Quién lo lleva --------------------------------------------------------------------------------------------------

def test_ta1_quien_lo_lleva_es_un_mecanico_o_el_jefe_y_queda_su_historia(taller):
    oid = _orden(taller)
    jefe, mecanico, recep = _persona(taller, "admin"), _persona(taller, "profesional"), _persona(taller)
    with pytest.raises(DatoNoValido, match="mecánico o el jefe de taller"):
        tablero_taller.asignar(taller, oid, recep, jefe)
    tablero_taller.asignar(taller, oid, mecanico, jefe, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="Ya lo lleva"):
        tablero_taller.asignar(taller, oid, mecanico, jefe)
    tablero_taller.asignar(taller, oid, jefe, recep, momento=MOMENTO + timedelta(hours=1))
    tablero_taller.asignar(taller, oid, None, recep, momento=MOMENTO + timedelta(hours=2))
    historia = tablero_taller.historia_responsable(taller, oid)
    assert [(x["persona"], x["por"]) for x in historia] == [
        ("Profesional Uno", "Admin Demo"), ("Admin Demo", "Recepción Demo"), (None, "Recepción Demo")]
    taller.execute("UPDATE persona SET activa = 0 WHERE id = ?", (mecanico,))
    with pytest.raises(DatoNoValido, match="ya no está en el equipo"):
        tablero_taller.asignar(taller, oid, mecanico, jefe)
    assert mecanico not in [p["id"] for p in tablero_taller.quien_puede_llevar(taller)]


def test_ta1_la_base_no_deja_cambiar_quien_lo_lleva_sin_apuntarlo_ni_tocar_la_historia(taller):
    oid = _orden(taller)
    mecanico = _persona(taller, "profesional")
    with pytest.raises(sqlite3.IntegrityError, match="apuntándolo antes"):
        taller.execute("UPDATE orden SET responsable_id = ? WHERE id = ?", (mecanico, oid))
    tablero_taller.asignar(taller, oid, mecanico, _persona(taller, "admin"))
    with pytest.raises(sqlite3.IntegrityError, match="no se cambia"):
        taller.execute("UPDATE orden_responsable SET persona_id = NULL")
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        taller.execute("DELETE FROM orden_responsable")
    recepcion.anular(taller, oid, _persona(taller), "Se lo ha pensado", momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="ya no\n?.*cambia quién la lleva"):
        tablero_taller.asignar(taller, oid, None, _persona(taller, "admin"))
    taller.execute("INSERT INTO orden_responsable (orden_id, persona_id, por_id, momento) VALUES (?, NULL, ?, ?)",
                   (oid, mecanico, DIA))
    with pytest.raises(sqlite3.IntegrityError, match="orden está cerrada"):
        taller.execute("UPDATE orden SET responsable_id = NULL WHERE id = ?", (oid,))


# --- Filtros y pantalla grande --------------------------------------------------------------------------------------

def test_ta1_filtros_por_quien_lo_lleva_texto_y_retraso(taller):
    a = _en_taller(taller, "1234BCD", MOMENTO - timedelta(days=10), entrega=1)
    b = _orden(taller, "5678FGH", cliente=2)
    mecanico = _persona(taller, "profesional")
    tablero_taller.asignar(taller, a, mecanico, _persona(taller, "admin"))
    ids = lambda **k: {c["id"] for c in _coches(tablero_taller.tablero(taller, MOMENTO, **k))}  # noqa: E731
    assert ids(responsable=mecanico) == {a} and ids(responsable="sin") == {b}
    assert ids(texto="1234 bcd") == {a} and ids(texto="OR-") == {a, b} and ids(texto="nada") == set()
    assert ids(solo_retraso=True) == {a}
    t = tablero_taller.tablero(taller, MOMENTO)
    assert next(p for p in t["responsables"] if p["id"] == mecanico)["coches"] == 1 and t["sin_responsable"] == 1
    with pytest.raises(DatoNoValido):
        tablero_taller.tablero(taller, MOMENTO, texto="x" * 61)


def test_pantalla_grande_sin_nombres_importes_ni_fotos(taller, tmp_path):
    oid = _en_taller(taller)
    tablero_taller.foto_trabajo(taller, tmp_path, oid, FOTO, _persona(taller, "profesional"), "Pastilla gastada")
    nombre = taller.execute("SELECT nombre FROM cliente WHERE id = 1").fetchone()[0]
    normal = _tarjeta(tablero_taller.tablero(taller, MOMENTO), oid)
    assert normal["cliente"] and normal["foto"]["fase"] == "taller" and normal["fotos"] == 1
    c = _tarjeta(tablero_taller.tablero(taller, MOMENTO, pantalla=True), oid)
    assert not {"cliente", "aceptado_cent", "foto", "fotos", "motivo"} & set(c)
    assert c["matricula"] == "0000AEI"
    # En la pantalla tampoco se puede buscar por el nombre del cliente.
    assert not _coches(tablero_taller.tablero(taller, MOMENTO, texto=nombre, pantalla=True))
    assert _coches(tablero_taller.tablero(taller, MOMENTO, texto=nombre))


# --- Fotos del trabajo ------------------------------------------------------------------------------------------------

def test_ta1_fotos_del_trabajo_con_el_coche_en_el_taller_y_no_se_quitan(taller, tmp_path):
    oid = _orden(taller)
    with pytest.raises(DatoNoValido, match="Las de cómo entra van en la recepción"):
        tablero_taller.foto_trabajo(taller, tmp_path, oid, FOTO, _persona(taller, "profesional"))
    recepcion.foto(taller, tmp_path, oid, FOTO, _persona(taller), zona="Puerta", momento=MOMENTO)
    pid = _presentar(taller, oid)
    presupuesto_taller.aceptar(taller, pid, _persona(taller), FIRMA_CLIENTE, "Cliente Inventado",
                               momento=MOMENTO + timedelta(minutes=10))
    fid = tablero_taller.foto_trabajo(taller, tmp_path, oid, FOTO, _persona(taller, "profesional"), "Disco rayado",
                                      momento=MOMENTO + timedelta(hours=1))
    assert [f["fase"] for f in tablero_taller.fotos(taller, oid)] == ["recepcion", "taller"]
    # La recepción (todavía sin firmar) no las cuenta como suyas ni deja quitarlas.
    assert [f["fase"] for f in recepcion.ver(taller, oid)["fotos"]] == ["recepcion"]
    with pytest.raises(DatoNoValido, match="no se quitan"):
        recepcion.quitar_foto(taller, oid, fid)
    with pytest.raises(DatoNoValido, match="no es válido|no llega bien"):
        tablero_taller.foto_trabajo(taller, tmp_path, oid, "esto no es base64", _persona(taller))
    v = orden_taller.ver(taller, oid, HOY)
    assert v["fotos_trabajo_ahora"] and len(v["fotos"]) == 2 and v["responsable"] is None


# --- La API --------------------------------------------------------------------------------------------------------

def _http(monkeypatch, tmp_path, sector="taller"):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    cab = {}
    for rol, n in (("admin", 0), ("recepcion", 0), ("profesional", 0), ("profesional", 1)):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchall()[n]
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol if not n else "otro"] = {"Authorization": "Bearer " + tok}
    return conn, http, cab


def test_api_el_mecanico_se_queda_uno_libre_o_suelta_el_suyo_y_nada_mas(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    oid = _orden(conn)
    mecanico, otro = _persona(conn, "profesional"), _persona(conn, "profesional", 1)
    ruta = f"/api/ordenes/{oid}/responsable"
    assert http.post(ruta, headers=cab["profesional"], json={"persona_id": otro}).status_code == 403
    r = http.post(ruta, headers=cab["profesional"], json={"persona_id": mecanico})
    assert r.status_code == 200 and r.json()["responsable"]["id"] == mecanico
    assert http.post(ruta, headers=cab["otro"], json={"persona_id": otro}).status_code == 403  # ya lo lleva otro
    assert http.post(ruta, headers=cab["otro"], json={"persona_id": None}).status_code == 403  # no es suyo
    assert http.post(ruta, headers=cab["profesional"], json={"persona_id": None}).json()["responsable"] is None
    r = http.post(ruta, headers=cab["recepcion"], json={"persona_id": otro})
    assert r.status_code == 200 and r.json()["historia_responsable"][-1]["por"] == "Recepción Demo"
    t = http.get("/api/taller/tablero?responsable=yo", headers=cab["otro"]).json()
    assert [c["id"] for c in _coches(t)] == [oid]
    assert http.get("/api/taller/tablero?responsable=x", headers=cab["otro"]).status_code == 400
    accesos = conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE cliente_id = 1 AND accion = 'cambiar'"
                           ).fetchone()[0]
    assert accesos >= 3


def test_api_foto_del_trabajo(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    oid = _en_taller(conn)
    r = http.post(f"/api/ordenes/{oid}/fotos-trabajo", headers=cab["profesional"],
                  json={"contenido_base64": FOTO, "nota": "Pastilla gastada"})
    assert r.status_code == 201, r.text
    foto = r.json()["fotos"][-1]
    assert foto["fase"] == "taller" and foto["nota"] == "Pastilla gastada"
    assert http.get(f"/api/ordenes/{oid}/fotos/{foto['id']}", headers=cab["profesional"]).status_code == 200
    assert http.delete(f"/api/ordenes/{oid}/fotos/{foto['id']}", headers=cab["recepcion"]).status_code == 400


def test_api_la_pantalla_grande_solo_lee_el_tablero(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    oid = _en_taller(conn)
    assert http.post("/api/taller/pantalla", headers=cab["profesional"]).status_code == 403
    r = http.post("/api/taller/pantalla", headers=cab["recepcion"])
    assert r.status_code == 201
    pantalla = {"Authorization": "Bearer " + r.json()["token"]}
    assert http.get("/api/catalogo", headers=cab["recepcion"]).status_code == 401  # su sesión se cierra
    t = http.get("/api/taller/pantalla", headers=pantalla)
    assert t.status_code == 200 and t.json()["pantalla"] and t.json()["centro"]
    coche = _coches(t.json())[0]
    assert coche["id"] == oid and "cliente" not in coche and "aceptado_cent" not in coche
    for metodo, ruta in (("GET", "/api/catalogo"), ("GET", "/api/taller/tablero"), ("GET", f"/api/ordenes/{oid}"),
                         ("GET", "/api/clientes?q="), ("POST", "/api/taller/pantalla"),
                         ("POST", f"/api/ordenes/{oid}/responsable")):
        assert http.request(metodo, ruta, headers=pantalla, json={}).status_code == 403, ruta
    assert http.delete("/api/sesion", headers=pantalla).status_code == 200
    assert http.get("/api/taller/pantalla", headers=pantalla).status_code == 401


def test_api_otro_sector_no_tiene_tablero(monkeypatch, tmp_path):
    _, http, cab = _http(monkeypatch, tmp_path, "peluqueria")
    assert http.get("/api/taller/tablero", headers=cab["admin"]).status_code == 403
    assert http.post("/api/taller/pantalla", headers=cab["admin"]).status_code == 403


# --- Demo y web -----------------------------------------------------------------------------------------------------

def test_la_demo_llena_el_tablero_con_quien_lo_lleva_fotos_y_un_retraso(tmp_path):
    conn = db.abrir(":memory:")
    ahora = datetime(2026, 12, 11, 10, 0)
    demo.crear_demo_completa(conn, "taller", ahora=ahora, carpeta_archivos=tmp_path)
    t = tablero_taller.tablero(conn, ahora)
    for col in t["columnas"]:
        assert col["coches"], col["estado"]
    coches = _coches(t)
    assert t["con_retraso"] >= 1 and t["sin_responsable"] >= 1
    assert any(c["responsable"] for c in coches) and any(c["foto"] and c["foto"]["fase"] == "taller" for c in coches)
    assert next(c for c in coches if c["estado"] == "esperando_piezas")["espera"]
    # Lo de T5 sigue cuadrando con lo nuevo.
    for (oid,) in conn.execute("SELECT orden_id FROM orden_entrega"):
        assert orden_taller.verificar_entrega(conn, oid)
    for (oid,) in conn.execute("SELECT orden_id FROM recepcion WHERE firmado_en IS NOT NULL"):
        assert recepcion.verificar(conn, oid, Path(tmp_path))


def test_la_web_tiene_el_tablero_y_la_pantalla_grande():
    web = Path(app_mod.__file__).parent / "web"
    js = (web / "app.js").read_text(encoding="utf-8")
    html = (web / "index.html").read_text(encoding="utf-8")
    assert 'data-vista="taller"' in html
    for trozo in ("async function pintaTaller(", "async function pintaPantalla(", "/api/taller/tablero?responsable=",
                  "/api/taller/pantalla", '"Pantalla grande"', '"Me lo quedo"', '"Lo suelto"', "/fotos-trabajo",
                  '"Solo con retraso"', "centros_pantalla"):
        assert trozo in js, trozo
