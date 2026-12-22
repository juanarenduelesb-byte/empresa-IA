"""K1 (22/12/2026): el stock de Concesionario (CO4, CO7, CO9 y CO10). Todo inventado: «Coches Ejemplo», matrículas
0000 XXA y siguientes, bastidores INVENTADO…, NIF 00000000T y B00000000.

Normas (copia del BOE en `servicios/oficios/concesionario/normativa.md`): Ley 37/1992, arts. 135 a 139; RDLeg 1/1993,
art. 45.I.B).17.
"""

import base64
import json
import sqlite3
from datetime import date, datetime
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import coches, db, demo, perfiles
from centros import coches_cuentas as cuentas
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

HOY = date(2027, 1, 11)
AHORA = datetime(2027, 1, 11, 9, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
NORMATIVA = Path(__file__).resolve().parents[2] / "servicios" / "oficios" / "concesionario" / "normativa.md"


def compra(**extra):
    return {"fecha": "2026-12-01", "canal": "subasta", "tributacion": "rebu", "vendedor_nombre": "Subastas Ejemplo SL",
            "vendedor_nif": "B00000000", "documento_numero": "SUB-001", "precio_cent": 800_000, **extra}


def coche(**extra):
    return {"matricula": "0000 XXA", "marca": "Marca Ejemplo", "modelo": "Uno", "km": 90_000, **extra}


def gasto(**extra):
    return {"tipo": "taller", "concepto": "Frenos y revisión", "fecha": "2026-12-10", "base_cent": 40_000,
            "iva_cent": 8_400, **extra}


# --- Las cuentas (art. 137.Uno) -----------------------------------------------------------------------------------

def test_rebu_la_base_es_el_margen_sin_su_iva():
    # Compra 8.000 €, venta 10.420 €: margen 2.420 €, base 2.000 €, cuota 420 €.
    r = cuentas.iva_de_la_venta("rebu", 1_042_000, 800_000)
    assert r == {"margen_cent": 242_000, "base_cent": 200_000, "cuota_cent": 42_000}


def test_general_el_iva_va_por_todo_el_precio():
    r = cuentas.iva_de_la_venta("general", 1_210_000, 800_000)
    assert (r["base_cent"], r["cuota_cent"], r["margen_cent"]) == (1_000_000, 210_000, None)


@pytest.mark.parametrize("venta", [800_000, 799_999, 1])
def test_rebu_sin_margen_no_hay_base_ni_cuota_y_no_sale_negativa(venta):
    r = cuentas.iva_de_la_venta("rebu", venta, 800_000)
    assert (r["base_cent"], r["cuota_cent"]) == (0, 0) and r["margen_cent"] == venta - 800_000


def test_los_gastos_no_bajan_el_iva_del_rebu_pero_si_el_beneficio():
    sin = cuentas.resultado("rebu", 1_042_000, 800_000, 0, 0)
    con = cuentas.resultado("rebu", 1_042_000, 800_000, 0, 150_000)
    assert sin["iva_venta_cent"] == con["iva_venta_cent"] == 42_000
    assert (sin["margen_neto_cent"], con["margen_neto_cent"]) == (200_000, 50_000)


def test_general_recupera_el_iva_de_la_compra_y_rebu_no():
    # Compra 9.680 € con 1.680 € de IVA; venta 12.100 €.
    g = cuentas.resultado("general", 1_210_000, 968_000, 168_000, 0)
    assert (g["coste_compra_cent"], g["margen_neto_cent"]) == (800_000, 200_000)
    # Aunque se diga que la compra llevaba IVA, en REBU no se deduce (art. 139).
    assert cuentas.resultado("rebu", 1_210_000, 968_000, 168_000, 0)["iva_compra_deducible_cent"] == 0


# --- Qué régimen cabe (arts. 135 y 136) ---------------------------------------------------------------------------

@pytest.mark.parametrize("trib,letra", [("particular", "a)"), ("franquicia", "b)"), ("exenta", "c)"), ("rebu", "d)")])
def test_las_cuatro_compras_del_135_admiten_rebu(trib, letra):
    r = cuentas.regimen_que_cabe(trib, 800_000, 0, False)
    assert r["regimen"] == "rebu" and r["norma"].endswith(letra) and r["puede_general"]


def test_comprado_con_iva_desglosado_va_en_general_y_lo_de_fuera_no_se_factura():
    assert cuentas.regimen_que_cabe("iva", 800_000, 0, False)["regimen"] == "general"
    assert cuentas.regimen_que_cabe("fuera", 800_000, 0, False)["regimen"] is None


def test_136_la_puesta_a_punto_mas_cara_que_la_compra_quita_el_rebu():
    assert cuentas.regimen_que_cabe("particular", 100_000, 100_000, False)["regimen"] == "rebu"  # «exceda»: igual, no
    r = cuentas.regimen_que_cabe("particular", 100_000, 100_001, False)
    assert r["regimen"] == "general" and "136.Uno.1.º b)" in r["norma"]
    assert "80 %" in cuentas.regimen_que_cabe("particular", 100_000, 80_000, False)["avisos"][0]


def test_136_el_coche_usado_por_la_casa_no_va_en_rebu():
    r = cuentas.regimen_que_cabe("particular", 800_000, 0, True)
    assert r["regimen"] == "general" and "136" in r["norma"]


def test_la_norma_que_se_cita_esta_copiada():
    n = " ".join(NORMATIVA.read_text(encoding="utf-8").split())
    for frase in ("constituida por el margen de beneficio de cada operación",
                  "cuando su coste exceda del precio de adquisición",
                  "no podrán consignar separadamente la cuota repercutida",
                  "dentro del año siguiente a la fecha de su adquisición"):
        assert frase in n


# --- Alta, compra, gastos y precio --------------------------------------------------------------------------------

def test_alta_con_su_compra_y_coste_real(conn):
    cid = coches.crear(conn, coche(precio_cent=1_042_000, estado="a_la_venta"), compra(), 1, AHORA)
    coches.apuntar_gasto(conn, cid, gasto(), 1, AHORA)
    coches.apuntar_gasto(conn, cid, gasto(tipo="transporte", concepto="Grúa", base_cent=20_000, iva_cent=4_200), 1,
                         AHORA)
    v = coches.ficha(conn, cid, HOY)
    assert (v["referencia"], v["matricula"], v["dias_en_stock"]) == ("C2027-0001", "0000XXA", 41)
    assert v["coste_cent"] == 860_000  # 8.000 + 400 + 200, sin el IVA de los gastos
    assert v["resultado"]["margen_neto_cent"] == 1_042_000 - 42_000 - 860_000


def test_alta_todo_o_nada_y_repetidos(conn):
    with pytest.raises(DatoNoValido, match="factura o del contrato"):
        coches.crear(conn, coche(), compra(documento_numero=" "), 1, AHORA)
    assert conn.execute("SELECT COUNT(*) FROM coche").fetchone()[0] == 0
    coches.crear(conn, coche(), compra(), 1, AHORA)
    with pytest.raises(DatoNoValido, match="C2027-0001"):
        coches.crear(conn, coche(matricula="0000-xxa"), compra(), 1, AHORA)
    with pytest.raises(DatoNoValido, match="matrícula o el bastidor"):
        coches.crear(conn, coche(matricula=None), compra(), 1, AHORA)
    with pytest.raises(DatoNoValido, match="escribe el precio"):
        coches.crear(conn, coche(matricula="0001 XXA", estado="a_la_venta"), compra(), 1, AHORA)


def test_el_iva_de_la_compra_tiene_que_cuadrar(conn):
    ok = coches.crear(conn, coche(), compra(tributacion="iva", precio_cent=968_000, iva_cent=168_000), 1, AHORA)
    assert coches.regimen(conn, ok)["regimen"] == "general"
    assert coches.ficha(conn, ok, HOY)["coste_cent"] == 800_000
    with pytest.raises(DatoNoValido, match="1.680,00"):
        coches.crear(conn, coche(matricula="0002XXA"), compra(tributacion="iva", precio_cent=968_000,
                                                              iva_cent=203_280), 1, AHORA)
    with pytest.raises(DatoNoValido, match="desglosado"):
        coches.crear(conn, coche(matricula="0002XXA"), compra(iva_cent=100), 1, AHORA)


def test_corregir_la_compra_pide_motivo_y_guarda_la_anterior(conn):
    cid = coches.crear(conn, coche(), compra(), 1, AHORA)
    with pytest.raises(DatoNoValido, match="motivo"):
        coches.apuntar_compra(conn, cid, compra(precio_cent=810_000), 1, AHORA)
    coches.apuntar_compra(conn, cid, compra(precio_cent=810_000, motivo="La factura decía otra cosa"), 1, AHORA)
    v = coches.ficha(conn, cid, HOY)
    assert [x["precio_cent"] for x in v["compras"]] == [810_000, 800_000] and v["compra"]["precio_cent"] == 810_000


def test_la_base_no_deja_cambiar_ni_borrar_lo_apuntado(conn):
    cid = coches.crear(conn, coche(precio_cent=900_000), compra(), 1, AHORA)
    coches.apuntar_gasto(conn, cid, gasto(), 1, AHORA)
    coches.apuntar_documento(conn, cid, {"tipo": "permiso", "fecha": "2026-12-01"}, 1, None, AHORA)
    for tabla, campo in (("coche_compra", "precio_cent = 1"), ("coche_gasto", "base_cent = 1"),
                         ("coche_precio", "precio_cent = 1"), ("coche_documento", "fecha = '2020-01-01'")):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(f"UPDATE {tabla} SET {campo}")
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(f"DELETE FROM {tabla}")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM coche")


def test_un_gasto_se_anula_una_vez_y_deja_de_contar(conn):
    cid = coches.crear(conn, coche(), compra(precio_cent=100_000), 1, AHORA)
    gid = coches.apuntar_gasto(conn, cid, gasto(base_cent=100_100, iva_cent=0), 1, AHORA)
    assert coches.regimen(conn, cid)["regimen"] == "general"  # art. 136.Uno.1.º b)
    coches.anular_gasto(conn, gid, "Era de otro coche", 1, AHORA)
    assert coches.regimen(conn, cid)["regimen"] == "rebu" and coches.ficha(conn, cid, HOY)["coste_cent"] == 100_000
    with pytest.raises(DatoNoValido, match="ya está anulado"):
        coches.anular_gasto(conn, gid, "Otra vez", 1, AHORA)


def test_solo_el_taller_cuenta_como_renovacion(conn):
    cid = coches.crear(conn, coche(), compra(precio_cent=100_000), 1, AHORA)
    coches.apuntar_gasto(conn, cid, gasto(tipo="transporte", base_cent=500_000, iva_cent=0), 1, AHORA)
    assert coches.regimen(conn, cid)["regimen"] == "rebu"


def test_el_precio_guarda_cuanto_se_ha_bajado(conn):
    cid = coches.crear(conn, coche(precio_cent=1_000_000), compra(), 1, AHORA)
    coches.poner_precio(conn, cid, 1_000_000, 1, AHORA)  # el mismo: no repite
    coches.poner_precio(conn, cid, 950_000, 1, AHORA)
    assert [p["precio_cent"] for p in coches.ficha(conn, cid, HOY)["precios"]] == [950_000, 1_000_000]


def test_estados_a_mano(conn):
    cid = coches.crear(conn, coche(), compra(), 1, AHORA)
    with pytest.raises(DatoNoValido, match="precio"):
        coches.mover(conn, cid, "a_la_venta")
    for e in ("reservado", "vendido"):
        with pytest.raises(DatoNoValido, match="propio botón"):
            coches.mover(conn, cid, e)
    with pytest.raises(DatoNoValido, match="motivo"):
        coches.mover(conn, cid, "baja")
    coches.mover(conn, cid, "baja", "Devuelto a la subasta")
    assert coches.lista(conn, "stock", hoy=HOY) == [] and len(coches.lista(conn, "baja", hoy=HOY)) == 1
    with pytest.raises(DatoNoValido):
        coches.cambiar(conn, cid, {"color": "rojo"}, HOY)
    coches.mover(conn, cid, "preparacion")  # vuelve si fue un error
    assert coches.ficha(conn, cid, HOY)["baja_motivo"] is None


def test_fechas_futuras_no(conn):
    with pytest.raises(DatoNoValido, match="todavía no ha llegado"):
        coches.crear(conn, coche(), compra(fecha="2027-01-12"), 1, AHORA)


# --- El año para vender (CO9) y los papeles (CO10) ----------------------------------------------------------------

@pytest.mark.parametrize("fecha,estado", [("2026-01-10", "pasado"), ("2026-01-11", "pronto"), ("2026-03-12", "pronto"),
                                          ("2026-03-13", "bien")])
def test_anio_para_vender_de_fecha_a_fecha(conn, fecha, estado):
    cid = coches.crear(conn, coche(), compra(fecha=fecha, tributacion="particular", canal="particular"), 1, AHORA)
    a = coches.ficha(conn, cid, HOY)["anio"]
    assert a["estado"] == estado and "45.I.B).17" in a["motivos"][0]


def test_anio_bisiesto_y_sin_itp_si_no_es_de_un_particular(conn):
    assert coches.un_anio_despues(date(2028, 2, 29)) == date(2029, 2, 28)
    cid = coches.crear(conn, coche(), compra(), 1, AHORA)
    assert not any("ITP" in m for m in coches.ficha(conn, cid, HOY)["anio"]["motivos"])


def test_papeles_que_faltan_y_la_itv_caducada(conn):
    cid = coches.crear(conn, coche(), compra(), 1, AHORA)
    assert len(coches.papeles(conn, cid, HOY)["faltan"]) == 5
    with pytest.raises(DatoNoValido, match="hasta cuándo"):
        coches.apuntar_documento(conn, cid, {"tipo": "itv", "fecha": "2026-01-01"}, 1, None, AHORA)
    did = coches.apuntar_documento(conn, cid, {"tipo": "itv", "fecha": "2026-01-01", "caduca": "2027-01-10"}, 1, None,
                                   AHORA)
    assert "ITV (caducada)" in coches.papeles(conn, cid, HOY)["faltan"]
    coches.retirar_documento(conn, did, "Hay una nueva", 1, AHORA)
    coches.apuntar_documento(conn, cid, {"tipo": "itv", "fecha": "2027-01-10", "caduca": "2028-01-10"}, 1, None, AHORA)
    assert not any("ITV" in x for x in coches.papeles(conn, cid, HOY)["faltan"])


def test_papel_con_archivo_por_su_huella(conn, tmp_path):
    cid = coches.crear(conn, coche(), compra(), 1, AHORA)
    pdf = base64.b64encode(b"%PDF-1.4 inventado").decode()
    did = coches.apuntar_documento(conn, cid, {"tipo": "compra", "fecha": "2026-12-01", "contenido_base64": pdf}, 1,
                                   tmp_path, AHORA)
    assert coches.leer_documento(conn, tmp_path, did)[1] == b"%PDF-1.4 inventado"
    with pytest.raises(DatoNoValido, match="PDF"):
        coches.apuntar_documento(conn, cid, {"tipo": "otro", "fecha": "2026-12-01",
                                             "contenido_base64": base64.b64encode(b"<html>").decode()}, 1, tmp_path,
                                 AHORA)
    otro = coches.apuntar_documento(conn, cid, {"tipo": "permiso", "fecha": "2026-12-01"}, 1, None, AHORA)
    with pytest.raises(NoEncontrado, match="sin archivo"):
        coches.leer_documento(conn, tmp_path, otro)


def test_lista_los_que_mas_dias_llevan_primero_y_busca(conn):
    coches.crear(conn, coche(), compra(), 1, AHORA)
    coches.crear(conn, coche(matricula="0003XXA", modelo="Dos", precio_cent=900_000, estado="a_la_venta"),
                 compra(fecha="2026-09-01"), 1, AHORA)
    lista = coches.lista(conn, hoy=HOY)
    assert [c["modelo"] for c in lista] == ["Dos", "Uno"] and lista[0]["parado"] and not lista[1]["parado"]
    assert [c["modelo"] for c in coches.lista(conn, texto="0003 x", hoy=HOY)] == ["Dos"]
    r = coches.resumen_stock(lista)
    assert (r["coches"], r["coste_cent"], r["parados"], r["sin_precio"]) == (2, 1_600_000, 1, 1)


# --- Perfil y API: quién ve qué -----------------------------------------------------------------------------------

def test_perfil_preparado(con_concesionario):
    p = perfiles.cargar("concesionario")
    assert p.familia == "oficios" and "coches" in p.modulos
    assert p.roles.model_dump() == {"admin": "Dueño", "recepcion": "Administración", "profesional": "Comercial"}


@pytest.fixture
def api(monkeypatch, tmp_path, con_concesionario):
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "concesionario", hoy=HOY)
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path / "archivos"))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    yield http, cab, conn
    conn.close()


