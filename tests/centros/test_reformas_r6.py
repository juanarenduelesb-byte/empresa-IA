"""R6 (15/12/2026): inversión del sujeto pasivo en las certificaciones de obra (RE13).

Normas leídas en el BOE el 15/12/2026 (copia literal en `servicios/oficios/reformas/normativa.md`):
- Ley 37/1992, art. 84.Uno.2.º f): son sujetos pasivos los empresarios o profesionales para quienes se hacen
  ejecuciones de obra de urbanización, construcción o rehabilitación contratadas directamente entre promotor y
  contratista (párrafo primero), también cuando el destinatario es el contratista principal u otro subcontratista
  (párrafo segundo).
- Reglamento del IVA (RD 1624/1992), art. 24 quater.3, 4, 6 y 7: el destinatario lo comunica expresa y
  fehacientemente, antes o a la vez, y puede hacerlo con una declaración escrita firmada.
- RD 1619/2012, art. 6.1.d) 2.º (NIF del destinatario) y 6.1.m) (la mención «inversión del sujeto pasivo»).
- Orden HAC/1177/2024, anexo, lista L9: «S2 Operación Sujeta y No exenta - Con Inversión del sujeto pasivo».

Se comprueba que la obra de otra constructora no se certifica sin decir si va con inversión, que se apunta con lo que
comunicó el destinatario (y nada de eso se cambia ni se borra), que la factura sale sin cuota, con el NIF y la
mención literal, que la rectificativa la lleva también, que la base no deja una factura sin cuota sin la inversión
apuntada ni al revés, que las certificaciones siguen cuadrando, que la migración 0055 conserva lo emitido antes, el
registro VERI*FACTU (apagado) con S2, y la API con sus permisos. Empresas, obras y precios inventados.
"""

import sqlite3
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import caja, db, demo, facturacion, verifactu
from centros import certificacion_obra as co
from centros import presupuesto_obra as po
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient
from test_reformas_r3 import DIA, HOY, MOMENTO, PINES, _datos_fiscales, _http, _lineas, _obra_en_marcha, _oficina


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "reformas", hoy=HOY)
    _datos_fiscales(c)
    return c


def _subcontrata(c):
    """Alicatado inventado para otra constructora, aceptado y en obra desde el 04/01/2027."""
    return _obra_en_marcha(c, tipo="otra_constructora", vivienda_terminada=None,
                           nombre="Alicatado de baños de una promoción inventada")[0]


def _apunta(c, oid, **datos):
    base = {"aplica": True, "relacion": "contratista_principal", "objeto": "construccion",
            "comunicado_el": "2027-01-03", "forma": "declaracion_firmada"}
    return co.apuntar_isp(c, oid, _oficina(c), **{**base, **datos}, momento=MOMENTO)


# --- Apuntar la inversión (art. 84.Uno.2.º f; RIVA art. 24 quater) -----------------------------------------------

def test_sin_apuntar_no_se_certifica_una_obra_de_otra_constructora(conn):
    oid = _subcontrata(conn)
    ok, motivo = co.puede_certificar(conn, oid)
    assert not ok and "art. 84.Uno.2.º f" in motivo and "24 quater" in motivo
    ids = _lineas(conn, oid)
    with pytest.raises(DatoNoValido, match="inversión del sujeto pasivo"):
        co.emitir(conn, oid, _oficina(conn), 2100, DIA, {ids["ALI-001"]: 1000}, momento=MOMENTO)


def test_se_apunta_con_lo_que_comunico_el_destinatario_art_24_quater(conn):
    oid = _subcontrata(conn)
    with pytest.raises(DatoNoValido, match="para quién trabajas"):
        _apunta(conn, oid, relacion=None)
    # Una reforma que no es urbanización, construcción ni rehabilitación no va con inversión (art. 84.Uno.2.º f).
    with pytest.raises(DatoNoValido, match="urbanización de terrenos, construcción o rehabilitación"):
        _apunta(conn, oid, objeto="reforma")
    with pytest.raises(DatoNoValido, match="cómo te lo ha comunicado"):
        _apunta(conn, oid, forma=None)
    # Otra comunicación que no es la declaración firmada (24 quater.7): se dice cuál (expresa y fehaciente).
    with pytest.raises(DatoNoValido, match="expresa y fehaciente"):
        _apunta(conn, oid, forma="otra")
    with pytest.raises(DatoNoValido, match="futura"):
        _apunta(conn, oid, comunicado_el="2027-02-01")
    _apunta(conn, oid)
    assert co.puede_certificar(conn, oid) == (True, None)
    v = co.isp_vigente(conn, oid)
    assert (v["aplica"], v["relacion"], v["objeto"], v["forma"]) == \
        (1, "contratista_principal", "construccion", "declaracion_firmada")


