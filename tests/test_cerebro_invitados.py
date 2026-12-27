"""O1: el cerebro para invitados no enseña lo de los socios, el dinero, las empresas reales ni los exámenes."""

import json
import re

import brain_build
import pytest


@pytest.fixture(scope="module")
def hecho(tmp_path_factory):
    d = tmp_path_factory.mktemp("cerebro") / "invitados.json"
    informe = brain_build.os.path.join(brain_build.ROOT, "knowledge", "grafo", "INFORME.md")
    antes = open(informe, encoding="utf-8").read()
    brain_build.main(str(d), invitados=True)
    assert open(informe, encoding="utf-8").read() == antes  # no toca el grafo de los socios
    return d.read_text(encoding="utf-8")


def test_no_lleva_documentos_privados_ni_por_el_grafo(hecho):
    b = json.loads(hecho)
    rutas = {d["p"] for d in b["docs"]}
    assert len(rutas) > 200 and "docs/39-proceso-referencia.md" in rutas  # sirve para algo
    for carpeta in ("governance/", "negocio/", "knowledge/estudios/", "processes/examenes-puestos/", "docs/21-",
                    "docs/37-"):
        assert not [r for r in rutas if r.startswith(carpeta)], carpeta
        assert not re.search(rf'"{carpeta}[^" ]*\.md"', hecho), f"queda un nodo del grafo de {carpeta}"
    assert b["pending"] == [] and brain_build.fugas(b) == []


def test_no_cuenta_como_va_la_empresa_ni_lo_que_deciden_los_socios(hecho):
    """Repaso R3 (27/12): salían el diagnóstico de la empresa y la tabla «Decisiones pendientes» entera."""
    b = json.loads(hecho)
    rutas = {d["p"] for d in b["docs"]}
    assert not {r for r in rutas if r.startswith(("docs/00-", "docs/10-", "docs/38-"))}
    assert not [c for c in b["chunks"] if c["h"].startswith("Decisiones pendientes")]
    frases = ("0 ingresos", "sociedad sin constituir", "Acuerdo entre socios", "| Forma jurídica y facturación |",
              "Precio del diagnóstico y del piloto")
    assert [f for f in frases if f in hecho] == []  # en lista: comparar con el texto entero cuelga a pytest si falla


def test_no_nombra_a_ninguna_empresa_del_estudio(hecho):
    reservado = brain_build.nombres_reservados()
    assert reservado.pattern.count("|") > 80  # las 75 empresas y los temas: si el estudio se mueve, esto avisa
    assert reservado.search(json.dumps(json.loads(hecho), ensure_ascii=False)) is None


@pytest.mark.parametrize("cuela, dice", [
    (lambda b: b["docs"].append({"id": "x", "p": "negocio/README.md"}), "documento negocio"),
    (lambda b: b["chunks"].append({"d": "d00", "h": "Nota", "t": "Lo dice Saasophy en su web"}), "nombra"),
    (lambda b: b["graph"].setdefault("nodos", []).append(["A&M"]), "nombra"),
    (lambda b: b["chunks"].append({"d": "d00", "h": "Copiado", "t": next(
        f for f in brain_build._frases(open(brain_build.os.path.join(
            brain_build.ROOT, "governance/socios/02-acuerdo-de-socios-puntos.md"), encoding="utf-8").read())
        if not brain_build.nombres_reservados().search(f))}), "copia de governance/socios"),
])
def test_si_algo_se_cuela_no_se_guarda(hecho, tmp_path, monkeypatch, cuela, dice):
    b = json.loads(hecho)
    cuela(b)
    assert any(dice in x for x in brain_build.fugas(b))
    monkeypatch.setattr(brain_build, "fugas", lambda out: ["algo"])
    with pytest.raises(SystemExit, match="No se guarda"):
        brain_build.main(str(tmp_path / "no.json"), invitados=True)
    assert not (tmp_path / "no.json").exists()


def test_no_puede_pisar_el_cerebro_de_los_socios():
    with pytest.raises(SystemExit, match="otra ruta"):
        brain_build.main("oficina/brain.json" if brain_build.os.getcwd() == brain_build.ROOT else
                         brain_build.os.path.join(brain_build.ROOT, "oficina", "brain.json"), invitados=True)