def _alta(http, cab, **extra):
    r = http.post("/api/coches", headers=cab["recepcion"], json={**coche(precio_cent=1_042_000, estado="a_la_venta"),
                                                                  "compra": compra(), **extra})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_api_de_principio_a_fin(api):
    http, cab, _ = api
    cid = _alta(http, cab)
    ofi = cab["recepcion"]
    r = http.post(f"/api/coches/{cid}/gastos", headers=ofi, json=gasto())
    assert r.status_code == 201 and r.json()["coste_cent"] == 840_000
    gid = r.json()["gastos"][0]["id"]
    assert http.post(f"/api/coches/gastos/{gid}/anular", headers=ofi, json={"motivo": "Era de otro"}).json()[
        "coste_cent"] == 800_000
    pdf = base64.b64encode(b"%PDF-1.4 inventado").decode()
    r = http.post(f"/api/coches/{cid}/papeles", headers=ofi, json={"tipo": "compra", "fecha": "2026-12-01",
                                                                    "contenido_base64": pdf})
    did = r.json()["documentos_detalle"][0]["id"]
    r = http.get(f"/api/coches/papeles/{did}/archivo", headers=ofi)
    assert r.content == b"%PDF-1.4 inventado" and r.headers["content-type"] == "application/pdf"
    assert http.patch(f"/api/coches/{cid}", headers=ofi, json={"color": "Azul"}).json()["color"] == "Azul"
    assert http.post(f"/api/coches/{cid}/precio", headers=ofi, json={"precio_cent": 990_000}).json()[
        "precio_cent"] == 990_000
    assert http.post(f"/api/coches/{cid}/estado", headers=ofi, json={"estado": "preparacion"}).json()[
        "estado_texto"] == "En preparación"
    r = http.post(f"/api/coches/{cid}/compra", headers=ofi, json=compra(precio_cent=790_000, motivo="Descuento"))
    assert r.json()["compra"]["precio_cent"] == 790_000


