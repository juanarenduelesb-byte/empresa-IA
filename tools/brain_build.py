#!/usr/bin/env python3
"""Genera el cerebro de la oficina de agentes a partir del repositorio.

Uso: python3 tools/brain_build.py oficina/brain.json
     python3 tools/brain_build.py --invitados OTRA/RUTA.json   (O1: el que puede ver alguien de fuera)

El de invitados no lleva lo de `PRIVADO` ni ninguna sección que nombre a quien no debe (`nombres_reservados`), y se
niega a guardarse si algo se cuela (`fugas`). Ante la duda, fuera: para enseñar un documento, se quita de la lista.
Tenerlo no cambia la oficina publicada: subirlo lo decide Juan.

Lee los Markdown del repositorio (salvo archive/, site/ y oficina/), los trocea por
secciones, saca los enlaces entre documentos y las decisiones de DECISIONS.md.
La oficina usa el resultado para dar a cada agente las secciones que necesita.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = ("archive/", "referencias/", "site/", "oficina/", ".git/", "node_modules/", "knowledge/grafo/", "Inicio.md")
MAX = 2200
# O1 (27/12): lo que un invitado no ve. Socios, dinero y clientes; empresas reales; preguntas y planes internos; y los
# exámenes de los agentes con sus respuestas.
PRIVADO = ("governance/", "negocio/", "knowledge/estudios/", "knowledge/comercial/", "servicios/00-", "servicios/01-", "servicios/PLAN-",
           "servicios/a-medida/", "docs/20-", "docs/21-", "docs/22-", "docs/23-", "docs/27-", "docs/28-", "docs/32-", "docs/33-", "docs/34-",
           "docs/35-", "docs/36-", "docs/37-", "docs/42-", "docs/informes/", "docs/panel/", "processes/examenes-puestos/", "processes/ceo-control-a/",
           "processes/versiones-instrucciones/", "precedents/oficina/", "claude/", "CLAUDE.md", "web/",
           # Repaso R3 (27/12): el diagnóstico de la empresa, el plan, los precios que se barajan y lo que falta por decidir
           "docs/00-", "docs/08-", "docs/10-", "docs/25-", "docs/26-", "docs/30-", "docs/38-", "docs/43-", "docs/44-", "docs/45-", "docs/46-",
           "servicios/clinicas-y-centros/CIERRE.md",
           "servicios/clinicas-y-centros/ESTILO.md", "processes/referencia-seguros-apertura-siniestros/CONTROL-B")
TEMAS_RESERVADOS = ("A&M", "Alvarez & Marsal", "Banderín", "Hoy hay misa", "Saasophy", "saasophy", "competidor", "Competidor", "acuerdo de socios", "Acuerdo de socios",
                    "salario", "reparto de participaciones", "participaciones")


def group(path):
    if "/" not in path:
        return 0
    if path.startswith("docs/fuentes/"):
        return 3
    if path.startswith("docs/atlas/"):
        return 2
    if path.startswith("docs/"):
        return 1
    return 4


def title_of(path, text):
    m = re.search(r"^#\s+(.+)$", text, re.M)
    t = m.group(1).strip() if m else ""
    if not t or re.match(r"^\d+\.\s", t):
        t = re.sub(r"^\d+_\d+_", "", os.path.basename(path)[:-3]).replace("_", " ")
        t = t[:1].upper() + t[1:]
    return t.replace("`", "")


def summary_of(text):
    for para in re.split(r"\n\s*\n", text):
        p = para.strip()
        if p and not p.startswith(("#", "|", "```", "%%", "<", "-", "*", ">")):
            return re.sub(r"\s+", " ", p)[:240]
    return ""


def chunks_of(text):
    out, head, buf = [], "", []

    def flush():
        body = "\n".join(buf).strip()
        if not body:
            return
        while len(body) > MAX:
            cut = body.rfind("\n\n", 0, MAX)
            cut = cut if cut > MAX // 3 else MAX
            out.append((head, body[:cut].strip()))
            body = body[cut:].strip()
        if body:
            out.append((head, body))

    for line in text.splitlines():
        m = re.match(r"^(#{1,3})\s+(.+)$", line)
        if m:
            flush()
            buf = []
            head = m.group(2).strip()
        else:
            buf.append(line)
    flush()
    return out


def decisions(text):
    res = []
    for m in re.finditer(r"^## (D-\d{3})\s*[—-]\s*(.+?)\n(.*?)(?=^## |\Z)", text, re.M | re.S):
        body = m.group(3).strip()
        f = {}
        for k in ("Fecha", "Decisión", "Motivo", "Impacto", "Estado", "Riesgo aceptado"):
            mm = re.search(r"^- " + k + r":\s*(.+)$", body, re.M)
            if mm:
                f[k] = mm.group(1).strip()
        if "Estado" not in f:
            mm = re.search(r"Estado:\s*(.+?)\.?\s*$", body, re.M)
            if mm:
                f["Estado"] = mm.group(1).strip()
        for k in f:
            f[k] = f[k].rstrip(".")
        res.append({"id": m.group(1), "t": m.group(2).strip(), "f": f, "raw": body})
    pend = []
    m = re.search(r"^## Decisiones pendientes.*?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if m:
        for line in m.group(1).splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and line.strip().startswith("|") and not re.match(r"^:?-+", cells[0]) and cells[0] != "Decisión":
                pend.append(cells)
    return res, pend


MANDA_A_PRIVADO = re.compile(r"governance/|negocio/|knowledge/estudios/")
# R4 (28/12): lo que un documento que sí se enseña dice de los socios, del precio o de lo que cuesta vender. Se quita la línea,
# no el documento. En DECISIONS.md se van también los riesgos y lo pendiente, que se escribieron para los socios.
APARTADO_SOCIOS = re.compile(r"Decisiones pendientes|.*(?:decidir|deciden) los socios", re.I)
LINEA_SOCIOS = re.compile(r"governance/socios|si uno se va|a nombre de Juan|(?:precio|€).{0,80}Álvaro|Álvaro.{0,40}precio|"
                          r"(?:hipótesis para|por confirmar con) Álvaro|se vende sin|difícil de defender|Clientes con contrato", re.I)
RIESGO = re.compile(r"^\s*[-*]\s*\**(?:Riesgos?\b|Lo que falta\b|Sin precios|Pendiente de los socios)", re.I)


def lineas_socios(path, text):
    """Las líneas de un documento que son solo de los socios: las sueltas y las de sus apartados."""
    fuera, nivel, quita = False, 0, []
    for line in text.splitlines():
        if (m := re.match(r"^(#+)\s+(.+)$", line)) and (not fuera or len(m.group(1)) <= nivel):
            fuera, nivel = bool(APARTADO_SOCIOS.match(m.group(2))), len(m.group(1))
        if line.strip() and (fuera or LINEA_SOCIOS.search(line) or (path == "DECISIONS.md" and RIESGO.match(line))):
            quita.append(line)
    return quita


def sin_lineas(body, quita):
    """`body` sin esas líneas. La primera y la última pueden ser un trozo: las secciones largas se parten por donde caiga."""
    lines = body.splitlines()
    return "\n".join(x for i, x in enumerate(lines) if not (
        x in quita or (x.strip() and i in (0, len(lines) - 1) and any(x in q for q in quita)))).strip()


def privado(path):
    return path.startswith(PRIVADO)


def nombres_reservados(salvo=()):
    """Las empresas reales del estudio de prospectos, leídas de él, y los temas que no salen de casa.
    `salvo`: temas que en un archivo concreto son una palabra corriente. El cerebro de invitados no usa ninguno."""
    import csv

    f = os.path.join(ROOT, "knowledge", "estudios", "2026-11-26-prospectos-pymes-alvaro", "empresas.csv")
    with open(f, encoding="utf-8-sig") as fh:
        empresas = [r["empresa"].strip() for r in csv.DictReader(fh)]
    return re.compile(r"(?<!\w)(?:" + "|".join(re.escape(x) for x in (*empresas, *(t for t in TEMAS_RESERVADOS if t not in salvo))) + r")(?!\w)")


def _frases(texto):
    """Las frases largas de un texto, sin formato: si una sale en los dos sitios, alguien la ha copiado."""
    texto = re.sub(r"[*`#>_]", "", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", texto))
    for x in re.split(r"[\n|]|(?<=[.:;])\s", texto):
        x = re.sub(r"\s+", " ", x).strip()
        if len(x) >= 70:
            yield x


def fugas(out):
    """Lo que un invitado no debería ver y está en `out`. Lista vacía: se puede guardar."""
    mal = ["documento " + d["p"] for d in out["docs"] if privado(d["p"])]
    reservado, textos = nombres_reservados(), []

    def mira(x):
        if isinstance(x, str):
            textos.append(x)
        elif isinstance(x, dict):
            for v in x.values():
                mira(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                mira(v)
    mira(out)
    mal += ["nombra «%s»: %s" % (m.group(0), x[:60]) for x in textos if (m := reservado.search(x))]
    mal += ["es de los socios «%s»: %s" % (m.group(0), x[:60]) for x in textos if (m := LINEA_SOCIOS.search(x))]
    dentro = {f for x in textos for f in _frases(x)}
    for base, _, names in os.walk(ROOT):
        rel = os.path.relpath(base, ROOT).replace("\\", "/") + "/"
        for n in names:
            p = (rel + n).removeprefix("./")
            if n.endswith(".md") and p.startswith(("governance/socios/", "negocio/", "knowledge/estudios/")):
                mal += ["copia de %s: %s" % (p, f[:60]) for f in _frases(open(os.path.join(ROOT, p), encoding="utf-8").read()) if f in dentro]
    return mal


def main(dst, invitados=False):
    if invitados and os.path.realpath(dst) == os.path.realpath(os.path.join(ROOT, "oficina", "brain.json")):
        raise SystemExit("El cerebro de invitados no sustituye al de los socios: dale otra ruta")
    files = []
    for base, dirs, names in os.walk(ROOT):
        rel = os.path.relpath(base, ROOT)
        rel = "" if rel == "." else rel + "/"
        if any(rel.startswith(s) for s in SKIP) or any(part.startswith(".") for part in rel.split("/")[:-1]):
            continue
        for n in sorted(names):
            if n.endswith(".md") and not (invitados and privado(rel + n)):
                files.append(rel + n)
    files.sort()
    reservado = nombres_reservados() if invitados else None
    ids = {p: "d%02d" % i for i, p in enumerate(files)}
    docs, chunks, links = [], [], set()
    names = {os.path.basename(p): p for p in files}
    for p in files:
        text = open(os.path.join(ROOT, p), encoding="utf-8").read()
        if text.startswith("---\n"):  # propiedades de Obsidian: no son contenido
            fin = text.find("\n---\n", 4)
            text = text[fin + 5:] if fin > 0 else text
        quita = lineas_socios(p, text) if invitados else []
        resumen = summary_of(text)
        if reservado and (reservado.search(resumen) or LINEA_SOCIOS.search(resumen)):
            resumen = ""
        docs.append({"id": ids[p], "p": p, "t": title_of(p, text), "g": group(p), "s": resumen, "n": len(text)})
        for h, body in chunks_of(text):
            if reservado and (reservado.search(h + "\n" + body) or (p == "DECISIONS.md" and (
                    h.startswith("Decisiones pendientes") or MANDA_A_PRIVADO.search(body)))):
                continue
            if quita and not (body := sin_lineas(body, quita)):
                continue
            chunks.append({"d": ids[p], "h": h, "t": body})
        here = os.path.dirname(p)
        for target in re.findall(r"\]\(([^)#\s]+\.md)", text):
            q = os.path.normpath(os.path.join(here, target)).replace("\\", "/")
            if q in ids and q != p:
                links.add(tuple(sorted((ids[p], ids[q]))))
        for target in re.findall(r"`([\w./-]+\.md)`", text):
            q = target if target in ids else names.get(os.path.basename(target))
            if q in ids and q != p:
                links.add(tuple(sorted((ids[p], ids[q]))))
    texto = open(os.path.join(ROOT, "DECISIONS.md"), encoding="utf-8").read()
    dec, pend = decisions(texto)
    # Solo el número: a los invitados les faltan decisiones y la oficina no puede proponer uno ya usado (R6).
    ultima = max((int(d["id"][2:]) for d in dec), default=0)
    if invitados:  # una decisión que nombra a quien no debe, o que manda a un documento privado, no sale
        dec = [d for d in dec if not reservado.search(d["t"] + d["raw"]) and not MANDA_A_PRIVADO.search(d["raw"])]
        quita = lineas_socios("DECISIONS.md", texto)
        for d in dec:
            d["raw"] = sin_lineas(d["raw"], quita)
            d["f"] = {k: v for k, v in d["f"].items() if k != "Riesgo aceptado" and not LINEA_SOCIOS.search(v)}
        pend = []
    procs = []
    pt = open(os.path.join(ROOT, "docs/13-procesos-y-estados.md"), encoding="utf-8").read()
    for m in re.finditer(r"^\|\s*(P\d{2})\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", pt, re.M):
        procs.append([m.group(1), m.group(2), m.group(3)])
    import grafo

    G, rotas = grafo.construir(docs, chunks, sorted(links), dec)
    A = grafo.analizar(G, chunks, rotas, dec)
    if not invitados:
        os.makedirs(os.path.join(ROOT, "knowledge", "grafo"), exist_ok=True)
        with open(os.path.join(ROOT, "knowledge", "grafo", "INFORME.md"), "w", encoding="utf-8") as fh:
            fh.write(grafo.informe(G, A, chunks))
        import obsidian_gen
        obsidian_gen.generar(G, A, dec)
    from org_data.auditoria import AGENTES as AUD  # D-026: estado de cada puesto (activo, fusionado en…, en reserva)

    auditoria = {i: {"estado": {"fusionar": "fusionado", "retirar": "reserva"}.get(v["veredicto"], "activo"), "destino": v.get("destino")}
                 for i, v in AUD.items()}
    out = {"built": __import__("datetime").date.today().isoformat(), "docs": docs, "links": sorted(links), "chunks": chunks, "decisions": dec, "ultima_decision": ultima, "pending": pend,
           "processes": procs, "graph": grafo.a_json(G, A), "auditoria": auditoria}
    if invitados and (mal := fugas(out)):
        raise SystemExit("No se guarda: un invitado vería lo que no debe.\n- " + "\n- ".join(mal[:20]) + ("\n… y %d más" % (len(mal) - 20) if len(mal) > 20 else ""))
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print("%d documentos, %d secciones, %d enlaces, %d decisiones, %d pendientes · grafo: %d nodos, %d relaciones, %d comunidades" % (
        len(docs), len(chunks), len(links), len(dec), len(pend), len(G.nodes), len(out["graph"]["aristas"]), len(out["graph"]["comunidades"])))


if __name__ == "__main__":
    if "--invitados" in sys.argv[1:]:
        resto = [x for x in sys.argv[1:] if x != "--invitados"]
        if len(resto) != 1:
            raise SystemExit("Di dónde guardarlo: python3 tools/brain_build.py --invitados /tmp/invitados.json")
        main(resto[0], invitados=True)
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "oficina/brain.json")
