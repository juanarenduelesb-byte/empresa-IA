"""Segundo repaso de Alojamientos (22/12/2026), leyendo A1 a A11 enteros, por una tanda que no lo construyó.

Norma: la ya leída en el BOE y copiada en `servicios/oficios/alojamientos/normativa.md` (RD 933/2021, arts. 4.2, 4.3 y
6.3 y anexo I) y en `servicios/oficios/concesionario/normativa.md` (Ley 7/2012, art. 7.Uno). Cada prueba fallaba antes
del arreglo. Todo inventado.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime

import pytest
from centros import alojamientos as al
from centros import alojamientos_calendario as ac
from centros import alojamientos_parte as ap
from centros import app as app_mod
from centros import db, demo, perfiles
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

MOMENTO = datetime(2027, 1, 11, 10, 0)
LLEGAN = datetime(2027, 1, 20, 18, 0)
ADULTA = {"nombre": "Lucía", "apellido1": "García", "apellido2": "Prieto", "sexo": "mujer", "documento": "00000000T",
          "soporte": "AAA000000", "tipo_documento": "dni", "nacionalidad": "España", "fecha_nacimiento": "1985-03-04",
          "residencia_direccion": "Calle Falsa 2", "residencia_localidad": "Villaejemplo", "residencia_pais": "España",
          "telefono_movil": "600000102", "correo": "lucia@ejemplo.invalid", "no_consta": ["telefono_fijo"]}


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    perfiles.iniciar_centro(c, "peluqueria", "Apartamentos Ejemplo (inventados)",
                            [perfiles.PersonaAlta(nombre="Dueña Inventada", rol="admin", pin="2580")])
    al.guardar_alojamiento(c, {"profesional": True}, 1, MOMENTO)
    al.crear_unidad(c, {"nombre": "Ático", "tipo": "apartamento", "plazas": 4}, MOMENTO)
    crear_cliente(c, "Lucía", "García Prieto", telefono="600000101")
    return c


def _reserva(conn, llegada="2027-01-20", salida="2027-01-23", viajeros=1, precio=30000):
    return al.crear_reserva(conn, 1, {"unidad_id": 1, "llegada": llegada, "salida": salida, "viajeros": viajeros,
                                      "precio_cent": precio, "origen": "directa"}, 1, MOMENTO)


def _viajero(conn, rid, **otros):
    vid = ap.guardar_viajero(conn, rid, {**ADULTA, **otros}, 1, momento=MOMENTO)
    ap.documento_visto(conn, vid, 1, MOMENTO)
    return vid


def _plazo(conn, rid, tipo, ahora):
    return [p for p in ap.plazos(conn, rid, ahora) if p["tipo"] == tipo]


# --- La llegada (art. 6.3 b) ------------------------------------------------------------------------------------

def test_una_estancia_empezada_no_se_anula_y_su_llegada_sigue_pendiente(conn):
    rid = _reserva(conn)
    ap.registrar_llegada(conn, rid, 1, LLEGAN)
    with pytest.raises(DatoNoValido, match="Ya han llegado"):
        al.anular_reserva(conn, rid, "Se van antes", 1, datetime(2027, 1, 21, 9, 0))
    assert _plazo(conn, rid, "llegada", datetime(2027, 1, 23, 9, 0))[0]["estado"] == "vencido"
    al.anular_reserva(conn, rid, "Era la del Bajo", 1, datetime(2027, 1, 21, 9, 0), llegada_por_error=True)
    assert al.reserva(conn, rid)["historia"][-1]["motivo"] == "Llegada apuntada por error. Era la del Bajo"


def test_se_puede_llegar_de_madrugada_a_una_estancia_de_una_noche(conn):
    rid = _reserva(conn, salida="2027-01-21")
    with pytest.raises(DatoNoValido, match="en esos días"):
        ap.registrar_llegada(conn, rid, 1, datetime(2027, 1, 21, 11, 1))  # la salida es a las 11:00
    ap.registrar_llegada(conn, rid, 1, datetime(2027, 1, 21, 0, 30))
    assert _plazo(conn, rid, "llegada", datetime(2027, 1, 21, 1, 0))[0]["vence"] == "2027-01-22T00:30"


def test_la_llegada_apuntada_tarde_cuenta_desde_que_llegaron_y_se_puede_comunicar(conn):
    rid = _reserva(conn)
    _viajero(conn, rid)
    ap.guardar_pago(conn, rid, {"tipo": "transferencia", "medio": "Transferencia", "titular": "Lucía García",
                                "fecha": "2027-01-12"}, 1, MOMENTO)
    ya_se_han_ido = datetime(2027, 1, 24, 9, 0)
    with pytest.raises(DatoNoValido, match="di cuándo llegaron"):
        ap.registrar_llegada(conn, rid, 1, ya_se_han_ido)
    for mala in (datetime(2027, 1, 19, 23, 0), datetime(2027, 1, 23, 12, 0)):  # antes de la llegada, tras la salida
        with pytest.raises(DatoNoValido, match="en esos días"):
            ap.registrar_llegada(conn, rid, 1, ya_se_han_ido, mala)
    with pytest.raises(DatoNoValido, match="todavía no ha llegado"):
        ap.registrar_llegada(conn, rid, 1, datetime(2027, 1, 20, 17, 0), LLEGAN)
    ap.registrar_llegada(conn, rid, 1, ya_se_han_ido, LLEGAN)
    assert tuple(conn.execute("SELECT momento, apuntada FROM reserva_llegada").fetchone()) == (
        "2027-01-20T18:00:00", "2027-01-24T09:00:00")
    assert _plazo(conn, rid, "llegada", ya_se_han_ido)[0]["estado"] == "vencido"  # y no un plazo nuevo de 24 horas
    ap.apuntar_comunicado(conn, rid, 0, 1, momento=ya_se_han_ido)
    assert _plazo(conn, rid, "llegada", ya_se_han_ido)[0]["estado"] == "fuera de plazo"


def test_la_base_no_admite_una_llegada_apuntada_antes_de_ocurrir(conn):
    rid = _reserva(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO reserva_llegada (reserva_id, momento, persona_id, apuntada)"
                     " VALUES (?, '2027-01-20T18:00:00', 1, '2027-01-20T17:00:00')", (rid,))


def test_tras_llegar_la_estancia_no_se_mueve_a_otros_dias(conn):
    rid = _reserva(conn)
    ap.registrar_llegada(conn, rid, 1, LLEGAN)
    luego = datetime(2027, 1, 21, 9, 0)
    with pytest.raises(DatoNoValido, match="Ya han llegado"):
        al.cambiar_reserva(conn, rid, {"llegada": "2027-02-20", "salida": "2027-02-23"}, 1, None, luego)
    al.cambiar_reserva(conn, rid, {"salida": "2027-01-22"}, 1, "Se van un día antes", luego)
    assert al.reserva(conn, rid)["salida"] == "2027-01-22"


# --- El parte (arts. 4.2 y 4.3, anexo I) ------------------------------------------------------------------------

@pytest.mark.parametrize("cambio", [{"documento": "00000001R"}, {"apellido1": "Gracia"},
                                    {"fecha_nacimiento": "1985-03-05"}, {"soporte": "AAA000001"}])
def test_si_cambia_un_dato_del_documento_hay_que_volver_a_verlo(conn, cambio):
    rid = _reserva(conn)
    vid = _viajero(conn, rid)
    ap.guardar_viajero(conn, rid, {"correo": "otra@ejemplo.invalid"}, 1, viajero_id=vid, momento=LLEGAN)
    assert ap.viajeros(conn, rid)[0]["faltan"] == []  # el correo no sale en el documento
    ap.guardar_viajero(conn, rid, cambio, 1, viajero_id=vid, momento=LLEGAN)
    v = ap.viajeros(conn, rid)[0]
    assert v["documento_visto"] is None and [f["inciso"] for f in v["faltan"]] == ["art. 4.3"]


def test_el_adulto_que_acompana_sigue_teniendo_que_ser_adulto(conn):
    rid = _reserva(conn, viajeros=2)
    madre = _viajero(conn, rid)
    _viajero(conn, rid, nombre="Mario", documento="00000001R", fecha_nacimiento="2018-06-01", acompanante_id=madre,
             parentesco="hijo")
    assert [v["faltan"] for v in ap.viajeros(conn, rid)] == [[], []]
    ap.guardar_viajero(conn, rid, {"fecha_nacimiento": "2011-03-04"}, 1, viajero_id=madre, momento=MOMENTO)
    [falta] = ap.viajeros(conn, rid)[1]["faltan"]
    assert falta["campo"] == "acompanante_id" and "tiene 15 años" in falta["texto"]


def test_solo_abre_otro_plazo_lo_que_va_en_el_anexo(conn):
    rid = _reserva(conn)
    for cambio in ({"notas": "Piden una cuna"}, {"precio_cent": 31000}):
        al.cambiar_reserva(conn, rid, cambio, 1, None, MOMENTO)
    assert _plazo(conn, rid, "cambio", MOMENTO) == []
    al.cambiar_reserva(conn, rid, {"viajeros": 2}, 1, None, MOMENTO)
    [p] = _plazo(conn, rid, "cambio", MOMENTO)
    assert p["version"] == 4 and p["estado"] == "pendiente"
    # Uno que ya se apuntó como comunicado no desaparece de la lista.
    al.cambiar_reserva(conn, rid, {"notas": None}, 1, None, MOMENTO)
    conn.execute("INSERT INTO parte_comunicado (reserva_id, version, momento, persona_id) VALUES (?, 5, ?, 1)",
                 (rid, "2027-01-11T11:00:00"))
    assert [x["version"] for x in _plazo(conn, rid, "cambio", MOMENTO)] == [4, 5]


def test_avisa_si_el_parte_cambia_despues_de_comunicarlo(conn):
    rid = _reserva(conn)
    vid = _viajero(conn, rid)
    ap.guardar_pago(conn, rid, {"tipo": "transferencia", "medio": "Transferencia", "titular": "Lucía García",
                                "fecha": "2027-01-12"}, 1, MOMENTO)
    ap.registrar_llegada(conn, rid, 1, LLEGAN)
    ap.apuntar_comunicado(conn, rid, 0, 1, momento=datetime(2027, 1, 20, 19, 0))
    luego = datetime(2027, 1, 21, 9, 0)
    ap.guardar_viajero(conn, rid, {"correo": ADULTA["correo"]}, 1, viajero_id=vid, momento=luego)  # nada cambia
    assert _plazo(conn, rid, "llegada", luego)[0]["aviso"] is None
    ap.guardar_viajero(conn, rid, {"correo": "otra@ejemplo.invalid"}, 1, viajero_id=vid, momento=luego)
    p = _plazo(conn, rid, "llegada", luego)[0]
    assert p["estado"] == "a tiempo" and "ha cambiado después de comunicarlo (el 21/01/2027)" in p["aviso"]


def test_mas_partes_que_viajeros_se_dice_en_el_resumen(conn):
    rid = _reserva(conn, viajeros=2)
    _viajero(conn, rid)
    _viajero(conn, rid, documento="00000001R")
    assert ap.parte(conn, rid)["sobran"] == 0
    al.cambiar_reserva(conn, rid, {"viajeros": 1}, 1, "Viene uno menos", MOMENTO)
    p = ap.parte(conn, rid)
    assert p["sobran"] == 1 and "hay 2 partes de viajeros y la reserva dice 1" in p["resumen"]


def test_al_pasar_a_no_profesional_se_puede_seguir_con_los_partes_de_antes(conn):
    rid = _reserva(conn)
    vid = _viajero(conn, rid)
    al.guardar_alojamiento(conn, {"profesional": False}, 1, MOMENTO)
    ap.guardar_viajero(conn, rid, {"correo": "otra@ejemplo.invalid"}, 1, viajero_id=vid, momento=MOMENTO)
    v = ap.viajeros(conn, rid)[0]
    assert v["correo"] == "otra@ejemplo.invalid" and v["soporte"] is None  # el anexo B.3 no pide el soporte
    with pytest.raises(DatoNoValido, match="A.3.f"):
        ap.guardar_viajero(conn, rid, {"soporte": "AAA000000"}, 1, viajero_id=vid, momento=MOMENTO)


@pytest.mark.parametrize(("tipo", "precio", "avisa"), [("efectivo", 100000, True), ("efectivo", 99999, False),
                                                       ("transferencia", 100000, False)])
def test_avisa_del_efectivo_desde_mil_euros_sin_impedir_que_el_parte_diga_la_verdad(conn, tipo, precio, avisa):
    rid = _reserva(conn, precio=precio)
    ap.guardar_pago(conn, rid, {"tipo": tipo, "titular": "Lucía García"}, 1, MOMENTO)
    p = ap.parte(conn, rid)
    assert p["pago"]["tipo"] == tipo
    assert ("Ley 7/2012, art. 7.Uno" in (p["aviso_efectivo"] or "")) is avisa


# --- Unidades y calendarios de plataformas ----------------------------------------------------------------------

def test_una_estancia_pasada_de_una_unidad_de_baja_se_corrige_pero_no_se_mueve(conn):
    rid = _reserva(conn)
    al.baja_unidad(conn, 1, "Se vende", date(2027, 2, 1))
    al.cambiar_reserva(conn, rid, {"precio_cent": 28000}, 1, "Precio mal apuntado", datetime(2027, 2, 2, 9, 0))
    assert al.reserva(conn, rid)["precio_cent"] == 28000
    with pytest.raises(DatoNoValido, match="de baja"):
        al.cambiar_reserva(conn, rid, {"salida": "2027-02-10"}, 1, None, datetime(2027, 2, 2, 9, 0))


def _bloqueo(conn):
    cal = ac.crear_calendario(conn, 1, "booking", 1, momento=MOMENTO)
    ics = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Inventada//Prueba//ES\r\nBEGIN:VEVENT\r\nUID:1@b.invalid\r\n"
           "DTSTAMP:20270101T000000Z\r\nDTSTART;VALUE=DATE:20270120\r\nDTEND;VALUE=DATE:20270123\r\nEND:VEVENT\r\n"
           "END:VCALENDAR\r\n")
    ac.importar(conn, cal, ics.encode(), 1, momento=MOMENTO)
    return ac.bloqueos(conn, 1, MOMENTO.date())[0]["id"]


def test_un_bloqueo_con_su_reserva_anulada_se_puede_volver_a_decidir(conn):
    bid = _bloqueo(conn)
    datos = {"viajeros": 1, "precio_cent": 30000}
    primera = ac.completar(conn, bid, 1, datos, 1, MOMENTO)
    assert ac.bloqueos(conn, 1, MOMENTO.date())[0]["por_decidir"] is False
    with pytest.raises(DatoNoValido, match="ya es una reserva"):
        ac.completar(conn, bid, 1, datos, 1, MOMENTO)
    al.anular_reserva(conn, primera, "Era otro titular", 1, MOMENTO)
    b = ac.bloqueos(conn, 1, MOMENTO.date())[0]
    assert b["por_decidir"] is True and "está anulada" in b["aviso"]
    segunda = ac.completar(conn, bid, 1, datos, 1, MOMENTO)
    assert ac.bloqueos(conn, 1, MOMENTO.date())[0]["reserva_id"] == segunda != primera
    al.anular_reserva(conn, segunda, "No viene nadie", 1, MOMENTO)
    ac.no_es_problema(conn, bid, "Lo cierro yo en la plataforma", 1, MOMENTO)
    b = ac.bloqueos(conn, 1, MOMENTO.date())[0]
    assert (b["reserva_id"], b["ignorado_motivo"]) == (None, "Lo cierro yo en la plataforma")


# --- La API: decir cuándo llegaron, y que la llegada fue un error solo lo dice el dueño ----------------------------

def test_api_llegada_con_su_hora_y_anular_por_error_solo_el_dueno(monkeypatch, tmp_path):
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T09:00")
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(c, "alojamientos", ahora=datetime(2027, 1, 11, 9, 0))
    http = TestClient(app_mod.crear_app(c, carpeta_archivos=tmp_path / "archivos"))
    pines = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = c.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        t = http.post("/api/sesion", json={"persona_id": p["id"], "pin": pines[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": f"Bearer {t}"}
    uid = http.post("/api/unidades", headers=cab["admin"],
                    json={"nombre": "Prueba", "tipo": "apartamento", "plazas": 2}).json()["id"]
    r = http.post("/api/clientes/1/reservas", headers=cab["recepcion"],
                  json={"unidad_id": uid, "llegada": "2027-01-10", "salida": "2027-01-12", "viajeros": 1,
                        "precio_cent": 9000, "origen": "directa"}).json()
    assert r["llegada_apuntada"] is False
    ruta = f"/api/reservas/{r['id']}"
    for mala in ("ayer", "2027-01-10T25:00", "2027-13-10T10:00"):
        assert http.post(f"{ruta}/llegada", headers=cab["recepcion"], json={"cuando": mala}).status_code in (400, 422)
    assert http.post(f"{ruta}/llegada", headers=cab["profesional"], json={}).status_code == 403
    p = http.post(f"{ruta}/llegada", headers=cab["recepcion"], json={"cuando": "2027-01-10T21:15"})
    assert p.status_code == 200, p.text
    assert next(x for x in p.json()["plazos"] if x["tipo"] == "llegada")["vence"] == "2027-01-11T21:15"
    assert http.get(ruta, headers=cab["recepcion"]).json()["llegada_apuntada"] is True
    error = {"motivo": "No han estado", "llegada_por_error": True}
    assert http.post(f"{ruta}/anular", headers=cab["recepcion"], json={"motivo": "x"}).status_code in (400, 422)
    assert http.post(f"{ruta}/anular", headers=cab["recepcion"], json=error).status_code == 403
    assert c.execute("SELECT estado FROM reserva WHERE id = ?", (r["id"],)).fetchone()[0] == "confirmada"
    assert http.post(f"{ruta}/anular", headers=cab["admin"], json=error).json()["estado"] == "anulada"
    c.close()
