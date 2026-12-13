"""T4 (12/12/2026): presupuesto previo escrito, renuncia y resguardo de depósito (TA6 y TA7 de TERMINADO.md).

Cada prueba cita el apartado del Real Decreto 1457/1986, art. 14, que comprueba (texto consolidado del BOE,
BOE-A-1986-18896, última modificación 20/06/2020, leído el 12/12/2026; copia literal en
`servicios/oficios/taller/normativa.md`). El RD no define «día hábil»: se cuentan de lunes a viernes sin los festivos
del taller (la lectura que da más plazo al cliente; para el abogado). Taller, clientes y matrículas inventados
(«Talleres Ejemplo», NIF B00000000, 0000AEI…).
"""

import base64
import sqlite3
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import db, demo, facturacion, perfiles, presupuesto_taller, recepcion, vehiculos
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


def _persona(conn, rol="recepcion"):
    return conn.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()[0]


def _orden(conn, matricula="0000AEI", km=99000):
    vid = vehiculos.crear(conn, 1, {"matricula": matricula, "marca": "Marca Inventada", "modelo": "Modelo Ejemplo",
                                    "km": km - 1000}, _persona(conn), momento=MOMENTO - timedelta(days=30))
    return recepcion.abrir(conn, vid, _persona(conn), perfiles.cargar("taller"), km, combustible=2,
                           motivo="Ruido al frenar", momento=MOMENTO)


def _con_trabajos(conn, oid):
    servicio = conn.execute("SELECT id FROM servicio WHERE nombre LIKE 'Cambio de pastillas%'").fetchone()[0]
    presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), servicio_id=servicio, momento=MOMENTO)
    presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), tipo="pieza", descripcion="Pastillas delanteras",
                                      cantidad=2, precio_unit_cent=3890, momento=MOMENTO)
    return oid


def _presentar(conn, oid, momento=MOMENTO, **extra):
    datos = {"entrega_dias_habiles": 2, "cliente_domicilio": DOMICILIO, **extra}
    return presupuesto_taller.presentar(conn, oid, _persona(conn), FIRMA, momento=momento, **datos)


def _doc(conn, pid):
    return conn.execute("SELECT documento FROM orden_presupuesto WHERE id = ?", (pid,)).fetchone()[0]


# --- Art. 14.1: validez mínima de doce días hábiles ---------------------------------------------------------------

def test_art_14_1_la_validez_es_de_doce_dias_habiles_como_minimo(taller):
    oid = _con_trabajos(taller, _orden(taller))
    with pytest.raises(DatoNoValido, match=r"12 días hábiles.*art\. 14\.1"):
        _presentar(taller, oid, validez_dias_habiles=11)
    pid = _presentar(taller, oid)  # por defecto, las doce
    p = taller.execute("SELECT validez_dias_habiles, valido_hasta FROM orden_presupuesto WHERE id = ?",
                       (pid,)).fetchone()
    # Lunes 11/01/2027 + 12 días hábiles (sin sábados ni domingos) = miércoles 27/01/2027.
    assert (p[0], p[1]) == (12, "2027-01-27")
    with pytest.raises(sqlite3.IntegrityError):  # la base tampoco deja menos de doce
        taller.execute("UPDATE orden_presupuesto SET validez_dias_habiles = 11 WHERE id = ?", (pid,))


def test_art_14_1_los_festivos_del_taller_no_cuentan_como_dias_habiles(taller):
    taller.execute("INSERT INTO festivo (fecha, motivo, creado_por, creado_en) VALUES ('2027-01-20', 'Fiesta local"
                   " inventada', 1, ?)", (DIA,))
    assert presupuesto_taller.sumar_habiles(taller, HOY, 12) == date(2027, 1, 28)
    assert presupuesto_taller.sumar_habiles(taller, HOY, 0) == HOY
    # El viernes + 1 día hábil = el lunes.
    assert presupuesto_taller.sumar_habiles(taller, date(2027, 1, 15), 1) == date(2027, 1, 18)


