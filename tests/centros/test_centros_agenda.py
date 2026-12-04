"""Agenda: sin solapes por profesional ni por sala, mover y anular, y primer hueco (C1)."""

import pytest
from centros import agenda
from centros.errores import DatoNoValido, FueraDeHorario, Solape
from conftest import LUNES


def cita(conn, ids, hora, persona=0, sala=0, servicio="Corte de pelo", cliente=0, dia=LUNES):
    return agenda.crear_cita(conn, ids["c"][cliente], ids["p"][persona], ids["serv"][servicio], f"{dia}T{hora}",
                             sala_id=None if sala is None else ids["s"][sala])


def test_la_duracion_sale_del_servicio(conn, ids):
    cid = cita(conn, ids, "10:00", servicio="Tinte de raíz")
    fila = conn.execute("SELECT inicio, fin FROM cita WHERE id = ?", (cid,)).fetchone()
    assert (fila["inicio"], fila["fin"]) == (f"{LUNES}T10:00", f"{LUNES}T11:00")


def test_misma_persona_a_la_misma_hora_no(conn, ids):
    primera = cita(conn, ids, "10:00")
    with pytest.raises(Solape) as e:
        cita(conn, ids, "10:15", sala=1, cliente=1)
    assert e.value.citas == [primera]


def test_misma_sala_a_la_misma_hora_no(conn, ids):
    primera = cita(conn, ids, "10:00", persona=0, sala=0)
    with pytest.raises(Solape) as e:
        cita(conn, ids, "10:00", persona=1, sala=0, cliente=1)
    assert e.value.citas == [primera]
    assert str(e.value) == "Puesto 1 ya tiene una cita de 10:00 a 10:30."  # B6: dice qué sala y a qué hora


def test_una_que_empieza_cuando_acaba_otra_no_solapa(conn, ids):
    cita(conn, ids, "10:00")
    cita(conn, ids, "10:30", cliente=1)  # Corte de 30 min: acaba justo a las 10:30
    cita(conn, ids, "09:30", cliente=1)  # Acaba a las 10:00, cuando empieza la primera
    assert conn.execute("SELECT COUNT(*) FROM cita").fetchone()[0] == 3


def test_una_cita_larga_que_envuelve_a_otra_solapa(conn, ids):
    cita(conn, ids, "11:00")  # 11:00–11:30
    with pytest.raises(Solape):
        cita(conn, ids, "10:30", servicio="Mechas", sala=1, cliente=1)  # 10:30–12:30


def test_otra_persona_en_otra_sala_a_la_misma_hora_si(conn, ids):
    cita(conn, ids, "10:00", persona=0, sala=0)
    cita(conn, ids, "10:00", persona=1, sala=1, cliente=1)


def test_anular_libera_el_hueco(conn, ids):
    primera = cita(conn, ids, "10:00")
    agenda.anular_cita(conn, primera)
    cita(conn, ids, "10:00", cliente=1)
    with pytest.raises(DatoNoValido):
        agenda.anular_cita(conn, primera)


def test_mover_no_choca_consigo_misma(conn, ids):
    cid = cita(conn, ids, "10:00")
    agenda.mover_cita(conn, cid, f"{LUNES}T10:15")
    assert conn.execute("SELECT fin FROM cita WHERE id = ?", (cid,)).fetchone()["fin"] == f"{LUNES}T10:45"


def test_mover_encima_de_otra_falla_y_no_cambia_nada(conn, ids):
    cita(conn, ids, "10:00")
    otra = cita(conn, ids, "12:00", cliente=1)
    with pytest.raises(Solape):
        agenda.mover_cita(conn, otra, f"{LUNES}T10:15")
    assert conn.execute("SELECT inicio FROM cita WHERE id = ?", (otra,)).fetchone()["inicio"] == f"{LUNES}T12:00"


def test_mover_a_otra_persona_comprueba_a_esa_persona(conn, ids):
    cita(conn, ids, "10:00", persona=1, sala=1)
    mia = cita(conn, ids, "10:00", persona=0, sala=0, cliente=1)
    with pytest.raises(Solape):
        agenda.mover_cita(conn, mia, f"{LUNES}T10:00", persona_id=ids["p"][1])


def test_fuera_de_horario(conn, ids):
    with pytest.raises(FueraDeHorario):
        cita(conn, ids, "08:00")
    with pytest.raises(FueraDeHorario):
        cita(conn, ids, "13:45")  # acabaría a las 14:15, pasado el cierre de la mañana
    with pytest.raises(FueraDeHorario):
        cita(conn, ids, "10:00", dia="2027-01-17")  # domingo
    cita(conn, ids, "13:30")  # 13:30–14:00 cabe justo


