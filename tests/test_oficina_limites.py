"""R11 (29/12/2026): lo que hace la oficina cuando algo no cabe en la base (256 KB por documento). Son las mismas líneas
que usa la página (`<cabe>`, en `oficina/index.html`). El resto, en `tools/ensayo_limites.mjs`. Todo inventado."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = (Path(__file__).resolve().parents[1] / "oficina" / "index.html").read_text(encoding="utf-8")
TOPE_BASE = 256 * 1024


@pytest.mark.skipif(shutil.which("node") is None, reason="hace falta node para el código de la página")
def test_lo_que_crece_se_recorta_y_lo_demas_se_dice():
    codigo = re.search(r"// <cabe>\n(.*?)// </cabe>", HTML, re.S).group(1)
    guion = codigo + """
    var D = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    console.log(JSON.stringify(D.map(function (d) { var b = cabe(d[0], d[1]); return [b, d[1]] })));"""
    chat = {"list": [{"role": "assistant", "content": f"{i} " + "é€ " * 1800} for i in range(30)]}
    casos = [["tasks", {"id": "a", "result": "corto", "log": []}], ["chats", chat],
             ["tasks", {"id": "b", "result": "ñ" * 200_000, "log": []}], ["tasks", {"id": "c", "text": "x" * 300_000}],
             ["deliverables", {"id": "d", "spec": {"t": "x" * 300_000}}]]
    r = subprocess.run(["node", "-e", guion], input=json.dumps(casos), capture_output=True, text=True, check=True,
                       timeout=60)
    normal, chats, larga, texto, archivo = json.loads(r.stdout)
    assert normal == [True, casos[0][1]]
    assert chats[0] and chats[1]["list"][-1]["content"].startswith("29 ") and 15 < len(chats[1]["list"]) < 30
    assert larga[0] and larga[1]["result"].endswith("Pídela en dos encargos.]")
    for x in (chats[1], larga[1]):
        assert len(json.dumps(x, ensure_ascii=False).encode()) < TOPE_BASE
    # Lo que escribió una persona y un archivo no se recortan a escondidas: no se guardan y se avisa.
    assert not texto[0] and len(texto[1]["text"]) == 300_000 and not archivo[0]


@pytest.mark.skipif(shutil.which("node") is None, reason="hace falta node para el código de la página")
def test_un_texto_largo_se_parte_sin_perder_nada_y_un_cambio_deja_lo_demas_igual():
    codigo = re.search(r"// <largo>\n(.*?)// </largo>", HTML, re.S).group(1)
    guion = codigo + """
    var D = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    console.log(JSON.stringify({ t: D.textos.map(function (x) { return trozos(x, 1000) }),
      c: D.cambios.map(function (c) { return aplicaCambios(D.doc, c) }) }));"""
    def sec(t):
        return {"titulo": t, "bloques": [{"tipo": "parrafo", "texto": t}]}
    doc = {"titulo": "Doc", "resumen": "r", "secciones": [sec("a"), sec("b"), sec("c")], "fuentes": []}
    textos = ["## Uno\n\n" + "palabra " * 90 + "\n## Dos\n\n" + "\n\n".join(f"párrafo {i} " * 20 for i in range(12)),
              "x" * 3500, "corto", "| a | b |\n" * 400]
    cambios = [{"cambian": [{"n": 1, "seccion": sec("B")}]}, {"cambian": [{"n": 0, "seccion": None}]},
               {"nuevas": [{"despues_de": -1, "seccion": sec("0")}, {"despues_de": 2, "seccion": sec("d")}]},
               {"titulo": "Otro"}, {}, "no", {"cambian": [{"n": 9, "seccion": sec("z")}]}, {"cambian": [{"n": 0}]}]
    r = subprocess.run(["node", "-e", guion], input=json.dumps({"textos": textos, "doc": doc, "cambios": cambios}),
                       capture_output=True, text=True, check=True, timeout=60)
    sale = json.loads(r.stdout)
    for texto, partes in zip(textos, sale["t"], strict=True):
        assert max(map(len, partes)) <= 1000
        assert re.sub(r"\s", "", "".join(partes)) == re.sub(r"\s", "", texto)
    titulos = [c and [x["titulo"] for x in c["secciones"]] for c in sale["c"]]
    # Una respuesta que no se entiende no cambia nada: el documento bueno se queda.
    assert titulos == [["a", "B", "c"], ["b", "c"], ["0", "a", "b", "c", "d"], ["a", "b", "c"], None, None, None, None]
    assert sale["c"][3]["titulo"] == "Otro"


@pytest.mark.skipif(shutil.which("node") is None, reason="hace falta node para el código de la página")
def test_una_tabla_partida_lleva_su_cabecera_y_al_corregir_no_se_corta_la_entrega():
    """R15: una fila partida no se puede leer, y una tabla ancha en vertical partía hasta las palabras."""
    codigo = re.search(r"// <largo>\n(.*?)// </largo>", HTML, re.S).group(1)
    cabe = re.search(r"// <cabe>\n(.*?)// </cabe>", HTML, re.S).group(1)
    entregables = (Path(__file__).resolve().parents[1] / "oficina/entregables.js").read_text(encoding="utf-8")
    en_dos = re.search(r"    function enDos\(b\) \{\n.*?\n    \}\n", entregables, re.S).group(0)
    guion = codigo + cabe + en_dos + """
    var tabla = '| Código | Dato |\\n|---|---|\\n', filas = [];
    for (var i = 0; i < 300; i++) filas.push('| F' + i + ' | dato inventado |');
    var o = { extra: 'BORRADOR ANTERIOR:\\n' + 'ñ'.repeat(6e4) + '\\n\\nCORRECCIÓN DEL SOCIO: más corto',
      result: 'ñ'.repeat(8e4) };
    var cabia = cabe('tasks', o), ancha = { cabecera: ['a','b','c','d','e','f','g'],
      filas: [['1','2','3','4','5','6','7']] };
    console.log(JSON.stringify({ partes: trozos('## Lista\\n\\n' + tabla + filas.join('\\n'), 1000), cabia: cabia,
      entrega: o.result.length, extra: o.extra.slice(-40), dos: enDos(ancha),
      una: enDos({ cabecera: ['a'], filas: [['1']] }) }));"""
    r = subprocess.run(["node", "-e", guion], capture_output=True, text=True, check=True, timeout=60)
    sale = json.loads(r.stdout)
    con_filas = [p for p in sale["partes"] if "| F" in p]
    assert len(con_filas) > 5 and all("| Código | Dato |\n|---|---|\n" in p for p in con_filas)
    lineas = [x for p in con_filas for x in p.split("\n") if x.startswith("| F")]
    assert lineas == [f"| F{i} | dato inventado |" for i in range(300)]
    assert max(map(len, sale["partes"])) <= 1000
    assert sale["cabia"] and sale["entrega"] == 80000 and sale["extra"].endswith("CORRECCIÓN DEL SOCIO: más corto")
    assert sale["dos"] == [[["a", "b", "c", "d"], [["1", "2", "3", "4"]]],
                           [["a", "e", "f", "g"], [["1", "5", "6", "7"]]]]
    assert sale["una"] == [[["a"], [["1"]]]]
