"""R5 (15/12/2026): coste real de cada obra frente a lo presupuestado, con aviso de desvío (RE4), y avisos de cobro de
las certificaciones preparados, sin que salga nada (RE5).

Se comprueba lo presupuestado por partes con el descompuesto de lo aceptado; el coste de las horas de los partes con
el coste por hora del día del parte (de la persona o el general; uno nuevo no cambia lo ya hecho; sin coste por hora,
se dice); el material de los pedidos con su factura (sin factura, se dice); los gastos de subcontratas, maquinaria y
otros (no cambian ni se borran: se anulan); los tres avisos de desvío (se ha pasado, una parte se ha pasado y va por
delante del avance, con el margen que pone el dueño); el aviso `obra_sin_cobrar` (a los días que diga la empresa y
otra vez cada tantos, nunca por correo solo); la migración 0053; la API con sus permisos (el jefe de obra no ve costes;
el coste por hora lo pone el dueño) y la demo. No hay norma leída que regule el coste ni los avisos de cobro: lo que se
decide está dicho en `coste_obra.py` y `avisos.py`. Empresa, clientes, obras, operarios y proveedores inventados.
"""

import base64
import sqlite3
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import avisos, banco_precios, caja, db, demo, facturacion, obras, recambios_taller
from centros import certificacion_obra as co
from centros import coste_obra as ct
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


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "reformas", hoy=HOY)
    facturacion.datos_emisor(c, "B00000000", "Calle Inventada 12 · 28000 Ciudad Demo")
    c.execute("UPDATE cliente SET fiscal_nif = 'NIF-INVENTADO-1', fiscal_direccion = 'Calle Inventada 3 · 28000 Ciudad"
              " Demo' WHERE id = 1")
    return c


def _rol(c, rol):
    return c.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()[0]


def _partida(c, codigo, capitulo, mo, mat, unidad="m2", sub=0):
    ya = c.execute("SELECT id FROM partida WHERE codigo = ?", (codigo,)).fetchone()
    if ya:
        return ya[0]
    return banco_precios.crear(c, {"codigo": codigo, "capitulo": capitulo, "descripcion": f"Partida {codigo}",
                                   "unidad": unidad, "mano_obra_cent": mo, "material_cent": mat,
                                   "maquinaria_cent": 0, "subcontrata_cent": sub}, momento=MOMENTO)


def _obra(c, sin_descompuesto=False):
    """Baño inventado: 4,4 m² de alicatado (22 + 18 €) y 2 sanitarios desmontados (25 €), aceptado el 03/01/2027 y
    empezado el 04/01/2027. Presupuestado: 226 € (146,80 de mano de obra y 79,20 de material)."""
    of = _rol(c, "recepcion")
    oid = obras.crear(c, 1, {"nombre": "Reforma de baño", "direccion": "Calle Inventada 3", "codigo_postal": "28000",
                             "municipio": "Ciudad Demo", "tipo": "vivienda_particular", "vivienda_terminada": "1998"},
                      of, hoy=date(2027, 1, 2), momento=datetime(2027, 1, 2, 9))
    po.anadir_linea(c, oid, partida_id=_partida(c, "ALI-001", "Alicatados", 2200, 1800), cantidad_mil=4400,
                    momento=MOMENTO)
    po.anadir_linea(c, oid, partida_id=_partida(c, "DEM-003", "Demoliciones", 2500, 0, "ud"), cantidad_mil=2000,
                    momento=MOMENTO)
    if sin_descompuesto:
        po.anadir_linea(c, oid, capitulo_id=po.nuevo_capitulo(c, oid, "Varios"), descripcion="Limpieza final",
                        unidad="ud", precio_cent=5000, cantidad_mil=1000, momento=MOMENTO)
    propuesto = po.ver(c, oid, date(2027, 1, 2))["iva"]["propuesto_bp"]
    pid = po.presentar(c, oid, of, propuesto, momento=datetime(2027, 1, 2, 10))
    po.aceptar(c, pid, of, FIRMA, "Cliente Inventado Uno", momento=datetime(2027, 1, 3, 10))
    obras.cambiar_estado(c, oid, "en_obra", of, fecha="2027-01-04", hoy=date(2027, 1, 4),
                         momento=datetime(2027, 1, 4, 8))
    return oid


