"""R2 (14/12/2026): presupuesto de obra por capítulos, partidas y mediciones (RE9, RE1 sin IA).

Se comprueba el borrador (partidas copiadas del banco de precios, capítulos, líneas de medición con su parcial y las
unidades negativas que restan, redondeos), la propuesta de IVA con los requisitos a), b) y c) del art. 91.Uno.2.10.º
de la Ley 37/1992 (redacción del RDL 29/2026, leída en el BOE en R0; copia en `servicios/oficios/reformas/normativa.md`)
y el general del art. 90.Uno, la migración 0047 (lo presentado no cambia ni se borra), presentar y sustituir, aceptar
con firma por capítulos dentro de la validez (la obra pasa a aceptada), rechazar, la huella del documento, la API con
sus permisos (el jefe de obra ve qué se hace sin importes) y la demo. Empresa, clientes, obras y precios inventados.
"""

import base64
import sqlite3
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import banco_precios, db, demo, facturacion, obras
from centros import presupuesto_obra as po
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
HOY = date.fromisoformat(DIA)
MOMENTO = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
FIRMA = base64.b64encode(demo.firma_demo(1)).decode("ascii")


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "reformas", hoy=HOY)
    facturacion.datos_emisor(c, "B00000000", "Calle Inventada 12 · 28000 Ciudad Demo")
    return c


def _oficina(c):
    return c.execute("SELECT id FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()[0]


def _partida(c, codigo, capitulo, precio_mo, precio_mat, unidad="m2"):
    ya = c.execute("SELECT id FROM partida WHERE codigo = ?", (codigo,)).fetchone()
    if ya:
        return ya[0]
    return banco_precios.crear(c, {"codigo": codigo, "capitulo": capitulo, "descripcion": f"Partida {codigo}",
                                   "unidad": unidad, "mano_obra_cent": precio_mo, "material_cent": precio_mat,
                                   "maquinaria_cent": 0, "subcontrata_cent": 0}, momento=MOMENTO)


def _obra(c, **datos):
    base = {"nombre": "Reforma de baño", "direccion": "Calle Inventada 3", "codigo_postal": "28000",
            "municipio": "Ciudad Demo", "tipo": "vivienda_particular", "vivienda_terminada": "1998"}
    return obras.crear(c, 1, {**base, **datos}, _oficina(c), hoy=HOY, momento=MOMENTO)


def _bano(c, **datos):
    """Un baño pequeño: alicatado medido (con un hueco que resta) y desmontaje por unidades."""
    oid = _obra(c, **datos)
    ali = _partida(c, "ALI-001", "Alicatados", 2200, 1800)
    dem = _partida(c, "DEM-003", "Demoliciones", 2500, 0, "ud")
    l1 = po.anadir_linea(c, oid, partida_id=ali, momento=MOMENTO)
    po.anadir_medicion(c, l1, "Pared norte", largo_mil=2500, alto_mil=2400)
    po.anadir_medicion(c, l1, "Hueco de la puerta", uds_mil=-1000, largo_mil=800, alto_mil=2000)
    po.anadir_linea(c, oid, partida_id=dem, cantidad_mil=2000, momento=MOMENTO)
    return oid


# --- Cifras ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("factores, esperado", [
    ((2000, None, None, None), 2000),          # 2 uds
    ((None, 2500, None, 2400), 6000),          # 2,5 × 2,4 = 6
    ((-1000, 800, None, 2000), -1600),         # un hueco resta
    ((3000, 1333, 1000, 1000), 3999),          # 3 × 1,333
    ((None, 1005, 1005, None), 1010),          # 1,010025 → 1,010
    ((None, 1015, 1015, None), 1030),          # 1,030225 → 1,030
    ((None, 2005, 1500, None), 3008),          # 3,0075 → 3,008 (mitad hacia arriba)
])
def test_parcial_es_el_producto_de_lo_escrito(factores, esperado):
    assert po.parcial(*factores) == esperado


