"""R7 (16/12/2026): subcontratas por obra con su presupuesto aceptado, sus facturas y su peso en el coste real (RE14).

Normas leídas en el BOE el 16/12/2026 (copia literal en `servicios/oficios/reformas/normativa.md`):
- Ley 32/2006, reguladora de la subcontratación en el sector de la construcción: art. 2 (vale también para la
  rehabilitación, la reparación, el mantenimiento y la pintura), art. 3.f, 3.g y 3.i (subcontratista, autónomo y
  nivel), art. 4.2.b (inscripción en el Registro de Empresas Acreditadas), art. 5.2.d, e y f y 5.3 (el tercer
  subcontratista no subcontrata salvo con la aprobación previa de la dirección facultativa), art. 7.1 (deber de
  vigilancia; el subcontratista traslada la información al contratista) y art. 8.1 (Libro de Subcontratación).
- RD 1109/2007: art. 6.3 y 6.4 (la certificación del REA pedida dentro del mes anterior al inicio exonera de la
  responsabilidad del art. 7.2 de la ley) y art. 15.2 (se anota en el Libro antes del inicio).

Se comprueba lo aceptado, lo facturado, lo que falta, el margen de sus partidas, su peso en el coste real y el coste
comprometido; que nada se cambia ni se borra (solo se anula, y no con facturas vigentes); que la factura de una
subcontrata va a una vigente de la misma obra; el nivel según la posición de la empresa en la obra (R6); los avisos
de la ley, que no bloquean; la migración 0056; la API con sus permisos (el jefe de obra lo ve sin importes) y la demo.
Empresas, obras, números del REA e importes inventados.
"""

import sqlite3
from datetime import date, datetime

import pytest
from centros import certificacion_obra as co
from centros import coste_obra as ct
from centros import db, demo, obras
from centros import subcontratas_obra as so
from centros.errores import DatoNoValido, NoEncontrado
from test_reformas_r3 import _datos_fiscales, _obra_en_marcha, _oficina
from test_reformas_r5 import _http, _ids

DIA = "2027-01-11"
HOY = date.fromisoformat(DIA)
MOMENTO = datetime.fromisoformat(f"{DIA}T18:00")


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "reformas", hoy=HOY)
    _datos_fiscales(c)
    return c


def _obra(c, **kw):
    """Baño inventado en obra desde el 04/01/2027 (ALI-001 y DEM-003 aceptados: 226 € sin IVA)."""
    return _obra_en_marcha(c, **kw)[0]


def _datos(c, oid, **cambios):
    base = {"forma": "empresa", "nombre": "Fontanería Inventada SL", "nif": "B-INVENTADO-9", "objeto": "Alicatado",
            "responsable": "Encargado Inventado", "presupuesto_numero": "P-7", "presupuesto_fecha": "2027-01-02",
            "aceptado_el": "2027-01-03", "importe_cent": 6000, "inicio": "2027-01-08",
            "lineas": [_ids(c, oid)["ALI-001"]]}
    return {**base, **cambios}


def _apunta(c, oid, **cambios):
    return so.apuntar(c, oid, _oficina(c), _datos(c, oid, **cambios), HOY, momento=MOMENTO)


def _sub(c, oid, sid, importes=True):
    return next(s for s in so.ver(c, oid, HOY, importes)["subcontratas"] if s["id"] == sid)


def _factura(c, oid, sid, numero, importe, **kw):
    return ct.apuntar_gasto(c, oid, _oficina(c), "subcontrata", "Alicatado", numero, DIA, importe, momento=MOMENTO,
                            subcontrata_id=sid, **kw)


# --- Presupuesto aceptado, facturas y peso en el coste real --------------------------------------------------------

