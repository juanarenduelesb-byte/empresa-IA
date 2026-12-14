"""T11 (14/12/2026): la factura del taller (TA12) y lo que el RD 1457/1986 pide que lleve (y lo que falta de TA9).

Artículos leídos del BOE el 13/12/2026 (texto consolidado, BOE-A-1986-18896, última modificación 20/06/2020; copia
literal en `servicios/oficios/taller/normativa.md`). Lo que se prueba con cada uno:
- art. 15.1: «factura escrita, firmada y sellada, debidamente desglosada y en la que se especifiquen cualquier tipo de
  cargos devengados, las operaciones realizadas, piezas o elementos utilizados y horas de trabajo empleadas, señalando
  para cada concepto su importe» → líneas de mano de obra con horas, piezas con cantidad y precio, otros cargos, cada
  una con su importe; subtotales; firma del taller; serie y numeración de la caja (N13).
- art. 9.5: piezas sustituidas presentadas y entregadas «salvo manifestación expresa» del cliente.
- art. 9.1: piezas reacondicionadas (a), usadas reconstruidas (b) y usadas o no específicas (c) solo «previa
  conformidad escrita del cliente»; en la c, tres casos, y por «cualquier otra razón» nunca en «frenado, suspensión y
  dirección».
- art. 16.6: la falta de aceptación de una avería oculta tiene que constar «en la factura, así como la necesidad de su
  reparación» (cierra TA9).
Taller, clientes y matrículas inventados.
"""

