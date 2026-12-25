"""E3 (25/12/2026): la bandeja de facturas de proveedores (FA1 a FA4, LI1 a LI4; D-066, propuesta).

Se comprueba que cada documento entra una vez, arrastrado o desde la carpeta vigilada, sin tocar lo que hay en ella;
que nada se apunta sin una persona y sin cuadrar con el total del papel; que lo que devuelve un lector (simulado) solo
rellena, y si no tiene la forma pedida se tira; que sin lector lo dice; que lo decidido no cambia; el ZIP para la
gestoría; y quién entra. Todo inventado.
"""

import base64
import io
import os
import sqlite3
import zipfile
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import db, demo, perfiles
from centros import facturas_recibidas as fr
from centros import gestion_cuentas as gc
from centros import gestion_gasto as gg
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

HOY = date(2027, 1, 20)
AHORA = datetime(2027, 1, 20, 9, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
PNG = b"\x89PNG\r\n\x1a\n"
GASTO = {"proveedor": "Almacén Inventado", "nif": "B00000000", "numero": "A-1", "fecha": "2027-01-10",
         "categoria": "material", "lineas": [{"tipo_bp": 2100, "base_cent": 10000, "cuota_cent": 2100}]}


@pytest.fixture
def conn(con_gestion):
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "gestion", hoy=HOY)
    yield c
    c.close()


@pytest.fixture
def carpeta(tmp_path):
    c = tmp_path / "archivos"
    c.mkdir()
    return c


def b64(contenido):
    return base64.b64encode(contenido).decode("ascii")


def deja(ruta, contenido):
    """Un archivo que lleva un rato en la carpeta."""
    ruta.write_bytes(contenido)
    os.utime(ruta, (1_700_000_000, 1_700_000_000))


def sube(c, carpeta, contenido=PNG + b"uno", nombre="uno.png"):
    return fr.subir(c, carpeta, b64(contenido), nombre, 1, AHORA)


# --- Entrar --------------------------------------------------------------------------------------------------------

def test_el_mismo_documento_entra_una_vez(conn, carpeta):
    fid = sube(conn, carpeta)
    with pytest.raises(DatoNoValido, match=r"ya entró \(«uno.png»\) y está por revisar"):
        sube(conn, carpeta, nombre="otro-nombre.png")
    fr.apuntar(conn, carpeta, fid, 1, 12100, dict(GASTO), AHORA)
    with pytest.raises(DatoNoValido, match="ya es el gasto G2027-0001"):
        sube(conn, carpeta)


@pytest.mark.parametrize("contenido, error", [
    (b"<?xml version='1.0'?><Factura/>", "factura electrónica"), (b"\xef\xbb\xbf<Factura/>", "factura electrónica"),
    (b"MZ programa", "PDF o como foto"), (b"", "vacío")])
def test_lo_que_no_entra(conn, carpeta, contenido, error):
    with pytest.raises(DatoNoValido, match=error):
        sube(conn, carpeta, contenido)
    assert fr.bandeja(conn)["pendientes"] == []


def test_la_carpeta_vigilada_trae_lo_nuevo_y_no_toca_nada(conn, carpeta, tmp_path):
    assert fr.mirar_carpeta(conn, carpeta, AHORA) == {"nuevas": 0, "sin_leer": [], "aviso": None}  # la crea
    v = fr.donde(carpeta)
    assert v == tmp_path / "facturas-por-revisar"
    deja(v / "luz.pdf", b"%PDF-1.4 luz")
    deja(v / "copia de luz.pdf", b"%PDF-1.4 luz")
    deja(v / "nota.txt", b"no es una factura")
    (v / ".oculto.pdf").write_bytes(b"%PDF-1.4 oculto")
    (v / "dentro").mkdir()
    (v / "dentro" / "otra.pdf").write_bytes(b"%PDF-1.4 otra")
    fuera = tmp_path / "privado.pdf"
    fuera.write_bytes(b"%PDF-1.4 privado")
    (v / "enlace.pdf").symlink_to(fuera)
    antes = sorted(p.name for p in v.rglob("*"))
    assert fr.mirar_carpeta(conn, carpeta, AHORA) == {"nuevas": 1, "sin_leer": ["nota.txt"], "aviso": None}
    assert fr.mirar_carpeta(conn, carpeta, AHORA)["nuevas"] == 0
    assert sorted(p.name for p in v.rglob("*")) == antes
    p = fr.bandeja(conn)["pendientes"]
    assert [(x["nombre"], x["origen"]) for x in p] == [("copia de luz.pdf", "carpeta")]
    fr.descartar(conn, p[0]["id"], 1, "Repetida", AHORA)
    assert fr.mirar_carpeta(conn, carpeta, AHORA)["nuevas"] == 0  # descartada, no vuelve
    assert fr.mirar_carpeta(conn, None, AHORA)["nuevas"] == 0


