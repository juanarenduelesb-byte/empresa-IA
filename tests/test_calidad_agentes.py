"""Calidad mínima de los puestos de la oficina (fase 1 del mandato de agentes, docs/32, D-026 aprobada).

Cada puesto activo (veredicto «mantener» en tools/org_data/auditoria.py) marcado revision="fase-1" cumple
la rúbrica de diez dimensiones: especialización, diferenciación, metodología, entregables, calidad, seguridad,
trazabilidad, colaboración, integración y mantenibilidad. Estas pruebas no se relajan para que pasen: si un puesto no
llega, se completa el puesto.
"""

import os
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "tools"))

from org_data import agentes as A  # noqa: E402
from org_data import auditoria as AU  # noqa: E402
from org_data import especialistas as E  # noqa: E402
from org_data import habilidades as H  # noqa: E402

AG = {a["id"]: a for a in A.AGENTES}
ESP = {e["id"]: e for e in E.ESPECIALISTAS}
HAB = {h["id"] for h in H.HABILIDADES}
ACTIVOS = {i for i, v in AU.AGENTES.items() if v["veredicto"] == "mantener"}
REVISADOS = [a for a in A.AGENTES if a["revision"] == "fase-1"]
DESTINOS_HUMANOS = {"socios", "socio", "Juan", "Álvaro"}


def test_hay_al_menos_un_puesto_revisado():
    assert REVISADOS, "La fase 1 empieza por el CEO como puesto modelo"


def test_solo_se_revisan_puestos_activos():
    fuera = [a["id"] for a in REVISADOS if a["id"] not in ACTIVOS]
    assert not fuera, f"Puestos fusionados o retirados (D-026) no se revisan como activos: {fuera}"


@pytest.fixture(params=[a["id"] for a in REVISADOS])
def p(request):
    return AG[request.param]


def test_especializacion(p):
    assert p["mision"] and p["nivel"] and len(p["estilo"]) >= 80
    assert len(p["responsabilidades"]) >= 4
    assert len(p["entradas"]) >= 3
    assert len(p["no_hace"]) >= 3, "Cada puesto dice qué no le corresponde"


def test_metodologia(p):
    assert len(p["procedimiento"]) >= 5
    assert len(p["metodologias"]) >= 2
    for m in p["metodologias"]:
        assert len(m) == 3 and all(m), f"Metodología incompleta (nombre, cuándo, cómo): {m}"


def test_entregables_con_plantilla(p):
    nombres = {pl["entregable"] for pl in p["plantillas"]}
    assert set(p["entregables"]) == nombres, "Cada entregable tiene su plantilla y cada plantilla es un entregable"
    for pl in p["plantillas"]:
        assert len(pl["apartados"]) >= 3, f"{pl['entregable']}: pocos apartados"
        assert len(pl["aceptacion"]) >= 40, f"{pl['entregable']}: criterio de aceptación vacío o vago"


def test_calidad_y_metricas(p):
    assert len(p["criterio"]) >= 2 and len(p["errores"]) >= 3
    assert len(p["metricas"]) >= 2
    for nombre, como, umbral in p["metricas"]:
        assert nombre and como and umbral, "Cada métrica dice cómo se mide y su umbral (o quién lo fija)"


def test_seguridad_sin_ampliar_permisos(p):
    assert len(p["limites"]) >= 3
    assert p["permisos"] and p["herramientas"]
    permitidos = {x for e in p["especialista"] for x in ESP[e]["permisos"]}
    herramientas = {x for e in p["especialista"] for x in ESP[e]["herramientas"]}
    sobran = set(p["permisos"]) - permitidos
    assert not sobran, f"Permisos que no están en su ficha de conocimiento: {sobran}"
    sobran = set(p["herramientas"]) - herramientas
    assert not sobran, f"Herramientas no autorizadas: {sobran}"


def test_incertidumbre_y_casos(p):
    assert len(p["incertidumbre"]) >= 2
    assert len(p["casos"]) >= 3
    for situacion, respuesta in p["casos"]:
        assert len(situacion) >= 20 and len(respuesta) >= 30


def test_colaboracion_y_escalado(p):
    assert len(p["colabora"]) >= 3
    for c, motivo in p["colabora"]:
        assert c in AG and motivo
        assert c in ACTIVOS, f"Colabora con un puesto fusionado o retirado (D-026): {c}"
    assert len(p["escalado"]) >= 2
    destinos = set()
    for disparador, a_quien, entrega in p["escalado"]:
        assert disparador and entrega
        existe = a_quien in DESTINOS_HUMANOS or (a_quien in AG and a_quien in ACTIVOS)
        assert existe, f"Escala a quien no existe: {a_quien}"
        destinos.add(a_quien)
    assert destinos & DESTINOS_HUMANOS, "Todo puesto tiene al menos un escalado a los socios"


def test_integracion_y_trazabilidad(p):
    assert p["especialista"] and all(e in ESP for e in p["especialista"])
    assert p["habilidades"] and all(h in HAB for h in p["habilidades"])
    assert AU.AGENTES[p["id"]]["procesos"], "Un puesto activo sirve al menos a un proceso"


def test_diferenciacion_sin_texto_copiado():
    vistos = {}
    for a in REVISADOS:
        for campo in ("estilo", "no_hace", "entradas", "casos", "incertidumbre"):
            valores = [a[campo]] if isinstance(a[campo], str) else [str(x) for x in a[campo]]
            for v in valores:
                clave = (campo, v.strip().lower())
                assert clave not in vistos, f"{a['id']} repite literalmente un texto de {vistos[clave]} en «{campo}»"
                vistos[clave] = a["id"]


def test_ceo_limitado_por_d006():
    ceo = AG["ceo"]
    texto = " ".join(ceo["reglas"] + ceo["no_hace"] + ceo["limites"])
    assert "D-006" in texto
    assert "No aprueba sus propias acciones." in ceo["limites"]
    for x in ceo["permisos"]:
        assert "credencial" not in x.lower() or x.startswith("Nunca"), "El CEO no tiene permisos sobre credenciales"
    assert all(a_quien in DESTINOS_HUMANOS for d, a_quien, e in ceo["escalado"] if "externa" in d or "contractual" in d)


def test_cierre_fase_1_todos_los_activos_revisados():
    """F8 (docs/33): la fase 1 se cierra con todos los puestos activos de D-026 revisados con la rúbrica."""
    faltan = sorted(ACTIVOS - {a["id"] for a in REVISADOS})
    assert not faltan, f"Puestos activos sin revisar en la fase 1: {faltan}"
