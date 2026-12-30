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


def test_no_lleva_lo_que_falta_para_febrero(hecho):
    """Cierre del 30/12: docs/44 dice de cada socio lo que no ha hecho."""
    b = json.loads(hecho)
    assert not [d["p"] for d in b["docs"] if d["p"].startswith("docs/44-")]
    assert [c["h"] for c in b["chunks"] if c["h"] in ("Qué recortaría", "Quién hace qué antes del 08/01")] == []


def test_no_lleva_la_lista_de_datos_reales_ni_el_inventario(hecho):
    """NX3 y NX4: dicen qué falta por firmar, qué no está cerrado y quién lo tiene pendiente."""
    b = json.loads(hecho)
    assert not [d["p"] for d in b["docs"] if d["p"].startswith(("docs/45-", "docs/46-"))]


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


def test_un_documento_que_se_ensena_no_cuenta_lo_de_los_socios(hecho):
    """R4 (28/12): docs/40 y D-059 contaban de quién es la marca y lo que falta por decidir."""
    b = json.loads(hecho)
    assert {"docs/40-esclusa-y-empresa-ia.md", "servicios/hosteleria/README.md"} <= {d["p"] for d in b["docs"]}
    assert "D-059" in {d["id"] for d in b["decisions"]}  # se quita la línea, no el documento
    for x in ("a nombre de Juan", "si uno se va", "por confirmar con Álvaro", "Clientes con contrato"):
        assert x not in hecho, x
    for d in b["decisions"]:
        assert not re.search(r"^- \**Riesgos?\b", d["raw"], re.M) and "Riesgo aceptado" not in d["f"], d["id"]


def test_quitar_lineas_no_se_come_lo_de_al_lado():
    texto = ("# Doc\n\nUno.\n\n## Lo que tienen que decidir los socios\n\nSecreto.\n\n### Detalle\n\nOtro secreto.\n\n"
             "## Sigue\n\nDos.\n- **Precio** que pone Álvaro.\nTres.\n")
    quita = brain_build.lineas_socios("docs/x.md", texto)
    queda = brain_build.sin_lineas(texto, quita)
    assert "ecreto" not in queda and "Álvaro" not in queda
    assert all(x in queda for x in ("Uno.", "## Sigue", "Dos.", "Tres."))
    # Un documento que no es DECISIONS.md conserva sus riesgos: son del oficio, no de los socios
    assert brain_build.lineas_socios("docs/x.md", "- Riesgo: que falle la red.") == []
    assert brain_build.lineas_socios("DECISIONS.md", "- Riesgo: que nadie lo pague.") != []


def test_los_archivos_de_la_pagina_no_nombran_proyectos_privados():
    """La página la descarga entera cualquier invitado, comentarios incluidos. En las fichas de los puestos,
    «competidor» es la palabra corriente del oficio (R16, 29/12/2026); todo lo demás se sigue buscando igual."""
    todo, fichas = brain_build.nombres_reservados(), brain_build.nombres_reservados(salvo=("competidor", "Competidor"))
    assert todo.search("un competidor") and not fichas.search("un competidor")
    assert all(fichas.search(t) for t in brain_build.TEMAS_RESERVADOS if t.lower() != "competidor")
    carpeta = brain_build.os.path.join(brain_build.ROOT, "oficina")
    mal = []
    for n in ("index.html", "oficina.css", "agentes.json", "casos/atalaya.json", *(
            x for x in brain_build.os.listdir(carpeta) if x.endswith(".js"))):
        with open(brain_build.os.path.join(carpeta, n), encoding="utf-8") as fh:
            mal += [f"{n}: {m.group(0)}" for m in (fichas if n == "agentes.json" else todo).finditer(fh.read())]
    assert mal == []