def test_aceptado_facturado_margen_peso_y_comprometido(conn):
    oid = _obra(conn)
    sid = _apunta(conn, oid)
    _factura(conn, oid, sid, "F-1", 2500)
    # Otra factura de subcontrata sin asignar y un gasto de otro tipo: cuentan en el coste real, no en la subcontrata.
    ct.apuntar_gasto(conn, oid, _oficina(conn), "subcontrata", "Pintura", "X-1", DIA, 1000,
                     proveedor_nombre="Pinturas Inventadas SL", momento=MOMENTO)
    ct.apuntar_gasto(conn, oid, _oficina(conn), "otro", "Aparcamiento", "T-1", DIA, 1500,
                     proveedor_nombre="Aparcamiento Inventado", momento=MOMENTO)
    v = so.ver(conn, oid, HOY)
    s = v["subcontratas"][0]
    # ALI-001: 4,4 m² a 40 € = 176 € de venta; se le aceptaron 60 €.
    assert (s["importe_cent"], s["facturado_cent"], s["pendiente_cent"]) == (6000, 2500, 3500)
    assert (s["venta_cent"], s["margen_cent"]) == (17600, 11600)
    assert s["partidas"][0]["codigo"] == "ALI-001" and s["nivel"] == 1
    assert ct.calcular(conn, oid)["real_cent"] == 5000
    assert s["peso_bp"] == 5000  # 25 € de 50 € de coste real
    assert (v["aceptado_cent"], v["facturado_cent"], v["pendiente_cent"]) == (6000, 2500, 3500)
    assert v["sin_asignar_cent"] == 1000 and v["comprometido_cent"] == 8500 and v["peso_bp"] == 5000
    # La factura dice a qué subcontrata va y se paga a ella.
    g = next(x for x in ct.gastos(conn, oid) if x["factura_numero"] == "F-1")
    assert g["subcontrata"] == "Fontanería Inventada SL" and g["proveedor_nombre"] == "Fontanería Inventada SL"
    assert [x["nombre"] for x in ct.ver(conn, oid)["subcontratas"]] == ["Fontanería Inventada SL"]


def test_avisos_de_importes_facturado_de_mas_margen_y_comprometido(conn):
    oid = _obra(conn)
    sid = _apunta(conn, oid, importe_cent=20000)  # más de lo que se cobra por ALI-001 (176 €)
    s = _sub(conn, oid, sid)
    assert any(a["tipo"] == "margen" and "pierdes 24,00 €" in a["texto"] for a in s["avisos"])
    assert not any("coste comprometido" in a for a in so.ver(conn, oid, HOY)["avisos"])  # 200 € de 226 €
    _factura(conn, oid, sid, "F-1", 15000)
    _factura(conn, oid, sid, "F-2", 6000)
    s = _sub(conn, oid, sid)
    assert any(a["tipo"] == "facturado" and "10,00 € de más" in a["texto"] for a in s["avisos"])
    assert s["pendiente_cent"] == 0
    # Lo aceptado a subcontratas pasa de lo presupuestado como subcontrata en el descompuesto (0 €).
    assert any("presupuestado como subcontrata" in a for a in so.ver(conn, oid, HOY)["avisos"])
    # 210 € de coste real y otra subcontrata con 50 € aceptados sin facturar: 260 € comprometidos, más de 226 €.
    _apunta(conn, oid, presupuesto_numero="P-8", importe_cent=5000, lineas=[_ids(conn, oid)["DEM-003"]])
    v = so.ver(conn, oid, HOY)
    assert v["comprometido_cent"] == 26000 and any("coste comprometido (260,00 €)" in a for a in v["avisos"])


# --- No cambia ni se borra; se anula ----------------------------------------------------------------------------

