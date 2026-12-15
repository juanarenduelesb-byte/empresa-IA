"""A2 (14/12/2026): parte de viajeros de Alojamientos (AL1 ◐, AL2, AL9, AL10 y AL13).

Norma releída en el BOE el 14/12/2026: RD 933/2021, arts. 4.2 (firma de los mayores de 14; los menores, con el
adulto), 4.3 (documento visto), 6.3 (dos plazos de 24 horas: a) al reservar o anular y b) al llegar), 8.2 b) y 8.3 b)
(no comunicar o hacerlo tarde) y anexo I A.3, A.4.d, B.3 y B.4.c. El formato de SES.Hospedajes no se ha leído: el
programa da un resumen para copiar y no envía nada. Todo inventado: documentos 00000000T y 00000001R, soporte
AAA000000, teléfonos 600 000 1xx.
"""

import sqlite3
from datetime import date, datetime

import pytest
from centros import alojamientos as al
from centros import alojamientos_parte as ap
from centros import cifrado, db, perfiles
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido

MOMENTO = datetime(2027, 1, 11, 10, 0)


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    perfiles.iniciar_centro(c, "peluqueria", "Apartamentos Ejemplo (inventados)",
                            [perfiles.PersonaAlta(nombre="Dueña Inventada", rol="admin", pin="2580")])
    return c


def _reserva(conn, profesional=True, viajeros=3, llegada="2027-01-20", salida="2027-01-23"):
    al.guardar_alojamiento(conn, {"profesional": profesional}, 1, MOMENTO)
    uid = al.crear_unidad(conn, {"nombre": "Ático", "tipo": "apartamento", "plazas": 4,
                                 "direccion": "Calle Inventada 1", "habitaciones": 2, "internet": True}, MOMENTO)
    cid = crear_cliente(conn, "Lucía", "García Prieto", telefono="600000101")
    return al.crear_reserva(conn, cid, {"unidad_id": uid, "llegada": llegada, "salida": salida,
                                        "viajeros": viajeros, "precio_cent": 30000, "origen": "directa"}, 1, MOMENTO)


ADULTA = {"nombre": "Lucía", "apellido1": "García", "apellido2": "Prieto", "sexo": "mujer", "documento": "00000000-t",
          "soporte": "aaa000000", "tipo_documento": "dni", "nacionalidad": "España", "fecha_nacimiento": "1985-03-04",
          "residencia_direccion": "Calle Falsa 2", "residencia_localidad": "Villaejemplo", "residencia_pais": "España",
          "telefono_movil": "600000102", "correo": "lucia@ejemplo.invalid", "no_consta": ["telefono_fijo"]}


def _completo(conn, rid):
    vid = ap.guardar_viajero(conn, rid, ADULTA, 1, momento=MOMENTO)
    ap.documento_visto(conn, vid, 1, MOMENTO)
    return vid


# --- Ficha del viajero (anexo I A.3 o B.3) ---------------------------------------------------------------------

def test_falta_sale_del_anexo_a3_con_su_inciso(conn):
    rid = _reserva(conn)
    ap.guardar_viajero(conn, rid, {"nombre": "Lucía"}, 1, momento=MOMENTO)
    falta = ap.viajeros(conn, rid)[0]["faltan"]
    incisos = [f["inciso"] for f in falta]
    assert incisos[:5] == ["A.3.b", "A.3.c", "A.3.d", "A.3.e", "A.3.f"]  # A.3.f: número de soporte
    assert "A.3.m" in incisos and incisos[-1] == "art. 4.3"  # sin «documento visto», incompleto


