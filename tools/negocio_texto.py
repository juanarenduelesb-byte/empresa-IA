#!/usr/bin/env python3
"""Convierte los Excel, Word, PowerPoint y CSV de negocio/ en Markdown que lee el cerebro (D-039).

Uso:
  python3 tools/negocio_texto.py           # genera o actualiza negocio/_texto/
  python3 tools/negocio_texto.py --check   # falla si algo está desactualizado o lleva datos personales

Por cada archivo de negocio/ (y de knowledge/administracion-finanzas/hojas/) escribe
negocio/_texto/<ruta>.md con lo que dice: hojas, valores, fórmulas y nombres definidos de
un Excel; párrafos y tablas de un Word; texto de cada diapositiva de un PowerPoint.
Solo usa la biblioteca estándar. Si encuentra datos personales (correos, teléfonos,
DNI o NIE, IBAN) no escribe nada de ese archivo y sale con error, para que no entren
en el cerebro ni en Git.
"""
import csv
import io
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGENES = ("negocio", "knowledge/administracion-finanzas/hojas")
SALIDA = "negocio/_texto"
LEE = {".xlsx", ".xlsm", ".docx", ".pptx", ".csv"}
NO_LEE = {".pdf", ".xls", ".doc", ".ppt", ".numbers", ".pages", ".key", ".odt", ".ods", ".odp"}
MAX_FILAS, MAX_COLS, MAX_FORMULAS = 60, 18, 120

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}

