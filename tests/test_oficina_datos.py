"""Repaso del 24/12: en la base de la oficina escriben invitados y tareas programadas. Lo que llega de ella se repara
o no se enseña (`sano`, en `oficina/index.html`) y lo que se pinta va escapado. Datos inventados."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = (Path(__file__).resolve().parents[1] / "oficina" / "index.html").read_text(encoding="utf-8")
MALO = '"><img src=x onerror=alert(1)>'
con_node = pytest.mark.skipif(shutil.which("node") is None, reason="hace falta node para el código de la página")


def _sano(casos: list) -> list:
    """Ejecuta las mismas líneas que la página sobre `[colección, clave, dato]`."""
    codigo = re.search(r"// <sano>\n(.*?)// </sano>", HTML, re.S).group(1)
    guion = codigo + """
    var K = {agente: function (x) { return ['ceo', 'comj'].indexOf(x) > -1 }, estados: {marcha: 1, preg: 1, hecha: 1},
             formatos: {docx: 1}, sectores: {}};
    var casos = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    console.log(JSON.stringify(casos.map(function (c) { return sano(c[0], c[1], c[2], K) })));"""
    r = subprocess.run(["node", "-e", guion], input=json.dumps(casos), capture_output=True, text=True, check=True,
                       timeout=60)
    return json.loads(r.stdout)


def test_todo_lo_que_llega_de_la_base_pasa_por_la_reparacion():
    assert "S[c]=m" in HTML and "m[d.id]=d.data()" not in HTML
    assert HTML.count("=sanear(") == 2, "la suscripción y lo guardado en el navegador"


def test_ningun_identificador_se_pinta_sin_escapar():
    """`'+t.id+'` dentro de un atributo: con unas comillas en el identificador se colaba código."""
    campos = r"(?:t|r|s|p|m|v|e)\.(?:id|parent|task|lanzado|url)"
    dudosos = re.findall(r"""(?:data-[\w-]+|value|href)="'\+""" + campos + r"\+'", HTML)
    assert dudosos == [], dudosos
    for campo in ("r.h", "t.version", "v.version", "d.version||1", "d.kind", "t.qaRounds"):
        assert not re.search(r">[^<>'\"]*'\+\(?" + re.escape(campo) + r"\)?\+'[^']*<", HTML), campo


@con_node
def test_la_clave_manda_sobre_el_identificador_escrito():
    [t, raro] = _sano([["tasks", "t1", {"id": MALO, "status": "marcha", "text": "x"}],
                       ["tasks", MALO, {"status": "marcha", "text": "x"}]])
    assert t["id"] == "t1" and raro is None


@con_node
def test_un_encargo_raro_no_tumba_la_pagina():
    [t, sin_estado, vacio, lista] = _sano([
        ["tasks", "t1", {"status": "hecha", "agent": "nadie", "title": 7, "log": "no", "hist": {}, "read": [1, MALO],
                         "version": MALO, "ceo": {"objetivo": 3, "confirmado": "no"}, "qa": {"problemas": "no"},
                         "meeting": {"a": "nadie", "b": "ceo"}}],
        ["tasks", "t2", {"status": "constructor", "text": "x"}], ["tasks", "t3", None], ["tasks", "t4", [1]]])
    assert t["agent"] == "ceo" and t["title"] == t["text"] == "7" and t["log"] == t["hist"] == [] and t["read"] == [1]
    assert "version" not in t and t["ceo"] == {"objetivo": "3", "confirmado": []} and t["qa"]["problemas"] == []
    assert "meeting" not in t
    # nunca se da por terminado ni se ejecuta: vuelve a una persona
    assert sin_estado["status"] == "preg" and "no conoce" in sin_estado["question"]
    assert vacio is None and lista is None


@con_node
def test_rutinas_documentos_y_planes():
    ok = {"custom": True, "ag": "comj", "h": "09:00", "days": [1, 9, "2"], "from": "2026-12-01"}
    r = _sano([["routines", "u1", ok], ["routines", "u2", ok | {"h": MALO}], ["routines", "u3", ok | {"days": []}],
               ["routines", "r1", {"active": False}],
               ["docs", "d1", {"url": "javascript:alert(1)", "chars": MALO}],
               ["docs", "d2", {"url": "https://ejemplo.es/a"}],
               ["deliverables", "e1", {"kind": "toString"}], ["deliverables", "e2", {"kind": "docx", "spec": "no"}],
               ["projects", "p1", {"plan": {"encargos": [{"titulo": "A", "depende": [0, 5, "x"]}, "no"]}}]])
    assert r[0]["days"] == [1] and r[1] is None and r[2] is None and r[3] == {"active": False, "id": "r1"}
    assert r[4]["url"] == "" and "chars" not in r[4] and r[5]["url"] == "https://ejemplo.es/a"
    assert r[6] is None and r[7]["spec"] == {} and r[7]["version"] == 1
    assert r[8]["plan"] == {"encargos": [{"titulo": "A", "depende": [0]}], "fases": [], "preguntas": [], "riesgos": []}


@con_node
def test_lo_normal_llega_igual():
    t = {"id": "t1", "status": "marcha", "agent": "comj", "title": "Oferta", "text": "Hazla", "read": [3],
         "log": [{"t": "2026-12-24", "m": "x"}], "version": 2, "ceo": {"objetivo": "o", "confirmado": ["a"]},
         "ext": "programada", "propio": {"a": 1}}
    c = {"list": [{"role": "user", "content": "hola", "task": ""}]}
    assert _sano([["tasks", "t1", t], ["chats", "comj", c]]) == [t, c]
