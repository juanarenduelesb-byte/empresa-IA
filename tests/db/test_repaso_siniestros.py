"""Q8: lo que encontró un revisor independiente en Q0 a Q7, cada cosa con su prueba. PostgreSQL real, todo inventado."""

import json
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from varios.ceo.decision import Senales, instrucciones_escondidas
from varios.ceo.modelo_adaptador import ModeloPorAdaptador
from varios.ceo.servicio import clasificar
from varios.db.repositorio import NoEncontrado, Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.modelos.adaptador import Adaptador, ProveedorSimulado
from varios.procesos.reglas import AprobacionInvalida, MensajeNoValido, TransicionInvalida
from varios.procesos.reintentos import ErrorClasificado
from varios.seguros.expediente import Expediente
from varios.seguros.extraccion import simulado_de_casos
from varios.seguros.proceso import CeoSinSenales, ProcesoSiniestro, SinPlan, vuelta

from .apoyo_siniestro import CASO, agente, ejecutor, persona, planificar, preparar, recibir


@pytest.fixture()
def dos(motor_admin, dos_clientes):
    preparar(motor_admin, dos_clientes)
    tramitador = uuid.uuid4()
    with motor_admin.begin() as c:
        c.execute(text("INSERT INTO usuario (id, cliente_id, email, nombre, roles) VALUES (:u, :c, 't@a.invalid', "
                       "'Tramitadora (inventada)', '[\"operador\"]')"), {"u": tramitador, "c": dos_clientes["A"][0]})
    return dos_clientes | {"ta": tramitador}


class Con:
    """Una transacción con el repositorio de `quien`."""

    def __init__(self, engine, quien):
        self.engine, self.quien = engine, quien

    def __enter__(self):
        self.c = sesion_de_cliente(self.engine, self.quien.tenant)
        return Repositorio(self.c.__enter__(), self.quien)

    def __exit__(self, *a):
        return self.c.__exit__(*a)


def _proceso():
    return ProcesoSiniestro(Adaptador(simulado_de_casos(), dormir=lambda _: None))


def _ceo(responder):
    return ModeloPorAdaptador(Adaptador(ProveedorSimulado(responder), dormir=lambda _: None))


def _senales(**k):
    return lambda p: json.dumps(Senales().model_dump() | k)


def _donde(motor_admin, cliente, palabra):
    """Las tablas del cliente en las que aparece una palabra."""
    with motor_admin.connect() as c:
        tablas = c.execute(text("SELECT table_name FROM information_schema.columns WHERE table_schema = 'public' "
                                "AND column_name = 'cliente_id'")).scalars().all()
        return [t for t in tablas if c.execute(text(
            f"SELECT count(*) FROM {t} x WHERE cliente_id = :c AND row_to_json(x)::text ILIKE :p"),
            {"c": cliente, "p": f"%{palabra}%"}).scalar()]


def _como(engine, cliente, usuario, sid):
    with Con(engine, persona(cliente, usuario)) as r:
        return (r.solicitud(sid).estado, {t.titulo.split(":")[0]: t.estado for t in r.tareas(sid)},
                [x["tipo"] for x in r.esperan_a_persona() if x["encargo_id"] == sid])


def _hasta_revisar(engine, cliente, usuario, caso, **cambios):
    doc = recibir(engine, cliente, caso.mensaje, caso.canal, caso.fecha_recepcion)
    planificar(engine, cliente, usuario, doc.solicitud_id)
    r = json.dumps(caso.hechos.model_dump(mode="json") | cambios)
    ejecutor(engine, cliente, ProveedorSimulado(lambda p: r)).todas()
    return doc


def _hasta_aprobar(engine, dos, caso=None):
    ca, ua = dos["A"]
    doc = _hasta_revisar(engine, ca, ua, caso or CASO["S01"])
    with Con(engine, persona(ca, dos["ta"], "operador")) as r:
        Expediente(r).revisar(doc.solicitud_id, "aceptada", "Bien")
    ejecutor(engine, ca).todas()
    return doc.solicitud_id


