"""Q2 (S8, puntos a y g de docs/39): quién ejecuta las tareas. PostgreSQL real, pasos de prueba y datos inventados."""

import threading
import uuid
from collections import Counter
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from varios.db.ejecutor import Ejecutor, clave_fallo
from varios.db.repositorio import NoEncontrado, Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.procesos.reglas import Identidad, TransicionInvalida
from varios.procesos.reintentos import ErrorClasificado

PARTE = {"poliza_numero": "FIC-HOG-001", "fecha_siniestro": "2026-11-19", "descripcion": "Agua en la cocina"}


class Reloj:
    def __init__(self):
        self.ahora = datetime.now(UTC)

    def __call__(self):
        return self.ahora

    def pasa(self, segundos):
        self.ahora += timedelta(seconds=segundos)


def _persona(cliente, usuario):
    return Identidad(str(usuario), str(cliente), frozenset({"aprobador"}))


def _agente(cliente):
    return Identidad(str(uuid.uuid5(cliente, "agente")), str(cliente), persona=False)


@pytest.fixture()
def oficina(motor_admin, motor_app, dos_clientes):
    """Los dos clientes con sus permisos y un agente cada uno (los pone el administrador)."""
    with motor_admin.begin() as c:
        for cid, _ in dos_clientes.values():
            c.execute(text("INSERT INTO usuario (id, cliente_id, email, nombre, roles, es_persona) "
                           "VALUES (:u, :c, 'agente@x.invalid', 'Agente (inventado)', '[]', false)"),
                      {"u": uuid.uuid5(cid, "agente"), "c": cid})
            for cap in ("documento.leer", "modelo.extraer_hechos", "aseguradora.abrir_parte"):
                c.execute(text("INSERT INTO permiso_capacidad (id, cliente_id, capacidad) VALUES (:i, :c, :p)"),
                          {"i": uuid.uuid4(), "c": cid, "p": cap})
    return dos_clientes


def _encargo(engine, cliente, estado="PLANIFICADO"):
    ag = _agente(cliente)
    with sesion_de_cliente(engine, cliente) as s:
        repo = Repositorio(s, Identidad(ag.usuario, ag.tenant))  # persona=True solo para preparar el escenario
        sol = repo.crear_solicitud(uuid.UUID(ag.usuario), "Siniestro inventado")
        repo.mover_solicitud(sol.id, "EN_CLASIFICACION", "x")
        repo.mover_solicitud(sol.id, "PLANIFICADO", "x")
        repo.crear_plan(sol.id)
        return sol.id


def _estados(engine, cliente, usuario, sid):
    with sesion_de_cliente(engine, cliente) as s:
        repo = Repositorio(s, _persona(cliente, usuario))
        return repo.solicitud(sid).estado, {t.titulo.split(":")[0]: t for t in repo.tareas(sid)}


def _eventos(engine, cliente, usuario, sid, accion):
    with sesion_de_cliente(engine, cliente) as s:
        return [e for e in Repositorio(s, _persona(cliente, usuario)).eventos(sid) if e.accion == accion]


def _pasos(hechos, **cambios):
    def apuntar(t):
        hechos.append(t.paso["id"])
    pasos = {p: apuntar for p in ("leer", "extraer", "reglas", "registrar")}
    pasos["abrir"] = lambda t: (t.usar("aseguradora.abrir_parte", PARTE), apuntar(t))
    return pasos | cambios


def _ejecutor(engine, cliente, pasos, reloj=None, **kw):
    return Ejecutor(engine, _agente(cliente), pasos, reloj=reloj or Reloj(), **kw)


def _revisar(engine, cliente, usuario, sid):
    tid = _estados(engine, cliente, usuario, sid)[1]["revisar"].id
    with sesion_de_cliente(engine, cliente) as s:
        repo = Repositorio(s, _persona(cliente, usuario))
        repo.mover_tarea(tid, "running", "Lo miro")
        repo.mover_tarea(tid, "succeeded", "Correcto")


def _pendientes(engine, cliente, usuario):
    with sesion_de_cliente(engine, cliente) as s:
        return Repositorio(s, _persona(cliente, usuario)).esperan_a_persona()


def _decidir(engine, cliente, usuario, sid, aprobada=True):
    with sesion_de_cliente(engine, cliente) as s:
        repo = Repositorio(s, _persona(cliente, usuario))
        [ap] = [a for a in repo.aprobaciones(sid) if a.decision == "pendiente"]
        repo.decidir_aprobacion(ap.id, aprobada, "Lo he comprobado")


