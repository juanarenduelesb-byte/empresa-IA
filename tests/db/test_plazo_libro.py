"""Q10: aviso del plazo del libro de siniestros (RD 287/2021, art. 14.2 c). PostgreSQL real, todo inventado."""

import os
from datetime import UTC, date, datetime, timedelta

import pytest

from varios.config import ajustes
from varios.procesos.estados import RAIZ
from varios.procesos.reglas import TransicionInvalida
from varios.seguros.apertura import vence_libro
from varios.seguros.expediente import Expediente

from .apoyo_siniestro import CASO, agente, ejecutor, persona, recibir
from .test_bandeja_siniestros import oficina  # noqa: F401
from .test_repaso_siniestros import Con, _hasta_revisar, dos  # noqa: F401

SRC = str(RAIZ / "src")


def _avisos(engine, cliente, usuario, hoy):
    with Con(engine, persona(cliente, usuario)) as r:
        return [x["motivo"] for x in r.esperan_a_persona(hoy) if x["tipo"] == "plazo_libro"]


@pytest.mark.parametrize(("llego", "vence"), [("2026-11-20", "2027-02-20"), ("2026-11-30", "2027-02-28"),
                                              ("2027-11-30", "2028-02-29"), ("2026-10-31", "2027-01-31"),
                                              ("2026-01-31", "2026-04-30"), ("2026-09-15", "2026-12-15")])
def test_tres_meses_de_fecha_a_fecha(llego, vence):
    assert vence_libro(date.fromisoformat(llego)).isoformat() == vence