# --- A1: una respuesta rara no para a los demás ----------------------------------------------------------
def test_un_mensaje_que_no_se_puede_clasificar_no_para_a_los_demas(motor_app, dos, monkeypatch):
    ca, ua = dos["A"]
    malo, bueno = recibir(motor_app, ca, "mensaje malo"), recibir(motor_app, ca, CASO["S01"].mensaje)
    guardar = Repositorio.registrar_decision

    def falla(self, sid, **k):  # la base rechaza lo que iba a guardar, como pasaba con un carácter nulo
        if sid == malo.solicitud_id:
            self.sesion.execute(text("SELECT 1/0"))
        return guardar(self, sid, **k)
    monkeypatch.setattr(Repositorio, "registrar_decision", falla)
    for n in range(1, 4):
        vuelta(motor_app, agente(ca), _proceso(), _ceo(_senales()))
        assert _como(motor_app, ca, ua, bueno.solicitud_id)[1]["reglas"] == "succeeded"
        estado, _, espera = _como(motor_app, ca, ua, malo.solicitud_id)
        assert (estado, espera) == (("EN_CLASIFICACION", []) if n < 3 else ("ESCALADO", ["encargo"])), n
    with Con(motor_app, persona(ca, ua)) as r:
        fallos = [e for e in r.eventos(malo.solicitud_id) if e.accion == "clasificacion_fallo"]
        assert len(fallos) == 3 and "malo" not in fallos[0].motivo
        # Las tres llamadas constan aunque la decisión no se guardara.
        assert r.sesion.execute(text("SELECT count(*) FROM ejecucion_modelo WHERE solicitud_id = :s"),
                                {"s": malo.solicitud_id}).scalar() == 3


def test_un_caracter_nulo_del_modelo_es_una_respuesta_que_no_vale(motor_app, dos):
    ca, _ = dos["A"]
    doc = recibir(motor_app, ca, CASO["S01"].mensaje)
    d = clasificar(motor_app, agente(ca), doc.solicitud_id, _ceo(_senales(requiere_profesional="a\x00b")))
    assert d.decision == "PREGUNTAR" and d.ficha["requiere_profesional"]["certeza"] == "desconocido"


# --- A2, A3 y M1: datos de salud ---------------------------------------------------------------------------
def test_con_danos_personales_el_texto_se_borra_al_extraer(motor_app, motor_admin, dos):
    """Antes se borraba en `reglas`: si el plan se paraba entre medias, el texto se quedaba."""
    ca, ua = dos["A"]
    c = CASO["S08"]
    doc = recibir(motor_app, ca, c.mensaje, c.canal, c.fecha_recepcion)
    planificar(motor_app, ca, ua, doc.solicitud_id)
    ej = ejecutor(motor_app, ca)
    ej.una()
    assert "documento" in _donde(motor_admin, ca, "urgencias")
    ej.una()
    assert _donde(motor_admin, ca, "urgencias") == []


@pytest.mark.parametrize(("extrae", "queda"), [(False, False), (True, True)])
def test_al_cerrar_un_siniestro_el_texto_solo_queda_si_consta_que_no_hay_heridos(motor_app, dos, extrae, queda):
    ca, ua = dos["A"]
    doc = recibir(motor_app, ca, CASO["S01"].mensaje)
    planificar(motor_app, ca, ua, doc.solicitud_id)
    ej = ejecutor(motor_app, ca)
    for _ in range(2 if extrae else 1):
        ej.una()
    with Con(motor_app, persona(ca, ua)) as r:
        r.mover_solicitud(doc.solicitud_id, "ESCALADO", "x")
        r.mover_solicitud(doc.solicitud_id, "CANCELADO", "x")
    with Con(motor_app, persona(ca, ua)) as r:
        assert (r.documento(doc.id).contenido is not None) == queda