def test_un_plan_entero_en_orden_y_parando_en_las_personas(motor_app, oficina):
    ca, ua = oficina["A"]
    sid, hechos = _encargo(motor_app, ca), []
    ej = _ejecutor(motor_app, ca, _pasos(hechos))
    assert ej.todas() == 3 and hechos == ["leer", "extraer", "reglas"]  # se para en `revisar`, que es humano
    assert [(p["tipo"], p["encargo_id"]) for p in _pendientes(motor_app, ca, ua)] == [("paso_humano", sid)]
    _revisar(motor_app, ca, ua, sid)
    assert ej.todas() == 1  # pide la aprobación y queda en pausa
    estado, t = _estados(motor_app, ca, ua, sid)
    assert estado == "EN_EJECUCION" and t["abrir"].estado == "needs_approval" and t["abrir"].ejecucion_id is None
    assert [p["tipo"] for p in _pendientes(motor_app, ca, ua)] == ["aprobacion"]
    _decidir(motor_app, ca, ua, sid)
    assert ej.todas() == 2 and hechos == ["leer", "extraer", "reglas", "abrir", "registrar"]
    estado, t = _estados(motor_app, ca, ua, sid)
    assert estado == "EN_QA" and {x.estado for x in t.values()} == {"succeeded"}
    assert {x.intentos for x in t.values()} == {0} and _pendientes(motor_app, ca, ua) == []


def test_rechazar_la_aprobacion_para_el_plan_y_se_ve(motor_app, oficina):
    ca, ua = oficina["A"]
    sid, hechos = _encargo(motor_app, ca), []
    ej = _ejecutor(motor_app, ca, _pasos(hechos))
    ej.todas()
    _revisar(motor_app, ca, ua, sid)
    ej.todas()
    _decidir(motor_app, ca, ua, sid, aprobada=False)
    assert ej.todas() == 0 and "abrir" not in hechos
    assert [p["tipo"] for p in _pendientes(motor_app, ca, ua)] == ["plan_parado"]


def test_un_fallo_que_se_reintenta_espera_su_hora(motor_app, oficina):
    ca, ua = oficina["A"]
    sid, reloj, fallos = _encargo(motor_app, ca), Reloj(), [ErrorClasificado("transitorio", "Se cortó")]

    def leer(t):
        if fallos:
            raise fallos.pop()
    ej = _ejecutor(motor_app, ca, _pasos([], leer=leer), reloj)
    ej.una()
    t = _estados(motor_app, ca, ua, sid)[1]["leer"]
    assert (t.estado, t.intentos, t.ultimo_error_tipo) == ("running", 1, "transitorio")
    assert t.proxima_ejecucion >= reloj.ahora and t.ejecucion_id is None
    reloj.ahora = t.proxima_ejecucion - timedelta(milliseconds=1)
    assert ej.una() is None  # todavía no
    reloj.ahora = t.proxima_ejecucion
    ej.una()
    t = _estados(motor_app, ca, ua, sid)[1]["leer"]
    assert (t.estado, t.intentos) == ("succeeded", 1)


@pytest.mark.parametrize(("error", "intentos"), [
    (lambda: ErrorClasificado("permanente", "No tiene arreglo"), 1),
    (lambda: ErrorClasificado("transitorio", "Se corta siempre"), 3),
    (lambda: KeyError("dato-del-cliente"), 1),  # un error de programación no se reintenta ni enseña su texto
])
def test_cuando_se_para_avisa_a_una_persona(motor_app, oficina, error, intentos):
    ca, ua = oficina["A"]
    sid, reloj = _encargo(motor_app, ca), Reloj()

    def leer(t):
        raise error()
    ej = _ejecutor(motor_app, ca, _pasos([], leer=leer), reloj)
    for _ in range(6):
        ej.todas()
        reloj.pasa(3600)
    estado, t = _estados(motor_app, ca, ua, sid)
    assert estado == "ESCALADO" and (t["leer"].estado, t["leer"].intentos) == ("blocked", intentos)
    assert "dato-del-cliente" not in t["leer"].ultimo_error
    assert len(_eventos(motor_app, ca, ua, sid, "tarea_fallo")) == intentos
    assert Counter(p["tipo"] for p in _pendientes(motor_app, ca, ua)) == {"encargo": 1, "tarea_parada": 1}


