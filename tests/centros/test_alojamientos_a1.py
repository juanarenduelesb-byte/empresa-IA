"""A1 (14/12/2026): base de Alojamientos (AL7 y AL8): datos del alojamiento, unidades y reservas sin solapes.

Norma leída en el BOE el 14/12/2026: RD 933/2021, art. 5.4 (profesional o no) y anexo I (incisos A.1, A.2, A.4.a a
c, B.1 y B.2). La salida no inclusiva es la de `DTEND` en RFC 5545, §3.6.1. Todo inventado: «Apartamentos Ejemplo»,
NIF B00000000, documento 00000000T, teléfonos 600 000 1xx.

El perfil `alojamientos` no está activo todavía (ver el Registro de docs/21 del 14/12): estas pruebas usan las
tablas y el módulo, que no dependen del perfil.
"""

import json
import sqlite3
from datetime import date, datetime

import pytest
from centros import alojamientos as al
from centros import cifrado, db, perfiles
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido

HOY = date(2027, 1, 11)
MOMENTO = datetime(2027, 1, 11, 10, 0)


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    perfiles.iniciar_centro(c, "peluqueria", "Apartamentos Ejemplo (inventados)",
                            [perfiles.PersonaAlta(nombre="Dueña Inventada", rol="admin", pin="2580")])
    return c


def _cliente(conn, nombre="Lucía", apellidos="García Prieto"):
    return crear_cliente(conn, nombre, apellidos, telefono="600000101")


def _unidad(conn, nombre="Ático", plazas=4, **extra):
    return al.crear_unidad(conn, {"nombre": nombre, "tipo": "apartamento", "plazas": plazas, **extra}, MOMENTO)


def _reserva(conn, unidad_id, llegada, salida, cliente=None, **extra):
    datos = {"unidad_id": unidad_id, "llegada": llegada, "salida": salida, "viajeros": 2, "precio_cent": 30000,
             "origen": "directa", **extra}
    return al.crear_reserva(conn, cliente or _cliente(conn), datos, 1, MOMENTO)


# --- Alojamiento: profesional o no y los incisos 1 y 2 del anexo I ---------------------------------------------

def test_sin_datos_lo_primero_es_decir_si_es_profesional(conn):
    assert al.presenta(conn)["faltan"] == [
        {"campo": "profesional", "texto": "Si el alojamiento es profesional o no", "inciso": "art. 5.4"}]
    with pytest.raises(DatoNoValido, match="art. 5.4"):
        al.guardar_alojamiento(conn, {"titular": "Apartamentos Ejemplo"}, 1, MOMENTO)


def test_profesional_pide_a1_y_a2_y_no_b1(conn):
    al.guardar_alojamiento(conn, {"profesional": True, "titular": "Apartamentos Ejemplo SL", "nif": "b-00.000.000"},
                           1, MOMENTO)
    faltan = al.presenta(conn)["faltan"]
    incisos = [f["inciso"] for f in faltan]
    # A.1.a y A.1.b ya están; faltan el resto de A.1 y todo A.2 (la e son localidad y provincia).
    assert incisos == ["A.1.c", "A.1.d", "A.1.e", "A.1.f", "A.1.g", "A.1.h", "A.2.a", "A.2.b", "A.2.c", "A.2.d",
                       "A.2.e", "A.2.e"]
    assert "URL para identificar el anuncio" in [f["texto"] for f in faltan]
    assert al.datos(conn)["nif"] == "B00000000"  # sin puntos ni guiones


def test_no_profesional_pide_b1_con_el_documento_cifrado(conn):
    al.guardar_alojamiento(conn, {"profesional": False, "nombre": "Pilar", "apellido1": "Ortega", "apellido2": "Soto",
                                  "sexo": "mujer", "documento": "00000000-t", "tipo_documento": "dni",
                                  "nacionalidad": "España", "fecha_nacimiento": "1970-05-02",
                                  "telefono": "600000102"}, 1, MOMENTO)
    assert [f["inciso"] for f in al.presenta(conn)["faltan"]] == ["B.1.j"]  # solo el correo
    guardado = conn.execute("SELECT documento_cifrado FROM alojamiento").fetchone()[0]
    assert guardado.startswith(cifrado.PREFIJO_TEXTO) and "00000000T" not in guardado
    assert al.datos(conn)["documento"] == "00000000T"