def test_parcial_sin_factores_y_redondeo_del_importe():
    with pytest.raises(DatoNoValido, match="al menos"):
        po.parcial(None, None, None, None)
    assert po.importe(4400, 4000) == 17600
    assert po.importe(1, 1250) == 1  # 0,001 × 12,50 = 0,0125 → 0,01
    assert po.importe(333, 150) == 50  # 0,333 × 1,50 = 0,4995 → 0,50
    assert po.cuota(22600, 1000) == 2260 and po.cuota(5, 2100) == 1  # 0,05 × 21 % = 0,0105 → 0,01


def test_cantidades_con_coma():
    assert [po.num(x) for x in (6000, 2355, 1500, 120, -1600, 1234567890)] == \
        ["6,00", "2,355", "1,50", "0,12", "-1,60", "1.234.567,89"]


# --- Borrador -------------------------------------------------------------------------------------------------

def test_partida_del_banco_va_a_su_capitulo_y_se_copia(conn):
    oid = _bano(conn)
    b = po.borrador(conn, oid)
    assert [(c["numero"], c["nombre"], c["base_cent"]) for c in b["capitulos"]] == \
        [(1, "Alicatados", 17600), (2, "Demoliciones", 5000)]
    ln = b["capitulos"][0]["lineas"][0]
    # 6,00 − 1,60 = 4,40 m² × 40,00 € = 176,00 €
    assert (ln["numero"], ln["cantidad_calculada_mil"], ln["precio_cent"], ln["importe_cent"]) == \
        ("01.01", 4400, 4000, 17600)
    assert b["base_cent"] == 22600
    # Cambiar el banco después no cambia el presupuesto (se copió).
    pid = conn.execute("SELECT id FROM partida WHERE codigo = 'ALI-001'").fetchone()[0]
    banco_precios.cambiar(conn, pid, {"mano_obra_cent": 9900}, momento=MOMENTO)
    assert po.borrador(conn, oid)["base_cent"] == 22600


def test_partida_escrita_a_mano_y_de_baja(conn):
    oid = _obra(conn)
    with pytest.raises(DatoNoValido, match="capítulo"):
        po.anadir_linea(conn, oid, descripcion="Limpieza final", unidad="pa", precio_cent=12000, cantidad_mil=1000)
    cap = po.nuevo_capitulo(conn, oid, "Varios")
    with pytest.raises(DatoNoValido, match="Ya hay un capítulo"):
        po.nuevo_capitulo(conn, oid, "varios")
    lid = po.anadir_linea(conn, oid, capitulo_id=cap, descripcion="Limpieza final", unidad="p.a.",
                          precio_cent=12000, cantidad_mil=1000)
    ln = po.borrador(conn, oid)["capitulos"][0]["lineas"][0]
    assert (ln["unidad"], ln["importe_cent"], ln["con_descompuesto"]) == ("pa", 12000, False)
    with pytest.raises(DatoNoValido, match="tienen que coincidir"):
        po.anadir_linea(conn, oid, capitulo_id=cap, descripcion="x", unidad="ud", precio_cent=100,
                        mano_obra_cent=50, material_cent=10)
    baja = _partida(conn, "PIN-001", "Pintura", 550, 150)
    banco_precios.cambiar(conn, baja, {"activa": False}, momento=MOMENTO)
    with pytest.raises(NoEncontrado, match="de baja"):
        po.anadir_linea(conn, oid, partida_id=baja)
    assert lid


def test_capitulo_de_otra_obra_no_vale_tampoco_en_la_base(conn):
    a, b = _obra(conn), _obra(conn, nombre="Otra")
    cap_b = po.nuevo_capitulo(conn, b, "Pintura")
    with pytest.raises(DatoNoValido, match="otra obra"):
        po.anadir_linea(conn, a, capitulo_id=cap_b, descripcion="x", unidad="ud", precio_cent=100, cantidad_mil=1000)
    with pytest.raises(sqlite3.IntegrityError, match="misma obra"):
        conn.execute("INSERT INTO obra_linea (obra_id, capitulo_id, descripcion, unidad, precio_cent, orden, creado)"
                     " VALUES (?, ?, 'x', 'ud', 1, 1, '2027-01-11')", (a, cap_b))


