"""P2 (S5b, D-056 propuesta): reintentos guardados en la tarea. PostgreSQL real y datos inventados."""

import importlib.util
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

from varios.db import modelos
from varios.db.repositorio import ACTOR_REINTENTOS, NoEncontrado, Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.procesos.motor import AprobacionInvalida, Identidad, TransicionInvalida
from varios.procesos.reintentos import NO_REINTENTABLES, ErrorClasificado

AHORA = datetime(2027, 1, 12, 10, 0, tzinfo=UTC)
RAIZ = Path(__file__).resolve().parents[2]


def _quien(cliente, usuario, persona=True):
    return Identidad(usuario=str(usuario), tenant=str(cliente), roles=frozenset({"aprobador"}), persona=persona)


def _tarea_en_marcha(engine, cliente, usuario, paso="leer", en_ejecucion=True):
    """Encargo con el plan de apertura y la tarea `paso` en marcha. Devuelve (encargo, tarea)."""
    with sesion_de_cliente(engine, cliente) as s:
        repo = Repositorio(s, _quien(cliente, usuario))
        sol = repo.crear_solicitud(usuario, "Siniestro inventado: rotura de cristal")
        for a in ("EN_CLASIFICACION", "PLANIFICADO") + (("EN_EJECUCION",) if en_ejecucion else ()):
            repo.mover_solicitud(sol.id, a, f"Paso a {a}")
        _, tareas = repo.crear_plan(sol.id)
        t = next(x for x in tareas if x.titulo.startswith(f"{paso}:"))
        repo.mover_tarea(t.id, "running", "Empieza")
        return sol.id, t.id


def _estado(engine, cliente, sid, tid):
    with sesion_de_cliente(engine, cliente) as s:
        return (s.execute(text("SELECT estado FROM solicitud WHERE id = :i"), {"i": sid}).scalar(),
                s.execute(text("SELECT estado, intentos, ultimo_error_tipo, proxima_ejecucion FROM tarea "
                               "WHERE id = :i"), {"i": tid}).one())


def test_un_transitorio_se_guarda_y_programa_el_siguiente_intento(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sid, tid = _tarea_en_marcha(motor_app, ca, ua)  # leer: max_intentos 3
    with sesion_de_cliente(motor_app, ca) as s:
        t = Repositorio(s, _quien(ca, ua, persona=False)).registrar_fallo(
            tid, ErrorClasificado("transitorio", "El buzón inventado no responde"), AHORA, random.Random(1))
        assert (t.estado, t.intentos, t.ultimo_error_tipo) == ("running", 1, "transitorio")
        assert AHORA <= t.proxima_ejecucion <= AHORA + timedelta(seconds=1)  # espera(1) va de 0 a 1 s
        assert t.ultimo_error == "El buzón inventado no responde"
    assert _estado(motor_app, ca, sid, tid)[0] == "EN_EJECUCION"


@pytest.mark.parametrize("tipo", sorted(NO_REINTENTABLES))
def test_lo_que_no_se_reintenta_para_a_la_primera_y_escala(motor_app, dos_clientes, tipo):
    ca, ua = dos_clientes["A"]
    sid, tid = _tarea_en_marcha(motor_app, ca, ua)
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua, persona=False)).registrar_fallo(tid, ErrorClasificado(tipo), AHORA)
    sol, (estado, intentos, tipo_guardado, proxima) = _estado(motor_app, ca, sid, tid)
    assert (sol, estado, intentos, tipo_guardado, proxima) == ("ESCALADO", "blocked", 1, tipo, None)


def test_agotar_los_intentos_acaba_en_una_persona(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sid, tid = _tarea_en_marcha(motor_app, ca, ua)
    agente = _quien(ca, ua, persona=False)
    for _ in range(2):
        with sesion_de_cliente(motor_app, ca) as s:
            assert Repositorio(s, agente).registrar_fallo(tid, ErrorClasificado("transitorio"), AHORA).estado == \
                "running"
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, agente).registrar_fallo(tid, ErrorClasificado("dependencia_externa"), AHORA)
    assert _estado(motor_app, ca, sid, tid)[0] == "ESCALADO"
    assert _estado(motor_app, ca, sid, tid)[1][:2] == ("blocked", 3)
    with sesion_de_cliente(motor_app, ca) as s:
        ev = s.execute(text("SELECT actor FROM evento_auditoria WHERE accion = 'mover' AND despues = 'ESCALADO' "
                            "AND objeto = :o"), {"o": f"solicitud:{sid}"}).scalar()
        fallos = s.execute(text("SELECT count(*) FROM evento_auditoria WHERE accion = 'tarea_fallo' AND objeto = :o"),
                           {"o": f"tarea:{tid}"}).scalar()
        assert ev == ACTOR_REINTENTOS and fallos == 3
    # Un agente no la desbloquea; una persona, sí (tras devolver el encargo a PLANIFICADO).
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, _quien(ca, ua))
        repo.mover_solicitud(sid, "PLANIFICADO", "Lo miro yo y sigo")
    with pytest.raises(AprobacionInvalida, match="persona"), sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, agente).mover_tarea(tid, "running", "Lo intento otra vez")
    with sesion_de_cliente(motor_app, ca) as s:
        assert Repositorio(s, _quien(ca, ua)).mover_tarea(tid, "running", "Revisado: reintentar").estado == "running"


