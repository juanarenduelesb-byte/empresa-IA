"""Q4 (punto 6 de docs/39): reglas fijas, desvío de daños personales y revisión del tramitador. PostgreSQL real."""

import json
import threading
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from varios.db.repositorio import NoEncontrado, Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.modelos.adaptador import ProveedorSimulado
from varios.procesos.reglas import AprobacionInvalida, MensajeNoValido, TransicionInvalida
from varios.seguros.expediente import CRITICOS, Expediente
from varios.seguros.extraccion import HAY_INCOHERENCIAS

from .apoyo_siniestro import CASO, LISTA, agente, ejecutor, persona, planificar, preparar, recibir


@pytest.fixture()
def dos(motor_admin, dos_clientes):
    preparar(motor_admin, dos_clientes)
    return dos_clientes


@pytest.fixture()
def tramitador(motor_admin, dos):
    """Una persona de Atalaya sin rol de aprobación."""
    uid = uuid.uuid4()
    with motor_admin.begin() as c:
        c.execute(text("INSERT INTO usuario (id, cliente_id, email, nombre, roles) VALUES (:u, :c, 't@a.invalid', "
                       "'Tramitadora (inventada)', '[\"operador\"]')"), {"u": uid, "c": dos["A"][0]})
    return uid


def _hasta_revisar(engine, cliente, usuario, caso, **cambios):
    """El siniestro llega hasta la revisión. `cambios` es lo que el modelo simulado saca distinto de lo anotado."""
    doc = recibir(engine, cliente, caso.mensaje, caso.canal, caso.fecha_recepcion)
    planificar(engine, cliente, usuario, doc.solicitud_id)
    respuesta = json.dumps(caso.hechos.model_dump(mode="json") | cambios)
    ejecutor(engine, cliente, ProveedorSimulado(lambda p: respuesta)).todas()
    return doc


def _ver(engine, cliente, usuario, sid):
    with sesion_de_cliente(engine, cliente) as s:
        repo = Repositorio(s, persona(cliente, usuario))
        return (repo.solicitud(sid).estado, {t.titulo.split(":")[0]: t for t in repo.tareas(sid)},
                Expediente(repo).ver(sid), repo.eventos(sid), repo.documentos(sid)[0])


def _revisar(engine, cliente, quien, sid, decision="aceptada", motivo="Lo he comprobado", correcciones=None):
    with sesion_de_cliente(engine, cliente) as s:
        return Expediente(Repositorio(s, quien)).revisar(sid, decision, motivo, correcciones)


@pytest.mark.parametrize("caso", LISTA, ids=lambda c: c.id)
def test_las_reglas_proponen_lo_esperado_con_la_cartera_de_la_base(motor_app, dos, caso):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, caso)
    _, tareas, exp, eventos, doc = _ver(motor_app, ca, ua, doc.solicitud_id)
    r = exp["propuesta"]["resultado"]
    e = caso.esperado
    assert (r["excepciones"], r["accion"], r["tambien"], r["anotar_libro_siniestros"]) == (
        e.excepciones, e.accion, e.tambien, e.anotar_libro_siniestros)
    assert exp["propuesta"]["por_confirmar"] == [] and tareas["revisar"].estado == "queued"
    # D-024: con daños personales no queda el texto; sin ellos, sí.
    assert (doc.contenido is None) == caso.hechos.danos_personales
    assert ("documento_borrado" in [x.accion for x in eventos]) == caso.hechos.danos_personales


def test_los_datos_de_salud_no_quedan_en_ninguna_tabla(motor_app, motor_admin, dos):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S08"], incoherencias=["Dice cervicalgia y luego lumbalgia"])
    _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id)
    with motor_admin.connect() as c:
        tablas = c.execute(text("SELECT table_name FROM information_schema.columns WHERE table_schema = 'public' "
                                "AND column_name = 'cliente_id'")).scalars().all()
        for t in tablas:
            filas = c.execute(text(f"SELECT row_to_json(x)::text FROM {t} x WHERE cliente_id = :c"), {"c": ca})
            todo = " ".join(filas.scalars())
            for palabra in ("cervical", "urgencias", "lumbalgia"):
                assert palabra not in todo, (t, palabra)


