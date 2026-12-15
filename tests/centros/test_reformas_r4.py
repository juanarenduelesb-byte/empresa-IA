"""R4 (15/12/2026): partes de trabajo diarios con horas, fotos y firma del cliente, y pedidos a proveedores desde la
obra (RE3).

Se comprueba el parte (uno por obra y día, con la obra en obra, parada o terminada y dentro de sus fechas; horas de una
persona del equipo o de un operario con su nombre, en una partida de lo aceptado; fotos por su tipo real; cerrar con la
firma o sin ella con el motivo; cerrado no cambia y se comprueba su huella; anular y rehacer), el pedido (desde la obra,
a un proveedor activo, con líneas y partidas de lo aceptado; su texto con huella y nada que salga; recibir con el
albarán y lo que falta en la nota; la factura del proveedor con el coste sin IVA, una vez; anular), la migración 0052
(lo cerrado, lo pedido y lo recibido no cambian ni se borran), la API con sus permisos (el jefe de obra hace partes y
pide, pero no ve costes ni anula partes) y la demo. No hay norma leída que regule el parte ni el pedido: lo que se
decide aquí está dicho en `partes_obra.py` y `pedidos_obra.py`. Empresa, clientes, obras, operarios y proveedores
inventados.
"""

import base64
import sqlite3
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import banco_precios, db, demo, facturacion, obras, recambios_taller
from centros import partes_obra as pa
from centros import pedidos_obra as pe
from centros import presupuesto_obra as po
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"
HOY = date.fromisoformat(DIA)
MOMENTO = datetime.fromisoformat(f"{DIA}T18:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
FIRMA = base64.b64encode(demo.firma_demo(1)).decode("ascii")
FOTO = base64.b64encode(b"\xff\xd8\xff\xe0" + b"foto inventada de la obra" * 10).decode("ascii")


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "reformas", hoy=HOY)
    facturacion.datos_emisor(c, "B00000000", "Calle Inventada 12 · 28000 Ciudad Demo")
    return c


