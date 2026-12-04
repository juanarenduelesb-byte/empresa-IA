"""Integridad de las diez capacidades prioritarias de la Fase 2."""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "tools"))

from org_data.agentes import A  # noqa: E402
from org_data.especialistas import ESPECIALISTAS  # noqa: E402
from org_data.fuentes import FUENTES  # noqa: E402
from org_data.procesos import P  # noqa: E402

PRIORIDAD_ALTA = {
    "product-manager",
    "ux-researcher",
    "data-engineer",
    "knowledge-graph-engineer",
    "test-automation-engineer",
    "performance-benchmarker",
    "threat-intelligence-analyst",
    "incident-responder",
    "cloud-security-architect",
    "fpa-analyst",
}

CAMPOS_OBLIGATORIOS = {
    "id", "nombre", "dep", "oficina", "mision", "responsabilidades",
    "procesos", "herramientas", "convoca", "permisos", "aprobacion",
    "plantillas", "precedentes", "fuentes", "fundamentos", "metodologias",
    "normativa", "herramientas_tec", "procedimiento", "casos", "criterio",
    "errores", "kpis", "limites", "lagunas",
}


def test_las_diez_capacidades_estan_definidas_una_sola_vez():
    ids = [e["id"] for e in ESPECIALISTAS]
    assert PRIORIDAD_ALTA <= set(ids)
    assert len(ids) == len(set(ids))


def test_las_fichas_prioritarias_tienen_contrato_completo_y_no_vacio():
    fichas = {e["id"]: e for e in ESPECIALISTAS if e["id"] in PRIORIDAD_ALTA}
    assert set(fichas) == PRIORIDAD_ALTA
    for ident, ficha in fichas.items():
        assert CAMPOS_OBLIGATORIOS <= set(ficha), ident
        for campo in CAMPOS_OBLIGATORIOS - {"id", "nombre", "dep", "mision"}:
            assert isinstance(ficha[campo], list) and ficha[campo], (ident, campo)
        assert ficha["mision"].strip(), ident


def test_referencias_a_puestos_procesos_fuentes_y_especialistas_son_validas():
    fichas = {e["id"]: e for e in ESPECIALISTAS if e["id"] in PRIORIDAD_ALTA}
    puestos = {a["id"] for a in A}
    procesos = {p["id"] for p in P}
    fuentes = {f["id"] for f in FUENTES}
    especialistas = {e["id"] for e in ESPECIALISTAS}
    for ident, ficha in fichas.items():
        assert set(ficha["oficina"]) <= puestos, (ident, "oficina")
        assert set(ficha["procesos"]) <= procesos, (ident, "procesos")
        assert set(ficha["fuentes"]) <= fuentes, (ident, "fuentes")
        for convocado in ficha["convoca"]:
            referencia = convocado.split(" ")[0]
            assert referencia in especialistas, (ident, "convoca", referencia)


def test_las_capacidades_no_conceden_permisos_ni_aprobaciones_automaticas():
    fichas = {e["id"]: e for e in ESPECIALISTAS if e["id"] in PRIORIDAD_ALTA}
    for ident, ficha in fichas.items():
        texto = " ".join(ficha["permisos"] + ficha["aprobacion"] + ficha["limites"]).lower()
        assert "aprobación humana" in texto or "aprobacion humana" in texto or "socios" in texto, ident
        assert ficha["limites"], ident


def test_el_benchmark_exige_aprobacion_humana_previa_y_parada_segura():
    ficha = next(e for e in ESPECIALISTAS if e["id"] == "performance-benchmarker")
    aprobacion = " ".join(ficha["aprobacion"]).lower()
    procedimiento = " ".join(ficha["procedimiento"]).lower()
    limites = " ".join(ficha["limites"]).lower()
    assert "autorización humana explícita" in aprobacion
    assert "kill switch" in procedimiento
    assert "umbral de parada" in limites