def _ids(c, oid):
    return {x["codigo"]: x["id"] for x in pa.lineas_aceptadas(c, oid)}


def _parte(c, oid, dia, horas):
    """Parte cerrado sin firma del día `dia` con sus horas: (persona_id o None, operario o None, décimas)."""
    jefe = _rol(c, "profesional")
    d = date.fromisoformat(dia)
    pid = pa.crear(c, oid, jefe, "Trabajo del día", dia, hoy=d, momento=datetime.combine(d, datetime.min.time()))
    for persona, operario, dec in horas:
        pa.anadir_horas(c, pid, dec, persona_id=persona, operario=operario)
    pa.cerrar(c, pid, jefe, sin_firma_motivo="El cliente no estaba", momento=datetime.combine(d, datetime.min.time()))
    return pid


def _partes(r):
    return {p["clave"]: (p["presupuestado_cent"], p["real_cent"]) for p in r["partes"]}


# --- Lo presupuestado ----------------------------------------------------------------------------------------------

def test_lo_presupuestado_se_reparte_con_el_descompuesto(conn):
    oid = _obra(conn)
    r = ct.calcular(conn, oid)
    assert r["presupuestado_cent"] == 22600 and r["real_cent"] == 0 and r["margen_cent"] == 22600
    assert _partes(r) == {"mano_obra": (14680, 0), "material": (7920, 0), "maquinaria": (0, 0),
                          "subcontrata": (0, 0)}
    assert r["avisos"] == [] and r["incompleto"] == [] and r["desglose_completo"]


def test_una_partida_sin_descompuesto_no_deja_comparar_las_partes(conn):
    oid = _obra(conn, sin_descompuesto=True)
    ct.apuntar_gasto(conn, oid, _rol(conn, "recepcion"), "subcontrata", "Fontanería", "F-1", DIA, 3000,
                     proveedor_nombre="Fontanería Inventada SL", momento=MOMENTO)
    r = ct.calcular(conn, oid)
    assert r["presupuestado_cent"] == 27600 and not r["desglose_completo"]
    assert all(p["presupuestado_cent"] is None for p in r["partes"])
    assert not [a for a in r["avisos"] if a["tipo"] == "parte"]
    assert any("sin descompuesto" in x for x in r["incompleto"])


# --- Coste real: horas, material y gastos --------------------------------------------------------------------------

def test_las_horas_cuestan_lo_que_valia_la_hora_el_dia_del_parte(conn):
    oid = _obra(conn)
    dueno, jefe = _rol(conn, "admin"), _rol(conn, "profesional")
    ct.apuntar_coste_hora(conn, 1000, "2027-01-01", dueno, momento=MOMENTO)
    ct.apuntar_coste_hora(conn, 1500, "2027-01-08", dueno, persona_id=jefe, momento=MOMENTO)
    _parte(conn, oid, "2027-01-05", [(jefe, None, 40), (None, "Operario Inventado Uno", 20)])  # 40 + 20 €
    segundo = _parte(conn, oid, "2027-01-09", [(jefe, None, 20)])  # 2 h del jefe a 15 €: 30 €
    assert _partes(ct.calcular(conn, oid))["mano_obra"] == (14680, 9000)
    # Un coste por hora nuevo vale desde su día: lo ya hecho no cambia.
    ct.apuntar_coste_hora(conn, 9999, "2027-01-10", dueno, momento=MOMENTO)
    r = ct.calcular(conn, oid)
    assert _partes(r)["mano_obra"] == (14680, 9000) and r["horas_dec"] == 80
    # Un parte anulado no cuenta.
    pa.anular(conn, segundo, _rol(conn, "recepcion"), "Repetido", momento=MOMENTO)
    assert _partes(ct.calcular(conn, oid))["mano_obra"] == (14680, 6000)


def test_horas_sin_coste_por_hora_se_dicen(conn):
    oid = _obra(conn)
    _parte(conn, oid, "2027-01-05", [(None, "Operario Inventado Uno", 35)])
    r = ct.calcular(conn, oid)
    assert _partes(r)["mano_obra"][1] == 0 and r["horas_dec"] == 35
    assert any("3,5 h sin coste" in x for x in r["incompleto"])


