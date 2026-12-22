"""Q5 (punto 8 de docs/39): apertura SIMULADA con aprobación y una sola vez, y libro de siniestros (RD 287/2021)."""

import threading
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from varios.db.repositorio import NoEncontrado, Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.procesos.reglas import AprobacionInvalida, MensajeNoValido, TransicionInvalida
from varios.seguros.expediente import Expediente

from .apoyo_siniestro import CASO, agente, ejecutor, persona, planificar, preparar, recibir


@pytest.fixture()
def dos(motor_admin, dos_clientes):
    """Con un tramitador en cada cliente: `dos["ta"]` y `dos["tb"]`."""
    preparar(motor_admin, dos_clientes)
    extra = {}
    with motor_admin.begin() as c:
        for letra, clave in (("A", "ta"), ("B", "tb")):
            extra[clave] = uuid.uuid4()
            c.execute(text("INSERT INTO usuario (id, cliente_id, email, nombre, roles) VALUES (:u, :c, "
                           "'t@x.invalid', 'Tramitador (inventado)', '[\"operador\"]')"),
                      {"u": extra[clave], "c": dos_clientes[letra][0]})
    return dos_clientes | extra


def _revisado(engine, cliente, usuario, tramitador, caso, dia=None):
    doc = recibir(engine, cliente, caso.mensaje, caso.canal, dia or caso.fecha_recepcion)
    planificar(engine, cliente, usuario, doc.solicitud_id)
    ejecutor(engine, cliente).todas()
    with sesion_de_cliente(engine, cliente) as s:
        Expediente(Repositorio(s, persona(cliente, tramitador, "operador"))).revisar(
            doc.solicitud_id, "aceptada", "Comprobado")
    return doc.solicitud_id


def _con(engine, quien):
    """Una sesión con el expediente de `quien`."""
    class Abre:
        def __enter__(self):
            self.c = sesion_de_cliente(engine, quien.tenant)
            return Expediente(Repositorio(self.c.__enter__(), quien))

        def __exit__(self, *a):
            return self.c.__exit__(*a)
    return Abre()


def _aprobar(engine, cliente, usuario, sid, si=True):
    with _con(engine, persona(cliente, usuario)) as e:
        [ap] = [a for a in e.repo.aprobaciones(sid) if a.decision == "pendiente"]
        return e.repo.decidir_aprobacion(ap.id, si, "Lo he comprobado")


def test_se_abre_tras_la_aprobacion_una_vez_y_queda_en_el_libro(motor_app, dos):
    ca, ua = dos["A"]
    sid = _revisado(motor_app, ca, ua, dos["ta"], CASO["S01"])
    ej = ejecutor(motor_app, ca)
    ej.todas()
    with _con(motor_app, persona(ca, ua)) as e:
        [ap] = e.repo.aprobaciones(sid)
        v = e.ver(sid)
        # Quien aprueba ve lo que se va a mandar, y es exactamente lo que está aprobando.
        assert v["parte"]["huella"] == ap.huella_parametros and v["parte"]["parametros"] == {
            "poliza_numero": "FIC-HOG-001", "fecha_siniestro": "2026-11-19",
            "descripcion": "Siniestro de hogar. Causa declarada: agua."}
        assert v["libro"]["numero_parte"] is None  # anotado en cuanto se revisó, sin esperar al parte
        assert e.repo.sesion.execute(text("SELECT count(*) FROM uso_herramienta WHERE herramienta = "
                                          "'aseguradora.abrir_parte' AND resultado = 'ok'")).scalar() == 0
    _aprobar(motor_app, ca, ua, sid)
    ej.todas()
    ej.todas()
    with _con(motor_app, persona(ca, ua)) as e:
        libro = e.ver(sid)["libro"]
        assert e.repo.solicitud(sid).estado == "EN_QA"
        assert e.repo.sesion.execute(text("SELECT count(*) FROM uso_herramienta WHERE herramienta = "
                                          "'aseguradora.abrir_parte' AND resultado = 'ok'")).scalar() == 1
    assert libro["numero_parte"].startswith("SIM-") and (libro["serie"], libro["numero"]) == ("2026", 1)
    assert (libro["poliza_numero"], libro["fecha_ocurrencia"], libro["fecha_declaracion"], libro["fecha_liquidacion"],
            libro["reclamacion"]) == ("FIC-HOG-001", "2026-11-19", "2026-11-20", None, "ninguna")


def test_rechazada_no_se_abre_pero_sigue_en_el_libro(motor_app, dos):
    ca, ua = dos["A"]
    sid = _revisado(motor_app, ca, ua, dos["ta"], CASO["S01"])
    ej = ejecutor(motor_app, ca)
    ej.todas()
    _aprobar(motor_app, ca, ua, sid, si=False)
    assert ej.todas() == 0
    with _con(motor_app, persona(ca, ua)) as e:
        assert e.ver(sid)["libro"]["numero_parte"] is None
        assert [p["tipo"] for p in e.repo.esperan_a_persona()] == ["plan_parado"]