def test_aceptar_un_caso_limpio_deja_lista_la_apertura(motor_app, dos, tramitador):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S01"])
    rev = _revisar(motor_app, ca, persona(ca, tramitador, "operador"), doc.solicitud_id)
    assert (rev.decision, rev.correcciones, rev.revisado_por) == ("aceptada", {}, tramitador)
    estado, tareas, _, eventos, _ = _ver(motor_app, ca, ua, doc.solicitud_id)
    assert estado == "EN_EJECUCION" and tareas["revisar"].estado == "succeeded"
    assert tareas["abrir"].estado == "queued" and not tareas["abrir"].omitida
    [ev] = [e for e in eventos if e.accion == "revision"]
    assert ev.actor == str(tramitador) and "FIC-HOG" not in json.dumps(ev.datos)


def test_corregir_guarda_lo_extraido_junto_a_lo_corregido_y_repasa_las_reglas(motor_app, dos):
    """El modelo leyó mal la póliza (existe otra igual en el mensaje) y la fecha: con lo corregido cambia la acción."""
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S01"], fecha_ocurrencia="2025-11-19", causa="robo")
    assert _ver(motor_app, ca, ua, doc.solicitud_id)[2]["propuesta"]["resultado"]["accion"] == "pasar_a_persona"
    rev = _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id, "corregida", "El año está mal",
                   {"fecha_ocurrencia": "2026-11-19", "causa": "agua", "ramo": "hogar"})
    assert rev.correcciones == {"fecha_ocurrencia": {"extraido": "2025-11-19", "corregido": "2026-11-19"},
                                "causa": {"extraido": "robo", "corregido": "agua"}}  # `ramo` ya estaba bien
    assert rev.resultado["accion"] == "preparar_parte" and rev.resultado["excepciones"] == []
    with sesion_de_cliente(motor_app, ca) as s:
        [x] = Repositorio(s, agente(ca)).extracciones(doc.solicitud_id)
    assert x.valores["causa"] == "robo"  # lo que dijo el modelo no se toca


def test_lo_que_no_dice_el_mensaje_hay_que_confirmarlo(motor_app, dos):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S01"], danos_personales=None, movimiento_dinero=None)
    assert _ver(motor_app, ca, ua, doc.solicitud_id)[2]["propuesta"]["por_confirmar"] == [
        "danos_personales", "movimiento_dinero"]
    with pytest.raises(TransicionInvalida, match="danos_personales, movimiento_dinero"):
        _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id)
    with pytest.raises(TransicionInvalida, match="movimiento_dinero"):
        _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id, "corregida", "x", {"danos_personales": False})
    rev = _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id, "corregida", "He llamado: nadie herido",
                   {"danos_personales": False, "movimiento_dinero": False})
    assert rev.correcciones["danos_personales"] == {"extraido": None, "corregido": False}
    assert rev.resultado["accion"] == "preparar_parte"


def test_si_la_persona_ve_danos_personales_se_borra_el_texto(motor_app, dos):
    """El modelo no los vio. Al corregirlo se borra el mensaje y ya no se abre parte."""
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S08"], danos_personales=False, incoherencias=["Fechas raras"])
    assert _ver(motor_app, ca, ua, doc.solicitud_id)[4].contenido is not None
    rev = _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id, "corregida", "Está herido",
                   {"danos_personales": True})
    _, tareas, _, _, d = _ver(motor_app, ca, ua, doc.solicitud_id)
    assert d.contenido is None and tareas["abrir"].omitida and rev.valores["incoherencias"] == [HAY_INCOHERENCIAS]


@pytest.mark.parametrize("caso", ["S08", "S16"])
def test_lo_que_no_es_para_abrir_no_pasa_por_la_aseguradora(motor_app, dos, caso):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO[caso])
    _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id)
    estado, tareas, _, _, _ = _ver(motor_app, ca, ua, doc.solicitud_id)
    assert tareas["abrir"].estado == "cancelled" and tareas["abrir"].omitida
    if CASO[caso].esperado.anotar_libro_siniestros:  # se anota aunque no se abra parte
        assert tareas["registrar"].estado == "queued" and estado == "EN_EJECUCION"
        with sesion_de_cliente(motor_app, ca) as s:
            repo = Repositorio(s, agente(ca))
            assert repo.tareas_que_tocan(ejecutor(motor_app, ca).reloj()) == [tareas["registrar"].id]
            assert repo.esperan_a_persona() == []
    else:
        assert tareas["registrar"].omitida and estado == "EN_QA"


