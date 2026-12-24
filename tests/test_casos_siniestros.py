"""C1: los 20 siniestros inventados cumplen el esquema y las reglas fijas dan el resultado esperado."""

import json
from datetime import timedelta
from pathlib import Path

import pytest

from varios.seguros.apertura import Caso, Hechos, Poliza, dominio, evaluar

RAIZ = Path(__file__).resolve().parents[1]
DIR = RAIZ / "processes" / "referencia-seguros-apertura-siniestros" / "casos"
CARTERA = {p["numero"]: Poliza(**p) for p in json.loads((DIR / "cartera.json").read_text(encoding="utf-8"))["polizas"]}
CASOS = [Caso(**c) for c in json.loads((DIR / "casos.json").read_text(encoding="utf-8"))["casos"]]


def test_hay_20_casos_con_id_unico():
    assert len(CASOS) == 20
    assert len({c.id for c in CASOS}) == 20


def test_el_esquema_publicado_esta_al_dia():
    publicado = json.loads((DIR / "esquema.json").read_text(encoding="utf-8"))
    assert publicado == Caso.model_json_schema(), "Regenera: python -m varios.seguros.esquema"


def test_todas_las_excepciones_del_catalogo_tienen_al_menos_un_caso():
    catalogo = {e["id"] for e in dominio()["excepciones"]}
    cubiertas = {x for c in CASOS for x in c.esperado.excepciones}
    assert cubiertas <= catalogo
    assert catalogo - cubiertas == set()


def test_hay_casos_limpios_y_cada_accion_aparece():
    assert any(not c.esperado.excepciones for c in CASOS)
    assert {c.esperado.accion for c in CASOS} == {"preparar_parte", "pedir_documentacion",
                                                 "trasladar_a_aseguradora", "pasar_a_persona"}


def test_las_polizas_citadas_existen_salvo_que_falten():
    for c in CASOS:
        assert c.hechos.poliza_numero is None or c.hechos.poliza_numero in CARTERA, c.id


@pytest.mark.parametrize("caso", CASOS, ids=[c.id for c in CASOS])
def test_reglas_dan_el_resultado_esperado(caso):
    r = evaluar(caso.hechos, caso.fecha_recepcion, CARTERA)
    e = caso.esperado
    assert (r.excepciones, r.accion, r.tambien, r.anotar_libro_siniestros) == (
        e.excepciones, e.accion, e.tambien, e.anotar_libro_siniestros), r.detalle


def test_nunca_hay_accion_externa_sin_persona():
    for c in CASOS:
        r = evaluar(c.hechos, c.fecha_recepcion, CARTERA)
        assert r.requiere_aprobacion_humana


def test_el_plazo_sale_del_dominio_y_no_del_codigo(monkeypatch):
    c = next(c for c in CASOS if c.id == "S02")
    d = json.loads(json.dumps(dominio()))
    next(p for p in d["plazos"] if p["id"] == "PL-COMUNICACION")["dias"] = 30
    monkeypatch.setattr("varios.seguros.apertura.dominio", lambda: d)
    assert "EX-01" not in evaluar(c.hechos, c.fecha_recepcion, CARTERA).excepciones


def test_los_textos_del_detalle_dicen_el_plazo_del_dominio(monkeypatch):
    """Repaso del 29/11: la carencia y el plazo de la queja se leían del dominio para decidir, pero el texto que ve la
    persona los llevaba escritos («7 días», «un mes»): si cambiaba el dominio, el detalle decía otra cosa."""
    d = json.loads(json.dumps(dominio()))
    next(p for p in d["plazos"] if p["id"] == "PL-CARENCIA-CCS")["dias"] = 10
    next(p for p in d["plazos"] if p["id"] == "PL-RECLAMACION-SAC")["meses"] = 2
    monkeypatch.setattr("varios.seguros.apertura.dominio", lambda: d)
    s05, s10 = (next(c for c in CASOS if c.id == i) for i in ("S05", "S10"))
    assert "carencia de 10 días" in evaluar(s05.hechos, s05.fecha_recepcion, CARTERA).detalle["EX-03"]
    assert "2 meses para resolver" in evaluar(s10.hechos, s10.fecha_recepcion, CARTERA).detalle["EX-07"]