def test_art_14_1_tambien_lo_pide_quien_actua_en_nombre_del_cliente(taller):
    oid = _con_trabajos(taller, _orden(taller))
    pid = _presentar(taller, oid)
    presupuesto_taller.aceptar(taller, pid, _persona(taller), FIRMA_CLIENTE, "Persona Autorizada Inventada",
                               autorizado=True, momento=MOMENTO + timedelta(hours=1))
    acepta = taller.execute("SELECT aceptacion_documento FROM orden_presupuesto WHERE id = ?", (pid,)).fetchone()[0]
    assert "Persona Autorizada Inventada, en nombre de" in acepta and "(persona autorizada)" in acepta


# --- Art. 14.2: contenido del presupuesto ---------------------------------------------------------------------------

def test_art_14_2_el_presupuesto_lleva_todo_lo_que_pide_la_ley(taller):
    oid = _con_trabajos(taller, _orden(taller))
    doc = _doc(taller, _presentar(taller, oid))
    cliente = taller.execute("SELECT nombre FROM cliente WHERE id = 1").fetchone()[0]
    assert "NIF B00000000 · Calle Inventada 12" in doc  # a) NIF y domicilio del taller
    assert f"Cliente: {cliente}" in doc and f"Domicilio: {DOMICILIO}" in doc  # b) nombre y domicilio del usuario
    assert "Marca Inventada Modelo Ejemplo · Matrícula 0000AEI · 99.000 km" in doc  # c) marca, modelo, matrícula, km
    assert "- Mano de obra: Cambio de pastillas de freno (un eje) · 1 h · 48,00 €" in doc  # d) reparaciones
    assert "- Pieza: Pastillas delanteras · 2 × 38,90 € = 77,80 €" in doc  # d) elementos a sustituir
    assert "Total a pagar: 125,80 € (IVA incluido; base 103,97 € y IVA del 21 % 21,83 €)" in doc  # d) desglosado
    assert "Fecha y firma del taller: 11/01/2027 · " in doc  # e) fecha y firma del prestador
    assert "2 días hábiles a partir de la aceptación" in doc  # f) entrega prevista desde la aceptación
    assert "Validez: 12 días hábiles, hasta el 27/01/2027 incluido." in doc  # g) tiempo de validez
    assert "Aceptación del cliente (fecha y firma):" in doc  # h) espacio para la aceptación
    firma = taller.execute("SELECT firma_taller_png FROM orden_presupuesto WHERE orden_id = ?", (oid,)).fetchone()[0]
    assert firma.startswith(b"\x89PNG")  # e) la firma del taller, no solo su nombre


def test_art_14_2_a_sin_nif_ni_domicilio_del_taller_no_se_presenta(taller):
    taller.execute("UPDATE centro SET nif = NULL")
    oid = _con_trabajos(taller, _orden(taller))
    with pytest.raises(DatoNoValido, match=r"art\. 14\.2\.a"):
        _presentar(taller, oid)
    assert not taller.execute("SELECT 1 FROM orden_presupuesto").fetchone()  # todo o nada


def test_art_14_2_b_sin_domicilio_del_cliente_no_se_presenta(taller):
    oid = _con_trabajos(taller, _orden(taller))
    with pytest.raises(DatoNoValido, match=r"art\. 14\.2\.b"):
        _presentar(taller, oid, cliente_domicilio=None)
    # Si el cliente tiene dirección fiscal, se usa esa.
    taller.execute("UPDATE cliente SET fiscal_direccion = 'Avenida Ficticia 8, Ciudad Demo' WHERE id = 1")
    assert "Domicilio: Avenida Ficticia 8, Ciudad Demo" in _doc(taller, _presentar(taller, oid,
                                                                                    cliente_domicilio=None))


