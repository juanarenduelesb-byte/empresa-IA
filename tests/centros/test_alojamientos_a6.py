"""A6 (18/12/2026): conservación del parte (AL12) y pago sin el número de la tarjeta (AL13).

Normas releídas en el BOE el 18/12/2026 (copia literal en `servicios/oficios/alojamientos/normativa.md`, §1 ter):
- RD 933/2021, art. 5.3 (tres años «desde la finalización del servicio») y 5.4 (el no profesional no conserva).
- Código Civil, art. 5.1: plazos por años «de fecha a fecha»; sin día equivalente, «el último del mes».
- Reglamento (UE) 2016/679, art. 5.1.e: «no más tiempo del necesario».
- LO 3/2018, art. 32 (bloqueo: no se ven, solo para autoridades, «copiado seguro» con huella y destrucción después) y
  art. 72.1 (las infracciones muy graves «prescribirán a los tres años»: propuesta del plazo de bloqueo).
Nada se bloquea ni se destruye solo: lo confirma el dueño. Todo inventado (documentos 00000000T, tarjeta de prueba
4111 1111 1111 1111, IBAN ES00…).
"""

import json
import sqlite3
from datetime import date, datetime

import pytest
from centros import alojamientos as al
from centros import alojamientos_conservacion as ac
from centros import alojamientos_parte as ap
from centros import app as app_mod
from centros import cifrado, db, demo, perfiles
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

MOMENTO = datetime(2027, 1, 11, 10, 0)
ADULTA = {"nombre": "Lucía", "apellido1": "García", "apellido2": "Prieto", "sexo": "mujer", "documento": "00000000T",
          "soporte": "AAA000000", "tipo_documento": "dni", "nacionalidad": "España", "fecha_nacimiento": "1985-03-04",
          "residencia_direccion": "Calle Falsa 2", "residencia_localidad": "Villaejemplo", "residencia_pais": "España",
          "telefono_movil": "600000102", "correo": "lucia@ejemplo.invalid", "no_consta": ["telefono_fijo"]}


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    perfiles.iniciar_centro(c, "peluqueria", "Apartamentos Ejemplo (inventados)",
                            [perfiles.PersonaAlta(nombre="Dueña Inventada", rol="admin", pin="2580")])
    return c


def _reserva(conn, profesional=True, viajeros=2, llegada="2027-01-11", salida="2027-01-14", unidad="Ático"):
    al.guardar_alojamiento(conn, {"profesional": profesional}, 1, MOMENTO)
    uid = al.crear_unidad(conn, {"nombre": unidad, "tipo": "apartamento", "plazas": 4,
                                 "direccion": "Calle Inventada 1", "habitaciones": 2, "internet": True}, MOMENTO)
    cid = crear_cliente(conn, "Lucía", "García Prieto", telefono="600000101")
    return al.crear_reserva(conn, cid, {"unidad_id": uid, "llegada": llegada, "salida": salida,
                                        "viajeros": viajeros, "precio_cent": 30000, "origen": "directa"}, 1, MOMENTO)


def _con_parte(conn, rid, profesional=True):
    datos = dict(ADULTA) if profesional else {k: v for k, v in ADULTA.items() if k != "soporte"}
    adulta = ap.guardar_viajero(conn, rid, datos, 1, momento=MOMENTO)
    ap.documento_visto(conn, adulta, 1, MOMENTO)
    menor = ap.guardar_viajero(conn, rid, {"nombre": "Pablo", "apellido1": "García", "fecha_nacimiento": "2020-02-02",
                                           "acompanante_id": adulta, "parentesco": "Hijo"}, 1, momento=MOMENTO)
    ap.guardar_pago(conn, rid, {"tipo": "tarjeta", "medio": "Visa ···1111", "titular": "Lucía García",
                                "caducidad": "08/2029", "fecha": "2027-01-11"}, 1, MOMENTO)
    return adulta, menor


# --- El plazo: tres años desde la salida, de fecha a fecha ---------------------------------------------------

def test_tres_anios_de_fecha_a_fecha_codigo_civil_art_5_1():
    # RD 933/2021, art. 5.3, contado como dice el Código Civil, art. 5.1.
    assert ac.conservar_hasta(date(2027, 1, 14)) == date(2030, 1, 14)
    # Sin día equivalente en el mes del vencimiento, «expira el último del mes».
    assert ac.conservar_hasta(date(2028, 2, 29)) == date(2031, 2, 28)