def test_cambiar_linea_capitulo_y_quitar(conn):
    oid = _bano(conn)
    caps = po.borrador(conn, oid)["capitulos"]
    dem = caps[1]["lineas"][0]
    po.cambiar_linea(conn, dem["id"], {"cantidad_mil": 3000, "descripcion": "Desmontaje de inodoro y bidé"})
    # Cambiar solo el precio quita el descompuesto (ya no sumaría).
    po.cambiar_linea(conn, dem["id"], {"precio_cent": 3000})
    ln = po.borrador(conn, oid)["capitulos"][1]["lineas"][0]
    assert (ln["importe_cent"], ln["con_descompuesto"], ln["descripcion"]) == (9000, False,
                                                                                "Desmontaje de inodoro y bidé")
    po.cambiar_linea(conn, dem["id"], {"mano_obra_cent": 2000, "material_cent": 500, "maquinaria_cent": 0,
                                       "subcontrata_cent": 0})
    assert po.borrador(conn, oid)["capitulos"][1]["lineas"][0]["precio_cent"] == 2500
    with pytest.raises(DatoNoValido, match="tiene partidas"):
        po.quitar_capitulo(conn, caps[1]["id"])
    po.cambiar_linea(conn, dem["id"], {"capitulo_id": caps[0]["id"]})
    po.quitar_capitulo(conn, caps[1]["id"])
    po.cambiar_capitulo(conn, caps[0]["id"], nombre="Alicatados y demoliciones")
    b = po.borrador(conn, oid)
    assert [c["nombre"] for c in b["capitulos"]] == ["Alicatados y demoliciones"]
    assert [ln["numero"] for ln in b["capitulos"][0]["lineas"]] == ["01.01", "01.02"]
    po.quitar_linea(conn, b["capitulos"][0]["lineas"][0]["id"])  # con sus mediciones
    assert conn.execute("SELECT COUNT(*) FROM obra_medicion").fetchone()[0] == 0


def test_mover_capitulos(conn):
    oid = _bano(conn)
    caps = po.borrador(conn, oid)["capitulos"]
    po.cambiar_capitulo(conn, caps[1]["id"], mover="arriba")
    assert [c["nombre"] for c in po.borrador(conn, oid)["capitulos"]] == ["Demoliciones", "Alicatados"]
    po.cambiar_capitulo(conn, caps[1]["id"], mover="arriba")  # ya es el primero: no se mueve
    assert [c["nombre"] for c in po.borrador(conn, oid)["capitulos"]] == ["Demoliciones", "Alicatados"]
    with pytest.raises(DatoNoValido):
        po.cambiar_capitulo(conn, caps[1]["id"], mover="al final")


def test_mediciones_que_no_valen(conn):
    oid = _bano(conn)
    lid = po.borrador(conn, oid)["capitulos"][0]["lineas"][0]["id"]
    for malo in ({}, {"uds_mil": 0}, {"largo_mil": -100}, {"alto_mil": 1.5}, {"uds_mil": True}):
        with pytest.raises(DatoNoValido):
            po.anadir_medicion(conn, lid, **malo)
    # Si las mediciones dan cero o menos, no se puede presentar.
    po.anadir_medicion(conn, lid, "Resta de más", uds_mil=-10000, largo_mil=1000)
    with pytest.raises(DatoNoValido, match="cero o menos"):
        po.presentar(conn, oid, _oficina(conn), 1000, momento=MOMENTO)


# --- IVA propuesto (Ley 37/1992, art. 91.Uno.2.10.º y 90.Uno) -------------------------------------------------

def _iva(conn, oid):
    return po.ver(conn, oid, HOY)["iva"]


def test_iva_10_cuando_se_cumplen_a_b_y_c(conn):
    iva = _iva(conn, _bano(conn))
    assert iva["propuesto_bp"] == 1000
    assert {r["letra"]: r["estado"] for r in iva["requisitos"]} == {"a": "cumple", "b": "cumple", "c": "cumple",
                                                                      "pago": "pendiente"}
    # c): material 4,40 × 18 = 79,20 € de 226,00 € de base = 35,04 %
    assert (iva["material_cent"], iva["material_bp"]) == (7920, 3504)