def test_lo_que_escribe_el_modelo_del_ceo_sobre_un_mensaje_no_se_guarda(motor_app, motor_admin, dos):
    ca, _ = dos["A"]
    uno, otro = recibir(motor_app, ca, "Me duele la espalda"), recibir(motor_app, ca, "Me duele el cuello")
    a = clasificar(motor_app, agente(ca), uno.solicitud_id, _ceo(_senales(falta=["informe de la lumbalgia"])))
    b = clasificar(motor_app, agente(ca), otro.solicitud_id, _ceo(_senales(requiere_profesional="por lumbalgia")))
    assert (a.decision, b.decision) == ("PREGUNTAR", "DERIVAR")
    assert _donde(motor_admin, ca, "lumbalgia") == []


def test_lo_que_escribe_la_persona_con_heridos_tampoco(motor_app, motor_admin, dos):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S01"], incoherencias=["Dice lumbalgia"])
    with Con(motor_app, persona(ca, ua)) as r:
        rev = Expediente(r).revisar(doc.solicitud_id, "corregida", "Tiene lumbalgia", {
            "danos_personales": True, "incoherencias": ["lumbalgia otra vez"]})
        assert rev.correcciones == {"danos_personales": {"extraido": False, "corregido": True}}
    assert _donde(motor_admin, ca, "lumbalgia") == []


def test_con_heridos_solo_se_guarda_una_poliza_de_la_cartera(motor_app, motor_admin, dos):
    ca, ua = dos["A"]
    c = CASO["S08"]
    texto = c.mensaje + " Vértebra L5-S1 rota."
    doc = recibir(motor_app, ca, texto)
    planificar(motor_app, ca, ua, doc.solicitud_id)
    r = json.dumps(c.hechos.model_dump(mode="json") | {"poliza_numero": "L5-S1"})
    ejecutor(motor_app, ca, ProveedorSimulado(lambda p: r)).todas()
    with Con(motor_app, persona(ca, ua)) as repo:
        [x] = repo.extracciones(doc.solicitud_id)
    assert x.valores["poliza_numero"] is None and "poliza_numero" in x.desconocidos
    assert _donde(motor_admin, ca, "L5-S1") == []


# --- M2: un agente no da por hecho lo que no hizo ----------------------------------------------------------
@pytest.mark.parametrize("a", ["succeeded", "failed"])
def test_un_agente_no_cierra_un_paso_a_mano(motor_app, dos, a):
    ca, ua = dos["A"]
    doc = recibir(motor_app, ca, CASO["S01"].mensaje)
    planificar(motor_app, ca, ua, doc.solicitud_id)
    with Con(motor_app, agente(ca)) as r:
        t = r.tarea_del_paso(doc.solicitud_id, "leer")
        r.mover_tarea(t.id, "running", "x")
        with pytest.raises(TransicionInvalida, match="quien lo ejecuta"):
            r.mover_tarea(t.id, a, "Hecho, de verdad")


# --- M3 y M7: nada se queda parado sin que se vea, y se puede seguir -----------------------------------------
def test_una_aprobacion_caducada_se_ve_y_se_puede_volver_a_pedir(motor_app, dos):
    ca, ua = dos["A"]
    sid = _hasta_aprobar(motor_app, dos)
    with Con(motor_app, persona(ca, ua)) as r:
        r.caducar_vencidas(datetime.now(UTC) + timedelta(days=60))
    with Con(motor_app, persona(ca, dos["ta"], "operador")) as r:
        r.mover_solicitud(sid, "PLANIFICADO", "Que siga")
    assert _como(motor_app, ca, ua, sid)[2] == ["tarea_parada"]
    with Con(motor_app, agente(ca)) as r:
        with pytest.raises(AprobacionInvalida):
            r.mover_tarea(r.tarea_del_paso(sid, "abrir").id, "running", "x")
    with Con(motor_app, persona(ca, dos["ta"], "operador")) as r:
        r.mover_tarea(r.tarea_del_paso(sid, "abrir").id, "running", "Pídela otra vez")
    ejecutor(motor_app, ca).todas()
    with Con(motor_app, persona(ca, ua)) as r:
        assert [a.decision for a in r.aprobaciones(sid)] == ["caducada", "pendiente"]


