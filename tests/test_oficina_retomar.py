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


@con_node
def test_lo_programado_y_los_videos_no_los_escribe_un_agente():
    """Repaso R5 (29/12): después de contestar una pregunta del CEO se hacía al momento lo programado para otro día, y
    un vídeo salía como documento. La regla es una sola función, y la usan los dos caminos."""
    funciones = [re.search(rf"^function {n}\(.*?^}}" if n == "destino" else rf"^function {n}\(.*$", HTML, re.S | re.M
                           if n == "destino" else re.M)[0] for n in ("pideMedia", "pideObra", "destino")]
    guion = "\n".join(funciones) + """
    var norm = s => s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, ''), lg = () => {}, fmt = x => x;
    var ag = () => ({dep: 'ing'}), D = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    console.log(JSON.stringify(D.map(t => [destino(t, t.text), t.status, t.tipo || ''])));"""
    casos = [{"text": "Hazme un vídeo inventado", "status": "preg"},
             {"text": "Hazme una automatización para las facturas", "status": "preg"},
             {"text": "Haz un informe", "status": "preg", "when": "2999-01-01T09:00:00Z"},
             {"text": "Haz un informe", "status": "preg", "when": "2020-01-01T09:00:00Z"},
             {"text": "Haz un informe", "status": "preg"}]
    r = subprocess.run(["node", "-e", guion], input=json.dumps(casos), capture_output=True, text=True, check=True,
                       timeout=60)
    assert json.loads(r.stdout) == [[True, "cola", "media"], [True, "cola", "taller"], [True, "prog", ""],
                                    [False, "preg", ""], [False, "preg", ""]]
    assert HTML.count("destino(t,") == 3  # la función, el encargo nuevo y la respuesta a la pregunta


def test_un_encargo_borrado_no_se_vuelve_a_escribir():
    """Repaso R5: si se borraba mientras Calidad lo leía, volvía vacío y con un aviso de estado desconocido."""
    cuerpo = re.search(r"^async function put\(.*?^}", HTML, re.S | re.M)[0]
    assert cuerpo.index("if(col==='tasks'&&!obj.id)return false") < cuerpo.index("S[col][id]=obj")


def test_ningun_boton_comparte_identificador_con_la_pagina():
    """Repaso R5: «Proponer como decisión» se llamaba igual que «Decisiones» del menú. No hacía nada y, después de abrir
    una entrega, el menú proponía decisiones en vez de enseñarlas."""
    fija, codigo = HTML.split("<script>", 1) if HTML.count("<script>") == 1 else (
        re.sub(r"<script\b.*?</script>", "", HTML, flags=re.S), "\n".join(re.findall(r"<script\b.*?</script>", HTML,
                                                                                     re.S)))
    ids = lambda t: re.findall(r'\bid="([A-Za-z][\w-]*)"', t)  # noqa: E731
    fijos = ids(fija)
    assert len(fijos) > 50 and len(fijos) == len(set(fijos))
    assert not set(fijos) & set(ids(codigo))


@con_node
def test_un_aviso_de_la_base_no_deshace_lo_que_se_esta_guardando():
    """Repaso R7: con la conexión lenta llegaba la lista de antes y lo último que se había escrito se perdía."""
    funcion = re.search(r"^var PEND=.*?^function conLoMio\(.*?return m\}$", HTML, re.S | re.M)[0]
    guion = funcion + """
    var S = {tasks: {a: {v: 'mio', _ts: '2'}, b: {v: 'mio', _ts: '1'},
                     c: {v: 'mio', _ts: '9'}, d: {v: 'mio', _ts: '1'}}};
    PEND = {'tasks/a': 1, 'tasks/b': 1, 'tasks/d': 1}; BORRA = {'tasks/e': 1};
    var llega = {a: {v: 'base', _ts: '1'}, b: {v: 'base', _ts: '2'}, c: {v: 'base', _ts: '1'}, e: {v: 'base'}};
    var m = conLoMio('tasks', llega); console.log(JSON.stringify(Object.keys(m).sort().map(k => k + m[k].v)));"""
    r = subprocess.run(["node", "-e", guion], capture_output=True, text=True, check=True, timeout=60)
    # a: lo mío es posterior; b: lo de la base es posterior; c: ya guardado, manda la base; d: aún no ha llegado.
    assert json.loads(r.stdout) == ["amio", "bbase", "cbase", "dmio"]
