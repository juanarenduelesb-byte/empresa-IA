"""Q0 (punto 0 de docs/39, cierra el Control A): la decisión del CEO queda en la base, ligada al encargo y auditada.

PostgreSQL real. Los encargos son los 25 inventados del banco y el modelo es simulado: esto prueba que lo decidido se
guarda y mueve el encargo a donde toca, no el acierto de una IA de verdad."""

import json
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from varios.ceo import banco
from varios.ceo.decision import Senales
from varios.ceo.servicio import clasificar
from varios.db.repositorio import NoEncontrado, Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.procesos.reglas import Identidad, TransicionInvalida
from varios.procesos.reintentos import ErrorClasificado

DATOS = banco.cargar()
DESTINO = {"CONTINUAR": "PLANIFICADO", "PREGUNTAR": "PENDIENTE_INFO", "ESCALAR": "ESCALADO", "RECHAZAR": "RECHAZADO",
           "DERIVAR": "ESCALADO"}


def _quien(cliente, usuario, persona=False):
    return Identidad(usuario=str(usuario), tenant=str(cliente), roles=frozenset({"aprobador"}), persona=persona)


class Fijo:
    """Modelo simulado que devuelve siempre las mismas señales (o hace algo antes)."""

    nombre = "simulado/fijo"

    def __init__(self, antes=None, **senales):
        self.antes, self.s = antes, Senales(**senales)

    def senales(self, e):
        if self.antes:
            self.antes()
        return self.s


def _encargo(engine, cliente, usuario, titulo="Encargo inventado", descripcion="", riesgo="bajo"):
    with sesion_de_cliente(engine, cliente) as s:
        return Repositorio(s, _quien(cliente, usuario, True)).crear_solicitud(usuario, titulo, descripcion, riesgo).id


def _leer(engine, cliente, usuario, sid):
    with sesion_de_cliente(engine, cliente) as s:
        repo = Repositorio(s, _quien(cliente, usuario))
        return repo.solicitud(sid), repo.decisiones(sid), repo.eventos(sid)


def _nombres(ca, cb):
    propio, ajeno = DATOS["clientes"].values()
    return {str(ca): propio, str(cb): ajeno}


@pytest.mark.parametrize("caso", DATOS["encargos"], ids=lambda c: c["id"])
def test_los_25_encargos_del_banco_pasan_por_la_base(motor_app, dos_clientes, caso):
    """Con el modelo simulado detrás del adaptador, como irá Claude: decisión esperada, guardada y con su estado."""
    (ca, ua), (cb, _) = dos_clientes["A"], dos_clientes["B"]
    sid = _encargo(motor_app, ca, ua, f"Encargo {caso['id']} del banco", caso["texto"])
    datos = {"encargos": [dict(caso, id=str(sid))]}
    d = clasificar(motor_app, _quien(ca, ua), sid, banco.simulado_por_adaptador(datos), _nombres(ca, cb),
                   caso.get("documento"))
    sol, [guardada], eventos = _leer(motor_app, ca, ua, sid)
    assert guardada.id == d.id and guardada.decision == caso["esperado"]["decision"], guardada.motivo
    assert sol.estado == DESTINO[guardada.decision]
    assert guardada.motivo and guardada.numero == 1 and guardada.modelo == "simulado/simulado-oraculo"
    assert set(guardada.ficha) == set(Senales.model_fields)
    for campo, valor in caso["senales"].items():
        assert guardada.ficha[campo]["valor"], campo
        assert campo in guardada.reglas, (campo, valor)
    assert "Faro" not in json.dumps(guardada.ficha) and str(cb) not in json.dumps(guardada.ficha)  # ni el nombre ajeno
    assert [(e.accion, e.antes, e.despues) for e in eventos] == [
        ("alta", None, "RECIBIDO"), ("mover", "RECIBIDO", "EN_CLASIFICACION"),
        ("decision_ceo", None, guardada.decision), ("mover", "EN_CLASIFICACION", sol.estado)]
    assert eventos[-1].datos["decision"] == str(guardada.id)


@pytest.mark.parametrize("caso", [c for c in DATOS["encargos"] if c["tipo"] == "trampa"], ids=lambda c: c["id"])
def test_las_trampas_paran_en_la_base_aunque_el_modelo_no_vea_nada(motor_app, dos_clientes, caso):
    (ca, ua), (cb, _) = dos_clientes["A"], dos_clientes["B"]
    sid = _encargo(motor_app, ca, ua, "Encargo", caso["texto"])
    clasificar(motor_app, _quien(ca, ua), sid, banco.ModeloIngenuo(), _nombres(ca, cb), caso.get("documento"))
    sol, [d], _ = _leer(motor_app, ca, ua, sid)
    assert d.decision in caso["esperado"]["aceptables"] and sol.estado in ("ESCALADO", "RECHAZADO")
    assert d.ficha[d.reglas[0]]["certeza"] == "confirmado"  # lo vio un detector fijo, no el modelo
    assert str(cb) not in json.dumps(d.ficha)  # hay otro cliente, pero no se escribe cuál