def test_art_14_2_c_sin_matricula_no_se_presenta(taller):
    vid = vehiculos.crear(taller, 1, {"bastidor": "DEMO0000000000001", "marca": "Marca Inventada",
                                      "modelo": "Sin Matrícula", "km": 10}, _persona(taller), momento=MOMENTO)
    oid = recepcion.abrir(taller, vid, _persona(taller), perfiles.cargar("taller"), 20, motivo="Revisión",
                          momento=MOMENTO)
    _con_trabajos(taller, oid)
    with pytest.raises(DatoNoValido, match=r"matrícula.*art\. 14\.2\.c"):
        _presentar(taller, oid)


def test_art_14_2_d_sin_trabajos_no_hay_presupuesto_y_la_firma_del_taller_es_obligatoria(taller):
    oid = _orden(taller)
    with pytest.raises(DatoNoValido, match="ningún trabajo"):
        _presentar(taller, oid)
    _con_trabajos(taller, oid)
    with pytest.raises(DatoNoValido):
        presupuesto_taller.presentar(taller, oid, _persona(taller), "", 2, cliente_domicilio=DOMICILIO,
                                     momento=MOMENTO)


def test_art_14_2_presentado_no_cambia_ni_se_borra_y_una_linea_anadida_despues_se_detecta(taller):
    oid = _con_trabajos(taller, _orden(taller))
    pid = _presentar(taller, oid)
    assert presupuesto_taller.verificar_presupuesto(taller, pid)
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        taller.execute("UPDATE orden_presupuesto SET total_cent = 1 WHERE id = ?", (pid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM orden_presupuesto WHERE id = ?", (pid,))
    with pytest.raises(sqlite3.IntegrityError, match="no cambian"):
        taller.execute("UPDATE orden_presupuesto_linea SET precio_cent = 1 WHERE presupuesto_id = ?", (pid,))
    t = presupuesto_taller.anadir_trabajo(taller, oid, _persona(taller), descripcion="Trabajo colado",
                                          precio_unit_cent=100, momento=MOMENTO)
    taller.execute("INSERT INTO orden_presupuesto_linea (presupuesto_id, trabajo_id, tipo, descripcion, cantidad,"
                   " precio_cent, orden) VALUES (?, ?, 'mano_obra', 'Trabajo colado', 1, 100, 9)", (pid, t))
    assert not presupuesto_taller.verificar_presupuesto(taller, pid)


def test_art_14_2_un_presupuesto_nuevo_sustituye_al_presentado(taller):
    oid = _con_trabajos(taller, _orden(taller))
    primero = _presentar(taller, oid)
    segundo = _presentar(taller, oid, validez_dias_habiles=20)
    estados = dict(taller.execute("SELECT id, estado FROM orden_presupuesto"))
    assert estados == {primero: "sustituido", segundo: "presentado"}
    numeros = [f[0] for f in taller.execute("SELECT numero FROM orden_presupuesto ORDER BY id")]
    assert numeros == ["PT-2027-0001", "PT-2027-0002"]
    with pytest.raises(DatoNoValido, match="sustituido"):
        presupuesto_taller.aceptar(taller, primero, _persona(taller), FIRMA_CLIENTE, "Cliente Inventado")


# --- Art. 14.2.h y 14.5: aceptación firmada antes de trabajar --------------------------------------------------------

def test_art_14_5_sin_presupuesto_firmado_ni_renuncia_no_se_trabaja(taller):
    oid = _con_trabajos(taller, _orden(taller))
    pid = _presentar(taller, oid)
    puede, motivo = presupuesto_taller.puede_trabajar(taller, oid)
    assert not puede and "art. 14.5" in motivo
    assert taller.execute("SELECT estado FROM orden WHERE id = ?", (oid,)).fetchone()[0] == "esperando_aceptacion"
    presupuesto_taller.aceptar(taller, pid, _persona(taller), FIRMA_CLIENTE, "Cliente Inventado",
                               momento=MOMENTO + timedelta(days=1))
    assert presupuesto_taller.puede_trabajar(taller, oid)[0]
    assert taller.execute("SELECT estado FROM orden WHERE id = ?", (oid,)).fetchone()[0] == "en_taller"
    estados = {f[0] for f in taller.execute("SELECT estado FROM orden_trabajo WHERE orden_id = ?", (oid,))}
    assert estados == {"aceptado"}
    p = taller.execute("SELECT * FROM orden_presupuesto WHERE id = ?", (pid,)).fetchone()
    # 14.2.f: la entrega prevista se cuenta desde la aceptación (martes + 2 días hábiles = jueves).
    assert p["entrega_prevista"] == "2027-01-14"
    assert p["firma_cliente_png"].startswith(b"\x89PNG") and p["decidido_en"].startswith("2027-01-12")
    assert f"Huella SHA-256 del presupuesto aceptado: {p['documento_sha256']}" in p["aceptacion_documento"]
    assert presupuesto_taller.verificar_presupuesto(taller, pid)
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        taller.execute("UPDATE orden_presupuesto SET estado = 'rechazado' WHERE id = ?", (pid,))


def test_art_14_5_aceptado_sin_firma_del_cliente_no_existe(taller):
    oid = _con_trabajos(taller, _orden(taller))
    pid = _presentar(taller, oid)
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("UPDATE orden_presupuesto SET estado = 'aceptado', decidido_en = ?, decidido_por = 1"
                       " WHERE id = ?", (DIA, pid))
    with pytest.raises(DatoNoValido):
        presupuesto_taller.aceptar(taller, pid, _persona(taller), "", "Cliente Inventado")


def test_art_14_1_pasada_la_validez_ya_no_se_acepta(taller):
    oid = _con_trabajos(taller, _orden(taller))
    pid = _presentar(taller, oid)
    tarde = datetime.fromisoformat("2027-01-28T09:00")
    with pytest.raises(DatoNoValido, match="valía hasta el 27/01/2027"):
        presupuesto_taller.aceptar(taller, pid, _persona(taller), FIRMA_CLIENTE, "Cliente Inventado", momento=tarde)
    assert presupuesto_taller.ver(taller, oid, tarde.date())["presupuestos"][0]["estado_texto"] == "Caducado"
    # El último día de la validez todavía vale.
    presupuesto_taller.aceptar(taller, pid, _persona(taller), FIRMA_CLIENTE, "Cliente Inventado",
                               momento=datetime.fromisoformat("2027-01-27T19:00"))


def test_art_14_4_si_no_lo_acepta_se_apunta_y_sus_trabajos_quedan_rechazados(taller):
    oid = _con_trabajos(taller, _orden(taller))
    pid = _presentar(taller, oid)
    presupuesto_taller.rechazar(taller, pid, _persona(taller), "Lo piensa", momento=MOMENTO + timedelta(hours=2))
    assert taller.execute("SELECT estado FROM orden_presupuesto WHERE id = ?", (pid,)).fetchone()[0] == "rechazado"
    estados = {f[0] for f in taller.execute("SELECT estado FROM orden_trabajo WHERE orden_id = ?", (oid,))}
    assert estados == {"rechazado"}
    assert not presupuesto_taller.puede_trabajar(taller, oid)[0]


def test_art_14_6_con_el_presupuesto_aceptado_lo_nuevo_es_averia_oculta(taller):
    oid = _con_trabajos(taller, _orden(taller))
    presupuesto_taller.aceptar(taller, _presentar(taller, oid), _persona(taller), FIRMA_CLIENTE, "Cliente Inventado",
                               momento=MOMENTO)
    with pytest.raises(DatoNoValido, match=r"art\. 14\.6"):
        presupuesto_taller.anadir_trabajo(taller, oid, _persona(taller), descripcion="Otra cosa", precio_unit_cent=1)


# --- Art. 14.5: renuncia fehaciente --------------------------------------------------------------------------------

def test_art_14_5_la_renuncia_firmada_permite_trabajar_y_no_cambia(taller):
    oid = _orden(taller)
    presupuesto_taller.renunciar(taller, oid, _persona(taller), "Cambiar las pastillas delanteras",
                                 "Cliente Inventado", FIRMA_CLIENTE, momento=MOMENTO)
    assert presupuesto_taller.puede_trabajar(taller, oid)[0]
    assert taller.execute("SELECT estado FROM orden WHERE id = ?", (oid,)).fetchone()[0] == "en_taller"
    doc = taller.execute("SELECT documento FROM orden_renuncia WHERE orden_id = ?", (oid,)).fetchone()[0]
    assert "Renuncia expresamente" in doc and "art. 14.1 y 14.5" in doc and "Encarga: Cambiar las pastillas" in doc
    assert presupuesto_taller.verificar_renuncia(taller, oid)
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        taller.execute("UPDATE orden_renuncia SET encargo = 'Otra cosa' WHERE orden_id = ?", (oid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        taller.execute("DELETE FROM orden_renuncia WHERE orden_id = ?", (oid,))
    _con_trabajos(taller, oid)
    with pytest.raises(DatoNoValido, match="renunció"):
        _presentar(taller, oid)


def test_art_14_5_no_se_renuncia_con_un_presupuesto_presentado_ni_sin_firma(taller):
    oid = _con_trabajos(taller, _orden(taller))
    with pytest.raises(DatoNoValido):
        presupuesto_taller.renunciar(taller, oid, _persona(taller), "Lo que sea", "Cliente Inventado", "")
    _presentar(taller, oid)
    with pytest.raises(DatoNoValido, match="decide primero"):
        presupuesto_taller.renunciar(taller, oid, _persona(taller), "Lo que sea", "Cliente Inventado", FIRMA_CLIENTE)


# --- Art. 14.7: resguardo de depósito ------------------------------------------------------------------------------

def test_art_14_7_1_el_resguardo_para_presupuesto_lleva_su_contenido(taller):
    oid = _orden(taller)
    assert not presupuesto_taller.puede_entregar(taller, oid)[0]
    rid = presupuesto_taller.emitir_resguardo(taller, oid, _persona(taller), "presupuesto", "2027-01-12", FIRMA,
                                              DOMICILIO, momento=MOMENTO)
    r = taller.execute("SELECT * FROM orden_resguardo WHERE id = ?", (rid,)).fetchone()
    doc = r["documento"]
    assert "NIF B00000000 · Calle Inventada 12" in doc  # a)
    assert f"Domicilio: {DOMICILIO}" in doc  # b)
    assert "Matrícula 0000AEI · 99.000 km" in doc and "queda en el taller para hacer el presupuesto" in doc  # c)
    assert "Reparación y servicios" not in doc  # d) solo si se entrega para reparación
    assert "Fecha prevista del presupuesto: 12/01/2027." in doc  # e)
    assert "Fecha y firma del taller: 11/01/2027" in doc and r["firma_taller_png"].startswith(b"\x89PNG")  # f)
    assert "art. 14.7.2 y 14.7.3" in doc
    assert r["numero"] == "RD-2027-0001" and presupuesto_taller.verificar_resguardo(taller, rid)
    assert presupuesto_taller.puede_entregar(taller, oid) == (True, "Resguardo RD-2027-0001.")
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        taller.execute("UPDATE orden_resguardo SET finalidad = 'reparacion' WHERE id = ?", (rid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        taller.execute("DELETE FROM orden_resguardo WHERE id = ?", (rid,))


def test_art_14_7_1_d_para_reparacion_lleva_la_reparacion_con_importes_y_pide_la_conformidad(taller):
    oid = _con_trabajos(taller, _orden(taller))
    with pytest.raises(DatoNoValido, match=r"art\. 14\.5 y 14\.7"):
        presupuesto_taller.emitir_resguardo(taller, oid, _persona(taller), "reparacion", "2027-01-13", FIRMA,
                                            DOMICILIO, momento=MOMENTO)
    presupuesto_taller.renunciar(taller, oid, _persona(taller), "Cambiar las pastillas delanteras",
                                 "Cliente Inventado", FIRMA_CLIENTE, momento=MOMENTO)
    rid = presupuesto_taller.emitir_resguardo(taller, oid, _persona(taller), "reparacion", "2027-01-13T18:00",
                                              FIRMA, DOMICILIO, momento=MOMENTO)
    doc = taller.execute("SELECT documento FROM orden_resguardo WHERE id = ?", (rid,)).fetchone()[0]
    assert "queda en el taller para la reparación" in doc
    assert "- Pieza: Pastillas delanteras · 2 × 38,90 € = 77,80 €" in doc and "Importe: 125,80 €" in doc
    assert "Fecha prevista de entrega del vehículo reparado: 13/01/2027 a las 18:00." in doc


def test_art_14_7_el_presupuesto_firmado_por_los_dos_hace_de_resguardo(taller):
    oid = _con_trabajos(taller, _orden(taller))
    pid = _presentar(taller, oid)
    assert not presupuesto_taller.puede_entregar(taller, oid)[0]  # solo firmado por el taller, todavía no
    presupuesto_taller.aceptar(taller, pid, _persona(taller), FIRMA_CLIENTE, "Cliente Inventado", momento=MOMENTO)
    assert presupuesto_taller.deposito(taller, oid) == {"tipo": "presupuesto", "id": pid, "numero": "PT-2027-0001"}
    assert presupuesto_taller.puede_entregar(taller, oid)[0]
    with pytest.raises(DatoNoValido, match="ya hace de resguardo"):
        presupuesto_taller.emitir_resguardo(taller, oid, _persona(taller), "reparacion", "2027-01-13", FIRMA,
                                            DOMICILIO, momento=MOMENTO)


# --- Piezas y trabajos ----------------------------------------------------------------------------------------------

def test_piezas_del_almacen_con_cantidad_y_trabajo_apuntado_que_no_cambia(taller):
    oid = _orden(taller)
    prod = taller.execute("SELECT id, nombre, precio_cent FROM producto ORDER BY id").fetchone()
    tid = presupuesto_taller.anadir_trabajo(taller, oid, _persona(taller), tipo="pieza", producto_id=prod["id"],
                                            cantidad=3)
    t = taller.execute("SELECT * FROM orden_trabajo WHERE id = ?", (tid,)).fetchone()
    assert (t["descripcion"], t["cantidad"], t["precio_cent"]) == (prod["nombre"], 3, 3 * prod["precio_cent"])
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        taller.execute("UPDATE orden_trabajo SET cantidad = 1 WHERE id = ?", (tid,))
    presupuesto_taller.retirar_trabajo(taller, oid, tid)
    assert taller.execute("SELECT estado FROM orden_trabajo WHERE id = ?", (tid,)).fetchone()[0] == "rechazado"


# --- La API: solo recepción y jefe de taller presentan y recogen firmas -------------------------------------------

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


def _orden_api(conn):
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    return _con_trabajos(conn, _orden(conn))


def test_api_recepcion_presenta_y_el_cliente_acepta_en_la_tablet(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    oid = _orden_api(conn)
    r = http.post(f"/api/ordenes/{oid}/presupuestos", headers=cab["recepcion"],
                  json={"firma_taller_png_base64": FIRMA, "entrega_dias_habiles": 1, "cliente_domicilio": DOMICILIO})
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert r.json()["documento"]["integro"] and r.json()["presupuestos"][0]["estado"] == "presentado"
    assert not r.json()["puede_trabajar"] and "art. 14.5" in r.json()["motivo_trabajar"]
    r = http.post(f"/api/presupuestos-taller/{pid}/aceptar", headers=cab["recepcion"],
                  json={"firma_png_base64": FIRMA_CLIENTE, "firmante_nombre": "Cliente Inventado"})
    assert r.status_code == 200, r.text
    assert r.json()["puede_trabajar"] and r.json()["puede_entregar"]
    d = http.get(f"/api/ordenes/{oid}/documentos/presupuesto?id={pid}", headers=cab["profesional"]).json()
    assert d["integro"] and d["firma_cliente"].startswith("data:image/png") and d["aceptacion"]
    accesos = conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE cliente_id = 1").fetchone()[0]
    assert accesos >= 3


def test_api_el_mecanico_ve_el_presupuesto_pero_no_lo_presenta_ni_recoge_firmas(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    oid = _orden_api(conn)
    assert http.get(f"/api/ordenes/{oid}/presupuesto", headers=cab["profesional"]).status_code == 200
    r = http.post(f"/api/ordenes/{oid}/presupuestos", headers=cab["profesional"],
                  json={"firma_taller_png_base64": FIRMA, "entrega_dias_habiles": 1, "cliente_domicilio": DOMICILIO})
    assert r.status_code == 403
    r = http.post(f"/api/ordenes/{oid}/renuncia", headers=cab["profesional"],
                  json={"encargo": "Lo que sea", "firmante_nombre": "X Y", "firma_png_base64": FIRMA_CLIENTE})
    assert r.status_code == 403
    r = http.post(f"/api/ordenes/{oid}/resguardos", headers=cab["profesional"],
                  json={"finalidad": "presupuesto", "entrega_prevista": "2027-01-12",
                        "firma_taller_png_base64": FIRMA, "cliente_domicilio": DOMICILIO})
    assert r.status_code == 403


def test_api_la_validez_por_debajo_de_doce_dias_habiles_da_error_claro(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    oid = _orden_api(conn)
    r = http.post(f"/api/ordenes/{oid}/presupuestos", headers=cab["admin"],
                  json={"firma_taller_png_base64": FIRMA, "entrega_dias_habiles": 1, "validez_dias_habiles": 5,
                        "cliente_domicilio": DOMICILIO})
    assert r.status_code in (400, 422) and "14.1" in r.text


def test_api_fuera_del_taller_no_hay_presupuesto_de_taller(monkeypatch, tmp_path):
    _, http, cab = _http(monkeypatch, tmp_path, sector="peluqueria")
    assert http.get("/api/ordenes/1/presupuesto", headers=cab["recepcion"]).status_code == 403


def test_la_demo_trae_un_presupuesto_aceptado_y_un_resguardo(tmp_path):
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "taller", ahora=datetime(2026, 12, 11, 10, 0), carpeta_archivos=tmp_path)
    # Las dos recepciones de hoy (desde T5 la demo trae también órdenes de días anteriores en otros estados).
    primera, segunda = (f[0] for f in conn.execute("SELECT id FROM orden WHERE entrada LIKE '2026-12-11%'"
                                                   " ORDER BY id"))
    p = conn.execute("SELECT id, estado FROM orden_presupuesto WHERE orden_id = ?", (primera,)).fetchone()
    assert p["estado"] == "aceptado" and presupuesto_taller.verificar_presupuesto(conn, p["id"])
    assert presupuesto_taller.puede_trabajar(conn, primera)[0] and presupuesto_taller.puede_entregar(conn, primera)[0]
    r = conn.execute("SELECT id, finalidad, entrega_prevista FROM orden_resguardo WHERE orden_id = ?",
                     (segunda,)).fetchone()
    assert r["finalidad"] == "presupuesto" and presupuesto_taller.verificar_resguardo(conn, r["id"])
    assert r["entrega_prevista"] == "2026-12-14"  # viernes + 1 día hábil = lunes
    assert not presupuesto_taller.puede_trabajar(conn, segunda)[0]


def test_la_web_tiene_el_presupuesto_la_renuncia_y_el_resguardo():
    from pathlib import Path

    js = (Path(app_mod.__file__).parent / "web" / "app.js").read_text(encoding="utf-8")
    for trozo in ("async function pantallaPresupuesto(", "function verDocumentoTaller(", '"5. Presupuesto y depósito"',
                  '"Firmar por el taller y presentar"', '"Acepta y firma"', '"No lo acepta"',
                  '"El cliente no quiere presupuesto"', '"Firmar la renuncia"',
                  '"Firmar por el taller y emitir el resguardo"', "art. 14.1", "art. 14.5", "art. 14.7"):
        assert trozo in js, trozo