def _oficina(c):
    return c.execute("SELECT id FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()[0]


def _jefe(c):
    return c.execute("SELECT id FROM persona WHERE rol = 'profesional' ORDER BY id").fetchone()[0]


def _partida(c, codigo, capitulo, mo, mat, unidad="m2"):
    ya = c.execute("SELECT id FROM partida WHERE codigo = ?", (codigo,)).fetchone()
    if ya:
        return ya[0]
    return banco_precios.crear(c, {"codigo": codigo, "capitulo": capitulo, "descripcion": f"Partida {codigo}",
                                   "unidad": unidad, "mano_obra_cent": mo, "material_cent": mat,
                                   "maquinaria_cent": 0, "subcontrata_cent": 0}, momento=MOMENTO)


def _obra(c, empezar=True, solo=None):
    """Baño inventado con alicatado y desmontaje, aceptado el 03/01/2027 y empezado el 04/01/2027."""
    oid = obras.crear(c, 1, {"nombre": "Reforma de baño", "direccion": "Calle Inventada 3", "codigo_postal": "28000",
                             "municipio": "Ciudad Demo", "tipo": "vivienda_particular", "vivienda_terminada": "1998"},
                      _oficina(c), hoy=date(2027, 1, 2), momento=datetime(2027, 1, 2, 9))
    po.anadir_linea(c, oid, partida_id=_partida(c, "ALI-001", "Alicatados", 2200, 1800), cantidad_mil=4400,
                    momento=MOMENTO)
    po.anadir_linea(c, oid, partida_id=_partida(c, "DEM-003", "Demoliciones", 2500, 0, "ud"), cantidad_mil=2000,
                    momento=MOMENTO)
    propuesto = po.ver(c, oid, date(2027, 1, 2))["iva"]["propuesto_bp"]
    pid = po.presentar(c, oid, _oficina(c), propuesto, momento=datetime(2027, 1, 2, 10))
    capitulos = [x["numero"] for x in po.capitulos_de(c, pid) if x["nombre"] == solo] if solo else None
    po.aceptar(c, pid, _oficina(c), FIRMA, "Cliente Inventado Uno", capitulos=capitulos,
               momento=datetime(2027, 1, 3, 10))
    if empezar:
        obras.cambiar_estado(c, oid, "en_obra", _oficina(c), fecha="2027-01-04", hoy=date(2027, 1, 4),
                             momento=datetime(2027, 1, 4, 8))
    return oid


def _ids(c, oid):
    return {x["codigo"]: x["id"] for x in pa.lineas_aceptadas(c, oid)}


def _proveedor(c, nombre="Almacén de Azulejos Inventado"):
    return recambios_taller.crear_proveedor(c, nombre, _oficina(c), nif="B99999999", telefono="600000000",
                                            momento=MOMENTO)


# --- Parte de trabajo ------------------------------------------------------------------------------------------

def test_parte_con_horas_fotos_y_firma(conn, tmp_path):
    oid = _obra(conn)
    ids = _ids(conn, oid)
    pid = pa.crear(conn, oid, _jefe(conn), "Desmontado el plato de ducha y picado el alicatado viejo", DIA,
                   "Tubería de plomo detrás del lavabo", hoy=HOY, momento=MOMENTO)
    pa.anadir_horas(conn, pid, 80, persona_id=_jefe(conn), linea_id=ids["DEM-003"])
    pa.anadir_horas(conn, pid, 75, operario="Operario Inventado Uno", nota="Peón")
    pa.anadir_foto(conn, tmp_path, pid, FOTO, _jefe(conn), nota="Antes de picar", momento=MOMENTO)
    pa.cerrar(conn, pid, _jefe(conn), FIRMA, "Cliente Inventado Uno", momento=MOMENTO)
    v = pa.ver(conn, pid)
    assert v["estado"] == "cerrado" and v["total_dec"] == 155 and len(v["fotos"]) == 1 and v["integro"]
    doc = v["documento"]
    assert "PARTE DE TRABAJO DEL 11/01/2027" in doc and "Tubería de plomo" in doc
    assert "- Operario Inventado Uno: 7,5 h · Peón" in doc and "Total: 15,5 h" in doc
    sha = conn.execute("SELECT sha256 FROM obra_parte_foto").fetchone()[0]
    assert f"- {sha}" in doc and "Firma: Cliente Inventado Uno" in doc
    assert v["firma_cliente"].startswith("data:image/png;base64,")
    # La foto se lee por su huella; el parte no lleva importes.
    fila, datos = pa.leer_foto(conn, tmp_path, v["fotos"][0]["id"])
    assert datos == base64.b64decode(FOTO) and "€" not in doc


def test_un_parte_por_obra_y_dia_y_dentro_de_sus_fechas(conn):
    oid = _obra(conn)
    pa.crear(conn, oid, _jefe(conn), "Trabajo del día", DIA, hoy=HOY, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="ya tiene el parte"):
        pa.crear(conn, oid, _jefe(conn), "Otro", DIA, hoy=HOY, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="todavía no ha llegado"):
        pa.crear(conn, oid, _jefe(conn), "Mañana", "2027-01-12", hoy=HOY, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="empezó el 04/01/2027"):
        pa.crear(conn, oid, _jefe(conn), "Antes de empezar", "2027-01-03", hoy=HOY, momento=MOMENTO)
    # La base tampoco deja dos vivos del mismo día.
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO obra_parte (obra_id, fecha, trabajo, creado_por, creado) VALUES (?, ?, 'xxx', ?, ?)",
                     (oid, DIA, _jefe(conn), DIA))


def test_sin_obra_en_marcha_no_hay_parte(conn):
    oid = _obra(conn, empezar=False)
    with pytest.raises(DatoNoValido, match="en obra, parada o terminada"):
        pa.crear(conn, oid, _jefe(conn), "Trabajo", DIA, hoy=HOY, momento=MOMENTO)