def test_lo_apuntado_no_cambia_ni_se_borra(conn):
    oid = _obra(conn)
    sid = _apunta(conn, oid)
    for sql in ("UPDATE obra_subcontrata SET importe_cent = 1", "UPDATE obra_subcontrata SET nivel = 2",
                "UPDATE obra_subcontrata SET inicio = '2027-01-01'", "DELETE FROM obra_subcontrata",
                "UPDATE obra_subcontrata_partida SET linea_id = linea_id", "DELETE FROM obra_subcontrata_partida"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)
    # El REA y el Libro se apuntan una vez.
    so.apuntar_rea(conn, sid, "REA-INVENTADO-1", "2027-01-05", HOY)
    so.apuntar_libro(conn, sid, "2027-01-07", HOY)
    with pytest.raises(DatoNoValido, match="no cambia"):
        so.apuntar_rea(conn, sid, "REA-INVENTADO-2", "2027-01-05", HOY)
    with pytest.raises(DatoNoValido, match="no cambia"):
        so.apuntar_libro(conn, sid, "2027-01-06", HOY)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE obra_subcontrata SET rea_numero = 'OTRO-REA'")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE obra_subcontrata SET libro_el = '2027-01-06'")


def test_no_se_anula_con_facturas_vigentes(conn):
    oid = _obra(conn)
    sid = _apunta(conn, oid)
    gid = _factura(conn, oid, sid, "F-1", 2500)
    with pytest.raises(DatoNoValido, match="facturas vigentes"):
        so.anular(conn, sid, _oficina(conn), "Se equivocó de obra", momento=MOMENTO)
    with pytest.raises(sqlite3.IntegrityError, match="facturas vigentes"):  # también la base
        conn.execute("UPDATE obra_subcontrata SET anulado_por = 1, anulado_en = 'x', nota_anulacion = 'Mal' WHERE id"
                     " = ?", (sid,))
    ct.anular_gasto(conn, gid, _oficina(conn), "Era de otra obra", momento=MOMENTO)
    so.anular(conn, sid, _oficina(conn), "Se equivocó de obra", momento=MOMENTO)
    assert _sub(conn, oid, sid)["anulado"] and _sub(conn, oid, sid)["avisos"] == []
    assert so.ver(conn, oid, HOY)["aceptado_cent"] == 0
    with pytest.raises(DatoNoValido, match="ya está anulada"):
        so.anular(conn, sid, _oficina(conn), "Otra vez", momento=MOMENTO)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE obra_subcontrata SET anulado_por = NULL, anulado_en = NULL, nota_anulacion = NULL")
    # A una anulada no van facturas ni se le apunta el REA.
    with pytest.raises(DatoNoValido, match="anulada"):
        _factura(conn, oid, sid, "F-2", 100)
    with pytest.raises(DatoNoValido, match="anulada"):
        so.apuntar_rea(conn, sid, "REA-INVENTADO-1", "2027-01-05", HOY)


def test_la_factura_va_a_una_subcontrata_vigente_de_la_misma_obra(conn):
    oid = _obra(conn)
    sid = _apunta(conn, oid)
    otra = _obra(conn, nombre="Otra obra inventada")
    with pytest.raises(NoEncontrado, match="no es de esta obra"):
        _factura(conn, otra, sid, "F-1", 100)
    with pytest.raises(DatoNoValido, match="Solo la factura de una subcontrata"):
        ct.apuntar_gasto(conn, oid, _oficina(conn), "maquinaria", "Andamio", "A-1", DIA, 100, momento=MOMENTO,
                         subcontrata_id=sid)
    with pytest.raises(DatoNoValido, match="no es de las que hace"):
        _factura(conn, oid, sid, "F-2", 100, linea_id=_ids(conn, oid)["DEM-003"])
    _factura(conn, oid, sid, "F-3", 100, linea_id=_ids(conn, oid)["ALI-001"])
    # La base tampoco lo deja (otra obra o tipo que no es subcontrata).
    cols = ("obra_id, tipo, proveedor_nombre, concepto, factura_numero, factura_fecha, importe_cent, persona_id,"
            " momento, subcontrata_id")
    for obra, tipo in ((otra, "subcontrata"), (oid, "otro")):
        with pytest.raises(sqlite3.IntegrityError, match="subcontrata vigente"):
            conn.execute(f"INSERT INTO obra_gasto ({cols}) VALUES (?, ?, 'X SL', 'X', 'Z-1', ?, 100, 1, 'x', ?)",  # noqa: S608
                         (obra, tipo, DIA, sid))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE obra_gasto SET subcontrata_id = NULL")


