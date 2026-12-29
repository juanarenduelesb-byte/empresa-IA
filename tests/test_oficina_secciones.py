"""R6 (29/12): lo que se rompía al usar rutinas, decisiones y documentos subidos. Se ejecutan las mismas líneas que la
página; el recorrido por pantalla, en `tools/ensayo_secciones.mjs`. Todo inventado."""

import io
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
HTML = (RAIZ / "oficina" / "index.html").read_text(encoding="utf-8")
con_node = pytest.mark.skipif(shutil.which("node") is None, reason="hace falta node para el código de la página")


def _node(guion: str, entrada=None):
    r = subprocess.run(["node", "-e", guion], input=json.dumps(entrada), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _horario(expresion: str, frases: list):
    empieza = ("var DN={", "function pad(", "function norm(")
    lineas = [next(x for x in HTML.split("\n") if x.startswith(c)) for c in empieza]
    codigo = "\n".join(lineas) + "\n" + re.search(r"// <horario>\n(.*?)// </horario>", HTML, re.S).group(1)
    return _node(codigo + "var F=JSON.parse(require('fs').readFileSync(0,'utf8'));"
                 f"console.log(JSON.stringify(F.map(function(f){{return {expresion}}})))", frases)


@con_node
def test_una_rutina_se_entiende_como_se_dice():
    """«A las 5 de la tarde» se programaba a las 5:00, y «a las 9 haz…» perdía la hache."""
    casos = {
        "cada lunes a las 9, haz un informe": ([1], "09:00"),
        "cada lunes a las 9 haz un informe": ([1], "09:00"),
        "cada lunes a las 9h haz un informe": ([1], "09:00"),
        "cada lunes a las 9 de la mañana, haz un informe": ([1], "09:00"),
        "Todos los martes, a las 5 de la tarde: haz un informe": ([2], "17:00"),
        "los viernes a las 8 y media de la tarde haz un informe": ([5], "20:30"),
        "cada día a las 17:30 haz un informe": ([0, 1, 2, 3, 4, 5, 6], "17:30"),
        "cada lunes, miércoles y sábados a las 10 menos cuarto, haz un informe": ([1, 3, 6], "09:45"),
        "de lunes a viernes a las 9h30 haz un informe": ([1, 2, 3, 4, 5], "09:30"),
        "cada domingo a las 12 de la noche haz un informe": ([0], "00:00"),
        "cada lunes a la 1 pm haz un informe": ([1], "13:00"),
    }
    assert _horario("parseSched(f)", list(casos)) == [
        {"days": d, "h": h, "task": "haz un informe"} for d, h in casos.values()]


@con_node
def test_entre_semana_es_una_rutina_y_cada_primer_lunes_avisa():
    """R17: las dos se hacían una sola vez, y sin decirlo."""
    assert _horario("parseSched(f)", ["entre semana a las 9, haz un informe"]) == [
        {"days": [1, 2, 3, 4, 5], "h": "09:00", "task": "haz un informe"}]
    frases = ["cada primer lunes a las 9 haz un informe", "entre semana haz un informe",
              "cada primer borrador, a Calidad"]
    assert _horario("sinHora(f)", frases) == [True, True, False]
    assert _horario("parseSched(f)", frases) == [None] * 3


@con_node
def test_lo_que_no_es_una_rutina_no_lo_parece():
    normales = ["Cada día recibimos 50 correos: propón un proceso", "haz un informe a las 9",
                "cada lunes a las 25 haz algo", "cada lunes haz un informe", ""]
    assert _horario("parseSched(f)", normales) == [None] * len(normales)
    frases = ["cada lunes haz un informe", "cada semana, el plan", "haz un informe", "cada lunes a las 9, haz algo"]
    assert _horario("sinHora(f)", frases) == [True, True, False, False]


@con_node
def test_los_dias_se_leen_en_orden():
    assert _horario("diasTxt(f)", [[1, 3, 5], [0, 1], [2], [1, 2, 3, 4, 5]]) == [
        "Cada lunes, miércoles y viernes", "Cada lunes y domingo", "Cada martes", "Cada día laborable"]


def _lee(nombre: str, partes: dict) -> str:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for ruta, texto in partes.items():
            z.writestr(ruta, texto)
    zips = next((RAIZ / "oficina" / "vendor").glob("jszip*.js"))
    guion = f"""global.window=global;global.JSZip=require({json.dumps(str(zips))});
    global.document={{getElementById:function(){{return null}},createElement:function(){{return {{style:{{}}}}}},
      head:{{appendChild:function(){{}}}}}};
    require({json.dumps(str(RAIZ / "oficina" / "entregables.js"))});
    var b=Buffer.from(JSON.parse(require('fs').readFileSync(0,'utf8')),'hex');
    VE.extractText(new File([b],{json.dumps(nombre)})).then(function(r){{console.log(JSON.stringify(r.text))}})"""
    return _node(guion, b.getvalue().hex())


@con_node
def test_un_excel_subido_se_lee_con_sus_columnas_y_sus_fechas():
    """Excel no escribe las celdas vacías y guarda las fechas como un número: se leía 46399 en la columna que no era."""
    texto = _lee("hoja.xlsx", {
        "xl/workbook.xml": '<workbook><sheets><sheet name="Ventas" sheetId="2" r:id="rId2"/>'
                           '<sheet name="Notas" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": '<Relationships><Relationship Id="rId1" Target="worksheets/sheet1.xml"/>'
                                      '<Relationship Id="rId2" Target="/xl/worksheets/sheet2.xml"/></Relationships>',
        "xl/styles.xml": '<styleSheet><numFmts><numFmt numFmtId="164" formatCode="#,##0.00 &quot;día&quot;"/></numFmts>'
                         '<cellXfs count="3"><xf numFmtId="0"/><xf numFmtId="14"/><xf numFmtId="164"/></cellXfs>'
                         '</styleSheet>',
        "xl/worksheets/sheet1.xml": '<worksheet><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Nota</t></is></c>'
                                    '</row></sheetData></worksheet>',
        "xl/worksheets/sheet2.xml": '<worksheet><sheetData><row r="1"><c r="B1" s="1"><v>46399</v></c>'
                                    '<c r="D1" s="2"><v>3</v></c><c r="E1"><f>D1*2</f></c></row>'
                                    '</sheetData></worksheet>',
    })
    assert texto.split("\n") == ["— Hoja: Ventas —", "\t12/01/2027\t\t3\t=D1*2", "— Hoja: Notas —", "Nota"]


@con_node
def test_un_word_subido_conserva_sus_tablas():
    p = "<w:p><w:r><w:t>{}</w:t></w:r></w:p>".format
    fila = "<w:tr>" + "".join(f"<w:tc>{p(x)}</w:tc>" for x in ("Concepto", "12 €")) + "</w:tr>"
    cuerpo = f"<w:p><w:r><w:t>Nombre:</w:t><w:tab/><w:t>Juana</w:t></w:r></w:p><w:tbl>{fila}</w:tbl>{p('Fin')}"
    texto = _lee("d.docx", {"word/document.xml": f"<w:document><w:body>{cuerpo}</w:body></w:document>"})
    assert texto.split("\n") == ["Nombre: Juana", "Concepto | 12 €", "Fin"]


@con_node
def test_una_columna_sin_ancho_se_ajusta_a_lo_que_lleva():
    """Sin ancho indicado se quedaba en el mínimo, y el Excel partía hasta «Concepto»."""
    guion = f"""global.window=global;global.document={{getElementById:function(){{return null}},
      createElement:function(){{return {{style:{{}}}}}},head:{{appendChild:function(){{}}}}}};
    require({json.dumps(str(RAIZ / "oficina" / "entregables.js"))});
    var h=VE.norm('xlsx',{{hojas:[{{columnas:[{{nombre:'Concepto'}},{{nombre:'B',ancho:3}},
      {{nombre:'C',ancho:20}}]}}]}});
    console.log(JSON.stringify(h.hojas[0].columnas.map(function(c){{return c.ancho}})))"""
    assert _node(guion) == [0, 8, 20]


def test_la_oficina_no_propone_un_numero_de_decision_ya_usado(tmp_path):
    """Al cerebro de invitados le faltan decisiones: la oficina iba a proponer D-068, que ya existe."""
    ruta = tmp_path / "invitados.json"
    subprocess.run([sys.executable, "tools/brain_build.py", "--invitados", str(ruta)], cwd=RAIZ, check=True,
                   capture_output=True, timeout=300)
    b = json.loads(ruta.read_text(encoding="utf-8"))
    registro = re.findall(r"^## D-(\d{3})", (RAIZ / "DECISIONS.md").read_text(encoding="utf-8"), re.M)
    assert b["ultima_decision"] == max(map(int, registro))
    assert "BRN.ultima_decision" in HTML[HTML.index("function nextDecId()"):][:120]


@con_node
def test_lo_que_leyo_un_encargo_no_cambia_con_el_cerebro():
    """R8: se guardaba la posición; al publicar otro cerebro, el encargo decía haber leído otros documentos."""
    codigo = HTML[HTML.index("var REFIX=null"):HTML.index("function audOf(id)")]
    guion = "var DOCMAP={a:{p:'docs/a.md'}},BRN={chunks:[{d:'a',h:'Nueva'},{d:'a',h:'Una'}]};" + codigo + """
    var t={read:[0,7],leido:['docs/a.md › Una','docs/ya-no-esta.md › Dos']};
    console.log(JSON.stringify([leidos(t),leidos({read:[0,1]}),nLeidos({read:[0,1]})]))"""
    assert _node(guion) == [[{"n": "docs/a.md › Una", "i": 1}, {"n": "docs/ya-no-esta.md › Dos", "i": -1}], [], 2]


@con_node
def test_se_entienden_mas_formas_de_decir_una_rutina():
    """R14: «cada mañana a las 9» se hacía una sola vez, en el momento, y sin decirlo."""
    todos, laborables = [0, 1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5]
    casos = {
        "cada mañana a las 9, haz un informe": (todos, "09:00"),
        "todas las tardes a las 5 haz un informe": (todos, "17:00"),
        "cada noche a las 10 haz un informe": (todos, "22:00"),
        "diariamente a las 8:15, haz un informe": (todos, "08:15"),
        "los fines de semana a mediodía haz un informe": ([0, 6], "12:00"),
        "de lunes a jueves a las 9 haz un informe": ([1, 2, 3, 4], "09:00"),
        "de sábado a martes a las 9 haz un informe": ([0, 1, 2, 6], "09:00"),
        "cada lunes por la tarde a las 5, haz un informe": ([1], "17:00"),
        "cada lunes a las 12 del mediodía, haz un informe": ([1], "12:00"),
        "de lunes a viernes a las 9, haz un informe": (laborables, "09:00"),
    }
    assert _horario("parseSched(f)", list(casos)) == [
        {"days": d, "h": h, "task": "haz un informe"} for d, h in casos.values()]


@con_node
def test_lo_que_se_hara_una_sola_vez_o_ahora_se_avisa():
    repite = ["haz un informe cada lunes a las 9", "haz un informe todos los viernes a las 5 de la tarde",
              "los lunes haz un informe", "a las 9 cada lunes haz un informe", "cada 15 días haz un informe",
              "el primer lunes de cada mes haz un informe", "cada lunes a las 9 y a las 17 haz un informe",
              "cada lunes a las 9 y los jueves a las 10 haz un informe"]
    assert _horario("[parseSched(f),sinHora(f)]", repite) == [[None, True]] * len(repite)
    otro = ["mañana a las 9 haz un informe", "el lunes a las 9 haz un informe", "el 15 de enero a las 9 haz un informe"]
    assert _horario("[parseSched(f),otroDia(f)]", otro) == [[None, True]] * len(otro)
    nada = ["haz un informe a las 9", "mañana tengo una reunión: haz un guion", "prepara el plan de cada departamento",
            "los clientes que llaman a las 9 son muchos: propón algo", "haz un informe del mes"]
    assert _horario("[parseSched(f),sinHora(f),otroDia(f)]", nada) == [[None, False, False]] * len(nada)
