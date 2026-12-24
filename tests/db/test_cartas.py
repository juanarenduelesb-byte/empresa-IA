"""Q11: borradores de carta con plantilla fija. Se aprueban y no se envían. PostgreSQL real, todo inventado."""

import re

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from varios.db.repositorio import NoEncontrado
from varios.db.sesion import sesion_de_cliente
from varios.procesos.capacidades import catalogo
from varios.procesos.reglas import AprobacionInvalida, TransicionInvalida
from varios.seguros.cartas import CON_CARTA
from varios.seguros.expediente import Expediente

from .apoyo_siniestro import CASO, LISTA, agente, persona
from .test_bandeja_siniestros import _llega, oficina  # noqa: F401
from .test_repaso_siniestros import Con, _hasta_revisar, dos  # noqa: F401


def _revisado(engine, dos, caso, **cambios):  # noqa: F811
    ca, ua = dos["A"]
    sid = _hasta_revisar(engine, ca, ua, CASO[caso], **cambios).solicitud_id
    with Con(engine, persona(ca, dos["ta"], "operador")) as r:
        Expediente(r).revisar(sid, "aceptada", "Bien")
    return sid


def _carta(engine, dos, sid):  # noqa: F811
    with Con(engine, persona(*dos["A"])) as r:
        return Expediente(r).ver(sid)["carta"]


def test_pedir_documentacion_pide_justo_lo_que_falta(motor_app, dos):  # noqa: F811
    c = _carta(motor_app, dos, _revisado(motor_app, dos, "S16"))
    assert c["tipo"] == "pedir_documentacion" and c["decision"] is None and c["enviada"] is False
    puntos = [x for x in c["cuerpo"].splitlines() if x.startswith("- ")]
    assert len(puntos) == 2 and "póliza" in puntos[0] and "ocurrió" in puntos[1]
    assert "24/11/2026" in c["cuerpo"] and "Señuelo A (inventado)" in c["cuerpo"]


@pytest.mark.parametrize(("falta", "dice"), [({"poliza_numero": None}, "número de su póliza"),
                                             ({"hay_contacto": False}, "teléfono o un correo"),
                                             ({"hay_descripcion": False}, "Qué pasó"),
                                             ({"fecha_ocurrencia": None}, "El día en que ocurrió.")])
def test_cada_cosa_que_falta(motor_app, dos, falta, dice):  # noqa: F811
    c = _carta(motor_app, dos, _revisado(motor_app, dos, "S01", **falta))
    [punto] = [x for x in c["cuerpo"].splitlines() if x.startswith("- ")]
    assert dice in punto and "Nos falta un dato" in c["asunto"]


def test_trasladar_a_la_aseguradora_no_valora_ni_lleva_el_mensaje(motor_app, dos):  # noqa: F811
    c = _carta(motor_app, dos, _revisado(motor_app, dos, "S09"))
    assert c["tipo"] == "trasladar_a_aseguradora" and "FIC-HOG-001" in c["cuerpo"] and "21/11/2026" in c["cuerpo"]
    assert "[" not in c["para"]  # la aseguradora sale de la cartera
    assert "no valoramos" in c["cuerpo"] and "Elena" not in str(c) and "lavadora" not in str(c)


def test_a_un_tercero_no_se_le_dice_nada_de_la_poliza(motor_app, dos):  # noqa: F811
    c = _carta(motor_app, dos, _revisado(motor_app, dos, "S09", hay_contacto=False))
    assert c["tipo"] == "pedir_documentacion" and "FIC-" not in str(c)
    c = _carta(motor_app, dos, _revisado(motor_app, dos, "S16", remitente="tercero"))
    assert "su póliza" not in c["cuerpo"] and "contra la que reclama" in c["cuerpo"]


def test_solo_llevan_carta_los_casos_que_la_piden(motor_app, dos):  # noqa: F811
    con_carta = set()
    for caso in LISTA:
        sid = _revisado(motor_app, dos, caso.id)
        c = _carta(motor_app, dos, sid)
        if c:
            con_carta.add(caso.id)
            assert set(re.findall(r"\[([^\]]+)\]", c["cuerpo"])) == set(c["huecos"])  # cada hueco se avisa
    assert con_carta == {c.id for c in LISTA if c.esperado.accion in CON_CARTA} == {"S09", "S16"}


def test_la_aprueba_otra_persona_con_el_texto_exacto_y_no_se_envia(motor_app, motor_admin, dos):  # noqa: F811
    (ca, ua), (cb, ub) = dos["A"], dos["B"]
    sid = _revisado(motor_app, dos, "S16")
    c = _carta(motor_app, dos, sid)
    with Con(motor_app, persona(ca, ua)) as r:
        assert [x["encargo_id"] for x in Expediente(r).cartas_por_aprobar()] == [sid]
        estado = r.solicitud(sid).estado
    for quien, error in ((persona(ca, dos["ta"]), AprobacionInvalida),  # quien revisó, aunque tenga el rol
                         (persona(ca, ua, "operador"), AprobacionInvalida), (agente(ca), AprobacionInvalida),
                         (persona(cb, ub), NoEncontrado)):
        with Con(motor_app, quien) as r:
            with pytest.raises(error):
                Expediente(r).decidir_carta(sid, c["huella"], True, "Bien")
    with Con(motor_app, persona(ca, ua)) as r:
        with pytest.raises(AprobacionInvalida, match="ha cambiado"):
            Expediente(r).decidir_carta(sid, "0" * 64, True, "Bien")
        with pytest.raises(AprobacionInvalida, match="motivo"):
            Expediente(r).decidir_carta(sid, c["huella"], True, " ")
    with Con(motor_app, persona(ca, ua)) as r:
        fila = Expediente(r).decidir_carta(sid, c["huella"], True, "Bien")
        assert fila.texto["cuerpo"] == c["cuerpo"]
        assert r.solicitud(sid).estado == estado  # no mueve el encargo
        assert Expediente(r).cartas_por_aprobar() == []
        [e] = [e for e in r.eventos(sid) if e.accion == "carta_decidida"]
        assert e.datos["enviada"] is False and c["cuerpo"][:20] not in str(e.datos)
        with pytest.raises(TransicionInvalida, match="ya está decidida"):
            Expediente(r).decidir_carta(sid, c["huella"], False, "Mejor no")
    with motor_admin.connect() as con:  # ni la puerta ni nadie ha hecho nada fuera
        assert con.execute(text("SELECT count(*) FROM uso_herramienta WHERE cliente_id = :c AND herramienta NOT IN "
                                "('documento.leer', 'modelo.extraer_hechos')"), {"c": ca}).scalar() == 0
    for sql in ("UPDATE carta SET motivo = 'otro'", "DELETE FROM carta"):
        with pytest.raises(DBAPIError, match="permission denied"):
            with sesion_de_cliente(motor_app, ca) as s:
                s.execute(text(sql))
    with sesion_de_cliente(motor_app, cb) as s:
        assert s.execute(text("SELECT count(*) FROM carta")).scalar() == 0