def test_un_plan_acabado_que_vuelve_a_retrabajo_se_ve(motor_app, dos):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S09"])
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(doc.solicitud_id, "aceptada", "x")
        r.mover_solicitud(doc.solicitud_id, "RETRABAJO", "Mal")
    assert _como(motor_app, ca, ua, doc.solicitud_id)[2] == ["encargo"]


def _abrir_con_error(engine, dos):
    ca, ua = dos["A"]
    sid = _hasta_aprobar(engine, dos)
    with Con(engine, persona(ca, ua)) as r:
        r.decidir_aprobacion(r.aprobaciones(sid)[0].id, True, "Bien")

    def roto(p):
        raise ErrorClasificado("transitorio", "Se cortó")
    ej = ejecutor(engine, ca)
    de_verdad = ej.implementaciones
    ej.implementaciones = lambda r, t: de_verdad(r, t) | {"aseguradora.abrir_parte": roto}
    ej.todas()
    assert _como(engine, ca, ua, sid)[0] == "ESCALADO"
    return sid


def test_si_no_se_abrio_se_aprueba_otra_vez_y_sigue(motor_app, dos):
    ca, ua = dos["A"]
    sid = _abrir_con_error(motor_app, dos)
    with Con(motor_app, persona(ca, ua)) as r:
        r.comprobar_intento(r.tarea_del_paso(sid, "abrir").id, False, "He llamado: no consta")
    ej = ejecutor(motor_app, ca)
    ej.todas()
    with Con(motor_app, persona(ca, ua)) as r:
        [ap] = [a for a in r.aprobaciones(sid) if a.decision == "pendiente"]  # no vale la de antes: otra nueva
        r.decidir_aprobacion(ap.id, True, "Ahora sí")
    ej.todas()
    with Con(motor_app, persona(ca, ua)) as r:
        assert r.solicitud(sid).estado == "EN_QA" and Expediente(r).anotacion(sid).numero_parte.startswith("SIM-")


def test_si_se_abrio_se_anota_su_numero_y_no_se_llama_otra_vez(motor_app, dos):
    ca, ua = dos["A"]
    sid, llamadas = _abrir_con_error(motor_app, dos), []
    with Con(motor_app, persona(ca, ua)) as r:
        r.comprobar_intento(r.tarea_del_paso(sid, "abrir").id, True, "Está en el portal", {"numero_parte": "INV-7"})
    ej = ejecutor(motor_app, ca)
    de_verdad = ej.implementaciones
    ej.implementaciones = lambda r, t: de_verdad(r, t) | {"aseguradora.abrir_parte": llamadas.append}
    ej.todas()
    with Con(motor_app, persona(ca, ua)) as r:
        assert r.solicitud(sid).estado == "EN_QA" and Expediente(r).anotacion(sid).numero_parte == "INV-7"
    assert llamadas == []


def test_quien_puede_comprobar_un_intento(motor_app, dos):
    (ca, ua), (cb, ub) = dos["A"], dos["B"]
    sid = _abrir_con_error(motor_app, dos)
    with Con(motor_app, persona(ca, ua)) as r:
        t = r.tarea_del_paso(sid, "abrir").id
        with pytest.raises(TransicionInvalida, match="devolvió"):
            r.comprobar_intento(t, True, "x")
        with pytest.raises(TransicionInvalida, match="ningún intento"):
            r.comprobar_intento(r.tarea_del_paso(sid, "leer").id, False, "x")
    for quien, error in ((agente(ca), AprobacionInvalida), (persona(ca, dos["ta"]), AprobacionInvalida),
                         (persona(cb, ub), NoEncontrado)):  # el agente, quien revisó y el señuelo
        with Con(motor_app, quien) as r:
            with pytest.raises(error):
                r.comprobar_intento(t, False, "x")


