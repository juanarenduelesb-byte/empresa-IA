"""EN2 (28/12): lo que hacía flojas las entregas de la oficina, visto con diez encargos de principio a fin.
Se ejecutan las mismas líneas que la página. Datos inventados."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
HTML = (RAIZ / "oficina" / "index.html").read_text(encoding="utf-8")
ENTREGABLES = RAIZ / "oficina" / "entregables.js"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="hace falta node para el código de la página")


def _node(guion: str, entrada=None):
    r = subprocess.run(["node", "-e", guion], input=json.dumps(entrada), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _trozo(nombre: str) -> str:
    return re.search(rf"// <{nombre}>\n(.*?)// </{nombre}>", HTML, re.S).group(1)


def _lineas(*comienzos: str) -> str:
    return "\n".join(next(x for x in HTML.split("\n") if x.startswith(c)) for c in comienzos)


def test_el_agente_sabe_que_dia_es_y_en_que_semana_del_plan():
    """El 28/12 «Planificar la semana» salió para la semana del 23 al 29 de noviembre."""
    guion = _lineas("var PLAN=", "var FEST=", "function iso(") + _trozo("hoy") + """
    console.log(JSON.stringify(['2026-12-28T10:00:00','2027-01-03T10:00:00','2027-02-14T10:00:00','2027-02-15T10:00:00']
      .map(function(x){return hoyTxt(new Date(x))})))"""
    lunes, domingo, ultimo, clientes = _node(guion)
    assert "28 de diciembre de 2026" in lunes and "S6" in lunes
    assert "Lunes: 28/12, 04/01, 11/01" in lunes and "01/01 Año Nuevo" in lunes and "06/01 Reyes" in lunes
    assert "S6" in domingo and "S12" in ultimo and "fase de clientes" in clientes
    for f in ("agentContext(a,brain){", "async function route(", "async function layoutSpec("):
        assert "hoyTxt()" in HTML[HTML.index(f):HTML.index(f) + 700], f


@pytest.fixture(scope="module")
def invitados(tmp_path_factory):
    """El cerebro que se publica: lo que un agente puede leer de verdad."""
    ruta = tmp_path_factory.mktemp("cerebro") / "invitados.json"
    subprocess.run([sys.executable, "tools/brain_build.py", "--invitados", str(ruta)], cwd=RAIZ, check=True,
                   capture_output=True, timeout=300)
    return ruta


def _lee(ruta, preguntas: list) -> list:
    codigo = HTML[HTML.index("var BRN=null,IDX=null"):HTML.index("function audOf(id)")]
    return _node("var DOCS,LINKS;" + codigo + f"""
    loadBrain(JSON.parse(require('fs').readFileSync({json.dumps(str(ruta))},'utf8')));
    var P=JSON.parse(require('fs').readFileSync(0,'utf8'));
    console.log(JSON.stringify(P.map(function(q){{var b=brainFor(q,6,9000);
      return {{h:b.refs.map(function(i){{return BRN.chunks[i].h}}),t:b.txt}}}})))""", preguntas)


def test_quien_pregunta_por_una_norma_recibe_la_vigente(invitados):
    """El informe de Verifactu daba el plazo de 2027: nadie le había enseñado el aplazamiento que ya estaba leído."""
    taller, ia, asterisco = _lee(invitados, [
        "Prepárame un informe de dos páginas sobre cómo está la obligación de facturar con Verifactu para un taller",
        "Hazme un resumen de una página del Reglamento europeo de IA para el dueño de una empresa",
        "¿desde cuándo es obligatorio VERI*FACTU?"])
    for r in (taller, asterisco):
        assert "VERIFACTU-RDL43" in r["h"] and "06/10/2028" in r["t"]
    assert {"RIA-2024-1689", "UE-RIA-OMNIBUS", "RIA-ART4-ALFABETIZACION"} <= set(ia["h"])


def test_las_normas_fijas_existen_en_el_cerebro_publicado(invitados):
    ids = set(re.findall(r"'([A-Z0-9-]{5,})'", _lineas("var NORMAS=")))
    hay = {c["h"] for c in json.loads(invitados.read_text(encoding="utf-8"))["chunks"]}
    assert len(ids) > 5 and ids <= hay, ids - hay


def test_una_guia_no_llega_solo_con_la_cabecera(invitados):
    [r] = _lee(invitados, ["Escribe el guion de una demo de diez minutos del programa de peluquería para una dueña"])
    assert r["h"][0] == "Guía de uso · Peluquería" and r["t"].index("### ") < 1500


def test_las_dos_lineas_para_el_socio_no_van_en_la_entrega():
    guion = _trozo("pie") + "console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf8')).map(sinPie)))"
    texto = "Hola, Ana:\n\n¿Nos vemos el lunes? Son **treinta minutos**"
    pie = "Usado del cerebro: docs/a.md\nNecesita aprobación: nada."
    negrita = "\n\n**Usado del cerebro:** docs/a.md\n**Necesita aprobación:** nada."
    suelta = texto + "\n\n- Necesita aprobación: el precio"
    a, b, c, d = _node(guion, [texto + "\n\n---\n\n" + pie, texto + negrita, texto, suelta])
    assert a == {"t": texto, "pie": pie} and b == {"t": texto, "pie": pie}
    assert c == {"t": texto, "pie": ""} and d["t"] == texto and d["pie"].endswith("el precio")


def _ve(expresion: str):
    codigo = ENTREGABLES.read_text(encoding="utf-8")
    return _node("var window={};" + codigo + f";console.log(JSON.stringify({expresion}))")


def test_la_palabra_todo_no_es_texto_de_relleno():
    doc = "{{titulo:'A',secciones:[{{titulo:'B',bloques:[{{tipo:'parrafo',texto:{}}}]}}]}}"
    assert _ve("window.VE.revisa('docx'," + doc.format("'Todo el equipo revisa todo.'") + ")") == []
    for malo in ("'TODO: escribir esto'", "'[TODO]'", "'Lorem ipsum dolor'"):
        assert _ve("window.VE.revisa('docx'," + doc.format(malo) + ")"), malo


def test_las_fuentes_del_archivo_no_llevan_rutas_nuestras():
    r = _ve("window.VE.norm('docx',{fuentes:['docs/39-proceso.md › 2','[knowledge/identidad/voz.md]','RD 1007/2023']})")
    assert r["fuentes"] == ["RD 1007/2023"]


def test_no_se_suma_el_numero_de_fila():
    patron = re.search(r"var SIN_SUMA = (/.*/i);", ENTREGABLES.read_text(encoding="utf-8")).group(1)
    sin = ["Nº", "N.º", "#", "Año", "Semana", "Precio unitario", "Tarifa por hora"]
    con = ["Previsto", "Horas", "Unidades", "Importe"]
    dice = _node(f"console.log(JSON.stringify({json.dumps(sin + con)}.map(function(x){{return {patron}.test(x)}})))")
    assert dice == [True] * len(sin) + [False] * len(con)