def test_sin_revision_no_se_abre(motor_app, dos):
    """Alguien da por hecho `revisar` a mano, sin revisar: no hay datos buenos que mandar."""
    ca, ua = dos["A"]
    c = CASO["S01"]
    doc = recibir(motor_app, ca, c.mensaje, c.canal, c.fecha_recepcion)
    planificar(motor_app, ca, ua, doc.solicitud_id)
    ejecutor(motor_app, ca).todas()
    with _con(motor_app, persona(ca, ua)) as e:
        t = e.repo.tarea_del_paso(doc.solicitud_id, "revisar")
        e.repo.mover_tarea(t.id, "running", "x")
        e.repo.mover_tarea(t.id, "succeeded", "Me la salto")
    ejecutor(motor_app, ca).todas()
    with _con(motor_app, persona(ca, ua)) as e:
        assert e.repo.aprobaciones(doc.solicitud_id) == [] and e.repo.solicitud(doc.solicitud_id).estado == "ESCALADO"
        assert "revisión" in e.repo.tarea_del_paso(doc.solicitud_id, "abrir").ultimo_error


def test_el_parte_solo_sale_de_una_revision_que_vale(motor_app, dos):
    """Ni con una devuelta, ni de una versión anterior del encargo, ni si la acción revisada no es abrir."""
    from varios.procesos.reintentos import ErrorClasificado

    ca, ua = dos["A"]
    buena, otra = (_revisado(motor_app, ca, ua, dos["ta"], CASO[c]) for c in ("S01", "S08"))
    devuelta = recibir(motor_app, ca, CASO["S02"].mensaje)
    planificar(motor_app, ca, ua, devuelta.solicitud_id)
    ejecutor(motor_app, ca).una()
    ejecutor(motor_app, ca).todas()
    with _con(motor_app, persona(ca, ua)) as e:
        e.revisar(devuelta.solicitud_id, "devuelta", "No se entiende")
        assert e.parte(buena)["poliza_numero"] == "FIC-HOG-001"
        e.repo.solicitud(buena).version = 2
        e.repo.sesion.flush()
        for sid, motivo in ((buena, "versión"), (devuelta.solicitud_id, "versión"), (otra, "pasar_a_persona")):
            with pytest.raises(ErrorClasificado, match=motivo):
                e.parte(sid)
            assert e.ver(sid)["parte"] is None


def test_lo_que_no_se_abre_se_anota_sin_numero_de_parte(motor_app, dos):
    ca, ua = dos["A"]
    ids = {c: _revisado(motor_app, ca, ua, dos["ta"], CASO[c]) for c in ("S08", "S19", "S10", "S09", "S16")}
    ejecutor(motor_app, ca).todas()
    with _con(motor_app, persona(ca, ua)) as e:
        libro = {str(a.solicitud_id): a for a in e.libro()}
        assert libro[str(ids["S08"])].numero_parte is None and e.repo.solicitud(ids["S08"]).estado == "EN_QA"
        # «si existe reclamación judicial, administrativa, …»: el mensaje habla de una y falta que alguien diga cuál.
        assert {c: libro[str(ids[c])].reclamacion for c in ("S08", "S19", "S10")} == {
            "S08": "ninguna", "S19": "por_clasificar", "S10": "por_clasificar"}
        # Un tercero que reclama (S09) y uno sin póliza (S16) no son siniestros del libro.
        assert len(libro) == 3 and e.repo.solicitud(ids["S16"]).estado == "EN_QA"


def test_la_numeracion_es_correlativa_por_serie_y_cliente_tambien_a_la_vez(motor_app, dos):
    (ca, ua), (cb, ub) = dos["A"], dos["B"]
    listos = []
    for c in ("S01", "S02", "S03", "S04", "S05", "S06"):
        caso = CASO[c]
        doc = recibir(motor_app, ca, caso.mensaje, caso.canal, caso.fecha_recepcion)
        planificar(motor_app, ca, ua, doc.solicitud_id)
        listos.append(doc.solicitud_id)
    ejecutor(motor_app, ca).todas()
    barrera, errores = threading.Barrier(len(listos)), []

    def revisar(sid):
        barrera.wait()
        try:
            with _con(motor_app, persona(ca, ua)) as e:
                e.revisar(sid, "aceptada", "x")
        except Exception as ex:  # noqa: BLE001 - se mira abajo
            errores.append(ex)
    hilos = [threading.Thread(target=revisar, args=(s,)) for s in listos]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(30)
    assert errores == []
    _revisado(motor_app, ca, ua, dos["ta"], CASO["S07"], date(2025, 12, 30))  # otra serie
    _revisado(motor_app, cb, ub, dos["tb"], CASO["S01"])  # otro cliente: su propia numeración
    with _con(motor_app, persona(ca, ua)) as e:
        assert [(a.serie, a.numero) for a in e.libro()] == [("2025", 1)] + [("2026", n) for n in range(1, 7)]
    with _con(motor_app, persona(cb, ub)) as e:
        assert [(a.serie, a.numero) for a in e.libro()] == [("2026", 1)]