def test_devolver_lo_deja_en_manos_de_una_persona_y_se_puede_retomar(motor_app, dos):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S01"])
    _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id, "devuelta", "No entiendo qué pasó: le llamo")
    estado, tareas, _, _, _ = _ver(motor_app, ca, ua, doc.solicitud_id)
    assert (estado, tareas["revisar"].estado, tareas["abrir"].estado) == ("ESCALADO", "blocked", "queued")
    with pytest.raises(TransicionInvalida):
        _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id)
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, persona(ca, ua))
        repo.mover_solicitud(doc.solicitud_id, "PLANIFICADO", "Ya he hablado con él")
        repo.mover_tarea(tareas["revisar"].id, "running", "La retomo")
    _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id)
    estado, tareas, exp, _, _ = _ver(motor_app, ca, ua, doc.solicitud_id)
    assert (estado, tareas["revisar"].estado, exp["revision"]["decision"]) == ("EN_EJECUCION", "succeeded", "aceptada")


@pytest.mark.parametrize(("decision", "motivo", "correcciones", "error"), [
    ("corregida", "x", {}, TransicionInvalida),
    ("corregida", "x", {"causa": "agua"}, TransicionInvalida),  # ya era «agua»: no corrige nada
    ("aceptada", "x", {"causa": "robo"}, TransicionInvalida),
    ("aceptada", " ", {}, TransicionInvalida),
    ("corregida", "x", {"causa": "magia"}, MensajeNoValido),
    ("corregida", "x", {"fecha_ocurrencia": "ayer"}, MensajeNoValido),
    ("corregida", "x", {"accion": "preparar_parte"}, MensajeNoValido),  # se corrigen hechos, no la conclusión
    ("corregida", "x", {"causa": object()}, MensajeNoValido),
])
def test_una_revision_mal_hecha_no_cambia_nada(motor_app, dos, decision, motivo, correcciones, error):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S01"])
    with pytest.raises(error):
        _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id, decision, motivo, correcciones)
    _, tareas, exp, _, _ = _ver(motor_app, ca, ua, doc.solicitud_id)
    assert exp["revision"] is None and tareas["revisar"].estado == "queued"


def test_un_agente_no_revisa_ni_omite(motor_app, dos):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S01"])
    for decision in ("aceptada", "devuelta"):
        with pytest.raises(AprobacionInvalida, match="persona revisa"):
            _revisar(motor_app, ca, agente(ca), doc.solicitud_id, decision)
    abrir = _ver(motor_app, ca, ua, doc.solicitud_id)[1]["abrir"]
    with sesion_de_cliente(motor_app, ca) as s:
        with pytest.raises(AprobacionInvalida, match="persona"):
            Repositorio(s, agente(ca)).omitir_tarea(abrir.id, "Me lo salto")


def test_quien_revisa_no_aprueba_la_apertura(motor_app, dos, tramitador):
    """Daría por bueno su propio trabajo. Aprueba otra persona, con rol."""
    from varios.db.puerta import Puerta

    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S01"])
    _revisar(motor_app, ca, persona(ca, tramitador), doc.solicitud_id)
    parte = {"poliza_numero": "FIC-HOG-001", "fecha_siniestro": "2026-11-19", "descripcion": "Agua"}
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, agente(ca))
        abrir = repo.tarea_del_paso(doc.solicitud_id, "abrir")
        repo.mover_tarea(abrir.id, "running", "x")
        assert Puerta(repo).usar(abrir.id, "aseguradora.abrir_parte", parte).resultado == "pendiente"
        [ap] = repo.aprobaciones(doc.solicitud_id)
    with sesion_de_cliente(motor_app, ca) as s:
        with pytest.raises(AprobacionInvalida, match="él mismo"):
            Repositorio(s, persona(ca, tramitador)).decidir_aprobacion(ap.id, True, "Lo revisé yo")
        assert Repositorio(s, persona(ca, ua)).decidir_aprobacion(ap.id, True, "Bien").decision == "aprobada"


def test_un_paso_omitido_deja_seguir_y_uno_cancelado_no(motor_app, dos):
    ca, ua = dos["A"]
    omitido, cancelado = (_hasta_revisar(motor_app, ca, ua, CASO[c]) for c in ("S08", "S01"))
    for d in (omitido, cancelado):
        _revisar(motor_app, ca, persona(ca, ua), d.solicitud_id)
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, persona(ca, ua))
        repo.mover_tarea(repo.tarea_del_paso(cancelado.solicitud_id, "abrir").id, "cancelled", "A mano")
        for d in (omitido, cancelado):
            repo.mover_tarea(repo.tarea_del_paso(d.solicitud_id, "registrar").id, "running", "x")
        repo.mover_tarea(repo.tarea_del_paso(omitido.solicitud_id, "registrar").id, "succeeded", "x")
        with pytest.raises(TransicionInvalida, match="anteriores"):
            repo.mover_tarea(repo.tarea_del_paso(cancelado.solicitud_id, "registrar").id, "succeeded", "x")