@pytest.mark.parametrize("kw, mensaje", [
    ({"horas_dec": 0, "operario": "Operario"}, "0,1 a 24"),
    ({"horas_dec": 241, "operario": "Operario"}, "0,1 a 24"),
    ({"horas_dec": 10}, "una de las dos"),
    ({"horas_dec": 10, "operario": "Operario", "persona_id": 1}, "una de las dos"),
    ({"horas_dec": 10, "persona_id": 9999}, "no está en el equipo"),
])
def test_horas_validas(conn, kw, mensaje):
    oid = _obra(conn)
    pid = pa.crear(conn, oid, _jefe(conn), "Trabajo del día", DIA, hoy=HOY, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match=mensaje):
        pa.anadir_horas(conn, pid, **kw)


def test_horas_solo_en_partidas_de_lo_aceptado(conn):
    # El cliente acepta solo las demoliciones: el alicatado no se hace y no admite horas.
    oid = _obra(conn, solo="Demoliciones")
    assert set(_ids(conn, oid)) == {"DEM-003"}
    otra = conn.execute("SELECT id FROM obra_presupuesto_linea WHERE codigo = 'ALI-001'").fetchone()[0]
    pid = pa.crear(conn, oid, _jefe(conn), "Trabajo del día", DIA, hoy=HOY, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="no está en lo aceptado"):
        pa.anadir_horas(conn, pid, 10, operario="Operario Inventado", linea_id=otra)


def test_foto_por_su_tipo_real(conn, tmp_path):
    oid = _obra(conn)
    pid = pa.crear(conn, oid, _jefe(conn), "Trabajo del día", DIA, hoy=HOY, momento=MOMENTO)
    falsa = base64.b64encode(b"%PDF-1.4 no es una foto").decode()
    with pytest.raises(DatoNoValido, match="JPEG, PNG o WebP"):
        pa.anadir_foto(conn, tmp_path, pid, falsa, _jefe(conn))
    with pytest.raises(DatoNoValido, match="base64"):
        pa.anadir_foto(conn, tmp_path, pid, "esto no es base64!", _jefe(conn))


def test_cerrar_pide_horas_y_firma_o_motivo(conn):
    oid = _obra(conn)
    pid = pa.crear(conn, oid, _jefe(conn), "Trabajo del día", DIA, hoy=HOY, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="al menos un operario"):
        pa.cerrar(conn, pid, _jefe(conn), FIRMA, "Cliente", momento=MOMENTO)
    pa.anadir_horas(conn, pid, 80, operario="Operario Inventado")
    with pytest.raises(DatoNoValido, match="Falta la firma"):
        pa.cerrar(conn, pid, _jefe(conn), momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="no las dos"):
        pa.cerrar(conn, pid, _jefe(conn), FIRMA, "Cliente", sin_firma_motivo="No estaba", momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="nombre de quien firma"):
        pa.cerrar(conn, pid, _jefe(conn), FIRMA, momento=MOMENTO)
    pa.cerrar(conn, pid, _jefe(conn), sin_firma_motivo="El cliente no estaba en casa", momento=MOMENTO)
    v = pa.ver(conn, pid)
    assert v["estado"] == "cerrado" and v["firma_cliente"] is None and v["integro"]
    assert "Sin la firma del cliente: El cliente no estaba en casa" in v["documento"]