def test_iva_21_si_no_es_vivienda_art_91_uno_2_10_a(conn):
    iva = _iva(conn, _bano(conn, tipo="local", vivienda_terminada=None))
    assert iva["propuesto_bp"] == 2100
    assert iva["requisitos"][0]["estado"] == "no_cumple"
    otra = _iva(conn, _bano(conn, tipo="otra_constructora", vivienda_terminada=None))
    assert "art. 84.Uno.2.º f" in otra["requisitos"][0]["texto"]


def test_iva_21_si_los_materiales_pasan_del_40_art_91_uno_2_10_c(conn):
    oid = _obra(conn)
    cara = _partida(conn, "FON-002", "Fontanería", 6000, 24000, "ud")  # 80 % material
    po.anadir_linea(conn, oid, partida_id=cara, cantidad_mil=1000)
    iva = _iva(conn, oid)
    c = next(r for r in iva["requisitos"] if r["letra"] == "c")
    assert (iva["propuesto_bp"], c["estado"], iva["material_bp"]) == (2100, "no_cumple", 8000)
    # Justo el 40 %: «no exceda» → cumple.
    oid2 = _obra(conn)
    justo = _partida(conn, "X-40", "Varios", 6000, 4000, "ud")
    po.anadir_linea(conn, oid2, partida_id=justo, cantidad_mil=1000)
    assert _iva(conn, oid2)["propuesto_bp"] == 1000


def test_iva_sin_descompuesto_falta_el_c(conn):
    oid = _obra(conn)
    cap = po.nuevo_capitulo(conn, oid, "Varios")
    po.anadir_linea(conn, oid, capitulo_id=cap, descripcion="Mampara", unidad="ud", precio_cent=42000,
                    cantidad_mil=1000)
    iva = _iva(conn, oid)
    c = next(r for r in iva["requisitos"] if r["letra"] == "c")
    assert (iva["propuesto_bp"], c["estado"]) == (2100, "falta") and "descompuesto" in c["texto"]


@pytest.mark.parametrize("terminada, inicio, estado", [
    ("1998", None, "cumple"),            # hace más de dos años: vale cualquier inicio desde hoy
    ("2026-06-01", None, "falta"),       # hoy no han pasado dos años: depende del inicio
    ("2026-06-01", "2028-06-01", "cumple"),
    ("2026-06-01", "2027-02-01", "no_cumple"),
    (None, None, "falta"),
])
def test_iva_requisito_b_dos_anios_hasta_el_inicio(conn, terminada, inicio, estado):
    iva = _iva(conn, _bano(conn, vivienda_terminada=terminada, inicio=inicio))
    b = next(r for r in iva["requisitos"] if r["letra"] == "b")
    assert b["estado"] == estado and "art. 91.Uno.2.10.º b" in b["texto"]
    assert iva["propuesto_bp"] == (1000 if estado == "cumple" else 2100)


# --- Presentar ------------------------------------------------------------------------------------------------

def test_presentar_copia_todo_con_su_huella(conn):
    oid = _bano(conn)
    pid = po.presentar(conn, oid, _oficina(conn), 1000, momento=MOMENTO)
    d = po.documento(conn, pid, HOY)
    assert (d["numero"], d["estado"], d["base_cent"], d["cuota_cent"], d["total_cent"]) == \
        ("PO-2027-0001", "presentado", 22600, 2260, 24860)
    assert d["valido_hasta"] == "2027-02-10" and d["validez_dias"] == 30
    assert d["integro"] is True
    texto = d["documento"]
    for trozo in ("PRESUPUESTO PO-2027-0001 · Obra OB-2027-0001", "NIF B00000000", "01 ALICATADOS",
                  "Pared norte: 2,50 × 2,40 (largo × alto) = 6,00",
                  "Hueco de la puerta: -1,00 × 0,80 × 2,00 (uds × largo × alto) = -1,60",
                  "4,40 m² × 40,00 € = 176,00 €", "Base imponible (sin IVA): 226,00 €", "IVA del 10 %: 22,60 €",
                  "Total con IVA: 248,60 €", "cheque nominativo", "hasta el 10/02/2027", "BORRADOR SIN REVISIÓN"):
        assert trozo in texto, trozo
    assert [len(c["lineas"]) for c in d["capitulos"]] == [1, 1]
    assert conn.execute("SELECT estado FROM obra WHERE id = ?", (oid,)).fetchone()[0] == "presupuesto"