def test_no_profesional_es_b3_sin_numero_de_soporte(conn):
    rid = _reserva(conn, profesional=False)
    with pytest.raises(DatoNoValido, match="A.3.f"):
        ap.guardar_viajero(conn, rid, ADULTA, 1, momento=MOMENTO)
    vid = ap.guardar_viajero(conn, rid, {**ADULTA, "soporte": None}, 1, momento=MOMENTO)
    ap.documento_visto(conn, vid, 1, MOMENTO)
    v = ap.viajeros(conn, rid)[0]
    assert v["faltan"] == []
    assert all(not f["inciso"].startswith("A.") for f in ap.faltan(conn, rid))


def test_documento_y_soporte_van_cifrados(conn):
    rid = _reserva(conn)
    vid = _completo(conn, rid)
    fila = conn.execute("SELECT documento_cifrado, soporte_cifrado FROM viajero WHERE id = ?", (vid,)).fetchone()
    assert all(x.startswith(cifrado.PREFIJO_TEXTO) for x in fila)
    assert "00000000T" not in fila[0] and "AAA000000" not in fila[1]
    v = ap.viajeros(conn, rid)[0]
    assert v["documento"] == "00000000T" and v["soporte"] == "AAA000000"
    with pytest.raises(sqlite3.IntegrityError, match="cifrado"):
        conn.execute("UPDATE viajero SET documento_cifrado = '00000000T' WHERE id = ?", (vid,))


def test_no_consta_solo_para_lo_que_el_viajero_puede_no_tener(conn):
    rid = _reserva(conn)
    with pytest.raises(DatoNoValido, match="el documento, no"):
        ap.guardar_viajero(conn, rid, {"nombre": "Ana", "no_consta": ["documento"]}, 1, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="una de las dos"):
        ap.guardar_viajero(conn, rid, {"correo": "a@ejemplo.invalid", "no_consta": ["correo"]}, 1, momento=MOMENTO)
    _completo(conn, rid)
    assert "Teléfono fijo: no consta" in ap.parte(conn, rid)["resumen"]


def test_documento_visto_art_4_3(conn):
    rid = _reserva(conn)
    vid = ap.guardar_viajero(conn, rid, {"nombre": "Lucía"}, 1, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="documento"):
        ap.documento_visto(conn, vid, 1, MOMENTO)
    ap.guardar_viajero(conn, rid, ADULTA, 1, viajero_id=vid, momento=MOMENTO)
    assert ap.viajeros(conn, rid)[0]["faltan"][-1]["inciso"] == "art. 4.3"
    ap.documento_visto(conn, vid, 1, MOMENTO)
    assert ap.viajeros(conn, rid)[0]["faltan"] == []


def test_no_mas_viajeros_que_los_de_la_reserva(conn):
    rid = _reserva(conn, viajeros=1)
    _completo(conn, rid)
    with pytest.raises(DatoNoValido, match="A.3.n"):
        ap.guardar_viajero(conn, rid, {"nombre": "Otro"}, 1, momento=MOMENTO)


def test_menores_art_4_2_y_parentesco(conn):
    rid = _reserva(conn)
    madre = _completo(conn, rid)
    nino = ap.guardar_viajero(conn, rid, {**ADULTA, "nombre": "Mario", "documento": "00000001R",
                                          "fecha_nacimiento": "2018-06-01"}, 1, momento=MOMENTO)
    ap.documento_visto(conn, nino, 1, MOMENTO)
    v = next(x for x in ap.viajeros(conn, rid) if x["id"] == nino)
    assert v["edad"] == 8 and v["firma"] is False  # art. 4.2: el menor de 14 no firma
    assert [f["inciso"] for f in v["faltan"]] == ["art. 4.2", "A.3.o"]
    ap.guardar_viajero(conn, rid, {"acompanante_id": madre, "parentesco": "hijo"}, 1, viajero_id=nino,
                       momento=MOMENTO)
    assert next(x for x in ap.viajeros(conn, rid) if x["id"] == nino)["faltan"] == []
    assert "A.3.o Parentesco: hijo de Lucía García" in ap.parte(conn, rid)["resumen"]
    assert next(x for x in ap.viajeros(conn, rid) if x["id"] == madre)["firma"] is True


