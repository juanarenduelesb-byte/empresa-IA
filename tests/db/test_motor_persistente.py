"""P1 (S5a, D-056 propuesta): motor persistente. Plan → tareas desde la definición, sin perder ni duplicar nada al
reiniciar, y las mismas reglas en memoria y en la base de datos. PostgreSQL real y datos inventados."""

import uuid

import pytest
from sqlalchemy import create_engine, text

from varios.db.repositorio import NoEncontrado, Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.procesos import reglas
from varios.procesos.definiciones import DefinicionNoValida, cargar_definicion
from varios.procesos.motor import Identidad, Motor, TransicionInvalida

from .test_api_oficina import api, gente, h  # noqa: F401  (fixtures de la API)

PASOS = ["leer", "extraer", "reglas", "revisar", "abrir", "registrar"]


def _quien(cliente, usuario, roles=("aprobador",)):
    return Identidad(usuario=str(usuario), tenant=str(cliente), roles=frozenset(roles))


def _encargo_planificado(engine, cliente, usuario) -> uuid.UUID:
    with sesion_de_cliente(engine, cliente) as s:
        repo = Repositorio(s, _quien(cliente, usuario))
        sol = repo.crear_solicitud(usuario, "Siniestro inventado: agua en la cocina")
        for a in ("EN_CLASIFICACION", "PLANIFICADO"):
            repo.mover_solicitud(sol.id, a, f"Paso a {a}")
        return sol.id


def test_el_plan_tiene_una_tarea_por_paso_con_su_dependencia(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    sid = _encargo_planificado(motor_app, ca, ua)
    with sesion_de_cliente(motor_app, ca) as s:
        plan, tareas = Repositorio(s, _quien(ca, ua)).crear_plan(sid)
        assert plan.contenido["definicion"] == "apertura-siniestro" and plan.contenido["pasos"] == PASOS
        assert [t.titulo.split(":")[0] for t in tareas] == PASOS
        assert all(t.estado == "queued" and t.plan_id == plan.id for t in tareas)
        assert tareas[0].depende_de == [] and tareas[3].depende_de == [str(tareas[2].id)]
        # max_intentos sale de la definición, no del valor por defecto de la tabla
        defn = {p["id"]: p for p in cargar_definicion("apertura-siniestro")["tareas"]}
        assert [t.max_intentos for t in tareas] == [defn[p]["max_intentos"] for p in PASOS]


def test_al_reiniciar_no_se_pierde_ni_se_duplica_ninguna_tarea(base, dos_clientes):
    ca, ua = dos_clientes["A"]
    motor1 = create_engine(base[1])
    sid = _encargo_planificado(motor1, ca, ua)
    # Un fallo a mitad de la transacción no deja un plan a medias: no se guarda nada.
    with pytest.raises(RuntimeError), sesion_de_cliente(motor1, ca) as s:
        Repositorio(s, _quien(ca, ua)).crear_plan(sid)
        raise RuntimeError("se cae el proceso")
    with sesion_de_cliente(motor1, ca) as s:
        assert s.execute(text("SELECT count(*) FROM tarea WHERE solicitud_id = :i"), {"i": sid}).scalar() == 0
        repo = Repositorio(s, _quien(ca, ua))
        plan, tareas = repo.crear_plan(sid)
        repo.mover_tarea(tareas[0].id, "running", "Empieza a leer")
        repo.mover_tarea(tareas[0].id, "succeeded", "Mensaje leído")
        repo.mover_tarea(tareas[1].id, "running", "Empieza a extraer")
        antes = {t.id: t.estado for t in tareas}
    motor1.dispose()  # el «reinicio»: ninguna conexión ni objeto en memoria sobrevive

    motor2 = create_engine(base[1])
    try:
        with sesion_de_cliente(motor2, ca) as s:
            plan2, tareas2 = Repositorio(s, _quien(ca, ua)).crear_plan(sid)  # lo que haría el proceso al volver
            assert plan2.id == plan.id
            assert {t.id: t.estado for t in tareas2} == antes  # nada perdido, nada vuelto a empezar
            assert antes[tareas[0].id] == "succeeded" and antes[tareas[1].id] == "running"
            cuenta = s.execute(text("SELECT count(*) FROM tarea WHERE solicitud_id = :i"), {"i": sid}).scalar()
            altas = s.execute(text("SELECT accion, count(*) FROM evento_auditoria WHERE accion IN "
                                   "('plan_alta', 'tarea_alta') AND datos->>'solicitud' = :i GROUP BY accion"),
                              {"i": str(sid)}).all()
            assert cuenta == len(PASOS) and dict(altas) == {"plan_alta": 1, "tarea_alta": len(PASOS)}
    finally:
        motor2.dispose()


def test_otro_cliente_no_crea_ni_ve_el_plan(motor_app, dos_clientes):
    (ca, ua), (cb, ub) = dos_clientes["A"], dos_clientes["B"]
    sid = _encargo_planificado(motor_app, ca, ua)
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua)).crear_plan(sid)
    with sesion_de_cliente(motor_app, cb) as s:
        with pytest.raises(NoEncontrado):
            Repositorio(s, _quien(cb, ub)).crear_plan(sid)
        assert s.execute(text("SELECT count(*) FROM plan")).scalar() == 0
        assert s.execute(text("SELECT count(*) FROM tarea")).scalar() == 0


