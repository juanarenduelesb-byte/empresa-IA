"""A8 (18/12/2026): firma del parte en la tablet (AL11).

RD 933/2021, art. 4.2 y anexo I A.4.a, releídos en el BOE el 18/12/2026 (texto consolidado, última actualización del
27/10/2021; copia en `servicios/oficios/alojamientos/normativa.md`): los partes «deberán ser firmados por toda persona
mayor de catorce años» y los datos de los menores de catorce los da «la persona mayor de edad de la que vayan
acompañados». Anexo I A.4.a:
«Firmas». Como los consentimientos: texto exacto, imagen, huellas SHA-256 y nada se cambia; aquí, además, cifrado
(lleva el número de documento, D-042). Al bloquear el parte (AL12, LO 3/2018, art. 32) las firmas se van a la copia.
Todo inventado: documentos 00000000T y 00000001R, soporte AAA000000.
"""

import base64
import sqlite3
from datetime import date, datetime

import pytest
from centros import alojamientos as al
from centros import alojamientos_conservacion as ac
from centros import alojamientos_firma as af
from centros import alojamientos_parte as ap
from centros import app as app_mod
from centros import cifrado, db, demo, perfiles
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

MOMENTO = datetime(2027, 1, 11, 10, 0)
FIRMA = "data:image/png;base64," + base64.b64encode(demo.firma_demo(7)).decode()
ADULTA = {"nombre": "Lucía", "apellido1": "García", "apellido2": "Prieto", "sexo": "mujer", "documento": "00000000-t",
          "soporte": "aaa000000", "tipo_documento": "dni", "nacionalidad": "España", "fecha_nacimiento": "1985-03-04",
          "residencia_direccion": "Calle Falsa 2", "residencia_localidad": "Villaejemplo", "residencia_pais": "España",
          "telefono_movil": "600000102", "correo": "lucia@ejemplo.invalid", "no_consta": ["telefono_fijo"]}


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    perfiles.iniciar_centro(c, "peluqueria", "Apartamentos Ejemplo (inventados)",
                            [perfiles.PersonaAlta(nombre="Dueña Inventada", rol="admin", pin="2580")])
    return c


def _reserva(conn, viajeros=2):
    al.guardar_alojamiento(conn, {"profesional": True}, 1, MOMENTO)
    uid = al.crear_unidad(conn, {"nombre": "Ático", "tipo": "apartamento", "plazas": 4,
                                 "direccion": "Calle Inventada 1", "habitaciones": 2, "internet": True}, MOMENTO)
    cid = crear_cliente(conn, "Lucía", "García Prieto", telefono="600000101")
    return al.crear_reserva(conn, cid, {"unidad_id": uid, "llegada": "2027-01-20", "salida": "2027-01-23",
                                        "viajeros": viajeros, "precio_cent": 30000, "origen": "directa"}, 1, MOMENTO)


def _viajero(conn, rid, datos):
    vid = ap.guardar_viajero(conn, rid, datos, 1, momento=MOMENTO)
    ap.documento_visto(conn, vid, 1, MOMENTO)
    return vid


def _estado(conn, rid, vid):
    return next(e for e in af.estados(conn, rid) if e["viajero_id"] == vid)