def test_el_que_acompana_es_adulto_y_de_la_reserva(conn):
    rid = _reserva(conn)
    nino = ap.guardar_viajero(conn, rid, {"nombre": "Mario", "fecha_nacimiento": "2018-06-01"}, 1, momento=MOMENTO)
    otro = ap.guardar_viajero(conn, rid, {"nombre": "Sara", "fecha_nacimiento": "2012-01-01"}, 1, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="mayor de edad"):
        ap.guardar_viajero(conn, rid, {"acompanante_id": otro}, 1, viajero_id=nino, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="misma reserva"):
        ap.guardar_viajero(conn, rid, {"acompanante_id": 999}, 1, viajero_id=nino, momento=MOMENTO)


def test_partes_no_se_borran_y_anulada_sin_parte(conn):
    rid = _reserva(conn)
    vid = _completo(conn, rid)
    with pytest.raises(sqlite3.IntegrityError, match="art. 5.3"):
        conn.execute("DELETE FROM viajero WHERE id = ?", (vid,))
    al.anular_reserva(conn, rid, "El cliente no viene", 1, MOMENTO)
    with pytest.raises(DatoNoValido, match="anulada"):
        ap.guardar_viajero(conn, rid, {"nombre": "Ana"}, 1, momento=MOMENTO)


# --- Pago (A.4.d y B.4.c), sin el número de la tarjeta ------------------------------------------------------

def test_el_numero_de_la_tarjeta_no_se_guarda(conn):
    rid = _reserva(conn)
    for medio in ("Visa 4000 0000 0000 0002", "4000-0000", "Visa 12345"):
        with pytest.raises(DatoNoValido, match="no se guarda"):
            ap.guardar_pago(conn, rid, {"tipo": "tarjeta", "medio": medio}, 1, MOMENTO)
    ap.guardar_pago(conn, rid, {"tipo": "tarjeta", "medio": "Visa ···0002", "titular": "Lucía García",
                                "caducidad": "08/2029", "fecha": "2027-01-11"}, 1, MOMENTO)
    fila = conn.execute("SELECT medio_cifrado FROM reserva_pago").fetchone()[0]
    assert fila.startswith(cifrado.PREFIJO_TEXTO) and "0002" not in fila and "2029" not in fila
    assert ap.pago(conn, rid)["caducidad"] == "08/2029"
    assert ap.faltan_pago(ap.pago(conn, rid), True) == []


def test_pago_sin_tarjeta_no_lleva_caducidad_y_lo_que_falta(conn):
    rid = _reserva(conn)
    assert ap.faltan_pago(None, True) == [{"campo": "pago", "texto": "Datos del pago", "inciso": "A.4.d"}]
    with pytest.raises(DatoNoValido, match="caducidad"):
        ap.guardar_pago(conn, rid, {"tipo": "efectivo", "caducidad": "08/2029"}, 1, MOMENTO)
    ap.guardar_pago(conn, rid, {"tipo": "transferencia", "medio": "ES00 0000 0000 0000 0000 0000"}, 1, MOMENTO)
    assert [f["campo"] for f in ap.faltan_pago(ap.pago(conn, rid), False)] == ["titular", "fecha"]
    assert ap.faltan_pago(ap.pago(conn, rid), False)[0]["inciso"] == "B.4.c"


# --- Los dos plazos de 24 horas (art. 6.3) -------------------------------------------------------------------

def test_dos_momentos_con_24_horas_cada_uno(conn):
    rid = _reserva(conn)
    p = ap.plazos(conn, rid, MOMENTO)
    assert [(x["tipo"], x["articulo"]) for x in p] == [("alta", "art. 6.3 a)"), ("llegada", "art. 6.3 b)")]
    assert p[0]["vence"] == "2027-01-12T10:00" and p[0]["estado"] == "pendiente"
    assert p[1]["previsto"] and p[1]["estado"] == "todavía no" and p[1]["desde"] == "2027-01-20T16:00"
    assert ap.plazos(conn, rid, datetime(2027, 1, 12, 10, 1))[0]["estado"] == "vencido"
    assert "art. 8.2 b" in ap.plazos(conn, rid, datetime(2027, 1, 12, 10, 1))[0]["aviso"]


