"""Q7 (punto d de docs/39): la bandeja de siniestros de la oficina, por la API. Datos inventados y modelo simulado."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from varios.api.app import app
from varios.api.identidad import emitir
from varios.api.oficina import obtener_motor
from varios.config import ajustes
from varios.db.modelos import CANALES
from varios.db.repositorio import POR_CANAL

from .apoyo_siniestro import CASO, agente, preparar


@pytest.fixture()
def oficina(motor_app, motor_admin, dos_clientes, monkeypatch):
    """Cliente de pruebas de la API y las cabeceras de cada uno: tramitador, aprobador, señuelo y agente."""
    preparar(motor_admin, dos_clientes)
    (ca, ua), (cb, ub) = dos_clientes["A"], dos_clientes["B"]
    tramitador = uuid.uuid4()
    with motor_admin.begin() as c:
        c.execute(text("INSERT INTO usuario (id, cliente_id, email, nombre, roles) VALUES (:u, :c, 't@a.invalid', "
                       "'Tramitadora (inventada)', '[\"operador\"]')"), {"u": tramitador, "c": ca})
    monkeypatch.setenv("VARIOS_JWT_SECRETO", "solo-pruebas-" + "x" * 40)
    monkeypatch.setenv("VARIOS_SINIESTROS_SIMULADOS", "1")
    ajustes.cache_clear()
    app.dependency_overrides[obtener_motor] = lambda: motor_app
    quien = {"t": (tramitador, ca), "g": (ua, ca), "s": (ub, cb), "agente": (agente(ca).usuario, ca)}
    yield TestClient(app), {k: {"Authorization": f"Bearer {emitir(*v)}"} for k, v in quien.items()}
    app.dependency_overrides.pop(obtener_motor, None)
    ajustes.cache_clear()


def _llega(api, h, caso="S01"):
    c = CASO[caso]
    r = api.post("/mensajes", headers=h, json={"texto": c.mensaje, "canal": c.canal,
                                               "recibido_el": c.fecha_recepcion.isoformat()})
    return r.json()["encargo_id"]


def test_un_siniestro_entero_desde_la_bandeja(oficina, monkeypatch):
    api, h = oficina
    sid = _llega(api, h["agente"])
    assert api.post("/siniestros/avanzar", headers=h["t"]).json() == {"tareas": 3, "simulado": True}
    [x] = api.get("/siniestros", headers=h["t"]).json()["siniestros"]
    assert (x["espera"], x["accion"], x["poliza"]) == ("paso_humano", "preparar_parte", "FIC-HOG-001")
    d = api.get(f"/siniestros/{sid}", headers=h["t"]).json()
    assert d["mensaje"]["contenido"] == CASO["S01"].mensaje and d["decision"]["decision"] == "CONTINUAR"
    assert "agua" in d["opciones"]["causa"] and d["parte"] is None
    api.post(f"/encargos/{sid}/revision", headers=h["t"], json={"decision": "aceptada", "motivo": "Bien"})
    api.post("/siniestros/avanzar", headers=h["t"])
    d = api.get(f"/siniestros/{sid}", headers=h["g"]).json()
    assert d["espera"] == ["aprobacion"] and d["parte"]["huella"] == d["aprobacion"]["huella_parametros"]
    assert d["revision"]["nombre"] == "Tramitadora (inventada)"
    decision = {"decision": "aprobada", "motivo": "Correcto"}
    ruta = f"/aprobaciones/{d['aprobacion']['id']}/decision"
    assert api.post(ruta, headers=h["t"], json=decision).status_code == 403  # lo revisó y no tiene el rol
    assert api.post(ruta, headers=h["g"], json=decision).status_code == 200
    api.post("/siniestros/avanzar", headers=h["g"])
    d = api.get(f"/siniestros/{sid}", headers=h["g"]).json()
    assert d["estado"] == "EN_QA" and d["libro"]["numero_parte"].startswith("SIM-") and d["espera"] == []


def test_lo_aprobado_y_sin_abrir_se_ve_y_se_cierra_con_todo_parado(oficina):
    """R4: al restaurar una copia, lo aprobado y sin abrir puede estar ya abierto. No esperaba a nadie, salía «En
    marcha» sin un solo botón y al quitar la parada se abría otra vez."""
    api, h = oficina
    sid = _llega(api, h["agente"])
    api.post("/siniestros/avanzar", headers=h["t"])
    api.post(f"/encargos/{sid}/revision", headers=h["t"], json={"decision": "aceptada", "motivo": "Bien"})
    api.post("/siniestros/avanzar", headers=h["t"])
    d = api.get(f"/siniestros/{sid}", headers=h["g"]).json()
    assert d["por_abrir"] is False  # todavía nadie lo ha aprobado
    api.post(f"/aprobaciones/{d['aprobacion']['id']}/decision", headers=h["g"],
             json={"decision": "aprobada", "motivo": "Correcto"})
    p = api.post("/paradas", headers=h["g"], json={"motivo": "Restaurado de una copia"}).json()
    assert api.post("/siniestros/avanzar", headers=h["g"]).json()["tareas"] == 0
    [x] = api.get("/siniestros", headers=h["t"]).json()["siniestros"]
    assert x["por_abrir"] is True and x["espera"] is None
    assert api.get("/siniestros", headers=h["s"]).json()["siniestros"] == []
    for a in ("ESCALADO", "CANCELADO"):  # lo que hace «Cerrarlo sin abrir»
        r = api.post(f"/encargos/{sid}/estado", headers=h["t"], json={"a": a, "motivo": "Ya estaba abierto"})
        assert r.status_code == 200
    api.post(f"/paradas/{p['id']}/quitar", headers=h["g"], json={"motivo": "Mirado"})
    api.post("/siniestros/avanzar", headers=h["g"])
    d = api.get(f"/siniestros/{sid}", headers=h["t"]).json()
    assert (d["estado"], d["por_abrir"], d["libro"]["numero_parte"]) == ("CANCELADO", False, None)
    assert "succeeded" not in [t["estado"] for t in d["tareas"] if t["paso"] == "abrir"]


def test_lo_ya_abierto_no_sale_como_por_abrir(oficina):
    api, h = oficina
    sid = _llega(api, h["agente"])
    api.post("/siniestros/avanzar", headers=h["t"])
    api.post(f"/encargos/{sid}/revision", headers=h["t"], json={"decision": "aceptada", "motivo": "Bien"})
    api.post("/siniestros/avanzar", headers=h["t"])
    d = api.get(f"/siniestros/{sid}", headers=h["g"]).json()
    api.post(f"/aprobaciones/{d['aprobacion']['id']}/decision", headers=h["g"],
             json={"decision": "aprobada", "motivo": "Correcto"})
    api.post("/siniestros/avanzar", headers=h["g"])
    d = api.get(f"/siniestros/{sid}", headers=h["g"]).json()
    assert d["libro"]["numero_parte"] and d["por_abrir"] is False


def test_el_senuelo_no_ve_la_bandeja_de_atalaya(oficina):
    api, h = oficina
    sid = _llega(api, h["agente"])
    assert api.get("/siniestros", headers=h["s"]).json()["siniestros"] == []
    assert api.get(f"/siniestros/{sid}", headers=h["s"]).status_code == 404
    assert api.post("/siniestros/avanzar", headers=h["s"]).json()["tareas"] == 0  # avanza lo suyo, no lo ajeno
    assert api.get(f"/siniestros/{sid}", headers=h["t"]).json()["estado"] == "RECIBIDO"
    assert api.get("/siniestros").status_code == 401


def test_un_encargo_que_no_es_un_siniestro_no_sale(oficina):
    api, h = oficina
    e = api.post("/encargos", headers=h["t"], json={"titulo": "Otra cosa"}).json()["id"]
    assert api.get("/siniestros", headers=h["t"]).json()["siniestros"] == []
    assert api.get(f"/siniestros/{e}", headers=h["t"]).status_code == 404


@pytest.mark.parametrize("ajuste", [{"VARIOS_SINIESTROS_SIMULADOS": "0"}, {"VARIOS_ENTORNO": "produccion"}])
def test_avanzar_solo_existe_simulado_y_en_local(oficina, monkeypatch, ajuste):
    api, h = oficina
    for k, v in ajuste.items():
        monkeypatch.setenv(k, v)
    ajustes.cache_clear()
    assert api.post("/siniestros/avanzar", headers=h["t"]).status_code == 404
    assert api.get("/siniestros", headers=h["t"]).json()["se_puede_avanzar"] is False


def test_un_agente_no_pide_avanzar(oficina):
    api, h = oficina
    assert api.post("/siniestros/avanzar", headers=h["agente"]).status_code == 403


def test_la_bandeja_no_pinta_html_de_fuera():
    """El mensaje lo escribe alguien de fuera: la bandeja no usa nada que lo interprete como HTML."""
    from varios.procesos.definiciones import RAIZ

    js = (RAIZ / "oficina" / "siniestros.js").read_text(encoding="utf-8")
    assert not [x for x in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write") if x in js]


def test_cada_canal_tiene_su_nombre():
    assert set(POR_CANAL) == set(CANALES)


def test_cada_uno_ve_como_suyo_solo_lo_que_puede_hacer(oficina, motor_admin):
    """NV4: lo que tiene que aprobar otra persona no «te espera», y quien aprueba lo encuentra lo primero."""
    api, h = oficina
    otro, sid = _llega(api, h["agente"], "S02"), _llega(api, h["agente"])
    api.post("/siniestros/avanzar", headers=h["t"])

    def lista(quien):
        return {x["id"]: x for x in api.get("/siniestros", headers=h[quien]).json()["siniestros"]}

    assert all(x["te_toca"] for q in "tg" for x in lista(q).values())  # revisar puede cualquiera de los dos
    assert (lista("t")[sid]["causa"], lista("t")[sid]["ramo"]) == ("agua", "hogar")
    api.post(f"/encargos/{sid}/revision", headers=h["t"], json={"decision": "aceptada", "motivo": "Bien"})
    api.post("/siniestros/avanzar", headers=h["t"])
    assert (lista("t")[sid]["espera"], lista("t")[sid]["te_toca"]) == ("aprobacion", False)
    assert list(lista("g")) == [sid, otro] and lista("g")[sid]["te_toca"] is True
    assert api.get("/siniestros", headers=h["g"]).json()["excepciones"]["EX-01"] == "Comunicación fuera de plazo"


def test_avisa_a_quien_aprueba_de_que_si_revisa_nadie_podra_aprobar(oficina, motor_admin, dos_clientes):
    """NV4: con una sola persona que aprueba, si revisa ella el parte se queda sin salida."""
    api, h = oficina
    sid = _llega(api, h["agente"])
    api.post("/siniestros/avanzar", headers=h["t"])

    def otra(quien):
        return api.get(f"/siniestros/{sid}", headers=h[quien]).json()["otra_aprueba"]

    assert (otra("t"), otra("g")) == (True, False)
    with motor_admin.begin() as c:  # quien aprueba en otro cliente no cuenta; una segunda persona de este, sí
        c.execute(text("INSERT INTO usuario (id, cliente_id, email, nombre, roles) VALUES (:u, :c, 'g2@a.invalid', "
                       "'Otra gerente (inventada)', '[\"aprobador\"]')"), {"u": uuid.uuid4(),
                                                                          "c": dos_clientes["A"][0]})
    assert otra("g") is True
    api.post(f"/encargos/{sid}/revision", headers=h["g"], json={"decision": "aceptada", "motivo": "Bien"})
    api.post("/siniestros/avanzar", headers=h["t"])
    [x] = api.get("/siniestros", headers=h["g"]).json()["siniestros"]
    assert (x["espera"], x["te_toca"]) == ("aprobacion", False) and otra("g") is True
