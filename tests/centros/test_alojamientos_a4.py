"""A4 (15/12/2026): lo que pasa con cada salida. Limpieza con cada salida (AL4), asignada y hecha desde el móvil con
lista y fotos, sin datos de los viajeros ni importes (AL15), y la petición de reseña preparada que no sale sola (AL5).

Ninguna norma leída pide esto: es del producto (Lodgify, Net2rent y GuestReady, leídos en A0). Todo inventado:
«Apartamentos Ejemplo», huéspedes y equipo que no existen.
"""

import base64
import sqlite3
from datetime import datetime

import pytest
from centros import alojamientos as al
from centros import alojamientos_calendario as ac
from centros import alojamientos_salida as sal
from centros import db, perfiles
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido

MOMENTO = datetime(2027, 1, 11, 10, 0)
PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32).decode()
DUENA, RECEPCION, LIMPIA_1, LIMPIA_2 = 1, 2, 3, 4


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    perfiles.iniciar_centro(c, "peluqueria", "Apartamentos Ejemplo (inventados)", [
        perfiles.PersonaAlta(nombre="Dueña Inventada", rol="admin", pin="2580"),
        perfiles.PersonaAlta(nombre="Recepción Inventada", rol="recepcion", pin="2581"),
        perfiles.PersonaAlta(nombre="Limpia Uno", rol="profesional", pin="2582"),
        perfiles.PersonaAlta(nombre="Limpia Dos", rol="profesional", pin="2583")])
    al.guardar_alojamiento(c, {"profesional": True, "denominacion": "Apartamentos Ejemplo"}, DUENA, MOMENTO)
    return c


def _unidad(conn, nombre="Ático"):
    return al.crear_unidad(conn, {"nombre": nombre, "tipo": "apartamento", "plazas": 4,
                                  "direccion": "Calle Inventada 1, 3.º", "localidad": "Villaejemplo"}, MOMENTO)


def _reserva(conn, uid, llegada, salida, origen="directa", viajeros=2, acepta=True, telefono="600000101", ref=None):
    cid = crear_cliente(conn, "Lucía", "García Prieto", telefono=telefono, acepta_comunicaciones=acepta)
    return al.crear_reserva(conn, cid, {"unidad_id": uid, "llegada": llegada, "salida": salida, "viajeros": viajeros,
                                        "precio_cent": 43210, "origen": origen, "referencia_origen": ref,
                                        "notas": "Llega con su perro Toby; teléfono de su hermana 600000999"},
                            DUENA, MOMENTO)


def _de(conn, rid):
    return conn.execute("SELECT * FROM limpieza WHERE reserva_id = ? ORDER BY id", (rid,)).fetchall()


# --- AL4: una limpieza con cada salida, la crea la base ------------------------------------------------------------

def test_cada_reserva_trae_su_limpieza_el_dia_de_la_salida_con_la_lista(conn):
    uid = _unidad(conn)
    rid = _reserva(conn, uid, "2027-01-20", "2027-01-23")
    [lim] = _de(conn, rid)
    assert (lim["unidad_id"], lim["dia"], lim["estado"], lim["motivo"]) == (uid, "2027-01-23", "pendiente", "salida")
    puntos = [p["texto"] for p in conn.execute("SELECT texto FROM limpieza_punto WHERE limpieza_id = ? ORDER BY orden",
                                               (lim["id"],))]
    assert puntos == sal.plantilla(conn) and "Cambiar la ropa de cama" in puntos