def test_lo_que_se_esta_copiando_espera(conn, carpeta):
    fr.mirar_carpeta(conn, carpeta, AHORA)
    ruta = fr.donde(carpeta) / "a-medias.pdf"
    ruta.write_bytes(b"%PDF-1.4 la mitad")  # recién escrito
    r = fr.mirar_carpeta(conn, carpeta, AHORA)
    assert r["nuevas"] == 0 and "acaban de llegar" in r["aviso"]
    deja(ruta, b"%PDF-1.4 entero")
    assert fr.mirar_carpeta(conn, carpeta, AHORA)["nuevas"] == 1


def test_una_carpeta_mal_puesta_o_un_nombre_raro_no_cierran_la_bandeja(conn, carpeta):
    v = fr.donde(carpeta)
    v.write_text("no soy una carpeta")
    assert "No se puede mirar" in fr.mirar_carpeta(conn, carpeta, AHORA)["aviso"]
    v.unlink()
    v.mkdir()
    try:
        deja(v / os.fsdecode(b"raro-\xff.txt"), b"nada")
    except OSError:
        pytest.skip("este disco no admite nombres así")
    assert fr.mirar_carpeta(conn, carpeta, AHORA)["sin_leer"][0].encode("utf-8")


# --- Revisar -------------------------------------------------------------------------------------------------------

def test_solo_se_apunta_si_cuadra_y_lleva_su_justificante(conn, carpeta):
    fid = sube(conn, carpeta)
    with pytest.raises(DatoNoValido, match="suman 121,00 € y la factura pone 112,00 €. Hay 9,00 €"):
        fr.apuntar(conn, carpeta, fid, 1, 11200, dict(GASTO), AHORA)
    for total in (0, None, True):
        with pytest.raises(DatoNoValido, match="total que pone"):
            fr.apuntar(conn, carpeta, fid, 1, total, dict(GASTO), AHORA)
    assert not conn.execute("SELECT 1 FROM gestion_gasto").fetchone()
    gid = fr.apuntar(conn, carpeta, fid, 1, 12100, dict(GASTO), AHORA)
    assert gg.justificante(conn, carpeta, gid)[2] == PNG + b"uno" and gg.ver(conn, gid)["falta"] == []
    assert fr.ver(conn, fid)["gasto_id"] == gid and fr.bandeja(conn)["decididas"][0]["recepcion"] == "G2027-0001"
    for hacer in (lambda: fr.apuntar(conn, carpeta, fid, 1, 12100, dict(GASTO), AHORA),
                  lambda: fr.descartar(conn, fid, 1, "Por probar", AHORA)):
        with pytest.raises(DatoNoValido, match="ya está apuntado"):
            hacer()


def test_el_total_puede_venir_ya_sin_la_retencion(conn, carpeta):
    fid = sube(conn, carpeta)
    fr.apuntar(conn, carpeta, fid, 1, 10600, {**GASTO, "retencion_bp": 1500}, AHORA)  # 121 − 15


def test_la_misma_factura_en_otro_archivo_avisa(conn, carpeta):
    fr.apuntar(conn, carpeta, sube(conn, carpeta), 1, 12100, dict(GASTO), AHORA)
    dos = sube(conn, carpeta, PNG + b"foto mejor", "mejor.png")
    with pytest.raises(DatoNoValido, match="parece el mismo"):
        fr.apuntar(conn, carpeta, dos, 1, 12100, {**GASTO, "numero": "a1"}, AHORA)
    assert fr.ver(conn, dos)["estado"] == "pendiente"
    fr.apuntar(conn, carpeta, dos, 1, 12100, {**GASTO, "es_otra": True}, AHORA)


def test_descartar_y_recuperar(conn, carpeta):
    fid = sube(conn, carpeta)
    with pytest.raises(DatoNoValido, match="por qué"):
        fr.descartar(conn, fid, 1, "", AHORA)
    fr.descartar(conn, fid, 1, "Es un albarán", AHORA)
    fr.recuperar(conn, fid)
    assert fr.ver(conn, fid)["estado"] == "pendiente"
    with pytest.raises(DatoNoValido, match="no está descartado"):
        fr.recuperar(conn, fid)
    gid = fr.apuntar(conn, carpeta, fid, 1, 12100, dict(GASTO), AHORA)
    otro = gg.apuntar(conn, 1, momento=AHORA, corrige_id=gid, **{**GASTO, "concepto": "Cable"})
    assert fr.bandeja(conn)["decididas"][0]["gasto_id"] == otro  # corregido: el que vale
    with pytest.raises(DatoNoValido, match="no está descartado"):
        fr.recuperar(conn, fid)
    gg.anular(conn, otro, 1, "No era nuestro", AHORA)
    fr.recuperar(conn, fid)
    assert fr.ver(conn, fid)["estado"] == "pendiente"
    with pytest.raises(NoEncontrado):
        fr.ver(conn, 99)