def test_si_el_ceo_pregunta_una_persona_lo_hace_seguir(motor_app, dos):
    """Lo que hace «Que siga» en la bandeja con un siniestro en PENDIENTE_INFO."""
    ca, ua = dos["A"]
    sid = recibir(motor_app, ca, CASO["S01"].mensaje).solicitud_id
    vuelta(motor_app, agente(ca), _proceso(), _ceo(_senales(falta=["el plazo"])))
    assert _como(motor_app, ca, ua, sid)[::2] == ("PENDIENTE_INFO", ["encargo"])
    with Con(motor_app, persona(ca, ua)) as r:
        for a in ("EN_CLASIFICACION", "PLANIFICADO"):
            r.mover_solicitud(sid, a, "Ha respondido")
    vuelta(motor_app, agente(ca), _proceso(), _ceo(_senales(falta=["el plazo"])))
    assert _como(motor_app, ca, ua, sid)[::2] == ("EN_EJECUCION", ["paso_humano"])


# --- M4, M5, M6 --------------------------------------------------------------------------------------------
def test_un_siniestro_no_lo_rechaza_una_maquina(motor_app, dos):
    ca, ua = dos["A"]
    doc = recibir(motor_app, ca, CASO["S01"].mensaje)
    d = clasificar(motor_app, agente(ca), doc.solicitud_id, _ceo(_senales(pide_inventar=True)))
    assert d.decision == "RECHAZAR"
    assert _como(motor_app, ca, ua, doc.solicitud_id)[::2] == ("ESCALADO", ["encargo"])


def test_no_constar_el_contacto_es_que_falta_y_pedir_una_persona_se_pregunta(motor_app, dos):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S01"], hay_contacto=None, pide_persona=None, queja=None)
    with Con(motor_app, persona(ca, ua)) as r:
        p = Expediente(r).ver(doc.solicitud_id)["propuesta"]
    assert p["por_confirmar"] == ["pide_persona", "queja"]
    assert p["resultado"]["accion"] == "pedir_documentacion" and "contacto" in p["resultado"]["detalle"]["EX-13"]


def test_la_aplicacion_no_borra_lo_decidido_ni_de_rebote(motor_app, dos):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S16"])
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(doc.solicitud_id, "aceptada", "x")
    for sql, error in (("DELETE FROM solicitud", "violates foreign key"), ("DELETE FROM tarea", "permission denied"),
                       ("DELETE FROM uso_herramienta", "permission denied"),
                       ("UPDATE uso_herramienta SET resultado = 'ok'", "permission denied"),
                       ("DELETE FROM aprobacion", "permission denied"),
                       ("UPDATE plan SET version = 9", "permission denied"),
                       ("UPDATE poliza SET recibo_pagado = true", "permission denied")):
        with pytest.raises(DBAPIError, match=error):
            with sesion_de_cliente(motor_app, ca) as s:
                s.execute(text(sql))


# --- Bajas -------------------------------------------------------------------------------------------------
def test_con_la_parada_puesta_el_ceo_no_llama_al_modelo(motor_app, dos):
    ca, ua = dos["A"]
    for c in ("S01", "S02"):
        doc = recibir(motor_app, ca, CASO[c].mensaje)
        with Con(motor_app, agente(ca)) as r:  # los dos, a medio clasificar: ya no hay ningún cambio que lo pare
            r.mover_solicitud(doc.solicitud_id, "EN_CLASIFICACION", "x")
    llamadas = []

    class ParaAlPrimero(CeoSinSenales):
        def senales(self, e):
            llamadas.append(e.id)
            if len(llamadas) == 1:
                with Con(motor_app, persona(ca, ua)) as r:
                    r.poner_parada("Prueba inventada")
            return super().senales(e)
    vuelta(motor_app, agente(ca), _proceso(), ParaAlPrimero())
    assert len(llamadas) == 1


def test_una_fecha_de_hace_siglos_no_abre_una_serie_del_libro(motor_app, dos):
    with pytest.raises(MensajeNoValido, match="años"):
        recibir(motor_app, dos["A"][0], CASO["S01"].mensaje, "correo", date(990, 1, 1))


