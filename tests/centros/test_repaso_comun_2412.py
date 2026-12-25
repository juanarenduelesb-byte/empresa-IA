"""Repaso del 24/12/2026 de lo que usan todos los programas: sobre todo los avisos. Lo que ya
encontró la tanda 1 está en `test_repaso_clinicas_2412.py`. Cada prueba fallaba
antes de su arreglo. Todo inventado."""

from datetime import date, datetime

import pytest
from centros import agenda, animales, avisos, caja, correo, cuotas, db, demo, facturacion, gastos
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido

LUNES = "2027-01-11"  # el mismo lunes que conftest.py
AHORA = datetime(2026, 12, 14, 11, 0)


def test_rectificar_un_recibo_tambien_lo_quita_del_iva():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "fit", hoy=date(2027, 1, 11))
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 1")
    iban = [cuotas.iban_con_control("ES", f"99990001{n:012d}") for n in (999, 1)]
    cuotas.guardar_acreedor(conn, cuotas.identificador_acreedor("B00000000"), iban[0])
    admin = conn.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()["id"]
    tarifa = cuotas.crear_tarifa(conn, "Ilimitada", 4900)
    socio = crear_cliente(conn, "Socia", "Inventada", telefono="600000991")
    cuotas.crear_mandato(conn, socio, "Socia Inventada", iban[1], "2027-01-02", admin, date(2027, 1, 11))
    cuotas.alta_cuota(conn, socio, tarifa, "2027-01-01", admin, date(2027, 1, 11))
    antes = gastos.resumen_trimestre(conn, 2027, 1)["iva_repercutido_cent"]
    cuotas.generar_mes(conn, "2027-01", admin, date(2027, 1, 11))
    f = conn.execute("SELECT f.* FROM recibo r JOIN factura f ON f.id = r.factura_id").fetchone()
    assert gastos.resumen_trimestre(conn, 2027, 1)["iva_repercutido_cent"] == antes + f["cuota_cent"]
    facturacion.rectificar(conn, f["id"], "Cuota cobrada por error", admin, fecha=f["fecha"])
    assert gastos.resumen_trimestre(conn, 2027, 1)["iva_repercutido_cent"] == antes
    conn.close()


# --- Citas ----------------------------------------------------------------------------------------------------------

def _cita(conn, ids, inicio, cliente=0):
    return agenda.crear_cita(conn, ids["c"][cliente], ids["p"][0], ids["serv"]["Corte de pelo"], inicio,
                             sala_id=ids["s"][0])


# --- Avisos ---------------------------------------------------------------------------------------------------------

@pytest.fixture
def con_avisos(conn, ids):
    conn.execute("UPDATE cliente SET telefono = '600000000', email = 'nadie@ejemplo.es', acepta_comunicaciones = 1")
    correo.cambiar_remitente(conn, "centro@ejemplo.es")
    for tipo in ("recordatorio", "sin_cobrar", "cumpleanos", "sin_venir"):
        avisos.cambiar_config(conn, tipo, activo=True)
    return conn


def test_el_aviso_de_una_cita_anulada_o_movida_no_se_manda(con_avisos, ids):
    conn, hoy = con_avisos, date(2027, 1, 11)
    una, otra = _cita(conn, ids, "2027-01-12T10:00"), _cita(conn, ids, "2027-01-12T12:00", 1)
    preparados = avisos.generar(conn, hoy)
    assert len(preparados) == 2
    agenda.anular_cita(conn, una)
    agenda.mover_cita(conn, otra, "2027-01-14T12:00")
    assert avisos.del_dia(conn, LUNES) == []
    avisos.cambiar_config(conn, "recordatorio", por_correo=True)
    assert correo.enviar_automaticos(conn, LUNES) == []
    with pytest.raises(DatoNoValido, match="ya no vale"):
        correo.enviar_aviso(conn, preparados[0], ids["admin"])


def test_lo_ya_cobrado_no_se_reclama_y_si_se_anula_el_cobro_vuelve(con_avisos, ids):
    conn, servicio = con_avisos, ids["serv"]["Corte de pelo"]
    c = _cita(conn, ids, f"{LUNES}T10:00")
    agenda.marcar_llegada(conn, c, f"{LUNES}T10:00")
    avisos.generar(conn, date(2027, 1, 12))
    precio = conn.execute("SELECT precio_cent FROM servicio WHERE id = ?", (servicio,)).fetchone()[0]
    assert [a["tipo"] for a in avisos.del_dia(conn, "2027-01-12")] == ["sin_cobrar"]
    t = caja.cobrar(conn, "2027-01-12T10:30", ids["admin"], [caja.Linea("servicio", servicio, cita_id=c)],
                    [caja.Pago("tarjeta", precio)], cliente_id=ids["c"][0])
    assert avisos.del_dia(conn, "2027-01-12") == []
    caja.anular(conn, t, "Tarjeta rechazada", ids["admin"], "2027-01-12T10:35")
    assert [a["tipo"] for a in avisos.del_dia(conn, "2027-01-12")] == ["sin_cobrar"]


