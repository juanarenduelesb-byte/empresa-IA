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
    for r in (taller, asterisco, *_lee(invitados, ["plazo de veri factu", "¿y Veri-Factu para un bar?"])):
        assert "VERIFACTU-RDL43" in r["h"] and "06/10/2028" in r["t"]
    assert {"RIA-2024-1689", "UE-RIA-OMNIBUS", "RIA-ART4-ALFABETIZACION"} <= set(ia["h"])


def test_cada_norma_nombrada_trae_al_menos_su_ficha(invitados):
    varias, ley = _lee(invitados, ["Compara Verifactu, factura electrónica, RGPD, DORA y NIS2",
                                   "qué dice la ley de inteligencia artificial"])
    assert {"VERIFACTU-RDL43", "FACTURA-B2B", "RGPD-2016-679", "DORA-2022-2554", "NIS2-ES"} <= set(varias["h"])
    assert "UE-RIA-OMNIBUS" in ley["h"]


def test_pedir_una_propuesta_trae_la_plantilla_de_propuesta(invitados):
    [r] = _lee(invitados, ["Escribe una propuesta comercial para una correduría"])
    assert "propuesta" in r["t"][:4000].lower()


def test_las_normas_fijas_existen_en_el_cerebro_publicado(invitados):
    ids = set(re.findall(r"'([A-Z0-9-]{5,})'", _lineas("var NORMAS=")))
    hay = {c["h"] for c in json.loads(invitados.read_text(encoding="utf-8"))["chunks"]}
    assert len(ids) > 5 and ids <= hay, ids - hay


def test_una_guia_no_llega_solo_con_la_cabecera(invitados):
    [r] = _lee(invitados, ["Escribe el guion de una demo de diez minutos del programa de peluquería para una dueña"])
    assert r["h"][0] == "Guía de uso · Peluquería" and r["t"].index("### ") < 1500


def _pies(textos: list) -> list:
    guion = "console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf8')).map(sinPie)))"
    return _node(_trozo("pie") + guion, textos)


TEXTO = "Hola, Ana:\n\n¿Nos vemos el lunes? Son **treinta minutos**"
PIE = "Usado del cerebro: docs/a.md\nNecesita aprobación: nada."


@pytest.mark.parametrize("cola", [
    "\n\n" + PIE, "\n\n---\n\n" + PIE, "\n\n**Usado del cerebro:** docs/a.md\n**Necesita aprobación:** nada.",
    "\n\n## Usado del cerebro: docs/a.md\n### Necesita aprobación: nada.",
    "\n\nUsado del cerebro (rutas):\n- docs/a.md › Uno\n- docs/b.md\n\nNecesita aprobación:\n- el precio\n- el plazo",
    "\n\n- Necesita aprobación: el precio", "\n\nUsado del cerebro:\n" + "- docs/ruta-larga.md › Apartado\n" * 120
    + "\nNecesita aprobación: nada"])
def test_las_dos_lineas_para_el_socio_no_van_en_la_entrega(cola):
    [r] = _pies([TEXTO + cola])
    assert r["t"] == TEXTO and "Necesita aprobación" in r["pie"]


def test_quitar_el_pie_no_se_come_trabajo():
    """Revisión del 28/12: cortaba en la primera aparición y se perdía hasta la conclusión."""
    paso = "## Reglas\n\n- Pago menor: automático\n- Necesita aprobación: pagos de más de 500 €\n- Rechazado: vuelve"
    fin = "\n\n## Conclusión\n\nEmpezar el lunes."
    anexo = "## Anexo\n\nTabla de pagos."
    con_pie, sin_pie, con_anexo, nada, vacio = _pies([
        paso + fin + "\n\n" + PIE, paso + fin, TEXTO + "\n\n" + PIE + "\n\n" + anexo, TEXTO, ""])
    assert con_pie == {"t": paso + fin, "pie": PIE}
    assert sin_pie == {"t": paso + fin, "pie": ""}
    assert con_anexo == {"t": TEXTO + "\n\n" + anexo, "pie": PIE}
    assert nada == {"t": TEXTO, "pie": ""} and vacio == {"t": "", "pie": ""}


def test_en_equipo_cada_pieza_llega_al_jefe_sin_su_pie():
    equipo = HTML[HTML.index("async function teamWork("):HTML.index("async function meetingWork(")]
    assert equipo.count("sinPie(") == 2 and "## Piezas del equipo" not in equipo


def _ve(expresion: str):
    codigo = ENTREGABLES.read_text(encoding="utf-8")
    return _node("var window={};" + codigo + f";console.log(JSON.stringify({expresion}))")