def test_cerrado_no_cambia_y_se_comprueba(conn, tmp_path):
    oid = _obra(conn)
    pid = pa.crear(conn, oid, _jefe(conn), "Trabajo del día", DIA, hoy=HOY, momento=MOMENTO)
    hid = pa.anadir_horas(conn, pid, 80, operario="Operario Inventado")
    pa.anadir_foto(conn, tmp_path, pid, FOTO, _jefe(conn))
    pa.cerrar(conn, pid, _jefe(conn), FIRMA, "Cliente Inventado Uno", momento=MOMENTO)
    for hacer in (lambda: pa.cambiar(conn, pid, "Otro trabajo"),
                  lambda: pa.anadir_horas(conn, pid, 10, operario="Otro"),
                  lambda: pa.quitar_horas(conn, hid),
                  lambda: pa.anadir_foto(conn, tmp_path, pid, FOTO, _jefe(conn))):
        with pytest.raises(DatoNoValido, match="ya no cambia"):
            hacer()
    # Ni a mano en la base (migración 0052).
    for sql in ("UPDATE obra_parte SET trabajo = 'Cambiado' WHERE id = ?",
                "UPDATE obra_parte_horas SET horas_dec = 1 WHERE parte_id = ?",
                "DELETE FROM obra_parte_horas WHERE parte_id = ?",
                "DELETE FROM obra_parte_foto WHERE parte_id = ?",
                "DELETE FROM obra_parte WHERE id = ?",
                "UPDATE obra_parte SET estado = 'abierto' WHERE id = ?"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql, (pid,))
    # Si se toca el texto saltándose la base, la comprobación lo ve.
    conn.execute("DROP TRIGGER obra_parte_cerrado_fijo")
    conn.execute("UPDATE obra_parte SET documento = replace(documento, '8 h', '9 h') WHERE id = ?", (pid,))
    assert not pa.verificar(conn, pid)


def test_anular_y_rehacer_el_del_mismo_dia(conn):
    oid = _obra(conn)
    pid = pa.crear(conn, oid, _jefe(conn), "Trabajo del día", DIA, hoy=HOY, momento=MOMENTO)
    pa.anadir_horas(conn, pid, 80, operario="Operario Inventado")
    pa.cerrar(conn, pid, _jefe(conn), sin_firma_motivo="No estaba", momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="por qué"):
        pa.anular(conn, pid, _oficina(conn), "")
    pa.anular(conn, pid, _oficina(conn), "Eran 6 horas, no 8", momento=MOMENTO)
    v = pa.ver(conn, pid)
    assert v["estado"] == "anulado" and v["integro"] and v["documento"]  # lo firmado queda guardado
    nuevo = pa.crear(conn, oid, _jefe(conn), "Trabajo del día", DIA, hoy=HOY, momento=MOMENTO)
    lista = pa.de_obra(conn, oid, HOY)
    assert [p["id"] for p in lista["partes"]] == [nuevo, pid] and not lista["falta_hoy"]


def test_falta_el_parte_de_hoy(conn):
    oid = _obra(conn)
    assert pa.de_obra(conn, oid, HOY)["falta_hoy"]


# --- Pedidos a proveedores ----------------------------------------------------------------------------------------

def test_pedido_desde_la_obra_con_su_texto(conn):
    oid = _obra(conn)
    prov = _proveedor(conn)
    ids = _ids(conn, oid)
    pid = pe.pedir(conn, oid, prov, _jefe(conn), [
        {"descripcion": "Azulejo blanco 20×20 inventado", "unidad": "m²", "cantidad_mil": 5000, "referencia": "AZ-1",
         "linea_id": ids["ALI-001"]},
        {"descripcion": "Cemento cola", "unidad": "saco", "cantidad_mil": 3000},
    ], entrega="obra", entrega_prevista="2027-01-13", nota="Llamar antes de subir", momento=MOMENTO)
    v = pe.ver(conn, pid, con_costes=True)
    assert v["numero"] == "PE-2027-0001" and v["estado"] == "pedido" and v["integro"]
    doc = v["documento"]
    assert "A: Almacén de Azulejos Inventado · NIF B99999999" in doc
    assert "en la obra, Calle Inventada 3 · 28000 · Ciudad Demo" in doc and "Para el 13/01/2027" in doc
    assert "1. 5 m² · Azulejo blanco 20×20 inventado · ref. AZ-1" in doc and "2. 3 saco · Cemento cola" in doc
    assert v["lineas"][0]["partida"].endswith("Partida ALI-001")
    assert pe.pedir(conn, oid, prov, _jefe(conn), [{"descripcion": "Llagueado", "unidad": "kg", "cantidad_mil": 1}],
                    momento=MOMENTO) and pe.de_obra(conn, oid, True)["pendientes"] == 2