def test_sin_plan_en_un_encargo_que_no_trabaja_y_solo_definiciones_conocidas(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, _quien(ca, ua))
        sol = repo.crear_solicitud(ua, "Recién llegado")
        with pytest.raises(TransicionInvalida, match="no admite tareas"):
            repo.crear_plan(sol.id)  # RECIBIDO: todavía no se ha clasificado ni planificado
    with pytest.raises(DefinicionNoValida):
        cargar_definicion("../definitions/encargo")  # el nombre no llega hasta un archivo cualquiera


def test_api_plan_idempotente_y_cerrado_a_otro_cliente(api, gente):  # noqa: F811
    r = api.post("/encargos", json={"titulo": "Siniestro inventado"}, headers=h(gente["autor"]))
    eid = r.json()["id"]
    for a in ("EN_CLASIFICACION", "PLANIFICADO"):
        r = api.post(f"/encargos/{eid}/estado", json={"a": a, "motivo": a}, headers=h(gente["autor"]))
        assert r.status_code == 200
    r1 = api.post(f"/encargos/{eid}/plan", headers=h(gente["autor"]))
    r2 = api.post(f"/encargos/{eid}/plan", headers=h(gente["aprobador"]))
    assert r1.status_code == 200 and r2.status_code == 200 and r1.json() == r2.json()
    assert [t["titulo"].split(":")[0] for t in r1.json()["tareas"]] == PASOS
    assert api.post(f"/encargos/{eid}/plan", headers=h(gente["b"])).status_code == 404
    assert len(api.get(f"/encargos/{eid}/tareas", headers=h(gente["autor"])).json()) == len(PASOS)
    # Una tarea suelta no puede ocupar la clave de un paso del plan.
    clave = r1.json()["tareas"][0]["clave_idempotencia"]
    r = api.post(f"/encargos/{eid}/tareas", json={"titulo": "x", "responsable": "y", "clave_idempotencia": clave},
                 headers=h(gente["autor"]))
    assert r.status_code == 409


def test_motor_y_base_de_datos_usan_las_mismas_reglas(monkeypatch, motor_app, dos_clientes):
    """Si se cambia una regla en reglas.py, cambia en los dos caminos: ninguno lleva su copia."""
    ca, ua = dos_clientes["A"]
    llamadas = []

    def espia(nombre):
        original = getattr(reglas, nombre)

        def envuelta(*a, **k):
            llamadas.append(nombre)
            return original(*a, **k)
        monkeypatch.setattr(reglas, nombre, envuelta)

    for nombre in ("exigir_motivo", "exigir_permitida", "comprobar_salida", "comprobar_aprobador"):
        espia(nombre)
    quien = _quien(ca, ua)
    m = Motor()
    e = m.alta(quien, "Encargo en memoria")
    m.mover(quien, e.id, "EN_CLASIFICACION", "clasificar")
    en_memoria = set(llamadas)
    llamadas.clear()
    _encargo_planificado(motor_app, ca, ua)
    en_base = set(llamadas)
    assert {"exigir_motivo", "exigir_permitida", "comprobar_salida"} <= en_memoria & en_base


def test_repetir_el_plan_con_la_definicion_cambiada_no_toca_el_plan(monkeypatch, motor_app, dos_clientes):
    """Repaso del 20/12 (02:15): al repetir `crear_plan` (por ejemplo, al reiniciar) con un paso nuevo en la definición,
    se añadía su tarea al plan antiguo. Ahora se niega, con la versión nueva o con la misma, y no crea nada."""
    import varios.db.repositorio as repositorio

    ca, ua = dos_clientes["A"]
    sid = _encargo_planificado(motor_app, ca, ua)
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua)).crear_plan(sid)
    original = repositorio.cargar_definicion
    extra = {"id": "extra", "criterio_aceptacion": "Paso inventado", "responsable_logico": "ceo-digital",
             "max_intentos": 1}
    for version in (None, "9.9.9-inventada"):  # misma versión con otro contenido, y versión nueva
        def cambiada(nombre, v=version):
            d = original(nombre)
            return {**d, "version": v or d["version"], "tareas": [*d["tareas"], extra],
                    "flujo": [*d.get("flujo", []), ["registrar", "extra"]]}

        monkeypatch.setattr(repositorio, "cargar_definicion", cambiada)
        with pytest.raises(TransicionInvalida, match="definición del proceso cambió"):
            with sesion_de_cliente(motor_app, ca) as s:
                Repositorio(s, _quien(ca, ua)).crear_plan(sid)
        with sesion_de_cliente(motor_app, ca) as s:
            # mismas seis tareas y ninguna más (se crean a la vez: `tareas()` no garantiza el orden)
            assert sorted(t.titulo.split(":")[0] for t in Repositorio(s, _quien(ca, ua)).tareas(sid)) == sorted(PASOS)
    monkeypatch.setattr(repositorio, "cargar_definicion", original)
    with sesion_de_cliente(motor_app, ca) as s:  # con la definición de siempre, sigue siendo idempotente
        _, tareas = Repositorio(s, _quien(ca, ua)).crear_plan(sid)
        assert [t.titulo.split(":")[0] for t in tareas] == PASOS
