"""A3 (15/12/2026): calendarios de Airbnb, Booking.com y Vrbo (AL3 con lo que de verdad hace, y AL14).

Estándar releído el 15/12/2026 en https://www.rfc-editor.org/rfc/rfc5545.txt: §3.1 (plegado de 75 octetos), §3.1.4
(UTF-8), §3.3.6 (DURATION), §3.3.11 (escapes), §3.6 y §3.7.4 (PRODID y VERSION 2.0), §3.6.1 (DTEND no inclusivo; DATE
sin final dura un día), §3.8.1.11 (CANCELLED), §3.8.2.7 (TRANSPARENT), §3.8.4.7 (UID único) y §3.8.7.2 (DTSTAMP en
UTC). Ayudas de Airbnb, Vrbo y Booking leídas el 14/12/2026: dan fechas bloqueadas, no huéspedes, y no al instante.
Todo inventado: «Apartamentos Ejemplo», UID de prueba y huéspedes que no existen.
"""

import sqlite3
from datetime import UTC, datetime

import pytest
from centros import alojamientos as al
from centros import alojamientos_calendario as ac
from centros import db, perfiles
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido

MOMENTO = datetime(2027, 1, 11, 10, 0)
HOY = MOMENTO.date()
EN_UTC = datetime(2027, 1, 11, 9, 0, tzinfo=UTC)


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    perfiles.iniciar_centro(c, "peluqueria", "Apartamentos Ejemplo (inventados)",
                            [perfiles.PersonaAlta(nombre="Dueña Inventada", rol="admin", pin="2580")])
    al.guardar_alojamiento(c, {"profesional": True}, 1, MOMENTO)
    return c


def _unidad(conn, nombre="Ático"):
    return al.crear_unidad(conn, {"nombre": nombre, "tipo": "apartamento", "plazas": 4}, MOMENTO)


def _ics(*eventos: str, cabecera: str = "VERSION:2.0\r\nPRODID:-//Inventada//Prueba//ES\r\n") -> bytes:
    return ("BEGIN:VCALENDAR\r\n" + cabecera + "".join(eventos) + "END:VCALENDAR\r\n").encode()


def _ev(uid: str, inicio: str, fin: str | None = None, extra: str = "") -> str:
    final = f"DTEND;VALUE=DATE:{fin}\r\n" if fin else ""
    return (f"BEGIN:VEVENT\r\nUID:{uid}\r\nDTSTAMP:20270101T000000Z\r\nDTSTART;VALUE=DATE:{inicio}\r\n{final}"
            f"SUMMARY:Reserved\r\n{extra}END:VEVENT\r\n")


def _reserva(conn, uid, llegada, salida, origen="directa"):
    cid = crear_cliente(conn, "Lucía", "García Prieto", telefono="600000101")
    return al.crear_reserva(conn, cid, {"unidad_id": uid, "llegada": llegada, "salida": salida, "viajeros": 2,
                                        "precio_cent": 30000, "origen": origen}, 1, MOMENTO)


# --- Leer (RFC 5545) -------------------------------------------------------------------------------------------

def test_dtend_no_inclusivo_y_date_sin_final_dura_un_dia():
    # §3.6.1: DTEND «non-inclusive»; DATE sin DTEND ni DURATION «the event's duration is taken to be one day».
    leido = ac.leer_ics(_ics(_ev("a@prueba.invalid", "20270120", "20270123"), _ev("b@prueba.invalid", "20270201")))
    a, b = leido["eventos"]
    assert (a["llegada"], a["salida"]) == ("2027-01-20", "2027-01-23")
    assert (b["llegada"], b["salida"]) == ("2027-02-01", "2027-02-02")


def test_lineas_plegadas_se_despliegan():
    # §3.1: «Any sequence of CRLF followed immediately by a single linear white-space character is ignored».
    ev = _ev("plegado@prueba.invalid", "20270120", "20270122").replace("SUMMARY:Reserved",
                                                                        "SUMMARY:Airbnb (No\r\n t available)")
    assert ac.leer_ics(_ics(ev))["eventos"][0]["resumen"] == "Airbnb (Not available)"
    # Con LF solo (archivo guardado en otro sistema) también se lee.
    assert ac.leer_ics(_ics(ev).replace(b"\r\n", b"\n"))["eventos"][0]["resumen"] == "Airbnb (Not available)"