def test_api_el_comercial_ve_el_stock_sin_compra_gastos_ni_margen(api):
    http, cab, _ = api
    cid = _alta(http, cab, compra=compra(precio_cent=812_345, vendedor_nombre="Vendedor Secreto Inventado"))
    http.post(f"/api/coches/{cid}/gastos", headers=cab["recepcion"], json=gasto(base_cent=43_210))
    com = cab["profesional"]
    for ruta in ("/api/coches", f"/api/coches/{cid}", "/api/hoy", "/api/catalogo"):
        r = http.get(ruta, headers=com)
        assert r.status_code == 200, ruta
        for secreto in ("812345", "43210", "855555", "Vendedor Secreto", "margen_", "coste_cent"):
            assert secreto not in r.text, (ruta, secreto)
    v = http.get(f"/api/coches/{cid}", headers=com).json()
    assert v["precio_cent"] == 1_042_000 and v["papeles"]["faltan"]
    # Control: administración sí lo ve, así que la prueba busca lo que de verdad está.
    assert "812345" in http.get(f"/api/coches/{cid}", headers=cab["recepcion"]).text


def test_api_el_comercial_no_escribe(api):
    http, cab, conn = api
    cid = _alta(http, cab)
    did = coches.apuntar_documento(conn, cid, {"tipo": "permiso", "fecha": "2026-12-01"}, 1, None, AHORA)
    com = cab["profesional"]
    intentos = [("post", "/api/coches", {**coche(matricula="0009XXA"), "compra": compra()}),
                ("patch", f"/api/coches/{cid}", {"color": "Rojo"}),
                ("post", f"/api/coches/{cid}/estado", {"estado": "preparacion"}),
                ("post", f"/api/coches/{cid}/compra", compra(motivo="Porque sí")),
                ("post", f"/api/coches/{cid}/precio", {"precio_cent": 1}),
                ("post", f"/api/coches/{cid}/gastos", gasto()),
                ("post", "/api/coches/gastos/1/anular", {"motivo": "Porque sí"}),
                ("post", f"/api/coches/{cid}/papeles", {"tipo": "permiso", "fecha": "2026-12-01"}),
                ("post", f"/api/coches/papeles/{did}/retirar", {"motivo": "Porque sí"})]
    for metodo, ruta, cuerpo in intentos:
        assert getattr(http, metodo)(ruta, headers=com, json=cuerpo).status_code == 403, ruta
    assert http.get(f"/api/coches/papeles/{did}/archivo", headers=com).status_code == 403


def test_api_sin_el_modulo_no_hay_coches(conn):
    http = TestClient(app_mod.crear_app(db_hilos := db.abrir(":memory:", hilos=True)))
    demo.crear_demo(db_hilos, "peluqueria", hoy=HOY)
    p = db_hilos.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
    assert http.get("/api/coches", headers={"Authorization": "Bearer " + tok}).status_code == 403
    assert http.get("/api/coches").status_code == 401


def test_el_perfil_preparado_y_el_activo_no_se_separan():
    preparado = Path(__file__).resolve().parents[2] / "servicios" / "oficios" / "concesionario" / "perfil.json"
    activo = perfiles.CARPETA_PERFILES / "concesionario.json"
    if preparado.exists() and activo.exists():
        assert json.loads(preparado.read_text(encoding="utf-8")) == json.loads(activo.read_text(encoding="utf-8"))
