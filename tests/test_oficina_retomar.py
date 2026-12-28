"""OF1 (28/12/2026): cuándo se retoma solo un encargo de la oficina que se quedó a medias. Son las mismas líneas que
usa la página (`<retoma>`, en `oficina/index.html`). El recorrido entero, en `tools/ensayo_oficina.mjs`. Todo
inventado."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = (Path(__file__).resolve().parents[1] / "oficina" / "index.html").read_text(encoding="utf-8")
AHORA = "2027-01-12T10:00:00Z"
con_node = pytest.mark.skipif(shutil.which("node") is None, reason="hace falta node para el código de la página")


def _node(expresion: str, datos):
    codigo = re.search(r"// <retoma>\n(.*?)// </retoma>", HTML, re.S).group(1)
    guion = codigo + f"""
    var D = JSON.parse(require('fs').readFileSync(0, 'utf8')), AHORA = Date.parse('{AHORA}');
    console.log(JSON.stringify(D.map(function (d) {{ return {expresion} }})));"""
    r = subprocess.run(["node", "-e", guion], input=json.dumps(datos), capture_output=True, text=True, check=True,
                       timeout=60)
    return json.loads(r.stdout)


def _t(**cambios):
    return {"id": "t", "de": "juan", "status": "marcha", "created": "2027-01-12T09:00:00Z",
            "_ts": "2027-01-12T09:30:00Z", "intentos": 1} | cambios


@con_node
def test_cuando_se_retoma():
    casos = [
        (_t(), "ya"), (_t(status="cola", intentos=0), "ya"), (_t(status="revision"), "ya"),
        (_t(status="maqueta"), "ya"),
        (_t(_ts="2027-01-12T09:59:30Z"), "espera"),  # acaba de dar señal
        (_t(status="cola", reintento="2027-01-12T10:05:00Z"), "espera"),
        (_t(status="cola", reintento="2027-01-12T09:55:00Z", _ts="2027-01-12T09:59:59Z"), "ya"),
        (_t(intentos=3), "agotado"),
        (_t(de="alvaro"), "mano"), (_t(de=""), "mano"),
        (_t(created="2026-11-23T08:00:00Z", _ts="2026-11-23T08:00:00Z"), "mano"),
        (_t(status="prog", when="2027-01-12T09:50:00Z"), "ya"), (_t(status="prog", when="2027-01-12T11:00:00Z"), None),
        (_t(status="hecha"), None), (_t(status="preg"), None), (_t(status="rech"), None),
        (_t(ext="programada"), None), (_t(piece=1), None), (_t(apiLectura=1), None),
        (_t(created="nada", _ts="nada"), "mano"),
    ]
    assert _node("colgado(d, AHORA, 'juan')", [c[0] for c in casos]) == [c[1] for c in casos]


@con_node
def test_lo_que_otra_persona_esta_haciendo_no_sale_parado():
    """Repaso R3 (28/12): mientras Claude escribe no se guarda nada; al minuto, los demás lo veían «Parado»."""
    casos = [_t(de="alvaro", _ts="2027-01-12T09:57:00Z"), _t(de="alvaro", _ts="2027-01-12T09:54:00Z"),
             _t(de="", _ts="2027-01-12T09:57:00Z"), _t(_ts="2027-01-12T09:57:00Z")]
    assert _node("colgado(d, AHORA, 'juan')", casos) == ["espera", "mano", "mano", "ya"]


@con_node
def test_la_espera_crece_y_cada_fallo_tiene_su_motivo():
    minutos = _node("esperaMs(d[0], d[1]) / 6e4", [["fallo", 1], ["fallo", 2], ["limite", 1], ["limite", 2]])
    assert minutos == [2, 10, 30, 120]
    codigos = [{"code": "rate_limited"}, {"code": "not_granted"}, {"code": "x"}, None]
    assert _node("motivoDe(d)", codigos) == ["limite", "permiso", "fallo", "fallo"]


def test_lo_que_hace_falta_para_seguir_se_guarda():
    """Si un campo no está en la tabla de `sano`, un dato raro de la base podría tumbar la página."""
    campos = re.search(r"tasks:\{t:'([^']*)'.*?n:'([^']*)'", HTML)
    assert {"de", "para", "extra", "avance", "fallo", "reintento", "parado", "rutina"} <= set(campos[1].split())
    assert "intentos" in campos[2].split()