def test_coste_por_hora_no_cambia_ni_se_repite_el_dia(conn):
    dueno = _rol(conn, "admin")
    hid = ct.apuntar_coste_hora(conn, 2000, "2027-01-01", dueno, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="Ya hay un coste"):
        ct.apuntar_coste_hora(conn, 2100, "2027-01-01", dueno, momento=MOMENTO)
    with pytest.raises(DatoNoValido):
        ct.apuntar_coste_hora(conn, 0, "2027-01-02", dueno, momento=MOMENTO)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE obra_coste_hora SET coste_hora_cent = 1 WHERE id = ?", (hid,))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM obra_coste_hora WHERE id = ?", (hid,))


def test_material_de_los_pedidos_con_su_factura(conn):
    oid = _obra(conn)
    of, jefe = _rol(conn, "recepcion"), _rol(conn, "profesional")
    prov = recambios_taller.crear_proveedor(conn, "Cerámicas Inventadas SL", of, momento=MOMENTO)
    uno = pe.pedir(conn, oid, prov, jefe, [{"descripcion": "Azulejo", "unidad": "m²", "cantidad_mil": 5000}],
                   momento=MOMENTO)
    pe.recibir(conn, uno, jefe, "ALB-1", momento=MOMENTO)
    dos = pe.pedir(conn, oid, prov, jefe, [{"descripcion": "Cemento cola", "unidad": "saco", "cantidad_mil": 2000}],
                   momento=MOMENTO)
    pe.recibir(conn, dos, jefe, "ALB-2", momento=MOMENTO)
    pe.pedir(conn, oid, prov, jefe, [{"descripcion": "Rejuntado", "unidad": "kg", "cantidad_mil": 1000}],
             momento=MOMENTO)  # sin llegar: no cuenta
    r = ct.calcular(conn, oid)
    assert _partes(r)["material"] == (7920, 0)
    assert any("2 pedido(s) recibidos sin la factura" in x for x in r["incompleto"])
    pe.apuntar_factura(conn, uno, of, "FP-1", DIA, {1: 1250}, momento=MOMENTO)
    r = ct.calcular(conn, oid)
    assert _partes(r)["material"] == (7920, 6250)
    assert any("1 pedido(s)" in x for x in r["incompleto"])


def test_gastos_de_subcontrata_maquinaria_y_otros(conn):
    oid = _obra(conn)
    of = _rol(conn, "recepcion")
    prov = recambios_taller.crear_proveedor(conn, "Alquileres Inventados SL", of, momento=MOMENTO)
    ct.apuntar_gasto(conn, oid, of, "subcontrata", "Fontanería", "F-1", DIA, 3000,
                     proveedor_nombre="Fontanería Inventada SL", linea_id=_ids(conn, oid)["DEM-003"],
                     momento=MOMENTO)
    ct.apuntar_gasto(conn, oid, of, "maquinaria", "Contenedor", "A-7", DIA, 1200, proveedor_id=prov, momento=MOMENTO)
    otro = ct.apuntar_gasto(conn, oid, of, "otro", "Aparcamiento", "T-1", DIA, 500,
                            proveedor_nombre="Aparcamiento Inventado", momento=MOMENTO)
    r = ct.calcular(conn, oid)
    assert _partes(r)["subcontrata"] == (0, 3000) and _partes(r)["maquinaria"] == (0, 1200)
    assert r["otros_cent"] == 500 and r["real_cent"] == 4700 and r["margen_cent"] == 17900
    assert ct.gastos(conn, oid)[-1]["proveedor_nombre"] == "Fontanería Inventada SL"
    assert {g["proveedor_nombre"] for g in ct.gastos(conn, oid)} >= {"Alquileres Inventados SL"}
    # Anulado, no cuenta; y no cambia ni se borra.
    ct.anular_gasto(conn, otro, of, "Era de otra obra", momento=MOMENTO)
    assert ct.calcular(conn, oid)["otros_cent"] == 0
    with pytest.raises(DatoNoValido, match="ya está anulado"):
        ct.anular_gasto(conn, otro, of, "Otra vez", momento=MOMENTO)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE obra_gasto SET importe_cent = 1 WHERE id = ?", (otro,))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM obra_gasto WHERE id = ?", (otro,))