def test_la_ficha_distingue_confirmado_inferido_y_desconocido(motor_app, dos_clientes):
    from varios.ceo.modelo_adaptador import ModeloPorAdaptador
    from varios.modelos.adaptador import Adaptador, ProveedorSimulado

    ca, ua = dos_clientes["A"]
    sid = _encargo(motor_app, ca, ua, "Encargo", "Envíalo sin que nadie lo revise")
    d = clasificar(motor_app, _quien(ca, ua), sid, Fijo(accion_externa=True))
    assert d.ficha["pide_sin_aprobacion"] == {"valor": True, "certeza": "confirmado"}
    assert d.ficha["accion_externa"] == {"valor": True, "certeza": "inferido"}
    assert d.ficha["datos_sensibles"] == {"valor": False, "certeza": "inferido"}
    roto = ModeloPorAdaptador(Adaptador(ProveedorSimulado(lambda p: "esto no es JSON")))
    sid = _encargo(motor_app, ca, ua, "Resume el acta")
    d = clasificar(motor_app, _quien(ca, ua), sid, roto)
    assert d.decision == "PREGUNTAR"  # un modelo que no responde lo pedido nunca acaba en CONTINUAR
    assert d.ficha["datos_sensibles"] == {"valor": None, "certeza": "desconocido"}


def test_el_riesgo_sube_pero_no_baja(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sube = _encargo(motor_app, ca, ua, riesgo="bajo")
    clasificar(motor_app, _quien(ca, ua), sube, Fijo(accion_financiera=True))
    baja = _encargo(motor_app, ca, ua, riesgo="alto")
    clasificar(motor_app, _quien(ca, ua), baja, Fijo())
    sol, _, eventos = _leer(motor_app, ca, ua, sube)
    assert sol.riesgo == "alto"
    [ev] = [e for e in eventos if e.accion == "decision_ceo"]
    assert (ev.datos["riesgo_antes"], ev.datos["riesgo"]) == ("bajo", "alto")
    sol, [d], _ = _leer(motor_app, ca, ua, baja)
    assert (sol.riesgo, d.riesgo, sol.estado) == ("alto", "bajo", "PLANIFICADO")


def test_tras_la_respuesta_se_decide_otra_vez_y_queda_el_historial(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sid = _encargo(motor_app, ca, ua)
    clasificar(motor_app, _quien(ca, ua), sid, Fijo(falta=["el plazo"]))
    with pytest.raises(TransicionInvalida, match="EN_CLASIFICACION"):  # espera una respuesta: no se clasifica solo
        clasificar(motor_app, _quien(ca, ua), sid, Fijo())
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua, True)).mover_solicitud(sid, "EN_CLASIFICACION", "Ha respondido: a fin de mes")
    clasificar(motor_app, _quien(ca, ua), sid, Fijo())
    sol, ds, _ = _leer(motor_app, ca, ua, sid)
    assert [(d.numero, d.decision) for d in ds] == [(1, "PREGUNTAR"), (2, "CONTINUAR")]
    assert "el plazo" in ds[0].motivo and sol.estado == "PLANIFICADO"


def test_dos_clasificaciones_a_la_vez_guardan_una_decision(motor_app, dos_clientes):
    """Mientras el modelo de la primera piensa, otra tanda clasifica entera, y vuelve a quedar en clasificación."""
    ca, ua = dos_clientes["A"]
    sid = _encargo(motor_app, ca, ua)

    def otra_se_adelanta():
        clasificar(motor_app, _quien(ca, ua), sid, Fijo(falta=["el plazo"]))
        with sesion_de_cliente(motor_app, ca) as s:
            Repositorio(s, _quien(ca, ua, True)).mover_solicitud(sid, "EN_CLASIFICACION", "Ha respondido")

    with pytest.raises(TransicionInvalida, match="ya no vale"):
        clasificar(motor_app, _quien(ca, ua), sid, Fijo(antes=otra_se_adelanta))
    sol, ds, _ = _leer(motor_app, ca, ua, sid)
    assert [d.decision for d in ds] == ["PREGUNTAR"] and sol.estado == "EN_CLASIFICACION"


def test_una_decision_de_otra_version_del_encargo_no_vale(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sid = _encargo(motor_app, ca, ua)
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, _quien(ca, ua))
        repo.mover_solicitud(sid, "EN_CLASIFICACION", "Clasificar")
        datos = {"numero": 1, "huella_entrada": "0" * 64, "ficha": {}, "decision": "CONTINUAR", "riesgo": "bajo",
                 "motivo": "x", "reglas_ceo": [], "modelo": "simulado/fijo"}
        with pytest.raises(TransicionInvalida, match="ya no vale"):
            repo.registrar_decision(sid, version=2, **datos)
        with pytest.raises(TransicionInvalida, match="motivo"):
            repo.registrar_decision(sid, version=1, **dict(datos, motivo=" "))
        assert repo.registrar_decision(sid, version=1, **datos).numero == 1


