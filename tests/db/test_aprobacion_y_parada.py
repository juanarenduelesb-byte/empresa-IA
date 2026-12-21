"""P4 (S6b, D-056 propuesta): la capacidad que necesita aprobación pausa la tarea hasta que una persona del mismo
cliente la aprueba o la rechaza, ligada a los parámetros exactos, y se ejecuta una sola vez; el botón de parada detiene
todo lo de un cliente sin tocar al otro. PostgreSQL real; Atalaya (A) y el señuelo (B) son inventados."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from varios.db.puerta import Puerta, huella_parametros
from varios.db.repositorio import NoEncontrado, Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.procesos.reglas import AprobacionInvalida, Identidad, TransicionInvalida

from .test_api_oficina import api, gente, h  # noqa: F401 (fixtures)
from .test_puerta import DOC, PARTE, permisos  # noqa: F401 (fixture)

ABRIR = "aseguradora.abrir_parte"


def _id(persona, roles=("aprobador",), es_persona=True) -> Identidad:
    uid, cid = persona
    return Identidad(usuario=str(uid), tenant=str(cid), roles=frozenset(roles), persona=es_persona)


@pytest.fixture()
def quien(gente, permisos):  # noqa: F811
    """Identidades: la autora del encargo (sin rol), dos aprobadores, el agente que usa la puerta y el señuelo."""
    return {"autor": _id(gente["autor"], ()), "aprobador": _id(gente["aprobador"]),
            "aprobador2": _id(gente["aprobador2"]), "agente": _id(gente["agente"], es_persona=False),
            "b": _id(gente["b"])}


def _en(engine, identidad, fn):
    with sesion_de_cliente(engine, identidad.tenant) as s:
        return fn(Repositorio(s, identidad))


def _tarea(engine, quien, paso="abrir", autor="autor"):
    """Encargo de la autora con su plan; la tarea del paso, en marcha por el agente."""
    def crear(repo):
        sol = repo.crear_solicitud(uuid.UUID(repo.quien.usuario), "Siniestro inventado para P4")
        for a in ("EN_CLASIFICACION", "PLANIFICADO", "EN_EJECUCION"):
            repo.mover_solicitud(sol.id, a, a)
        _, tareas = repo.crear_plan(sol.id)
        t = next(x for x in tareas if x.titulo.startswith(f"{paso}:"))
        for anterior in tareas[:tareas.index(t)]:  # los pasos anteriores, hechos (la puerta lo exige)
            repo.mover_tarea(anterior.id, "running", "Empieza")
            repo.mover_tarea(anterior.id, "succeeded", "Hecho")
        return t.id
    tid = _en(engine, quien[autor], crear)
    _en(engine, quien["agente"], lambda r: r.mover_tarea(tid, "running", "Empieza el agente"))
    return tid


class Contador:
    def __init__(self):
        self.llamadas = []

    def __call__(self, p):
        self.llamadas.append(p)
        return {"numero_parte": f"SIM-{len(self.llamadas):04d}", "simulada": True}


def _usar(engine, identidad, tid, params, impl=None, cap=ABRIR):
    impls = {ABRIR: impl} if impl else None
    with sesion_de_cliente(engine, identidad.tenant) as s:
        u = Puerta(Repositorio(s, identidad), implementaciones=impls).usar(tid, cap, params)
        return u


def _ap_pendiente(engine, identidad, tid):
    with sesion_de_cliente(engine, identidad.tenant) as s:
        return s.execute(text("SELECT id, huella_parametros, capacidad, solicitada_por FROM aprobacion "
                              "WHERE tarea_id = :t AND decision = 'pendiente'"), {"t": tid}).one()


def _estado(engine, identidad, tid):
    return _en(engine, identidad, lambda r: r.tarea(tid).estado)


def _acciones(engine, identidad, tid):
    with sesion_de_cliente(engine, identidad.tenant) as s:
        return s.execute(text("SELECT accion, despues FROM evento_auditoria WHERE datos->>'tarea' = :t "
                              "OR objeto = :o ORDER BY id"), {"t": str(tid), "o": f"tarea:{tid}"}).all()


# --- aprobación que pausa y reanuda -------------------------------------------------------------


def test_pausa_reanuda_y_se_ejecuta_una_sola_vez(motor_app, quien):
    tid = _tarea(motor_app, quien)
    impl = Contador()
    uso = _usar(motor_app, quien["agente"], tid, PARTE, impl)
    assert uso.resultado == "pendiente" and impl.llamadas == []
    assert _estado(motor_app, quien["autor"], tid) == "needs_approval"
    ap = _ap_pendiente(motor_app, quien["autor"], tid)
    assert ap.capacidad == ABRIR and ap.huella_parametros == huella_parametros(PARTE)
    assert ap.solicitada_por == quien["agente"].usuario

    # En pausa la puerta no ejecuta, aunque se insista; y queda escrito.
    assert _usar(motor_app, quien["agente"], tid, PARTE, impl).resultado == "bloqueado"
    assert impl.llamadas == []

    _en(motor_app, quien["aprobador"], lambda r: r.decidir_aprobacion(ap.id, True, "Datos comprobados"))
    assert _estado(motor_app, quien["autor"], tid) == "running"

    primera = _usar(motor_app, quien["agente"], tid, PARTE, impl)
    assert primera.resultado == "ok" and primera.salida["numero_parte"] == "SIM-0001"
    segunda = _usar(motor_app, quien["agente"], tid, PARTE, impl)  # p. ej., al reintentar tras un corte
    assert segunda.resultado == "ok" and segunda.salida == primera.salida
    assert len(impl.llamadas) == 1, "con una aprobación se ejecuta una sola vez"

    # Hecha con la aprobación, la tarea ya se puede dar por terminada.
    _en(motor_app, quien["agente"], lambda r: r.mover_tarea(tid, "succeeded", "Parte abierto (simulado)"))
    acciones = _acciones(motor_app, quien["autor"], tid)
    for esperada in (("aprobacion_pedida", "pendiente"), ("tarea_mover", "needs_approval"),
                     ("aprobacion_decidida", "aprobada"), ("tarea_mover", "running"), ("herramienta", "ok"),
                     ("tarea_mover", "succeeded")):
        assert esperada in acciones, esperada
    with sesion_de_cliente(motor_app, quien["autor"].tenant) as s:
        usos = s.execute(text("SELECT resultado, aprobacion_id IS NOT NULL AS con_ap, salida FROM uso_herramienta "
                              "WHERE tarea_id = :t ORDER BY creado_en"), {"t": tid}).all()
        assert [u.resultado for u in usos] == ["pendiente", "bloqueado", "ok", "ok"]
        assert all(u.con_ap for u in usos if u.resultado != "bloqueado")
        assert s.execute(text("SELECT usada_en IS NOT NULL FROM aprobacion WHERE id = :a"), {"a": ap.id}).scalar()


def test_rechazar_cancela_la_tarea_y_nada_se_ejecuta(motor_app, quien):
    tid = _tarea(motor_app, quien)
    impl = Contador()
    _usar(motor_app, quien["agente"], tid, PARTE, impl)
    ap = _ap_pendiente(motor_app, quien["autor"], tid)
    _en(motor_app, quien["aprobador"], lambda r: r.decidir_aprobacion(ap.id, False, "La póliza no cubre esto"))
    assert _estado(motor_app, quien["autor"], tid) == "cancelled"
    assert _usar(motor_app, quien["agente"], tid, PARTE, impl).resultado == "bloqueado"
    assert impl.llamadas == []


def test_con_otros_parametros_la_aprobacion_no_vale(motor_app, quien):
    tid = _tarea(motor_app, quien)
    impl = Contador()
    _usar(motor_app, quien["agente"], tid, PARTE, impl)
    ap = _ap_pendiente(motor_app, quien["autor"], tid)
    _en(motor_app, quien["aprobador"], lambda r: r.decidir_aprobacion(ap.id, True, "Revisado"))
    otros = {**PARTE, "poliza_numero": "POL-INVENTADA-2"}
    uso = _usar(motor_app, quien["agente"], tid, otros, impl)
    assert uso.resultado == "pendiente" and impl.llamadas == []
    assert _estado(motor_app, quien["autor"], tid) == "needs_approval"
    nueva = _ap_pendiente(motor_app, quien["autor"], tid)
    assert nueva.id != ap.id and nueva.huella_parametros == huella_parametros(otros) != ap.huella_parametros


@pytest.mark.parametrize(("decide", "motivo"), [
    ("agente", "persona"),            # quien la pidió, que además no es persona
    ("autor_con_rol", "pedido"),      # la autora del encargo, aunque tenga rol de aprobación
    ("sin_rol", "rol"),               # una persona sin rol de aprobación
    ("agente_otro", "persona"),       # otro agente con rol
])
def test_solo_decide_una_persona_con_rol_que_no_la_pidio(motor_app, quien, decide, motivo):
    tid = _tarea(motor_app, quien)
    _usar(motor_app, quien["agente"], tid, PARTE, Contador())
    ap = _ap_pendiente(motor_app, quien["autor"], tid)
    a2 = quien["aprobador2"]
    ident = {"agente": quien["agente"],
             "autor_con_rol": Identidad(quien["autor"].usuario, quien["autor"].tenant, frozenset({"aprobador"}), True),
             "sin_rol": Identidad(a2.usuario, a2.tenant, frozenset(), True),
             "agente_otro": Identidad(a2.usuario, a2.tenant, frozenset({"aprobador"}), False)}[decide]
    mensaje = {"persona": "Solo una persona", "pedido": "pedido él mismo", "rol": "rol de aprobación"}[motivo]
    with pytest.raises(AprobacionInvalida, match=mensaje):
        _en(motor_app, ident, lambda r: r.decidir_aprobacion(ap.id, True, "Me lo apruebo"))
    assert _estado(motor_app, quien["autor"], tid) == "needs_approval"


def test_la_persona_que_usa_la_puerta_no_decide_lo_que_pidio(motor_app, quien):
    """Repaso P5: con un agente, la exclusión de quien la pidió quedaba tapada por «no es persona»."""
    tid = _tarea(motor_app, quien)
    assert _usar(motor_app, quien["aprobador"], tid, PARTE, Contador()).resultado == "pendiente"
    ap = _ap_pendiente(motor_app, quien["autor"], tid)
    with pytest.raises(AprobacionInvalida, match="pedido él mismo"):
        _en(motor_app, quien["aprobador"], lambda r: r.decidir_aprobacion(ap.id, True, "Yo mismo"))
    _en(motor_app, quien["aprobador2"], lambda r: r.decidir_aprobacion(ap.id, True, "Otra persona"))


def test_la_pausa_no_se_quita_a_mano_moviendo_la_tarea(motor_app, quien):
    tid = _tarea(motor_app, quien)
    _usar(motor_app, quien["agente"], tid, PARTE, Contador())
    for a in ("running", "succeeded", "cancelled"):
        with pytest.raises(TransicionInvalida, match="decide esa aprobación"):
            _en(motor_app, quien["aprobador"], lambda r, a=a: r.mover_tarea(tid, a, "Atajo"))
    assert _estado(motor_app, quien["autor"], tid) == "needs_approval"


def test_el_senuelo_no_ve_ni_decide_la_aprobacion_de_atalaya(motor_app, quien):
    tid = _tarea(motor_app, quien)
    _usar(motor_app, quien["agente"], tid, PARTE, Contador())
    ap = _ap_pendiente(motor_app, quien["autor"], tid)
    with pytest.raises(NoEncontrado):
        _en(motor_app, quien["b"], lambda r: r.decidir_aprobacion(ap.id, True, "Desde otro cliente"))
    with sesion_de_cliente(motor_app, quien["b"].tenant) as s:
        assert s.execute(text("SELECT count(*) FROM aprobacion WHERE tarea_id IS NOT NULL")).scalar() == 0
    assert _estado(motor_app, quien["autor"], tid) == "needs_approval"


def test_caducada_vuelve_como_pregunta_y_no_ejecuta(motor_app, motor_admin, quien):
    tid = _tarea(motor_app, quien)
    impl = Contador()
    _usar(motor_app, quien["agente"], tid, PARTE, impl)
    ap = _ap_pendiente(motor_app, quien["autor"], tid)
    with motor_admin.begin() as c:
        c.execute(text("UPDATE aprobacion SET caduca_en = :t WHERE id = :a"),
                  {"t": datetime.now(UTC) - timedelta(minutes=1), "a": ap.id})
    caducadas = _en(motor_app, quien["autor"], lambda r: [a.id for a in r.caducar_vencidas()])
    assert caducadas == [ap.id]
    with pytest.raises(AprobacionInvalida, match="caducó"):
        _en(motor_app, quien["aprobador"], lambda r: r.decidir_aprobacion(ap.id, True, "Tarde"))
    sol = _en(motor_app, quien["autor"], lambda r: r.solicitud(r.tarea(tid).solicitud_id).estado)
    assert sol == "ESCALADO" and _estado(motor_app, quien["autor"], tid) == "needs_approval"
    assert impl.llamadas == []


def test_la_base_liga_la_aprobacion_a_la_tarea_del_mismo_cliente(motor_app, quien):
    """Una aprobación de capacidad sin huella, o colgada de una tarea de otro cliente, no entra en la base."""
    tid_a = _tarea(motor_app, quien)
    sol_b = _en(motor_app, quien["b"], lambda r: r.crear_solicitud(uuid.UUID(r.quien.usuario), "Del señuelo").id)
    for huella, tarea in (("corta", tid_a), ("0" * 64, tid_a)):
        with pytest.raises(DBAPIError):
            with sesion_de_cliente(motor_app, quien["b"].tenant) as s:
                s.execute(text("INSERT INTO aprobacion (id, cliente_id, solicitud_id, objeto, version, "
                               "solicitada_por, tarea_id, capacidad, huella_parametros) "
                               "VALUES (:i, :c, :s, 'x', 1, 'x', :t, :cap, :h)"),
                          {"i": uuid.uuid4(), "c": quien["b"].tenant, "s": sol_b, "t": tarea, "cap": ABRIR,
                           "h": huella})


# --- botón de parada ----------------------------------------------------------------------------


def _nuevo_encargo_con_plan(engine, identidad):
    def crear(repo):
        sol = repo.crear_solicitud(uuid.UUID(repo.quien.usuario), "Otro siniestro inventado")
        for a in ("EN_CLASIFICACION", "PLANIFICADO", "EN_EJECUCION"):
            repo.mover_solicitud(sol.id, a, a)
        return repo.crear_plan(sol.id)
    return _en(engine, identidad, crear)


def test_la_parada_de_atalaya_no_toca_al_senuelo(motor_app, quien):
    tid_a = _tarea(motor_app, quien, "leer")
    parada = _en(motor_app, quien["aprobador"], lambda r: r.poner_parada("Revisión de seguridad (simulacro)"))
    # La puerta bloquea todo lo de Atalaya y lo deja escrito.
    uso = _usar(motor_app, quien["agente"], tid_a, {"documento_id": DOC}, cap="documento.leer")
    assert uso.resultado == "bloqueado" and "Parada puesta para todo el cliente" in uso.motivo
    with sesion_de_cliente(motor_app, quien["autor"].tenant) as s:
        assert s.execute(text("SELECT resultado FROM uso_herramienta WHERE id = :u"),
                         {"u": uso.uso_id}).scalar() == "bloqueado"
    # No se crean tareas nuevas en Atalaya.
    with pytest.raises(TransicionInvalida, match="Parada"):
        _nuevo_encargo_con_plan(motor_app, quien["autor"])
    sol_a = _en(motor_app, quien["autor"], lambda r: r.tarea(tid_a).solicitud_id)
    with pytest.raises(TransicionInvalida, match="Parada"):  # ni sueltas
        _en(motor_app, quien["autor"], lambda r: r.crear_tarea(sol_a, "Tarea suelta", "persona"))
    # El señuelo sigue: crea su plan y usa la puerta.
    _, tareas_b = _nuevo_encargo_con_plan(motor_app, quien["b"])
    tid_b = next(t.id for t in tareas_b if t.titulo.startswith("leer:"))
    _en(motor_app, quien["b"], lambda r: r.mover_tarea(tid_b, "running", "Empieza"))
    assert _usar(motor_app, quien["b"], tid_b, {"documento_id": DOC}, cap="documento.leer").resultado == "ok"
    # El señuelo no la ve ni la quita.
    assert _en(motor_app, quien["b"], lambda r: r.paradas()) == []
    with pytest.raises(NoEncontrado):
        _en(motor_app, quien["b"], lambda r: r.quitar_parada(parada.id, "Desde otro cliente"))
    # Quitada por una persona, Atalaya sigue.
    _en(motor_app, quien["aprobador2"], lambda r: r.quitar_parada(parada.id, "Revisada"))
    assert _usar(motor_app, quien["agente"], tid_a, {"documento_id": DOC}, cap="documento.leer").resultado == "ok"
    with sesion_de_cliente(motor_app, quien["autor"].tenant) as s:
        ev = s.execute(text("SELECT accion, actor FROM evento_auditoria WHERE objeto = :o ORDER BY id"),
                       {"o": f"parada:{parada.id}"}).all()
    assert [(e.accion, e.actor) for e in ev] == [("parada_puesta", quien["aprobador"].usuario),
                                                 ("parada_quitada", quien["aprobador2"].usuario)]


def test_la_parada_tambien_frena_lo_ya_aprobado(motor_app, quien):
    tid = _tarea(motor_app, quien)
    impl = Contador()
    _usar(motor_app, quien["agente"], tid, PARTE, impl)
    ap = _ap_pendiente(motor_app, quien["autor"], tid)
    _en(motor_app, quien["aprobador"], lambda r: r.decidir_aprobacion(ap.id, True, "Revisado"))
    _en(motor_app, quien["aprobador2"], lambda r: r.poner_parada("Parada de prueba", ABRIR))
    assert _usar(motor_app, quien["agente"], tid, PARTE, impl).resultado == "bloqueado"
    assert impl.llamadas == []


def test_la_parada_de_una_capacidad_deja_el_resto(motor_app, quien):
    _en(motor_app, quien["aprobador"], lambda r: r.poner_parada("Portal de la aseguradora en revisión", ABRIR))
    tid = _tarea(motor_app, quien, "leer")  # se crean tareas: no es una parada de todo el cliente
    assert _usar(motor_app, quien["agente"], tid, {"documento_id": DOC}, cap="documento.leer").resultado == "ok"
    tid_abrir = _tarea(motor_app, quien)
    uso = _usar(motor_app, quien["agente"], tid_abrir, PARTE, Contador())
    assert uso.resultado == "bloqueado" and "esta capacidad" in uso.motivo
    assert _estado(motor_app, quien["autor"], tid_abrir) == "running"  # ni siquiera pide aprobación


def test_un_agente_ni_pone_ni_quita_la_parada(motor_app, quien):
    sin_rol = Identidad(quien["aprobador2"].usuario, quien["aprobador2"].tenant, frozenset(), True)
    for ident in (quien["agente"], sin_rol):
        with pytest.raises(AprobacionInvalida):
            _en(motor_app, ident, lambda r: r.poner_parada("Quiero parar"))
    p = _en(motor_app, quien["aprobador"], lambda r: r.poner_parada("Parada de verdad"))
    # Ponerla otra vez devuelve la que hay.
    assert _en(motor_app, quien["aprobador2"], lambda r: r.poner_parada("Otra vez")).id == p.id
    for ident in (quien["agente"], sin_rol):
        with pytest.raises(AprobacionInvalida):
            _en(motor_app, ident, lambda r: r.quitar_parada(p.id, "Me molesta"))
    assert _en(motor_app, quien["autor"], lambda r: r.parada_activa()).id == p.id


def test_la_parada_no_se_borra_ni_se_reescribe(motor_app, quien):
    p = _en(motor_app, quien["aprobador"], lambda r: r.poner_parada("Queda en el historial"))
    for sql in ("DELETE FROM parada WHERE id = :p", "UPDATE parada SET motivo = 'otro' WHERE id = :p",
                "UPDATE parada SET puesta_por = 'nadie' WHERE id = :p"):
        with pytest.raises(DBAPIError, match="permission denied"):
            with sesion_de_cliente(motor_app, quien["autor"].tenant) as s:
                s.execute(text(sql), {"p": p.id})
    with pytest.raises(DBAPIError):  # quitarla sin motivo tampoco, ni saltándose el código
        with sesion_de_cliente(motor_app, quien["autor"].tenant) as s:
            s.execute(text("UPDATE parada SET quitada_en = now(), quitada_por = 'x', motivo_quitar = ' ' "
                           "WHERE id = :p"), {"p": p.id})


# --- API ------------------------------------------------------------------------------------------


def test_api_decide_la_aprobacion_de_capacidad_y_el_senuelo_no(api, motor_app, gente, quien):  # noqa: F811
    tid = _tarea(motor_app, quien)
    _usar(motor_app, quien["agente"], tid, PARTE, Contador())
    ap = _ap_pendiente(motor_app, quien["autor"], tid)
    lista = api.get(f"/encargos/{_en(motor_app, quien['autor'], lambda r: r.tarea(tid).solicitud_id)}/aprobaciones",
                    headers=h(gente["aprobador"])).json()
    assert [(a["tarea_id"], a["capacidad"]) for a in lista] == [(str(tid), ABRIR)]
    r = api.post(f"/aprobaciones/{ap.id}/decision", json={"decision": "aprobada", "motivo": "Sí"},
                 headers=h(gente["b"]))
    assert r.status_code == 404
    r = api.post(f"/aprobaciones/{ap.id}/decision", json={"decision": "aprobada", "motivo": "Sí"},
                 headers=h(gente["agente"]))
    assert r.status_code == 403
    r = api.post(f"/aprobaciones/{ap.id}/decision", json={"decision": "aprobada", "motivo": "Revisado"},
                 headers=h(gente["aprobador"]))
    assert r.status_code == 200, r.text
    assert r.json()["decision"] == "aprobada" and r.json()["huella_parametros"] == huella_parametros(PARTE)
    assert _estado(motor_app, quien["autor"], tid) == "running"


def test_api_parada_solo_de_personas_con_rol_y_de_su_cliente(api, gente):  # noqa: F811
    r = api.post("/paradas", json={"motivo": "Parar"}, headers=h(gente["agente"]))
    assert r.status_code == 403
    r = api.post("/paradas", json={"motivo": "Parar", "cliente_id": str(gente["b"][1])}, headers=h(gente["aprobador"]))
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["capacidad"] is None and p["puesta_por"] == str(gente["aprobador"][0])
    assert api.get("/paradas", headers=h(gente["b"])).json() == []  # el cliente lo pone la identidad, no el cuerpo
    assert [x["id"] for x in api.get("/paradas", headers=h(gente["autor"])).json()] == [p["id"]]
    r = api.post("/encargos", json={"titulo": "Nuevo con parada"}, headers=h(gente["autor"]))
    assert r.status_code == 201  # los encargos entran; lo que se para son las tareas y la puerta
    assert api.post(f"/paradas/{p['id']}/quitar", json={"motivo": "x"}, headers=h(gente["b"])).status_code == 404
    assert api.post(f"/paradas/{p['id']}/quitar", json={"motivo": "x"}, headers=h(gente["agente"])).status_code == 403
    r = api.post(f"/paradas/{p['id']}/quitar", json={"motivo": "Revisado"}, headers=h(gente["aprobador2"]))
    assert r.status_code == 200 and r.json()["quitada_por"] == str(gente["aprobador2"][0])


# --- repaso P5: lo que el revisor independiente encontró sin prueba -------------------------------


def _aprobada(engine, quien, tid):
    _usar(engine, quien["agente"], tid, PARTE, Contador())
    ap = _ap_pendiente(engine, quien["autor"], tid)
    _en(engine, quien["aprobador"], lambda r: r.decidir_aprobacion(ap.id, True, "Revisado"))
    return ap


def test_una_aprobacion_de_otra_version_del_encargo_no_vale(motor_app, quien):
    tid = _tarea(motor_app, quien)
    _aprobada(motor_app, quien, tid)

    def a_qa(r):
        sid = r.tarea(tid).solicitud_id
        r.mover_solicitud(sid, "EN_QA", "Revisión")
        return sid, r.pedir_aprobacion(sid, "entregable", "Pide la entrega").id
    sid, ap_enc = _en(motor_app, quien["autor"], a_qa)
    _en(motor_app, quien["aprobador"], lambda r: r.decidir_aprobacion(ap_enc, False, "Rehacer", "RETRABAJO"))
    impl = Contador()
    uso = _usar(motor_app, quien["agente"], tid, PARTE, impl)
    assert uso.resultado == "pendiente" and impl.llamadas == []  # versión nueva: se aprueba otra vez


def _carrera(monkeypatch, antes):
    """Ejecuta `antes` (otra transacción que confirma) justo antes de que la puerta tome el bloqueo."""
    orig = Repositorio.bloquear_tarea
    hecho = []

    def con_carrera(self, *a, **k):
        if not hecho:
            hecho.append(1)
            antes()
        return orig(self, *a, **k)
    monkeypatch.setattr(Repositorio, "bloquear_tarea", con_carrera)


def test_lo_que_cambia_otra_transaccion_antes_del_bloqueo_se_ve(motor_app, quien, monkeypatch):
    tid = _tarea(motor_app, quien)
    _aprobada(motor_app, quien, tid)

    def parar():
        _en(motor_app, quien["aprobador2"], lambda r: r.poner_parada("Parar ya"))
        _en(motor_app, quien["aprobador2"], lambda r: r.mover_tarea(tid, "blocked", "Parada"))
    _carrera(monkeypatch, parar)
    impl = Contador()
    assert _usar(motor_app, quien["agente"], tid, PARTE, impl).resultado == "bloqueado"
    assert impl.llamadas == []


def test_un_encargo_que_pasa_a_qa_a_la_vez_no_deja_la_tarea_en_pausa(motor_app, quien, monkeypatch):
    tid = _tarea(motor_app, quien)
    _carrera(monkeypatch, lambda: _en(motor_app, quien["aprobador"],
                                      lambda r: r.mover_solicitud(r.tarea(tid).solicitud_id, "EN_QA", "QA")))
    uso = _usar(motor_app, quien["agente"], tid, PARTE, Contador())
    assert uso.resultado == "bloqueado" and _estado(motor_app, quien["autor"], tid) == "running"


def test_dos_usos_a_la_vez_con_la_misma_aprobacion_ejecutan_una_vez(motor_app, quien):
    import threading
    import time

    tid = _tarea(motor_app, quien)
    _aprobada(motor_app, quien, tid)
    impl, barrera, resultados = Contador(), threading.Barrier(2), []

    def lento(p):
        time.sleep(0.3)  # el segundo llega mientras el primero ejecuta
        return impl(p)

    def uno():
        barrera.wait()
        resultados.append(_usar(motor_app, quien["agente"], tid, PARTE, lento).resultado)
    hilos = [threading.Thread(target=uno) for _ in range(2)]
    for h_ in hilos:
        h_.start()
    for h_ in hilos:
        h_.join()
    assert len(impl.llamadas) == 1 and sorted(resultados) == ["ok", "ok"]


def test_un_corte_gasta_la_aprobacion_y_no_se_repite_sin_una_persona(motor_app, quien):
    from varios.procesos.reintentos import ErrorClasificado

    tid = _tarea(motor_app, quien)
    _aprobada(motor_app, quien, tid)
    llamadas = []

    def corte(p):
        llamadas.append(p)  # el portal pudo abrir el parte y la respuesta perderse
        raise ErrorClasificado("transitorio", "Sin respuesta")
    assert _usar(motor_app, quien["agente"], tid, PARTE, corte).resultado == "error"
    uso = _usar(motor_app, quien["agente"], tid, PARTE, corte)
    assert uso.resultado == "bloqueado" and "una persona" in uso.motivo and len(llamadas) == 1


def test_una_aprobacion_se_marca_usada_una_sola_vez(motor_app, quien):
    tid = _tarea(motor_app, quien)
    ap = _aprobada(motor_app, quien, tid)

    def dos_veces(r):
        a = r.aprobacion(ap.id)
        r.marcar_usada(a)
        r.marcar_usada(a)
    with pytest.raises(AprobacionInvalida, match="ya se usó"):
        _en(motor_app, quien["agente"], dos_veces)


def test_aprobada_pero_sin_ejecutar_no_se_da_por_hecha(motor_app, quien):
    tid = _tarea(motor_app, quien)
    _aprobada(motor_app, quien, tid)
    with pytest.raises(TransicionInvalida, match="solo se da por hecha"):
        _en(motor_app, quien["agente"], lambda r: r.mover_tarea(tid, "succeeded", "Como si se hubiera hecho"))


def test_con_la_parada_un_agente_no_avanza_y_una_persona_si(motor_app, quien):
    tid = _tarea(motor_app, quien, "leer")
    _en(motor_app, quien["aprobador"], lambda r: r.poner_parada("Todo parado"))
    with pytest.raises(TransicionInvalida, match="Parada"):
        _en(motor_app, quien["agente"], lambda r: r.mover_tarea(tid, "succeeded", "Sigo"))
    with pytest.raises(TransicionInvalida, match="Parada"):
        _en(motor_app, quien["agente"], lambda r: r.mover_solicitud(r.tarea(tid).solicitud_id, "EN_QA", "Sigo"))
    _en(motor_app, quien["aprobador"], lambda r: r.mover_tarea(tid, "succeeded", "Lo cierro yo"))


def test_no_se_para_una_capacidad_que_no_existe(motor_app, quien):
    with pytest.raises(TransicionInvalida, match="catálogo"):
        _en(motor_app, quien["aprobador"], lambda r: r.poner_parada("Mal escrita", "Aseguradora.abrir_parte"))


def test_rechazar_una_capacidad_no_rechaza_el_encargo(motor_app, quien):
    tid = _tarea(motor_app, quien)
    _usar(motor_app, quien["agente"], tid, PARTE, Contador())
    ap = _ap_pendiente(motor_app, quien["autor"], tid)
    with pytest.raises(TransicionInvalida, match="cancela su tarea"):
        _en(motor_app, quien["aprobador"], lambda r: r.decidir_aprobacion(ap.id, False, "No", "RECHAZADO"))


def test_no_se_decide_una_aprobacion_de_otra_version(motor_app, motor_admin, quien):
    """Defensa en la base por si la versión cambia sin pasar por QA (hoy la aplicación no lo deja con una tarea en
    pausa): la aprobación es de la versión en que se pidió."""
    tid = _tarea(motor_app, quien)
    _usar(motor_app, quien["agente"], tid, PARTE, Contador())
    ap = _ap_pendiente(motor_app, quien["autor"], tid)
    with motor_admin.begin() as c:
        c.execute(text("UPDATE solicitud SET version = version + 1 WHERE id = (SELECT solicitud_id FROM tarea "
                       "WHERE id = :t)"), {"t": tid})
    with pytest.raises(AprobacionInvalida, match="otra versión"):
        _en(motor_app, quien["aprobador"], lambda r: r.decidir_aprobacion(ap.id, True, "Revisado"))


def test_no_se_pide_aprobacion_con_el_encargo_fuera_de_trabajo(motor_app, quien):
    """Defensa del repositorio aunque la puerta ya lo mire: con el encargo en QA no se pone una tarea en pausa."""
    tid = _tarea(motor_app, quien)
    _en(motor_app, quien["aprobador"], lambda r: r.mover_solicitud(r.tarea(tid).solicitud_id, "EN_QA", "QA"))
    with pytest.raises(TransicionInvalida, match="encargo en EN_QA"):
        _en(motor_app, quien["agente"], lambda r: r.pedir_aprobacion_capacidad(tid, ABRIR, "0" * 64, "Pide"))


def test_poner_la_parada_espera_a_que_acabe_lo_que_se_esta_ejecutando(motor_app, quien):
    """Cuando poner la parada vuelve, no hay nada del cliente ejecutándose (cerrojo compartido en la puerta)."""
    import threading
    import time

    tid = _tarea(motor_app, quien, "leer")
    empezo, fin = threading.Event(), {}

    def lento(p):
        empezo.set()
        time.sleep(0.5)
        return {"longitud": 0, "simulada": True}

    def usar():
        with sesion_de_cliente(motor_app, quien["agente"].tenant) as s:
            Puerta(Repositorio(s, quien["agente"]), implementaciones={"documento.leer": lento}).usar(
                tid, "documento.leer", {"documento_id": DOC})
        fin["uso"] = time.monotonic()

    hilo = threading.Thread(target=usar)
    hilo.start()
    assert empezo.wait(5)
    _en(motor_app, quien["aprobador"], lambda r: r.poner_parada("Parar a mitad"))
    fin["parada"] = time.monotonic()
    hilo.join()
    assert fin["parada"] >= fin["uso"] - 0.05, "la parada se puso con un uso todavía en marcha"



def test_un_corte_de_verdad_tras_lo_externo_no_repite_la_llamada(motor_app, quien):
    """Repaso del 20/12: el proceso cae después de que lo externo se hiciera y antes de guardar. La transacción de la
    puerta se deshace entera (también la marca de «usada»), pero el intento quedó confirmado aparte: no se repite."""
    tid = _tarea(motor_app, quien)
    ap = _aprobada(motor_app, quien, tid)
    llamadas = []

    def cae(p):
        llamadas.append(p)  # el parte se abrió en la aseguradora
        raise SystemExit("el proceso cae antes de guardar")  # no la captura la puerta: se deshace la transacción
    with pytest.raises(SystemExit):
        _usar(motor_app, quien["agente"], tid, PARTE, cae)
    with sesion_de_cliente(motor_app, quien["autor"].tenant) as s:
        assert s.execute(text("SELECT usada_en IS NULL FROM aprobacion WHERE id = :a"), {"a": ap.id}).scalar()
    otra = Contador()
    uso = _usar(motor_app, quien["agente"], tid, PARTE, otra)
    assert uso.resultado == "bloqueado" and "una persona" in uso.motivo
    assert len(llamadas) == 1 and otra.llamadas == []
    assert ("herramienta_intento", "en_curso") in _acciones(motor_app, quien["autor"], tid)


def test_el_intento_del_senuelo_no_bloquea_a_atalaya(motor_app, quien):
    """El intento se escribe con el cliente de la identidad: el señuelo no lo ve ni lo puede usar para frenar a A."""
    tid = _tarea(motor_app, quien)
    ap = _aprobada(motor_app, quien, tid)
    with sesion_de_cliente(motor_app, quien["b"].tenant) as s:
        Repositorio(s, quien["b"]).registrar("herramienta_intento", f"intento:{ap.id}", None, "en_curso", "Señuelo")
    impl = Contador()
    assert _usar(motor_app, quien["agente"], tid, PARTE, impl).resultado == "ok" and len(impl.llamadas) == 1
    with sesion_de_cliente(motor_app, quien["b"].tenant) as s:
        assert s.execute(text("SELECT count(*) FROM evento_auditoria WHERE accion = 'herramienta_intento' "
                              "AND datos->>'tarea' = :t"), {"t": str(tid)}).scalar() == 0