def test_profesional_no_se_propone_antes_del_plazo_y_si_el_dia_siguiente(conn):
    rid = _reserva(conn)
    _con_parte(conn, rid)
    e = ac.estado(conn, rid, date(2030, 1, 14))
    assert e["conservar_hasta"] == "2030-01-14" and e["propuesta"] is False
    assert ac.propuestas(conn, date(2030, 1, 14)) == []
    with pytest.raises(DatoNoValido, match="art. 5.3"):
        ac.bloquear(conn, rid, 1, date(2030, 1, 14))
    e = ac.estado(conn, rid, date(2030, 1, 15))
    assert e["propuesta"] is True and e["articulo"] == "RD 933/2021, art. 5.3"
    assert [x["reserva_id"] for x in ac.propuestas(conn, date(2030, 1, 15))] == [rid]
    # Nada se bloquea solo: proponer no cambia nada.
    assert conn.execute("SELECT COUNT(*) FROM viajero WHERE reserva_id = ?", (rid,)).fetchone()[0] == 2


def test_bloquear_quita_los_datos_y_guarda_copia_cifrada_con_huella(conn):
    rid = _reserva(conn)
    _con_parte(conn, rid)
    b = ac.bloquear(conn, rid, 1, date(2030, 2, 1), datetime(2030, 2, 1, 9, 0))
    assert b["viajeros"] == 2 and b["con_pago"] is True and len(b["huella"]) == 64 and "copia_cifrada" not in b
    # LO 3/2018, art. 32.2: destrucción pasado el plazo de prescripción (propuesta: tres años, art. 72.1).
    assert b["destruir_desde"] == "2033-02-02" and b["puede_destruir"] is False
    assert conn.execute("SELECT COUNT(*) FROM viajero WHERE reserva_id = ?", (rid,)).fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM reserva_pago WHERE reserva_id = ?", (rid,)).fetchone()[0] == 0
    copia = conn.execute("SELECT copia_cifrada FROM parte_bloqueo WHERE reserva_id = ?", (rid,)).fetchone()[0]
    assert copia.startswith(cifrado.PREFIJO_TEXTO) and "Lucía" not in copia and "00000000T" not in copia
    # La reserva se queda (contabilidad); el parte dice que está bloqueado y ya no pide nada.
    assert al._fila_reserva(conn, rid)["precio_cent"] == 30000
    p = ap.parte(conn, rid)
    assert p["bloqueado"] and p["viajeros"] == [] and p["faltan"] == [] and "art. 5.3" in p["resumen"]
    assert ac.propuestas(conn, date(2030, 2, 1)) == []
    with pytest.raises(DatoNoValido, match="ya está bloqueado"):
        ac.bloquear(conn, rid, 1, date(2030, 2, 1))


def test_un_parte_bloqueado_no_se_vuelve_a_rellenar(conn):
    rid = _reserva(conn)
    _con_parte(conn, rid)
    ac.bloquear(conn, rid, 1, date(2030, 2, 1))
    with pytest.raises(DatoNoValido, match="bloqueado"):
        ap.guardar_viajero(conn, rid, {"nombre": "Ana"}, 1, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="bloqueado"):
        ap.guardar_pago(conn, rid, {"tipo": "efectivo"}, 1, MOMENTO)
    # Y en la base, aunque alguien se salte el módulo.
    with pytest.raises(sqlite3.IntegrityError, match="art. 32"):
        conn.execute("INSERT INTO reserva_pago (reserva_id, tipo, persona_id, actualizado) VALUES (?, 'efectivo', 1,"
                     " '2030-02-01')", (rid,))