def test_no_se_revisa_antes_de_tiempo(motor_app, dos):
    ca, ua = dos["A"]
    doc = recibir(motor_app, ca, CASO["S01"].mensaje)
    with pytest.raises(NoEncontrado):  # sin plan
        _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id)
    planificar(motor_app, ca, ua, doc.solicitud_id)
    with pytest.raises(TransicionInvalida, match="no está esperando"):
        _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id)


def test_dos_tramitadores_a_la_vez_dejan_una_revision(motor_app, dos):
    ca, ua = dos["A"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S01"])
    barrera, salidas = threading.Barrier(2), []

    def uno():
        barrera.wait()
        try:
            salidas.append(_revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id).decision)
        except TransicionInvalida:
            salidas.append("tarde")
    hilos = [threading.Thread(target=uno) for _ in range(2)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(20)
    assert sorted(salidas) == ["aceptada", "tarde"]
    with sesion_de_cliente(motor_app, ca) as s:
        assert s.execute(text("SELECT count(*) FROM revision")).scalar() == 1


def test_el_senuelo_no_revisa_ni_ve_y_nadie_cambia_lo_decidido(motor_app, dos):
    (ca, ua), (cb, ub) = dos["A"], dos["B"]
    doc = _hasta_revisar(motor_app, ca, ua, CASO["S01"])
    with pytest.raises(NoEncontrado):
        _revisar(motor_app, cb, persona(cb, ub), doc.solicitud_id)
    _revisar(motor_app, ca, persona(ca, ua), doc.solicitud_id)
    with sesion_de_cliente(motor_app, cb) as s:
        with pytest.raises(NoEncontrado):
            Expediente(Repositorio(s, persona(cb, ub))).ver(doc.solicitud_id)
        for t in ("propuesta", "revision"):
            assert s.execute(text(f"SELECT count(*) FROM {t}")).scalar() == 0
    for t in ("propuesta", "revision"):
        for sql in (f"UPDATE {t} SET resultado = '{{}}'", f"DELETE FROM {t}"):
            with pytest.raises(DBAPIError, match="permission denied"):
                with sesion_de_cliente(motor_app, ca) as s:
                    s.execute(text(sql))
    alta = ("INSERT INTO propuesta (id, cliente_id, solicitud_id, extraccion_id, resultado) "
            "SELECT gen_random_uuid(), :c, :s, gen_random_uuid(), '{}'")
    for dueno, error in ((ca, "row-level security"), (cb, "mismo_cliente|extraccion")):
        with pytest.raises(DBAPIError, match=error):
            with sesion_de_cliente(motor_app, cb) as s:
                s.execute(text(alta), {"c": dueno, "s": doc.solicitud_id})


def test_la_api_de_la_revision(motor_app, dos, monkeypatch):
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
        doc = _hasta_revisar(motor_app, ca, ua, CASO["S01"])
        api, ruta = TestClient(app), f"/encargos/{doc.solicitud_id}"
        h, hb = ({"Authorization": f"Bearer {emitir(u, c)}"} for u, c in ((ua, ca), (ub, cb)))
        assert api.get(f"{ruta}/expediente", headers=h).json()["propuesta"]["resultado"]["accion"] == "preparar_parte"
        cuerpo = {"decision": "corregida", "motivo": "Era robo", "correcciones": {"causa": "robo"}}
        for r in (api.get(f"{ruta}/expediente", headers=hb), api.post(f"{ruta}/revision", json=cuerpo, headers=hb)):
            assert r.status_code == 404
        malo = dict(cuerpo, correcciones={"causa": "magia"})
        assert api.post(f"{ruta}/revision", json=malo, headers=h).status_code == 422
        r = api.post(f"{ruta}/revision", json=cuerpo, headers=h)
        assert r.status_code == 201 and r.json()["revision"]["correcciones"]["causa"]["corregido"] == "robo"
        assert api.post(f"{ruta}/revision", json=cuerpo, headers=h).status_code == 409
    finally:
        app.dependency_overrides.pop(obtener_motor, None)
        ajustes.cache_clear()


def test_los_criticos_son_campos_de_los_hechos():
    from varios.seguros.extraccion import CAMPOS

    assert set(CRITICOS) <= set(CAMPOS)