def test_presentar_pide_partidas_datos_de_la_empresa_y_validez(conn):
    oid = _obra(conn)
    with pytest.raises(DatoNoValido, match="ninguna partida"):
        po.presentar(conn, oid, _oficina(conn), 1000, momento=MOMENTO)
    oid = _bano(conn)
    for malo in (0, 366, True):
        with pytest.raises(DatoNoValido, match="validez"):
            po.presentar(conn, oid, _oficina(conn), 1000, validez_dias=malo, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="10 % o del 21 %"):
        po.presentar(conn, oid, _oficina(conn), 400, momento=MOMENTO)
    conn.execute("UPDATE centro SET nif = NULL")
    with pytest.raises(DatoNoValido, match="RD 1619/2012, art. 6.1.c y e"):
        po.presentar(conn, oid, _oficina(conn), 1000, momento=MOMENTO)
    # Todo o nada: no quedó nada a medias.
    assert conn.execute("SELECT COUNT(*) FROM obra_presupuesto").fetchone()[0] == 0


def test_otro_tipo_que_el_propuesto_lleva_motivo(conn):
    oid = _bano(conn)
    with pytest.raises(DatoNoValido, match="escribe por qué"):
        po.presentar(conn, oid, _oficina(conn), 2100, momento=MOMENTO)
    pid = po.presentar(conn, oid, _oficina(conn), 2100, motivo_iva="El cliente usará la vivienda como despacho",
                       momento=MOMENTO)
    d = po.documento(conn, pid, HOY)
    assert d["iva_propuesto_bp"] == 1000 and d["tipo_iva_bp"] == 2100
    assert "Tipo de IVA elegido por la empresa: El cliente usará la vivienda como despacho" in d["documento"]
    assert "cheque nominativo" not in d["documento"]  # el aviso del medio de pago es del 10 %
    # La base tampoco deja guardar otro tipo sin motivo (la misma fila con motivo sí entra).
    sql = ("INSERT INTO obra_presupuesto (obra_id, numero, empresa_nombre, empresa_nif, empresa_domicilio,"
           " cliente_nombre, obra_numero, obra_nombre, obra_lugar, base_cent, tipo_iva_bp, cuota_cent, total_cent,"
           " iva_propuesto_bp, iva_motivo, validez_dias, presentado_en, valido_hasta, documento, documento_sha256,"
           " persona_id) VALUES (?, ?, 'x', 'x', 'x', 'x', 'x', 'x', 'x', 100, 2100, 21, 121, 1000, ?, 30,"
           " '2027-01-11T09:00:00', '2027-02-10', 'x', ?, 1)")
    conn.execute(sql, (_obra(conn), "PO-2027-0098", "Motivo escrito", "0" * 64))
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        conn.execute(sql, (_obra(conn), "PO-2027-0099", None, "0" * 64))


def test_presentar_otro_sustituye_al_anterior(conn):
    oid = _bano(conn)
    a = po.presentar(conn, oid, _oficina(conn), 1000, momento=MOMENTO)
    po.anadir_linea(conn, oid, capitulo_id=po.borrador(conn, oid)["capitulos"][0]["id"], descripcion="Remate",
                    unidad="m", mano_obra_cent=500, material_cent=0, maquinaria_cent=0, subcontrata_cent=0,
                    cantidad_mil=3000)
    b = po.presentar(conn, oid, _oficina(conn), 1000, momento=MOMENTO)
    filas = conn.execute("SELECT numero, estado, nota_decision, base_cent FROM obra_presupuesto ORDER BY id").fetchall()
    assert [tuple(f) for f in filas] == [("PO-2027-0001", "sustituido", "Sustituido por PO-2027-0002", 22600),
                                         ("PO-2027-0002", "presentado", None, 24100)]
    assert po.documento(conn, a, HOY)["integro"] and po.documento(conn, b, HOY)["integro"]


