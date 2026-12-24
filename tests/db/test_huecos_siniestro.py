"""Q9: los huecos que dejó dichos Q8 y no pedían una decisión. PostgreSQL real, todo inventado y modelo simulado."""

import threading
import uuid
from datetime import date

import pytest
from sqlalchemy import text

from varios.db.repositorio import NoEncontrado, huella_normal
from varios.procesos.reglas import MensajeNoValido, TransicionInvalida
from varios.seguros.expediente import Expediente

from .apoyo_siniestro import CASO, ejecutor, persona, planificar, recibir
from .test_repaso_siniestros import Con, _abrir_con_error, _como, _hasta_aprobar, _hasta_revisar, dos  # noqa: F401


def _a_retrabajo(engine, cliente, usuario, sid):
    """Lo que hace una persona cuando algo está mal antes de abrir: a QA y de vuelta."""
    with Con(engine, persona(cliente, usuario)) as r:
        if r.solicitud(sid).estado != "EN_QA":
            r.mover_solicitud(sid, "EN_QA", "Lo miro")
        r.mover_solicitud(sid, "RETRABAJO", "Hay un dato mal")


def _revisada(engine, dos, caso="S01", **cambios):  # noqa: F811
    """Revisada y aceptada por la tramitadora; el paso `abrir` aún no ha empezado."""
    ca, ua = dos["A"]
    sid = _hasta_revisar(engine, ca, ua, CASO[caso], **cambios).solicitud_id
    with Con(engine, persona(ca, dos["ta"], "operador")) as r:
        Expediente(r).revisar(sid, "aceptada", "Bien")
    return sid