def test_lo_que_no_vale(conn):
    oid = _obra(conn)
    with pytest.raises(DatoNoValido, match="futuro"):
        _apunta(conn, oid, aceptado_el="2027-01-12")
    with pytest.raises(DatoNoValido, match="después del día en que se aceptó"):
        _apunta(conn, oid, presupuesto_fecha="2027-01-04")
    with pytest.raises(DatoNoValido, match="lo aceptado"):
        _apunta(conn, oid, lineas=[999999])
    with pytest.raises(DatoNoValido, match="art. 3.f y 3.g"):
        _apunta(conn, oid, forma="cooperativa")
    with pytest.raises(DatoNoValido, match="art. 8.1"):
        _apunta(conn, oid, responsable="")
    with pytest.raises(DatoNoValido):
        _apunta(conn, oid, importe_cent=0)
    _apunta(conn, oid)
    with pytest.raises(DatoNoValido, match="ya está apuntado"):
        _apunta(conn, oid)
    nueva = obras.crear(conn, 1, {"nombre": "Cocina", "direccion": "Calle Inventada 9", "codigo_postal": "28000",
                                  "municipio": "Ciudad Demo", "tipo": "local"}, _oficina(conn), hoy=HOY,
                        momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="obra aceptada"):
        so.apuntar(conn, nueva, _oficina(conn), _datos(conn, oid, lineas=[]), HOY, momento=MOMENTO)


# --- Nivel de subcontratación (Ley 32/2006, arts. 3.i, 5.2 y 5.3) -------------------------------------------------

def test_nivel_si_la_empresa_es_la_contratista(conn):
    """Para un particular (o un promotor), la empresa es la contratista (art. 3.e): su subcontrata es de primer nivel
    y no se puede decir otro."""
    oid = _obra(conn)
    assert so.posicion(conn, oid) == {"contratista": True, "nivel": 1, "texto": so.posicion(conn, oid)["texto"]}
    with pytest.raises(DatoNoValido, match="primer nivel"):
        _apunta(conn, oid, nivel=2)
    with pytest.raises(DatoNoValido, match="art. 5.3"):
        _apunta(conn, oid, excepcional_nota="Una causa inventada cualquiera")
    assert _sub(conn, oid, _apunta(conn, oid, nivel=1))["nivel"] == 1


def _de_otra_constructora(c, relacion):
    oid = _obra(c, tipo="otra_constructora", vivienda_terminada=None, nombre="Alicatado de una promoción inventada")
    co.apuntar_isp(c, oid, _oficina(c), True, relacion=relacion, objeto="construccion", comunicado_el="2027-01-03",
                   forma="declaracion_firmada", momento=MOMENTO)
    return oid


def test_nivel_si_la_empresa_trabaja_para_el_contratista_principal(conn):
    """Primer subcontratista (art. 3.f): su subcontrata es de segundo nivel. Lo dice la obra (R6)."""
    oid = _de_otra_constructora(conn, "contratista_principal")
    p = so.posicion(conn, oid)
    assert not p["contratista"] and p["nivel"] == 2
    assert _sub(conn, oid, _apunta(conn, oid))["nivel"] == 2


