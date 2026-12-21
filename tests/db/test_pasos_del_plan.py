"""Repaso del 20/12 (04:35): `mover_tarea` no miraba el paso del plan al que pertenece la tarea.

La puerta exige los pasos anteriores hechos y la aprobación del paso `abrir`, pero mover una tarea a mano no: un agente
podía dar por hecho `revisar` (tipo «humano»: «una persona del cliente revisa», apertura-siniestro.json), dar por hecho
`abrir` sin haber pasado por la puerta ni por ninguna aprobación, o empezar `registrar` con `leer` sin hacer. Ninguna
de las tres cosas toca nada externo (la apertura es simulada), pero el registro diría que se revisó, se aprobó y se
abrió en orden, y no sería verdad. Todo inventado; cada caso con el señuelo (cliente B) al lado.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from varios.db.repositorio import Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.procesos.motor import AprobacionInvalida, Identidad, TransicionInvalida


def _quien(cliente, usuario, persona=True):
    return Identidad(usuario=str(usuario), tenant=str(cliente), roles=frozenset({"aprobador"}), persona=persona)


def _plan(engine, cliente, usuario) -> tuple:
    """Encargo en ejecución con el plan de apertura. Devuelve (encargo, {paso: tarea})."""
    with sesion_de_cliente(engine, cliente) as s:
        repo = Repositorio(s, _quien(cliente, usuario))
        sol = repo.crear_solicitud(usuario, "Siniestro inventado: agua en la cocina")
        for a in ("EN_CLASIFICACION", "PLANIFICADO", "EN_EJECUCION"):
            repo.mover_solicitud(sol.id, a, f"Paso a {a}")
        _, tareas = repo.crear_plan(sol.id)
        return sol.id, {t.titulo.split(":", 1)[0]: t.id for t in tareas}


def _hacer(engine, cliente, usuario, tid, persona=False):
    with sesion_de_cliente(engine, cliente) as s:
        repo = Repositorio(s, _quien(cliente, usuario, persona))
        repo.mover_tarea(tid, "running", "Empieza")
        repo.mover_tarea(tid, "succeeded", "Hecho")


def _estado_tarea(engine, cliente, tid):
    with sesion_de_cliente(engine, cliente) as s:
        return s.execute(text("SELECT estado FROM tarea WHERE id = :i"), {"i": tid}).scalar()


def test_un_paso_no_se_da_por_hecho_con_los_anteriores_sin_hacer(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    _, t = _plan(motor_app, ca, ua)
    with sesion_de_cliente(motor_app, ca) as s:  # empezarlo fuera de orden sí (la puerta no le deja usar nada)
        Repositorio(s, _quien(ca, ua, persona=False)).mover_tarea(t["extraer"], "running", "Me adelanto")
    for persona in (False, True):
        with pytest.raises(TransicionInvalida, match="pasos anteriores"), sesion_de_cliente(motor_app, ca) as s:
            Repositorio(s, _quien(ca, ua, persona)).mover_tarea(t["extraer"], "succeeded", "Me salto el orden")
    assert _estado_tarea(motor_app, ca, t["extraer"]) == "running"
    # Con el anterior hecho, sí (control: lo que se prohíbe es el orden, no el paso).
    _hacer(motor_app, ca, ua, t["leer"])
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua, persona=False)).mover_tarea(t["extraer"], "succeeded", "Ahora sí")
    assert _estado_tarea(motor_app, ca, t["extraer"]) == "succeeded"


def test_un_agente_no_da_por_hecho_un_paso_de_persona(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    _, t = _plan(motor_app, ca, ua)
    for paso in ("leer", "extraer", "reglas"):
        _hacer(motor_app, ca, ua, t[paso])
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua, persona=False)).mover_tarea(t["revisar"], "running", "Lo preparo")
    with pytest.raises(AprobacionInvalida, match="persona"), sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua, persona=False)).mover_tarea(t["revisar"], "succeeded", "Revisado (no)")
    assert _estado_tarea(motor_app, ca, t["revisar"]) == "running"
    # Una persona del cliente, sí (control).
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua, persona=True)).mover_tarea(t["revisar"], "succeeded", "Revisado por mí")
    assert _estado_tarea(motor_app, ca, t["revisar"]) == "succeeded"


def test_abrir_no_se_da_por_hecho_sin_su_aprobacion(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    _, t = _plan(motor_app, ca, ua)
    for paso in ("leer", "extraer", "reglas"):
        _hacer(motor_app, ca, ua, t[paso])
    _hacer(motor_app, ca, ua, t["revisar"], persona=True)
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, _quien(ca, ua, persona=False)).mover_tarea(t["abrir"], "running", "Empieza")
    for persona in (False, True):  # ni un agente ni una persona: se abre por la puerta con su aprobación
        with pytest.raises(TransicionInvalida, match="aprobación"), sesion_de_cliente(motor_app, ca) as s:
            Repositorio(s, _quien(ca, ua, persona)).mover_tarea(t["abrir"], "succeeded", "Abierto (no)")
    assert _estado_tarea(motor_app, ca, t["abrir"]) == "running"


def test_abrir_no_se_da_por_hecho_con_la_aprobacion_caducada(motor_app, dos_clientes):
    """Con la aprobación caducada la tarea se queda en needs_approval y la aprobación ya no está pendiente: antes un
    aprobador podía pasarla a succeeded sin que se ejecutara nada."""
    from datetime import UTC, datetime, timedelta

    ca, ua = dos_clientes["A"]
    sid, t = _plan(motor_app, ca, ua)
    for paso in ("leer", "extraer", "reglas"):
        _hacer(motor_app, ca, ua, t[paso])
    _hacer(motor_app, ca, ua, t["revisar"], persona=True)
    agente = _quien(ca, ua, persona=False)
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, agente)
        repo.mover_tarea(t["abrir"], "running", "Empieza")
        repo.pedir_aprobacion_capacidad(t["abrir"], "aseguradora.abrir_parte", "0" * 64, "Pide abrir (simulado)")
    with sesion_de_cliente(motor_app, ca) as s:
        assert len(Repositorio(s, agente).caducar_vencidas(datetime.now(UTC) + timedelta(days=30))) == 1
    otra = Identidad(usuario="otra-persona", tenant=str(ca), roles=frozenset({"aprobador"}), persona=True)
    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, otra).mover_solicitud(sid, "PLANIFICADO", "Sigo tras la caducidad")
    with pytest.raises(TransicionInvalida, match="pide aprobación"), sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, otra).mover_tarea(t["abrir"], "succeeded", "Lo doy por abierto (no)")
    assert _estado_tarea(motor_app, ca, t["abrir"]) == "needs_approval"


def test_el_senuelo_no_mueve_los_pasos_de_otro(motor_app, dos_clientes):
    (ca, ua), (cb, ub) = dos_clientes["A"], dos_clientes["B"]
    _, t = _plan(motor_app, ca, ua)
    from varios.db.repositorio import NoEncontrado

    with pytest.raises(NoEncontrado), sesion_de_cliente(motor_app, cb) as s:
        Repositorio(s, _quien(cb, ub, persona=True)).mover_tarea(t["leer"], "running", "No es mío")
    assert _estado_tarea(motor_app, ca, t["leer"]) == "queued"


def test_abrir_no_se_da_por_hecho_si_la_llamada_aprobada_fallo(motor_app, motor_admin, dos_clientes):
    """La aprobación se marca «usada» antes de llamar, también si la llamada falla (P5). Eso no es haber abierto el
    parte: sin un uso con resultado «ok», `abrir` no se da por hecho."""
    import uuid

    from varios.db.puerta import Puerta
    from varios.procesos.reintentos import ErrorClasificado

    ca, ua = dos_clientes["A"]
    revisora = uuid.uuid4()
    with motor_admin.begin() as c:
        c.execute(text("SELECT set_config('varios.cliente_id', :c, true)"), {"c": str(ca)})
        c.execute(text("INSERT INTO permiso_capacidad (id, cliente_id, capacidad) VALUES (:i, :c, :p)"),
                  {"i": uuid.uuid4(), "c": ca, "p": "aseguradora.abrir_parte"})
        c.execute(text("INSERT INTO usuario (id, cliente_id, email, nombre, roles) "
                       "VALUES (:u, :c, 'revisora@a.invalid', 'Revisora A', '[\"aprobador\"]')"),
                  {"u": revisora, "c": ca})
    _, t = _plan(motor_app, ca, ua)
    for paso in ("leer", "extraer", "reglas"):
        _hacer(motor_app, ca, ua, t[paso])
    _hacer(motor_app, ca, ua, t["revisar"], persona=True)
    agente = _quien(ca, ua, persona=False)
    parte = {"poliza_numero": "POL-INVENTADA-9", "fecha_siniestro": "2027-01-10", "descripcion": "Agua en la cocina"}

    def falla(_p):
        raise ErrorClasificado("dependencia_externa", "La aseguradora simulada no responde")

    with sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, agente).mover_tarea(t["abrir"], "running", "Empieza")
    with sesion_de_cliente(motor_app, ca) as s:
        uso = Puerta(Repositorio(s, agente)).usar(t["abrir"], "aseguradora.abrir_parte", parte)
        assert uso.resultado == "pendiente"
    with sesion_de_cliente(motor_app, ca) as s:
        ap = s.execute(text("SELECT id FROM aprobacion WHERE tarea_id = :t"), {"t": t["abrir"]}).scalar()
        Repositorio(s, _quien(ca, revisora)).decidir_aprobacion(ap, True, "Revisado")
    with sesion_de_cliente(motor_app, ca) as s:
        uso = Puerta(Repositorio(s, agente), implementaciones={"aseguradora.abrir_parte": falla}).usar(
            t["abrir"], "aseguradora.abrir_parte", parte)
        assert uso.resultado == "error"
    with sesion_de_cliente(motor_app, ca) as s:
        assert s.execute(text("SELECT usada_en IS NOT NULL FROM aprobacion WHERE id = :i"), {"i": ap}).scalar()
    with pytest.raises(TransicionInvalida, match="pide aprobación"), sesion_de_cliente(motor_app, ca) as s:
        Repositorio(s, agente).mover_tarea(t["abrir"], "succeeded", "Como si se hubiera abierto")
    assert _estado_tarea(motor_app, ca, t["abrir"]) == "running"