# --- volver a revisar -------------------------------------------------------------------------------------
def test_en_retrabajo_se_vuelve_a_revisar_y_se_abre_con_lo_nuevo(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _revisada(motor_app, dos)
    _a_retrabajo(motor_app, ca, ua, sid)
    estado, tareas, espera = _como(motor_app, ca, ua, sid)
    assert (estado, tareas["revisar"], tareas["abrir"], espera) == ("RETRABAJO", "queued", "queued", ["paso_humano"])
    assert tareas["extraer"] == "succeeded"  # lo anterior a la revisión no se repite
    assert ejecutor(motor_app, ca).todas() == 0  # antes, el ejecutor intentaba abrirlo y se paraba
    with Con(motor_app, persona(ca, dos["ta"], "operador")) as r:
        rev = Expediente(r).revisar(sid, "corregida", "Era otro día", {"fecha_ocurrencia": "2026-11-18"})
        assert rev.version == 2
    ejecutor(motor_app, ca).todas()
    with Con(motor_app, persona(ca, ua)) as r:
        assert Expediente(r).parte(sid)["fecha_siniestro"] == "2026-11-18"
        [ap] = [a for a in r.aprobaciones(sid) if a.decision == "pendiente"]
        assert ap.version == 2
        r.decidir_aprobacion(ap.id, True, "Ahora sí")
    ejecutor(motor_app, ca).todas()
    with Con(motor_app, persona(ca, ua)) as r:
        a = Expediente(r).anotacion(sid)
        assert r.solicitud(sid).estado == "EN_QA" and a.numero_parte.startswith("SIM-")
        assert len(Expediente(r).libro()) == 1
        # En el libro queda lo que se anotó y, al lado, lo que vale ahora; y consta en la auditoría.
        assert a.fecha_ocurrencia == date(2026, 11, 19)
        assert Expediente(r).ver(sid)["libro"]["rectificacion"] == {"fecha_ocurrencia": ["2026-11-19", "2026-11-18"]}
        assert [e.accion for e in r.eventos(sid)].count("libro_rectificado") == 1


def test_un_plan_acabado_se_vuelve_a_revisar_y_ahora_si_se_abre(motor_app, dos):  # noqa: F811
    """Se omitió `abrir` porque no hacía falta; con lo corregido, sí la hace."""
    ca, ua = dos["A"]
    sid = _revisada(motor_app, dos, "S01", pide_persona=True)
    ejecutor(motor_app, ca).todas()
    _a_retrabajo(motor_app, ca, ua, sid)
    with Con(motor_app, persona(ca, ua)) as r:
        assert Expediente(r).ver(sid)["se_puede_revisar_otra_vez"] is True
        Expediente(r).revisar(sid, "corregida", "Ya no lo pide", {"pide_persona": False})
        assert not r.tarea_del_paso(sid, "abrir").omitida
    ejecutor(motor_app, ca).todas()
    assert _como(motor_app, ca, ua, sid)[2] == ["aprobacion"]


def test_la_segunda_revision_parte_de_la_primera(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S01"], queja=None).solicitud_id
    quien = persona(ca, dos["ta"], "operador")
    with Con(motor_app, quien) as r:
        Expediente(r).revisar(sid, "corregida", "No se queja", {"queja": False})
    _a_retrabajo(motor_app, ca, ua, sid)
    with Con(motor_app, quien) as r:
        with pytest.raises(TransicionInvalida, match="ninguna corrección"):
            Expediente(r).revisar(sid, "corregida", "Lo mismo", {"queja": False})
    with Con(motor_app, quien) as r:
        rev = Expediente(r).revisar(sid, "aceptada", "Estaba bien")  # no hay que confirmar lo ya confirmado
        assert rev.valores["queja"] is False and rev.correcciones == {"queja": {"extraido": None, "corregido": False}}


def test_un_tercero_visto_al_revisar_otra_vez_no_borra_el_libro(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _revisada(motor_app, dos)
    _a_retrabajo(motor_app, ca, ua, sid)
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(sid, "corregida", "Era el vecino", {"remitente": "tercero"})
    ejecutor(motor_app, ca).todas()
    with Con(motor_app, persona(ca, ua)) as r:
        [a] = Expediente(r).libro()
        assert Expediente(r).rectificacion(a) == {"corresponde": [True, False]}
        assert r.solicitud(sid).estado == "EN_QA"


def test_con_el_parte_abierto_o_sin_saberlo_no_se_revisa_otra_vez(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    abierto = _hasta_aprobar(motor_app, dos)
    with Con(motor_app, persona(ca, ua)) as r:
        r.decidir_aprobacion(r.aprobaciones(abierto)[0].id, True, "Bien")
    ejecutor(motor_app, ca).todas()
    _a_retrabajo(motor_app, ca, ua, abierto)
    with Con(motor_app, persona(ca, ua)) as r:
        assert Expediente(r).ver(abierto)["se_puede_revisar_otra_vez"] is False
        with pytest.raises(TransicionInvalida, match="no está esperando"):
            Expediente(r).revisar(abierto, "aceptada", "x")
    with Con(motor_app, persona(ca, ua)) as r:  # y se puede terminar: vale la revisión con la que se abrió
        r.mover_solicitud(abierto, "EN_EJECUCION", "x")
        assert r.mover_solicitud(abierto, "EN_QA", "x").estado == "EN_QA"


def test_si_no_se_sabe_si_se_abrio_primero_se_comprueba(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _abrir_con_error(motor_app, dos)
    with Con(motor_app, persona(ca, ua)) as r:
        for a in ("PLANIFICADO", "EN_EJECUCION", "EN_QA", "RETRABAJO"):
            r.mover_solicitud(sid, a, "x")
        assert r.tarea_del_paso(sid, "abrir").estado == "blocked"  # sigue ahí: hay que decir si se abrió
        with pytest.raises(TransicionInvalida):
            r.rehacer_desde(r.tarea_del_paso(sid, "revisar").id, "x")
    with Con(motor_app, persona(ca, ua)) as r:
        r.comprobar_intento(r.tarea_del_paso(sid, "abrir").id, False, "He llamado: no consta")
        assert Expediente(r).revisar(sid, "aceptada", "Otra vez").version == 2


def test_rehacer_es_solo_del_cliente_y_de_un_encargo_que_trabaja(motor_app, dos):  # noqa: F811
    (ca, ua), (cb, ub) = dos["A"], dos["B"]
    sid = _revisada(motor_app, dos, "S09")
    with Con(motor_app, persona(ca, ua)) as r:
        t = r.tarea_del_paso(sid, "revisar").id
        with pytest.raises(TransicionInvalida):  # en EN_QA
            r.rehacer_desde(t, "x")
    _a_retrabajo(motor_app, ca, ua, sid)
    with Con(motor_app, persona(cb, ub)) as r:
        with pytest.raises(NoEncontrado):
            r.rehacer_desde(t, "x")
        with pytest.raises(NoEncontrado):
            Expediente(r).revisar(sid, "aceptada", "x")


def test_lo_que_se_reabre_sin_abrir_vuelve_a_la_revision(motor_app, motor_admin, dos):  # noqa: F811
    ca, ua = dos["A"]
    otro = uuid.uuid4()  # quien aprueba la entrega no es quien la pide ni quien revisó
    with motor_admin.begin() as c:
        c.execute(text("INSERT INTO usuario (id, cliente_id, email, nombre, roles) VALUES (:u, :c, 'o@a.invalid', "
                       "'Otra (inventada)', '[\"aprobador\"]')"), {"u": otro, "c": ca})
    sid = _revisada(motor_app, dos)
    with Con(motor_app, persona(ca, ua)) as r:
        r.mover_solicitud(sid, "EN_QA", "x")
        ap = r.pedir_aprobacion(sid, "entrega", "x")
    with Con(motor_app, persona(ca, otro)) as r:
        r.decidir_aprobacion(ap.id, True, "Bien")
        for a in ("REABIERTO", "EN_CLASIFICACION", "PLANIFICADO"):
            r.mover_solicitud(sid, a, "x")
    assert _como(motor_app, ca, ua, sid)[1]["revisar"] == "queued"


# --- no se termina sin revisión ni libro --------------------------------------------------------------------
def test_una_persona_no_termina_un_siniestro_sin_revisarlo(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S01"]).solicitud_id
    with Con(motor_app, persona(ca, ua)) as r:
        with pytest.raises(TransicionInvalida, match="revisión del tramitador"):
            r.mover_solicitud(sid, "EN_QA", "Tengo prisa")
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).revisar(sid, "devuelta", "No lo entiendo")
        for a in ("PLANIFICADO", "EN_EJECUCION"):
            r.mover_solicitud(sid, a, "x")
        with pytest.raises(TransicionInvalida, match="revisión del tramitador"):  # devolverlo no es revisarlo
            r.mover_solicitud(sid, "EN_QA", "x")


def test_ni_con_una_revision_de_antes_de_rehacerlo(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _revisada(motor_app, dos)
    _a_retrabajo(motor_app, ca, ua, sid)
    with Con(motor_app, persona(ca, ua)) as r:
        r.mover_solicitud(sid, "EN_EJECUCION", "x")
        with pytest.raises(TransicionInvalida, match="revisión del tramitador"):
            r.mover_solicitud(sid, "EN_QA", "x")


def test_ni_sin_estar_en_el_libro(motor_app, motor_admin, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _revisada(motor_app, dos)
    with motor_admin.begin() as c:  # no puede pasar por la aplicación: lo quita el administrador
        c.execute(text("DELETE FROM libro_siniestro WHERE solicitud_id = :s"), {"s": sid})
    with Con(motor_app, persona(ca, ua)) as r:
        with pytest.raises(TransicionInvalida, match="libro"):
            r.mover_solicitud(sid, "EN_QA", "x")


# --- cuándo lo supo ----------------------------------------------------------------------------------------
def test_si_no_consta_cuando_lo_supo_se_pregunta_y_salta_ex_01(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S02"], fecha_conocimiento=None).solicitud_id
    with Con(motor_app, persona(ca, ua)) as r:
        p = Expediente(r).ver(sid)["propuesta"]
        assert p["por_confirmar"] == ["fecha_conocimiento"] and p["resultado"]["excepciones"] == ["EX-01"]
        with pytest.raises(TransicionInvalida, match="fecha_conocimiento"):
            Expediente(r).revisar(sid, "aceptada", "x")
    with Con(motor_app, persona(ca, ua)) as r:
        rev = Expediente(r).revisar(sid, "corregida", "Le he llamado", {"fecha_conocimiento": "2026-11-19"})
        assert rev.resultado["excepciones"] == []  # lo supo la víspera: no llega tarde


def test_si_la_persona_cambia_la_fecha_a_una_antigua_tambien_se_pregunta(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S01"], fecha_conocimiento=None).solicitud_id
    with Con(motor_app, persona(ca, ua)) as r:
        assert Expediente(r).propuesta(sid).por_confirmar == []  # ocurrió la víspera: no puede llegar tarde
        with pytest.raises(TransicionInvalida, match="fecha_conocimiento"):
            Expediente(r).revisar(sid, "corregida", "x", {"fecha_ocurrencia": "2026-10-01"})


def test_a_un_tercero_no_le_corre_ese_plazo(motor_app, dos):  # noqa: F811
    """LCS art. 16: comunica el tomador, el asegurado o el beneficiario."""
    ca, ua = dos["A"]
    sid = _hasta_revisar(motor_app, ca, ua, CASO["S09"], fecha_conocimiento=None,
                         fecha_ocurrencia="2026-10-01").solicitud_id
    with Con(motor_app, persona(ca, ua)) as r:
        p = Expediente(r).propuesta(sid)
    assert p.por_confirmar == [] and "EX-01" not in p.resultado["excepciones"]


# --- el mismo mensaje con un espacio de más ------------------------------------------------------------------
def test_el_mismo_mensaje_con_un_espacio_de_mas_avisa(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    m = CASO["S01"].mensaje
    uno = recibir(motor_app, ca, m)
    dos_ = recibir(motor_app, ca, m.replace(" ", "  ", 1).upper() + "\n", "whatsapp")
    assert uno.avisos == [] and dos_.avisos == ["posible_repetido"] and dos_.solicitud_id != uno.solicitud_id
    planificar(motor_app, ca, ua, dos_.solicitud_id)
    ejecutor(motor_app, ca).todas()  # no lo lee ningún modelo hasta que una persona lo mire
    assert _como(motor_app, ca, ua, dos_.solicitud_id)[::2] == ("ESCALADO", ["encargo", "tarea_parada"])
    with Con(motor_app, persona(ca, ua)) as r:
        assert [p.id for p in r.parecidos(r.documento(dos_.id))] == [uno.id]
        assert r.sesion.execute(text("SELECT count(*) FROM ejecucion_modelo")).scalar() == 0
        # Lo mira, no es el mismo y sigue.
        r.salir_de_cuarentena(dos_.id, "aceptado", "Son dos fugas")
        r.mover_solicitud(dos_.solicitud_id, "PLANIFICADO", "x")
        r.mover_tarea(r.tarea_del_paso(dos_.solicitud_id, "leer").id, "running", "x")
    ejecutor(motor_app, ca).todas()
    assert _como(motor_app, ca, ua, dos_.solicitud_id)[2] == ["paso_humano"]


def test_avisa_aunque_el_primero_ya_no_tenga_texto_y_no_entre_clientes(motor_app, dos):  # noqa: F811
    (ca, ua), (cb, _) = dos["A"], dos["B"]
    m = CASO["S01"].mensaje
    uno = recibir(motor_app, ca, m)
    with Con(motor_app, persona(ca, ua)) as r:
        r.borrar_contenido(uno.id, "Prueba")
    assert recibir(motor_app, cb, m + " ").avisos == []
    assert recibir(motor_app, ca, m + " ").avisos == ["posible_repetido"]
    assert recibir(motor_app, ca, CASO["S02"].mensaje).avisos == []


def test_dos_casi_iguales_a_la_vez(motor_app, dos):  # noqa: F811
    ca, _ = dos["A"]
    m, salida = CASO["S01"].mensaje, []
    hilos = [threading.Thread(target=lambda n=n: salida.append(recibir(motor_app, ca, m + " " * n).avisos))
             for n in range(4)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    assert sorted(salida) == [[]] + [["posible_repetido"]] * 3


def test_la_huella_normal():
    assert huella_normal("Se rompió  el\u00a0CRISTAL\u200b\n") == huella_normal("se rompió el cristal")
    assert huella_normal("Rompió 1 cristal") != huella_normal("Rompió 2 cristales")
    with pytest.raises(UnicodeEncodeError):
        huella_normal("\ud800")


def test_un_texto_que_no_es_valido_sigue_sin_entrar(motor_app, dos):  # noqa: F811
    with pytest.raises(MensajeNoValido):
        recibir(motor_app, dos["A"][0], "\ud800 roto")