def test_tercer_subcontratista_solo_con_la_aprobacion_previa_de_la_direccion_facultativa(conn):
    """Art. 5.2.d: el tercer subcontratista no subcontrata; art. 5.3: salvo con la aprobación previa de la dirección
    facultativa y su causa. Trabajando para otro subcontratista, la empresa dice el nivel."""
    oid = _de_otra_constructora(conn, "subcontratista")
    assert so.posicion(conn, oid)["nivel"] is None
    with pytest.raises(DatoNoValido, match="di el nivel"):
        _apunta(conn, oid)
    with pytest.raises(DatoNoValido, match=r"art\. 5\.2\.d"):
        _apunta(conn, oid, nivel=4)
    nota = "Complicación técnica inventada, aprobada por la dirección facultativa"
    with pytest.raises(DatoNoValido, match="previa"):
        _apunta(conn, oid, nivel=4, excepcional_nota=nota, excepcional_fecha="2027-01-09")
    sid = _apunta(conn, oid, nivel=4, excepcional_nota=nota, excepcional_fecha="2027-01-07")
    s = _sub(conn, oid, sid)
    assert s["nivel"] == 4 and s["excepcional_nota"] == nota
    assert _sub(conn, oid, _apunta(conn, oid, nivel=3, presupuesto_numero="P-8"))["nivel"] == 3
    # Como subcontratista, el programa recuerda el art. 5.2.f.
    assert any("5.2.f" in n for n in so.ver(conn, oid, HOY)["notas"])
    with pytest.raises(sqlite3.IntegrityError):  # la base: el cuarto nivel siempre con la aprobación
        conn.execute("UPDATE obra_subcontrata SET excepcional_nota = NULL, excepcional_fecha = NULL WHERE id = ?",
                     (sid,))


# --- REA y Libro de Subcontratación: avisan, no bloquean ------------------------------------------------------------

def _tipos(c, oid, sid):
    return [a["tipo"] for a in _sub(c, oid, sid)["avisos"]]


def test_aviso_sin_la_certificacion_del_rea(conn):
    """Ley 32/2006, art. 4.2.b y 7.1; RD 1109/2007, art. 6.3: falta la certificación de inscripción en el REA."""
    oid = _obra(conn)
    sid = _apunta(conn, oid)
    a = next(a for a in _sub(conn, oid, sid)["avisos"] if a["tipo"] == "rea")
    assert "art. 4.2.b" in a["texto"] and "6.3 y 6.4" in a["texto"]


def test_la_certificacion_del_rea_se_pide_dentro_del_mes_anterior_al_inicio(conn):
    """RD 1109/2007, art. 6.4: «deberá haber sido solicitada dentro del mes anterior al inicio de la ejecución del
    contrato». Inicio el 08/01/2027: vale desde el 08/12/2026 hasta el 08/01/2027."""
    oid = _obra(conn)
    for numero, dia, plazo in (("P-1", "2026-12-08", False), ("P-2", "2027-01-08", False),
                               ("P-3", "2026-12-07", True)):
        sid = _apunta(conn, oid, presupuesto_numero=numero, aceptado_el="2026-12-01", presupuesto_fecha="2026-12-01")
        so.apuntar_rea(conn, sid, "REA-INVENTADO-1", dia, HOY)
        assert ("rea_plazo" in _tipos(conn, oid, sid)) is plazo and "rea" not in _tipos(conn, oid, sid)
    # Pedida después del inicio, tampoco exonera.
    sid = _apunta(conn, oid, presupuesto_numero="P-4", inicio="2027-01-05")
    so.apuntar_rea(conn, sid, "REA-INVENTADO-1", "2027-01-06", HOY)
    assert "rea_plazo" in _tipos(conn, oid, sid)
    # El mes anterior de un 31 de marzo empieza el último día de febrero.
    assert so._mes_antes("2027-03-31") == "2027-02-28" and so._mes_antes("2028-03-31") == "2028-02-29"
    assert so._mes_antes("2027-01-15") == "2026-12-15"


def test_el_autonomo_sin_trabajadores_no_tiene_rea(conn):
    """Ley 32/2006, art. 3.g: el autónomo es distinto del subcontratista; si tiene trabajadores en la obra, cuenta
    como subcontratista y se apunta como empresa."""
    oid = _obra(conn)
    sid = _apunta(conn, oid, forma="autonomo", nombre="Pintor Inventado", nif=None)
    assert "rea" not in _tipos(conn, oid, sid)
    with pytest.raises(DatoNoValido, match="art. 3.g"):
        so.apuntar_rea(conn, sid, "REA-INVENTADO-1", "2027-01-05", HOY)