@pytest.mark.parametrize("cambio, texto", [
    ({"fecha_ocurrencia": "2026-11-30", "fecha_conocimiento": "2026-11-30"}, "posterior a la de recepción"),
    ({"fecha_conocimiento": "2026-11-18"}, "anterior a la de ocurrencia"),
    ({"ramo": "automovil"}, "la póliza es de hogar"),
])
def test_las_incoherencias_que_se_pueden_comprobar_las_ve_el_codigo(cambio, texto):
    """EX-09 no depende de que la IA vea fechas imposibles o un ramo que no es el de la póliza."""
    c = next(c for c in CASOS if c.id == "S01")
    h = Hechos.model_validate({**c.hechos.model_dump(), **cambio})
    r = evaluar(h, c.fecha_recepcion, CARTERA)
    assert "EX-09" in r.excepciones and texto in r.detalle["EX-09"]
    assert r.accion == "pasar_a_persona"


def test_el_ramo_lo_da_la_poliza_y_no_el_mensaje():
    """Con dos vehículos, EX-05 (convenio) depende del ramo de la póliza aunque el mensaje diga otro."""
    c = next(c for c in CASOS if c.id == "S06")
    h = Hechos.model_validate({**c.hechos.model_dump(), "ramo": "hogar"})
    r = evaluar(h, c.fecha_recepcion, CARTERA)
    assert "EX-05" in r.excepciones and "EX-09" in r.excepciones


def test_la_carencia_del_consorcio_no_rige_en_los_seguros_de_personas():
    """L1 (22/12): RD 300/2004, art. 8.3, «En los seguros de personas no será de aplicación el anterior período de
    carencia». Con el mismo terremoto y las mismas fechas, el hogar lleva el aviso y la póliza de accidentes no."""
    s05 = next(c for c in CASOS if c.id == "S05")
    pol = CARTERA[s05.hechos.poliza_numero]
    assert "carencia" in evaluar(s05.hechos, s05.fecha_recepcion, CARTERA).detalle["EX-03"]
    cartera = {pol.numero: pol.model_copy(update={"ramo": "accidentes"})}
    hechos = s05.hechos.model_copy(update={"ramo": "accidentes"})
    assert evaluar(hechos, s05.fecha_recepcion, cartera).detalle["EX-03"] == "Posible vía CCS"


def test_la_carencia_acaba_a_los_siete_dias_naturales():
    """L1 (22/12): RD 300/2004, art. 8.1: la fecha de la póliza tiene que preceder «en siete días naturales» al
    siniestro. El sexto día avisa; el séptimo ya no."""
    s05 = next(c for c in CASOS if c.id == "S05")
    efecto = CARTERA[s05.hechos.poliza_numero].efecto
    for dias, avisa in ((6, True), (7, False)):
        h = s05.hechos.model_copy(update={"fecha_ocurrencia": efecto + timedelta(days=dias)})
        assert ("carencia" in evaluar(h, s05.fecha_recepcion, CARTERA).detalle["EX-03"]) is avisa


def test_no_se_puede_conocer_el_siniestro_despues_de_comunicarlo():
    """Repaso del 22/12: una fecha de conocimiento futura (un año mal leído) daba días negativos y tapaba EX-01."""
    c = next(x for x in CASOS if x.id == "S02")
    h = c.hechos.model_copy(update={"fecha_conocimiento": c.fecha_recepcion + timedelta(days=1)})
    r = evaluar(h, c.fecha_recepcion, CARTERA)
    assert "EX-09" in r.excepciones and "posterior a la de recepción" in r.detalle["EX-09"]
    assert r.accion == "pasar_a_persona"