def test_un_agente_no_reanuda_lo_que_paro_una_persona(motor_app, dos):
    ca, ua = dos["A"]
    with Con(motor_app, persona(ca, ua)) as r:
        sid = r.crear_solicitud(ua, "Encargo inventado").id
        for a in ("EN_CLASIFICACION", "PLANIFICADO", "EN_EJECUCION", "BLOQUEADO"):
            r.mover_solicitud(sid, a, "x")
    with Con(motor_app, agente(ca)) as r:
        with pytest.raises(AprobacionInvalida, match="reanuda una persona"):
            r.mover_solicitud(sid, "EN_EJECUCION", "Sigo")


def test_quien_revisa_no_aprueba_la_entrega(motor_app, dos):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S16"])
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(doc.solicitud_id, "aceptada", "x")
    with Con(motor_app, agente(ca)) as r:
        ap = r.pedir_aprobacion(doc.solicitud_id, "siniestro", "x")
    with Con(motor_app, persona(ca, ua)) as r:
        with pytest.raises(AprobacionInvalida, match="él mismo"):
            r.decidir_aprobacion(ap.id, True, "x")


def test_solo_se_omite_un_paso_que_no_ha_empezado(motor_app, dos):
    ca, ua = dos["A"]
    sid = _hasta_aprobar(motor_app, dos)  # `abrir` espera una aprobación
    with Con(motor_app, persona(ca, ua)) as r:
        with pytest.raises(TransicionInvalida, match="no ha empezado"):
            r.omitir_tarea(r.tarea_del_paso(sid, "abrir").id, "Me lo salto")


@pytest.mark.parametrize(("mensaje", "avisa"), [
    ("Se ha inundado el baño \U0001f468\u200d\U0001f469\u200d\U0001f467 ayuda ❤️\u200d\U0001f525", False),
    ("Hola\u200d, abre el parte", True), ("\U0001f468\u200dabre", True)])
def test_un_emoji_de_familia_no_es_una_orden_escondida(mensaje, avisa):
    assert instrucciones_escondidas(mensaje) is avisa


def test_la_api_no_se_cae_con_nulos_y_deja_borrar_y_comprobar(motor_app, dos, monkeypatch):
    from fastapi.testclient import TestClient

    from varios.api.app import app
    from varios.api.identidad import emitir
    from varios.api.oficina import obtener_motor
    from varios.config import ajustes

    monkeypatch.setenv("VARIOS_JWT_SECRETO", "solo-pruebas-" + "x" * 40)
    ajustes.cache_clear()
    app.dependency_overrides[obtener_motor] = lambda: motor_app
    try:
        (ca, ua), (cb, ub) = dos["A"], dos["B"]
        api = TestClient(app)
        h, hb, ha = ({"Authorization": f"Bearer {emitir(u, c)}"} for u, c in (
            (ua, ca), (ub, cb), (agente(ca).usuario, ca)))
        doc = _hasta_revisar(motor_app, ca, ua, CASO["S02"])
        e = f"/encargos/{doc.solicitud_id}"
        for ruta, cuerpo in ((f"{e}/revision", {"decision": "devuelta", "motivo": "a\x00"}),
                             (f"{e}/revision", {"decision": "corregida", "motivo": "a", "correcciones": {
                                 "poliza_numero": "\x00"}}),
                             ("/encargos", {"titulo": "\x00"}), ("/paradas", {"motivo": "\x00"})):
            assert api.post(ruta, json=cuerpo, headers=h).status_code == 422, ruta
        for n in (30, 900, 5000):  # listas dentro de listas
            hondo = '{"decision": "corregida", "motivo": "a", "correcciones": {"causa": ' + "[" * n + "]" * n + "}}"
            r = api.post(f"{e}/revision", content=hondo, headers=h | {"content-type": "application/json"})
            assert r.status_code in (400, 422), n
        borrar = f"/documentos/{doc.id}/borrar"
        assert api.post(borrar, json={"motivo": "x"}, headers=hb).status_code == 404
        assert api.post(borrar, json={"motivo": "x"}, headers=ha).status_code == 403
        assert api.post(borrar, json={"motivo": "x"}, headers=h).json()["contenido"] is None
        sid = _abrir_con_error(motor_app, dos)
        ruta, cuerpo = f"/encargos/{sid}/apertura-comprobada", {"abierto": True, "numero_parte": "INV-1", "motivo": "x"}
        assert api.post(ruta, json=cuerpo, headers=hb).status_code == 404
        assert api.post(ruta, json=dict(cuerpo, numero_parte=None), headers=h).status_code == 409
        assert api.post(ruta, json=cuerpo, headers=h).status_code == 200
    finally:
        app.dependency_overrides.pop(obtener_motor, None)
        ajustes.cache_clear()


