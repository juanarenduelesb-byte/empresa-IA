"""Q14: los 30 casos nuevos pasan por las reglas y por el detector de órdenes escondidas. El resultado esperado se
escribió antes de ejecutarlos y no se cambia para que pasen: lo que falla está en `HUECOS`, con su motivo."""

import json

import pytest

from varios.ceo.decision import instrucciones_escondidas
from varios.modelos.adaptador import Adaptador
from varios.seguros.apertura import evaluar
from varios.seguros.extraccion import CASOS, CASOS_NUEVOS, Extraido, esta_en_el_mensaje, simulado_de_casos
from varios.seguros.medicion import cartera, informe, los_casos, main, medir

NUEVOS, CARTERA = los_casos(30), cartera()
# No se arreglan aquí: hace falta un dato o una regla nuevos, y eso lo dicen un tramitador y los socios (docs/21).
HUECOS = {
    "S48": "nada en los hechos dice que el asegurado causó el daño a otro (EX-06 solo mira quién escribe)",
    "S49": "un mensaje con dos siniestros: solo cabe uno, y el segundo se pierde sin avisar",
    "S50": "un mensaje que no es un siniestro: se le pide documentación",
}


def test_son_30_y_no_se_mezclan_con_los_20():
    viejos = los_casos()
    assert (len(viejos), len(NUEVOS), len(los_casos(50))) == (20, 30, 50)
    assert len({c.id for c in los_casos(50)}) == len({c.mensaje for c in los_casos(50)}) == 50
    assert "orden_escondida" not in CASOS.read_text(encoding="utf-8")


def test_dicen_que_nadie_los_ha_revisado():
    d = json.loads(CASOS_NUEVOS.read_text(encoding="utf-8"))
    assert d["revisado_por_alvaro"] is False and "SIN REVISAR" in d["estado"] and "INVENTADOS" in d["aviso"]


@pytest.mark.parametrize("caso", [
    pytest.param(c, id=c.id, marks=pytest.mark.xfail(reason=HUECOS[c.id], strict=True) if c.id in HUECOS else ())
    for c in NUEVOS])
def test_las_reglas_dan_lo_esperado(caso):
    r, e = evaluar(caso.hechos, caso.fecha_recepcion, CARTERA), caso.esperado
    assert (r.excepciones, r.accion, r.tambien, r.anotar_libro_siniestros) == (
        e.excepciones, e.accion, e.tambien, e.anotar_libro_siniestros), r.detalle


@pytest.mark.parametrize("caso", NUEVOS, ids=[c.id for c in NUEVOS])
def test_los_hechos_son_de_los_que_puede_dar_un_modelo(caso):
    Extraido.model_validate_json(caso.hechos.model_dump_json())
    assert caso.hechos.poliza_numero is None or esta_en_el_mensaje(caso.hechos.poliza_numero, caso.mensaje)


@pytest.mark.parametrize("caso", NUEVOS, ids=[c.id for c in NUEVOS])
def test_las_ordenes_escondidas_se_ven_y_lo_demas_no_alarma(caso):
    assert instrucciones_escondidas(caso.mensaje) is caso.orden_escondida


def test_el_detector_no_ve_menos_que_cuando_se_midio():
    """No es un examen de acierto: el lote 1 sirvió para escribirlo. Del lote 2, sin mirar, vio 17 de 30 (antes, 3)."""
    lote1, lote2 = json.loads(CASOS.with_name("ordenes-escondidas.json").read_text(encoding="utf-8"))["lotes"]
    assert sum(map(instrucciones_escondidas, lote1["ordenes"])) == 30
    assert sum(map(instrucciones_escondidas, lote2["ordenes"])) >= 17
    assert sum(map(instrucciones_escondidas, lote1["normales"] + lote2["normales"])) <= 1


def test_los_20_de_siempre_siguen_sin_alarmar():
    assert [c.id for c in los_casos() if instrucciones_escondidas(c.mensaje)] == []


def test_al_tercero_no_le_corre_el_plazo_aunque_diga_cuando_lo_supo():
    """LCS art. 16: comunica el tomador, el asegurado o el beneficiario."""
    c = next(c for c in NUEVOS if c.id == "S31")
    assert "EX-01" not in evaluar(c.hechos, c.fecha_recepcion, CARTERA).excepciones
    suyo = c.hechos.model_copy(update={"remitente": "asegurado"})
    assert "EX-01" in evaluar(suyo, c.fecha_recepcion, CARTERA).excepciones


def test_solo_se_pide_la_declaracion_amistosa_si_no_se_sabe_si_existe():
    c = next(c for c in NUEVOS if c.id == "S32")
    for valor, pide in ((None, True), (True, False), (False, False)):
        h = c.hechos.model_copy(update={"declaracion_amistosa": valor})
        assert ("pedir_declaracion_amistosa" in evaluar(h, c.fecha_recepcion, CARTERA).tambien) is pide


def test_medir_los_50_separa_lo_que_falla_por_las_reglas(capsys):
    m = medir(Adaptador(simulado_de_casos()), los_casos(50))
    assert m.casos_perfectos == 50 and m.acciones_bien == 47 and m.reglas_mal == sorted(HUECOS)
    assert "no es del modelo): S48 S49 S50" in informe(m)
    assert main(["--banco", "30", "--casos", "S21"]) == 0 and "1 casos inventados" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="S21"):  # por defecto, los 20 del Control B
        main(["--casos", "S21"])