def test_tambien_la_reserva_que_sale_de_un_bloqueo_de_la_plataforma(conn):
    # A3: la reserva entra al completar un bloqueo del .ics; la limpieza no depende de por dónde entre.
    uid = _unidad(conn)
    cal = ac.crear_calendario(conn, uid, "airbnb", DUENA, momento=MOMENTO)
    ics = (b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Inventada//Prueba//ES\r\nBEGIN:VEVENT\r\n"
           b"UID:x1@prueba.invalid\r\nDTSTAMP:20270101T000000Z\r\nDTSTART;VALUE=DATE:20270201\r\n"
           b"DTEND;VALUE=DATE:20270204\r\nSUMMARY:Reserved\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")
    ac.importar(conn, cal, ics, DUENA, momento=MOMENTO)
    [b] = ac.bloqueos(conn, uid, MOMENTO.date())
    cid = crear_cliente(conn, "Pedro", "Inventado Ruiz", telefono="600000202")
    rid = ac.completar(conn, b["id"], cid, {"viajeros": 2, "precio_cent": 30000}, DUENA, MOMENTO)
    assert [x["dia"] for x in _de(conn, rid)] == ["2027-02-04"]


def test_si_cambian_las_fechas_o_la_unidad_la_limpieza_pendiente_va_con_ella(conn):
    uid, otra = _unidad(conn), _unidad(conn, "Bajo")
    rid = _reserva(conn, uid, "2027-01-20", "2027-01-23")
    al.cambiar_reserva(conn, rid, {"salida": "2027-01-25", "unidad_id": otra}, DUENA, momento=MOMENTO)
    [lim] = _de(conn, rid)
    assert (lim["dia"], lim["unidad_id"], lim["estado"]) == ("2027-01-25", otra, "pendiente")


def test_si_se_alarga_una_estancia_ya_limpiada_hace_falta_otra(conn):
    uid = _unidad(conn)
    rid = _reserva(conn, uid, "2027-01-08", "2027-01-11")
    [lim] = _de(conn, rid)
    sal.empezar(conn, lim["id"], LIMPIA_1, MOMENTO)
    sal.terminar(conn, lim["id"], LIMPIA_1, sin_hacer_motivo="Prueba", momento=MOMENTO)
    al.cambiar_reserva(conn, rid, {"salida": "2027-01-13"}, DUENA, momento=MOMENTO)
    assert [(x["dia"], x["estado"]) for x in _de(conn, rid)] == [("2027-01-11", "hecha"), ("2027-01-13", "pendiente")]


def test_anular_la_reserva_anula_su_limpieza_pendiente(conn):
    rid = _reserva(conn, _unidad(conn), "2027-01-20", "2027-01-23")
    al.anular_reserva(conn, rid, "El huésped no viene", DUENA, MOMENTO)
    [lim] = _de(conn, rid)
    assert (lim["estado"], lim["anulada_motivo"]) == ("anulada", "Se anuló la reserva")


def test_la_base_no_deja_borrar_ni_cambiar_lo_hecho_ni_saltarse_estados(conn):
    rid = _reserva(conn, _unidad(conn), "2027-01-08", "2027-01-11")
    lid = _de(conn, rid)[0]["id"]
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        conn.execute("DELETE FROM limpieza WHERE id = ?", (lid,))
    sal.empezar(conn, lid, LIMPIA_1, MOMENTO)
    with pytest.raises(sqlite3.IntegrityError, match="no vale"):
        conn.execute("UPDATE limpieza SET estado = 'pendiente' WHERE id = ?", (lid,))
    sal.terminar(conn, lid, LIMPIA_1, sin_hacer_motivo="Prueba", momento=MOMENTO)
    with pytest.raises(sqlite3.IntegrityError, match="no cambia"):
        conn.execute("UPDATE limpieza SET incidencia = 'otra cosa' WHERE id = ?", (lid,))
    with pytest.raises(sqlite3.IntegrityError, match="cerrada"):
        conn.execute("UPDATE limpieza_punto SET hecho = 1 WHERE limpieza_id = ?", (lid,))
    with pytest.raises(sqlite3.IntegrityError, match="cerrada"):
        conn.execute("INSERT INTO limpieza_foto (limpieza_id, sha256, mime, tamano, persona_id, momento)"
                     " VALUES (?, ?, 'image/png', 1, 1, 'x')", (lid, "a" * 64))