def test_aviso_del_libro_de_subcontratacion_como_contratista(conn):
    """RD 1109/2007, art. 15.2: el contratista anota la subcontratación en el Libro antes del inicio."""
    oid = _obra(conn)
    sid = _apunta(conn, oid)
    a = next(a for a in _sub(conn, oid, sid)["avisos"] if a["tipo"] == "libro")
    assert "Sin anotar en el Libro" in a["texto"] and "art. 15.2" in a["texto"]
    so.apuntar_libro(conn, sid, "2027-01-09", HOY)  # después del inicio (08/01)
    assert "libro_tarde" in _tipos(conn, oid, sid)
    sid = _apunta(conn, oid, presupuesto_numero="P-9")
    so.apuntar_libro(conn, sid, "2027-01-08", HOY)
    assert not {"libro", "libro_tarde"} & set(_tipos(conn, oid, sid))
    with pytest.raises(DatoNoValido, match="futuro"):
        so.apuntar_libro(conn, _apunta(conn, oid, presupuesto_numero="P-10"), "2027-01-12", HOY)


def test_como_subcontratista_se_comunica_al_contratista(conn):
    """Ley 32/2006, art. 7.1, párrafo segundo: el subcontratista traslada la información al contratista a través de
    su comitente."""
    oid = _de_otra_constructora(conn, "contratista_principal")
    sid = _apunta(conn, oid)
    a = next(a for a in _sub(conn, oid, sid)["avisos"] if a["tipo"] == "libro")
    assert "Sin comunicar al contratista" in a["texto"] and "art. 7.1" in a["texto"]


def test_los_avisos_de_la_ley_no_bloquean_las_facturas(conn):
    oid = _obra(conn)
    sid = _apunta(conn, oid)
    assert {"rea", "libro"} <= set(_tipos(conn, oid, sid))
    _factura(conn, oid, sid, "F-1", 1000)
    assert _sub(conn, oid, sid)["facturado_cent"] == 1000


# --- Migración 0056 --------------------------------------------------------------------------------------------

def test_la_migracion_0056_conserva_los_gastos(monkeypatch):
    """Una base en la 0055 con un gasto de subcontrata pasa a la 0056 sin cambiarlo, sin subcontrata, y el gasto
    sigue sin poderse cambiar ni borrar."""
    todas = db.migraciones()
    monkeypatch.setattr(db, "migraciones", lambda: [m for m in todas if m[0] <= 55])
    vieja = db.abrir(":memory:")
    monkeypatch.setattr(db, "migraciones", lambda: todas)
    demo.crear_demo(vieja, "reformas", hoy=HOY)
    _datos_fiscales(vieja)
    oid = _obra(vieja)
    assert db.version(vieja) == 55
    vieja.execute("INSERT INTO obra_gasto (obra_id, tipo, proveedor_nombre, concepto, factura_numero, factura_fecha,"
                  " importe_cent, persona_id, momento) VALUES (?, 'subcontrata', 'Fontanería Inventada SL',"
                  " 'Fontanería', 'F-1', ?, 3000, 1, ?)", (oid, DIA, MOMENTO.isoformat()))
    antes = [tuple(x) for x in vieja.execute("SELECT * FROM obra_gasto")]
    db.migrar(vieja)
    assert db.version(vieja) == todas[-1][0]
    despues = vieja.execute("SELECT * FROM obra_gasto").fetchall()
    assert [tuple(x)[:len(antes[0])] for x in despues] == antes and despues[0]["subcontrata_id"] is None
    assert vieja.execute("PRAGMA foreign_key_check").fetchall() == []
    assert ct.calcular(vieja, oid)["real_cent"] == 3000 and so.ver(vieja, oid, HOY)["sin_asignar_cent"] == 3000
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        vieja.execute("UPDATE obra_gasto SET importe_cent = 1")
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        vieja.execute("DELETE FROM obra_gasto")


# --- API y permisos ----------------------------------------------------------------------------------------------

