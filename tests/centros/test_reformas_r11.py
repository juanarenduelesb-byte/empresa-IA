"""R11 (16/12/2026): arreglos de la auditoría de Reformas (R10, `servicios/oficios/reformas/AUDITORIA.md`).

Lo que se prueba, fallo a fallo:
- F1: la demo ya no enseña un desvío falso (el pedido de la reforma integral llevaba el total de cada línea como coste
  por unidad). Ninguna parte del coste de la demo pasa del doble de lo presupuestado salvo los desvíos buscados.
- F2: Informes e impuestos ven las facturas de las certificaciones de obra, cada una con su tipo (Ley 37/1992, arts.
  90.Uno y 91.Uno.2.10.º) y las de inversión del sujeto pasivo aparte, sin cuota (art. 84.Uno.2.º f).
- F3: el jefe de obra, en «Hoy» y en la API, solo con sus visitas, sin cumpleaños de clientes, sin la lista de espera
  y sin el nombre ni el teléfono de los clientes de las citas de otros.
- F4: la caja de reformas no vende visitas ni bonos.
- F6: el requisito c) del 10 % dice lo que ya se sabe del material aunque falte un descompuesto (art. 91.Uno.2.10.º
  c: «su coste no exceda del 40 por ciento de la base imponible de la operación»).
- F8: las obras desviadas, de la que más dinero se desvía a la que menos.
- F5, F7, F10, F11, F12 y F14 son de la pantalla: se comprueba que `app.js` lleva el cambio.
F9 y F13 son preguntas para los dueños (RP5): no se tocan. Empresa, clientes, obras y precios inventados.
"""

from datetime import date, datetime
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import certificacion_obra as co
from centros import coste_obra, db, demo, gastos, informes
from centros import presupuesto_obra as po
from fastapi.testclient import TestClient
from test_reformas_r3 import DIA, HOY, MOMENTO, _datos_fiscales, _lineas, _obra_en_marcha, _oficina

AHORA = datetime(2027, 1, 11, 11, 0)  # lunes, como la demo de R9
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}
PROGRAMA = Path(__file__).resolve().parents[2] / "servicios" / "clinicas-y-centros" / "programa" / "centros"
NORMATIVA = Path(__file__).resolve().parents[2] / "servicios" / "oficios" / "reformas" / "normativa.md"
APP_JS = (PROGRAMA / "web" / "app.js").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def reformas(tmp_path_factory):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "reformas", ahora=AHORA, carpeta_archivos=tmp_path_factory.mktemp("archivos"))
    return conn


def _obra(conn, nombre):
    return conn.execute("SELECT id FROM obra WHERE nombre = ?", (nombre,)).fetchone()["id"]


# --- F1: la demo sin desvío falso ----------------------------------------------------------------------------------

DESVIOS_BUSCADOS = {"Reforma de baño", "Pintura del piso alquilado"}  # puestos a propósito en la demo (R5 y R9)


def test_f1_ninguna_parte_pasa_del_doble_salvo_los_desvios_buscados(reformas):
    for o in reformas.execute("SELECT id, nombre FROM obra"):
        r = coste_obra.calcular(reformas, o["id"])
        if o["nombre"] in DESVIOS_BUSCADOS or not r["desglose_completo"]:
            continue
        for p in r["partes"]:
            assert p["real_cent"] <= 2 * p["presupuestado_cent"] or p["real_cent"] == 0, (o["nombre"], p)


