"""GT2 (24/12/2026): los gastos de un autónomo con su proveedor (GE8; D-062, propuesta).

Se comprueba la cuota de cada IVA y el margen del redondeo; que la misma factura dos veces avisa; que corregir
conserva el número de recepción y el justificante, y no borra; que el NIF de un proveedor no cambia sin querer; lo que
le falta al justificante; que nada se puede tocar por detrás; el justificante por su huella y en la exportación; y
quién entra. Todo inventado.
"""

import base64
import io
import sqlite3
import zipfile
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import db, demo, exportar
from centros import gestion_gasto as gg
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

HOY = date(2027, 1, 20)
AHORA = datetime(2027, 1, 20, 9, 0)
PDF = b"%PDF-1.4 factura inventada"
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def conn(con_gestion):
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "gestion", hoy=HOY)
    yield c
    c.close()


def gasto(c, **k):
    datos = {"proveedor": "Almacén Inventado", "nif": "B-00000000", "numero": "A/123", "fecha": "2027-01-15",
             "categoria": "material", "lineas": [{"tipo_bp": 2100, "base_cent": 10000}], **k}
    return gg.apuntar(c, 1, momento=AHORA, **datos)


def test_varios_iva_y_retencion(conn):
    g = gg.ver(conn, gasto(conn, retencion_bp=1500, lineas=[
        {"tipo_bp": 1000, "base_cent": 5555}, {"tipo_bp": 2100, "base_cent": 10001}, {"tipo_bp": 0, "base_cent": 200}]))
    # 100,01 × 21 % = 21,00; 55,55 × 10 % = 5,56 (5,555); base 157,56; 15 % = 23,63 (23,634).
    assert [(x["tipo_bp"], x["base_cent"], x["cuota_cent"]) for x in g["iva"]] == [
        (2100, 10001, 2100), (1000, 5555, 556), (0, 200, 0)]
    assert (g["base_cent"], g["cuota_cent"], g["total_cent"]) == (15756, 2656, 18412)
    assert g["retencion_cent"] == 2363 and g["a_pagar_cent"] == 16049
    assert g["recepcion"] == "G2027-0001" and g["proveedor_nif"] == "B00000000" and g["vencimiento"] == "2027-01-15"


def test_la_cuota_se_copia_del_papel_con_un_margen_de_centimos(conn):
    g = gg.ver(conn, gasto(conn, lineas=[{"tipo_bp": 2100, "base_cent": 10000, "cuota_cent": 2105}]))
    assert g["cuota_cent"] == 2105
    for linea in ({"tipo_bp": 2100, "base_cent": 10000, "cuota_cent": 2106}, {"tipo_bp": 0, "base_cent": 100,
                                                                              "cuota_cent": 1}):
        with pytest.raises(DatoNoValido, match="revisa lo que has copiado|no lleva cuota"):
            gasto(conn, numero="X", lineas=[linea])


@pytest.mark.parametrize("numero", ["A/123", "a-123", " A 123 "])
def test_la_misma_factura_dos_veces_avisa(conn, numero):
    gasto(conn)
    with pytest.raises(DatoNoValido, match="parece el mismo: G2027-0001"):
        gasto(conn, proveedor="ALMACÉN inventado", numero=numero, fecha="2027-01-16")
    assert gg.ver(conn, gasto(conn, numero=numero, es_otra=True))["recepcion"] == "G2027-0002"
    with pytest.raises(DatoNoValido, match="parece el mismo"):  # otro nombre, pero el mismo NIF
        gasto(conn, proveedor="Almacen Inventado SL", numero=numero)
    gasto(conn, proveedor="Otro almacén", nif=None, numero=numero)  # el mismo número de otro proveedor, sí


def test_sin_numero_se_mira_el_dia_y_el_total(conn):
    gasto(conn, numero=None)
    with pytest.raises(DatoNoValido, match="parece el mismo"):
        gasto(conn, numero=None)
    gasto(conn, numero=None, fecha="2027-01-16")


def test_corregir_conserva_el_numero_y_el_justificante_y_no_borra(conn, tmp_path):
    uno = gasto(conn, adjunto_base64=base64.b64encode(PDF).decode(), carpeta=tmp_path)
    dos = gasto(conn, corrige_id=uno, lineas=[{"tipo_bp": 2100, "base_cent": 20000}])
    a, b = gg.ver(conn, uno), gg.ver(conn, dos)
    assert a["motivo"] == "Corregido" and b["recepcion"] == a["recepcion"] == "G2027-0001"
    assert gg.justificante(conn, tmp_path, dos) == ("G2027-0001.pdf", "application/pdf", PDF)
    r = gg.lista(conn, "2027-01-01", "2027-01-31")
    assert [g["id"] for g in r["gastos"]] == [dos] and r["totales"]["base_cent"] == 20000
    assert len(gg.lista(conn, "2027-01-01", "2027-01-31", anulados=True)["gastos"]) == 2
    with pytest.raises(DatoNoValido, match="ya está anulado o corregido"):
        gasto(conn, corrige_id=uno)
    gg.anular(conn, dos, 1, "No era mía", AHORA)
    assert gg.lista(conn, "2027-01-01", "2027-01-31")["totales"]["numero"] == 0
    assert gg.ver(conn, gasto(conn))["recepcion"] == "G2027-0002"  # el número anulado no se vuelve a usar


def test_si_la_correccion_falla_el_gasto_sigue_como_estaba(conn):
    uno, _ = gasto(conn), gasto(conn, numero="B-1")
    with pytest.raises(DatoNoValido, match="parece el mismo"):
        gasto(conn, corrige_id=uno, numero="B1")
    assert gg.ver(conn, uno)["anulado_en"] is None