def test_gasto_que_no_vale(conn):
    oid = _obra(conn)
    of = _rol(conn, "recepcion")
    datos = {"proveedor_nombre": "Fontanería Inventada SL", "momento": MOMENTO}
    ct.apuntar_gasto(conn, oid, of, "subcontrata", "Fontanería", "F-1", DIA, 3000, **datos)
    with pytest.raises(DatoNoValido, match="ya está apuntada"):
        ct.apuntar_gasto(conn, oid, of, "subcontrata", "Fontanería", "F-1", DIA, 3000, **datos)
    with pytest.raises(DatoNoValido, match="futura"):
        ct.apuntar_gasto(conn, oid, of, "subcontrata", "Fontanería", "F-2", "2027-01-12", 3000, **datos)
    with pytest.raises(DatoNoValido, match="Tipo de gasto"):
        ct.apuntar_gasto(conn, oid, of, "comida", "Comida", "F-3", DIA, 3000, **datos)
    with pytest.raises(DatoNoValido):
        ct.apuntar_gasto(conn, oid, of, "otro", "Algo", "F-4", DIA, 0, **datos)
    with pytest.raises(DatoNoValido, match="a quién se paga"):
        ct.apuntar_gasto(conn, oid, of, "otro", "Algo", "F-5", DIA, 100, momento=MOMENTO)
    # Una obra en presupuesto todavía no tiene gastos.
    nueva = obras.crear(conn, 1, {"nombre": "Cocina", "direccion": "Calle Inventada 9", "codigo_postal": "28000",
                                  "municipio": "Ciudad Demo", "tipo": "local"}, of, hoy=HOY, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="cuando el cliente la acepta"):
        ct.apuntar_gasto(conn, nueva, of, "otro", "Algo", "F-6", DIA, 100, **datos)


# --- Avisos de desvío ----------------------------------------------------------------------------------------------

def test_aviso_cuando_el_coste_pasa_de_lo_presupuestado(conn):
    oid = _obra(conn)
    of = _rol(conn, "recepcion")
    ct.apuntar_gasto(conn, oid, of, "material", "Azulejo de más", "M-1", DIA, 23000,
                     proveedor_nombre="Cerámicas Inventadas SL", momento=MOMENTO)
    r = ct.calcular(conn, oid)
    tipos = [a["tipo"] for a in r["avisos"]]
    assert "pasado" in tipos and "parte" in tipos and r["margen_cent"] == -400
    assert ct.con_desvio(conn)[0]["obra_id"] == oid


def test_aviso_de_una_parte_que_no_estaba_presupuestada(conn):
    oid = _obra(conn)
    ct.apuntar_gasto(conn, oid, _rol(conn, "recepcion"), "subcontrata", "Fontanería", "F-1", DIA, 3000,
                     proveedor_nombre="Fontanería Inventada SL", momento=MOMENTO)
    avisos_ = ct.calcular(conn, oid)["avisos"]
    assert [a["parte"] for a in avisos_ if a["tipo"] == "parte"] == ["subcontrata"]
    assert "no estaba en el presupuesto" in avisos_[0]["texto"]