@pytest.mark.parametrize("lineas, mensaje", [
    ([], "al menos una línea"),
    ([{"descripcion": "x", "unidad": "ud", "cantidad_mil": 1}], "va de 2 a 200"),
    ([{"descripcion": "Azulejo", "unidad": "", "cantidad_mil": 1}], "unidad de la línea 1"),
    ([{"descripcion": "Azulejo", "unidad": "ud", "cantidad_mil": 0}], "cantidad de la línea 1"),
    ([{"descripcion": "Azulejo", "unidad": "ud", "cantidad_mil": 1, "linea_id": 99999}], "no está en lo aceptado"),
])
def test_lineas_del_pedido_validas(conn, lineas, mensaje):
    oid = _obra(conn)
    with pytest.raises(DatoNoValido, match=mensaje):
        pe.pedir(conn, oid, _proveedor(conn), _jefe(conn), lineas, momento=MOMENTO)


def test_pedido_con_obra_aceptada_y_proveedor_activo(conn):
    oid = _obra(conn, empezar=False)  # aceptada: se pide antes de empezar
    prov = _proveedor(conn)
    linea = [{"descripcion": "Azulejo", "unidad": "m²", "cantidad_mil": 1000}]
    assert pe.pedir(conn, oid, prov, _oficina(conn), linea, momento=MOMENTO)
    recambios_taller.cambiar_proveedor(conn, prov, False)
    with pytest.raises(DatoNoValido, match="de baja"):
        pe.pedir(conn, oid, prov, _oficina(conn), linea, momento=MOMENTO)
    obras.cambiar_estado(conn, oid, "anulada", _oficina(conn), nota="No sigue", hoy=HOY, momento=MOMENTO)
    recambios_taller.cambiar_proveedor(conn, prov, True)
    with pytest.raises(DatoNoValido, match="aceptada, en obra o parada"):
        pe.pedir(conn, oid, prov, _oficina(conn), linea, momento=MOMENTO)


def test_recibir_con_albaran_y_apuntar_la_factura(conn):
    oid = _obra(conn)
    pid = pe.pedir(conn, oid, _proveedor(conn), _jefe(conn), [
        {"descripcion": "Azulejo", "unidad": "m²", "cantidad_mil": 5000},
        {"descripcion": "Cemento cola", "unidad": "saco", "cantidad_mil": 3000}], momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="cuando el material ha llegado"):
        pe.apuntar_factura(conn, pid, _oficina(conn), "FP-1", DIA, {1: 1000, 2: 500}, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="albarán"):
        pe.recibir(conn, pid, _jefe(conn), "", momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="qué falta"):
        pe.recibir(conn, pid, _jefe(conn), "ALB-77", {2: 2000}, momento=MOMENTO)
    pe.recibir(conn, pid, _jefe(conn), "ALB-77", {2: 2000}, "Falta un saco: lo traen el jueves", momento=MOMENTO)
    v = pe.ver(conn, pid, con_costes=False)
    assert v["estado"] == "recibido" and v["incompleto"] and "coste_cent" not in v
    assert "coste_unit_cent" not in v["lineas"][0] and not v["facturado"]
    with pytest.raises(DatoNoValido, match="línea 2"):
        pe.apuntar_factura(conn, pid, _oficina(conn), "FP-1", DIA, {1: 1250}, momento=MOMENTO)
    pe.apuntar_factura(conn, pid, _oficina(conn), "FP-1", DIA, {1: 1250, 2: 633}, momento=MOMENTO)
    v = pe.ver(conn, pid, con_costes=True)
    # 5 m² × 12,50 € = 62,50 €; 2 sacos (los que llegaron) × 6,33 € = 12,66 €.
    assert [x["coste_cent"] for x in v["lineas"]] == [6250, 1266] and v["coste_cent"] == 7516
    with pytest.raises(DatoNoValido, match="ya tiene apuntada"):
        pe.apuntar_factura(conn, pid, _oficina(conn), "FP-2", DIA, {1: 1, 2: 1}, momento=MOMENTO)
    assert pe.de_obra(conn, oid, True)["coste_cent"] == 7516