def test_la_palabra_todo_no_es_texto_de_relleno():
    doc = "{{titulo:'A',secciones:[{{titulo:'B',bloques:[{{tipo:'parrafo',texto:{}}}]}}]}}"
    assert _ve("window.VE.revisa('docx'," + doc.format("'Todo el equipo revisa todo.'") + ")") == []
    for malo in ("'TODO: escribir esto'", "'[TODO]'", "'Lorem ipsum dolor'"):
        assert _ve("window.VE.revisa('docx'," + doc.format(malo) + ")"), malo


def test_las_fuentes_del_archivo_no_llevan_rutas_nuestras():
    entra = ["docs/39-proceso.md › 2", "[knowledge/identidad/voz.md]", "D-011", "DECISIONS.md › D-011", "RD 1007/2023",
             "Reglamento (UE) 2022/2554 (DORA), visto en knowledge/fuentes/registro.md", "INE, fichero 2852.csv",
             "docs.python.org: guía oficial", "Negocio y empresa: INE 2025"]
    r = _ve(f"window.VE.norm('docx',{{fuentes:{json.dumps(entra)}}})")
    assert r["fuentes"] == ["RD 1007/2023", "Reglamento (UE) 2022/2554 (DORA)", *entra[6:]]


def _sumables(nombres: list, tipo: str) -> list:
    cols = json.dumps([{"nombre": n, "tipo": tipo} for n in nombres])
    return _ve(f"(function(){{var h={{nombre:'H',columnas:{cols},filas:[[1]]}};"
               "return h.columnas.map(function(c,i){return window.VE.sumable(h,i)})})()")


def test_no_se_suma_el_numero_de_fila_y_si_el_dinero():
    assert not any(_sumables(["Nº", "N.º", "#", "Año", "Semana", "Tarifa por hora", "Plazo de entrega"], "numero"))
    assert not any(_sumables(["Precio unitario", "Tarifa €/h", "Coste por persona"], "euros"))
    assert all(_sumables(["Inversión en social media (€)", "Gasto en medianas empresas", "Importe/hito", "Plazo 1 (€)",
                          "Importe intermediarios"], "euros"))
    assert all(_sumables(["Puntos", "Horas", "Horas a media jornada", "Unidades"], "numero"))


def test_si_una_formula_cita_el_total_la_columna_lo_lleva():
    r = _ve("""(function(){var h={nombre:'Notas',columnas:[{nombre:'Criterio',tipo:'texto'},
      {nombre:'Prioridad',tipo:'numero'},{nombre:'Peso',tipo:'porcentaje'}],filas:[['Precio',40,'=B5/B$7'],['Plazo',60,'=B6/B$7']]},
      otra={nombre:'Resumen',columnas:[{nombre:'X',tipo:'numero'}],filas:[["='Notas'!B7"]]},
      sola={nombre:'Notas',columnas:h.columnas,filas:[['Precio',40,'=B5/2'],['Plazo',60,'=B6/2']]};
      return [window.VE.sumable(h,1,[h]),window.VE.sumable(sola,1,[sola,otra]),window.VE.sumable(sola,1,[sola])]})()""")
    assert r == [True, True, False]


# ---- Repaso R2 (28/12): lo que se rompía al intentarlo a propósito.
def test_una_direccion_web_de_las_fuentes_llega_entera():
    entra = ["AESIA, https://aesia.digital.gob.es/es/docs/guia.pdf (2026)", "https://www.w3.org/tools/validator",
             "https://www.boe.es/buscar/act.php?id=X, visto en knowledge/fuentes/registro.md"]
    r = _ve(f"window.VE.norm('docx',{{fuentes:{json.dumps(entra)}}})")
    assert r["fuentes"] == [*entra[:2], "https://www.boe.es/buscar/act.php?id=X"]


def test_metodo_en_mayusculas_no_es_texto_de_relleno():
    r = _ve("['MÉTODO: tres pasos','TODO: escribir'].map(function(t){return window.VE.revisa('docx',"
            "window.VE.norm('docx',{resumen:t})).join(' ').indexOf('relleno')>=0})")
    assert r == [False, True]


def test_una_respuesta_muy_corta_tambien_sale_sin_el_pie():
    [r] = _pies(["El lunes 4/01.\n\n" + PIE])
    assert r == {"t": "El lunes 4/01.", "pie": PIE}


def test_un_importe_con_formula_cabe_en_su_columna():
    """Salía «###» al abrir: la anchura se medía con el texto de la fórmula."""
    js = ENTREGABLES.read_text(encoding="utf-8")
    ancho = re.search(r"\.width = (Math\.max\(\{ euros.*?\));\n", js).group(1)
    casos = [("euros", 0, 4), ("euros", 8, 4), ("texto", 8, 4), ("texto", 0, 90), ("numero", 0, 2)]
    r = _node("var F=function(t,a,maxLen){var c={tipo:t,ancho:a};return " + ancho + "};"
              "console.log(JSON.stringify(" + json.dumps(casos) + ".map(function(x){return F(x[0],x[1],x[2])})))")
    assert r == [15, 15, 8, 50, 11]