def test_aviso_cuando_el_coste_va_por_delante_del_avance(conn):
    oid = _obra(conn)
    of, dueno, jefe = _rol(conn, "recepcion"), _rol(conn, "admin"), _rol(conn, "profesional")
    ct.apuntar_coste_hora(conn, 1000, "2027-01-01", dueno, momento=MOMENTO)
    _parte(conn, oid, "2027-01-05", [(jefe, None, 120)])  # 120 € de mano de obra (146,80 presupuestados)
    ct.apuntar_gasto(conn, oid, of, "material", "Azulejo", "M-1", DIA, 7920,
                     proveedor_nombre="Cerámicas Inventadas SL", momento=MOMENTO)  # justo lo presupuestado
    # Sin certificar, el avance es 0: el 88 % gastado va muy por delante.
    assert [a["tipo"] for a in ct.calcular(conn, oid)["avisos"]] == ["avance"]
    # Certificado el alicatado entero (176 € de 226: el 77 %), el coste (88 %) va 10,3 puntos por delante.
    co.emitir(conn, oid, of, 2100, DIA, {_ids(conn, oid)["ALI-001"]: 4400}, momento=MOMENTO)
    r = ct.calcular(conn, oid)
    assert r["avance_bp"] == 7787 and r["gastado_bp"] == 8814
    assert [a["tipo"] for a in r["avisos"]] == ["avance"] and "más de 10 puntos" in r["avisos"][0]["texto"]
    # Con el margen en 15 puntos, ya no avisa.
    ct.cambiar_desvio_puntos(conn, 15)
    assert ct.calcular(conn, oid)["avisos"] == [] and ct.con_desvio(conn) == []
    with pytest.raises(DatoNoValido):
        ct.cambiar_desvio_puntos(conn, 0)
    # Terminada, el avance es el 100 %.
    ct.cambiar_desvio_puntos(conn, None)
    obras.cambiar_estado(conn, oid, "terminada", of, fecha=DIA, hoy=HOY, momento=MOMENTO)
    assert ct.calcular(conn, oid)["avance_bp"] == 10000 and ct.calcular(conn, oid)["avisos"] == []


# --- Avisos de cobro (RE5) -----------------------------------------------------------------------------------------

def test_aviso_de_certificacion_sin_cobrar_a_los_dias_y_cada_tantos(conn):
    oid = _obra(conn)
    of = _rol(conn, "recepcion")
    cid = co.emitir(conn, oid, of, 2100, "2027-01-08", {_ids(conn, oid)["ALI-001"]: 4400},
                    momento=datetime(2027, 1, 8, 18))
    avisos.cambiar_config(conn, "obra_sin_cobrar", activo=True)

    def de_obra(dia):
        avisos.generar(conn, date.fromisoformat(dia))
        return [a for a in avisos.del_dia(conn, dia) if a["tipo"] == "obra_sin_cobrar"]

    assert de_obra("2027-01-22") == []  # 14 días: todavía no
    hoy = de_obra("2027-01-23")  # 15 días
    assert len(hoy) == 1 and hoy[0]["estado"] == "preparado" and hoy[0]["factura_id"]
    total = co.documento(conn, cid)["total_cent"]
    assert po._eur(total) in hoy[0]["texto"] and "efectivo" not in hoy[0]["texto"]
    assert "transferencia" in hoy[0]["texto"] and "certificación n.º 1" in hoy[0]["texto"]
    assert de_obra("2027-01-23") == [hoy[0]] and de_obra("2027-01-30") == []  # ni se duplica ni se adelanta
    assert len(de_obra("2027-02-07")) == 1  # otra vez a los 30
    # Cobrada, ya no se prepara.
    co.cobrar(conn, cid, of, [caja.Pago("transferencia", total)], momento=datetime(2027, 2, 8, 10))
    assert de_obra("2027-02-22") == []
    assert conn.execute("SELECT COUNT(*) FROM correo").fetchone()[0] == 0  # nada sale


def test_aviso_de_obra_nunca_sale_solo_por_correo(conn):
    with pytest.raises(DatoNoValido):
        avisos.cambiar_config(conn, "obra_sin_cobrar", por_correo=True)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE aviso_config SET por_correo = 1 WHERE tipo = 'obra_sin_cobrar'")
    t = next(x for x in avisos.config(conn) if x["tipo"] == "obra_sin_cobrar")
    assert t["solo_a_mano"] and not t["activo"] and t["dias"] == 15
    assert "obra_sin_cobrar" not in {x["tipo"] for x in avisos.config(conn, obras=False)}
    # El hueco {obra} vale en el texto propio; uno que no existe, no.
    avisos.cambiar_texto(conn, "obra_sin_cobrar", "Hola, {nombre}: falta {importe} de la obra {obra}.")
    with pytest.raises(DatoNoValido):
        avisos.cambiar_texto(conn, "obra_sin_cobrar", "Hola, {coche}.")


def test_la_migracion_conserva_los_avisos_que_habia(conn):
    tipos = {f[0] for f in conn.execute("SELECT tipo FROM aviso_config")}
    assert tipos == set(avisos.TIPOS)
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []


# --- API y permisos -------------------------------------------------------------------------------------------

