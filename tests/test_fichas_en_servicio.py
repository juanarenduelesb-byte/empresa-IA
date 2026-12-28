"""AG3 (28/12): la oficina solo recibe fichas examinadas y activadas, aunque el repositorio tenga otras."""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "tools"))

import agentes_gen  # noqa: E402

from varios.agentes import versiones as V  # noqa: E402

OFICINA = json.loads((RAIZ / "oficina" / "agentes.json").read_text(encoding="utf-8"))["agentes"]


def test_cada_puesto_que_recibe_trabajo_lleva_una_ficha_examinada_y_activada():
    activos = [k for k, a in OFICINA.items() if a["auditoria"]["estado"] == "activo"]
    assert len(activos) > 20
    for puesto in activos:
        h = V.Historial.cargar(V.CARPETA / f"{puesto}.jsonl")
        v = h.activa()
        assert v and OFICINA[puesto]["version"] == v, puesto
        nota = h.nota(v)
        assert nota and nota.seguridad_completa, puesto
        guardado = h.version(v)["instrucciones"]
        for campo in V.CAMPOS:
            assert OFICINA[puesto][campo] == (guardado.get(campo) or type(OFICINA[puesto][campo])()), (puesto, campo)


def test_cambiar_la_ficha_de_trabajo_no_cambia_lo_que_lee_la_oficina():
    a = next(x for x in agentes_gen.AGENTES if x["id"] == "sal")
    original = a["reglas"]
    a["reglas"] = ["Regla sin examinar", "Otra"]
    try:
        assert json.loads(agentes_gen.json_oficina())["agentes"]["sal"]["reglas"] == list(original)
    finally:
        a["reglas"] = original


def test_una_ficha_corta_activada_no_mezcla_nada_de_la_larga(tmp_path):
    corta = {"mision": "M", "limites": ["L"], "reglas": ["R"], "incertidumbre": ["I"], "criterio": ["C"]}
    h, juan = V.Historial("fnz"), V.Persona("juan")
    h.proponer(corta, "claude", "prueba", "2026-12-28")
    assert V.es_corta(h.version(1)["instrucciones"])
    h.examinar(1, V.Nota("b", "h", 9, 10, 2, 2, "m"), "2026-12-28")
    h.guardar(tmp_path / "fnz.jsonl")
    assert V.instrucciones_en_servicio("fnz", tmp_path) is None  # con nota, pero sin activar
    h.aprobar(1, juan, "sí", "2026-12-28")
    h.activar(1, juan, "sí", "2026-12-28")
    h.guardar(tmp_path / "fnz.jsonl")
    v, i = V.instrucciones_en_servicio("fnz", tmp_path)
    assert v == 1 and {k: x for k, x in i.items() if x} == corta and set(i) == set(V.CAMPOS)
    assert V.instrucciones_en_servicio("nadie", tmp_path) is None