def test_la_liquidacion_y_la_reclamacion_las_pone_una_persona(motor_app, dos):
    ca, ua = dos["A"]
    sid = _revisado(motor_app, ca, ua, dos["ta"], CASO["S19"])
    hoy = datetime.now(UTC).date()
    with _con(motor_app, persona(ca, ua)) as e:
        a = e.anotacion(sid)
        e.actualizar_libro(a.id, "Denuncia, sin reclamación", reclamacion="ninguna")
        e.actualizar_libro(a.id, "Pagado", fecha_liquidacion=hoy)
        ev = [x for x in e.repo.eventos(sid) if x.accion == "libro_cambio"]
        assert [x.datos["cambios"] for x in ev] == [{"reclamacion": ["por_clasificar", "ninguna"]},
                                                    {"fecha_liquidacion": [None, hoy.isoformat()]}]
        for error, cambio in ((MensajeNoValido, {"reclamacion": "vecinal"}),
                              (MensajeNoValido, {"fecha_liquidacion": date(2026, 11, 1)}),
                              (MensajeNoValido, {"fecha_liquidacion": hoy + timedelta(days=9)}),
                              (TransicionInvalida, {}), (TransicionInvalida, {"fecha_liquidacion": hoy})):
            with pytest.raises(error):
                e.actualizar_libro(a.id, "x", **cambio)
    with _con(motor_app, agente(ca)) as e:
        with pytest.raises(AprobacionInvalida):
            e.actualizar_libro(a.id, "x", reclamacion="otra")


def test_el_libro_no_se_borra_ni_se_reescribe(motor_app, motor_admin, dos):
    ca, ua = dos["A"]
    sid = _revisado(motor_app, ca, ua, dos["ta"], CASO["S01"])
    ej = ejecutor(motor_app, ca)
    ej.todas()
    _aprobar(motor_app, ca, ua, sid)
    ej.todas()
    for sql, error in (("DELETE FROM libro_siniestro", "permission denied"),
                       ("UPDATE libro_siniestro SET numero = 9", "permission denied"),
                       ("UPDATE libro_siniestro SET fecha_ocurrencia = '2020-01-01'", "permission denied"),
                       ("UPDATE libro_siniestro SET numero_parte = 'OTRO'", "no se cambia"),
                       ("DELETE FROM solicitud", "libro_siniestro")):
        with pytest.raises(DBAPIError, match=error):
            with sesion_de_cliente(motor_app, ca) as s:
                s.execute(text(sql))
    with pytest.raises(DBAPIError, match="libro_siniestro"):  # tampoco el administrador, sin quitarlo antes del libro
        with motor_admin.begin() as c:
            c.execute(text("DELETE FROM solicitud WHERE id = :s"), {"s": sid})


def test_el_senuelo_ni_ve_ni_toca_el_libro_de_atalaya(motor_app, dos):
    (ca, ua), (cb, ub) = dos["A"], dos["B"]
    sid = _revisado(motor_app, ca, ua, dos["ta"], CASO["S01"])
    with _con(motor_app, persona(ca, ua)) as e:
        a = e.anotacion(sid)
        propia = e.repo.polizas()[0].id
    with _con(motor_app, persona(cb, ub)) as e:
        assert e.libro() == [] and e.repo.sesion.execute(text("SELECT count(*) FROM libro_siniestro")).scalar() == 0
        with pytest.raises(NoEncontrado):
            e.actualizar_libro(a.id, "x", reclamacion="otra")
        with pytest.raises(NoEncontrado):
            e.parte(sid)
    alta = ("INSERT INTO libro_siniestro (id, cliente_id, solicitud_id, revision_id, serie, numero, poliza_id, "
            "poliza_numero, fecha_declaracion, anotado_por) VALUES (gen_random_uuid(), :c, :s, :r, '2026', 7, :p, "
            "'x', '2026-11-20', 'x')")
    for dueno, error in ((ca, "row-level security"), (cb, "mismo_cliente")):
        with pytest.raises(DBAPIError, match=error):
            with sesion_de_cliente(motor_app, cb) as s:
                s.execute(text(alta), {"c": dueno, "s": sid, "r": a.revision_id, "p": propia})


def test_la_api_del_libro(motor_app, dos, monkeypatch):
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
        sid = _revisado(motor_app, ca, ua, dos["ta"], CASO["S19"])
        api = TestClient(app)
        h, hb = ({"Authorization": f"Bearer {emitir(u, c)}"} for u, c in ((ua, ca), (ub, cb)))
        [a] = api.get("/libro-siniestros", headers=h).json()
        assert a["encargo_id"] == str(sid) and api.get("/libro-siniestros", headers=hb).json() == []
        cuerpo = {"reclamacion": "otra", "motivo": "Denuncia"}
        ruta = f"/libro-siniestros/{a['id']}"
        assert api.post(ruta, json=cuerpo, headers=hb).status_code == 404
        assert api.post(ruta, json=dict(cuerpo, reclamacion="x"), headers=h).status_code == 422
        assert api.post(ruta, json=cuerpo, headers=h).json()["reclamacion"] == "otra"
    finally:
        app.dependency_overrides.pop(obtener_motor, None)
        ajustes.cache_clear()