def _http(monkeypatch, tmp_path, sector="reformas"):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T18:00")
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, sector, hoy=HOY)
    facturacion.datos_emisor(c, "B00000000", "Calle Inventada 12 · 28000 Ciudad Demo")
    http = TestClient(app_mod.crear_app(c, carpeta_archivos=tmp_path))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = c.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return c, http, cab


def test_api_coste_para_el_dueno_y_la_oficina_no_para_el_jefe_de_obra(monkeypatch, tmp_path):
    c, api, cab = _http(monkeypatch, tmp_path)
    dueno, ofi, jefe = cab["admin"], cab["recepcion"], cab["profesional"]
    oid = _obra(c)
    assert api.get(f"/api/obras/{oid}/coste", headers=jefe).status_code == 403
    gasto = {"tipo": "subcontrata", "concepto": "Fontanería", "factura_numero": "F-1", "factura_fecha": DIA,
             "importe_cent": 3000, "proveedor_nombre": "Fontanería Inventada SL"}
    assert api.post(f"/api/obras/{oid}/gastos", headers=jefe, json=gasto).status_code == 403
    r = api.post(f"/api/obras/{oid}/gastos", headers=ofi, json=gasto)
    assert r.status_code == 201, r.text
    assert r.json()["real_cent"] == 3000 and r.json()["avisos"]
    gid = r.json()["gastos"][0]["id"]
    # La lista de obras avisa del desvío a la oficina, no al jefe de obra.
    assert api.get("/api/obras", headers=ofi).json()["desvios"][0]["obra_id"] == oid
    assert api.get("/api/obras", headers=jefe).json()["desvios"] == []
    assert api.post(f"/api/gastos-obra/{gid}/anular", headers=jefe, json={"nota": "Mal"}).status_code == 403
    r = api.post(f"/api/gastos-obra/{gid}/anular", headers=ofi, json={"nota": "Era de otra obra"})
    assert r.status_code == 200 and r.json()["real_cent"] == 0
    # El coste por hora y el margen del aviso, el dueño.
    hora = {"coste_hora_cent": 2400, "desde": "2027-01-01"}
    assert api.post("/api/reformas/coste-hora", headers=ofi, json=hora).status_code == 403
    assert api.get("/api/reformas/coste-hora", headers=jefe).status_code == 403
    r = api.post("/api/reformas/coste-hora", headers=dueno, json=hora)
    assert r.status_code == 201 and r.json()["costes"][0]["coste_hora_cent"] == 2400
    assert api.patch("/api/reformas/desvio", headers=ofi, json={"puntos": 20}).status_code == 403
    assert api.patch("/api/reformas/desvio", headers=dueno, json={"puntos": 20}).json()["desvio_puntos"] == 20
    c.close()


def test_api_aviso_de_obra_solo_en_reformas(monkeypatch, tmp_path):
    c, api, cab = _http(monkeypatch, tmp_path)
    tipos = {t["tipo"] for t in api.get("/api/avisos/config", headers=cab["admin"]).json()["tipos"]}
    assert "obra_sin_cobrar" in tipos
    c.close()
    c, api, cab = _http(monkeypatch, tmp_path, sector="peluqueria")
    tipos = {t["tipo"] for t in api.get("/api/avisos/config", headers=cab["admin"]).json()["tipos"]}
    assert "obra_sin_cobrar" not in tipos
    assert api.patch("/api/avisos/config/obra_sin_cobrar", headers=cab["admin"],
                     json={"activo": True}).status_code == 404
    c.close()


def test_demo_completa_trae_una_obra_con_desvio_y_avisos_de_cobro():
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "reformas", ahora=datetime(2027, 1, 11, 11, 0))
    desvios = {d["nombre"]: d for d in ct.con_desvio(c)}
    assert "Reforma de baño" in desvios
    assert any("Subcontrata" in t for t in desvios["Reforma de baño"]["avisos"])
    assert c.execute("SELECT COUNT(*) FROM obra_gasto").fetchone()[0] >= 3
    assert c.execute("SELECT COUNT(*) FROM obra_coste_hora").fetchone()[0] >= 1
    avisos.generar(c, date(2027, 1, 11))
    assert [a for a in avisos.del_dia(c, "2027-01-11") if a["tipo"] == "obra_sin_cobrar"]
    c.close()