def test_el_plazo_de_la_reserva_cuenta_desde_la_reserva_y_no_desde_que_se_apunta(conn):
    # Repaso 15/12, releído en el BOE: art. 6.3 a) «Al realizar la reserva o la formalización del contrato». Una
    # reserva de Booking del día 8 apuntada el 11 ya va con retraso; sin hora del contrato, desde las 00:00 del día 8.
    al.guardar_alojamiento(conn, {"profesional": True}, 1, MOMENTO)
    uid = al.crear_unidad(conn, {"nombre": "Bajo", "tipo": "apartamento", "plazas": 4}, MOMENTO)
    cid = crear_cliente(conn, "Lucía", "García Prieto", telefono="600000101")
    rid = al.crear_reserva(conn, cid, {"unidad_id": uid, "llegada": "2027-01-20", "salida": "2027-01-23",
                                       "viajeros": 2, "precio_cent": 30000, "origen": "booking",
                                       "referencia_origen": "0000000001", "fecha_contrato": "2027-01-08"}, 1, MOMENTO)
    alta = ap.plazos(conn, rid, MOMENTO)[0]
    assert (alta["desde"], alta["vence"], alta["estado"]) == ("2027-01-08T00:00", "2027-01-09T00:00", "vencido")
    assert "art. 6.3 a" in alta["aviso"] and "desde el día de la reserva" in alta["aviso"]
    assert any(p["reserva_id"] == rid and p["tipo"] == "alta" for p in ap.pendientes(conn, MOMENTO))
    ap.apuntar_comunicado(conn, rid, 1, 1, momento=MOMENTO)
    assert ap.plazos(conn, rid, MOMENTO)[0]["estado"] == "fuera de plazo"
    # Apuntada el mismo día de la reserva: cuenta desde que se apunta, como antes.
    hoy = _reserva(conn)
    assert ap.plazos(conn, hoy, MOMENTO)[0]["desde"] == "2027-01-11T10:00"


def test_apuntar_comunicado_a_tiempo_y_fuera_de_plazo(conn):
    rid = _reserva(conn)
    ap.apuntar_comunicado(conn, rid, 1, 1, "Justificante inventado 1", datetime(2027, 1, 11, 18, 0))
    assert ap.plazos(conn, rid, MOMENTO)[0]["estado"] == "a tiempo"
    with pytest.raises(DatoNoValido, match="ya está"):
        ap.apuntar_comunicado(conn, rid, 1, 1, momento=datetime(2027, 1, 11, 19, 0))
    al.cambiar_reserva(conn, rid, {"salida": "2027-01-24"}, 1, "Una noche más", datetime(2027, 1, 13, 9, 0))
    ap.apuntar_comunicado(conn, rid, 2, 1, momento=datetime(2027, 1, 15, 9, 0))
    cambio = ap.plazos(conn, rid, MOMENTO)[1]
    assert cambio["tipo"] == "cambio" and "propuesta" in cambio["articulo"]
    assert cambio["estado"] == "fuera de plazo" and "8.3 b" in cambio["aviso"]
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        conn.execute("DELETE FROM parte_comunicado")