# ---- NV1 (29/12): los siete puestos nuevos y los cuatro encargos hechos con Juan delante.
def _equipo(ids: list) -> list:
    codigo = HTML[HTML.index("function equipoDe(a){"):HTML.index("async function teamWork(")]
    return _node("""var A=[['ceo','dir',1],['pmo','dir',0],['comj','com',1],['prop','com',0],['cont','com',0],
      ['calj','cal',1],['leg','cal',0],
      ['seg','sect',1],['sal','sect',0],['logi','sect',0]].map(function(x){return {id:x[0],dep:x[1],lead:!!x[2]}});
      function asignable(id){return id!=='cont'}""" + codigo + """
      console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf8')).map(function(id){
        var e=equipoDe(A.find(function(x){return x.id===id}));
        return [e.jefe.id,e.team.map(function(x){return x.id})]})))""", ids)


def test_en_equipo_firma_el_experto_del_sector_y_no_otro_sector():
    """Un encargo de una clínica lo coordinó y firmó «Seguros», aunque el CEO se lo había dado a sanidad."""
    sal, prop = _equipo(["sal", "prop"])
    assert sal[0] == "sal" and "seg" not in sal[1] and "logi" not in sal[1] and {"sal", "comj", "leg"} <= set(sal[1])
    assert not {"ceo", "calj", "cont"} & set(sal[1])
    assert prop == ["comj", ["comj", "prop"]]


def _respaldo(entrega: str, material: str) -> str:
    return _node(_trozo("respaldo") + "var x=JSON.parse(require('fs').readFileSync(0,'utf8'));"
                 "console.log(JSON.stringify(respaldo(x[0],x[1])))", [entrega, material])


def test_calidad_ve_las_normas_que_el_puesto_tenia_delante():
    """Tachó de «citadas de memoria» leyes que sí se le habían dado."""
    material = "- Ley 41/2002, art. 17.1: se guarda cinco años.\n- Horario del bar.\n- Ley 15/2009, art. 60.1."
    r = _respaldo("Según la Ley 41/2002 (art. 17.1) hay que guardarla. Visita el 01/02/2027.", material)
    assert "cinco años" in r and "15/2009" not in r and "bar" not in r
    assert _respaldo("Sin normas. Entrega el 01/02/2027.", material) == ""
    assert _respaldo("Lo dice la Ley 99/2099.", material) == ""
    qa = HTML[HTML.index("async function qa("):HTML.index("function learnFromQA(")]
    assert "sectorNotes:t.sectorNotes" in qa and "respaldo(out," in qa


@pytest.mark.parametrize("nota", ["Enfoque elegido: guía de unas 700 palabras.",
                                  "**Elegido sin que se pidiera:** meses de enero a junio.",
                                  "*Hueco de enfoque: he supuesto tres funciones.*",
                                  "Elegido por el puesto: trato de tú."])
def test_las_notas_de_trabajo_van_en_el_pie_y_no_en_el_archivo(nota):
    con, sin = _pies([TEXTO + "\n\n" + nota + "\n\n" + PIE, TEXTO + "\n\n" + nota])
    for r in (con, sin):
        assert r["t"] == TEXTO and nota.strip("*").split(":")[1].strip("* .") in r["pie"]


def test_quien_hizo_que_no_sale_en_la_entrega_y_un_apartado_de_enfoque_si():
    """La tilde final de «qué» hacía que la línea no se reconociera."""
    reparto = "Quién hizo qué: Ana, las preguntas.\nElegido por el puesto: nada"
    apartado = TEXTO + "\n\nEnfoque: tres pasos.\n- Uno\n- Dos"
    a, b = _pies([TEXTO + "\n\n" + reparto, apartado])
    assert a == {"t": TEXTO, "pie": reparto} and b == {"t": apartado, "pie": ""}


def test_no_se_suman_los_saldos_ni_la_caja_minima():
    def suma(cols):
        c = json.dumps([{"nombre": n, "tipo": t} for n, t in cols])
        return _ve(f"(function(){{var h={{nombre:'H',columnas:{c},filas:[[1]]}};"
                   "return h.columnas.map(function(c,i){return window.VE.sumable(h,i)})})()")
    e = "euros"
    assert suma([("Mes", "fecha"), ("Total cobros", e), ("Saldo inicial", e), ("Saldo final", e), ("Caja mínima", e),
                 ("Saldo", e), ("Ventas acumuladas", e)]) == [False, True, False, False, False, False, False]
    assert suma([("Cliente", "texto"), ("Saldo", e), ("Saldo pendiente", e)]) == [False, True, True]