def test_f1_el_pedido_de_la_reforma_integral_va_por_unidad(reformas):
    oid = _obra(reformas, "Reforma integral del piso")
    r = coste_obra.calcular(reformas, oid)
    assert not r["avisos"], r["avisos"]  # antes: 79.692 € de material frente a 5.336,84 €
    lineas = reformas.execute(
        "SELECT l.descripcion, l.coste_unit_cent, l.recibido_mil FROM obra_pedido_linea l"
        " JOIN obra_pedido p ON p.id = l.pedido_id WHERE p.obra_id = ? ORDER BY l.id", (oid,)).fetchall()
    # 16 m² de gres a 26 € = 416 € y 62 m² de tarima a 19 € = 1.178 € (los totales que se pasaron como unitarios).
    assert [(x["coste_unit_cent"], x["recibido_mil"]) for x in lineas] == [(2600, 16000), (1900, 62000)]
    assert sum(x["coste_unit_cent"] * x["recibido_mil"] // 1000 for x in lineas) == 41600 + 117800
    assert {d["nombre"] for d in coste_obra.con_desvio(reformas)} == DESVIOS_BUSCADOS


# --- F8: desvíos ordenados por dinero ------------------------------------------------------------------------------

def test_f8_las_obras_desviadas_van_de_mas_a_menos_dinero(reformas):
    d = coste_obra.con_desvio(reformas)
    assert [x["nombre"] for x in d] == ["Reforma de baño", "Pintura del piso alquilado"]
    assert [x["de_mas_cent"] for x in d] == sorted((x["de_mas_cent"] for x in d), reverse=True)
    # Baño: 950 € de subcontrata frente a 180 € (770 € de más); pintura: 900 € de mano de obra frente a 876,88 €.
    assert [x["de_mas_cent"] for x in d] == [77000, 2312]


# --- F2: Informes e impuestos con las certificaciones -------------------------------------------------------------

def _facturas_obra(conn, desde, hasta):
    return conn.execute(
        "SELECT * FROM factura WHERE (id IN (SELECT factura_id FROM obra_certificacion)"
        " OR rectifica_id IN (SELECT factura_id FROM obra_certificacion)) AND fecha BETWEEN ? AND ?",
        (desde, hasta)).fetchall()


def test_f2_informes_suman_las_facturas_de_las_certificaciones(reformas):
    desde, hasta = "2026-10-01", "2027-01-11"
    facturas = _facturas_obra(reformas, desde, hasta)
    assert len(facturas) == len(demo.CERTIFICACIONES_DEMO)
    r = informes.resumen(reformas, desde, hasta)
    tickets = reformas.execute("SELECT COALESCE(SUM(total_cent), 0) FROM ticket WHERE anulado = 0"
                               " AND substr(fecha, 1, 10) BETWEEN ? AND ?", (desde, hasta)).fetchone()[0]
    assert r["certificaciones"] == len(facturas)
    assert r["certificaciones_cent"] == sum(f["total_cent"] for f in facturas) > 0
    assert r["total_cent"] == tickets + r["certificaciones_cent"]  # antes: «Facturado 0,00 €»
    assert sum(p["total_cent"] for p in r["serie"]["puntos"]) == r["total_cent"]


def test_f2_impuestos_con_cada_tipo_tal_como_salio(reformas):
    r = gastos.resumen_trimestre(reformas, 2026, 4)
    facturas = _facturas_obra(reformas, r["desde"], r["hasta"])
    # Al 10 % y al 21 % (art. 91.Uno.2.10.º y 90.Uno) y, desde la aprobación de Juan del 16/12 (docs/21), las de la
    # promoción sin cuota (art. 84.Uno.2.º f), que van aparte.
    assert {f["tipo_iva_bp"] for f in facturas} == {0, 1000, 2100}
    assert r["ventas"]["inversion_sp_cent"] == sum(f["base_cent"] for f in facturas if f["tipo_iva_bp"] == 0) > 0
    assert 0 not in {x["tipo_iva_bp"] for x in r["ventas"]["por_tipo"]}
    por_tipo = {x["tipo_iva_bp"]: x for x in r["ventas"]["por_tipo"]}
    for tipo in (1000, 2100):
        de_tipo = [f for f in facturas if f["tipo_iva_bp"] == tipo]
        assert por_tipo[tipo]["base_cent"] == sum(f["base_cent"] for f in de_tipo)
        assert por_tipo[tipo]["cuota_cent"] == sum(f["cuota_cent"] for f in de_tipo)
    # La cuota es la de las facturas, no la base por el tipo general de la caja (antes: 0 €).
    assert r["iva_repercutido_cent"] == sum(f["cuota_cent"] for f in facturas) > 0
    assert r["ingresos_cent"] == sum(f["base_cent"] for f in facturas)
    assert "certificaciones de obra" in r["nota"]
    assert "Con inversión del sujeto pasivo" in gastos.resumen_csv(reformas, 2026, 4)


@pytest.fixture
def con_isp():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "reformas", hoy=HOY)
    _datos_fiscales(c)
    return c


def test_f2_la_inversion_del_sujeto_pasivo_va_aparte_y_sin_cuota_art_84(con_isp):
    oid = _obra_en_marcha(con_isp, tipo="otra_constructora", vivienda_terminada=None,
                          nombre="Alicatado inventado para otra constructora")[0]
    co.apuntar_isp(con_isp, oid, _oficina(con_isp), True, relacion="contratista_principal", objeto="construccion",
                   comunicado_el="2027-01-03", forma="declaracion_firmada", momento=MOMENTO)
    ids = _lineas(con_isp, oid)
    cid = co.emitir(con_isp, oid, _oficina(con_isp), co.INVERSION, DIA, {ids["ALI-001"]: 2200}, momento=MOMENTO)
    base = co.documento(con_isp, cid)["base_cent"]
    t = (date.fromisoformat(DIA).month - 1) // 3 + 1
    r = gastos.resumen_trimestre(con_isp, date.fromisoformat(DIA).year, t)
    assert r["ventas"]["inversion_sp_cent"] == base
    assert r["iva_repercutido_cent"] == 0 and r["ventas"]["por_tipo"] == []  # art. 84.Uno.2.º f: sin cuota
    assert r["ingresos_cent"] == base
    co.rectificar(con_isp, cid, "Medición equivocada", _oficina(con_isp), fecha=DIA, momento=MOMENTO)
    r = gastos.resumen_trimestre(con_isp, date.fromisoformat(DIA).year, t)
    assert r["ventas"]["inversion_sp_cent"] == 0  # la rectificativa resta
    assert informes.resumen(con_isp, DIA, DIA)["certificaciones"] == 1  # la rectificativa no cuenta como otra