def test_alojamiento_valida_lo_que_guarda(conn):
    with pytest.raises(DatoNoValido, match="DNI, Pasaporte, TIE"):
        al.guardar_alojamiento(conn, {"profesional": False, "tipo_documento": "carnet"}, 1, MOMENTO)
    with pytest.raises(DatoNoValido, match="@"):
        al.guardar_alojamiento(conn, {"profesional": True, "correo": "sin-arroba"}, 1, MOMENTO)
    with pytest.raises(DatoNoValido, match="anterior a hoy"):
        al.guardar_alojamiento(conn, {"profesional": False, "fecha_nacimiento": "2030-01-01"}, 1, MOMENTO)
    al.guardar_alojamiento(conn, {"profesional": True}, 1, MOMENTO)
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        conn.execute("DELETE FROM alojamiento")


def test_cambiar_solo_lo_que_llega(conn):
    al.guardar_alojamiento(conn, {"profesional": True, "titular": "Apartamentos Ejemplo SL"}, 1, MOMENTO)
    al.guardar_alojamiento(conn, {"municipio": "Villaejemplo"}, 1, MOMENTO)
    d = al.datos(conn)
    assert d["titular"] == "Apartamentos Ejemplo SL" and d["municipio"] == "Villaejemplo" and d["profesional"]


# --- Unidades: datos del inmueble (A.4.c y B.2) -----------------------------------------------------------------

def test_lo_que_falta_de_la_unidad_depende_de_si_es_profesional(conn):
    uid = _unidad(conn)
    assert al.unidad(conn, uid)["faltan"] == []  # sin decir si es profesional, no se sabe qué pide
    al.guardar_alojamiento(conn, {"profesional": True}, 1, MOMENTO)
    assert [f["inciso"] for f in al.unidad(conn, uid)["faltan"]] == ["A.4.c", "A.4.c", "A.4.c"]
    al.cambiar_unidad(conn, uid, {"direccion": "Calle Inventada 1, 3.º", "habitaciones": 2, "internet": False}, HOY)
    assert al.unidad(conn, uid)["faltan"] == []  # «sin Internet» también es un dato
    al.guardar_alojamiento(conn, {"profesional": False}, 1, MOMENTO)
    assert [(f["campo"], f["inciso"]) for f in al.unidad(conn, uid)["faltan"]] == [
        ("codigo_postal", "B.2.a"), ("localidad", "B.2.b")]  # el país viene puesto: España


def test_unidades_sin_nombre_repetido_y_con_plazas(conn):
    _unidad(conn, "Ático")
    with pytest.raises(DatoNoValido, match="Ya hay una unidad"):
        _unidad(conn, "ático")
    with pytest.raises(DatoNoValido, match="Apartamento, Habitación, Casa"):
        al.crear_unidad(conn, {"nombre": "Bajo", "tipo": "chalet", "plazas": 2}, MOMENTO)
    with pytest.raises(DatoNoValido, match="plazas"):
        al.crear_unidad(conn, {"nombre": "Bajo", "tipo": "casa", "plazas": 0}, MOMENTO)


def test_las_unidades_no_se_borran_y_la_baja_espera_a_las_reservas(conn):
    uid = _unidad(conn)
    _reserva(conn, uid, "2027-01-20", "2027-01-23")
    with pytest.raises(DatoNoValido, match="anúlala o cámbiala"):
        al.baja_unidad(conn, uid, "Se vende", HOY)
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        conn.execute("DELETE FROM unidad WHERE id = ?", (uid,))
    otra = _unidad(conn, "Bajo")
    _reserva(conn, otra, "2027-01-02", "2027-01-05")  # ya pasada: no impide la baja
    al.baja_unidad(conn, otra, "Se vende", HOY)
    assert [u["nombre"] for u in al.unidades(conn)] == ["Ático"]
    with pytest.raises(DatoNoValido, match="está de baja"):
        _reserva(conn, otra, "2027-02-01", "2027-02-03")