def test_lo_presentado_no_cambia_ni_se_borra_y_la_huella_lo_ve(conn):
    oid = _bano(conn)
    pid = po.presentar(conn, oid, _oficina(conn), 1000, momento=MOMENTO)
    for sql in ("UPDATE obra_presupuesto SET total_cent = 1 WHERE id = ?",
                "UPDATE obra_presupuesto SET documento = 'otro' WHERE id = ?",
                "DELETE FROM obra_presupuesto WHERE id = ?",
                "UPDATE obra_presupuesto_capitulo SET nombre = 'x' WHERE presupuesto_id = ?",
                "DELETE FROM obra_presupuesto_capitulo WHERE presupuesto_id = ?"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql, (pid,))
    for sql in ("UPDATE obra_presupuesto_linea SET precio_cent = 1", "DELETE FROM obra_presupuesto_linea",
                "UPDATE obra_presupuesto_medicion SET parcial_mil = 1", "DELETE FROM obra_presupuesto_medicion"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)
    # Una línea añadida a escondidas después se ve: no está en el documento firmado.
    cap = conn.execute("SELECT id FROM obra_presupuesto_capitulo WHERE presupuesto_id = ? AND numero = 1",
                       (pid,)).fetchone()[0]
    conn.execute("INSERT INTO obra_presupuesto_linea (capitulo_id, numero, descripcion, unidad, cantidad_mil,"
                 " precio_cent, importe_cent) VALUES (?, 9, 'Añadida', 'ud', 1000, 0, 0)", (cap,))
    assert po.verificar(conn, pid) is False


# --- Aceptar y rechazar ---------------------------------------------------------------------------------------

def test_aceptar_todo_con_firma_y_la_obra_pasa_a_aceptada(conn):
    oid = _bano(conn)
    pid = po.presentar(conn, oid, _oficina(conn), 1000, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="nombre de quien firma"):
        po.aceptar(conn, pid, _oficina(conn), FIRMA, " ", momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="firma"):
        po.aceptar(conn, pid, _oficina(conn), "no es una imagen", "Cliente Inventado Uno", momento=MOMENTO)
    po.aceptar(conn, pid, _oficina(conn), FIRMA, "Cliente Inventado Uno", momento=MOMENTO)
    d = po.documento(conn, pid, HOY)
    assert (d["estado"], d["aceptado_base_cent"], d["aceptado_total_cent"]) == ("aceptado", 22600, 24860)
    assert d["firma_cliente"].startswith("data:image/png;base64,") and d["integro"]
    assert f"Huella SHA-256 del presupuesto aceptado: {d['documento_sha256']}" in d["aceptacion_documento"]
    assert "(todo el presupuesto)" in d["aceptacion_documento"]
    o = obras.ficha(conn, oid, "recepcion", HOY)
    assert o["estado"] == "aceptada" and o["historia"][-1]["nota"] == "Presupuesto PO-2027-0001 aceptado"
    # Aceptado, el borrador ya no cambia, no se presenta otro y la obra no vuelve a presupuesto.
    lid = po.borrador(conn, oid)["capitulos"][0]["lineas"][0]["id"]
    for hacer in (lambda: po.quitar_linea(conn, lid), lambda: po.nuevo_capitulo(conn, oid, "Pintura"),
                  lambda: po.anadir_medicion(conn, lid, uds_mil=1000),
                  lambda: po.presentar(conn, oid, _oficina(conn), 1000, momento=MOMENTO)):
        with pytest.raises(DatoNoValido, match="aceptado y firmado"):
            hacer()
    with pytest.raises(DatoNoValido, match="no vuelve a presupuesto"):
        obras.cambiar_estado(conn, oid, "presupuesto", _oficina(conn), hoy=HOY, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="aceptado"):
        po.aceptar(conn, pid, _oficina(conn), FIRMA, "Cliente Inventado Uno", momento=MOMENTO)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE obra_presupuesto_capitulo SET aceptado = 0 WHERE presupuesto_id = ?", (pid,))