def test_un_ejecutor_que_cae_cuenta_un_fallo_y_otro_sigue(motor_app, oficina):
    """El primero toma la tarea y muere. Nadie la toca hasta que pasa su hora; después cuenta una vez, aunque dos lo
    vean, y si el primero vuelve tarde ya no es suya."""
    ca, ua = oficina["A"]
    sid, reloj, hechos = _encargo(motor_app, ca), Reloj(), []
    caido = _ejecutor(motor_app, ca, _pasos(["no"]), reloj)
    tarea, ejecucion = caido._tomar()
    otro = _ejecutor(motor_app, ca, _pasos(hechos), reloj)
    assert otro.una() is None
    reloj.pasa(60 + 60)  # timeout_s del paso y el margen
    assert otro.una() is None  # cuenta el fallo y pone la hora del siguiente intento
    t = _estados(motor_app, ca, ua, sid)[1]["leer"]
    assert (t.estado, t.intentos, t.ejecucion_id) == ("running", 1, None)
    # El primero vuelve: ni trabaja ni cuenta otra vez.
    with sesion_de_cliente(motor_app, ca) as s:
        caido._trabajar(Repositorio(s, _agente(ca)), tarea, ejecucion)
    caido._apuntar(tarea, ejecucion, ErrorClasificado("transitorio", "tarde"))
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, _agente(ca))
        repo.registrar_fallo(tarea, ErrorClasificado("transitorio"), clave=clave_fallo(ejecucion))
    t = _estados(motor_app, ca, ua, sid)[1]["leer"]
    assert t.intentos == 1 and len(_eventos(motor_app, ca, ua, sid, "tarea_fallo")) == 1
    reloj.pasa(120)
    otro.todas()
    assert hechos == ["leer", "extraer", "reglas"]


def test_un_mensaje_que_tumba_el_proceso_no_se_repite_sin_fin(motor_app, oficina):
    ca, ua = oficina["A"]
    sid, reloj = _encargo(motor_app, ca), Reloj()
    ej = _ejecutor(motor_app, ca, _pasos([]), reloj)
    tomas = 0
    for _ in range(12):  # cada vez que la toma, el proceso muere antes de acabar
        tomas += ej._tomar() is not None
        reloj.pasa(300)
    estado, t = _estados(motor_app, ca, ua, sid)
    assert (tomas, t["leer"].estado, estado) == (3, "blocked", "ESCALADO")


def test_dos_ejecutores_a_la_vez_no_hacen_dos_veces_lo_mismo(motor_app, oficina):
    ca, ua = oficina["A"]
    encargos, hechos, errores = [_encargo(motor_app, ca) for _ in range(6)], [], []
    barrera = threading.Barrier(4)

    def paso(t):
        hechos.append((t.encargo.id, t.paso["id"]))

    def trabajar():
        try:
            ej = _ejecutor(motor_app, ca, {p: paso for p in ("leer", "extraer", "reglas")})
            barrera.wait()
            vacias = 0
            while vacias < 20:  # vacío puede ser que el otro lo tenga todo: se mira varias veces
                vacias = vacias + 1 if ej.una() is None else 0
        except Exception as e:  # noqa: BLE001 - se mira abajo
            errores.append(e)

    hilos = [threading.Thread(target=trabajar) for _ in range(4)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(60)
    assert errores == []
    assert Counter(hechos) == {(e, p): 1 for e in encargos for p in ("leer", "extraer", "reglas")}
    for e in encargos:
        assert [n for x, n in hechos if x == e] == ["leer", "extraer", "reglas"]
        assert _eventos(motor_app, ca, ua, e, "tarea_fallo") == []


def test_mientras_uno_trabaja_otro_no_espera_ni_repite(motor_app, oficina):
    ca, _ = oficina["A"]
    _encargo(motor_app, ca)
    reloj, vistos = Reloj(), []
    otro = _ejecutor(motor_app, ca, _pasos([]), reloj)

    def leer(t):
        reloj.pasa(10_000)  # va muy lento: su hora ha pasado, pero tiene el encargo bloqueado y sigue vivo
        vistos.append(otro.una())
    ej = _ejecutor(motor_app, ca, _pasos([], leer=leer), reloj)
    ej.una()
    assert vistos == [None]


def test_un_error_con_la_aprobacion_gastada_va_a_una_persona(motor_app, oficina):
    ca, ua = oficina["A"]
    sid, llamadas = _encargo(motor_app, ca), []

    def abrir(p):
        llamadas.append(p)
        raise ErrorClasificado("transitorio", "Se cortó: quizá se abrió")
    ej = _ejecutor(motor_app, ca, _pasos([]), implementaciones=lambda repo, t: {"aseguradora.abrir_parte": abrir})
    ej.todas()
    _revisar(motor_app, ca, ua, sid)
    ej.todas()
    _decidir(motor_app, ca, ua, sid)
    ej.todas()
    estado, t = _estados(motor_app, ca, ua, sid)
    assert len(llamadas) == 1 and estado == "ESCALADO" and t["abrir"].estado == "blocked"
    assert "comprueba qué pasó" in t["abrir"].ultimo_error


@pytest.mark.parametrize("capacidad", [None, "documento.leer"])
def test_con_la_parada_no_se_trabaja_ni_cuenta_como_fallo(motor_app, oficina, capacidad):
    ca, ua = oficina["A"]
    sid, hechos = _encargo(motor_app, ca), []
    ej = _ejecutor(motor_app, ca, _pasos(hechos))
    tomada = ej._tomar()  # tomada antes de la parada
    with sesion_de_cliente(motor_app, ca) as s:
        p = Repositorio(s, _persona(ca, ua)).poner_parada("Prueba inventada", capacidad)
    if capacidad is None:
        with sesion_de_cliente(motor_app, ca) as s:
            ej._trabajar(Repositorio(s, _agente(ca)), *tomada)
    else:  # la de una capacidad la ve la puerta
        ej.pasos["leer"] = lambda t: t.usar("documento.leer", {"documento_id": str(uuid.uuid4())})
        with sesion_de_cliente(motor_app, ca) as s:
            ej._trabajar(Repositorio(s, _agente(ca)), *tomada)
    assert ej.una() is None and hechos == []
    estado, t = _estados(motor_app, ca, ua, sid)
    leer = t["leer"]
    assert (estado, leer.estado, leer.intentos, leer.ejecucion_id) == ("EN_EJECUCION", "running", 0, None)
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _persona(ca, ua)).quitar_parada(p.id, "Ya está")
    assert ej.una() is not None