def test_no_se_bajan_las_plazas_por_debajo_de_una_reserva(conn):
    uid = _unidad(conn, plazas=4)
    _reserva(conn, uid, "2027-01-20", "2027-01-23", viajeros=4)
    with pytest.raises(DatoNoValido, match="lleva 4 viajeros"):
        al.cambiar_unidad(conn, uid, {"plazas": 3}, HOY)


# --- Reservas sin solapes (salida no inclusiva, RFC 5545 §3.6.1) ------------------------------------------------

def test_se_puede_llegar_el_dia_que_sale_la_otra(conn):
    uid = _unidad(conn)
    _reserva(conn, uid, "2027-01-03", "2027-01-06")
    _reserva(conn, uid, "2027-01-06", "2027-01-08")  # la noche del 6 estaba libre
    _reserva(conn, uid, "2027-01-01", "2027-01-03")  # y la del 2 también
    assert conn.execute("SELECT COUNT(*) FROM reserva").fetchone()[0] == 3
    assert al.noches("2027-01-03", "2027-01-06") == 3


@pytest.mark.parametrize("llegada,salida", [("2027-01-05", "2027-01-07"), ("2027-01-02", "2027-01-04"),
                                            ("2027-01-04", "2027-01-05"), ("2027-01-01", "2027-01-10")])
def test_dos_reservas_no_comparten_noche(conn, llegada, salida):
    uid = _unidad(conn)
    _reserva(conn, uid, "2027-01-03", "2027-01-06")
    with pytest.raises(DatoNoValido, match=r"reservada del 3 de enero de 2027 al 6 de enero de 2027 \(RS-2027-1"):
        _reserva(conn, uid, llegada, salida)


def test_la_base_tambien_impide_el_solape(conn):
    uid = _unidad(conn)
    _reserva(conn, uid, "2027-01-03", "2027-01-06")
    with pytest.raises(sqlite3.IntegrityError, match="ya está reservada"):
        conn.execute("INSERT INTO reserva (numero, unidad_id, cliente_id, llegada, hora_llegada, salida, hora_salida,"
                     " viajeros, precio_cent, origen, fecha_contrato, persona_id, creado) VALUES ('RS-2027-9', ?, 1,"
                     " '2027-01-05', '16:00', '2027-01-07', '11:00', 1, 0, 'directa', '2027-01-11', 1, 'x')", (uid,))


def test_otra_unidad_y_las_anuladas_no_cuentan(conn):
    uid, otra = _unidad(conn), _unidad(conn, "Bajo")
    rid = _reserva(conn, uid, "2027-01-03", "2027-01-06")
    _reserva(conn, otra, "2027-01-03", "2027-01-06")
    al.anular_reserva(conn, rid, "El cliente no viene", 1, MOMENTO)
    _reserva(conn, uid, "2027-01-04", "2027-01-05")


def test_el_dia_del_cambio_la_salida_no_puede_ser_despues_de_la_llegada(conn):
    uid = _unidad(conn)
    _reserva(conn, uid, "2027-01-03", "2027-01-06", hora_salida="12:00")
    with pytest.raises(DatoNoValido, match="sale la reserva RS-2027-1 a las 12:00"):
        _reserva(conn, uid, "2027-01-06", "2027-01-08", hora_llegada="11:00")
    _reserva(conn, uid, "2027-01-06", "2027-01-08", hora_llegada="15:00")
    with pytest.raises(DatoNoValido, match="llega la reserva RS-2027-1 a las 16:00"):
        _reserva(conn, uid, "2027-01-01", "2027-01-03", hora_salida="17:00")
    _reserva(conn, uid, "2027-01-01", "2027-01-03", hora_salida="16:00")  # a la misma hora, sí