def test_lo_devuelto_y_no_retomado_avisa_antes_de_los_tres_meses(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S01"]).solicitud_id
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(sid, "devuelta", "No lo entiendo")
        r.posponer(sid, datetime.now(UTC) + timedelta(days=5), "Luego")  # apartarlo no para el plazo
    assert _avisos(motor_app, ca, ua, date(2027, 1, 20)) == []  # quedan 31 días
    base = "Sin anotar en el libro de siniestros: el plazo "
    for hoy, dice in ((date(2027, 1, 21), "acaba el 20/02/2027, en 30 días"),
                      (date(2027, 2, 19), "acaba el 20/02/2027, mañana"),
                      (date(2027, 2, 20), "acaba el 20/02/2027, hoy"),
                      (date(2027, 2, 21), "acabó el 20/02/2027")):
        assert _avisos(motor_app, ca, ua, hoy) == [base + dice]
    with Con(motor_app, persona(ca, ua)) as r:  # se añade a lo que ya esperaba, no lo tapa
        assert [x["tipo"] for x in r.esperan_a_persona(date(2027, 2, 1))] == ["encargo", "tarea_parada", "plazo_libro"]
        r.mover_solicitud(sid, "PLANIFICADO", "Lo retomo")
        r.mover_tarea(r.tarea_del_paso(sid, "revisar").id, "running", "Lo retomo")
        Expediente(r).revisar(sid, "aceptada", "Ahora sí")
    assert _avisos(motor_app, ca, ua, date(2027, 2, 21)) == []  # ya está en el libro


def test_avisa_este_como_este_salvo_cerrado(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = recibir(motor_app, ca, CASO["S01"].mensaje).solicitud_id  # ni siquiera clasificado
    tarde = date(2027, 2, 1)
    assert len(_avisos(motor_app, ca, ua, tarde)) == 1
    with Con(motor_app, persona(ca, ua)) as r:
        for a in ("EN_CLASIFICACION", "RECHAZADO"):
            r.mover_solicitud(sid, a, "No es un siniestro")
    assert _avisos(motor_app, ca, ua, tarde) == []


def test_terminado_a_falta_de_la_poliza_avisa_y_se_puede_anotar(motor_app, dos):  # noqa: F811
    """S16: se pidió la documentación y se dio por terminado, pero el siniestro no está en el libro."""
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S16"]).solicitud_id
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(sid, "aceptada", "Se le pide")
        assert r.solicitud(sid).estado == "EN_QA"
    tarde = date(2027, 2, 20)
    assert len(_avisos(motor_app, ca, ua, tarde)) == 1
    with Con(motor_app, persona(ca, ua)) as r:
        r.mover_solicitud(sid, "RETRABAJO", "Ha mandado la póliza")
        with pytest.raises(TransicionInvalida):
            Expediente(r).revisar(sid, "aceptada", "x", {"queja": True})
        Expediente(r).revisar(sid, "corregida", "Ya está", {"poliza_numero": "FIC-HOG-001",
                                                            "fecha_ocurrencia": "2026-11-20"})
        assert Expediente(r).anotacion(sid).fecha_declaracion == CASO["S16"].fecha_recepcion
    ejecutor(motor_app, ca).todas()
    assert _avisos(motor_app, ca, ua, tarde) == []


def test_lo_de_un_tercero_no_avisa_ni_lo_de_otro_cliente(motor_app, dos):  # noqa: F811
    (ca, ua), (cb, ub) = dos["A"], dos["B"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S09"]).solicitud_id
    tarde = date(2027, 3, 1)
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(sid, "devuelta", "No sé si es un tercero")
        r.mover_solicitud(sid, "PLANIFICADO", "x")
        r.mover_tarea(r.tarea_del_paso(sid, "revisar").id, "running", "x")
    assert len(_avisos(motor_app, ca, ua, tarde)) == 1  # hasta que una persona lo confirme, cuenta
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(sid, "aceptada", "Es el vecino")
    assert _avisos(motor_app, ca, ua, tarde) == _avisos(motor_app, cb, ub, tarde) == []
    recibir(motor_app, cb, CASO["S01"].mensaje)
    assert (len(_avisos(motor_app, cb, ub, tarde)), _avisos(motor_app, ca, ua, tarde)) == (1, [])


def test_la_antelacion_se_puede_cambiar_el_plazo_no(motor_app, dos, monkeypatch):  # noqa: F811
    ca, ua = dos["A"]
    recibir(motor_app, ca, CASO["S01"].mensaje)
    monkeypatch.setenv("VARIOS_AVISO_LIBRO_DIAS", "5")
    ajustes.cache_clear()
    try:
        assert _avisos(motor_app, ca, ua, date(2027, 2, 14)) == []
        assert len(_avisos(motor_app, ca, ua, date(2027, 2, 15))) == 1
    finally:
        monkeypatch.undo()
        ajustes.cache_clear()


def test_sale_en_pendientes_y_en_la_bandeja(oficina, monkeypatch):  # noqa: F811
    api, h = oficina
    hoy = datetime.now(UTC).date()
    monkeypatch.setattr("varios.db.repositorio.hoy_es", lambda: hoy)
    r = api.post("/mensajes", headers=h["agente"], json={"texto": "Se ha roto un cristal", "canal": "correo",
                                                         "recibido_el": (hoy - timedelta(days=100)).isoformat()})
    sid = r.json()["encargo_id"]
    [p] = api.get("/pendientes", headers=h["t"]).json()
    assert (p["tipo"], p["encargo_id"], p["quedan_dias"] < 0) == ("plazo_libro", sid, True)
    [x] = api.get("/siniestros", headers=h["t"]).json()["siniestros"]
    assert x["espera"] == "plazo_libro" and "acabó" in x["plazo_libro"]
    assert "acabó" in api.get(f"/siniestros/{sid}", headers=h["t"]).json()["plazo_libro"]
    assert api.get("/pendientes", headers=h["s"]).json() == []


def test_un_agente_tambien_lo_ve(motor_app, dos):  # noqa: F811
    ca, _ = dos["A"]
    recibir(motor_app, ca, CASO["S01"].mensaje)
    with Con(motor_app, agente(ca)) as r:
        assert len(r.sin_anotar(date(2027, 2, 1))) == 1


def test_el_dia_de_verdad_es_el_de_hoy():
    """Las pruebas de esta carpeta fijan el día del aviso: aquí se mira que el programa use el de verdad."""
    import subprocess
    import sys

    sale = subprocess.run([sys.executable, "-c", "from varios.db.repositorio import hoy_es; print(hoy_es())"],
                          capture_output=True, text=True, check=True, env={**os.environ, "PYTHONPATH": SRC}).stdout
    assert abs((date.fromisoformat(sale.strip()) - datetime.now(UTC).date()).days) <= 1