def test_servicio_que_necesita_sala_sin_sala(conn, ids):
    with pytest.raises(DatoNoValido):
        cita(conn, ids, "10:00", sala=None)


def test_persona_sin_agenda_no_recibe_citas(conn, ids):
    with pytest.raises(DatoNoValido):
        agenda.crear_cita(conn, ids["c"][0], ids["admin"], ids["serv"]["Corte de pelo"], f"{LUNES}T10:00",
                          sala_id=ids["s"][0])


def test_fecha_mal_escrita(conn, ids):
    with pytest.raises(DatoNoValido):
        cita(conn, ids, "25:00")


# --- Primer hueco ---

def hueco(conn, ids, servicio, desde, **kw):
    return agenda.primer_hueco(conn, ids["serv"][servicio], desde, **kw)


def test_primer_hueco_es_la_apertura(conn, ids):
    h = hueco(conn, ids, "Corte de pelo", f"{LUNES}T08:00")
    assert (h.inicio, h.fin, h.persona_id, h.sala_id) == (f"{LUNES}T09:30", f"{LUNES}T10:00", ids["p"][0], ids["s"][0])


def test_primer_hueco_salta_lo_ocupado_de_esa_persona(conn, ids):
    cita(conn, ids, "09:30", servicio="Tinte de raíz")  # 09:30–10:30
    h = hueco(conn, ids, "Corte de pelo", f"{LUNES}T09:00", persona_id=ids["p"][0])
    assert h.inicio == f"{LUNES}T10:30"


def test_primer_hueco_usa_otra_persona_y_otra_sala_si_no_se_pide_una(conn, ids):
    cita(conn, ids, "09:30", persona=0, sala=0)
    h = hueco(conn, ids, "Corte de pelo", f"{LUNES}T09:00")
    assert (h.inicio, h.persona_id, h.sala_id) == (f"{LUNES}T09:30", ids["p"][1], ids["s"][1])


def test_primer_hueco_no_parte_un_servicio_entre_dos_tramos(conn, ids):
    h = hueco(conn, ids, "Mechas", f"{LUNES}T12:30")  # 120 min: no cabe antes de las 14:00
    assert h.inicio == f"{LUNES}T16:00"


def test_primer_hueco_salta_el_domingo(conn, ids):
    h = hueco(conn, ids, "Corte de pelo", "2027-01-16T14:00")  # sábado ya cerrado
    assert h.inicio == "2027-01-18T09:30"  # lunes


def test_primer_hueco_desde_media_mañana_va_al_siguiente_paso(conn, ids):
    h = hueco(conn, ids, "Corte de pelo", f"{LUNES}T10:07")
    assert h.inicio == f"{LUNES}T10:15"


def test_primer_hueco_con_sala_libre_pero_sin_nadie_libre(conn, ids):
    # Las dos profesionales están con mechas de 09:30 a 11:30; el puesto 3 está libre pero no hay quien atienda.
    cita(conn, ids, "09:30", persona=0, sala=0, servicio="Mechas")
    cita(conn, ids, "09:30", persona=1, sala=1, servicio="Mechas", cliente=1)
    h = hueco(conn, ids, "Corte de pelo", f"{LUNES}T09:30")
    assert h.inicio == f"{LUNES}T11:30"  # el puesto 3 está libre, pero no hay nadie libre antes


def test_primer_hueco_con_sala_fija_ocupada(conn, ids):
    cita(conn, ids, "09:30", persona=0, sala=2, servicio="Tinte de raíz")
    h = hueco(conn, ids, "Corte de pelo", f"{LUNES}T09:30", sala_id=ids["s"][2])
    assert (h.inicio, h.persona_id) == (f"{LUNES}T10:30", ids["p"][0])


def test_el_hueco_encontrado_se_puede_reservar(conn, ids):
    cita(conn, ids, "09:30", persona=0, sala=0)
    h = hueco(conn, ids, "Corte de pelo", f"{LUNES}T09:00")
    agenda.crear_cita(conn, ids["c"][1], h.persona_id, ids["serv"]["Corte de pelo"], h.inicio, sala_id=h.sala_id)


def test_sin_hueco_en_el_plazo_devuelve_none(conn, ids):
    conn.execute("DELETE FROM horario")
    assert hueco(conn, ids, "Corte de pelo", f"{LUNES}T09:00", dias=7) is None