def test_anular_el_pedido(conn):
    oid = _obra(conn)
    pid = pe.pedir(conn, oid, _proveedor(conn), _jefe(conn),
                   [{"descripcion": "Azulejo", "unidad": "m²", "cantidad_mil": 5000}], momento=MOMENTO)
    pe.anular(conn, pid, _oficina(conn), "No tienen ese modelo", momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="anulado"):
        pe.recibir(conn, pid, _jefe(conn), "ALB-1", momento=MOMENTO)


def test_lo_pedido_y_lo_recibido_no_cambian_en_la_base(conn):
    oid = _obra(conn)
    pid = pe.pedir(conn, oid, _proveedor(conn), _jefe(conn),
                   [{"descripcion": "Azulejo", "unidad": "m²", "cantidad_mil": 5000}], momento=MOMENTO)
    pe.recibir(conn, pid, _jefe(conn), "ALB-77", momento=MOMENTO)
    pe.apuntar_factura(conn, pid, _oficina(conn), "FP-1", DIA, {1: 1250}, momento=MOMENTO)
    for sql in ("UPDATE obra_pedido SET proveedor_id = proveedor_id + 1 WHERE id = ?",
                "UPDATE obra_pedido SET documento = 'otro' WHERE id = ?",
                "UPDATE obra_pedido SET albaran = 'ALB-78' WHERE id = ?",
                "UPDATE obra_pedido SET factura_numero = 'FP-2' WHERE id = ?",
                "UPDATE obra_pedido SET estado = 'anulado' WHERE id = ?",
                "UPDATE obra_pedido_linea SET cantidad_mil = 1 WHERE pedido_id = ?",
                "UPDATE obra_pedido_linea SET coste_unit_cent = 1 WHERE pedido_id = ?",
                "DELETE FROM obra_pedido_linea WHERE pedido_id = ?",
                "DELETE FROM obra_pedido WHERE id = ?"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql, (pid,))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO obra_pedido_linea (pedido_id, numero, descripcion, unidad, cantidad_mil)"
                     " VALUES (?, 9, 'Otra cosa', 'ud', 1000)", (pid,))


# --- API y permisos -------------------------------------------------------------------------------------------

def _http(monkeypatch, tmp_path):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T18:00")
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "reformas", hoy=HOY)
    facturacion.datos_emisor(c, "B00000000", "Calle Inventada 12 · 28000 Ciudad Demo")
    http = TestClient(app_mod.crear_app(c, carpeta_archivos=tmp_path))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = c.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return c, http, cab