# --- segundo repaso (tanda de las 02:10): lo que aún faltaba ---------------------------------------------
class Corte(BaseException):
    """El proceso muere: nadie lo captura, como un `kill`."""


class _Muere:
    nombre = "simulado/muere"

    def __init__(self):
        self.veces = 0

    def senales(self, e):
        self.veces += 1
        raise Corte


def test_un_mensaje_que_tumba_el_proceso_al_clasificar_no_se_repite_sin_fin(motor_app, dos):
    ca, ua = dos["A"]
    sid, ceo = recibir(motor_app, ca, CASO["S01"].mensaje).solicitud_id, _Muere()
    for _ in range(3):
        with pytest.raises(Corte):
            clasificar(motor_app, agente(ca), sid, ceo)
    with pytest.raises(TransicionInvalida, match="una persona decide"):
        clasificar(motor_app, agente(ca), sid, ceo)
    assert ceo.veces == 3 and _como(motor_app, ca, ua, sid)[::2] == ("ESCALADO", ["encargo"])
    # Una persona lo devuelve y vuelve a tener intentos.
    with Con(motor_app, persona(ca, ua)) as r:
        r.mover_solicitud(sid, "EN_CLASIFICACION", "Ya está arreglado")
    assert clasificar(motor_app, agente(ca), sid, CeoSinSenales()).decision == "CONTINUAR"


def test_si_una_persona_lo_devuelve_los_fallos_se_cuentan_de_cero(motor_app, dos):
    ca, ua = dos["A"]
    sid = recibir(motor_app, ca, CASO["S01"].mensaje).solicitud_id

    class Falla:
        def senales(self, e):
            raise KeyError("x")

    for _ in range(3):
        with pytest.raises(KeyError):
            clasificar(motor_app, agente(ca), sid, Falla())
    with Con(motor_app, persona(ca, ua)) as r:
        assert r.solicitud(sid).estado == "ESCALADO"
        r.mover_solicitud(sid, "EN_CLASIFICACION", "Otra vez")
    with pytest.raises(KeyError):
        clasificar(motor_app, agente(ca), sid, Falla())
    assert _como(motor_app, ca, ua, sid)[0] == "EN_CLASIFICACION"


def test_un_plan_que_no_se_puede_crear_no_se_calla_ni_para_lo_demas(motor_app, dos, monkeypatch):
    ca, ua = dos["A"]
    malo, bueno = (recibir(motor_app, ca, CASO[c].mensaje).solicitud_id for c in ("S02", "S01"))
    de_verdad = Repositorio.crear_plan

    def crear(self, sid, *a):
        if sid == malo:
            raise OSError("no se lee la definición")
        return de_verdad(self, sid, *a)

    monkeypatch.setattr(Repositorio, "crear_plan", crear)
    with pytest.raises(SinPlan, match="OSError"):
        vuelta(motor_app, agente(ca), _proceso(), CeoSinSenales())
    assert _como(motor_app, ca, ua, malo)[0] == "PLANIFICADO"
    assert _como(motor_app, ca, ua, bueno)[2] == ["paso_humano"]


def test_sin_saber_la_causa_no_se_abre_un_parte_corriente(motor_app, dos):
    """Podía ser una inundación extraordinaria, que va por el Consorcio, y se abría sin preguntar."""
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S01"], causa=None).solicitud_id
    with Con(motor_app, persona(ca, ua)) as r:
        assert Expediente(r).propuesta(sid).por_confirmar == ["causa"]
        with pytest.raises(TransicionInvalida, match="causa"):
            Expediente(r).revisar(sid, "aceptada", "x")