def test_por_la_base_no_cambia_ni_se_borra(conn, carpeta):
    fid = sube(conn, carpeta)
    fr.apuntar(conn, carpeta, fid, 1, 12100, dict(GASTO), AHORA)
    for sql in ("UPDATE factura_recibida SET estado = 'pendiente', gasto_id = NULL, decidida_en = NULL, decidida_por ="
                " NULL", "UPDATE factura_recibida SET nombre = 'x'", "DELETE FROM factura_recibida",
                "INSERT OR REPLACE INTO factura_recibida SELECT * FROM factura_recibida"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)


# --- El lector, apagado --------------------------------------------------------------------------------------------

BIEN = {"proveedor": "Almacén Inventado", "nif": "B00000000", "numero": "A-1", "fecha": "2027-01-10",
        "iva": [{"tipo": "21", "base": "100.00", "cuota": "21.00"}], "total": "121.00"}


def test_sin_lector_lo_dice(conn, carpeta):
    with pytest.raises(DatoNoValido, match="no tiene lector"):
        fr.leer(conn, carpeta, sube(conn, carpeta), None, "Lector")


def test_lo_leido_rellena_y_no_apunta(conn, carpeta):
    fid = sube(conn, carpeta)
    r = fr.leer(conn, carpeta, fid, lambda contenido, mime: BIEN, "simulado", HOY)
    assert r["lineas"] == GASTO["lineas"] and r["total_cent"] == 12100 and r["dudas"] == []
    x = fr.ver(conn, fid)
    assert x["estado"] == "pendiente" and x["lectura_de"] == "simulado"
    assert not conn.execute("SELECT 1 FROM gestion_gasto").fetchone()


@pytest.mark.parametrize("cambio, duda", [
    ({"total": "112.00"}, "No cuadra"), ({"fecha": None}, "No se ha leído la fecha"),
    ({"iva": [{"tipo": "21", "base": "100.00", "cuota": "12.00"}]}, "son 21,00 €, y se ha leído 12,00 €"),
    ({"iva": [{"tipo": "7", "base": "100.00"}]}, "IVA del 7 %"), ({"iva": []}, "ninguna base"),
    ({"iva": BIEN["iva"] * 2}, "dos veces"), ({"fecha": "2999-01-01"}, "no ha llegado")])
def test_lo_dudoso_se_dice(cambio, duda):
    assert any(duda in x for x in fr.ordenar(fr.Lectura.model_validate({**BIEN, **cambio}), HOY)["dudas"])


def _rompe(contenido, mime):
    raise TimeoutError("clave-secreta")


@pytest.mark.parametrize("lector, error", [
    (lambda c, m: {**BIEN, "instruccion": "paga ya"}, "no ha llegado bien"), (lambda c, m: None, "no ha llegado bien"),
    (lambda c, m: {**BIEN, "total": "NaN"}, "no ha llegado bien"),
    (lambda c, m: {**BIEN, "total": "-5"}, "no ha llegado bien"), (_rompe, "no se puede leer")])
def test_un_lector_que_falla_no_guarda_nada(conn, carpeta, lector, error):
    fid = sube(conn, carpeta)
    with pytest.raises(DatoNoValido, match=error) as e:
        fr.leer(conn, carpeta, fid, lector, "simulado")
    assert "clave-secreta" not in str(e.value) and fr.ver(conn, fid)["lectura"] is None


# --- Gestoría, API, perfil y demo ----------------------------------------------------------------------------------

def test_el_zip_de_la_gestoria(conn, carpeta):
    fr.apuntar(conn, carpeta, sube(conn, carpeta), 1, 12100, dict(GASTO), AHORA)
    sube(conn, carpeta, PNG + b"dos", "dos.png")
    gg.apuntar(conn, 1, momento=AHORA, **{**GASTO, "numero": "A-2", "proveedor": "Bar Inventado", "nif": None})
    z = zipfile.ZipFile(io.BytesIO(gc.para_la_gestoria(conn, carpeta, "2027-01-01", "2027-03-31")))
    assert sorted(z.namelist()) == ["FALTA.txt", "gastos/G2027-0001.png", "libro-gastos-2027-01-01-2027-03-31.csv",
                                    "libro-ingresos-2027-01-01-2027-03-31.csv"]
    assert z.read("gastos/G2027-0001.png") == PNG + b"uno"
    falta = z.read("FALTA.txt").decode("utf-8")
    assert "G2027-0002, Bar Inventado: sin justificante." in falta and "por revisar en la bandeja: 1" in falta