import base64
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import (
    caja,
    db,
    demo,
    factura_taller,
    facturacion,
    garantia_taller,
    mecanico_taller,
    ocultas_taller,
    orden_taller,
    perfiles,
    presupuesto_taller,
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
NORMATIVA = Path(__file__).resolve().parents[2] / "servicios" / "oficios" / "taller" / "normativa.md"


@pytest.fixture
def taller():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "taller", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    return conn


def _persona(conn, rol="recepcion", n=0):
    return conn.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchall()[n][0]


def _h(horas):
    return MOMENTO + timedelta(hours=horas)


def _vehiculo(conn, matricula="0000AEI", cliente=1):
    datos = {"matricula": matricula, "marca": "Marca Inventada", "modelo": "Modelo Ejemplo", "km": 98000}
    return vehiculos.crear(conn, cliente, datos, _persona(conn), momento=MOMENTO - timedelta(days=200))


def _orden(conn, vid, piezas=True, sin_horas=False, rechaza_una=False):
    """Orden con mano de obra (2 h) y, si se pide, dos piezas; el cliente lo acepta (o todo menos el termostato)."""
    momento = MOMENTO - timedelta(hours=2)
    p = _persona(conn)
    oid = recepcion.abrir(conn, vid, p, perfiles.cargar("taller"), 99000, combustible=2, motivo="Pierde agua",
                          momento=momento)
    ids = {"mano": presupuesto_taller.anadir_trabajo(conn, oid, p, descripcion="Cambiar la bomba de agua",
                                                     mano_obra_decimas=20, momento=momento + timedelta(minutes=5))}
    if sin_horas:
        ids["revision"] = presupuesto_taller.anadir_trabajo(conn, oid, p, descripcion="Revisar el circuito",
                                                            precio_unit_cent=3000,
                                                            momento=momento + timedelta(minutes=5))
    if piezas:
        ids["bomba"] = presupuesto_taller.anadir_trabajo(conn, oid, p, tipo="pieza", descripcion="Bomba de agua",
                                                         precio_unit_cent=3890, momento=momento + timedelta(minutes=6))
        ids["termo"] = presupuesto_taller.anadir_trabajo(conn, oid, p, tipo="pieza", descripcion="Termostato",
                                                         cantidad=2, precio_unit_cent=1250,
                                                         momento=momento + timedelta(minutes=7))
    pid = presupuesto_taller.presentar(conn, oid, p, FIRMA, entrega_dias_habiles=2, cliente_domicilio=DOMICILIO,
                                       momento=momento + timedelta(minutes=10))
    aceptados = [v for k, v in ids.items() if not (rechaza_una and k == "termo")]
    presupuesto_taller.aceptar(conn, pid, p, FIRMA_CLIENTE, "Cliente Inventado",
                               momento=momento + timedelta(minutes=20), trabajos=aceptados)
    return oid, ids


def _listo(conn, oid, horas=1):
    orden_taller.cambiar_estado(conn, oid, "listo", _persona(conn), momento=_h(horas))


def _emitir(conn, oid, piezas="entregadas", horas=2, **kw):
    return factura_taller.emitir(conn, oid, _persona(conn), FIRMA, piezas, momento=_h(horas), **kw)


def test_los_articulos_de_la_factura_estan_copiados_del_boe():
    texto = NORMATIVA.read_text(encoding="utf-8")
    for trozo in ("1. Todos los talleres están obligados a entregar al cliente factura escrita, firmada y\n"
                  "sellada, debidamente desglosada",
                  "empleadas, señalando para cada concepto su importe",
                  "5. El taller que efectúe la reparación está obligado a presentar al cliente, y a entregarle al\n"
                  "término de la misma, salvo manifestación expresa de éste",
                  "a) Previa conformidad escrita del cliente, los talleres podrán instalar elementos, equipos",
                  "elementos activos o conjuntos de los sistemas de frenado, suspensión y dirección del",
                  "BOE-A-1986-18896"):
        assert trozo in texto, trozo


# --- TA12: la factura desglosada (art. 15.1) -------------------------------------------------------------------------

def test_art_15_1_desglose_por_concepto_con_horas_y_subtotales_y_numeracion_de_la_caja(taller):
    oid, ids = _orden(taller, _vehiculo(taller), rechaza_una=True)
    _listo(taller, oid)
    fid = _emitir(taller, oid, cargos=[{"tipo": "otro", "descripcion": "Gestión de residuos", "importe_cent": 350}])
    f = facturacion.factura_completa(taller, fid)
    # Misma serie y numeración que la caja (N13): la primera simplificada del año.
    assert f["codigo"] == "T2027-00001" and f["tipo"] == "simplificada" and f["ticket_id"] is None
    assert [ln["descripcion"] for ln in f["lineas"]] == [
        "Mano de obra: Cambiar la bomba de agua · 2,0 h", "Pieza: Bomba de agua", "Otro cargo: Gestión de residuos"]
    precio_mano = taller.execute("SELECT precio_cent FROM orden_trabajo WHERE id = ?", (ids["mano"],)).fetchone()[0]
    assert [ln["total_cent"] for ln in f["lineas"]] == [precio_mano, 3890, 350]  # cada concepto con su importe
    assert f["total_cent"] == precio_mano + 3890 + 350  # el termostato no lo aceptó: no se factura (14.5 y 16.7)
    t = f["taller"]
    assert t["orden"].startswith("OR-") and t["matricula"] == "0000AEI" and t["km_entrada"] == 99000
    assert [(s["grupo"], s["total_cent"], s["horas_decimas"]) for s in t["subtotales"]] == [
        ("mano_obra", precio_mano, 20), ("pieza", 3890, None), ("cargo", 350, None)]
    assert t["integra"] and t["firma_taller"].startswith("data:image/png;base64,")
    assert "Firmada por el taller" in t["documento"] and "Sello del taller" in t["documento"]
    # La siguiente factura de la caja sigue la numeración, sin huecos.
    tid = caja.cobrar(taller, f"{DIA}T12:00", _persona(taller), [caja.Linea("producto", 1)],
                      [caja.Pago("efectivo", taller.execute("SELECT precio_cent FROM producto WHERE id = 1")
                                 .fetchone()[0])])
    assert facturacion.factura_completa(taller, facturacion.emitir(taller, tid, _persona(taller)))["codigo"] \
        == "T2027-00002"
    assert "T2027-00001" in facturacion.libro_csv(taller, DIA, DIA)  # va al libro de la gestoría


def test_solo_con_el_coche_listo_una_vez_y_se_rectifica_para_cambiarla(taller):
    oid, _ = _orden(taller, _vehiculo(taller))
    ok, porque = factura_taller.puede_facturar(taller, oid, _h(1))
    assert not ok and "listo o entregado" in porque
    with pytest.raises(DatoNoValido, match="listo o entregado"):
        _emitir(taller, oid, horas=1)
    _listo(taller, oid)
    fid = _emitir(taller, oid)
    with pytest.raises(DatoNoValido, match="Ya está facturada"):
        _emitir(taller, oid, horas=3)
    rid = facturacion.rectificar(taller, fid, "Datos del cliente equivocados", _persona(taller), fecha=DIA)
    assert facturacion.factura_completa(taller, rid)["taller"]["es_rectificativa"]
    otra = _emitir(taller, oid, horas=3, tipo="completa",
                   destinatario=facturacion.Destinatario("Empresa Inventada SL", "B11111111", DOMICILIO))
    d = factura_taller.de_orden(taller, oid, _h(4))
    assert d["vigente"]["id"] == otra and [x["rectificada_por"] is not None for x in d["facturas"]] == [True, False]
    assert d["borrador"] is None
    # Emitida, no cambia ni se borra (la base).
    for sql in ("UPDATE orden_factura SET piezas_sustituidas = 'no_hay'", "DELETE FROM orden_factura"):
        with pytest.raises(sqlite3.IntegrityError):
            taller.execute(sql)


def test_art_15_1_firmada_y_sin_horas_no_se_factura(taller):
    oid, ids = _orden(taller, _vehiculo(taller), piezas=False, sin_horas=True)
    _listo(taller, oid)
    ok, porque = factura_taller.puede_facturar(taller, oid, _h(2))
    assert not ok and "Faltan las horas de «Revisar el circuito»" in porque and "15.1" in porque
    with pytest.raises(DatoNoValido, match="15.1"):
        _emitir(taller, oid, piezas="no_hay")
    # Con el reloj del mecánico (T7) ya tiene horas: las suyas.
    orden_taller.cambiar_estado(taller, oid, "en_taller", _persona(taller), "Falta apuntar el tiempo",
                                momento=_h(2))
    mec = _persona(taller, "profesional")
    mecanico_taller.empezar(taller, ids["revision"], mec, momento=_h(2.1))
    mecanico_taller.terminar(taller, ids["revision"], mec, momento=_h(2.1) + timedelta(minutes=45))
    _listo(taller, oid, 3)
    with pytest.raises(DatoNoValido, match="firma"):
        factura_taller.emitir(taller, oid, _persona(taller), "", "no_hay", momento=_h(4))
    f = facturacion.factura_completa(taller, _emitir(taller, oid, piezas="no_hay", horas=4))
    assert "Mano de obra: Revisar el circuito · 0,8 h (horas del reloj del mecánico)" in \
        [ln["descripcion"] for ln in f["lineas"]]
    assert f["taller"]["piezas_sustituidas"] == "No se ha sustituido ninguna pieza."


# --- Piezas sustituidas (art. 9.5) ------------------------------------------------------------------------------------

def test_art_9_5_con_piezas_se_dice_si_se_entregan_o_quien_dice_que_no_las_quiere(taller):
    oid, _ = _orden(taller, _vehiculo(taller))
    _listo(taller, oid)
    with pytest.raises(DatoNoValido, match="9.5"):
        _emitir(taller, oid, piezas="no_hay")
    with pytest.raises(DatoNoValido, match="9.5"):
        _emitir(taller, oid, piezas="no_las_quiere")
    fid = _emitir(taller, oid, piezas="no_las_quiere", piezas_quien="Cliente Inventado")
    t = facturacion.factura_completa(taller, fid)["taller"]
    assert t["piezas"] == "no_las_quiere"
    assert "no las quiere: lo dice Cliente Inventado (manifestación expresa, RD 1457/1986, art. 9.5)" \
        in t["piezas_sustituidas"]
    assert t["piezas_sustituidas"] in t["documento"]
    with pytest.raises(sqlite3.IntegrityError):  # sin quién lo dijo, la base tampoco lo deja
        taller.execute("INSERT INTO orden_factura (factura_id, orden_id, piezas_sustituidas, notas, documento,"
                       " documento_sha256, firma_taller_png, firma_taller_sha256, persona_id, creado) VALUES"
                       " (?, ?, 'no_las_quiere', '{}', 'x', ?, x'00', ?, 1, 'x')", (fid, oid, "0" * 64, "0" * 64))


# --- Lo no aceptado de las averías ocultas, en la factura (art. 16.6, TA9) -----------------------------------------

def test_art_16_6_la_averia_oculta_no_aceptada_consta_en_la_factura_y_la_aceptada_es_una_linea(taller):
    oid, _ = _orden(taller, _vehiculo(taller), piezas=False)
    p = _persona(taller)
    no = ocultas_taller.detectar(taller, oid, p, "Manguito agrietado", 4500, momento=_h(0.5))
    si = ocultas_taller.detectar(taller, oid, p, "Abrazadera rota", 800, tipo="pieza", momento=_h(0.5))
    for x in (no, si):
        ocultas_taller.avisar(taller, x, p, "telefono", momento=_h(0.6))
    ocultas_taller.responder(taller, no, p, False, "Cliente Inventado", "telefono", momento=_h(0.7))
    ocultas_taller.responder(taller, si, p, True, "Cliente Inventado", "telefono", momento=_h(0.7))
    _listo(taller, oid)
    f = facturacion.factura_completa(taller, _emitir(taller, oid))
    texto = ocultas_taller.para_factura(taller, oid)[0]["texto"]
    assert "El taller indica que necesita reparación (art. 16.6)" in texto
    assert f["taller"]["ocultas_no_aceptadas"] == [texto] and texto in f["taller"]["documento"]
    assert "Pieza: Avería oculta: Abrazadera rota (avería oculta aceptada por el cliente, art. 14.6)" in \
        [ln["descripcion"] for ln in f["lineas"]]
    assert "Manguito agrietado" not in " ".join(ln["descripcion"] for ln in f["lineas"])  # no se cobra


# --- Piezas que no son nuevas (art. 9.1) ------------------------------------------------------------------------------

def test_art_9_1_conformidad_escrita_con_sus_condiciones(taller):
    oid, ids = _orden(taller, _vehiculo(taller))
    p = _persona(taller)

    def apunta(trabajo, procedencia, **kw):
        datos = {"origen": "Desguace Inventado", "firmante_nombre": "Cliente Inventado",
                 "firma_base64": FIRMA_CLIENTE, "momento": _h(0.5)}
        datos.update(kw)
        factura_taller.apuntar_procedencia(taller, trabajo, p, procedencia, **datos)

    with pytest.raises(DatoNoValido, match="9.1.c"):  # usada: uno de los tres casos
        apunta(ids["bomba"], "usada")
    with pytest.raises(DatoNoValido, match="frenado, suspensión"):  # «otra razón» nunca en frenos
        apunta(ids["bomba"], "usada", motivo="otra", afecta_seguridad=True)
    with pytest.raises(DatoNoValido, match="9.1.a"):  # reacondicionada: con su garantía
        apunta(ids["termo"], "reacondicionada")
    with pytest.raises(DatoNoValido, match="mano de obra"):
        apunta(ids["mano"], "usada", motivo="urgencia")
    apunta(ids["bomba"], "usada", motivo="urgencia", afecta_seguridad=False)
    apunta(ids["termo"], "reacondicionada", origen="Fabricante Inventado", garantia="12 meses del fabricante")
    with pytest.raises(DatoNoValido, match="no cambia"):
        apunta(ids["bomba"], "usada", motivo="descatalogada")
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("UPDATE pieza_procedencia SET origen = 'Otro'")
    with pytest.raises(sqlite3.IntegrityError):  # la base tampoco deja «otra razón» en frenado
        taller.execute("INSERT INTO pieza_procedencia (trabajo_id, procedencia, motivo, afecta_seguridad, origen,"
                       " firmante_nombre, documento, documento_sha256, firma_png, firma_sha256, persona_id, creado)"
                       " VALUES (?, 'usada', 'otra', 1, 'Origen', 'Cliente', 'x', ?, x'00', ?, ?, 'x')",
                       (ids["mano"], "0" * 64, "0" * 64, p))
    doc = factura_taller.documento_procedencia(taller, ids["bomba"])
    assert doc["integro"] and "se responsabiliza por escrito" in doc["documento"] and "9.1.c" in doc["documento"]
    assert "urgencia justificada" in doc["documento"]
    _listo(taller, oid)
    f = facturacion.factura_completa(taller, _emitir(taller, oid))
    lineas = [ln["descripcion"] for ln in f["lineas"]]
    assert "Pieza: Bomba de agua (usada, con conformidad escrita, art. 9.1.c)" in lineas
    assert any("9.1.a" in x for x in lineas)
    assert len(f["taller"]["procedencias"]) == 2 and "12 meses del fabricante" in f["taller"]["procedencias"][1]
    # Facturada, ya no se apunta (tenía que ir antes); y tampoco tras la entrega (la base).
    with pytest.raises(DatoNoValido, match="facturada"):
        factura_taller.apuntar_procedencia(taller, ids["bomba"], p, "usada", "X", "Cliente", FIRMA_CLIENTE,
                                           motivo="urgencia")


def test_la_garantia_va_a_cero_y_la_estancia_solo_la_propuesta(taller):
    vid = _vehiculo(taller)
    o1, _ = _orden(taller, vid, piezas=False)
    _listo(taller, o1)
    orden_taller.entregar(taller, o1, _persona(taller), "Cliente Inventado", FIRMA_CLIENTE, momento=_h(1.5))
    p = _persona(taller)
    o2 = recepcion.abrir(taller, vid, p, perfiles.cargar("taller"), 99500, combustible=2, motivo="Vuelve a perder",
                         momento=_h(24))
    garantia_taller.anadir_en_garantia(taller, o2, o1, p, "Apretar la bomba", "Pierde agua otra vez",
                                       mano_obra_decimas=5, momento=_h(24.1))
    presupuesto_taller.renunciar(taller, o2, p, "Reparar en garantía la fuga", "Cliente Inventado", FIRMA_CLIENTE,
                                 momento=_h(24.2))
    presupuesto_taller.emitir_resguardo(taller, o2, p, "reparacion", "2027-01-13", FIRMA, cliente_domicilio=DOMICILIO,
                                        momento=_h(24.3))
    _listo(taller, o2, 25)
    with pytest.raises(DatoNoValido, match="estancia"):
        factura_taller.emitir(taller, o2, p, FIRMA, "no_hay", cargos=[{"tipo": "estancia"}], momento=_h(26))
    with pytest.raises(DatoNoValido, match="concepto"):
        factura_taller.emitir(taller, o2, p, FIRMA, "no_hay", cargos=[{"tipo": "otro", "importe_cent": 100}],
                              momento=_h(26))
    garantia_taller.guardar_ajustes(taller, estancia_precio_dia_cent=1000)
    garantia_taller.avisar(taller, o2, "recoger", p, "telefono", momento=_h(26))
    dia = MOMENTO + timedelta(days=8)  # el aviso el lunes 11; libre hasta el jueves 14; el martes 19 van 5 días
    e = garantia_taller.estancia(taller, o2, dia.date())
    assert e["propuesta_cent"] == e["dias"] * 1000 > 0
    with pytest.raises(DatoNoValido, match="no se cambia a mano"):
        factura_taller.emitir(taller, o2, p, FIRMA, "no_hay", cargos=[{"tipo": "estancia", "importe_cent": 99}],
                              momento=dia)
    f = facturacion.factura_completa(taller, factura_taller.emitir(taller, o2, p, FIRMA, "no_hay",
                                                                   cargos=[{"tipo": "estancia"}], momento=dia))
    assert f["lineas"][0]["descripcion"].endswith(f"(en garantía de {orden_taller._orden(taller, o1)['numero']},"
                                                  " art. 16.4)")
    assert f["lineas"][0]["total_cent"] == 0
    assert f["lineas"][1]["descripcion"].startswith(f"Otro cargo: Estancia: {e['dias']} días")
    assert "15.2" in f["lineas"][1]["descripcion"] and f["total_cent"] == e["propuesta_cent"]


def test_devuelto_sin_reparar_no_se_factura(taller):
    oid = recepcion.abrir(taller, _vehiculo(taller), _persona(taller), perfiles.cargar("taller"), 99000,
                          combustible=2, motivo="Ruido", momento=_h(-2))
    presupuesto_taller.anadir_trabajo(taller, oid, _persona(taller), descripcion="Mirar el ruido",
                                      mano_obra_decimas=10, momento=_h(-1.9))
    pid = presupuesto_taller.presentar(taller, oid, _persona(taller), FIRMA, entrega_dias_habiles=2,
                                       cliente_domicilio=DOMICILIO, momento=_h(-1.8))
    presupuesto_taller.rechazar(taller, pid, _persona(taller), "No lo quiere", momento=_h(-1.7))
    presupuesto_taller.emitir_resguardo(taller, oid, _persona(taller), "presupuesto", DIA, FIRMA,
                                        cliente_domicilio=DOMICILIO, momento=_h(-1.6))
    orden_taller.entregar(taller, oid, _persona(taller), "Cliente Inventado", FIRMA_CLIENTE, momento=_h(-1))
    assert factura_taller.puede_facturar(taller, oid, _h(0)) == (False, "Se devolvió sin reparar: no hay trabajos que "
                                                                       "facturar.")


def test_las_facturas_de_otros_sectores_no_cambian():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "peluqueria", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    precio = conn.execute("SELECT precio_cent FROM producto WHERE id = 1").fetchone()[0]
    tid = caja.cobrar(conn, f"{DIA}T12:00", _persona(conn), [caja.Linea("producto", 1)],
                      [caja.Pago("efectivo", precio)])
    f = facturacion.factura_completa(conn, facturacion.emitir(conn, tid, _persona(conn)))
    assert f["taller"] is None and f["lineas"][0]["descripcion"] == conn.execute(
        "SELECT nombre FROM producto WHERE id = 1").fetchone()[0]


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


def test_api_factura_y_procedencia(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    oid, ids = _orden(conn, _vehiculo(conn))
    url = f"/api/ordenes/{oid}/trabajos/{ids['bomba']}/procedencia"
    datos = {"procedencia": "usada", "motivo": "descatalogada", "origen": "Desguace Inventado",
             "firmante_nombre": "Cliente Inventado", "firma_png_base64": FIRMA_CLIENTE}
    assert http.post(url, headers=cab["profesional"], json=datos).status_code == 403
    r = http.post(url, headers=cab["recepcion"], json=datos)
    assert r.status_code == 201, r.text
    assert r.json()["procedencias"][str(ids["bomba"])]["articulo"] == "9.1.c"
    otra, _ = _orden(conn, _vehiculo(conn, "0000AOU", 2))
    assert http.post(f"/api/ordenes/{otra}/trabajos/{ids['termo']}/procedencia", headers=cab["recepcion"],
                     json=datos).status_code == 404
    doc = http.get(f"{url}/documento", headers=cab["recepcion"]).json()
    assert doc["integro"] and doc["tipo"] == "procedencia"
    _listo(conn, oid)
    b = http.get(f"/api/ordenes/{oid}/factura", headers=cab["profesional"]).json()["borrador"]
    assert b["puede"] and b["hay_piezas"] and [s["grupo"] for s in b["subtotales"]] == ["mano_obra", "pieza"]
    cuerpo = {"firma_taller_png_base64": FIRMA, "piezas_sustituidas": "entregadas"}
    assert http.post(f"/api/ordenes/{oid}/factura", headers=cab["profesional"], json=cuerpo).status_code == 403
    r = http.post(f"/api/ordenes/{oid}/factura", headers=cab["recepcion"],
                  json={**cuerpo, "piezas_sustituidas": "no_hay"})
    assert r.status_code == 400 and "9.5" in r.text
    r = http.post(f"/api/ordenes/{oid}/factura", headers=cab["recepcion"], json=cuerpo)
    assert r.status_code == 201, r.text
    f = r.json()
    assert f["taller"]["orden"].startswith("OR-") and f["taller"]["integra"]
    assert http.get(f"/api/facturas/{f['id']}", headers=cab["admin"]).json()["taller"]["piezas"] == "entregadas"
    v = http.get(f"/api/ordenes/{oid}", headers=cab["recepcion"]).json()
    assert v["factura"]["vigente"]["codigo"] == f["codigo"] and v["factura"]["borrador"] is None
    assert http.post(f"/api/ordenes/{oid}/factura", headers=cab["recepcion"], json=cuerpo).status_code == 400
    # Quien emite y quien apunta la conformidad dejan rastro en los accesos al cliente.
    assert conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE accion = 'cambiar'").fetchone()[0] >= 2