def test_sin_nif_del_cliente_no_va_con_inversion_art_6_1_d_2(conn):
    oid = _subcontrata(conn)
    conn.execute("UPDATE cliente SET fiscal_nif = NULL WHERE id = 1")
    with pytest.raises(DatoNoValido, match=r"6\.1\.d 2\.º"):
        _apunta(conn, oid)


def test_solo_en_obras_de_un_promotor_o_de_otra_constructora(conn):
    bano, _ = _obra_en_marcha(conn)  # vivienda de un particular
    with pytest.raises(DatoNoValido, match="promotor o de otra constructora"):
        _apunta(conn, bano)
    # La base tampoco lo deja.
    with pytest.raises(sqlite3.IntegrityError, match="otra constructora o de un promotor"):
        conn.execute("INSERT INTO obra_isp (obra_id, aplica, relacion, objeto, comunicado_el, forma, persona_id,"
                     " creado) VALUES (?, 1, 'promotor', 'construccion', ?, 'declaracion_firmada', ?, ?)",
                     (bano, DIA, _oficina(conn), DIA))
    # Un local para un promotor que rehabilita (art. 84.Uno.2.º f, párrafo primero) sí.
    local, _ = _obra_en_marcha(conn, tipo="local", vivienda_terminada=None)
    _apunta(conn, local, relacion="promotor", objeto="rehabilitacion")
    assert co.calcular(conn, local, hoy=HOY)["iva"]["inversion_sp"]


def test_decir_que_no_va_pide_el_motivo_y_se_factura_con_iva(conn):
    oid = _subcontrata(conn)
    with pytest.raises(DatoNoValido, match="por qué"):
        co.apuntar_isp(conn, oid, _oficina(conn), False, momento=MOMENTO)
    co.apuntar_isp(conn, oid, _oficina(conn), False, nota="Reparación de un local, no es construcción",
                   momento=MOMENTO)
    ids = _lineas(conn, oid)
    c = co.calcular(conn, oid, DIA, {ids["ALI-001"]: 1000}, HOY)
    assert c["puede"] and not c["iva"]["inversion_sp"] and c["iva"]["propuesto_bp"] == 2100
    with pytest.raises(DatoNoValido, match="Sin cuota solo va con inversión"):
        co.emitir(conn, oid, _oficina(conn), co.INVERSION, DIA, {ids["ALI-001"]: 1000}, momento=MOMENTO)
    cid = co.emitir(conn, oid, _oficina(conn), 2100, DIA, {ids["ALI-001"]: 1000}, momento=MOMENTO)
    assert tuple(conn.execute("SELECT inversion_sp, cuota_cent FROM obra_certificacion WHERE id = ?",
                              (cid,)).fetchone()) == (0, 840)  # 1 m² × 40 € = 40 €; 21 % = 8,40 €


def test_lo_apuntado_no_cambia_ni_se_borra_y_vale_lo_ultimo(conn):
    oid = _subcontrata(conn)
    _apunta(conn, oid)
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        conn.execute("UPDATE obra_isp SET aplica = 0")
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        conn.execute("DELETE FROM obra_isp")
    co.apuntar_isp(conn, oid, _oficina(conn), False, nota="El promotor era un particular", momento=MOMENTO)
    assert not co.isp_vigente(conn, oid)["aplica"]
    assert [x["aplica"] for x in co.isp_historia(conn, oid)] == [0, 1]


# --- La factura sin cuota (RD 1619/2012, art. 6.1.d 2.º y m) -------------------------------------------------------