def test_la_reserva_toma_las_horas_de_la_unidad_y_valida_lo_demas(conn):
    uid = _unidad(conn, plazas=2, hora_llegada="15:00", hora_salida="10:30")
    r = al.reserva(conn, _reserva(conn, uid, "2027-01-03", "2027-01-06"))
    assert (r["hora_llegada"], r["hora_salida"], r["noches"], r["numero"]) == ("15:00", "10:30", 3, "RS-2027-1")
    assert r["fecha_contrato"] == HOY.isoformat()  # A.4.a: fecha del contrato, hoy si no se dice
    with pytest.raises(DatoNoValido, match="caben 2 personas"):
        _reserva(conn, uid, "2027-02-01", "2027-02-03", viajeros=3)
    with pytest.raises(DatoNoValido, match="al menos un día después"):
        _reserva(conn, uid, "2027-02-03", "2027-02-03")
    with pytest.raises(DatoNoValido, match="no es una fecha que exista"):
        _reserva(conn, uid, "2027-02-30", "2027-03-02")
    with pytest.raises(DatoNoValido, match="HH:MM"):
        _reserva(conn, uid, "2027-02-01", "2027-02-03", hora_llegada="25:00")
    with pytest.raises(DatoNoValido, match="directa no lleva"):
        _reserva(conn, uid, "2027-02-01", "2027-02-03", referencia_origen="HM123")
    with pytest.raises(DatoNoValido, match="posterior a hoy"):
        _reserva(conn, uid, "2027-02-01", "2027-02-03", fecha_contrato="2027-01-12")


def test_la_misma_reserva_de_una_plataforma_no_entra_dos_veces(conn):
    uid, otra = _unidad(conn), _unidad(conn, "Bajo")
    _reserva(conn, uid, "2027-01-03", "2027-01-06", origen="airbnb", referencia_origen="HMEJEMPLO1")
    with pytest.raises(DatoNoValido, match="Airbnb HMEJEMPLO1 ya está apuntada"):
        _reserva(conn, otra, "2027-01-03", "2027-01-06", origen="airbnb", referencia_origen="HMEJEMPLO1")
    _reserva(conn, otra, "2027-01-03", "2027-01-06", origen="booking", referencia_origen="HMEJEMPLO1")


# --- Nada se borra: cambios y anulaciones con rastro ------------------------------------------------------------

def test_cambiar_y_anular_dejan_rastro(conn):
    uid, otra = _unidad(conn), _unidad(conn, "Bajo")
    rid = _reserva(conn, uid, "2027-01-03", "2027-01-06")
    al.cambiar_reserva(conn, rid, {"unidad_id": otra, "salida": "2027-01-07"}, 1, "Pide una noche más", MOMENTO)
    al.cambiar_reserva(conn, rid, {"salida": "2027-01-07"}, 1, None, MOMENTO)  # nada cambia: no apunta nada
    al.anular_reserva(conn, rid, "El cliente no viene", 1, MOMENTO)
    r = al.reserva(conn, rid)
    assert r["estado"] == "anulada" and r["version"] == 3
    assert [(h["tipo"], h["motivo"], h["cambia"]) for h in r["historia"]] == [
        ("alta", None, []), ("cambio", "Pide una noche más", ["salida", "unidad_id"]),
        ("anulacion", "El cliente no viene", ["estado"])]
    antes = json.loads(conn.execute("SELECT antes FROM reserva_cambio WHERE version = 2").fetchone()[0])
    assert antes["unidad_id"] == uid and antes["salida"] == "2027-01-06"
    with pytest.raises(DatoNoValido, match="ya está anulada"):
        al.anular_reserva(conn, rid, "Otra vez", 1, MOMENTO)
    with pytest.raises(DatoNoValido, match="motivo"):
        al.anular_reserva(conn, _reserva(conn, uid, "2027-02-01", "2027-02-02"), "  ", 1, MOMENTO)