def test_una_persona_que_la_para_gana_al_ejecutor(motor_app, oficina):
    ca, ua = oficina["A"]
    sid, hechos = _encargo(motor_app, ca), []
    ej = _ejecutor(motor_app, ca, _pasos(hechos))
    tarea, ejecucion = ej._tomar()
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _persona(ca, ua)).mover_tarea(tarea, "blocked", "Espera")
    with sesion_de_cliente(motor_app, ca) as s:
        ej._trabajar(Repositorio(s, _agente(ca)), tarea, ejecucion)
    assert hechos == [] and _estados(motor_app, ca, ua, sid)[1]["leer"].estado == "blocked"


def test_un_fallo_tardio_no_cuenta_contra_el_intento_de_otro(motor_app, oficina):
    ca, ua = oficina["A"]
    sid = _encargo(motor_app, ca)
    lento, otro = (_ejecutor(motor_app, ca, _pasos([])) for _ in range(2))
    tarea, ejecucion = lento._tomar()
    with sesion_de_cliente(motor_app, ca) as s:  # una persona la para y la vuelve a poner en marcha
        repo = Repositorio(s, _persona(ca, ua))
        repo.mover_tarea(tarea, "blocked", "Espera")
        repo.mover_tarea(tarea, "running", "Sigue")
    _, nueva = otro._tomar()
    lento._apuntar(tarea, ejecucion, ErrorClasificado("permanente", "tarde"))
    t = _estados(motor_app, ca, ua, sid)[1]["leer"]
    assert (t.estado, t.intentos, t.ejecucion_id) == ("running", 0, nueva)


def test_un_agente_no_pasa_a_qa_con_pasos_sin_hacer(motor_app, oficina):
    ca, ua = oficina["A"]
    sid = _encargo(motor_app, ca)
    _ejecutor(motor_app, ca, _pasos([])).una()
    with sesion_de_cliente(motor_app, ca) as s:
        with pytest.raises(TransicionInvalida, match="sin terminar"):
            Repositorio(s, _agente(ca)).mover_solicitud(sid, "EN_QA", "Tengo prisa")


def test_el_ejecutor_no_es_una_persona(motor_app, oficina):
    with pytest.raises(ValueError, match="agente"):
        Ejecutor(motor_app, _persona(*oficina["A"]), {})


def test_el_ejecutor_del_senuelo_no_toca_lo_de_atalaya(motor_app, oficina):
    (ca, ua), (cb, ub) = oficina["A"], oficina["B"]
    sid, hechos = _encargo(motor_app, ca), []
    assert _ejecutor(motor_app, cb, _pasos(hechos)).todas() == 0 and hechos == []
    assert _pendientes(motor_app, cb, ub) == []
    tid = _estados(motor_app, ca, ua, sid)[1]["leer"].id
    with sesion_de_cliente(motor_app, cb) as s:
        with pytest.raises(NoEncontrado):
            Repositorio(s, _agente(cb)).reservar(tid)


def test_la_base_no_deja_un_intento_a_medias(motor_app, oficina):
    ca, _ = oficina["A"]
    _encargo(motor_app, ca)
    for sql in ("UPDATE tarea SET ejecucion_id = gen_random_uuid(), tomada_hasta = now()",  # sin empezar
                "UPDATE tarea SET estado = 'running', ejecucion_id = gen_random_uuid()"):  # sin hora
        with pytest.raises(DBAPIError, match="ck_tarea_ejecucion"):
            with sesion_de_cliente(motor_app, ca) as s:
                s.execute(text(sql))
