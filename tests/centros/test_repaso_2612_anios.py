"""Repaso del 26/12/2026: programas con años de datos y cosas que nadie cerró.

Lo que se olvida se acumula: a los pocos meses, lo que caduca mañana quedaba debajo de cientos de partidas viejas, y una
limpieza que nadie marcó dejaba la unidad sucia para siempre. Todo inventado.
"""

from datetime import date, datetime, timedelta

import pytest
from centros import almacen, avisos
from centros import alojamientos_salida as sal
from centros.clientes import crear_cliente
from centros.errores import Conflicto
from test_alojamientos_a4 import DUENA, _de, _reserva, _unidad
from test_alojamientos_a4 import conn as casa  # noqa: F401
from test_hosteleria import AHORA, bar, ing, web  # noqa: F401 (los dos bares de prueba)
from test_hosteleria_almacen import cuenta, ficha, llega

VIEJA = "2027-01-10T09:00:00"


@pytest.fixture
def con_viejas(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Nata", [], (1000, 390)))
    cuenta(bar, n, 0, VIEJA)
    for lote, hasta in (("V1", "2027-01-12"), ("V2", "2027-02-02")):
        llega(bar, n, 1000, lote=lote, fecha_limite=hasta, fecha_tipo="caducidad", cuando=VIEJA)
    llega(bar, n, 1000, lote="JUSTA", fecha_limite="2027-02-03", fecha_tipo="caducidad", cuando=VIEJA)
    llega(bar, n, 1000, lote="MAÑANA", fecha_limite="2027-02-11", fecha_tipo="caducidad")
    return bar


def test_lo_que_caduca_ahora_va_antes_que_lo_que_nadie_cerro(con_viejas):
    ps = almacen.partidas(con_viejas, AHORA)
    assert [(p["lote"], p["antigua"]) for p in ps] == [
        ("JUSTA", False), ("MAÑANA", False), ("V1", True), ("V2", True)]


def test_las_antiguas_se_cierran_de_una_vez_y_ninguna_otra(con_viejas):
    ps = {p["lote"]: p["id"] for p in almacen.partidas(con_viejas, AHORA)}
    with pytest.raises(Conflicto):  # una de esta semana no se cierra así, y entonces no se cierra ninguna
        almacen.cerrar_antiguas(con_viejas, 1, AHORA, [ps["V1"], ps["JUSTA"]])
    assert len(almacen.partidas(con_viejas, AHORA)) == 4
    assert almacen.cerrar_antiguas(con_viejas, 1, AHORA, [ps["V1"], ps["V2"]]) == 2
    assert [p["lote"] for p in almacen.partidas(con_viejas, AHORA)] == ["JUSTA", "MAÑANA"]
    assert [tuple(f) for f in con_viejas.execute("SELECT como, persona_id FROM lote_cerrado")] == [("gastado", 1)] * 2
    with pytest.raises(Conflicto):  # dos personas a la vez: la segunda no vuelve a apuntarlo
        almacen.cerrar_antiguas(con_viejas, 1, AHORA, [ps["V1"]])


def test_cerrarlas_de_una_vez_es_de_quien_manda(web):  # noqa: F811
    http, cab, _ = web
    ruta = "/api/almacen/partidas/987654/cerrar"
    assert http.post(ruta, json={"antiguas": [987654]}, headers=cab["profesional"]).status_code == 403
    assert http.post(ruta, json={"antiguas": [987654]}, headers=cab["admin"]).status_code == 409
    assert http.post(ruta, json={"antiguas": [987654], "tirado_d": 5}, headers=cab["admin"]).status_code == 400


def test_una_limpieza_sin_marcar_no_deja_la_unidad_sucia_para_siempre(casa):  # noqa: F811
    u = _unidad(casa)
    vieja, nueva = _reserva(casa, u, "2027-01-04", "2027-01-07"), _reserva(casa, u, "2027-01-08", "2027-01-11")

    def estado(dia):
        return sal.estado_unidades(casa, datetime(2027, 1, dia, 20, 0))[0]["estado"]

    assert estado(7) == "sucia"
    hecha = _de(casa, nueva)[0]["id"]
    casa.execute("UPDATE limpieza SET estado = 'hecha', terminada = '2027-01-11T14:00:00', hecha_por = ? WHERE id = ?",
                 (DUENA, hecha))
    assert estado(12) == "lista"
    assert _de(casa, vieja)[0]["estado"] == "pendiente"  # sigue en su lista: quien la hizo aún puede marcarla


def _clientes_de_antes(conn, cuantos):
    """Clientes que vinieron una vez, cada uno un día más atrás que el anterior."""
    persona = conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1").fetchone()[0]
    servicio = conn.execute("SELECT id FROM servicio").fetchone()[0]
    ids = []
    for i in range(cuantos):
        c = crear_cliente(conn, f"Cliente {i}", telefono="600000101", acepta_comunicaciones=True)
        dia = date(2026, 10, 1) - timedelta(days=i)
        conn.execute("INSERT INTO cita (cliente_id, persona_id, servicio_id, inicio, fin, estado)"
                     " VALUES (?, ?, ?, ?, ?, 'hecha')", (c, persona, servicio, f"{dia}T10:00", f"{dia}T10:30"))
        ids.append(c)
    return ids


def test_quien_no_viene_no_recibe_mil_mensajes_el_mismo_dia(conn):
    conn.execute("UPDATE aviso_config SET activo = (tipo = 'sin_venir')")
    ids = _clientes_de_antes(conn, 45)
    sin_contacto = crear_cliente(conn, "Sin teléfono", acepta_comunicaciones=True)
    conn.execute("UPDATE cita SET cliente_id = ? WHERE cliente_id = ?", (sin_contacto, ids[0]))
    dias = [len(avisos.generar(conn, date(2027, 1, d))) for d in (11, 11, 12, 13, 14)]
    assert dias == [20, 0, 20, 4, 0]  # el segundo del mismo día no añade nada, y al final salen todos
    primeros = [f[0] for f in conn.execute("SELECT cliente_id FROM aviso WHERE para_dia = '2027-01-11' ORDER BY id")]
    assert primeros == ids[1:21]  # primero quien vino hace menos


def test_buscar_las_citas_de_un_cliente_no_recorre_todas(conn):
    """Con cinco años de citas, abrir «Hoy» tardaba más de un segundo y nadie podía hacer nada mientras."""
    for tabla, columna in (("cita", "cliente_id"), ("cita", "animal_id"), ("linea_ticket", "ticket_id"),
                           ("linea_factura", "factura_id"), ("cobro", "ticket_id")):
        sql = f"EXPLAIN QUERY PLAN SELECT id FROM {tabla} WHERE {columna} = 1"
        plan = " ".join(f[3] for f in conn.execute(sql))
        assert "SCAN" not in plan, (tabla, columna, plan)