def test_aceptar_por_capitulos(conn):
    oid = _bano(conn)
    pid = po.presentar(conn, oid, _oficina(conn), 1000, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="ningún capítulo"):
        po.aceptar(conn, pid, _oficina(conn), FIRMA, "Ana Inventada", capitulos=[], momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="Solo se aceptan capítulos"):
        po.aceptar(conn, pid, _oficina(conn), FIRMA, "Ana Inventada", capitulos=[7], momento=MOMENTO)
    po.aceptar(conn, pid, _oficina(conn), FIRMA, "Ana Inventada", autorizado=True, capitulos=[1], momento=MOMENTO)
    d = po.documento(conn, pid, HOY)
    assert [c["aceptado"] for c in d["capitulos"]] == [1, 0]
    assert (d["aceptado_base_cent"], d["aceptado_total_cent"]) == (17600, 19360)
    doc = d["aceptacion_documento"]
    assert "- 01 Alicatados: 176,00 €" in doc and "No acepta (no se hace):\n- 02 Demoliciones: 50,00 €" in doc
    assert "Ana Inventada, en nombre de Cliente Inventado Uno (persona autorizada)" in doc
    assert d["integro"]
    # El jefe de obra ve solo lo aceptado, sin importes.
    jefe = po.para_jefe(conn, oid)
    assert [c["nombre"] for c in jefe["capitulos"]] == ["Alicatados"]
    assert "_cent" not in repr(jefe)


def test_no_se_acepta_caducado_ni_con_la_obra_movida(conn):
    oid = _bano(conn)
    pid = po.presentar(conn, oid, _oficina(conn), 1000, validez_dias=5, momento=MOMENTO)
    assert po.ver(conn, oid, date(2027, 1, 17))["presupuestos"][0]["estado_texto"] == "Caducado"
    with pytest.raises(DatoNoValido, match="valía hasta el 16/01/2027"):
        po.aceptar(conn, pid, _oficina(conn), FIRMA, "Ana", momento=datetime(2027, 1, 17, 10))
    obras.cambiar_estado(conn, oid, "anulada", _oficina(conn), nota="No sigue", hoy=HOY, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="anulada"):
        po.aceptar(conn, pid, _oficina(conn), FIRMA, "Ana", momento=MOMENTO)


def test_rechazar(conn):
    oid = _bano(conn)
    pid = po.presentar(conn, oid, _oficina(conn), 1000, momento=MOMENTO)
    po.rechazar(conn, pid, _oficina(conn), "Le parece caro", momento=MOMENTO)
    v = po.ver(conn, oid, HOY)
    assert v["presupuestos"][0]["estado"] == "rechazado" and v["editable"] is True
    with pytest.raises(DatoNoValido, match="rechazado"):
        po.aceptar(conn, pid, _oficina(conn), FIRMA, "Ana", momento=MOMENTO)
    # Se puede presentar otro.
    assert po.presentar(conn, oid, _oficina(conn), 1000, momento=MOMENTO)


def test_solo_con_la_obra_en_presupuesto(conn):
    oid = _obra(conn)
    obras.cambiar_estado(conn, oid, "aceptada", _oficina(conn), hoy=HOY, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="aceptada"):
        po.nuevo_capitulo(conn, oid, "Pintura")


# --- API y permisos -------------------------------------------------------------------------------------------

def _http(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "reformas", hoy=HOY)
    facturacion.datos_emisor(c, "B00000000", "Calle Inventada 12")
    http = TestClient(app_mod.crear_app(c))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = c.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return c, http, cab