def test_firma_el_mayor_de_14_sobre_su_parte_completo_y_queda_cifrada(conn):
    rid = _reserva(conn, viajeros=1)
    vid = ap.guardar_viajero(conn, rid, {"nombre": "Lucía"}, 1, momento=MOMENTO)
    # Solo se firma un parte completo: firmar datos a medias no prueba nada.
    with pytest.raises(DatoNoValido, match="complétalo antes de firmar"):
        af.firmar(conn, rid, vid, FIRMA, 1, MOMENTO)
    ap.guardar_viajero(conn, rid, ADULTA, 1, viajero_id=vid, momento=MOMENTO)
    ap.documento_visto(conn, vid, 1, MOMENTO)
    assert _estado(conn, rid, vid)["estado"] == "pendiente"
    assert "A.4.a Firmas: 0 de 1 firmadas en la tablet (RD 933/2021, art. 4.2); falta la del viajero 1" in \
        ap.parte(conn, rid)["resumen"]
    fid = af.firmar(conn, rid, vid, FIRMA, 1, datetime(2027, 1, 20, 16, 5))
    e = _estado(conn, rid, vid)
    assert e["estado"] == "firmado" and e["firma_id"] == fid and e["firmado_en"] == "2027-01-20T16:05:00"
    assert "A.4.a Firmas: 1 de 1 firmadas en la tablet (RD 933/2021, art. 4.2)" in ap.parte(conn, rid)["resumen"]
    # Lleva el número de documento: en la base, cifrado (D-042); las huellas son del texto y la imagen sin cifrar.
    fila = conn.execute("SELECT * FROM viajero_firma WHERE id = ?", (fid,)).fetchone()
    assert fila["documento_cifrado"].startswith(cifrado.PREFIJO_TEXTO) and "00000000T" not in fila["documento_cifrado"]
    assert fila["firma_cifrada"].startswith(cifrado.PREFIJO_TEXTO)
    v = af.ver(conn, rid, fid)
    assert v["integro"] is True and v["vigente"] is True and v["firma"] == FIRMA
    assert "A.3.e Número de documento de identidad: 00000000T" in v["documento"]
    assert "PARTE DE ENTRADA DEL VIAJERO (RD 933/2021, art. 4.2; anexo I A)" in v["documento"]
    assert v["documento"].endswith("Firmado en RS-2027-1 el 20/01/2027 a las 16:05:00.")
    with pytest.raises(DatoNoValido, match="ya está firmado"):
        af.firmar(conn, rid, vid, FIRMA, 1, MOMENTO)


def test_el_menor_de_14_no_firma_y_sus_datos_van_en_el_parte_del_adulto(conn):
    rid = _reserva(conn)
    madre = _viajero(conn, rid, ADULTA)
    nino = _viajero(conn, rid, {**ADULTA, "nombre": "Mario", "documento": "00000001R",
                                "fecha_nacimiento": "2018-06-01"})
    # Art. 4.2: el menor de catorce no firma.
    with pytest.raises(DatoNoValido, match="menores de catorce no firman"):
        af.firmar(conn, rid, nino, FIRMA, 1, MOMENTO)
    assert _estado(conn, rid, nino)["estado"] == "no firma"
    # Sus datos los da el adulto que lo acompaña: mientras al parte del niño le falte algo, la madre no firma.
    ap.guardar_viajero(conn, rid, {"acompanante_id": madre}, 1, viajero_id=nino, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="menor que acompaña"):
        af.firmar(conn, rid, madre, FIRMA, 1, MOMENTO)
    ap.guardar_viajero(conn, rid, {"parentesco": "hijo"}, 1, viajero_id=nino, momento=MOMENTO)
    ap.documento_visto(conn, nino, 1, MOMENTO)
    texto = af.cuerpo(conn, rid, madre)
    assert "Menores de catorce años que me acompañan, cuyos datos doy yo (art. 4.2):" in texto
    assert "Viajero 2 (hijo)" in texto and "A.3.e Número de documento de identidad: 00000001R" in texto
    af.firmar(conn, rid, madre, FIRMA, 1, MOMENTO)
    assert [e["estado"] for e in af.estados(conn, rid)] == ["firmado", "no firma"]
    assert "A.4.a Firmas: 1 de 1 firmadas" in ap.parte(conn, rid)["resumen"]
    # Cambiar un dato del niño cambia lo que firmó la madre: hay que volver a firmar.
    ap.guardar_viajero(conn, rid, {"parentesco": "sobrino"}, 1, viajero_id=nino, momento=MOMENTO)
    assert _estado(conn, rid, madre)["estado"] == "volver a firmar"


def test_sin_fecha_de_nacimiento_se_pide_la_firma(conn):
    # Art. 4.2: sin edad no se sabe si es mayor de catorce; se pide de más, nunca de menos.
    rid = _reserva(conn, viajeros=1)
    vid = ap.guardar_viajero(conn, rid, {"nombre": "Ana"}, 1, momento=MOMENTO)
    assert _estado(conn, rid, vid)["estado"] == "pendiente"