def test_duracion_con_hora_cancelado_transparente_y_repetido():
    leido = ac.leer_ics(_ics(
        "BEGIN:VEVENT\r\nUID:d@p.invalid\r\nDTSTART;VALUE=DATE:20270120\r\nDURATION:P1W\r\nEND:VEVENT\r\n",
        "BEGIN:VEVENT\r\nUID:h@p.invalid\r\nDTSTART:20270301T160000Z\r\nDTEND:20270303T110000Z\r\nEND:VEVENT\r\n",
        _ev("c@p.invalid", "20270401", "20270403", "STATUS:CANCELLED\r\n"),
        _ev("t@p.invalid", "20270501", "20270503", "TRANSP:TRANSPARENT\r\n"),
        _ev("r@p.invalid", "20270601", "20270602", "RRULE:FREQ=WEEKLY\r\n"),
        "BEGIN:VEVENT\r\nUID:z@p.invalid\r\nDTSTART:20270701T100000Z\r\nEND:VEVENT\r\n"))
    por_uid = {e["uid"]: e for e in leido["eventos"]}
    assert por_uid["d@p.invalid"]["salida"] == "2027-01-27"  # §3.3.6, dur-week
    assert (por_uid["h@p.invalid"]["llegada"], por_uid["h@p.invalid"]["salida"]) == ("2027-03-01", "2027-03-03")
    assert por_uid["c@p.invalid"]["anulado"] is True  # §3.8.1.11
    motivos = {d["uid"]: d["motivo"] for d in leido["descartados"]}
    assert "§3.8.2.7" in motivos["t@p.invalid"]
    assert "RRULE" in motivos["r@p.invalid"]
    assert "§3.6.1" in motivos["z@p.invalid"]  # con hora y sin final: no ocupa ninguna noche


def test_sin_uid_uid_repetido_y_escapes():
    leido = ac.leer_ics(_ics(
        "BEGIN:VEVENT\r\nDTSTART;VALUE=DATE:20270120\r\nEND:VEVENT\r\n",
        _ev("x@p.invalid", "20270120", "20270121").replace("Reserved", "Casa\\, Ático\\; 2\\nnoches"),
        _ev("x@p.invalid", "20270125", "20270126")))
    assert [m["motivo"] for m in leido["descartados"]][0].endswith("§3.8.4.7: obligatorio)")
    assert "repetido" in leido["descartados"][1]["motivo"]
    assert leido["eventos"][0]["resumen"] == "Casa, Ático; 2 noches"  # §3.3.11