def test_la_base_no_deja_cambiar_sin_historia_ni_borrar(conn):
    uid = _unidad(conn)
    rid = _reserva(conn, uid, "2027-01-03", "2027-01-06")
    with pytest.raises(sqlite3.IntegrityError, match="apuntándolo antes"):
        conn.execute("UPDATE reserva SET precio_cent = 1 WHERE id = ?", (rid,))
    with pytest.raises(sqlite3.IntegrityError, match="apuntándolo antes"):
        conn.execute("UPDATE reserva SET estado = 'anulada', version = 2 WHERE id = ?", (rid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        conn.execute("DELETE FROM reserva WHERE id = ?", (rid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se cambia"):
        conn.execute("UPDATE reserva_cambio SET motivo = 'x'")
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        conn.execute("DELETE FROM reserva_cambio")
    otro = _cliente(conn, "Pablo", "Navarro Gil")
    conn.execute("INSERT INTO reserva_cambio (reserva_id, version, tipo, antes, despues, persona_id, momento)"
                 " VALUES (?, 2, 'cambio', '{}', '{}', 1, 'x')", (rid,))
    with pytest.raises(sqlite3.IntegrityError, match="no cambia de número ni de titular"):
        conn.execute("UPDATE reserva SET cliente_id = ?, version = 2 WHERE id = ?", (otro, rid))
    otra = _reserva(conn, uid, "2027-02-03", "2027-02-06")
    al.anular_reserva(conn, otra, "No viene", 1, MOMENTO)
    with pytest.raises(sqlite3.IntegrityError, match="anulada ya no cambia"):
        conn.execute("UPDATE reserva SET notas = 'x' WHERE id = ?", (otra,))


def test_el_numero_de_referencia_sigue_por_anio(conn):
    uid = _unidad(conn)
    c = _cliente(conn)
    a = al.crear_reserva(conn, c, {"unidad_id": uid, "llegada": "2027-01-03", "salida": "2027-01-04", "viajeros": 1,
                                   "precio_cent": 0, "origen": "directa"}, 1, MOMENTO)
    b = al.crear_reserva(conn, c, {"unidad_id": uid, "llegada": "2027-01-04", "salida": "2027-01-05", "viajeros": 1,
                                   "precio_cent": 0, "origen": "directa"}, 1, MOMENTO)
    assert [al.reserva(conn, x)["numero"] for x in (a, b)] == ["RS-2027-1", "RS-2027-2"]


# --- Calendario ------------------------------------------------------------------------------------------------

def test_calendario_cuenta_las_noches_dentro_de_la_ventana(conn):
    uid, otra = _unidad(conn), _unidad(conn, "Bajo")
    _reserva(conn, uid, "2027-01-01", "2027-01-04")  # noches 1, 2 y 3: dentro, la 2 y la 3
    _reserva(conn, otra, "2027-01-08", "2027-01-20")  # dentro, solo la noche del 8
    rid = _reserva(conn, uid, "2027-01-05", "2027-01-06")
    al.anular_reserva(conn, rid, "No viene", 1, MOMENTO)
    c = al.calendario(conn, date(2027, 1, 2), 7)  # noches del 2 al 8
    assert c["hasta"] == "2027-01-09"
    assert len(c["reservas"]) == 2 and c["noches_ocupadas"] == 2 + 1 and c["noches_posibles"] == 14
    with pytest.raises(DatoNoValido, match="de 1 a 62"):
        al.calendario(conn, date(2027, 1, 2), 90)


# --- Perfil ------------------------------------------------------------------------------------------------------

def test_un_perfil_con_reservas_necesita_unidades():
    datos = perfiles.cargar("peluqueria").model_dump()
    with pytest.raises(ValueError, match="módulo de unidades"):
        perfiles.Perfil.model_validate({**datos, "modulos": [*datos["modulos"], "reservas"]})
    perfiles.Perfil.model_validate({**datos, "modulos": [*datos["modulos"], "unidades", "reservas"]})