def test_la_llegada_cuenta_desde_que_llegan_y_pide_el_parte_completo(conn):
    rid = _reserva(conn, viajeros=1)
    with pytest.raises(DatoNoValido, match="Apunta antes la llegada"):
        ap.apuntar_comunicado(conn, rid, 0, 1, momento=datetime(2027, 1, 20, 17, 0))
    with pytest.raises(DatoNoValido, match="en esos días"):
        ap.registrar_llegada(conn, rid, 1, datetime(2027, 1, 19, 20, 0))
    ap.registrar_llegada(conn, rid, 1, datetime(2027, 1, 20, 18, 30))
    llegada = ap.plazos(conn, rid, datetime(2027, 1, 20, 19, 0))[-1]
    assert not llegada["previsto"] and llegada["vence"] == "2027-01-21T18:30"
    with pytest.raises(DatoNoValido, match="le faltan"):
        ap.apuntar_comunicado(conn, rid, 0, 1, momento=datetime(2027, 1, 20, 19, 0))
    _completo(conn, rid)
    ap.guardar_pago(conn, rid, {"tipo": "efectivo", "medio": "Efectivo en recepción", "titular": "Lucía García",
                                "fecha": "2027-01-20"}, 1, MOMENTO)
    ap.apuntar_comunicado(conn, rid, 0, 1, momento=datetime(2027, 1, 20, 19, 0))
    assert ap.plazos(conn, rid, datetime(2027, 1, 20, 19, 0))[-1]["estado"] == "a tiempo"


def test_anulada_comunica_la_anulacion_y_no_la_llegada(conn):
    rid = _reserva(conn)
    al.anular_reserva(conn, rid, "No viene", 1, datetime(2027, 1, 12, 9, 0))
    p = ap.plazos(conn, rid, datetime(2027, 1, 12, 9, 30))
    assert [x["tipo"] for x in p] == ["alta", "anulacion"]
    with pytest.raises(DatoNoValido, match="anulada"):
        ap.registrar_llegada(conn, rid, 1, datetime(2027, 1, 20, 18, 0))


def test_pendientes_para_hoy_ordenados_por_vencimiento(conn):
    rid = _reserva(conn)
    pend = ap.pendientes(conn, datetime(2027, 1, 11, 12, 0))
    assert [(x["numero"], x["tipo"]) for x in pend] == [("RS-2027-1", "alta")]
    assert ap.pendientes(conn, datetime(2027, 1, 20, 17, 0))[-1]["tipo"] == "llegada"
    ap.apuntar_comunicado(conn, rid, 1, 1, momento=datetime(2027, 1, 11, 12, 0))
    assert ap.pendientes(conn, datetime(2027, 1, 11, 12, 0)) == []


# --- Aviso antes de la entrada (AL2) y resumen para copiar (AL1 ◐) ------------------------------------------

def test_aviso_de_lo_que_falta_antes_de_la_entrada(conn):
    rid = _reserva(conn, viajeros=2)
    _completo(conn, rid)
    avisos = ap.avisos_llegada(conn, date(2027, 1, 19))
    assert [a["numero"] for a in avisos] == ["RS-2027-1"]
    textos = [f["texto"] for f in avisos[0]["faltan"]]
    assert textos == ["Faltan 1 de 2 viajeros", "Datos del pago"]
    assert ap.avisos_llegada(conn, date(2027, 1, 15)) == []  # aún quedan más de dos días


def test_resumen_para_copiar_no_es_el_formato_oficial_y_no_se_envia(conn):
    rid = _reserva(conn, viajeros=1)
    _completo(conn, rid)
    p = ap.parte(conn, rid)
    assert p["formato_oficial"] is False
    assert "No es el fichero oficial" in p["resumen"] and "Nada se ha enviado" in p["resumen"]
    for linea in ("A.3.e Número de documento de identidad: 00000000T", "A.3.f Número de soporte del documento:"
                  " AAA000000", "A.4.a Número de referencia: RS-2027-1", "A.4.b Fecha y hora de entrada: 2027-01-20"
                  " 16:00", "A.4.c Conexión a Internet: sí", "A.4.d Datos del pago: FALTA"):
        assert linea in p["resumen"]
    with pytest.raises(DatoNoValido, match="apagado"):
        ap.enviar(conn, rid)
