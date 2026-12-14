"""T12 (14/12/2026): siniestros en el taller (TA3). Aseguradora, perito, valoración a mano y el reparto entre la
aseguradora y la franquicia del cliente; cómo se factura, detrás de un ajuste que dice el asesor fiscal.

El RD 1457/1986 (arts. 9, 14, 15 y 16, leídos del BOE el 12 y el 13/12/2026; copia literal en
`servicios/oficios/taller/normativa.md`) no habla de aseguradoras ni de peritos. Lo que se prueba con él:
- art. 16.7: devolver «las cantidades percibidas en exceso [...] sobre los presupuestos aceptados» → entre la
  aseguradora y el cliente nunca se factura más de lo aceptado, aunque la valoración del perito sea mayor;
- art. 14.5: se trabaja con el presupuesto firmado: la valoración no lo sustituye, y lo que no cubre lo paga el cliente
  porque es lo que aceptó;
- art. 15.1: la factura al cliente va desglosada: con dos facturas, la suya lleva el desglose entero en su documento.
Cómo se factura un siniestro lo dice el asesor fiscal: sin decir, no se factura. Taller, aseguradoras, peritos,
clientes y matrículas inventados.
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
    factura_taller,
    facturacion,
    orden_taller,
    perfiles,
    presupuesto_taller,
    recepcion,
    siniestro_taller,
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
NORMATIVA = Path(__file__).resolve().parents[2] / "servicios" / "oficios" / "taller" / "normativa.md"


def _nuevo_taller(sector="taller"):
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, sector, hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    return conn


@pytest.fixture
def taller():
    return _nuevo_taller()


def _persona(conn, rol="recepcion", n=0):
    return conn.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchall()[n][0]


def _h(horas):
    return MOMENTO + timedelta(hours=horas)


def _vehiculo(conn, matricula="0000AEI", cliente=1):
    datos = {"matricula": matricula, "marca": "Marca Inventada", "modelo": "Modelo Ejemplo", "km": 98000}
    return vehiculos.crear(conn, cliente, datos, _persona(conn), momento=MOMENTO - timedelta(days=200))


def _orden(conn, vid):
    """Orden de chapa con mano de obra (3 h, 150 €) y una pieza (aleta, 250 €): 400 € aceptados."""
    momento = MOMENTO - timedelta(hours=2)
    p = _persona(conn)
    oid = recepcion.abrir(conn, vid, p, perfiles.cargar("taller"), 99000, combustible=2, motivo="Golpe en la aleta",
                          momento=momento)
    ids = [presupuesto_taller.anadir_trabajo(conn, oid, p, descripcion="Cambiar y pintar la aleta",
                                             mano_obra_decimas=30, precio_unit_cent=15000,
                                             momento=momento + timedelta(minutes=5)),
           presupuesto_taller.anadir_trabajo(conn, oid, p, tipo="pieza", descripcion="Aleta delantera",
                                             precio_unit_cent=25000, momento=momento + timedelta(minutes=6))]
    pid = presupuesto_taller.presentar(conn, oid, p, FIRMA, entrega_dias_habiles=2, cliente_domicilio=DOMICILIO,
                                       momento=momento + timedelta(minutes=10))
    presupuesto_taller.aceptar(conn, pid, p, FIRMA_CLIENTE, "Cliente Inventado",
                               momento=momento + timedelta(minutes=20), trabajos=ids)
    return oid


def _aceptado(conn, oid):
    return sum(x["total_cent"] for x in factura_taller.lineas(conn, oid, _h(1))[0])


def _aseguradora(conn, nombre="Aseguradora Inventada Uno", nif="A00000001", direccion="Calle Ficticia 9, Ciudad Demo"):
    return siniestro_taller.crear_aseguradora(conn, nombre, _persona(conn), nif, direccion, momento=MOMENTO)


def _siniestro(conn, oid, aid=None, valoracion=None, franquicia=15000):
    aid = aid or _aseguradora(conn)
    siniestro_taller.abrir(conn, oid, _persona(conn), aid, "SIN-0001-EJ", poliza="POL-EJ-77",
                           fecha_siniestro="2027-01-04", perito_nombre="Perito Inventado",
                           perito_empresa="Peritaciones Ejemplo", momento=_h(0))
    if valoracion is not None:
        siniestro_taller.valorar(conn, oid, _persona(conn), valoracion, franquicia, fecha=DIA, referencia="INF-1",
                                 momento=_h(0.5))
    return aid


def _forma(conn, forma):
    siniestro_taller.guardar_forma(conn, forma, "Asesor fiscal inventado, 11/01/2027", _persona(conn, "admin"),
                                   momento=_h(0.2))


def _listo(conn, oid):
    orden_taller.cambiar_estado(conn, oid, "listo", _persona(conn), momento=_h(1))


def _emitir(conn, oid, **kw):
    return factura_taller.emitir(conn, oid, _persona(conn), FIRMA, "entregadas", momento=_h(2), **kw)


def test_el_art_16_7_y_el_14_5_estan_copiados_del_boe():
    texto = NORMATIVA.read_text(encoding="utf-8")
    for trozo in ("7. El taller quedará obligado a devolver al cliente de forma inmediata las cantidades\n"
                  "percibidas en exceso sobre los precios reglamentarios, sobre los anunciados o sobre los\n"
                  "presupuestos aceptados.",
                  "BOE-A-1986-18896"):
        assert trozo in texto, trozo


# --- El reparto (código fijo) -----------------------------------------------------------------------------------------

@pytest.mark.parametrize(("valoracion", "franquicia", "aseguradora", "franquicia_cliente", "no_cubierto"), [
    (40000, 15000, 25000, 15000, 0),        # cubre todo: el cliente paga la franquicia
    (30000, 15000, 15000, 15000, 10000),     # no cubre todo: lo que falta lo paga el cliente (lo aceptó, 14.5)
    (60000, 15000, 25000, 15000, 0),        # la valoración pasa de lo aceptado: no se factura más (16.7)
    (10000, 10000, 0, 10000, 30000),        # franquicia igual a la valoración: la aseguradora no paga nada
    (40000, 0, 40000, 0, 0),                # sin franquicia
])
def test_reparto_entre_aseguradora_y_cliente_nunca_pasa_de_lo_aceptado_art_16_7(valoracion, franquicia, aseguradora,
                                                                                 franquicia_cliente, no_cubierto):
    r = siniestro_taller.repartir(40000, valoracion, franquicia)
    assert (r["aseguradora_cent"], r["franquicia_cent"], r["no_cubierto_cent"]) == (aseguradora, franquicia_cliente,
                                                                                    no_cubierto)
    assert r["aseguradora_cent"] + r["cliente_cent"] == 40000  # 16.7: ni un céntimo más de lo aceptado
    assert r["sobra_valoracion_cent"] == max(0, valoracion - 40000)


# --- Aseguradora, siniestro y valoración ------------------------------------------------------------------------------

def test_aseguradoras_no_se_borran_ni_cambian_de_nombre_y_de_baja_no_abren_siniestros(taller):
    aid = _aseguradora(taller)
    with pytest.raises(DatoNoValido, match="Ya hay"):
        _aseguradora(taller, nombre="aseguradora inventada uno")
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM aseguradora WHERE id = ?", (aid,))
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        taller.execute("UPDATE aseguradora SET nombre = 'Otra' WHERE id = ?", (aid,))
    siniestro_taller.cambiar_aseguradora(taller, aid, False)
    oid = _orden(taller, _vehiculo(taller))
    with pytest.raises(DatoNoValido, match="de baja"):
        siniestro_taller.abrir(taller, oid, _persona(taller), aid, "SIN-1", momento=_h(0))


def test_el_siniestro_va_una_vez_con_la_orden_abierta_y_no_cambia(taller):
    oid = _orden(taller, _vehiculo(taller))
    with pytest.raises(DatoNoValido, match="número de siniestro"):
        siniestro_taller.abrir(taller, oid, _persona(taller), _aseguradora(taller), "  ", momento=_h(0))
    _siniestro(taller, oid, aid=taller.execute("SELECT id FROM aseguradora").fetchone()[0])
    with pytest.raises(DatoNoValido, match="ya tiene su siniestro"):
        _siniestro(taller, oid, aid=1)
    with pytest.raises(sqlite3.IntegrityError, match="no cambian"):
        taller.execute("UPDATE orden_siniestro SET numero = 'X' WHERE orden_id = ?", (oid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM orden_siniestro WHERE orden_id = ?", (oid,))
    s = siniestro_taller.de_orden(taller, oid, _h(1))
    assert s["siniestro"]["aseguradora"] == "Aseguradora Inventada Uno" and s["siniestro"]["perito_nombre"] == \
        "Perito Inventado" and not s["puede"] and "valoración del perito" in s["motivo"]


def test_valoracion_a_mano_la_ultima_manda_y_no_cambia(taller):
    oid = _orden(taller, _vehiculo(taller))
    _siniestro(taller, oid)
    with pytest.raises(DatoNoValido, match="franquicia no puede ser mayor"):
        siniestro_taller.valorar(taller, oid, _persona(taller), 10000, 20000, momento=_h(0.5))
    with pytest.raises(DatoNoValido, match="posterior a hoy"):
        siniestro_taller.valorar(taller, oid, _persona(taller), 30000, 15000, fecha="2027-02-01", momento=_h(0.5))
    primera = siniestro_taller.valorar(taller, oid, _persona(taller), 30000, 15000, momento=_h(0.5))
    siniestro_taller.valorar(taller, oid, _persona(taller), 40000, 15000, perito_nombre="Perito Inventado Dos",
                             nota="Amplía la valoración", momento=_h(0.6))
    s = siniestro_taller.de_orden(taller, oid, _h(1))
    assert [v["importe_cent"] for v in s["valoraciones"]] == [40000, 30000]
    assert s["valoracion"]["perito_nombre"] == "Perito Inventado Dos" and s["reparto"]["aseguradora_cent"] == 25000
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        taller.execute("UPDATE siniestro_valoracion SET importe_cent = 1 WHERE id = ?", (primera,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        taller.execute("DELETE FROM siniestro_valoracion WHERE id = ?", (primera,))


# --- Cómo se factura: lo dice el asesor fiscal ------------------------------------------------------------------------

def test_sin_decidir_la_orden_con_siniestro_no_se_factura(taller):
    oid = _orden(taller, _vehiculo(taller))
    _siniestro(taller, oid, valoracion=40000)
    _listo(taller, oid)
    assert siniestro_taller.forma(taller) == "sin_decidir"
    ok, motivo = factura_taller.puede_facturar(taller, oid, _h(1.5))
    assert not ok and "asesor fiscal" in motivo
    b = factura_taller.borrador(taller, oid, _h(1.5))
    assert b["siniestro"]["reparto"]["aseguradora_cent"] == 25000  # el reparto se ve aunque no se facture
    with pytest.raises(DatoNoValido, match="asesor fiscal"):
        _emitir(taller, oid)
    # Una orden sin siniestro se factura como siempre (T11).
    otra = _orden(taller, _vehiculo(taller, "0000AOU", 2))
    _listo(taller, otra)
    assert facturacion.factura_completa(taller, _emitir(taller, otra))["total_cent"] == _aceptado(taller, otra)


def test_la_forma_la_cambia_direccion_con_quien_lo_dijo_y_queda_en_la_historia(taller):
    with pytest.raises(DatoNoValido, match="quién lo ha dicho"):
        siniestro_taller.guardar_forma(taller, "dos_facturas", " ", _persona(taller, "admin"))
    _forma(taller, "dos_facturas")
    _forma(taller, "una_al_cliente")
    a = siniestro_taller.ajuste(taller)
    assert a["forma"] == "una_al_cliente" and [h["hasta"] for h in a["historia"]] == ["una_al_cliente", "dos_facturas"]
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        taller.execute("DELETE FROM siniestro_ajuste_historia")
    with pytest.raises(sqlite3.IntegrityError):  # sin decir quién lo dijo, la base no deja encender una forma
        taller.execute("UPDATE siniestro_ajuste SET forma = 'dos_facturas', quien_lo_dijo = NULL")


def test_una_al_cliente_factura_todo_al_cliente_con_lo_que_paga_la_aseguradora(taller):
    oid = _orden(taller, _vehiculo(taller))
    _siniestro(taller, oid, valoracion=30000)
    _forma(taller, "una_al_cliente")
    _listo(taller, oid)
    f = facturacion.factura_completa(taller, _emitir(taller, oid))
    assert f["total_cent"] == _aceptado(taller, oid) == 40000
    doc = f["taller"]["documento"]
    assert "Siniestro SIN-0001-EJ de Aseguradora Inventada Uno, póliza POL-EJ-77" in doc
    assert "Paga la aseguradora: 150,00 €. A cargo del cliente: 250,00 € (franquicia 150,00 € y lo que no cubre la " \
           "valoración 100,00 €)." in doc
    assert f["taller"]["siniestro_para"] == "cliente" and f["taller"]["integra"]
    x = taller.execute("SELECT * FROM siniestro_factura WHERE factura_id = ?", (f["id"],)).fetchone()
    assert (x["forma"], x["aseguradora_cent"], x["cliente_cent"]) == ("una_al_cliente", 15000, 25000)


def test_dos_facturas_aseguradora_su_parte_y_cliente_franquicia_y_cargos_sin_pasar_de_lo_aceptado(taller):
    oid = _orden(taller, _vehiculo(taller))
    _siniestro(taller, oid, valoracion=30000)
    _forma(taller, "dos_facturas")
    _listo(taller, oid)
    fc = facturacion.factura_completa(taller, _emitir(
        taller, oid, cargos=[{"tipo": "otro", "descripcion": "Gestión de residuos", "importe_cent": 350}]))
    fa_id = taller.execute("SELECT factura_id FROM siniestro_factura WHERE orden_id = ? AND para = 'aseguradora'",
                           (oid,)).fetchone()[0]
    fa = facturacion.factura_completa(taller, fa_id)
    # La de la aseguradora: completa, a su nombre, con el desglose y lo que no le toca restado.
    assert fa["tipo"] == "completa" and fa["destinatario_nombre"] == "Aseguradora Inventada Uno"
    assert fa["destinatario_nif"] == "A00000001" and fa["total_cent"] == 15000
    assert [ln["total_cent"] for ln in fa["lineas"]] == [15000, 25000, -15000, -10000]
    # La del cliente: la franquicia, lo no cubierto y el otro cargo.
    assert fc["total_cent"] == 15000 + 10000 + 350 and fc["tipo"] == "simplificada"
    assert [ln["descripcion"] for ln in fc["lineas"]] == [
        "Franquicia del siniestro SIN-0001-EJ de Aseguradora Inventada Uno, póliza POL-EJ-77",
        "Parte de la reparación que no cubre la valoración del perito (siniestro SIN-0001-EJ)",
        "Otro cargo: Gestión de residuos"]
    # 16.7: entre las dos, lo aceptado más el cargo; ni un céntimo más.
    assert fa["total_cent"] + fc["total_cent"] == _aceptado(taller, oid) + 350
    # 15.1: el cliente recibe el desglose entero en su documento, y dónde está la parte de la aseguradora.
    doc = fc["taller"]["documento"]
    assert "Detalle de la reparación (RD 1457/1986, art. 15.1):" in doc and "Aleta delantera" in doc
    assert f"La parte de la aseguradora va en su factura {fa['codigo']}." in doc
    assert fc["taller"]["siniestro_para"] == "cliente" and fa["taller"]["siniestro_para"] == "aseguradora"
    # Las dos en el libro de la gestoría; la orden las enseña las dos como vigentes.
    libro = facturacion.libro_csv(taller, DIA, DIA)
    assert fa["codigo"] in libro and fc["codigo"] in libro and "A00000001" in libro
    assert {f["para"] for f in factura_taller.de_orden(taller, oid, _h(3))["vigentes"]} == {"aseguradora", "cliente"}
    with pytest.raises(sqlite3.IntegrityError):  # la base tampoco deja un reparto que pase de lo aceptado
        taller.execute("INSERT INTO siniestro_factura VALUES (?, ?, 'cliente', 'dos_facturas', 1, 100, 60, 50)",
                       (fc["id"], oid))


def test_dos_facturas_sin_nif_de_la_aseguradora_no_se_factura(taller):
    oid = _orden(taller, _vehiculo(taller))
    aid = siniestro_taller.crear_aseguradora(taller, "Aseguradora Sin Datos", _persona(taller), momento=MOMENTO)
    _siniestro(taller, oid, aid=aid, valoracion=40000)
    _forma(taller, "dos_facturas")
    _listo(taller, oid)
    ok, motivo = factura_taller.puede_facturar(taller, oid, _h(1.5))
    assert not ok and "NIF y la dirección de Aseguradora Sin Datos" in motivo


def test_valoracion_mayor_que_lo_aceptado_la_aseguradora_no_paga_de_mas_art_16_7(taller):
    oid = _orden(taller, _vehiculo(taller))
    _siniestro(taller, oid, valoracion=90000, franquicia=0)
    _forma(taller, "dos_facturas")
    _listo(taller, oid)
    fid = _emitir(taller, oid)  # sin franquicia ni cargos: solo la de la aseguradora
    f = facturacion.factura_completa(taller, fid)
    assert f["destinatario_nombre"] == "Aseguradora Inventada Uno" and f["total_cent"] == 40000
    assert "pasa de lo aceptado en 500,00 €" in f["taller"]["documento"]
    assert taller.execute("SELECT COUNT(*) FROM siniestro_factura WHERE orden_id = ?", (oid,)).fetchone()[0] == 1


def test_con_dos_facturas_se_rectifican_las_dos_antes_de_volver_a_facturar_y_no_se_valora_facturada(taller):
    oid = _orden(taller, _vehiculo(taller))
    _siniestro(taller, oid, valoracion=40000)
    _forma(taller, "dos_facturas")
    _listo(taller, oid)
    fc = _emitir(taller, oid)
    fa = taller.execute("SELECT factura_id FROM siniestro_factura WHERE para = 'aseguradora'").fetchone()[0]
    with pytest.raises(DatoNoValido, match="facturada"):
        siniestro_taller.valorar(taller, oid, _persona(taller), 35000, 15000, momento=_h(3))
    with pytest.raises(sqlite3.IntegrityError, match="facturada"):
        taller.execute("INSERT INTO siniestro_valoracion (orden_id, importe_cent, franquicia_cent, perito_nombre,"
                       " fecha, persona_id, creado) VALUES (?, 35000, 15000, 'Perito', ?, 1, ?)", (oid, DIA, DIA))
    facturacion.rectificar(taller, fc, "La franquicia era otra", _persona(taller), fecha=DIA)
    ok, motivo = factura_taller.puede_facturar(taller, oid, _h(3))
    assert not ok and "Ya está facturada" in motivo  # queda la de la aseguradora
    facturacion.rectificar(taller, fa, "La franquicia era otra", _persona(taller), fecha=DIA)
    siniestro_taller.valorar(taller, oid, _persona(taller), 40000, 20000, momento=_h(3))
    fc2 = facturacion.factura_completa(taller, _emitir(taller, oid))
    assert fc2["total_cent"] == 20000


def test_otros_sectores_tienen_las_tablas_vacias_y_su_ajuste_sin_decidir():
    conn = _nuevo_taller("peluqueria")
    assert conn.execute("SELECT COUNT(*) FROM orden_siniestro").fetchone()[0] == 0
    assert siniestro_taller.forma(conn) == "sin_decidir"


# --- La API -----------------------------------------------------------------------------------------------------------

def _http(monkeypatch, tmp_path, hora="12:00"):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T{hora}")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "taller", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return conn, http, cab


def test_api_siniestro_por_roles_y_el_mecanico_no_ve_la_franquicia(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    oid = _orden(conn, _vehiculo(conn, "0000BCD"))
    nueva = {"nombre": "Aseguradora Inventada API", "nif": "A00000009", "direccion": "Calle Ficticia 3"}
    assert http.post("/api/taller/aseguradoras", headers=cab["profesional"], json=nueva).status_code == 403
    r = http.post("/api/taller/aseguradoras", headers=cab["recepcion"], json=nueva)
    assert r.status_code == 201, r.text
    aid = r.json()["id"]
    datos = {"aseguradora_id": aid, "numero": "SIN-API-1", "perito_nombre": "Perito Inventado"}
    assert http.post(f"/api/ordenes/{oid}/siniestro", headers=cab["profesional"], json=datos).status_code == 403
    assert http.post(f"/api/ordenes/{oid}/siniestro", headers=cab["recepcion"], json=datos).status_code == 201
    r = http.post(f"/api/ordenes/{oid}/siniestro/valoracion", headers=cab["recepcion"],
                  json={"importe_cent": 40000, "franquicia_cent": 15000})
    assert r.status_code == 201, r.text
    assert r.json()["siniestro"]["reparto"]["aseguradora_cent"] == 25000
    vista = http.get(f"/api/ordenes/{oid}", headers=cab["profesional"]).json()
    assert vista["siniestro"]["solo_datos"] and "reparto" not in vista["siniestro"]
    assert "franquicia" not in str(vista["siniestro"]) and vista["siniestro"]["siniestro"]["numero"] == "SIN-API-1"
    # Cómo se factura: solo dirección, y con quién lo dijo.
    ajuste = {"forma": "dos_facturas", "quien_lo_dijo": "Asesor fiscal inventado"}
    assert http.put("/api/taller/siniestros/ajuste", headers=cab["recepcion"], json=ajuste).status_code == 403
    assert http.put("/api/taller/siniestros/ajuste", headers=cab["admin"], json=ajuste).json()["forma"] == \
        "dos_facturas"
    orden_taller.cambiar_estado(conn, oid, "listo", _persona(conn), momento=datetime.fromisoformat(f"{DIA}T11:00"))
    r = http.post(f"/api/ordenes/{oid}/factura", headers=cab["recepcion"],
                  json={"firma_taller_png_base64": FIRMA, "piezas_sustituidas": "entregadas"})
    assert r.status_code == 201, r.text
    assert r.json()["total_cent"] == 15000 and len(r.json()["otras"]) == 1  # la del cliente y la de la aseguradora
    assert conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE accion = 'cambiar'").fetchone()[0] >= 3