def test_el_nif_del_proveedor_no_cambia_sin_querer(conn):
    gasto(conn, nif=None)
    assert gg.lista(conn, "2027-01-01", "2027-01-31")["gastos"][0]["falta"] == ["el NIF", "el justificante"]
    gasto(conn, numero="2")  # ahora sí lo dice
    with pytest.raises(DatoNoValido, match="tiene apuntado el NIF B00000000"):
        gasto(conn, numero="3", nif="B11111111")
    pid = gg.proveedores(conn)[0]["id"]
    gg.cambiar_nif(conn, pid, "b 11111111")
    assert gg.ver(conn, gasto(conn, numero="3", nif="B11111111"))["proveedor_nif"] == "B11111111"
    assert gg.ver(conn, 2)["proveedor_nif"] == "B00000000"  # lo apuntado se queda como estaba
    with pytest.raises(NoEncontrado):
        gg.cambiar_nif(conn, 999, "B11111111")


def test_lo_que_falta_y_los_filtros(conn):
    gasto(conn)
    gasto(conn, proveedor="Tesorería", nif=None, numero=None, categoria="autonomos",
          lineas=[{"tipo_bp": 0, "base_cent": 30000}])
    r = gg.lista(conn, "2027-01-01", "2027-01-31", q="tesor")
    assert [g["falta"] for g in r["gastos"]] == [["el justificante"]]  # una cuota no trae factura
    assert r["totales"]["numero"] == 2 and r["por_categoria"][0]["categoria"] == "autonomos"
    assert len(gg.lista(conn, "2027-01-01", "2027-01-31", categoria="material")["gastos"]) == 1
    assert gg.lista(conn, "2026-01-01", "2026-12-31")["gastos"] == []


@pytest.mark.parametrize("cambio, error", [
    ({"fecha": "2027-01-21"}, "posterior a hoy"), ({"fecha": "2019-01-01"}, "seis años"),
    ({"fecha": "ayer"}, "no es una"),
    ({"fecha_operacion": "2027-01-21"}, "posterior a hoy"), ({"fecha_operacion": "1999-01-01"}, "seis años"),
    ({"vencimiento": "2027-01-14"}, "anterior a la factura"), ({"categoria": "yate"}, "categoría"),
    ({"lineas": []}, "base"), ({"lineas": [{"tipo_bp": 500, "base_cent": 1}]}, "21, del 10"),
    ({"lineas": [{"tipo_bp": 2100, "base_cent": 1}] * 2}, "dos veces"), ({"retencion_bp": 5001}, "0 a 50"),
    ({"proveedor": " "}, "proveedor"), ({"nif": "B<script>"}, "letras y números")])
def test_datos_que_no_valen(conn, cambio, error):
    with pytest.raises(DatoNoValido, match=error):
        gasto(conn, **cambio)
    assert not conn.execute("SELECT 1 FROM gestion_gasto").fetchone()


def test_no_cambia_ni_por_la_base(conn):
    gid = gasto(conn)
    for sql in ("UPDATE gestion_gasto SET total_cent = 1, base_cent = 1, cuota_cent = 0", "DELETE FROM gestion_gasto",
                "UPDATE gestion_gasto_iva SET cuota_cent = 0", "DELETE FROM gestion_gasto_iva",
                f"INSERT INTO gestion_gasto_iva VALUES ({gid}, 1000, 100, 10)"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)


def test_por_la_api_con_justificante_y_exportacion(conn, tmp_path, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    cab = {}
    for rol in ("admin", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    cuerpo = {"proveedor": "Almacén Inventado", "nif": "B00000000", "numero": "7", "fecha": "2027-01-15",
              "categoria": "material", "lineas": [{"tipo_bp": 2100, "base_cent": 10000}],
              "adjunto_base64": base64.b64encode(PDF).decode()}
    assert http.post("/api/gastos-gestion", headers=cab["profesional"], json=cuerpo).status_code == 403
    r = http.post("/api/gastos-gestion", headers=cab["admin"], json=cuerpo)
    assert r.status_code == 201 and r.json()["tiene_justificante"] and r.json()["falta"] == []
    gid = r.json()["id"]
    r = http.get(f"/api/gastos-gestion/{gid}/justificante", headers=cab["admin"])
    assert r.content == PDF and r.headers["cache-control"] == "no-store"
    assert "attachment" in r.headers["content-disposition"]
    assert http.get(f"/api/gastos-gestion/{gid}/justificante", headers=cab["profesional"]).status_code == 403
    r = http.post(f"/api/gastos-gestion/{gid}/corregir", headers=cab["admin"],
                  json={**cuerpo, "adjunto_base64": None, "numero": "8"})
    assert r.status_code == 201 and r.json()["tiene_justificante"]
    r = http.post(f"/api/gastos-gestion/{r.json()['id']}/anular", headers=cab["admin"], json={"motivo": "Repetido"})
    assert r.json()["motivo"] == "Repetido"
    r = http.get("/api/gastos-gestion?desde=2027-01-01&hasta=2027-01-31", headers=cab["admin"]).json()
    assert r["gastos"] == [] and r["puede_adjuntar"] and r["proveedores"][0]["nif"] == "B00000000"
    # La exportación lleva el justificante aunque el gasto esté anulado.
    z = zipfile.ZipFile(io.BytesIO(exportar.exportar(conn, 1, tmp_path)[1]))
    assert any(z.read(n) == PDF for n in z.namelist() if n.startswith("archivos/"))