def test_f2_los_demas_perfiles_no_cambian():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "peluqueria", hoy=HOY)
    r = gastos.resumen_trimestre(c, HOY.year, (HOY.month - 1) // 3 + 1)
    assert r["ventas"]["inversion_sp_cent"] == 0
    assert all(x["tipo_iva_bp"] == r["ventas"]["tipo_iva_bp"] for x in r["ventas"]["por_tipo"])
    assert informes.resumen(c, HOY.isoformat(), HOY.isoformat())["certificaciones"] == 0


def test_f2_la_cita_esta_en_la_copia_del_boe_y_en_el_codigo():
    texto = " ".join(NORMATIVA.read_text(encoding="utf-8").split())
    # Ley 37/1992, art. 84.Uno.2.º f y art. 90.Uno, literales en la copia leída del BOE.
    assert ("Los empresarios o profesionales para quienes se realicen las operaciones sujetas al Impuesto" in texto
            and "la urbanización de terrenos o la construcción o rehabilitación de edificaciones" in texto)
    assert ("Uno. El impuesto se exigirá al tipo del 21 por ciento, salvo lo dispuesto en el artículo siguiente."
            in texto)
    for modulo in (gastos, informes):
        codigo = " ".join(Path(modulo.__file__).read_text(encoding="utf-8").split())
        assert "art. 84.Uno.2.º f" in codigo


# --- F3 y F4: el jefe de obra y la caja, por la API ----------------------------------------------------------------

@pytest.fixture(scope="module")
def http(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("api")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "reformas", ahora=AHORA, carpeta_archivos=carpeta)
    # Un cliente inventado cumple hoy años: la dueña lo ve en «Hoy», el jefe de obra no.
    conn.execute("UPDATE cliente SET fecha_nacimiento = '1980-01-11' WHERE id = (SELECT MIN(id) FROM cliente)")
    conn.commit()
    original = app_mod._ahora
    app_mod._ahora = lambda: AHORA.isoformat(timespec="minutes")
    cliente = TestClient(app_mod.crear_app(conn, carpeta_archivos=carpeta))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = cliente.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = ({"Authorization": "Bearer " + tok}, p["id"])
    yield cliente, cab, conn
    app_mod._ahora = original


def test_f3_hoy_del_jefe_de_obra_solo_con_sus_visitas_y_sin_cumpleanos(http):
    cliente, cab, _ = http
    dia = AHORA.date().isoformat()
    dueña = cliente.get(f"/api/hoy?dia={dia}", headers=cab["admin"][0]).json()
    jefe_cab, jefe_id = cab["profesional"]
    assert dueña["cumpleanos"]
    assert any(c["persona_id"] != jefe_id for c in dueña["citas"])  # hay citas de otros ese día
    r = cliente.get(f"/api/hoy?dia={dia}", headers=jefe_cab)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["cumpleanos"] == []
    assert all(c["persona_id"] == jefe_id for c in j["citas"])
    assert j["total_citas"] == len(j["citas"]) == sum(1 for c in dueña["citas"] if c["persona_id"] == jefe_id)
    assert all("precio_cent" not in c for c in j["citas"])
    for c in j["citas"]:  # las suyas, con el cliente y su teléfono: llama antes de ir
        assert c["cliente"] != "Cita"


def test_f3_agenda_del_jefe_sin_clientes_de_otros(http):
    cliente, cab, _ = http
    jefe_cab, jefe_id = cab["profesional"]
    semana = cliente.get(f"/api/agenda?dia={AHORA.date().isoformat()}&vista=semana", headers=jefe_cab).json()
    citas = semana["citas"]
    otros = [c for c in citas if c["persona_id"] != jefe_id]
    assert otros, "la demo trae citas de otros en la semana"
    for c in otros:
        assert c["cliente"] == "Cita"
        assert not {"telefono", "avisos", "notas", "alertas", "precio_cent"} & set(c)
    for c in citas:
        assert "precio_cent" not in c
    # La oficina las sigue viendo enteras.
    ofi = cliente.get(f"/api/agenda?dia={AHORA.date().isoformat()}&vista=semana", headers=cab["recepcion"][0]).json()
    assert any(c["cliente"] != "Cita" and "telefono" in c for c in ofi["citas"] if c["persona_id"] != jefe_id)


def test_f3_la_lista_de_espera_no_es_del_jefe_de_obra(http):
    cliente, cab, conn = http
    jefe_cab = cab["profesional"][0]
    assert cliente.get("/api/espera", headers=jefe_cab).json() == {"espera": []}
    assert cliente.get("/api/espera", headers=cab["recepcion"][0]).status_code == 200
    servicio = conn.execute("SELECT id FROM servicio ORDER BY id").fetchone()["id"]
    cli = conn.execute("SELECT id FROM cliente ORDER BY id").fetchone()["id"]
    r = cliente.post("/api/espera", headers=jefe_cab, json={"cliente_id": cli, "servicio_id": servicio,
                                                            "desde": AHORA.date().isoformat()})
    assert r.status_code == 403
    for ruta in ("avisado", "quitar"):
        assert cliente.post(f"/api/espera/1/{ruta}", headers=jefe_cab).status_code == 403


def test_f4_la_caja_de_reformas_no_vende_visitas_ni_bonos(http):
    cliente, cab, conn = http
    servicio = conn.execute("SELECT id FROM servicio ORDER BY id").fetchone()
    r = cliente.post("/api/cobros", headers=cab["recepcion"][0], json={
        "lineas": [{"tipo": "servicio", "ref_id": servicio["id"], "precio_unit_cent": 5000}],
        "pagos": [{"forma": "efectivo", "importe_cent": 5000}]})
    assert r.status_code == 400 and "certificación" in r.text
    assert "tieneModulo(\"ordenes\") || tieneModulo(\"obras\") ? h(\"div\", { class: \"catalogo-caja\" }" in APP_JS


# --- F6: el 40 % con lo que se sabe --------------------------------------------------------------------------------

def _linea(importe, material, cantidad_mil=1000):
    return {"importe_cent": importe, "material_cent": material, "cantidad_calculada_mil": cantidad_mil}


OBRA = {"tipo": "vivienda_particular", "vivienda_terminada": "1990", "inicio": "2027-02-01"}


@pytest.mark.parametrize("lineas, pct, pasa", [
    # Un baño inventado como el de RP2: sanitarios con su descompuesto (todo material) y la mampara sin él.
    ([_linea(150000, 150000), _linea(100000, 10000), _linea(60000, None)], "51,61 %", True),
    ([_linea(50000, 20000), _linea(100000, 10000), _linea(60000, None)], "14,29 %", False),
])
def test_f6_el_requisito_c_dice_lo_que_ya_se_sabe_del_material(lineas, pct, pasa):
    iva = po.iva_propuesto(OBRA, lineas, HOY)
    c = next(x for x in iva["requisitos"] if x["letra"] == "c")
    assert c["estado"] == "falta" and iva["propuesto_bp"] == 2100  # falta un dato: 21 % (art. 90.Uno)
    assert "1 partida no tiene descompuesto" in c["texto"] and "art. 91.Uno.2.10.º c" in c["texto"]
    assert "Con lo que se sabe, los materiales ya son" in c["texto"] and pct in c["texto"]
    # El material conocido solo crece al poner el descompuesto que falta: si ya pasa del 40 %, no se cumple.
    assert c["pasa_ya"] is pasa
    assert ("tampoco se cumple" in c["texto"]) is pasa


def test_f6_la_cita_del_40_esta_en_el_codigo_y_en_la_copia_del_boe():
    codigo = " ".join((PROGRAMA / "presupuesto_obra.py").read_text(encoding="utf-8").split())
    assert "art. 91.Uno.2.10.º c" in codigo and "19.d al asesor" in codigo
    texto = " ".join(NORMATIVA.read_text(encoding="utf-8").split())
    assert "su coste no exceda del 40 por ciento de la base imponible de la operación" in texto


# --- Pantalla: F5, F7, F10, F11, F12 y F14 -------------------------------------------------------------------------

@pytest.mark.parametrize("fallo, trozo", [
    ("F5", "Guardar y añadir otra"),
    ("F5", "estado.buscaPartida"),
    ("F7", 'tieneModulo("obras") ? "empresa"'),
    ("F7", '"Certificaciones facturadas"'),
    ("F7", '"Tus visitas de hoy"'),
    ("F10", "tel(o.telefono)"),
    ("F11", '"Hacer o elegir una foto del parte"'),
    ("F12", 'obra: "Reforma de baño", certificacion: "n.º 2"'),
    ("F12", 'obra_sin_cobrar: { factura: "F2027-00004"'),
    ("F14", '" hoy · "'),
])
def test_pantalla_lleva_el_arreglo(fallo, trozo):
    assert trozo in APP_JS, fallo