def test_cambiar_la_lista_no_toca_las_limpiezas_ya_creadas(conn):
    uid = _unidad(conn)
    antes = _de(conn, _reserva(conn, uid, "2027-01-20", "2027-01-23"))[0]["id"]
    sal.cambiar_plantilla(conn, ["Ropa de cama", "Baño", "Terraza barrida"], DUENA)
    despues = _de(conn, _reserva(conn, uid, "2027-01-25", "2027-01-27"))[0]["id"]
    textos = lambda i: [p["texto"] for p in sal.ficha(conn, i, DUENA)["puntos"]]  # noqa: E731
    assert textos(despues) == ["Ropa de cama", "Baño", "Terraza barrida"]
    assert len(textos(antes)) == 9
    with pytest.raises(DatoNoValido, match="dueño"):
        sal.cambiar_plantilla(conn, ["Algo"], LIMPIA_1)
    with pytest.raises(DatoNoValido, match="repetido"):
        sal.cambiar_plantilla(conn, ["Baño", "baño"], DUENA)


# --- AL15: asignada, hecha desde el móvil, sin datos de los viajeros -------------------------------------------

def test_limpieza_ve_la_unidad_y_no_los_viajeros_ni_importes(conn):
    uid = _unidad(conn)
    rid = _reserva(conn, uid, "2027-01-08", "2027-01-11", origen="booking", ref="BK-000111")
    _reserva(conn, uid, "2027-01-11", "2027-01-14", viajeros=3, telefono="600000303")
    lid = _de(conn, rid)[0]["id"]
    [vista] = sal.para_mi(conn, LIMPIA_1, MOMENTO.date())
    assert vista["id"] == lid and vista["unidad"] == "Ático"
    assert vista["direccion"] == "Calle Inventada 1, 3.º, Villaejemplo"
    assert vista["sale_a_las"] == "11:00" and vista["llega_hoy"]
    assert vista["siguiente_llegada"] == {"dia": "2027-01-11", "hora": "16:00", "personas": 3}
    texto = repr(vista) + repr(sal.ficha(conn, lid, LIMPIA_1))
    for prohibido in ("Lucía", "García", "600000", "43210", "432,10", "Toby", "booking", "Booking", "BK-000111",
                      "RS-", "reserva_id"):
        assert prohibido not in texto, prohibido
    # Recepción sí ve de qué reserva es.
    assert sal.ficha(conn, lid, RECEPCION)["reserva"].startswith("RS-")


def test_asignada_a_una_persona_la_otra_no_la_ve_ni_la_toca(conn):
    rid = _reserva(conn, _unidad(conn), "2027-01-08", "2027-01-11")
    lid = _de(conn, rid)[0]["id"]
    with pytest.raises(DatoNoValido, match="asignan"):
        sal.asignar(conn, lid, LIMPIA_1, LIMPIA_2)
    sal.asignar(conn, lid, LIMPIA_1, RECEPCION)
    assert [x["id"] for x in sal.para_mi(conn, LIMPIA_1, MOMENTO.date())] == [lid]
    assert sal.para_mi(conn, LIMPIA_2, MOMENTO.date()) == []
    for hacer in (lambda: sal.empezar(conn, lid, LIMPIA_2, MOMENTO), lambda: sal.ficha(conn, lid, LIMPIA_2),
                  lambda: sal.quedarse(conn, lid, LIMPIA_2)):
        with pytest.raises(DatoNoValido, match="otra persona"):
            hacer()


def test_una_libre_se_la_queda_quien_la_empieza(conn):
    rid = _reserva(conn, _unidad(conn), "2027-01-08", "2027-01-11")
    lid = _de(conn, rid)[0]["id"]
    assert sal.para_mi(conn, LIMPIA_2, MOMENTO.date())[0]["persona"] is None
    sal.empezar(conn, lid, LIMPIA_2, MOMENTO)
    assert sal.ficha(conn, lid, DUENA)["persona"] == "Limpia Dos"
    assert sal.para_mi(conn, LIMPIA_1, MOMENTO.date()) == []
    with pytest.raises(DatoNoValido, match="a mitad"):
        sal.asignar(conn, lid, LIMPIA_1, DUENA)


