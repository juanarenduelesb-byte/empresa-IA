"""G2 (FT3): la remesa SEPA, lista para validarse contra el esquema XSD oficial de pain.008.001.02.

Sin el esquema oficial (docs/fuentes/sepa/) o sin la librería de D-049 no se rompe nada: la remesa se prepara y se
descarga diciendo «Remesa sin validar con el esquema oficial». Las pruebas que necesitan el esquema de verdad se
saltan y dicen por qué. Todo inventado: IBAN de una entidad que no existe (9999)."""

import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import cuotas, db, demo, facturacion, sepa_esquema
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

HOY = date(2027, 1, 11)
AHORA = datetime(2027, 1, 11, 9, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
RAIZ = Path(__file__).resolve().parents[2]
XSD_OFICIAL = sepa_esquema.CARPETA_FUENTES / sepa_esquema.XSD_NOMBRE
try:
    import xmlschema  # noqa: F401
    HAY_LIBRERIA = True
except ImportError:
    HAY_LIBRERIA = False
FALTA = (None if XSD_OFICIAL.is_file() and HAY_LIBRERIA else
         "Sin el esquema oficial docs/fuentes/sepa/pain.008.001.02.xsd" if not XSD_OFICIAL.is_file() else
         "Sin la librería de D-049 (pip install -e \".[sepa]\")")


def _iban(n: int) -> str:
    return cuotas.iban_con_control("ES", f"99990001{n:012d}")


@pytest.fixture
def sin_xsd(tmp_path, monkeypatch):
    monkeypatch.setenv("CENTROS_SEPA_XSD", str(tmp_path / "no-esta.xsd"))


def _remesa_demo(conn) -> int:
    """Dos socios inventados con su mandato y su cuota de enero, y la remesa preparada."""
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 1")
    admin = conn.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()["id"]
    cuotas.guardar_acreedor(conn, cuotas.identificador_acreedor("B00000000"), _iban(999))
    t = cuotas.crear_tarifa(conn, "Ilimitada G2", 4900)
    for n in (1, 2):
        cl = crear_cliente(conn, f"Socio{n}", "Inventado")
        cuotas.crear_mandato(conn, cl, f"Socio{n} Inventado", _iban(n), "2027-01-02", admin, HOY)
        cuotas.alta_cuota(conn, cl, t, "2027-01-01", admin, HOY)
    cuotas.generar_mes(conn, "2027-01", admin, HOY)
    return admin


def test_sin_esquema_no_rompe_y_lo_dice(sin_xsd):
    e = sepa_esquema.estado()
    assert e["estado"] == "sin_esquema" and e["texto"].startswith("Remesa sin validar con el esquema oficial")
    r = sepa_esquema.validar("<Document/>")
    assert r.estado == "sin_validar" and not r.valida
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "fit", hoy=HOY)
    admin = _remesa_demo(conn)
    rem = cuotas.crear_remesa(conn, "2027-01-20", admin, AHORA)
    assert rem["validacion"] == "sin_validar" and "sin validar" in rem["validacion_texto"]
    xml, _, v = cuotas.xml_para_descargar(conn, rem["id"])
    assert v.estado == "sin_validar" and xml.startswith("<?xml")
    conn.close()


def test_un_archivo_que_no_es_el_esquema_de_la_02_no_se_usa(tmp_path, monkeypatch):
    # Un XSD cualquiera (de juguete, no es ningún formato oficial) con otro espacio de nombres: no valida nada.
    otro = tmp_path / "pain.008.001.02.xsd"
    otro.write_text('<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" targetNamespace="urn:ejemplo:otro"/>')
    monkeypatch.setenv("CENTROS_SEPA_XSD", str(otro))
    assert sepa_esquema.estado()["estado"] == "esquema_ajeno"
    assert sepa_esquema.validar("<Document/>").estado == "sin_validar"
    roto = tmp_path / "roto.xsd"
    roto.write_text("esto no es XML")
    assert sepa_esquema.estado(roto)["estado"] == "esquema_ajeno"


def test_una_remesa_que_no_cumple_el_esquema_ni_se_prepara_ni_se_descarga(monkeypatch, sin_xsd):
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "fit", hoy=HOY)
    admin = _remesa_demo(conn)
    ok = cuotas.crear_remesa(conn, "2027-01-20", admin, AHORA)
    cuotas.anular_remesa(conn, ok["id"], "Para probar la validación", admin, AHORA)
    malo = sepa_esquema.Resultado("no_valida", "La remesa no cumple el esquema oficial pain.008.001.02.",
                                  ["/Document/CstmrDrctDbtInitn/GrpHdr: falta MsgId"])
    monkeypatch.setattr(sepa_esquema, "validar", lambda xml, xsd=None: malo)
    antes = conn.execute("SELECT COUNT(*) FROM remesa").fetchone()[0]
    with pytest.raises(DatoNoValido, match="falta MsgId"):
        cuotas.crear_remesa(conn, "2027-01-20", admin, AHORA)
    # No queda nada a medias: ni remesa nueva ni recibos marcados.
    assert conn.execute("SELECT COUNT(*) FROM remesa").fetchone()[0] == antes
    assert cuotas.resumen_mes(conn, "2027-01", HOY)["totales"]["pendientes"] == 2
    conn.close()