def test_los_intentos_sobreviven_al_reinicio(base, dos_clientes):
    ca, ua = dos_clientes["A"]
    m1 = create_engine(base[1])
    sid, tid = _tarea_en_marcha(m1, ca, ua)
    with sesion_de_cliente(m1, ca) as s:
        Repositorio(s, _quien(ca, ua, persona=False)).registrar_fallo(tid, ErrorClasificado("transitorio"), AHORA)
    m1.dispose()
    m2 = create_engine(base[1])
    try:
        with sesion_de_cliente(m2, ca) as s:
            t = Repositorio(s, _quien(ca, ua, persona=False)).registrar_fallo(tid, ErrorClasificado("transitorio"),
                                                                              AHORA)
            assert t.intentos == 2 and t.estado == "running"  # cuenta desde lo guardado, no desde cero
    finally:
        m2.dispose()


def test_sin_escalar_si_el_encargo_no_puede_y_solo_falla_lo_que_esta_en_marcha(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sid, tid = _tarea_en_marcha(motor_app, ca, ua, en_ejecucion=False)  # PLANIFICADO no pasa a ESCALADO
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua)).registrar_fallo(tid, ErrorClasificado("seguridad"), AHORA)
    sol, (estado, *_resto) = _estado(motor_app, ca, sid, tid)
    assert (sol, estado) == ("PLANIFICADO", "blocked")
    with pytest.raises(TransicionInvalida, match="en marcha"), sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua)).registrar_fallo(tid, ErrorClasificado("transitorio"), AHORA)


def test_el_texto_del_error_se_corta_y_la_base_lo_exige(motor_app, motor_admin, dos_clientes):
    ca, ua = dos_clientes["A"]
    _, tid = _tarea_en_marcha(motor_app, ca, ua)
    with sesion_de_cliente(motor_app, ca) as s:
        t = Repositorio(s, _quien(ca, ua)).registrar_fallo(tid, ErrorClasificado("transitorio", "x" * 2000), AHORA)
        assert len(t.ultimo_error) == 500
    with pytest.raises(Exception, match="ultimo_error"), motor_admin.begin() as c:
        c.execute(text("UPDATE tarea SET ultimo_error_tipo = 'inventado' WHERE id = :i"), {"i": tid})


def test_otro_cliente_no_registra_fallos_ni_ve_los_errores(motor_app, dos_clientes):
    (ca, ua), (cb, ub) = dos_clientes["A"], dos_clientes["B"]
    _, tid = _tarea_en_marcha(motor_app, ca, ua)
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua)).registrar_fallo(tid, ErrorClasificado("transitorio", "Fallo de A"), AHORA)
    with sesion_de_cliente(motor_app, cb) as s:
        with pytest.raises(NoEncontrado):
            Repositorio(s, _quien(cb, ub)).registrar_fallo(tid, ErrorClasificado("transitorio"), AHORA)
        assert s.execute(text("SELECT count(*) FROM tarea WHERE ultimo_error IS NOT NULL")).scalar() == 0
        assert s.execute(text("SELECT count(*) FROM evento_auditoria WHERE accion = 'tarea_fallo'")).scalar() == 0


def test_la_migracion_y_el_modelo_tienen_los_mismos_tipos():
    ruta = RAIZ / "migrations" / "versions" / "0008_reintentos_guardados.py"
    spec = importlib.util.spec_from_file_location("m0008", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.TIPOS == modelos.TIPOS_ERROR


# --- Repaso del 19/12 (revisión independiente de P1 a P3) ---------------------------------------------------------


def test_desbloquear_da_intentos_nuevos_y_el_siguiente_fallo_queda_escrito(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sid, tid = _tarea_en_marcha(motor_app, ca, ua)
    agente = _quien(ca, ua, persona=False)
    for _ in range(3):
        with sesion_de_cliente(motor_app, ca) as s:
            Repositorio(s, agente).registrar_fallo(tid, ErrorClasificado("transitorio"), AHORA)
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, _quien(ca, ua))
        repo.mover_solicitud(sid, "PLANIFICADO", "Lo miro yo")
        repo.mover_tarea(tid, "running", "Reintentar")
    with sesion_de_cliente(motor_app, ca) as s:
        t = Repositorio(s, agente).registrar_fallo(tid, ErrorClasificado("transitorio"), AHORA)
        assert (t.estado, t.intentos) == ("running", 1)  # antes: CheckViolation y nada escrito


def test_un_fallo_no_escala_un_encargo_que_espera_aprobacion(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sid, tid = _tarea_en_marcha(motor_app, ca, ua)
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, _quien(ca, ua))
        repo.mover_solicitud(sid, "EN_QA", "A revisar")
        repo.pedir_aprobacion(sid, "entregable", "Pide OK")
    with pytest.raises(TransicionInvalida, match="no admite"), sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua, persona=False)).registrar_fallo(tid, ErrorClasificado("seguridad"), AHORA)
    assert _estado(motor_app, ca, sid, tid)[0] == "PENDIENTE_APROBACION"