def test_si_cambia_lo_firmado_se_vuelve_a_firmar_y_la_firma_vieja_se_queda(conn):
    rid = _reserva(conn, viajeros=1)
    vid = _viajero(conn, rid, ADULTA)
    primera = af.firmar(conn, rid, vid, FIRMA, 1, MOMENTO)
    ap.guardar_viajero(conn, rid, {"correo": "otra@ejemplo.invalid"}, 1, viajero_id=vid, momento=MOMENTO)
    ap.documento_visto(conn, vid, 1, MOMENTO)
    e = _estado(conn, rid, vid)
    assert e["estado"] == "volver a firmar" and e["firma_id"] == primera
    assert af.ver(conn, rid, primera)["vigente"] is False and af.ver(conn, rid, primera)["integro"] is True
    segunda = af.firmar(conn, rid, vid, FIRMA, 1, datetime(2027, 1, 20, 17, 0))
    e = _estado(conn, rid, vid)
    assert (e["estado"], e["firma_id"], e["anteriores"]) == ("firmado", segunda, 1)
    # Cambiar la reserva (la salida) también cambia lo firmado.
    al.cambiar_reserva(conn, rid, {"salida": "2027-01-24"}, 1, "Se quedan una noche más", MOMENTO)
    assert _estado(conn, rid, vid)["estado"] == "volver a firmar"
    # Nada se cambia ni se borra a mano.
    with pytest.raises(sqlite3.IntegrityError, match="no se modifica"):
        conn.execute("UPDATE viajero_firma SET firmado_en = '2027-01-01T00:00:00' WHERE id = ?", (primera,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        conn.execute("DELETE FROM viajero_firma WHERE id = ?", (primera,))


def test_la_firma_tiene_que_ser_un_png(conn):
    rid = _reserva(conn, viajeros=1)
    vid = _viajero(conn, rid, ADULTA)
    with pytest.raises(DatoNoValido, match="PNG|base64|vacía"):
        af.firmar(conn, rid, vid, "data:image/png;base64," + base64.b64encode(b"no es una imagen" * 20).decode(), 1,
                  MOMENTO)
    assert conn.execute("SELECT COUNT(*) FROM viajero_firma").fetchone()[0] == 0


def test_sin_firma_la_llegada_se_puede_comunicar_igual(conn):
    # Decisión de A8, aprobado por Juan, 19/12 (A12): la falta de firma cuenta en «Falta» pero no frena el plazo
    # del art. 6.3 b).
    rid = _reserva(conn, viajeros=1)
    _viajero(conn, rid, ADULTA)
    ap.guardar_pago(conn, rid, {"tipo": "efectivo", "medio": "Efectivo", "titular": "Lucía García",
                                "fecha": "2027-01-20"}, 1, MOMENTO)
    ap.registrar_llegada(conn, rid, 1, datetime(2027, 1, 20, 16, 0))
    assert len(af.pendientes(conn, rid)) == 1
    assert [(f["campo"], f["inciso"]) for f in ap.faltan(conn, rid)] == [("firma", "art. 4.2")]
    assert ap.avisos_llegada(conn, date(2027, 1, 20)) == []  # antes de la entrada no se avisa de la firma (A12)
    ap.apuntar_comunicado(conn, rid, 0, 1, momento=datetime(2027, 1, 20, 18, 0))
    assert af.hoy_pendientes(conn, date(2027, 1, 21)) == [{"reserva_id": rid, "numero": "RS-2027-1", "firmas": 1}]


def test_la_linea_de_firma_de_falta_sigue_al_estado_de_la_firma(conn):
    # Repaso de A12 (19/12): la línea de «Falta» cambia con el estado de la firma y desaparece al firmar.
    rid = _reserva(conn, viajeros=1)
    vid = _viajero(conn, rid, ADULTA)
    ap.guardar_pago(conn, rid, {"tipo": "efectivo", "medio": "Efectivo", "titular": "Lucía García",
                                "fecha": "2027-01-20"}, 1, MOMENTO)
    assert [f["texto"] for f in ap.faltan(conn, rid)] == ["Firma del parte"]
    af.firmar(conn, rid, vid, FIRMA, 1, MOMENTO)
    assert ap.faltan(conn, rid) == []
    ap.guardar_viajero(conn, rid, {"correo": "otra@ejemplo.invalid"}, 1, viajero_id=vid, momento=MOMENTO)
    ap.documento_visto(conn, vid, 1, MOMENTO)
    assert [(f["campo"], f["texto"], f["inciso"]) for f in ap.faltan(conn, rid)] == \
        [("firma", "Volver a firmar el parte (cambió)", "art. 4.2")]
    af.firmar(conn, rid, vid, FIRMA, 1, datetime(2027, 1, 20, 17, 0))
    assert ap.faltan(conn, rid) == []


def test_al_bloquear_el_parte_las_firmas_se_van_a_la_copia_cifrada(conn):
    # AL12: LO 3/2018, art. 32: los partes firmados también son datos del viajero.
    rid = _reserva(conn, viajeros=1)
    vid = _viajero(conn, rid, ADULTA)
    ap.guardar_pago(conn, rid, {"tipo": "efectivo", "titular": "Lucía García", "fecha": "2027-01-20"}, 1, MOMENTO)
    fid = af.firmar(conn, rid, vid, FIRMA, 1, MOMENTO)
    ac.bloquear(conn, rid, 1, date(2030, 2, 1), datetime(2030, 2, 1, 9, 0))
    assert conn.execute("SELECT COUNT(*) FROM viajero_firma").fetchone()[0] == 0
    assert af.estados(conn, rid) == [] and ap.parte(conn, rid)["firmas"] == []
    with pytest.raises(DatoNoValido, match="bloqueado"):
        af.firmar(conn, rid, vid, FIRMA, 1, MOMENTO)
    d = ac.abrir_para_autoridad(conn, rid, "Juzgado inventado n.º 1", "Diligencia 7/2030", 1,
                                datetime(2030, 3, 1, 12, 0))
    assert [f["id"] for f in d["firmas"]] == [fid] and d["firmas"][0]["firma"] == FIRMA
    assert "00000000T" in d["firmas"][0]["documento"]


# --- API: recepción y el dueño; Limpieza nunca ------------------------------------------------------------------

DIA = "2027-01-11"
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}


@pytest.fixture
def api(monkeypatch, tmp_path):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(c, "alojamientos", ahora=datetime.fromisoformat(f"{DIA}T09:00"))
    http = TestClient(app_mod.crear_app(c, carpeta_archivos=tmp_path / "archivos"))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = c.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    yield c, http, cab
    c.close()


def test_api_firma_recepcion_y_limpieza_no_entra(api):
    c, http, cab = api
    uid = http.post("/api/unidades", headers=cab["admin"], json={"nombre": "Prueba A8", "tipo": "apartamento",
                                                                 "plazas": 2}).json()["id"]
    cid = c.execute("SELECT id FROM cliente ORDER BY id LIMIT 1").fetchone()[0]
    rid = http.post(f"/api/clientes/{cid}/reservas", headers=cab["recepcion"], json={
        "unidad_id": uid, "llegada": DIA, "salida": "2027-01-14", "viajeros": 1, "precio_cent": 30000,
        "origen": "directa", "fecha_contrato": DIA}).json()["id"]
    p = http.post(f"/api/reservas/{rid}/viajeros", headers=cab["recepcion"],
                  json={**ADULTA, "soporte": None if not c.execute("SELECT profesional FROM alojamiento").fetchone()[0]
                        else "AAA000000"}).json()
    vid = p["viajeros"][0]["id"]
    http.post(f"/api/reservas/{rid}/viajeros/{vid}/documento-visto", headers=cab["recepcion"])
    limpieza = cab["profesional"]
    assert http.get(f"/api/reservas/{rid}/viajeros/{vid}/texto-firma", headers=limpieza).status_code == 403
    assert http.post(f"/api/reservas/{rid}/viajeros/{vid}/firma", headers=limpieza,
                     json={"firma_png_base64": FIRMA}).status_code == 403
    texto = http.get(f"/api/reservas/{rid}/viajeros/{vid}/texto-firma", headers=cab["recepcion"]).json()["texto"]
    assert "00000000T" in texto and "Declaro que estos datos son ciertos." in texto
    r = http.post(f"/api/reservas/{rid}/viajeros/{vid}/firma", headers=cab["recepcion"],
                  json={"firma_png_base64": FIRMA})
    assert r.status_code == 201, r.text
    firma = next(f for f in r.json()["firmas"] if f["viajero_id"] == vid)
    assert firma["estado"] == "firmado"
    assert http.get(f"/api/reservas/{rid}/firmas/{firma['firma_id']}", headers=limpieza).status_code == 403
    v = http.get(f"/api/reservas/{rid}/firmas/{firma['firma_id']}", headers=cab["admin"]).json()
    assert v["integro"] is True and v["firma"] == FIRMA
    # Un viajero de otra reserva no se firma desde esta.
    otra = c.execute("SELECT reserva_id, id FROM viajero WHERE reserva_id != ? LIMIT 1", (rid,)).fetchone()
    assert http.post(f"/api/reservas/{rid}/viajeros/{otra['id']}/firma", headers=cab["recepcion"],
                     json={"firma_png_base64": FIRMA}).status_code == 404
    assert http.get(f"/api/reservas/{otra['reserva_id']}/firmas/{firma['firma_id']}",
                    headers=cab["admin"]).status_code == 404