def test_al_revisar_otra_vez_la_carta_de_antes_no_vale(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _revisado(motor_app, dos, "S16")
    vieja = _carta(motor_app, dos, sid)["huella"]
    with Con(motor_app, persona(ca, ua)) as r:
        Expediente(r).decidir_carta(sid, vieja, True, "Bien")
        r.mover_solicitud(sid, "RETRABAJO", "Ha dado la póliza")
        assert Expediente(r).ver(sid)["carta"] is None
        with pytest.raises(TransicionInvalida, match="ninguna carta"):
            Expediente(r).decidir_carta(sid, vieja, True, "Bien")
    with Con(motor_app, persona(ca, dos["ta"], "operador")) as r:
        Expediente(r).revisar(sid, "corregida", "Póliza", {"poliza_numero": "FIC-HOG-001"})
    c = _carta(motor_app, dos, sid)
    assert c["decision"] is None and c["huella"] != vieja and "póliza." not in c["cuerpo"].split("\n\n")[2]


def test_decidida_la_ultima_no_se_vuelve_a_pedir_la_de_antes(motor_app, dos):  # noqa: F811
    ca, ua = dos["A"]
    sid = _revisado(motor_app, dos, "S16")  # esta no la decide nadie
    with Con(motor_app, persona(ca, ua)) as r:
        r.mover_solicitud(sid, "RETRABAJO", "Otra vez")
    with Con(motor_app, persona(ca, dos["ta"], "operador")) as r:
        Expediente(r).revisar(sid, "aceptada", "Igual")
    c = _carta(motor_app, dos, sid)
    with Con(motor_app, persona(ca, ua)) as r:
        assert len(Expediente(r).cartas_por_aprobar()) == 1
        Expediente(r).decidir_carta(sid, c["huella"], True, "Bien")
        assert Expediente(r).cartas_por_aprobar() == []


def test_con_heridos_no_hay_carta(motor_app, dos):  # noqa: F811
    assert _carta(motor_app, dos, _revisado(motor_app, dos, "S08")) is None


def test_ninguna_capacidad_manda_cartas():
    assert not [c for c in catalogo() if re.search("carta|correo|enviar", c)]


def test_la_carta_desde_la_bandeja(oficina):  # noqa: F811
    api, h = oficina
    sid = _llega(api, h["agente"], "S16")
    api.post("/siniestros/avanzar", headers=h["t"])
    api.post(f"/encargos/{sid}/revision", headers=h["t"], json={"decision": "aceptada", "motivo": "Bien"})
    [x] = api.get("/siniestros", headers=h["g"]).json()["siniestros"]
    assert (x["estado"], x["espera"]) == ("EN_QA", "carta")
    assert [p["tipo"] for p in api.get("/pendientes", headers=h["g"]).json()] == ["carta"]
    c = api.get(f"/siniestros/{sid}", headers=h["g"]).json()["carta"]
    datos = {"huella": c["huella"], "decision": "rechazada", "motivo": "Falta pedir las fotos"}
    assert api.post(f"/encargos/{sid}/carta", headers=h["s"], json=datos).status_code == 404
    assert api.post(f"/encargos/{sid}/carta", headers=h["t"], json=datos).status_code == 403
    assert api.post(f"/encargos/{sid}/carta", headers=h["g"], json=datos).status_code == 201
    assert api.post(f"/encargos/{sid}/carta", headers=h["g"], json=datos).status_code == 409
    d = api.get(f"/siniestros/{sid}", headers=h["g"]).json()
    assert d["carta"]["decision"]["decision"] == "rechazada" and d["carta"]["decision"]["nombre"]
    assert api.get("/pendientes", headers=h["g"]).json() == []


def test_las_causas_y_los_ramos_se_leen_con_tildes():
    from typing import get_args

    from varios.procesos.estados import RAIZ
    from varios.seguros.apertura import Ramo
    from varios.seguros.cartas import TILDES, legible
    from varios.seguros.extraccion import causas

    assert legible("danos_electricos") == "daños eléctricos" and legible("automovil") == "automóvil"
    palabras = {p for c in (*causas(), *get_args(Ramo)) for p in c.split("_")}
    assert set(TILDES) <= palabras  # ninguna de más
    assert not [p for p in palabras if p.endswith("cion") and p not in TILDES]
    js = (RAIZ / "oficina" / "siniestros.js").read_text(encoding="utf-8")
    assert [k for k, v in TILDES.items() if f"{k}: '{v}'" not in js] == []