def test_factura_sin_cuota_con_nif_y_la_mencion_literal_art_6_1_m(conn):
    oid = _subcontrata(conn)
    _apunta(conn, oid)
    ids = _lineas(conn, oid)
    c = co.calcular(conn, oid, DIA, {ids["ALI-001"]: 2200, ids["DEM-003"]: 2000}, HOY)
    assert c["iva"]["propuesto_bp"] == co.INVERSION and c["iva"]["inversion_sp"]
    assert c["cuotas"] == {"0": 0}
    assert all(r["estado"] == "cumple" for r in c["iva"]["requisitos"])
    # Con la inversión apuntada, ni el 10 % ni el 21 %: la cuota no se repercute.
    with pytest.raises(DatoNoValido, match="va con inversión del sujeto pasivo"):
        co.emitir(conn, oid, _oficina(conn), 2100, DIA, {ids["ALI-001"]: 2200}, momento=MOMENTO)
    cid = co.emitir(conn, oid, _oficina(conn), co.INVERSION, DIA, {ids["ALI-001"]: 2200, ids["DEM-003"]: 2000},
                    momento=MOMENTO)
    d = co.documento(conn, cid)
    # 2,20 m² × 40 € + 2 ud × 25 € = 138 € de base; sin cuota; total 138 €.
    assert (d["base_cent"], d["cuota_cent"], d["total_cent"], d["inversion_sp"]) == (13800, 0, 13800, True)
    assert d["destinatario_nif"] == "NIF-INVENTADO-1"  # art. 6.1.d 2.º
    assert "inversión del sujeto pasivo" in d["documento"]  # art. 6.1.m, literal
    assert "art. 84.Uno.2.º f" in d["documento"] and "IVA del" not in d["documento"]
    f = facturacion.factura_completa(conn, d["factura_id"])
    assert (f["tipo"], f["tipo_iva_bp"], f["cuota_cent"], f["inversion_sp"]) == ("completa", 0, 0, 1)
    assert f["obra"]["mencion_isp"] == "inversión del sujeto pasivo"
    assert co.verificar(conn, cid)


def test_la_rectificativa_lleva_tambien_la_inversion(conn):
    oid = _subcontrata(conn)
    _apunta(conn, oid)
    ids = _lineas(conn, oid)
    cid = co.emitir(conn, oid, _oficina(conn), co.INVERSION, DIA, {ids["ALI-001"]: 2200}, momento=MOMENTO)
    rid = co.rectificar(conn, cid, "Medición equivocada", _oficina(conn), momento=MOMENTO)
    r = facturacion.factura_completa(conn, rid)
    assert (r["tipo"], r["base_cent"], r["cuota_cent"], r["inversion_sp"]) == ("rectificativa", -8800, 0, 1)
    assert r["obra"]["mencion_isp"] == "inversión del sujeto pasivo"


