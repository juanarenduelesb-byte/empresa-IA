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