def test_un_texto_que_no_cabe_no_se_corta_dentro_de_una_marca():
    largo = "Partes de la semana con la misma referencia y el mismo defecto ya vistos antes en la ventana acordada"
    tabla = json.dumps({"cabecera": ["X"], "filas": [[largo + " [POR CONFIRMAR]"]]})
    r = _ve("window.VE.norm('pptx',{slides:[{tipo:'tabla',titulo:'A',tabla:" + tabla + "}]})")
    celda = r["slides"][1]["tabla"]["filas"][0][0]
    assert celda.endswith("acordada…") and "[" not in celda


def test_un_diagrama_que_no_se_lee_se_devuelve():
    def fallos(pasos, flechas):
        return _ve("(function(){var p=[],f=[];"
                   f"for(var i=0;i<{pasos};i++)p.push({{id:'p'+i,nombre:'Hacer '+i,carril:'A'}});"
                   f"for(var j=0;j<{flechas};j++)f.push({{de:'p'+j%{pasos},"
                   f"a:'p'+(j+1+Math.floor(j/{pasos}))%{pasos}}});"
                   "return window.VE.revisa('proceso',"
                   "window.VE.norm('proceso',{carriles:['A','B'],pasos:p,flujos:f}))})()")
    assert fallos(14, 18) == [] and "no se lee" in fallos(19, 30)[0]


# ---- NV2 (30/12): que cada encargo gaste menos sin perder nada, y la ficha corta tal como se examinó.
AGENTES = json.loads((RAIZ / "oficina" / "agentes.json").read_text(encoding="utf-8"))["agentes"]


def _fichas(casos: list) -> list:
    return _node("function ag(){return null}" + _trozo("ficha") +
                 "var x=JSON.parse(require('fs').readFileSync(0,'utf8'));"
                 "console.log(JSON.stringify(x.map(function(c){return fichaTxt(c[0],c[1])})))", casos)


def test_una_ficha_corta_llega_como_se_examino():
    """R1: le añadía el nivel y los entregables, dejaba «Cómo trabajas» vacío y llamaba «criterio» a las normas."""
    vacia = {k: "" if isinstance(v, str) else [] for k, v in AGENTES["fnz"].items()}
    corta = vacia | {"nivel": "Largo", "entregables": ["E"], "colabora": [{"id": "leg", "motivo": "m"}], "mision": "M",
                     "limites": ["L"], "reglas": ["R"], "incertidumbre": ["I"], "criterio": ["Ley 1/2000, art. 1"]}
    [t] = _fichas([[corta, ""]])
    assert t == ("\nLímites:\n- L\nReglas del puesto:\n- R\nSi no lo sabe:\n- I"
                 "\nNormas ya leídas:\n- Ley 1/2000, art. 1")


def test_calidad_no_recibe_lo_que_contradice_su_encargo_y_los_demas_su_ficha_entera():
    calj = AGENTES["calj"]
    repasa, trabaja, leg = _fichas([[calj, "calidad"], [calj, ""], [AGENTES["leg"], ""]])
    assert len(repasa) < len(trabaja) / 2
    assert not any(x in repasa for x in ("cuatro rondas", "Cuándo escalas", "Plantilla de", "sin tu OK"))
    assert all(x in repasa for c in calj["comprobaciones"] for x in (c["lista"], *(i[1] for i in c["items"])))
    assert all(x in trabaja for x in calj["reglas"])
    for campo in ("responsabilidades", "procedimiento", "reglas", "criterio", "errores", "limites", "no_hace"):
        assert all(x in leg for x in AGENTES["leg"][campo]), campo


def test_un_documento_que_pasa_de_las_paginas_pedidas_se_devuelve_y_no_lleva_portada():
    pide = _ve("['Haz un informe de dos páginas','Tres páginas como mucho.','una hoja de una página para el almacén',"
               "'de 2 páginas o de 3 páginas','Escribe un plan'].map(window.VE.pidePaginas)")
    assert pide == [2, 3, 0, 0, 0]
    bloque = "{tipo:'parrafo',texto:'x'.repeat(7000)}"
    doc = "window.VE.norm('docx',{paginas:%s,secciones:[{titulo:'A',bloques:[" + bloque + "]}]})"
    dos, tres, nada = _ve("[" + ",".join(f"window.VE.revisa('docx',{doc % n})" for n in ("2", "3", "0")) + "]")
    assert "se pidieron 2" in dos[0] and tres == [] and nada == []