def test_la_base_no_deja_mezclar_inversion_y_cuota(conn):
    oid = _subcontrata(conn)
    _apunta(conn, oid)
    ids = _lineas(conn, oid)
    cid = co.emitir(conn, oid, _oficina(conn), co.INVERSION, DIA, {ids["ALI-001"]: 2200}, momento=MOMENTO)
    f = conn.execute("SELECT * FROM factura WHERE id = (SELECT factura_id FROM obra_certificacion WHERE id = ?)",
                     (cid,)).fetchone()
    cols = [k for k in f.keys() if k not in ("id", "numero", "codigo")]
    otra = {**dict(f), "numero": 99, "codigo": "F2027-00099"}

    def inserta(**cambios):
        fila = {**otra, **cambios}
        conn.execute(f"INSERT INTO factura ({', '.join(cols + ['numero', 'codigo'])}) VALUES"  # noqa: S608
                     f" ({', '.join('?' * (len(cols) + 2))})", [fila[k] for k in cols + ["numero", "codigo"]])

    # Una factura con inversión no lleva cuota ni va sin NIF del destinatario, ni es simplificada.
    for cambios in ({"cuota_cent": 10, "total_cent": f["base_cent"] + 10}, {"destinatario_nif": " "},
                    {"tipo_iva_bp": 2100}):
        with pytest.raises(sqlite3.IntegrityError, match="sin cuota y con el NIF"):
            inserta(**cambios)
    # Una certificación con inversión en una obra que no la tiene apuntada, no.
    co.apuntar_isp(conn, oid, _oficina(conn), False, nota="Cambio de criterio del asesor", momento=MOMENTO)
    fila = dict(conn.execute("SELECT * FROM obra_certificacion WHERE id = ?", (cid,)).fetchone())
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO obra_certificacion (obra_id, presupuesto_id, numero, factura_id, periodo_desde,"
                     " periodo_hasta, origen_cent, anterior_cent, base_cent, tipo_iva_bp, cuota_cent, total_cent,"
                     " iva_propuesto_bp, requisitos, material_cent, documento, documento_sha256, persona_id, creado,"
                     " inversion_sp) VALUES (?, ?, 2, ?, ?, ?, ?, ?, ?, 0, 0, ?, 0, '[]', 0, 'x', ?, ?, ?, 1)",
                     (oid, fila["presupuesto_id"], fila["factura_id"], fila["periodo_desde"], fila["periodo_hasta"],
                      fila["origen_cent"], fila["anterior_cent"], fila["base_cent"], fila["total_cent"],
                      "0" * 64, fila["persona_id"], fila["creado"]))
    # Y una al 21 % no puede ir marcada con inversión (CHECK de la tabla).
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO obra_certificacion (obra_id, presupuesto_id, numero, factura_id, periodo_desde,"
                     " periodo_hasta, origen_cent, anterior_cent, base_cent, tipo_iva_bp, cuota_cent, total_cent,"
                     " iva_propuesto_bp, requisitos, material_cent, documento, documento_sha256, persona_id, creado,"
                     " inversion_sp) VALUES (?, ?, 3, ?, ?, ?, 1, 0, 1, 2100, 0, 1, 2100, '[]', 0, 'x', ?, ?, ?, 1)",
                     (oid, fila["presupuesto_id"], fila["factura_id"], DIA, DIA, "0" * 64, fila["persona_id"], DIA))


def test_cambiar_a_mitad_de_obra_avisa_y_no_toca_lo_emitido(conn):
    oid = _subcontrata(conn)
    co.apuntar_isp(conn, oid, _oficina(conn), False, nota="Al principio el asesor dijo que no", momento=MOMENTO)
    ids = _lineas(conn, oid)
    primera = co.emitir(conn, oid, _oficina(conn), 2100, "2027-01-08", {ids["ALI-001"]: 1000},
                        momento=datetime(2027, 1, 8, 18))
    r = _apunta(conn, oid, comunicado_el="2027-01-09")
    assert r["avisos"] and "certificaciones emitidas con IVA" in r["avisos"][0]
    assert conn.execute("SELECT tipo_iva_bp FROM obra_certificacion WHERE id = ?", (primera,)).fetchone()[0] == 2100
    # La siguiente va sin cuota; el periodo empieza el 09/01 y la comunicación es de ese día: antes o a la vez.
    c = co.calcular(conn, oid, DIA, {ids["ALI-001"]: 4400}, HOY)
    assert c["iva"]["inversion_sp"] and c["periodo_desde"] == "2027-01-09"
    assert all(r["estado"] == "cumple" for r in c["iva"]["requisitos"])
    segunda = co.emitir(conn, oid, _oficina(conn), co.INVERSION, DIA, {ids["ALI-001"]: 4400}, momento=MOMENTO)
    # A origen sigue cuadrando: 4,40 m² × 40 € = 176 €, menos los 40 € ya certificados.
    assert tuple(conn.execute("SELECT base_cent, cuota_cent FROM obra_certificacion WHERE id = ?",
                              (segunda,)).fetchone()) == (13600, 0)
    assert co.verificar(conn, primera) and co.verificar(conn, segunda)