def test_sin_bloqueo_los_partes_siguen_sin_borrarse_a_mano(conn):
    rid = _reserva(conn)
    adulta, _ = _con_parte(conn, rid)
    with pytest.raises(sqlite3.IntegrityError, match="art. 5.3"):
        conn.execute("DELETE FROM viajero WHERE id = ?", (adulta,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        conn.execute("DELETE FROM reserva_pago WHERE reserva_id = ?", (rid,))


def test_destruir_solo_desde_su_fecha_una_vez_y_el_rastro_no_se_toca(conn):
    rid = _reserva(conn)
    _con_parte(conn, rid)
    ac.bloquear(conn, rid, 1, date(2030, 2, 1))
    with pytest.raises(DatoNoValido, match="art. 72.1"):
        ac.destruir(conn, rid, 1, date(2033, 2, 1))
    # El rastro no se cambia ni se borra (LO 3/2018, art. 32.4: fecha del bloqueo y no manipulación).
    with pytest.raises(sqlite3.IntegrityError, match="no se cambia"):
        conn.execute("UPDATE parte_bloqueo SET huella = ? WHERE reserva_id = ?", ("0" * 64, rid))
    with pytest.raises(sqlite3.IntegrityError, match="no se cambia"):
        conn.execute("UPDATE parte_bloqueo SET copia_cifrada = NULL, destruido = '2031-01-01T00:00:00',"
                     " destruido_por = 1 WHERE reserva_id = ?", (rid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        conn.execute("DELETE FROM parte_bloqueo WHERE reserva_id = ?", (rid,))
    d = ac.destruir(conn, rid, 1, date(2033, 2, 2), datetime(2033, 2, 2, 9, 0))
    assert d["destruido"] == "2033-02-02T09:00:00" and d["puede_destruir"] is False
    assert conn.execute("SELECT copia_cifrada FROM parte_bloqueo WHERE reserva_id = ?", (rid,)).fetchone()[0] is None
    with pytest.raises(DatoNoValido, match="ya está destruida"):
        ac.destruir(conn, rid, 1, date(2033, 3, 1))
    with pytest.raises(DatoNoValido, match="ya se destruyó"):
        ac.abrir_para_autoridad(conn, rid, "Juzgado inventado", "Diligencia 1/2033", 1)


def test_solo_se_abre_para_una_autoridad_y_queda_apuntado(conn):
    rid = _reserva(conn)
    _con_parte(conn, rid)
    ac.bloquear(conn, rid, 1, date(2030, 2, 1))
    with pytest.raises(DatoNoValido, match="autoridad"):
        ac.abrir_para_autoridad(conn, rid, "", "Diligencia 7/2030", 1)
    with pytest.raises(DatoNoValido, match="motivo"):
        ac.abrir_para_autoridad(conn, rid, "Juzgado inventado n.º 1", " ", 1)
    d = ac.abrir_para_autoridad(conn, rid, "Juzgado inventado n.º 1", "Diligencia 7/2030", 1,
                                datetime(2030, 3, 1, 12, 0))
    assert [v["documento"] for v in d["viajeros"]] == ["00000000T", None]
    assert d["viajeros"][1]["acompanante_id"] == d["viajeros"][0]["id"] and d["pago"]["caducidad"] == "08/2029"
    acceso = conn.execute("SELECT autoridad, motivo, persona_id FROM parte_bloqueo_acceso").fetchone()
    assert tuple(acceso) == ("Juzgado inventado n.º 1", "Diligencia 7/2030", 1)
    assert ac.bloqueo(conn, rid, date(2030, 3, 1))["accesos"] == 1


def test_no_profesional_se_propone_al_salir_con_todo_comunicado(conn):
    # RD 933/2021, art. 5.4: no conserva. Pregunta 20.b: borrar después de comunicar (propuesta).
    rid = _reserva(conn, profesional=False, viajeros=1)
    vid = ap.guardar_viajero(conn, rid, {k: v for k, v in ADULTA.items() if k != "soporte"}, 1, momento=MOMENTO)
    ap.documento_visto(conn, vid, 1, MOMENTO)
    ap.guardar_pago(conn, rid, {"tipo": "transferencia", "medio": "ES00 0000 0000 0000 0000 0000",
                                "titular": "Lucía García", "fecha": "2027-01-11"}, 1, MOMENTO)
    hoy = date(2027, 1, 15)
    assert ac.estado(conn, rid, hoy)["propuesta"] is False  # quedan momentos sin comunicar
    ap.apuntar_comunicado(conn, rid, 1, 1, "J-1", datetime(2027, 1, 11, 10, 30))
    ap.registrar_llegada(conn, rid, 1, datetime(2027, 1, 11, 17, 0))
    ap.apuntar_comunicado(conn, rid, 0, 1, "J-2", datetime(2027, 1, 11, 18, 0))
    assert ac.estado(conn, rid, date(2027, 1, 14))["propuesta"] is False  # el día de la salida, todavía no
    e = ac.estado(conn, rid, hoy)
    assert e["propuesta"] is True and "art. 5.4" in e["articulo"] and "20.b" in e["articulo"]
    ac.bloquear(conn, rid, 1, hoy)
    assert ap.parte(conn, rid)["bloqueado"]


def test_anulada_con_pago_cuenta_desde_su_salida(conn):
    rid = _reserva(conn, viajeros=1)
    ap.guardar_pago(conn, rid, {"tipo": "transferencia", "medio": "ES00 0000 0000 0000 0000 0000",
                                "titular": "Lucía García", "fecha": "2027-01-11"}, 1, MOMENTO)
    al.anular_reserva(conn, rid, "No vienen", 1, MOMENTO)
    assert ac.estado(conn, rid, date(2030, 1, 14))["propuesta"] is False
    e = ac.estado(conn, rid, date(2030, 1, 15))
    assert e["anulada"] and e["propuesta"] and e["viajeros"] == 0 and e["con_pago"]
    assert ac.bloquear(conn, rid, 1, date(2030, 1, 15))["con_pago"] is True


def test_sin_datos_no_hay_nada_que_bloquear(conn):
    rid = _reserva(conn)
    assert ac.propuestas(conn, date(2031, 1, 1)) == []
    with pytest.raises(DatoNoValido, match="no tiene datos"):
        ac.bloquear(conn, rid, 1, date(2031, 1, 1))


# --- AL13: el número de la tarjeta no se guarda en ningún tipo de pago ---------------------------------------

def test_numero_de_tarjeta_entero_rechazado_en_cualquier_tipo_y_en_el_titular(conn):
    rid = _reserva(conn)
    # Luhn (ISO/IEC 7812-1): 4111 1111 1111 1111 es un número de prueba, no una tarjeta.
    assert ap.parece_tarjeta("4111 1111 1111 1111") and not ap.parece_tarjeta("4111 1111 1111 1112")
    for tipo in ("otro", "plataforma", "efectivo"):
        with pytest.raises(DatoNoValido, match="no se guarda"):
            ap.guardar_pago(conn, rid, {"tipo": tipo, "medio": "Pagado con 4111-1111-1111-1111"}, 1, MOMENTO)
    with pytest.raises(DatoNoValido, match="no se guarda"):
        ap.guardar_pago(conn, rid, {"tipo": "plataforma", "titular": "Lucía 4111111111111111"}, 1, MOMENTO)
    # El IBAN (A.4.d: «IBAN cuenta bancaria») tiene más de 19 cifras y sí se guarda; un teléfono de Bizum, también.
    ap.guardar_pago(conn, rid, {"tipo": "transferencia", "medio": "ES00 0000 0000 0000 0000 0000"}, 1, MOMENTO)
    ap.guardar_pago(conn, rid, {"tipo": "otro", "medio": "Bizum 600 000 101"}, 1, MOMENTO)
    assert ap.pago(conn, rid)["medio"] == "Bizum 600 000 101"


# --- API: solo el dueño ---------------------------------------------------------------------------------------

def test_api_solo_el_dueno_propone_bloquea_y_abre_para_una_autoridad(monkeypatch, tmp_path):
    ahora = "2031-03-02T09:00"
    monkeypatch.setattr(app_mod, "_ahora", lambda: ahora)
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(c, "alojamientos", ahora=datetime(2027, 1, 11, 9, 0))
    http = TestClient(app_mod.crear_app(c, carpeta_archivos=tmp_path / "archivos"))
    pines = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = c.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": pines[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    for rol in ("recepcion", "profesional"):
        assert http.get("/api/alojamiento/conservacion", headers=cab[rol]).status_code == 403
    r = http.get("/api/alojamiento/conservacion", headers=cab["admin"])
    assert r.status_code == 200, r.text
    propuestas = r.json()["propuestas"]
    assert propuestas and all(x["articulo"] == "RD 933/2021, art. 5.3" for x in propuestas)
    x = next(x for x in propuestas if x["viajeros"])
    rid = x["reserva_id"]
    assert http.post(f"/api/reservas/{rid}/bloquear-parte", headers=cab["recepcion"]).status_code == 403
    r = http.post(f"/api/reservas/{rid}/bloquear-parte", headers=cab["admin"])
    assert r.status_code == 200 and r.json()["viajeros"] == x["viajeros"]
    # Recepción ve que está bloqueado y no ve los datos.
    p = http.get(f"/api/reservas/{rid}/parte", headers=cab["recepcion"]).json()
    assert p["bloqueado"] and p["viajeros"] == [] and p["faltan"] == []
    pide = {"autoridad": "Juzgado inventado n.º 1", "motivo": "Diligencia 3/2031"}
    assert http.post(f"/api/reservas/{rid}/parte-bloqueado", headers=cab["recepcion"], json=pide).status_code == 403
    r = http.post(f"/api/reservas/{rid}/parte-bloqueado", headers=cab["admin"], json=pide)
    assert r.status_code == 200 and len(r.json()["viajeros"]) == x["viajeros"]
    assert c.execute("SELECT COUNT(*) FROM parte_bloqueo_acceso").fetchone()[0] == 1
    # Destruir, todavía no (propuesta de tres años desde el bloqueo).
    r = http.post(f"/api/reservas/{rid}/destruir-parte", headers=cab["admin"])
    assert r.status_code == 400 and "art. 72.1" in r.json()["detalle"]
    lista = http.get("/api/alojamiento/conservacion", headers=cab["admin"]).json()
    assert [b["reserva_id"] for b in lista["bloqueados"]] == [rid]
    assert "copia_cifrada" not in json.dumps(lista) and rid not in [y["reserva_id"] for y in lista["propuestas"]]
    c.close()