def test_no_es_un_calendario_y_lo_que_le_falta():
    with pytest.raises(DatoNoValido, match="BEGIN:VCALENDAR"):
        ac.leer_ics(b"Nombre;Llegada\r\nLucia;2027-01-20\r\n")
    with pytest.raises(DatoNoValido, match="UTF-8"):
        ac.leer_ics("BEGIN:VCALENDAR\r\nSUMMARY:Ático\r\nEND:VCALENDAR\r\n".encode("latin-1"))
    with pytest.raises(DatoNoValido, match="END:VCALENDAR"):
        ac.leer_ics(b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\n")
    avisos = ac.leer_ics(_ics(_ev("a@p.invalid", "20270120", "20270121"), cabecera=""))["avisos"]
    assert any("PRODID" in a for a in avisos) and any("VERSION" in a for a in avisos)  # §3.6


# --- Importar desde archivo, sin duplicar ----------------------------------------------------------------------

def test_importar_dos_veces_no_duplica_por_uid(conn):
    u = _unidad(conn)
    cal = ac.crear_calendario(conn, u, "airbnb", 1, momento=MOMENTO)
    archivo = _ics(_ev("1@airbnb.invalid", "20270120", "20270123"), _ev("2@airbnb.invalid", "20270201", "20270205"))
    primera = ac.importar(conn, cal, archivo, 1, "airbnb.ics", MOMENTO)
    segunda = ac.importar(conn, cal, archivo, 1, "airbnb.ics", MOMENTO)
    assert (primera["nuevos"], segunda["nuevos"], segunda["iguales"]) == (2, 0, 2)
    assert conn.execute("SELECT COUNT(*) FROM bloqueo_externo").fetchone()[0] == 2
    assert conn.execute("SELECT COUNT(*) FROM importacion_calendario").fetchone()[0] == 2


def test_vista_previa_no_toca_la_base(conn):
    u = _unidad(conn)
    cal = ac.crear_calendario(conn, u, "vrbo", 1, momento=MOMENTO)
    previa = ac.vista_previa(conn, cal, _ics(_ev("1@vrbo.invalid", "20270120", "20270123")), HOY)
    assert previa["nuevos"] == 1
    assert conn.execute("SELECT COUNT(*) FROM bloqueo_externo").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM importacion_calendario").fetchone()[0] == 0


def test_cambia_de_fechas_se_retira_y_lo_pasado_no_entra(conn):
    u = _unidad(conn)
    cal = ac.crear_calendario(conn, u, "booking", 1, momento=MOMENTO)
    ac.importar(conn, cal, _ics(_ev("1@b.invalid", "20270120", "20270123"), _ev("2@b.invalid", "20270201", "20270203"),
                                _ev("viejo@b.invalid", "20261201", "20261205")), 1, momento=MOMENTO)
    assert conn.execute("SELECT COUNT(*) FROM bloqueo_externo").fetchone()[0] == 2  # lo pasado no se importa
    r = ac.importar(conn, cal, _ics(_ev("1@b.invalid", "20270121", "20270123"),
                                    _ev("2@b.invalid", "20270201", "20270203", "STATUS:CANCELLED\r\n")),
                    1, momento=MOMENTO)
    assert (r["cambiados"], r["retirados"], r["anulados"]) == (1, 1, 1)
    filas = {f["uid"]: f for f in conn.execute("SELECT * FROM bloqueo_externo")}
    assert filas["1@b.invalid"]["llegada"] == "2027-01-21"
    assert filas["2@b.invalid"]["estado"] == "retirado"  # no se borra
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        conn.execute("DELETE FROM bloqueo_externo")
    detalle = conn.execute("SELECT detalle FROM importacion_calendario ORDER BY id DESC").fetchone()[0]
    assert '"antes": {"llegada": "2027-01-20"' in detalle
    with pytest.raises(sqlite3.IntegrityError, match="no se cambia"):
        conn.execute("UPDATE importacion_calendario SET nuevos = 9")


# --- Solapes: se avisan, no se impiden ------------------------------------------------------------------------

def test_solape_con_reserva_y_entre_plataformas_con_salida_no_inclusiva(conn):
    u = _unidad(conn)
    _reserva(conn, u, "2027-01-20", "2027-01-23")
    airbnb = ac.crear_calendario(conn, u, "airbnb", 1, momento=MOMENTO)
    booking = ac.crear_calendario(conn, u, "booking", 1, momento=MOMENTO)
    # Llega el 23, el día que sale la reserva: no es solape (§3.6.1).
    r = ac.importar(conn, airbnb, _ics(_ev("1@a.invalid", "20270123", "20270126"),
                                       _ev("2@a.invalid", "20270122", "20270123")), 1, momento=MOMENTO)
    assert [s["con"] for s in r["solapes"]] == ["reserva"]
    assert r["solapes"][0]["desde"] == "2027-01-22" and "doble reserva" in r["solapes"][0]["texto"]
    previa = ac.vista_previa(conn, booking, _ics(_ev("9@b.invalid", "20270125", "20270128")), HOY)
    assert any(s["con"] == "bloqueo" and s["desde"] == "2027-01-25" for s in previa["solapes"])
    # El solape no impide nada: el bloqueo de Airbnb está dentro aunque choque con la reserva.
    assert len(ac.bloqueos(conn, u, HOY)) == 2


def test_no_es_problema_deja_de_avisar_hasta_que_cambien_las_fechas(conn):
    u = _unidad(conn)
    rid = _reserva(conn, u, "2027-01-20", "2027-01-23")
    cal = ac.crear_calendario(conn, u, "airbnb", 1, momento=MOMENTO)
    ac.importar(conn, cal, _ics(_ev("1@a.invalid", "20270121", "20270122")), 1, momento=MOMENTO)
    assert ac.solapes_de_reserva(conn, rid, HOY)
    b = ac.bloqueos(conn, u, HOY)[0]
    with pytest.raises(DatoNoValido, match="motivo"):
        ac.no_es_problema(conn, b["id"], " ", 1, MOMENTO)
    ac.no_es_problema(conn, b["id"], "Lo cerré yo en Airbnb para pintar", 1, MOMENTO)
    assert ac.solapes(conn, u, HOY) == []
    ac.importar(conn, cal, _ics(_ev("1@a.invalid", "20270121", "20270123")), 1, momento=MOMENTO)
    assert ac.solapes(conn, u, HOY)  # nuevas fechas: vuelve a avisar


# --- Completar o enlazar: un bloqueo nunca crea una reserva solo -----------------------------------------------

def test_completar_crea_la_reserva_con_las_fechas_del_bloqueo(conn):
    u = _unidad(conn)
    cal = ac.crear_calendario(conn, u, "airbnb", 1, momento=MOMENTO)
    ac.importar(conn, cal, _ics(_ev("1@a.invalid", "20270120", "20270123")), 1, momento=MOMENTO)
    assert conn.execute("SELECT COUNT(*) FROM reserva").fetchone()[0] == 0  # no entra sola
    b = ac.bloqueos(conn, u, HOY)[0]
    assert "parte de viajeros" in b["aviso"]
    cid = crear_cliente(conn, "Marta", "Inventada Ruiz", telefono="600000103")
    rid = ac.completar(conn, b["id"], cid, {"viajeros": 2, "precio_cent": 45000, "referencia_origen": "HMPRUEBA1",
                                            "llegada": "2027-03-01"}, 1, MOMENTO)
    r = al.reserva(conn, rid)
    assert (r["llegada"], r["salida"], r["origen"]) == ("2027-01-20", "2027-01-23", "airbnb")
    assert ac.solapes(conn, u, HOY) == [] and ac.bloqueos(conn, u, HOY)[0]["aviso"] is None
    with pytest.raises(DatoNoValido, match="ya es una reserva"):
        ac.completar(conn, b["id"], cid, {"viajeros": 1, "precio_cent": 0}, 1, MOMENTO)


def test_completar_dias_despues_no_esconde_el_retraso_del_parte(conn):
    # Repaso 15/12: RD 933/2021, art. 6.3 a), las 24 horas cuentan «al realizar la reserva». Si se completa el 13 un
    # bloqueo visto el 11 y no se dice cuándo se reservó, la reserva ya existía el 11: no vale «hoy».
    u = _unidad(conn)
    cal = ac.crear_calendario(conn, u, "booking", 1, momento=MOMENTO)
    ac.importar(conn, cal, _ics(_ev("1@b.invalid", "20270120", "20270123")), 1, momento=MOMENTO)
    b = ac.bloqueos(conn, u, HOY)[0]
    cid = crear_cliente(conn, "Marta", "Inventada Ruiz", telefono="600000103")
    rid = ac.completar(conn, b["id"], cid, {"viajeros": 2, "precio_cent": 1000}, 1, datetime(2027, 1, 13, 9, 0))
    assert al.reserva(conn, rid)["fecha_contrato"] == "2027-01-11"
    # Si el dueño sabe la fecha (la de la plataforma), manda la suya.
    ac.importar(conn, cal, _ics(_ev("1@b.invalid", "20270120", "20270123"), _ev("2@b.invalid", "20270201", "20270203")),
                1, momento=MOMENTO)
    otro = next(x for x in ac.bloqueos(conn, u, HOY) if x["uid"] == "2@b.invalid")
    rid2 = ac.completar(conn, otro["id"], cid, {"viajeros": 2, "precio_cent": 1000, "fecha_contrato": "2027-01-05"}, 1,
                        datetime(2027, 1, 13, 9, 0))
    assert al.reserva(conn, rid2)["fecha_contrato"] == "2027-01-05"


def test_completar_que_choca_con_otra_reserva_no_se_crea(conn):
    u = _unidad(conn)
    _reserva(conn, u, "2027-01-21", "2027-01-24")
    cal = ac.crear_calendario(conn, u, "vrbo", 1, momento=MOMENTO)
    ac.importar(conn, cal, _ics(_ev("1@v.invalid", "20270120", "20270123")), 1, momento=MOMENTO)
    b = ac.bloqueos(conn, u, HOY)[0]
    cid = crear_cliente(conn, "Marta", "Inventada Ruiz", telefono="600000103")
    with pytest.raises(DatoNoValido, match="ya está reservada"):
        ac.completar(conn, b["id"], cid, {"viajeros": 2, "precio_cent": 1000}, 1, MOMENTO)


def test_enlazar_y_aviso_si_la_plataforma_cambia_o_retira(conn):
    u = _unidad(conn)
    rid = _reserva(conn, u, "2027-01-20", "2027-01-23", origen="booking")
    cal = ac.crear_calendario(conn, u, "booking", 1, momento=MOMENTO)
    ac.importar(conn, cal, _ics(_ev("1@b.invalid", "20270120", "20270123")), 1, momento=MOMENTO)
    b = ac.bloqueos(conn, u, HOY)[0]
    otra = _unidad(conn, "Bajo")
    with pytest.raises(DatoNoValido, match="otra unidad"):
        ac.enlazar(conn, b["id"], _reserva(conn, otra, "2027-01-20", "2027-01-23"), 1, MOMENTO)
    ac.enlazar(conn, b["id"], rid, 1, MOMENTO)
    assert ac.solapes(conn, u, HOY) == []
    r = ac.importar(conn, cal, _ics(_ev("1@b.invalid", "20270120", "20270124")), 1, momento=MOMENTO)
    assert any("RS-2027-1" in a and "el programa no la toca" in a for a in r["avisos"])
    assert al.reserva(conn, rid)["salida"] == "2027-01-23"  # la reserva no cambia sola
    r = ac.importar(conn, cal, _ics(), 1, momento=MOMENTO)
    assert any("no la anula" in a for a in r["avisos"])
    assert al.reserva(conn, rid)["estado"] == "confirmada"


# --- Exportar (RFC 5545) ---------------------------------------------------------------------------------------

def test_exportar_cumple_el_rfc_y_no_saca_datos_del_huesped(conn):
    u = _unidad(conn)
    _reserva(conn, u, "2027-01-20", "2027-01-23")
    texto = ac.exportar_ics(conn, u, momento=EN_UTC)
    assert texto.startswith("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:")  # §3.6 y §3.7.4
    assert texto.endswith("END:VCALENDAR\r\n") and "\n" not in texto.replace("\r\n", "")
    assert "DTSTART;VALUE=DATE:20270120\r\nDTEND;VALUE=DATE:20270123" in texto  # §3.6.1, DTEND no inclusivo
    assert "DTSTAMP:20270111T090000Z" in texto  # §3.8.7.2, en UTC
    assert "Lucía" not in texto and "García" not in texto and "600000101" not in texto
    assert all(len(linea.encode()) <= 75 for linea in texto.split("\r\n"))  # §3.1
    leido = ac.leer_ics(texto.encode())  # lo que exporta, lo lee
    assert leido["avisos"] == [] and len(leido["eventos"]) == 1
    with pytest.raises(DatoNoValido, match="UTC"):
        ac.exportar_ics(conn, u, momento=MOMENTO)


def test_plegar_no_parte_un_caracter_y_uid_estable(conn):
    linea = "X-WR-CALNAME:" + "Ático con vistas " * 8
    plegada = ac._plegar(linea)
    assert all(len(t.encode()) <= 75 for t in plegada.split("\r\n"))
    assert ac._desplegar(plegada) == [linea]  # §3.1, ida y vuelta
    u = _unidad(conn)
    _reserva(conn, u, "2027-01-20", "2027-01-23")
    assert ac.exportar_ics(conn, u, momento=EN_UTC) == ac.exportar_ics(conn, u, momento=EN_UTC)


def test_exportar_para_una_plataforma_y_el_eco_no_entra(conn):
    u = _unidad(conn)
    _reserva(conn, u, "2027-01-20", "2027-01-23", origen="airbnb")
    _reserva(conn, u, "2027-02-01", "2027-02-03")
    vrbo = ac.crear_calendario(conn, u, "vrbo", 1, momento=MOMENTO)
    ac.importar(conn, vrbo, _ics(_ev("1@v.invalid", "20270301", "20270304")), 1, momento=MOMENTO)
    para_airbnb = ac.exportar_ics(conn, u, para="airbnb", momento=EN_UTC)
    assert "20270120" not in para_airbnb and "20270201" in para_airbnb and "20270301" in para_airbnb
    para_vrbo = ac.exportar_ics(conn, u, para="vrbo", momento=EN_UTC)
    assert "20270301" not in para_vrbo and "20270120" in para_vrbo
    # Airbnb nos devuelve nuestro propio calendario: se reconoce por la marca del UID y no entra.
    airbnb = ac.crear_calendario(conn, u, "airbnb", 1, momento=MOMENTO)
    r = ac.importar(conn, airbnb, para_airbnb.encode(), 1, momento=MOMENTO)
    assert (r["nuevos"], r["ecos"], r["solapes"]) == (0, 2, [])


def test_exportar_saca_lo_que_sigue_cerrado_en_otra_plataforma(conn):
    # Repaso 15/12: lo que el dueño marca «no es un problema» (lo cerró él en Airbnb) sigue cerrado en Airbnb, y un
    # bloqueo enlazado con una reserva anulada o con otras fechas sigue ocupando sus noches allí. Si no salen en el
    # .ics para Booking, Booking puede vender esas noches.
    u = _unidad(conn)
    airbnb = ac.crear_calendario(conn, u, "airbnb", 1, momento=MOMENTO)
    rid = _reserva(conn, u, "2027-02-10", "2027-02-12", origen="airbnb")
    igual = _reserva(conn, u, "2027-03-01", "2027-03-04", origen="airbnb")
    ac.importar(conn, airbnb, _ics(_ev("pintar@a.invalid", "20270120", "20270123"),
                                   _ev("anulada@a.invalid", "20270210", "20270212"),
                                   _ev("igual@a.invalid", "20270301", "20270304")), 1, momento=MOMENTO)
    por_uid = {b["uid"]: b["id"] for b in ac.bloqueos(conn, u, HOY)}
    ac.no_es_problema(conn, por_uid["pintar@a.invalid"], "Lo cerré yo en Airbnb para pintar", 1, MOMENTO)
    ac.enlazar(conn, por_uid["anulada@a.invalid"], rid, 1, MOMENTO)
    ac.enlazar(conn, por_uid["igual@a.invalid"], igual, 1, MOMENTO)
    al.anular_reserva(conn, rid, "El huésped anuló por teléfono", 1, MOMENTO)
    para_booking = ac.exportar_ics(conn, u, para="booking", momento=EN_UTC)
    assert "DTSTART;VALUE=DATE:20270120" in para_booking  # cerrado para pintar: sigue cerrado
    assert "DTSTART;VALUE=DATE:20270210" in para_booking  # Airbnb sigue con esas noches
    assert para_booking.count("DTSTART;VALUE=DATE:20270301") == 1  # la reserva y su bloqueo, una sola vez
    assert "20270120" not in ac.exportar_ics(conn, u, para="airbnb", momento=EN_UTC)  # a Airbnb no se le devuelve


# --- Enlace: preparado y apagado (D-044 sin escribir) ----------------------------------------------------------

def test_enlace_se_guarda_pero_leerlo_esta_apagado(conn):
    u = _unidad(conn)
    cal = ac.crear_calendario(conn, u, "vrbo", 1, enlace="webcal://ejemplo.invalid/cal/123.ics", momento=MOMENTO)
    c = ac.calendarios(conn, u)[0]
    assert c["enlace"] == "https://ejemplo.invalid/cal/123.ics"  # ayuda de Vrbo: webcal → https
    assert c["enlace_encendido"] is False
    with pytest.raises(DatoNoValido, match="D-044"):
        ac.actualizar_desde_enlace(conn, cal, 1)
    with pytest.raises(DatoNoValido, match="https"):
        ac.crear_calendario(conn, u, "airbnb", 1, enlace="http://ejemplo.invalid/a.ics", momento=MOMENTO)


def test_el_programa_no_importa_nada_de_red():
    import ast
    import inspect
    arbol = ast.parse(inspect.getsource(ac))
    modulos = {a.name.split(".")[0] for n in ast.walk(arbol) if isinstance(n, ast.Import) for a in n.names}
    modulos |= {n.module.split(".")[0] for n in ast.walk(arbol) if isinstance(n, ast.ImportFrom) and n.module}
    assert not modulos & {"urllib", "http", "socket", "requests", "httpx", "ssl"}


def test_calendario_repetido_y_unidad_de_baja(conn):
    u = _unidad(conn)
    ac.crear_calendario(conn, u, "airbnb", 1, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="ya tiene"):
        ac.crear_calendario(conn, u, "airbnb", 1, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="plataforma"):
        ac.crear_calendario(conn, u, "directa", 1, momento=MOMENTO)
    al.baja_unidad(conn, u, "Se vende", HOY)
    with pytest.raises(DatoNoValido, match="de baja"):
        ac.crear_calendario(conn, u, "vrbo", 1, momento=MOMENTO)
    assert ac.nombre_archivo(conn, u) == f"atico-{u}.ics"  # §8.1: extensión «ics»