def test_no_se_empieza_antes_del_dia_de_la_salida(conn):
    rid = _reserva(conn, _unidad(conn), "2027-01-10", "2027-01-13")
    with pytest.raises(DatoNoValido, match="todavía no"):
        sal.empezar(conn, _de(conn, rid)[0]["id"], LIMPIA_1, MOMENTO)


def test_lista_fotos_y_terminar_con_lo_que_falta_dicho(conn, tmp_path):
    rid = _reserva(conn, _unidad(conn), "2027-01-08", "2027-01-11")
    lid = _de(conn, rid)[0]["id"]
    with pytest.raises(DatoNoValido, match="Empieza"):
        sal.marcar_punto(conn, lid, 1, True, LIMPIA_1)
    sal.empezar(conn, lid, LIMPIA_1, MOMENTO)
    puntos = sal.ficha(conn, lid, LIMPIA_1)["puntos"]
    for p in puntos[:-1]:
        sal.marcar_punto(conn, lid, p["id"], True, LIMPIA_1, MOMENTO)
    fid = sal.anadir_foto(conn, tmp_path, lid, PNG, LIMPIA_1, nota="Cocina lista", momento=MOMENTO)
    meta, datos = sal.leer_foto(conn, tmp_path, fid, DUENA)
    assert meta["mime"] == "image/png" and datos.startswith(b"\x89PNG")
    with pytest.raises(DatoNoValido, match="Solo se guardan fotos"):
        sal.anadir_foto(conn, tmp_path, lid, base64.b64encode(b"%PDF-1.4 hola").decode(), LIMPIA_1)
    with pytest.raises(DatoNoValido, match="Llaves y mandos en su sitio"):
        sal.terminar(conn, lid, LIMPIA_1, momento=MOMENTO)
    sal.terminar(conn, lid, LIMPIA_1, incidencia="Falta una bombilla en el baño",
                 sin_hacer_motivo="El mando de la tele no aparece", momento=MOMENTO)
    f = sal.ficha(conn, lid, DUENA)
    assert (f["estado"], f["hechos"], len(f["fotos"])) == ("hecha", 8, 1)
    assert f["incidencia"] == "Falta una bombilla en el baño" and f["sin_hacer_motivo"].startswith("El mando")
    with pytest.raises(DatoNoValido, match="no cambia"):
        sal.anadir_foto(conn, tmp_path, lid, PNG, LIMPIA_1)


def test_con_todo_marcado_se_termina_sin_motivo(conn):
    rid = _reserva(conn, _unidad(conn), "2027-01-08", "2027-01-11")
    lid = _de(conn, rid)[0]["id"]
    sal.empezar(conn, lid, LIMPIA_1, MOMENTO)
    for p in sal.ficha(conn, lid, LIMPIA_1)["puntos"]:
        sal.marcar_punto(conn, lid, p["id"], True, LIMPIA_1, MOMENTO)
    sal.terminar(conn, lid, LIMPIA_1, sin_hacer_motivo="no hace falta", momento=MOMENTO)
    assert sal.ficha(conn, lid, DUENA)["sin_hacer_motivo"] is None


def test_limpieza_a_mano_y_anular(conn):
    uid = _unidad(conn)
    with pytest.raises(DatoNoValido, match="piden"):
        sal.pedir(conn, uid, "2027-01-12", "Limpieza a mitad de estancia", LIMPIA_1, MOMENTO)
    lid = sal.pedir(conn, uid, "2027-01-12", "Limpieza a mitad de estancia", RECEPCION, MOMENTO)
    assert sal.ficha(conn, lid, DUENA)["encargo"] == "Limpieza a mitad de estancia"
    with pytest.raises(DatoNoValido, match="hoy o más adelante"):
        sal.pedir(conn, uid, "2027-01-10", "Tarde", RECEPCION, MOMENTO)
    with pytest.raises(DatoNoValido, match="anulan"):
        sal.anular(conn, lid, "Ya no hace falta", LIMPIA_1)
    sal.anular(conn, lid, "Ya no hace falta", RECEPCION)
    assert sal.ficha(conn, lid, DUENA)["estado"] == "anulada"