def test_api_oficina_apunta_y_el_jefe_de_obra_lo_ve_sin_importes(monkeypatch, tmp_path):
    c, api, cab = _http(monkeypatch, tmp_path)
    ofi, jefe, dueno = cab["recepcion"], cab["profesional"], cab["admin"]
    _datos_fiscales(c)
    oid = _obra(c)
    cuerpo = _datos(c, oid)
    assert api.post(f"/api/obras/{oid}/subcontratas", headers=jefe, json=cuerpo).status_code == 403
    r = api.post(f"/api/obras/{oid}/subcontratas", headers=ofi, json=cuerpo)
    assert r.status_code == 201, r.text
    sid = r.json()["subcontratas"][0]["id"]
    assert r.json()["aceptado_cent"] == 6000
    # La factura de la subcontrata, desde «Coste real».
    gasto = {"tipo": "subcontrata", "concepto": "Alicatado", "factura_numero": "F-1", "factura_fecha": DIA,
             "importe_cent": 2500, "subcontrata_id": sid}
    assert api.post(f"/api/obras/{oid}/gastos", headers=ofi, json=gasto).status_code == 201
    assert api.get(f"/api/obras/{oid}/subcontratas", headers=dueno).json()["facturado_cent"] == 2500
    # El jefe de obra: quién hace qué, quién lo dirige y los avisos de la ley; ningún importe.
    v = api.get(f"/api/obras/{oid}/subcontratas", headers=jefe).json()
    s = v["subcontratas"][0]
    assert s["nombre"] == "Fontanería Inventada SL" and s["responsable"] == "Encargado Inventado"
    assert "aceptado_cent" not in v and "proveedores" not in v
    assert not {"importe_cent", "facturado_cent", "presupuesto_numero", "facturas", "margen_cent"} & set(s)
    assert {a["tipo"] for a in s["avisos"]} == {"rea", "libro"}
    assert "cent" not in str(v)
    # El REA y anular, el dueño y la oficina; el día del Libro, también el jefe de obra (el Libro está en la obra).
    rea = {"rea_numero": "REA-INVENTADO-1", "solicitada": "2027-01-05"}
    assert api.post(f"/api/subcontratas-obra/{sid}/rea", headers=jefe, json=rea).status_code == 403
    assert api.post(f"/api/subcontratas-obra/{sid}/rea", headers=ofi, json=rea).status_code == 200
    r = api.post(f"/api/subcontratas-obra/{sid}/libro", headers=jefe, json={"fecha": "2027-01-07"})
    assert r.status_code == 200 and r.json()["subcontratas"][0]["avisos"] == [] and "aceptado_cent" not in r.json()
    assert api.post(f"/api/subcontratas-obra/{sid}/anular", headers=jefe, json={"nota": "Mal"}).status_code == 403
    assert api.post(f"/api/subcontratas-obra/{sid}/anular", headers=ofi, json={"nota": "Mal"}).status_code == 400
    c.close()


def test_api_subcontratas_solo_en_reformas(monkeypatch, tmp_path):
    c, api, cab = _http(monkeypatch, tmp_path, sector="peluqueria")
    assert api.get("/api/obras/1/subcontratas", headers=cab["admin"]).status_code == 403  # como el resto de obras
    c.close()


def test_demo_completa_trae_subcontratas_con_sus_avisos():
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "reformas", ahora=datetime(2027, 1, 11, 11, 0))
    por_nombre = {}
    for (oid,) in c.execute("SELECT DISTINCT obra_id FROM obra_subcontrata"):
        for s in so.ver(c, oid, date(2027, 1, 11))["subcontratas"]:
            por_nombre[s["nombre"]] = s
    fon, ele = por_nombre["Fontanería Inventada SL"], por_nombre["Electricidad Ficticia SL"]
    assert fon["facturado_cent"] == 95000 and [a["tipo"] for a in fon["avisos"]] == ["margen"]
    assert {a["tipo"] for a in ele["avisos"]} == {"rea", "libro"} and ele["facturado_cent"] == 0
    c.close()