def test_api_avisa_en_pantalla_y_bloquea_la_descarga_si_no_cumple(monkeypatch, sin_xsd):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fit", hoy=HOY)
    _remesa_demo(conn)
    http = TestClient(app_mod.crear_app(conn))
    nombre = next(p["nombre"] for p in demo.EQUIPO_DEMO if p["rol"] == "recepcion")
    pid = conn.execute("SELECT id FROM persona WHERE nombre = ?", (nombre,)).fetchone()["id"]
    tok = http.post("/api/sesion", json={"persona_id": pid, "pin": PINES[nombre]}).json()["token"]
    cab = {"Authorization": "Bearer " + tok}
    v = http.get("/api/cuotas?periodo=2027-01", headers=cab).json()["validacion_sepa"]
    assert v["estado"] == "sin_esquema" and "Remesa sin validar con el esquema oficial" in v["texto"]
    assert "xsd" not in v  # la ruta del ordenador no sale por la API
    rem = http.post("/api/remesas", headers=cab, json={"fecha_cobro": "2027-01-20"}).json()
    d = http.get(f"/api/remesas/{rem['id']}.xml", headers=cab)
    assert d.status_code == 200 and d.headers["x-validacion-sepa"] == "sin-validar"
    # Si después se pone el esquema y la remesa no lo cumple, ya no se descarga.
    malo = sepa_esquema.Resultado("no_valida", "La remesa no cumple el esquema oficial pain.008.001.02.", ["x: y"])
    monkeypatch.setattr(sepa_esquema, "validar", lambda xml, xsd=None: malo)
    d = http.get(f"/api/remesas/{rem['id']}.xml", headers=cab)
    assert d.status_code == 400 and "No se descarga" in d.text
    conn.close()


def test_comando_sin_esquema_sale_con_2(tmp_path):
    f = tmp_path / "remesa.xml"
    f.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<Document/>\n')
    r = subprocess.run([sys.executable, str(RAIZ / "tools" / "sepa_validar.py"), str(f),
                        "--xsd", str(tmp_path / "no-esta.xsd")], capture_output=True, text=True, check=False)
    assert r.returncode == 2 and "Remesa sin validar con el esquema oficial" in r.stdout
    r = subprocess.run([sys.executable, str(RAIZ / "tools" / "sepa_validar.py"), str(tmp_path / "no-esta.xml")],
                       capture_output=True, text=True, check=False)
    assert r.returncode == 2 and "No se puede leer" in r.stderr


def test_motivos_de_devolucion_de_la_guia_de_la_epc():
    # EPC173-14 v8.0 §3: códigos de return o refund (no los de solo «Reject», que no llegan a cargarse).
    de_la_guia = {"AC01", "AC04", "AC06", "AC13", "AG01", "AG02", "AM04", "AM05", "BE05", "MD01", "MD06", "MD07",
                  "MS02", "MS03", "RC01", "RR01", "RR02", "RR03", "RR04", "SL01"}
    assert set(cuotas.MOTIVOS_DEVOLUCION) <= de_la_guia
    assert cuotas.REVISAR_MANDATO <= set(cuotas.MOTIVOS_DEVOLUCION)


@pytest.mark.skipif(FALTA is not None, reason=f"{FALTA}: ver docs/fuentes/sepa/README.md")
def test_la_remesa_de_la_demo_cumple_el_esquema_oficial(tmp_path, monkeypatch):
    monkeypatch.delenv("CENTROS_SEPA_XSD", raising=False)
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "fit", hoy=HOY)
    admin = _remesa_demo(conn)
    rem = cuotas.crear_remesa(conn, "2027-01-20", admin, AHORA)
    assert rem["validacion"] == "valida", rem
    xml, _, v = cuotas.xml_para_descargar(conn, rem["id"])
    assert v.valida
    # Sin MsgId en la cabecera, el esquema oficial la rechaza (y el comando también).
    doc = ET.fromstring(xml.encode())
    cab = doc.find(f".//{{{cuotas.NS}}}GrpHdr")
    cab.remove(cab.find(f"{{{cuotas.NS}}}MsgId"))
    mala = ET.tostring(doc, encoding="unicode")
    assert sepa_esquema.validar(mala).estado == "no_valida"
    f = tmp_path / "mala.xml"
    f.write_text(mala)
    r = subprocess.run([sys.executable, str(RAIZ / "tools" / "sepa_validar.py"), str(f)],
                       capture_output=True, text=True, check=False)
    assert r.returncode == 1
    conn.close()