def test_estado_de_las_unidades(conn):
    atico, bajo, casa, estudio = (_unidad(conn, n) for n in ("Ático", "Bajo", "Casa", "Estudio"))
    r_atico = _reserva(conn, atico, "2027-01-08", "2027-01-11")      # sale hoy a las 11:00
    _reserva(conn, atico, "2027-01-11", "2027-01-13", telefono="600000303")  # y llega otra hoy
    _reserva(conn, bajo, "2027-01-10", "2027-01-15", telefono="600000404")   # estancia en curso
    r_casa = _reserva(conn, casa, "2027-01-05", "2027-01-11", telefono="600000505")
    sal.empezar(conn, _de(conn, r_casa)[0]["id"], LIMPIA_1, MOMENTO)
    estado = lambda m: {u["unidad"]: u for u in sal.estado_unidades(conn, m)}  # noqa: E731
    a_las_10 = estado(MOMENTO)
    assert [a_las_10[n]["estado"] for n in ("Ático", "Bajo", "Casa", "Estudio")] == [
        "ocupada", "ocupada", "limpiando", "lista"]
    a_las_12 = estado(datetime(2027, 1, 11, 12, 0))
    assert a_las_12["Ático"]["estado"] == "sucia"
    assert a_las_12["Ático"]["aviso"] == "Llega una reserva hoy a las 16:00 y está sin limpiar."
    sal.empezar(conn, _de(conn, r_atico)[0]["id"], LIMPIA_2, datetime(2027, 1, 11, 12, 0))
    assert estado(datetime(2027, 1, 11, 12, 5))["Ático"]["estado"] == "limpiando"
    assert estudio and bajo


def test_un_huesped_de_plataforma_sin_completar_cuenta_para_limpieza_y_hoy(conn):
    # Repaso 15/12: un bloqueo de Airbnb sin completar es alguien que viene. Sin esto la unidad salía «lista» con el
    # huésped dentro y a Limpieza se le decía que no llegaba nadie.
    atico, bajo = _unidad(conn, "Ático"), _unidad(conn, "Bajo")
    r = _reserva(conn, atico, "2027-01-08", "2027-01-11")  # sale hoy y limpia Limpia Uno
    cal = ac.crear_calendario(conn, atico, "airbnb", DUENA, momento=MOMENTO)
    cal_bajo = ac.crear_calendario(conn, bajo, "airbnb", DUENA, momento=MOMENTO)
    ics = lambda uid, a, b: ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Inventada//Prueba//ES\r\nBEGIN:VEVENT\r\n"  # noqa: E731
                             f"UID:{uid}\r\nDTSTAMP:20270101T000000Z\r\nDTSTART;VALUE=DATE:{a}\r\n"
                             f"DTEND;VALUE=DATE:{b}\r\nSUMMARY:Reserved\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n").encode()
    ac.importar(conn, cal, ics("llega@a.invalid", "20270111", "20270114"), DUENA, momento=MOMENTO)
    ac.importar(conn, cal_bajo, ics("dentro@a.invalid", "20270109", "20270113"), DUENA, momento=MOMENTO)
    [lim] = _de(conn, r)
    vista = sal.ficha(conn, lim["id"], DUENA)
    assert vista["siguiente_llegada"] == {"dia": "2027-01-11", "hora": "16:00", "personas": None,
                                          "sin_completar": True}
    assert vista["llega_hoy"] is True
    estado = {u["unidad"]: u for u in sal.estado_unidades(conn, datetime(2027, 1, 11, 12, 0))}
    assert estado["Bajo"]["estado"] == "ocupada"  # alguien dentro, aunque no tenga reserva
    assert "sin completar" in estado["Bajo"]["aviso"] and "limpieza" in estado["Bajo"]["aviso"]
    assert estado["Ático"]["estado"] == "sucia"
    assert estado["Ático"]["aviso"].startswith("Llega una reserva hoy a las 16:00 y está sin limpiar.")
    assert "sin completar" in estado["Ático"]["aviso"]
    # Marcado «no es un problema» ya no es un huésped.
    [b] = ac.bloqueos(conn, bajo, MOMENTO.date())
    ac.no_es_problema(conn, b["id"], "Lo cerré yo para la caldera", DUENA, MOMENTO)
    estado = {u["unidad"]: u for u in sal.estado_unidades(conn, datetime(2027, 1, 11, 12, 0))}
    assert (estado["Bajo"]["estado"], estado["Bajo"]["aviso"]) == ("lista", None)