def test_comunicado_despues_del_inicio_del_periodo_se_avisa_art_24_quater_6(conn):
    oid = _subcontrata(conn)
    _apunta(conn, oid, comunicado_el="2027-01-10")  # la obra empezó el 04/01
    ids = _lineas(conn, oid)
    c = co.calcular(conn, oid, DIA, {ids["ALI-001"]: 1000}, HOY)
    falta = [r for r in c["iva"]["requisitos"] if r["estado"] == "falta"]
    assert falta and "24 quater.6" in falta[0]["texto"] and "previo o simultáneo" in falta[0]["texto"]
    assert c["puede"]  # avisa; no decide solo (lo confirma el asesor)


def test_cobrar_sin_cuota_no_pide_la_condicion_del_10(conn):
    oid = _subcontrata(conn)
    _apunta(conn, oid)
    ids = _lineas(conn, oid)
    cid = co.emitir(conn, oid, _oficina(conn), co.INVERSION, DIA, {ids["ALI-001"]: 2200}, momento=MOMENTO)
    co.cobrar(conn, cid, _oficina(conn), [caja.Pago("efectivo", 8800)], momento=MOMENTO)
    assert co.documento(conn, cid)["pendiente_cent"] == 0


# --- VERI*FACTU (apagado): clave S2 de la lista L9 de la Orden HAC/1177/2024 -----------------------------------

def test_registro_verifactu_con_s2(conn):
    oid = _subcontrata(conn)
    _apunta(conn, oid)
    ids = _lineas(conn, oid)
    cid = co.emitir(conn, oid, _oficina(conn), co.INVERSION, DIA, {ids["ALI-001"]: 2200}, momento=MOMENTO)
    fid = co.documento(conn, cid)["factura_id"]
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (fid,)).fetchone()
    d = verifactu._desglose(f)
    assert d == [{"Impuesto": "01", "ClaveRegimen": "01", "CalificacionOperacion": "S2",
                  "BaseImponibleOimporteNoSujeto": verifactu._importe(8800)}]
    # Las demás facturas siguen con S1.
    bano, _ = _obra_en_marcha(conn)
    ids = _lineas(conn, bano)
    otra = co.documento(conn, co.emitir(conn, bano, _oficina(conn), 1000, DIA,
                                        {ids["ALI-001"]: 2200, ids["DEM-003"]: 2000}, momento=MOMENTO))["factura_id"]
    assert verifactu._desglose(conn.execute("SELECT * FROM factura WHERE id = ?",
                                            (otra,)).fetchone())[0]["CalificacionOperacion"] == "S1"


# --- Migración 0055 ------------------------------------------------------------------------------------------

TABLAS_EMITIDAS = ("factura", "linea_factura", "obra_certificacion", "obra_certificacion_linea", "obra_cobro")


def test_la_migracion_0055_conserva_lo_emitido(monkeypatch):
    """Una base en la 0054 con una certificación cobrada pasa a la 0055 sin perder ni cambiar nada. La certificación se
    emite con el programa de hoy en otra base igual y se copia, columna a columna, a la de la 0054."""
    nueva = db.abrir(":memory:")
    todas = db.migraciones()
    monkeypatch.setattr(db, "migraciones", lambda: [m for m in todas if m[0] <= 54])
    vieja = db.abrir(":memory:")
    monkeypatch.setattr(db, "migraciones", lambda: todas)
    for c in (nueva, vieja):
        demo.crear_demo(c, "reformas", hoy=HOY)
        _datos_fiscales(c)
    oid = _obra_en_marcha(nueva)[0]
    ids = _lineas(nueva, oid)
    cid = co.emitir(nueva, oid, _oficina(nueva), 1000, DIA, {ids["ALI-001"]: 2200, ids["DEM-003"]: 2000},
                    momento=MOMENTO)
    co.cobrar(nueva, cid, _oficina(nueva), [caja.Pago("transferencia", 15180)], momento=MOMENTO)
    # La misma obra en la base vieja (obras y presupuestos no cambian en la 0055).
    assert _obra_en_marcha(vieja)[0] == oid
    assert db.version(vieja) == 54
    for t in TABLAS_EMITIDAS:
        cols = [r[1] for r in vieja.execute(f"PRAGMA table_info({t})")]  # noqa: S608
        filas = nueva.execute(f"SELECT {', '.join(cols)} FROM {t}").fetchall()  # noqa: S608
        vieja.executemany(f"INSERT INTO {t} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",  # noqa: S608
                          [tuple(f) for f in filas])
    antes = [tuple(x) for x in vieja.execute("SELECT * FROM obra_certificacion ORDER BY id")]
    assert len(antes) == 1
    db.migrar(vieja)
    assert db.version(vieja) == todas[-1][0]
    despues = vieja.execute("SELECT * FROM obra_certificacion ORDER BY id").fetchall()
    assert [tuple(x)[:len(antes[0])] for x in despues] == antes and despues[0]["inversion_sp"] == 0
    assert not vieja.execute("SELECT 1 FROM factura WHERE inversion_sp <> 0").fetchone()
    assert vieja.execute("PRAGMA foreign_key_check").fetchall() == []
    assert co.verificar(vieja, cid) and co.documento(vieja, cid)["pendiente_cent"] == 0
    # Nada se cambia ni se borra después de rehacer la tabla.
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        vieja.execute("UPDATE obra_certificacion SET base_cent = base_cent")
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        vieja.execute("DELETE FROM obra_certificacion")