def test_quien_retira_el_permiso_no_recibe_lo_que_ya_estaba_preparado(con_avisos, ids):
    conn = con_avisos
    conn.execute("UPDATE cliente SET fecha_nacimiento = '1990-01-11' WHERE id = ?", (ids["c"][0],))
    avisos.generar(conn, date(2027, 1, 11))
    assert [a["tipo"] for a in avisos.del_dia(conn, LUNES)] == ["cumpleanos"]
    conn.execute("UPDATE cliente SET acepta_comunicaciones = 0")
    assert avisos.del_dia(conn, LUNES) == []


def test_el_sabado_se_recuerda_lo_del_lunes_diciendo_el_dia(con_avisos, ids):
    conn, sabado = con_avisos, date(2027, 1, 16)
    _cita(conn, ids, "2027-01-18T10:00")
    assert avisos.dias_a_recordar(conn, date(2027, 1, 11)) == [date(2027, 1, 12)]
    ids_avisos = avisos.generar(conn, sabado)
    a, = avisos.del_dia(conn, "2027-01-16")
    assert "el lunes 18/01 a las 10:00" in a["texto"] and "mañana" not in a["texto"]
    correo.enviar_aviso(conn, ids_avisos[0], ids["admin"])
    assert correo.bandeja(conn)[0]["asunto"].startswith("Tu cita del lunes 18/01 en ")
    assert avisos.generar(conn, date(2027, 1, 17)) == []  # el domingo no se repite


def test_antes_de_un_festivo_tambien(con_avisos, ids):
    conn = con_avisos
    _cita(conn, ids, "2027-01-13T10:00")
    conn.execute("INSERT INTO festivo (fecha, motivo, creado_por, creado_en) VALUES ('2027-01-12', 'Fiesta', ?, ?)",
                 (ids["admin"], "2027-01-02T10:00:00"))
    assert len(avisos.generar(conn, date(2027, 1, 11))) == 1


@pytest.mark.parametrize("texto, queda", [
    ("Hola, {nombre}: mañana a las {hora}.", "Hola, Ana: el lunes 18/01 a las {hora}."),
    ("Mañana por la mañana nos vemos.", "el lunes 18/01 por la mañana nos vemos."),
    ("Te esperamos el {dia} a las {hora}.", "Te esperamos el {dia} a las {hora}."),
    ("Te esperamos a las {hora}.", "Te esperamos a las {hora}. Es el lunes 18/01."),
])
def test_el_texto_del_centro_dice_el_dia(texto, queda):
    d, sabado = date(2027, 1, 18), date(2027, 1, 16)
    assert avisos.componer(avisos._plantilla_para(texto, d, sabado), {"nombre": "Ana"}) == queda
    assert avisos._plantilla_para(texto, date(2027, 1, 17), sabado) == texto


def test_nada_de_avisos_de_un_animal_de_baja():
    conn, hoy = db.abrir(":memory:"), date(2027, 1, 11)
    demo.crear_demo(conn, "veterinaria", hoy=hoy)
    conn.execute("DELETE FROM cita")
    for tipo in ("recordatorio", "sin_venir"):
        avisos.cambiar_config(conn, tipo, activo=True)
    dueno = crear_cliente(conn, "Dueña", "Inventada", telefono="600000001", acepta_comunicaciones=True)
    animal = animales.crear(conn, dueno, {"nombre": "Luno", "especie": "perro"}, momento=AHORA)
    persona = conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1").fetchone()[0]
    servicio = conn.execute("SELECT id FROM servicio WHERE quirofano = 0 AND necesita_sala = 1").fetchone()[0]
    sala = conn.execute("SELECT id FROM sala WHERE quirofano = 0").fetchone()[0]
    vieja, nueva = (agenda.crear_cita(conn, dueno, persona, servicio, i, sala_id=sala, animal_id=animal)
                    for i in ("2026-10-05T10:00", "2027-01-12T10:00"))
    conn.execute("UPDATE cita SET estado = 'hecha' WHERE id = ?", (vieja,))
    assert len(avisos.generar(conn, hoy)) == 1
    animales.cambiar(conn, animal, {"baja": "fallecido"}, hoy)
    assert avisos.del_dia(conn, hoy.isoformat()) == []
    conn.execute("DELETE FROM aviso")
    assert avisos.generar(conn, hoy) == []  # ni la cita que se ha quedado sin anular
    agenda.anular_cita(conn, nueva)
    assert avisos.generar(conn, hoy) == []  # ni «hace tiempo que no te vemos»
    conn.close()