# --- AL5: la reseña se prepara, no se envía -------------------------------------------------------------------

def test_resena_apagada_y_no_se_enciende_sin_enlace(conn):
    rid = _reserva(conn, _unidad(conn), "2027-01-05", "2027-01-10")
    assert sal.preparar_resenas(conn, MOMENTO.date()) == [] and rid
    with pytest.raises(DatoNoValido, match="enlace"):
        sal.cambiar_resena(conn, DUENA, activa=True)
    with pytest.raises(DatoNoValido, match="dueño"):
        sal.cambiar_resena(conn, RECEPCION, activa=True, enlace="https://ejemplo.invalid/resena")


def test_resena_preparada_tras_la_salida_solo_directas_con_permiso_y_una_vez(conn):
    sal.cambiar_resena(conn, DUENA, activa=True, enlace="https://ejemplo.invalid/resena")
    uid = _unidad(conn)
    directa = _reserva(conn, uid, "2027-01-05", "2027-01-10")
    _reserva(conn, _unidad(conn, "Bajo"), "2027-01-05", "2027-01-10", origen="airbnb", ref="HM000111",
             telefono="600000202")
    _reserva(conn, _unidad(conn, "Casa"), "2027-01-05", "2027-01-10", acepta=False, telefono="600000303")
    _reserva(conn, _unidad(conn, "Estudio"), "2027-01-05", "2027-01-11", telefono="600000404")  # sale hoy: aún no
    _reserva(conn, _unidad(conn, "Loft"), "2026-12-30", "2027-01-07", telefono="600000505")  # hace más de 3 días
    nuevos = sal.preparar_resenas(conn, MOMENTO.date())
    [r] = sal.resenas(conn)
    assert len(nuevos) == 1 and r["reserva_id"] == directa and (r["canal"], r["destino"]) == ("telefono", "600000101")
    assert r["texto"] == ("Hola, Lucía. Gracias por alojaros en Apartamentos Ejemplo. Si queréis contarnos qué tal la"
                          " estancia en Ático, vuestra opinión nos ayuda mucho: https://ejemplo.invalid/resena")
    assert sal.preparar_resenas(conn, MOMENTO.date()) == []  # no duplica
    # Nada sale solo: no está en la tabla de avisos (que puede ir sola por correo) ni en la bandeja de correo.
    assert conn.execute("SELECT COUNT(*) FROM aviso").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM correo").fetchone()[0] == 0


def test_resena_una_cada_180_dias_a_la_misma_persona(conn):
    sal.cambiar_resena(conn, DUENA, activa=True, enlace="https://ejemplo.invalid/resena")
    uid = _unidad(conn)
    cid = crear_cliente(conn, "Ana", "Repite Mucho", telefono="600000606", acepta_comunicaciones=True)
    for llegada, salida in (("2027-01-01", "2027-01-03"), ("2027-01-06", "2027-01-09")):
        al.crear_reserva(conn, cid, {"unidad_id": uid, "llegada": llegada, "salida": salida, "viajeros": 1,
                                     "precio_cent": 10000, "origen": "directa"}, DUENA, MOMENTO)
    assert len(sal.preparar_resenas(conn, datetime(2027, 1, 4).date())) == 1
    assert sal.preparar_resenas(conn, MOMENTO.date()) == []