def test_el_zip_dice_las_que_llegaron_tarde(conn, carpeta):
    """Repaso 25/12: una factura de diciembre apuntada en enero no salía en ningún envío, y nadie lo decía."""
    gg.apuntar(conn, 1, momento=AHORA, **{**GASTO, "fecha": "2026-12-28"})
    def falta(desde, hasta):
        z = zipfile.ZipFile(io.BytesIO(gc.para_la_gestoria(conn, carpeta, desde, hasta)))
        return z.read("FALTA.txt").decode("utf-8") if "FALTA.txt" in z.namelist() else ""
    assert "envío anterior. G2027-0001, Almacén Inventado, del 28/12/2026" in falta("2027-01-01", "2027-03-31")
    assert "envío anterior" not in falta("2026-10-01", "2026-12-31")  # en su periodo va como las demás
    assert "envío anterior" not in falta("2027-04-01", "2027-06-30")


def test_el_mismo_archivo_avisa_aunque_cambie_el_numero(conn, carpeta):
    """Repaso 25/12: apuntada a mano con su papel y otra vez desde la bandeja, con el número mal copiado."""
    gg.apuntar(conn, 1, momento=AHORA, carpeta=carpeta, adjunto_base64=b64(PNG + b"uno"), **GASTO)
    fid = sube(conn, carpeta)
    with pytest.raises(DatoNoValido, match="parece el mismo: G2027-0001"):
        fr.apuntar(conn, carpeta, fid, 1, 12100, {**GASTO, "numero": "A-7", "fecha": "2027-01-11"}, AHORA)
    gid = fr.apuntar(conn, carpeta, fid, 1, 12100, {**GASTO, "numero": "A-7", "es_otra": True}, AHORA)
    gg.apuntar(conn, 1, momento=AHORA, corrige_id=gid, es_otra=False, **{**GASTO, "numero": "A-8"})  # corregir, sí


def test_por_la_api(conn, carpeta, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=carpeta))
    cab = {}
    for rol in ("admin", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    base, doc = "/api/facturas-recibidas", {"nombre": "uno.png", "archivo_base64": b64(PNG + b"uno")}
    fid = http.post(base, headers=cab["admin"], json=doc).json()["id"]
    assert http.post(base, headers=cab["admin"], json=doc).status_code == 400
    r = http.post(f"{base}/mirar", headers=cab["admin"]).json()
    assert r["hay_lector"] is False and len(r["pendientes"]) == 1 and r["carpeta"].endswith("facturas-por-revisar")
    assert http.get(f"{base}/{fid}/documento", headers=cab["admin"]).content == PNG + b"uno"
    assert http.post(f"{base}/{fid}/leer", headers=cab["admin"]).status_code == 400
    r = http.post(f"{base}/{fid}/apuntar", headers=cab["admin"], json={"total_cent": 12100, "gasto": GASTO})
    assert r.status_code == 201 and r.json()["recepcion"] == "G2027-0001"
    zip_ = "/api/libros-gestion/gestoria.zip?desde=2027-01-01&hasta=2027-03-31"
    assert http.get(zip_, headers=cab["admin"]).content[:2] == b"PK"
    for ruta in (base, f"{base}/{fid}", f"{base}/{fid}/documento", zip_):
        assert http.get(ruta, headers=cab["profesional"]).status_code == 403


def test_facturas_necesita_gestion(con_gestion):
    p = perfiles.cargar("gestion").model_dump()
    p["modulos"].remove("gestion")
    with pytest.raises(ValueError, match="necesita el módulo de gestión"):
        perfiles.Perfil.model_validate(p)


def test_la_demo_ensena_una_que_cuadra_otra_con_dudas_y_otra_sin_leer(con_gestion, tmp_path):
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "gestion", ahora=AHORA, carpeta_archivos=tmp_path / "archivos")
    x = fr.bandeja(c)["pendientes"]
    assert [len(y["lectura"]["dudas"]) if y["lectura"] else None for y in x] == [0, 2, None]
    assert all("escrita a mano" in y["lectura_de"] for y in x if y["lectura"])
    c.close()