def test_api_el_jefe_de_obra_hace_el_parte_y_lo_firma_el_cliente(monkeypatch, tmp_path):
    c, api, cab = _http(monkeypatch, tmp_path)
    jefe, ofi = cab["profesional"], cab["recepcion"]
    oid = _obra(c)
    r = api.get(f"/api/obras/{oid}/partes", headers=jefe)
    assert r.status_code == 200 and r.json()["falta_hoy"] and r.json()["partidas"]
    r = api.post(f"/api/obras/{oid}/partes", headers=jefe, json={"trabajo": "Picado del alicatado"})
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert r.json()["fecha"] == DIA
    assert api.post(f"/api/partes-obra/{pid}/horas", headers=jefe,
                    json={"horas_dec": 80, "operario": "Operario Inventado"}).status_code == 201
    r = api.post(f"/api/partes-obra/{pid}/fotos", headers=jefe, json={"contenido_base64": FOTO})
    assert r.status_code == 201, r.text
    foto = r.json()["fotos"][0]["id"]
    r = api.get(f"/api/partes-obra/fotos/{foto}", headers=jefe)
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    r = api.post(f"/api/partes-obra/{pid}/cerrar", headers=jefe,
                 json={"firma_png_base64": FIRMA, "firmante_nombre": "Cliente Inventado Uno"})
    assert r.status_code == 200 and r.json()["estado"] == "cerrado" and r.json()["integro"]
    # Anular lo hacen el dueño y la oficina.
    assert api.post(f"/api/partes-obra/{pid}/anular", headers=jefe, json={"nota": "Mal"}).status_code == 403
    assert api.post(f"/api/partes-obra/{pid}/anular", headers=ofi, json={"nota": "Mal apuntado"}).status_code == 200
    c.close()


def test_api_pedido_sin_costes_para_el_jefe_de_obra(monkeypatch, tmp_path):
    c, api, cab = _http(monkeypatch, tmp_path)
    jefe, ofi = cab["profesional"], cab["recepcion"]
    oid = _obra(c)
    # El jefe de obra no da de alta proveedores, pero los ve con el teléfono (sin NIF ni nota).
    assert api.post("/api/reformas/proveedores", headers=jefe, json={"nombre": "Otro"}).status_code == 403
    r = api.post("/api/reformas/proveedores", headers=ofi, json={"nombre": "Almacén Inventado", "nif": "B9"})
    assert r.status_code == 201
    prov = r.json()["id"]
    vistos = api.get("/api/reformas/proveedores", headers=jefe).json()["proveedores"]
    assert vistos == [{"id": prov, "nombre": "Almacén Inventado", "telefono": None, "activo": 1}]
    r = api.post(f"/api/obras/{oid}/pedidos", headers=jefe, json={
        "proveedor_id": prov, "lineas": [{"descripcion": "Azulejo", "unidad": "m²", "cantidad_mil": 5000}]})
    assert r.status_code == 201, r.text
    ped = r.json()["id"]
    assert api.post(f"/api/pedidos-obra/{ped}/recibir", headers=jefe, json={"albaran": "ALB-1"}).status_code == 200
    assert api.post(f"/api/pedidos-obra/{ped}/factura", headers=jefe,
                    json={"numero": "FP-1", "fecha": DIA, "costes": {"1": 1250}}).status_code == 403
    r = api.post(f"/api/pedidos-obra/{ped}/factura", headers=ofi,
                 json={"numero": "FP-1", "fecha": DIA, "costes": {"1": 1250}})
    assert r.status_code == 200 and r.json()["coste_cent"] == 6250
    # El jefe de obra ve el pedido recibido, pero ni un coste ni la factura.
    v = api.get(f"/api/obras/{oid}/pedidos", headers=jefe).json()
    assert "coste_cent" not in v and not v["con_costes"]
    assert not any("cent" in k or k.startswith("factura_") for k in v["pedidos"][0])
    assert not any("coste" in k for k in v["pedidos"][0]["lineas"][0])
    assert api.get(f"/api/obras/{oid}/pedidos", headers=ofi).json()["coste_cent"] == 6250
    c.close()


def test_api_anula_el_pedido_quien_lo_pidio(monkeypatch, tmp_path):
    c, api, cab = _http(monkeypatch, tmp_path)
    oid = _obra(c)
    prov = _proveedor(c)
    linea = [{"descripcion": "Azulejo", "unidad": "m²", "cantidad_mil": 5000}]
    de_oficina = pe.pedir(c, oid, prov, _oficina(c), linea, momento=MOMENTO)
    assert api.post(f"/api/pedidos-obra/{de_oficina}/anular", headers=cab["profesional"],
                    json={"nota": "No hace falta"}).status_code == 403
    r = api.post(f"/api/obras/{oid}/pedidos", headers=cab["profesional"], json={"proveedor_id": prov, "lineas": linea})
    assert api.post(f"/api/pedidos-obra/{r.json()['id']}/anular", headers=cab["profesional"],
                    json={"nota": "Lo pedí dos veces"}).status_code == 200
    c.close()