# --- API y permisos ------------------------------------------------------------------------------------------

def test_api_apuntar_y_certificar_sin_cuota(monkeypatch):
    c, api, cab = _http(monkeypatch)
    ofi, jefe = cab["recepcion"], cab["profesional"]
    oid = _subcontrata(c)
    v = api.get(f"/api/obras/{oid}/certificaciones", headers=ofi).json()
    assert not v["puede"] and v["isp"]["puede"] and not v["isp"]["aplica"]
    cuerpo = {"aplica": True, "relacion": "promotor", "objeto": "rehabilitacion", "comunicado_el": "2027-01-03",
              "forma": "otra", "nota": "Cláusula 7 del contrato inventado"}
    # El jefe de obra no apunta nada de la factura.
    assert api.post(f"/api/obras/{oid}/inversion-sujeto-pasivo", headers=jefe, json=cuerpo).status_code == 403
    r = api.post(f"/api/obras/{oid}/inversion-sujeto-pasivo", headers=ofi, json=cuerpo)
    assert r.status_code == 201, r.text
    v = r.json()
    assert v["puede"] and v["isp"]["aplica"] and v["tipos_iva"] == {"0": co.NOMBRES_IVA[0]}
    ids = _lineas(c, oid)
    origen = {str(ids["ALI-001"]): 2200}
    r = api.post(f"/api/obras/{oid}/certificaciones", headers=ofi,
                 json={"hasta": DIA, "origen": origen, "tipo_iva_bp": 1000})
    assert r.status_code == 400 and "inversión del sujeto pasivo" in r.text
    r = api.post(f"/api/obras/{oid}/certificaciones", headers=ofi,
                 json={"hasta": DIA, "origen": origen, "tipo_iva_bp": 0})
    assert r.status_code == 201, r.text
    doc = r.json()["documento"]
    assert doc["inversion_sp"] and doc["cuota_cent"] == 0 and doc["mencion_isp"] == "inversión del sujeto pasivo"
    f = api.get(f"/api/facturas/{doc['factura_id']}", headers=ofi).json()
    assert f["inversion_sp"] == 1 and f["cuota_cent"] == 0
    c.close()


def test_otros_sectores_no_tienen_la_ruta(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "taller", hoy=HOY)
    http = TestClient(app_mod.crear_app(c))
    p = c.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
    r = http.post("/api/obras/1/inversion-sujeto-pasivo", headers={"Authorization": "Bearer " + tok},
                  json={"aplica": False, "nota": "Prueba inventada"})
    assert r.status_code == 403
    c.close()


def test_el_presupuesto_ya_no_dice_que_falta_re13(conn):
    oid, _ = _obra_en_marcha(conn, tipo="otra_constructora", vivienda_terminada=None)
    texto = po.ver(conn, oid, date(2027, 1, 2))["iva"]["requisitos"][0]["texto"]
    assert "art. 84.Uno.2.º f" in texto and "RE13" not in texto and "todavía no" not in texto