# Datos personales que no pueden entrar (CLAUDE.md: nada de datos reales de clientes ni personales)
PERSONALES = [
    ("correo electrónico", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("teléfono", re.compile(r"(?<![\d.,€$])(?:\+34[\s.-]?)?(?:[6789]\d{2}[\s.-]?\d{3}[\s.-]?\d{3}|[6789]\d{2}[\s.-]\d{2}[\s.-]\d{2}[\s.-]\d{2})(?![\d.,]|\s?(?:€|eur|EUR|euros|%))")),
    ("DNI", re.compile(r"\b\d{8}[A-HJ-NP-TV-Z]\b")),
    ("NIE", re.compile(r"\b[XYZ]\d{7}[A-HJ-NP-TV-Z]\b")),
    ("IBAN", re.compile(r"\bES\d{2}(?:\s?\d{4}){5}\b")),
]


def rel(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def celda(v):
    s = str(v).replace("|", "\\|").replace("\n", " ").strip()
    return s if len(s) <= 240 else s[:237] + "…"


def tabla(filas):
    filas = [f for f in filas if any(str(c).strip() for c in f)]
    if not filas:
        return "_(vacía)_\n"
    ancho = max(len(f) for f in filas)
    filas = [list(f) + [""] * (ancho - len(f)) for f in filas]
    cab = filas[0]
    out = "| " + " | ".join(celda(c) or " " for c in cab) + " |\n"
    out += "|" + "---|" * ancho + "\n"
    for f in filas[1:]:
        out += "| " + " | ".join(celda(c) for c in f) + " |\n"
    return out


def col_idx(ref):
    letras = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letras:
        n = n * 26 + ord(ch) - 64
    return n - 1, int(ref[len(letras):]) - 1


def numero(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return v
    if f == int(f) and abs(f) < 1e15:
        return str(int(f))
    return f"{f:.4g}" if abs(f) < 1 else f"{round(f, 2):g}"


def leer_xlsx(zf):
    textos, partes = [], []
    shared = []
    if "xl/sharedStrings.xml" in zf.namelist():
        root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
        for si in root.findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
    wb = ET.fromstring(zf.read("xl/workbook.xml"))
    rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    destino = {r.get("Id"): r.get("Target") for r in rels.findall("rel:Relationship", NS)}
    hojas = []
    for s in wb.find("m:sheets", NS).findall("m:sheet", NS):
        t = destino.get(s.get(f"{{{NS['r']}}}id"), "")
        t = t.lstrip("/")
        hojas.append((s.get("name"), t if t.startswith("xl/") else "xl/" + t, s.get("state") == "hidden"))
    partes.append("Hojas: " + ", ".join(f"«{n}»" + (" (oculta)" if h else "") for n, _, h in hojas) + ".\n")
    nombres = wb.find("m:definedNames", NS)
    if nombres is not None and len(nombres):
        partes.append("\n**Nombres definidos**\n")
        for d in nombres.findall("m:definedName", NS):
            if not d.get("name", "").startswith("_xlnm"):
                partes.append(f"- `{d.get('name')}` = `{d.text}`\n")
    for nombre, ruta, _ in hojas:
        if ruta not in zf.namelist():
            continue
        root = ET.fromstring(zf.read(ruta))
        grid, formulas, maxr, maxc = {}, [], 0, 0
        for c in root.iter(f"{{{NS['m']}}}c"):
            ref, tipo = c.get("r"), c.get("t")
            if not ref:
                continue
            ci, ri = col_idx(ref)
            f, v = c.find("m:f", NS), c.find("m:v", NS)
            if tipo == "s" and v is not None:
                val = shared[int(v.text)] if v.text and v.text.isdigit() and int(v.text) < len(shared) else ""
            elif tipo == "inlineStr":
                val = "".join(t.text or "" for t in c.iter(f"{{{NS['m']}}}t"))
            elif v is not None:
                val = numero(v.text) if tipo not in ("str", "b", "e") else (v.text or "")
            else:
                val = ""
            if f is not None and f.text:
                formulas.append((ref, f.text))
            if val == "" and (f is None or not f.text):
                continue
            grid[(ri, ci)] = val if val != "" else "=" + (f.text if f is not None else "")
            maxr, maxc = max(maxr, ri), max(maxc, ci)
            if tipo in ("s", "inlineStr", "str"):
                textos.append(str(val))  # solo el texto: un importe no es un teléfono
        partes.append(f"\n## Hoja «{nombre}»\n\n")
        if not grid:
            partes.append("_(vacía)_\n")
            continue
        nr, nc = min(maxr + 1, MAX_FILAS), min(maxc + 1, MAX_COLS)
        letras = [chr(65 + i) if i < 26 else chr(64 + i // 26) + chr(65 + i % 26) for i in range(nc)]
        filas = [["", *letras]] + [[str(r + 1)] + [grid.get((r, c), "") for c in range(nc)] for r in range(nr)]
        partes.append(tabla(filas))
        if maxr + 1 > MAX_FILAS or maxc + 1 > MAX_COLS:
            partes.append(f"\n_Se muestran {nr} de {maxr + 1} filas y {nc} de {maxc + 1} columnas._\n")
        if formulas:
            partes.append(f"\n**Fórmulas** ({len(formulas)}" + (f", se muestran {MAX_FORMULAS}" if len(formulas) > MAX_FORMULAS else "") + ")\n\n")
            for ref, fx in formulas[:MAX_FORMULAS]:
                partes.append(f"- `{ref}` = `{fx}`\n")
    return "".join(partes), "\n".join(textos)


def leer_docx(zf):
    root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find("w:body", NS)
    partes, textos = [], []
    for el in list(body):
        tag = el.tag.split("}")[1]
        if tag == "p":
            t = "".join(x.text or "" for x in el.iter(f"{{{NS['w']}}}t")).strip()
            if not t:
                continue
            textos.append(t)
            st = el.find("w:pPr/w:pStyle", NS)
            estilo = st.get(f"{{{NS['w']}}}val", "") if st is not None else ""
            m = re.search(r"(\d)$", estilo)
            if estilo.lower().startswith(("heading", "ttulo", "titulo", "título")) and m:
                partes.append("\n" + "#" * min(int(m.group(1)) + 1, 6) + " " + t + "\n\n")
            else:
                partes.append(t + "\n\n")
        elif tag == "tbl":
            filas = []
            for tr in el.iter(f"{{{NS['w']}}}tr"):
                fila = ["".join(x.text or "" for x in tc.iter(f"{{{NS['w']}}}t")).strip() for tc in tr.findall("w:tc", NS)]
                filas.append(fila)
                textos.extend(fila)
            partes.append(tabla(filas[:MAX_FILAS]) + "\n")
    return "".join(partes), "\n".join(textos)


def leer_pptx(zf):
    diapos = sorted((n for n in zf.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)), key=lambda n: int(re.findall(r"\d+", n)[-1]))
    partes, textos = [], []
    for k, n in enumerate(diapos, 1):
        root = ET.fromstring(zf.read(n))
        parrafos = ["".join(t.text or "" for t in p.iter(f"{{{NS['a']}}}t")).strip() for p in root.iter(f"{{{NS['a']}}}p")]
        parrafos = [p for p in parrafos if p]
        textos.extend(parrafos)
        partes.append(f"\n## Diapositiva {k}\n\n" + "".join(f"- {p}\n" for p in parrafos))
    return "".join(partes), "\n".join(textos)


def leer_csv(data):
    texto = data.decode("utf-8-sig", errors="replace")
    try:
        dialect = csv.Sniffer().sniff(texto[:4000], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    filas = list(csv.reader(io.StringIO(texto), dialect))
    out = tabla(filas[: MAX_FILAS + 1])
    if len(filas) > MAX_FILAS + 1:
        out += f"\n_Se muestran {MAX_FILAS} de {len(filas) - 1} filas._\n"
    return out, texto


def personales(texto):
    hallados = []
    for nombre, rx in PERSONALES:
        for m in rx.finditer(texto):
            hallados.append(f"{nombre}: «{m.group(0)[:4]}…»")
    return hallados


def convertir(path):
    """Devuelve (markdown, problemas). problemas no vacío = no se escribe."""
    ext = os.path.splitext(path)[1].lower()
    r = rel(path)
    aqui = os.path.dirname(destino(path))
    enlace = lambda p: os.path.relpath(p, aqui).replace(os.sep, "/")  # noqa: E731
    if ext in NO_LEE:
        return (f"# {os.path.basename(path)}\n\n> Generado por `tools/negocio_texto.py`. No editar: cambia el original.\n\n"
                f"Original: [`{r}`]({enlace(path)})\n\nEste formato no se puede leer automáticamente. Para que el cerebro lo entienda, súbelo también en Excel (.xlsx), Word (.docx) o PowerPoint (.pptx), o añade al lado un `.md` con un resumen.\n"), []
    data = open(path, "rb").read()
    try:
        if ext == ".csv":
            cuerpo, plano = leer_csv(data)
            tipo = "CSV"
        else:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                if ext in (".xlsx", ".xlsm"):
                    cuerpo, plano = leer_xlsx(zf)
                    tipo = "Excel"
                elif ext == ".docx":
                    cuerpo, plano = leer_docx(zf)
                    tipo = "Word"
                else:
                    cuerpo, plano = leer_pptx(zf)
                    tipo = "PowerPoint"
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as e:
        return None, [f"no se ha podido leer ({e.__class__.__name__})"]
    problemas = personales(plano)
    if problemas:
        return None, problemas
    nota = ""
    hermano = os.path.splitext(path)[0] + ".md"
    if os.path.exists(hermano):
        nota = f"Ficha con autor, fecha, supuestos y estado: [`{rel(hermano)}`]({enlace(hermano)})\n\n"
    md = (f"# {os.path.basename(path)}\n\n> Generado por `tools/negocio_texto.py` a partir del {tipo}. No editar: cambia el original.\n\n"
          f"Original: [`{r}`]({enlace(path)})\n\n{nota}{cuerpo}")
    return md, []


def destino(path):
    return os.path.join(ROOT, SALIDA, rel(path) + ".md")


def fuentes():
    for base in ORIGENES:
        top = os.path.join(ROOT, base)
        for d, dirs, files in os.walk(top):
            dirs[:] = sorted(x for x in dirs if not x.startswith((".", "_")))
            for f in sorted(files):
                if f.startswith(("~$", ".")):
                    continue
                if os.path.splitext(f)[1].lower() in LEE | NO_LEE:
                    yield os.path.join(d, f)


def main(check=False):
    errores, cambios, esperados = [], [], set()
    for path in fuentes():
        md, problemas = convertir(path)
        if problemas:
            errores.append(f"{rel(path)}: " + "; ".join(problemas[:5]) + (" …" if len(problemas) > 5 else ""))
            continue
        out = destino(path)
        esperados.add(os.path.normpath(out))
        actual = open(out, encoding="utf-8").read() if os.path.exists(out) else None
        if actual != md:
            cambios.append(rel(out))
            if not check:
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with open(out, "w", encoding="utf-8") as fh:
                    fh.write(md)
    sobrantes = []
    sal = os.path.join(ROOT, SALIDA)
    for d, _, files in os.walk(sal):
        for f in files:
            p = os.path.normpath(os.path.join(d, f))
            if f.endswith(".md") and f != "README.md" and p not in esperados:
                sobrantes.append(rel(p))
                if not check:
                    os.remove(p)
    if errores:
        print("Datos personales o archivos ilegibles en negocio/ (no se ha escrito su texto):", file=sys.stderr)
        for e in errores:
            print("  - " + e, file=sys.stderr)
        print("Quita esos datos del archivo (o súbelo al CRM, M-014) y vuelve a subirlo.", file=sys.stderr)
        return 1
    if check and (cambios or sobrantes):
        print("negocio/_texto/ no está al día; ejecuta python3 tools/negocio_texto.py:", file=sys.stderr)
        for c in cambios + sobrantes:
            print("  - " + c, file=sys.stderr)
        return 1
    print(f"negocio/_texto al día: {len(esperados)} archivos" + (f" ({len(cambios)} actualizados, {len(sobrantes)} borrados)" if not check and (cambios or sobrantes) else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))
