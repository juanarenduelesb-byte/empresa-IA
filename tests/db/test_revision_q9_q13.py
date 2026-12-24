"""Lo que encontró una revisión independiente en Q9 a Q13, cada cosa con su prueba. PostgreSQL real, todo inventado."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from varios.api.app import app
from varios.api.identidad import emitir
from varios.api.oficina import obtener_motor
from varios.config import ajustes
from varios.db.puerta import Puerta
from varios.db.repositorio import NoEncontrado
from varios.modelos.adaptador import ProveedorSimulado
from varios.procesos.reglas import AprobacionInvalida, MensajeNoValido, TransicionInvalida
from varios.seguros.expediente import Expediente

from .apoyo_siniestro import CASO, agente, ejecutor, persona, planificar, recibir
from .test_cartas import _revisado
from .test_repaso_siniestros import (  # noqa: F401
    Con,
    _abrir_con_error,
    _como,
    _donde,
    _hasta_aprobar,
    _hasta_revisar,
    dos,
)


@pytest.fixture()
def api(motor_app, monkeypatch):
    monkeypatch.setenv("VARIOS_JWT_SECRETO", "solo-pruebas-" + "x" * 40)
    ajustes.cache_clear()
    app.dependency_overrides[obtener_motor] = lambda: motor_app
    yield TestClient(app)
    app.dependency_overrides.pop(obtener_motor, None)
    ajustes.cache_clear()


def _mover(engine, quien, sid, *estados):
    for a in estados:
        with Con(engine, quien) as r:
            r.mover_solicitud(sid, a, "x")


def _aprobar(engine, dos, sid):  # noqa: F811
    with Con(engine, persona(*dos["A"])) as r:
        [ap] = [a for a in r.aprobaciones(sid) if a.decision == "pendiente"]
        r.decidir_aprobacion(ap.id, True, "Bien")


@pytest.fixture()
def cortado(motor_app, dos, monkeypatch):  # noqa: F811
    """El proceso cae justo después de llamar a la aseguradora: la marca de «usada» se deshace con la transacción."""
    ca, _ = dos["A"]
    sid, llamadas = _hasta_aprobar(motor_app, dos), []
    _aprobar(motor_app, dos, sid)
    ej = ejecutor(motor_app, ca)
    de_verdad, anotar = ej.implementaciones, Puerta._anotar

    def abre(p):
        llamadas.append(p)
        return {"numero_parte": f"INV-{len(llamadas)}"}

    def cae(self, tarea, capacidad, cap, parametros, resultado, *a, **k):
        if capacidad == "aseguradora.abrir_parte" and resultado == "ok":
            raise RuntimeError("corte")
        return anotar(self, tarea, capacidad, cap, parametros, resultado, *a, **k)
    ej.implementaciones = lambda r, t: de_verdad(r, t) | {"aseguradora.abrir_parte": abre}
    monkeypatch.setattr(Puerta, "_anotar", cae)
    ej.todas()
    monkeypatch.setattr(Puerta, "_anotar", anotar)
    assert len(llamadas) == 1
    return sid, ej, llamadas


# --- 1 y 2: nunca dos partes ------------------------------------------------------------------------------
def test_tras_un_corte_no_se_abre_otro_parte(motor_app, dos, cortado):  # noqa: F811
    ca, ua = dos["A"]
    sid, ej, llamadas = cortado
    _mover(motor_app, persona(ca, ua), sid, "PLANIFICADO", "EN_EJECUCION", "EN_QA", "RETRABAJO")
    with Con(motor_app, persona(ca, dos["ta"], "operador")) as r:
        assert r.apertura_intentada(sid) and not Expediente(r).ver(sid)["se_puede_revisar_otra_vez"]
        with pytest.raises(TransicionInvalida):
            Expediente(r).revisar(sid, "aceptada", "Bien")
    ej.todas()
    assert len(llamadas) == 1


def test_tras_un_corte_se_dice_que_se_abrio_y_queda_en_el_libro(motor_app, dos, cortado):  # noqa: F811
    ca, ua = dos["A"]
    sid, ej, llamadas = cortado
    with Con(motor_app, persona(ca, ua)) as r:
        r.comprobar_intento(r.tarea_del_paso(sid, "abrir").id, True, "Está en el portal", {"numero_parte": "INV-1"})
    ej.todas()
    with Con(motor_app, persona(ca, ua)) as r:
        assert Expediente(r).anotacion(sid).numero_parte == "INV-1" and r.solicitud(sid).estado == "EN_QA"
    assert len(llamadas) == 1


def test_tras_un_corte_se_dice_que_no_se_abrio_y_se_aprueba_otra_vez(motor_app, dos, cortado):  # noqa: F811
    ca, ua = dos["A"]
    sid, ej, llamadas = cortado
    with Con(motor_app, persona(ca, ua)) as r:
        r.comprobar_intento(r.tarea_del_paso(sid, "abrir").id, False, "He llamado: no consta")
    ej.todas()
    assert len(llamadas) == 1  # hace falta otra aprobación
    _aprobar(motor_app, dos, sid)
    ej.todas()
    assert len(llamadas) == 2 and _como(motor_app, ca, ua, sid)[0] == "EN_QA"


def test_se_abrio_vale_aunque_el_encargo_se_rehiciera(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _abrir_con_error(motor_app, dos)
    _mover(motor_app, persona(ca, ua), sid, "PLANIFICADO", "EN_EJECUCION", "EN_QA", "RETRABAJO")
    with Con(motor_app, persona(ca, ua)) as r:
        t = r.tarea_del_paso(sid, "abrir").id
        r.comprobar_intento(t, True, "Está en el portal", {"numero_parte": "INV-7"})
    ejecutor(motor_app, ca).todas()
    with Con(motor_app, persona(ca, ua)) as r:
        assert Expediente(r).anotacion(sid).numero_parte == "INV-7" and r.solicitud(sid).estado == "EN_QA"
        with pytest.raises(TransicionInvalida, match="ningún intento"):  # ya consta: no se puede decir que no
            r.comprobar_intento(t, False, "Mejor no")


def test_la_pantalla_sabe_que_hubo_un_intento(motor_app, dos, cortado, api):  # noqa: F811
    ca, ua = dos["A"]
    h = {"Authorization": f"Bearer {emitir(ua, ca)}"}
    a = api.get(f"/siniestros/{cortado[0]}", headers=h).json()["aprobacion"]
    assert a["usada_en"] is None and a["intentada"] is True


# --- 3 y 5: ni un agente ni una persona cierran a mano lo que no se hizo ------------------------------------
@pytest.mark.parametrize("paso", ["revisar", "registrar"])
def test_un_agente_no_cancela_un_paso_del_siniestro(motor_app, dos, paso):  # noqa: F811
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S01"]).solicitud_id
    for quien in (agente(ca), persona(ca, ua)):
        with Con(motor_app, quien) as r:
            with pytest.raises(TransicionInvalida):
                r.mover_tarea(r.tarea_del_paso(sid, paso).id, "cancelled", "No hace falta")
    with Con(motor_app, agente(ca)) as r:
        with pytest.raises(TransicionInvalida):
            r.mover_tarea(r.tarea_del_paso(sid, "abrir").id, "cancelled", "No hace falta")


def test_si_alguien_da_la_revision_por_hecha_se_puede_revisar_despues(motor_app, dos):  # noqa: F811
    """Antes no tenía salida: ni revisar, ni terminar; solo cancelarlo."""
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S01"]).solicitud_id
    with Con(motor_app, persona(ca, ua)) as r:
        t = r.tarea_del_paso(sid, "revisar").id
        r.mover_tarea(t, "running", "x")
        r.mover_tarea(t, "succeeded", "Me la salto")
    ejecutor(motor_app, ca).todas()
    assert _como(motor_app, ca, ua, sid)[0] == "ESCALADO"  # no se ha abierto nada
    with Con(motor_app, persona(ca, dos["ta"], "operador")) as r:
        r.mover_solicitud(sid, "PLANIFICADO", "x")
        assert Expediente(r).ver(sid)["se_puede_revisar_otra_vez"]
        Expediente(r).revisar(sid, "aceptada", "Ahora sí")
    ejecutor(motor_app, ca).todas()
    assert _como(motor_app, ca, ua, sid)[2] == ["aprobacion"]


def test_con_el_parte_abierto_y_sin_su_numero_no_se_termina(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _hasta_aprobar(motor_app, dos)
    _aprobar(motor_app, dos, sid)
    ej = ejecutor(motor_app, ca)
    ej.una()  # solo `abrir`
    with Con(motor_app, persona(ca, ua)) as r:
        assert r.tarea_del_paso(sid, "abrir").estado == "succeeded"
        with pytest.raises(TransicionInvalida, match="número"):
            r.mover_solicitud(sid, "EN_QA", "Tengo prisa")
    ej.todas()
    assert _como(motor_app, ca, ua, sid)[0] == "EN_QA"


# --- 4: quien revisó alguna vez no aprueba, y la pantalla lo dice --------------------------------------------
def test_quien_devolvio_no_aprueba_y_la_api_lo_dice(motor_app, dos, api):  # noqa: F811
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S01"]).solicitud_id
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(sid, "devuelta", "Míralo tú")
        r.mover_solicitud(sid, "PLANIFICADO", "x")
        r.mover_tarea(r.tarea_del_paso(sid, "revisar").id, "running", "x")
    with Con(motor_app, persona(ca, dos["ta"], "operador")) as r:
        Expediente(r).revisar(sid, "aceptada", "Bien")
    ejecutor(motor_app, ca).todas()
    d = api.get(f"/siniestros/{sid}", headers={"Authorization": f"Bearer {emitir(ua, ca)}"}).json()
    assert set(d["revisores"]) == {str(ua), str(dos["ta"])}
    with Con(motor_app, persona(ca, ua)) as r:
        with pytest.raises(AprobacionInvalida):
            r.decidir_aprobacion(d["aprobacion"]["id"], True, "Bien")


# --- 9 y 11: datos de salud ----------------------------------------------------------------------------------
def test_con_heridos_la_poliza_que_escribe_la_persona_es_de_la_cartera(motor_app, motor_admin, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S08"]).solicitud_id
    with Con(motor_app, persona(ca, ua)) as r:
        with pytest.raises(MensajeNoValido, match="cartera"):
            Expediente(r).revisar(sid, "corregida", "x", {"poliza_numero": "Lucia fractura de cadera 2"})
    assert _donde(motor_admin, ca, "fractura") == []
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(sid, "corregida", "x", {"poliza_numero": "FIC-HOG-001"})


def test_un_mensaje_rechazado_no_guarda_su_texto(motor_app, motor_admin, dos):  # noqa: F811
    ca, ua = dos["A"]
    c = CASO["S08"]
    planificar(motor_app, ca, ua, recibir(motor_app, ca, c.mensaje).solicitud_id)
    ejecutor(motor_app, ca).todas()
    copia = recibir(motor_app, ca, c.mensaje + " ")
    with Con(motor_app, persona(ca, ua)) as r:
        r.salir_de_cuarentena(copia.id, "rechazado", "Es el mismo")
    assert _donde(motor_admin, ca, "urgencias") == []


# --- 10 y 14 -------------------------------------------------------------------------------------------------
def test_una_queja_vista_despues_se_ve_en_el_libro(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S01"]).solicitud_id
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(sid, "aceptada", "x")
    _mover(motor_app, persona(ca, ua), sid, "EN_QA", "RETRABAJO")
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(sid, "corregida", "x", {"queja": True})
        a = Expediente(r).anotacion(sid)
        assert Expediente(r).rectificacion(a) == {"reclamacion": ["ninguna", "por_clasificar"]}
        Expediente(r).actualizar_libro(a.id, "Es de otra clase", reclamacion="otra")
        assert Expediente(r).rectificacion(a) == {}


def test_cerrado_ya_no_pide_la_carta(motor_app, motor_admin, dos):  # noqa: F811
    from sqlalchemy import text

    sid = _revisado(motor_app, dos, "S16")
    with Con(motor_app, persona(*dos["A"])) as r:
        assert len(Expediente(r).cartas_por_aprobar()) == 1
    with motor_admin.begin() as c:
        c.execute(text("UPDATE solicitud SET estado = 'CERRADO' WHERE id = :s"), {"s": sid})
    with Con(motor_app, persona(*dos["A"])) as r:
        assert Expediente(r).cartas_por_aprobar() == []


# --- lo que el modelo no lee ------------------------------------------------------------------------------------
@pytest.fixture()
def sin_leer(motor_app, dos):  # noqa: F811
    """El modelo contesta dos veces algo que no vale: el paso se para y va a una persona."""
    ca, ua = dos["A"]
    c = CASO["S01"]
    doc = recibir(motor_app, ca, c.mensaje, c.canal, c.fecha_recepcion)
    planificar(motor_app, ca, ua, doc.solicitud_id)
    malo = ProveedorSimulado(lambda p: "no sé")
    reloj = [datetime.now(UTC)]
    ej = ejecutor(motor_app, ca, malo, reloj=lambda: reloj[0])
    for _ in range(3):
        ej.todas()
        reloj[0] += timedelta(hours=1)
    assert _como(motor_app, ca, ua, doc.solicitud_id)[0] == "ESCALADO"
    return doc.solicitud_id


def test_lo_que_el_modelo_no_lee_lo_lee_una_persona_y_llega_al_libro(motor_app, dos, sin_leer):  # noqa: F811
    ca, ua = dos["A"]
    quien = persona(ca, dos["ta"], "operador")
    with Con(motor_app, quien) as r:
        x = Expediente(r).leer_a_mano(sin_leer, "El modelo no lo entiende")
        assert x.modelo == "persona/a mano" and set(x.valores.values()) == {None}
    ejecutor(motor_app, ca).todas()
    with Con(motor_app, quien) as r:
        with pytest.raises(TransicionInvalida, match="confírmalo"):  # nada se da por supuesto
            Expediente(r).revisar(sin_leer, "aceptada", "x")
        datos = {k: v for k, v in CASO["S01"].hechos.model_dump(mode="json").items() if v is not None}
        rev = Expediente(r).revisar(sin_leer, "corregida", "Lo he leído yo", datos)
        assert rev.resultado["accion"] == "preparar_parte" and Expediente(r).anotacion(sin_leer) is not None
    ejecutor(motor_app, ca).todas()
    _aprobar(motor_app, dos, sin_leer)
    ejecutor(motor_app, ca).todas()
    assert _como(motor_app, ca, ua, sin_leer)[0] == "EN_QA"


def test_quien_y_cuando_se_lee_a_mano(motor_app, dos, sin_leer):  # noqa: F811
    (ca, ua), (cb, ub) = dos["A"], dos["B"]
    for quien, error in ((agente(ca), AprobacionInvalida), (persona(cb, ub), NoEncontrado)):
        with Con(motor_app, quien) as r:
            with pytest.raises(error):
                Expediente(r).leer_a_mano(sin_leer, "x")
    with Con(motor_app, persona(ca, ua)) as r:
        with pytest.raises(TransicionInvalida, match="motivo"):
            Expediente(r).leer_a_mano(sin_leer, " ")
    leido = _hasta_revisar(motor_app, ca, ua, CASO["S02"]).solicitud_id
    with Con(motor_app, persona(ca, ua)) as r:
        with pytest.raises(TransicionInvalida, match="no está parado"):  # el modelo ya lo leyó: se corrige al revisar
            Expediente(r).leer_a_mano(leido, "x")
        Expediente(r).leer_a_mano(sin_leer, "x")
        with pytest.raises(TransicionInvalida, match="no está parado"):
            Expediente(r).leer_a_mano(sin_leer, "x")


def test_leer_a_mano_por_la_api(motor_app, dos, api, sin_leer):  # noqa: F811
    (ca, ua), (cb, ub) = dos["A"], dos["B"]
    ruta = f"/encargos/{sin_leer}/leer-a-mano"
    for (u, c), codigo in (((ub, cb), 404), ((ua, ca), 201), ((ua, ca), 409)):
        r = api.post(ruta, headers={"Authorization": f"Bearer {emitir(u, c)}"}, json={"motivo": "Lo leo yo"})
        assert r.status_code == codigo


def test_sin_constar_heridos_no_queda_lo_que_escribe_la_persona(motor_app, motor_admin, dos, sin_leer):  # noqa: F811
    """D-024: quien lo lee a mano, o lo devuelve sin confirmar si hay heridos, puede contar una lesión en el motivo. Ni
    la auditoría ni la revisión se borran, así que ese texto no entra."""
    from sqlalchemy import text

    ca, _ = dos["A"]
    quien, lesion = persona(ca, dos["ta"], "operador"), "La conductora se rompió la muñeca"
    with Con(motor_app, quien) as r:
        Expediente(r).leer_a_mano(sin_leer, lesion)
    ejecutor(motor_app, ca).todas()
    with Con(motor_app, quien) as r:
        rev = Expediente(r).revisar(sin_leer, "devuelta", lesion)
        assert "No consta si hay daños personales" in rev.motivo
    with motor_admin.connect() as c:
        filas = [str(tuple(f)) for tabla in ("evento_auditoria", "revision", "tarea", "solicitud")
                 for f in c.execute(text(f"SELECT * FROM {tabla}"))]  # noqa: S608
    assert any("El modelo no consiguió leerlo" in f for f in filas) and not any("muñeca" in f for f in filas)