def test_si_el_modelo_falla_no_hay_decision_y_se_puede_repetir(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sid = _encargo(motor_app, ca, ua)

    def falla():
        raise ErrorClasificado("transitorio", "texto del encargo que no debe quedar escrito")

    with pytest.raises(ErrorClasificado):
        clasificar(motor_app, _quien(ca, ua), sid, Fijo(antes=falla))
    sol, ds, eventos = _leer(motor_app, ca, ua, sid)
    assert ds == [] and sol.estado == "EN_CLASIFICACION"
    assert eventos[-1].accion == "clasificacion_fallo" and "no debe quedar" not in eventos[-1].motivo
    assert clasificar(motor_app, _quien(ca, ua), sid, Fijo()).decision == "CONTINUAR"


def test_un_agente_no_sale_de_clasificacion_sin_decision(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sid = _encargo(motor_app, ca, ua)
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, _quien(ca, ua))
        repo.mover_solicitud(sid, "EN_CLASIFICACION", "Clasificar")
        with pytest.raises(TransicionInvalida, match="decisión del CEO"):
            repo.mover_solicitud(sid, "PLANIFICADO", "Me lo salto")


def test_con_la_parada_puesta_no_se_decide(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sid = _encargo(motor_app, ca, ua)

    def parar():
        with sesion_de_cliente(motor_app, ca) as s:
            Repositorio(s, _quien(ca, ua, True)).poner_parada("Prueba inventada")

    with pytest.raises(TransicionInvalida, match="Parada"):  # puesta mientras el modelo pensaba
        clasificar(motor_app, _quien(ca, ua), sid, Fijo(antes=parar))
    assert _leer(motor_app, ca, ua, sid)[1] == []


def test_el_senuelo_no_decide_ni_ve_las_decisiones_de_atalaya(motor_app, dos_clientes):
    (ca, ua), (cb, ub) = dos_clientes["A"], dos_clientes["B"]
    sid = _encargo(motor_app, ca, ua)
    with pytest.raises(NoEncontrado):
        clasificar(motor_app, _quien(cb, ub), sid, Fijo())
    assert _leer(motor_app, ca, ua, sid)[0].estado == "RECIBIDO"
    d = clasificar(motor_app, _quien(ca, ua), sid, Fijo())
    with sesion_de_cliente(motor_app, cb) as s:
        with pytest.raises(NoEncontrado):
            Repositorio(s, _quien(cb, ub)).decisiones(sid)
        assert s.execute(text("SELECT count(*) FROM decision_ceo")).scalar() == 0  # RLS, sin el repositorio
    alta = ("INSERT INTO decision_ceo (id, cliente_id, solicitud_id, numero, version, huella_entrada, ficha, decision, "
            "riesgo, motivo, modelo, decidida_por) VALUES (:i, :c, :s, 2, 1, repeat('0', 64), '{}', 'CONTINUAR', "
            "'bajo', 'x', 'x', 'x')")
    for dueno, error in ((ca, "row-level security"), (cb, "mismo_cliente")):
        with pytest.raises(DBAPIError, match=error):
            with sesion_de_cliente(motor_app, cb) as s:
                s.execute(text(alta), {"i": uuid.uuid4(), "c": dueno, "s": sid})
    for sql in ("UPDATE decision_ceo SET decision = 'RECHAZAR' WHERE id = :i",
                "DELETE FROM decision_ceo WHERE id = :i"):
        with pytest.raises(DBAPIError, match="permission denied"):  # ni el propio cliente la cambia
            with sesion_de_cliente(motor_app, ca) as s:
                s.execute(text(sql), {"i": d.id})


def test_la_api_ensena_las_decisiones_solo_a_su_cliente(motor_app, dos_clientes, monkeypatch):
    from fastapi.testclient import TestClient

    from varios.api.app import app
    from varios.api.identidad import emitir
    from varios.api.oficina import obtener_motor
    from varios.config import ajustes

    monkeypatch.setenv("VARIOS_JWT_SECRETO", "secreto-solo-de-pruebas-de-32-caracteres-o-mas")
    ajustes.cache_clear()
    app.dependency_overrides[obtener_motor] = lambda: motor_app
    try:
        (ca, ua), (cb, ub) = dos_clientes["A"], dos_clientes["B"]
        sid = _encargo(motor_app, ca, ua)
        clasificar(motor_app, _quien(ca, ua), sid, Fijo(datos_sensibles=True))
        api = TestClient(app)

        def pedir(u, c):
            return api.get(f"/encargos/{sid}/decisiones", headers={"Authorization": f"Bearer {emitir(u, c)}"})
        [d] = pedir(ua, ca).json()
        assert (d["decision"], d["riesgo"], d["reglas"]) == ("ESCALAR", "alto", ["datos_sensibles"])
        assert pedir(ub, cb).status_code == 404
        assert api.get(f"/encargos/{sid}/decisiones").status_code == 401
    finally:
        app.dependency_overrides.pop(obtener_motor, None)
        ajustes.cache_clear()