def test_resena_texto_propio_con_huecos_que_existen_y_marcar(conn):
    with pytest.raises(DatoNoValido, match="huecos que no existen"):
        sal.cambiar_resena(conn, DUENA, texto="Hola {nombre}, {precio}")
    sal.cambiar_resena(conn, DUENA, activa=True, enlace="https://ejemplo.invalid/r",
                       texto="Gracias, {nombre}: {enlace}")
    _reserva(conn, _unidad(conn), "2027-01-05", "2027-01-10")
    [rid] = sal.preparar_resenas(conn, MOMENTO.date())
    assert sal.resenas(conn)[0]["texto"] == "Gracias, Lucía: https://ejemplo.invalid/r"
    with pytest.raises(DatoNoValido, match="manda el dueño o recepción"):
        sal.marcar_resena(conn, rid, "hecha_a_mano", LIMPIA_1)
    sal.marcar_resena(conn, rid, "hecha_a_mano", RECEPCION, MOMENTO)
    with pytest.raises(DatoNoValido, match="ya se mandó"):
        sal.marcar_resena(conn, rid, "descartada", RECEPCION, MOMENTO)
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        conn.execute("DELETE FROM resena_estancia")


# --- Demo (AP3) -------------------------------------------------------------------------------------------------

def test_demo_de_alojamientos_tiene_lo_que_pide_ap3():
    from centros import alojamientos_demo, alojamientos_parte, demo

    c = db.abrir(":memory:")
    ahora = datetime(2027, 1, 11, 10, 0)
    demo.crear_demo_completa(c, "peluqueria", ahora=ahora)  # el perfil alojamientos espera a Juan (docs/21)
    clientes = [f["id"] for f in c.execute("SELECT id FROM cliente ORDER BY id")]
    r = alojamientos_demo.crear(c, ahora, clientes)
    assert r["unidades"] == 6 and r["reservas"] >= 60
    tipos = {u["tipo"] for u in al.unidades(c)}
    assert tipos == {"apartamento", "casa"}
    origenes = {f[0] for f in c.execute("SELECT DISTINCT origen FROM reserva")}
    assert origenes == set(al.ORIGENES)
    assert c.execute("SELECT COUNT(*) FROM reserva WHERE estado = 'anulada'").fetchone()[0] == 1
    atico = next(u["id"] for u in al.unidades(c) if u["nombre"] == "Ático")
    hoy = ahora.date().isoformat()
    assert c.execute("SELECT COUNT(*) FROM reserva WHERE unidad_id = ? AND estado = 'confirmada' AND (salida = ? OR"
                     " llegada = ?)", (atico, hoy, hoy)).fetchone()[0] == 2
    assert sum(len(ac.solapes(c, u["id"], ahora.date())) for u in al.unidades(c)) >= 1
    estados = {p["estado"] for p in alojamientos_parte.pendientes(c, ahora)}
    assert "vencido" in estados
    assert any(alojamientos_parte.faltan(c, f[0]) for f in c.execute("SELECT reserva_id FROM viajero"))
    assert c.execute("SELECT COUNT(*) FROM parte_comunicado").fetchone()[0] > 0
    limpiezas = {f[0] for f in c.execute("SELECT DISTINCT estado FROM limpieza")}
    assert {"hecha", "limpiando", "pendiente", "anulada"} <= limpiezas
    assert r["resenas"] >= 1 and len(sal.resenas(c)) == r["resenas"]
    assert c.execute("SELECT COUNT(*) FROM resena_estancia WHERE estado != 'preparada'").fetchone()[0] == 0