def test_el_paso_decide_que_se_reintenta(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sid, tid = _tarea_en_marcha(motor_app, ca, ua)  # leer: reintentar_solo = ["transitorio"]
    with sesion_de_cliente(motor_app, ca) as s:
        t = Repositorio(s, _quien(ca, ua, persona=False)).registrar_fallo(
            tid, ErrorClasificado("dependencia_externa"), AHORA)
        assert (t.estado, t.intentos) == ("blocked", 1)


def test_la_base_rechaza_un_error_de_mas_de_500(motor_app, motor_admin, dos_clientes):
    ca, ua = dos_clientes["A"]
    _, tid = _tarea_en_marcha(motor_app, ca, ua)
    with pytest.raises(Exception, match="ultimo_error_largo"), motor_admin.begin() as c:
        c.execute(text("UPDATE tarea SET ultimo_error = :e WHERE id = :i"), {"e": "x" * 501, "i": tid})


# --- Repaso del 20/12 (03:25): los reintentos leían la definición vigente y no la del plan ---------------------------

def test_si_la_definicion_cambio_despues_del_plan_el_fallo_no_se_reintenta(motor_app, dos_clientes, monkeypatch):
    """`registrar_fallo` decidía qué se reintenta con la definición vigente (`reintentar_solo`), no con la del plan: un
    cambio posterior (aquí, que `leer` reintente también los de dependencia externa) cambiaba la regla de un plan ya
    creado. Como en la puerta, si la definición cambió no se reintenta: una persona decide."""
    import varios.db.repositorio as repositorio

    ca, ua = dos_clientes["A"]
    sid, tid = _tarea_en_marcha(motor_app, ca, ua)  # leer: reintentar_solo = ["transitorio"]
    original = repositorio.cargar_definicion

    def cambiada(nombre):
        d = original(nombre)
        return {**d, "tareas": [{**t, "reintentar_solo": ["transitorio", "dependencia_externa"]}
                                if t["id"] == "leer" else t for t in d["tareas"]]}

    monkeypatch.setattr(repositorio, "cargar_definicion", cambiada)
    with sesion_de_cliente(motor_app, ca) as s:
        t = Repositorio(s, _quien(ca, ua, persona=False)).registrar_fallo(
            tid, ErrorClasificado("dependencia_externa"), AHORA)
        assert (t.estado, t.intentos, t.proxima_ejecucion) == ("blocked", 1, None)
    with sesion_de_cliente(motor_app, ca) as s:
        motivo = s.execute(text("SELECT motivo FROM evento_auditoria WHERE accion = 'tarea_fallo' "
                                "AND objeto = :o"), {"o": f"tarea:{tid}"}).scalar()
    assert "definición del proceso cambió" in motivo
    assert _estado(motor_app, ca, sid, tid)[0] == "ESCALADO"


def test_si_la_definicion_del_plan_ya_no_carga_el_fallo_queda_escrito(motor_app, dos_clientes, monkeypatch):
    """Antes la excepción de `cargar_definicion` salía de `registrar_fallo` y el fallo no quedaba guardado (el mismo
    hueco que se arregló en la puerta). Ahora queda escrito y la tarea pasa a una persona. El señuelo no lo ve."""
    import varios.db.repositorio as repositorio
    from varios.procesos.definiciones import DefinicionNoValida

    (ca, ua), (cb, _) = dos_clientes["A"], dos_clientes["B"]
    sid, tid = _tarea_en_marcha(motor_app, ca, ua)

    def rota(nombre):
        raise DefinicionNoValida(f"{nombre}: inventada para la prueba")

    monkeypatch.setattr(repositorio, "cargar_definicion", rota)
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua, persona=False)).registrar_fallo(tid, ErrorClasificado("transitorio"), AHORA)
    sol, (estado, intentos, tipo, proxima) = _estado(motor_app, ca, sid, tid)
    assert (sol, estado, intentos, tipo, proxima) == ("ESCALADO", "blocked", 1, "transitorio", None)
    with sesion_de_cliente(motor_app, cb) as s:
        assert s.execute(text("SELECT count(*) FROM tarea WHERE id = :i"), {"i": tid}).scalar() == 0
        assert s.execute(text("SELECT count(*) FROM evento_auditoria WHERE objeto = :o"),
                         {"o": f"tarea:{tid}"}).scalar() == 0