def test_api_presupuesto_de_principio_a_fin(monkeypatch):
    c, api, cab = _http(monkeypatch)
    ofi, jefe = cab["recepcion"], cab["profesional"]
    oid = api.post("/api/clientes/1/obras", headers=ofi, json={
        "nombre": "Reforma de baño", "direccion": "Calle Inventada 3", "tipo": "vivienda_particular",
        "vivienda_terminada": "1998"}).json()["id"]
    pid = api.post("/api/partidas", headers=ofi, json={"codigo": "ALI-1", "capitulo": "Alicatados",
                                                       "descripcion": "Alicatado", "unidad": "m2",
                                                       "mano_obra_cent": 2200, "material_cent": 1800,
                                                       "maquinaria_cent": 0, "subcontrata_cent": 0}).json()["id"]
    r = api.post(f"/api/obras/{oid}/lineas", headers=ofi, json={"partida_id": pid})
    assert r.status_code == 201, r.text
    lid = r.json()["id"]
    r = api.post(f"/api/lineas-obra/{lid}/mediciones", headers=ofi, json={"comentario": "Pared", "largo_mil": 2500,
                                                                         "alto_mil": 2400})
    assert r.status_code == 201 and r.json()["base_cent"] == 24000
    assert r.json()["iva"]["propuesto_bp"] == 2100  # material 18 de 40 €: el 45 % (art. 91.Uno.2.10.º c)
    # El jefe de obra no monta ni presenta, y no ve importes.
    assert api.post(f"/api/obras/{oid}/lineas", headers=jefe, json={"partida_id": pid}).status_code == 403
    assert api.post(f"/api/obras/{oid}/presupuestos", headers=jefe, json={"tipo_iva_bp": 2100}).status_code == 403
    assert api.get(f"/api/obras/{oid}/presupuesto", headers=jefe).json() == {"sin_importes": True, "numero": None,
                                                                             "capitulos": []}
    r = api.post(f"/api/obras/{oid}/presupuestos", headers=ofi, json={"tipo_iva_bp": 2100, "validez_dias": 15})
    assert r.status_code == 201, r.text
    pres = r.json()["id"]
    assert r.json()["documento"]["total_cent"] == 29040 and r.json()["documento"]["valido_hasta"] == "2027-01-26"
    assert api.get(f"/api/presupuestos-obra/{pres}/documento", headers=jefe).status_code == 403
    r = api.post(f"/api/presupuestos-obra/{pres}/aceptar", headers=ofi,
                 json={"firma_png_base64": FIRMA, "firmante_nombre": "Cliente Inventado Uno"})
    assert r.status_code == 200, r.text
    assert r.json()["documento"]["estado"] == "aceptado" and r.json()["editable"] is False
    vista = api.get(f"/api/obras/{oid}/presupuesto", headers=jefe).json()
    assert vista["numero"] == "PO-2027-0001" and vista["capitulos"][0]["lineas"][0]["cantidad_mil"] == 6000
    assert "_cent" not in repr(vista)
    assert api.get(f"/api/obras/{oid}", headers=ofi).json()["estado"] == "aceptada"
    # Deja rastro en los accesos de la ficha del cliente.
    accesos = api.get("/api/clientes/1/accesos", headers=cab["admin"]).json()["accesos"]
    assert any(a["persona"] == "Profesional Uno" for a in accesos)
    c.close()


def test_api_no_existe_en_otros_sectores(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "taller", hoy=HOY)
    http = TestClient(app_mod.crear_app(c))
    p = c.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
    assert http.get("/api/obras/1/presupuesto", headers={"Authorization": "Bearer " + tok}).status_code == 403
    c.close()


# --- Demo -----------------------------------------------------------------------------------------------------

def test_demo_completa_trae_presupuestos_integros():
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "reformas", ahora=datetime(2027, 1, 11, 11, 0))
    estados = {f[0] for f in c.execute("SELECT estado FROM obra_presupuesto")}
    assert {"presentado", "aceptado"} <= estados
    for (pid,) in c.execute("SELECT id FROM obra_presupuesto").fetchall():
        assert po.verificar(c, pid), pid
    # Toda obra aceptada o más allá tiene su presupuesto aceptado, menos la anulada.
    sin = c.execute("SELECT numero FROM obra WHERE estado NOT IN ('presupuesto', 'anulada') AND id NOT IN"
                    " (SELECT obra_id FROM obra_presupuesto WHERE estado = 'aceptado')").fetchall()
    assert sin == []
    # Una a medias: aceptada por capítulos.
    assert c.execute("SELECT COUNT(*) FROM obra_presupuesto_capitulo WHERE aceptado = 0").fetchone()[0] >= 1