def test_api_no_existe_en_otros_sectores(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "taller", hoy=HOY)
    http = TestClient(app_mod.crear_app(c))
    p = c.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
    cab = {"Authorization": "Bearer " + tok}
    for ruta in ("/api/obras/1/partes", "/api/obras/1/pedidos", "/api/reformas/proveedores"):
        assert http.get(ruta, headers=cab).status_code == 403, ruta
    c.close()


# --- Demo -----------------------------------------------------------------------------------------------------

def test_demo_completa_trae_partes_y_pedidos(tmp_path):
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "reformas", ahora=datetime(2027, 1, 11, 11, 0))
    partes = c.execute("SELECT id, estado, firma_cliente_png IS NOT NULL AS firmado FROM obra_parte").fetchall()
    assert len(partes) >= 5 and {p["estado"] for p in partes} >= {"abierto", "cerrado"}
    assert any(p["firmado"] for p in partes) and all(pa.verificar(c, p["id"]) for p in partes)
    estados = {f[0] for f in c.execute("SELECT estado FROM obra_pedido")}
    assert estados >= {"pedido", "recibido"}
    assert c.execute("SELECT COUNT(*) FROM obra_pedido WHERE factura_numero IS NOT NULL").fetchone()[0] >= 1
    assert all(pe.verificar(c, f[0]) for f in c.execute("SELECT id FROM obra_pedido"))


# --- Repaso (15/12): un día no tiene más de 24 horas -----------------------------------------------------------

def test_repaso_una_persona_no_pasa_de_24_horas_en_un_dia_sumando_partes(conn):
    """Cada línea iba hasta 24 h, pero la misma persona podía salir dos veces en el parte o en los partes de dos
    obras del mismo día (48 h o más) y R5 cobraba todas esas horas como coste real. Lo anulado no cuenta; otro día,
    sí se puede."""
    jefe = _jefe(conn)
    o1, o2 = _obra(conn), _obra(conn)
    p1 = pa.crear(conn, o1, jefe, "Trabajo del día", DIA, hoy=HOY, momento=MOMENTO)
    p2 = pa.crear(conn, o2, jefe, "Trabajo del día", DIA, hoy=HOY, momento=MOMENTO)
    pa.anadir_horas(conn, p1, 160, persona_id=jefe)
    pa.anadir_horas(conn, p2, 80, persona_id=jefe)  # 24 h justas: vale
    with pytest.raises(DatoNoValido, match="24 h"):
        pa.anadir_horas(conn, p1, 1, persona_id=jefe)
    with pytest.raises(DatoNoValido, match="24 h"):
        pa.anadir_horas(conn, p2, 1, persona_id=jefe)
    # El operario de fuera, por su nombre (sin distinguir mayúsculas ni espacios de más).
    pa.anadir_horas(conn, p1, 200, operario="Peón Inventado")
    with pytest.raises(DatoNoValido, match="24 h"):
        pa.anadir_horas(conn, p2, 50, operario="  peón   inventado ")
    # Anulado el parte de la obra 2, sus horas no cuentan.
    pa.cerrar(conn, p2, jefe, sin_firma_motivo="No estaba", momento=MOMENTO)
    pa.anular(conn, p2, _oficina(conn), "Era de otra obra", momento=MOMENTO)
    pa.anadir_horas(conn, p1, 80, persona_id=jefe)
    # Otro día, otra cuenta.
    p3 = pa.crear(conn, o1, jefe, "Trabajo del día", "2027-01-08", hoy=HOY, momento=MOMENTO)
    pa.anadir_horas(conn, p3, 240, persona_id=jefe)
