"""Datos del panel de control de Esclusa (empresa-IA) (sin IA, solo lectura del repositorio).

Uso: python3 tools/panel_datos.py SALIDA.json [--agentes CARPETA_DE_LA_RAMA] [--calendario CALENDARIO.json]

Lee el repositorio y escribe un JSON con lo que enseña el panel: agentes y sus versiones, plan de la noche,
pendientes de Juan, decisiones, listas de terminado, informes, actividad de git y archivos recientes.
--agentes apunta a otra copia del repositorio (por ejemplo, la rama fase-1-mejoras) de la que leer la oficina.
--calendario añade las tareas programadas, que no viven en el repositorio (las copia quien lo ejecuta).
No inventa nada: si un dato no está, sale vacío.
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
REPO = "https://github.com/juanarenduelesb-byte/empresa-IA/blob/main/"


def git(*args: str, cwd: Path = RAIZ) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False).stdout


def leer(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p.exists() else ""


def limpio(t: str) -> str:
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    return re.sub(r"[*`~]", "", t).strip()


def agentes(raiz: Path) -> dict:
    d = json.loads(leer(raiz / "oficina" / "agentes.json") or "{}")
    deps = {
        "dir": "Dirección",
        "com": "Comercial y clientes",
        "pro": "Procesos",
        "ing": "Ingeniería",
        "cal": "Calidad, seguridad y legal",
        "adm": "Administración",
        "sect": "Sectores",
    }
    out = []
    for aid, a in d.get("agentes", {}).items():
        hist = raiz / "processes" / "versiones-instrucciones" / f"{aid}.jsonl"
        ev = [json.loads(x) for x in leer(hist).splitlines() if x.strip()]
        vers = [e["version"] for e in ev if e["tipo"] == "version"]
        act = [e for e in ev if e["tipo"] == "activacion"]
        notas = {e["version"]: e["nota"] for e in ev if e["tipo"] == "examen"}
        ultima = max(vers) if vers else None
        activa = act[-1]["version"] if act else None
        nota = notas.get(activa) or notas.get(ultima)
        aud = a.get("auditoria", {})
        estado = aud.get("estado", "")
        if estado == "activo":
            situ = "en servicio" if activa else ("en retoque" if ultima else "sin examen")
        else:
            situ = estado or "?"
        out.append(
            {
                "id": aid,
                "nombre": a.get("nombre", aid),
                "rol": a.get("rol", ""),
                "dep": a.get("dep", ""),
                "dep_nombre": deps.get(a.get("dep", ""), a.get("dep", "")),
                "jefe": bool(a.get("lead")),
                "estado": estado,
                "situacion": situ,
                "texto_estado": limpio(aud.get("texto", "")),
                "destino": aud.get("destino", ""),
                "version_activa": activa,
                "ultima_version": ultima,
                "activada": act[-1]["fecha"][:10] if act else "",
                "activada_por": act[-1]["por"] if act else "",
                "nota": (
                    {
                        "aciertos": nota["aciertos"],
                        "total": nota["total"],
                        "trampas": nota["trampas_bien"],
                        "trampas_total": nota["trampas_total"],
                    }
                    if nota
                    else None
                ),
                "mision": limpio(a.get("mision", "")),
                "nivel": limpio(a.get("nivel", "")),
                "responsabilidades": [limpio(x) for x in a.get("responsabilidades", [])][:8],
                "entregables": [limpio(x) for x in a.get("entregables", [])][:6],
                "no_hace": [limpio(x) for x in a.get("no_hace", [])][:6],
                "kpis": [limpio(x if isinstance(x, str) else x.get("nombre", "")) for x in a.get("kpis", [])][:5],
                "permisos": a.get("permisos", ""),
                "colabora": a.get("colabora", [])[:8],
            }
        )
    reglas = [limpio(x) for x in d.get("reglas_oficina", [])]
    return {"agentes": out, "reglas": reglas, "departamentos": deps}


def seccion(texto: str, titulo: str) -> str:
    m = re.search(rf"^## {re.escape(titulo)}.*?$(.*?)(?=^## |\Z)", texto, re.M | re.S)
    return m.group(1) if m else ""


def noche(raiz: Path) -> dict:
    t = leer(raiz / "docs" / "21-trabajo-nocturno.md")
    lista = seccion(t, "Lista de esta noche")
    lineas, actual = [], None
    for ln in lista.splitlines():
        if ln.startswith("### "):
            actual = {"linea": limpio(ln[4:]), "tareas": []}
            lineas.append(actual)
        m = re.match(r"- \[( |x|~)\] ([A-Z]+\d*) · (.*)", ln)
        if m and actual is not None:
            est = {" ": "pendiente", "x": "hecha", "~": "en curso"}[m.group(1)]
            titulo, _, resto = m.group(3).partition(": ")
            titulo = titulo if len(titulo) < 110 else titulo[:107] + "…"
            actual["tareas"].append(
                {"codigo": m.group(2), "estado": est, "titulo": limpio(titulo), "detalle": limpio(resto)[:400]}
            )
    pend = []
    for ln in seccion(t, "Pendiente de tu aprobación").splitlines():
        c = [x.strip() for x in ln.split("|")]
        if len(c) < 6 or c[1] in ("Desde", "") or set(c[1]) <= set("-"):
            continue
        hecho = c[2].startswith("~~") or "~~Hecho" in c[5] or c[5].lower().startswith("~~")
        pend.append(
            {
                "desde": c[1],
                "que": limpio(c[2])[:300],
                "tarea": limpio(c[3])[:120],
                "hacer": limpio(c[4])[:400],
                "estado": limpio(c[5])[:120],
                "hecho": hecho,
            }
        )
    preguntas = []
    for ln in seccion(t, "Preguntas para los socios").splitlines():
        m = re.match(r"\s*(\d+)\.\s+(.*)", ln)
        if m:
            preguntas.append({"n": int(m.group(1)), "texto": limpio(m.group(2))[:300]})
    return {"lineas": lineas, "pendientes": pend, "preguntas": preguntas}


def decisiones(raiz: Path) -> list[dict]:
    t = leer(raiz / "DECISIONS.md")
    out = []
    for m in re.finditer(r"^## (D-\d+)\s*[—-]\s*(.*?)$(.*?)(?=^## |\Z)", t, re.M | re.S):
        cuerpo = m.group(3)
        f = re.search(r"- Fecha:\s*([0-9-]{10})", cuerpo)
        e = re.search(r"- Estado:\s*(.*)", cuerpo)
        est = limpio(e.group(1)) if e else ""
        tipo = (
            "aprobada"
            if re.match(r"(?i)aprobad", est)
            # Lo que se pidió y espera el visto bueno también espera a un socio (D-060, D-061)
            else "propuesta"
            if re.match(r"(?i)propuest|pedida\b.*\bpendiente", est)
            else "otra"
        )
        out.append(
            {
                "id": m.group(1),
                "titulo": limpio(m.group(2)),
                "fecha": f.group(1) if f else "",
                "estado": est[:160],
                "tipo": tipo,
            }
        )
    return out


def terminado(raiz: Path) -> list[dict]:
    out = []
    for p in sorted((raiz / "servicios").glob("*/TERMINADO.md")):
        fam = p.parent.name
        prog = None
        for ln in leer(p).splitlines():
            if ln.startswith("## "):
                prog = {"familia": fam, "programa": limpio(ln[3:]).split(" (")[0], "hecho": 0, "medias": 0, "no": 0}
                out.append(prog)
            c = [x.strip() for x in ln.split("|")]
            if prog and len(c) > 3 and re.match(r"^[A-Z]{1,3}\d+[a-z]?$", c[1]):
                est = c[-2]
                if est.startswith("✔"):
                    prog["hecho"] += 1
                elif est.startswith("◐"):
                    prog["medias"] += 1
                elif est.startswith("✘"):
                    prog["no"] += 1
    return [x for x in out if x["hecho"] + x["medias"] + x["no"]]


def informes(raiz: Path) -> list[dict]:
    out = []
    for p in sorted((raiz / "docs" / "informes").glob("20??-??-??.md"), reverse=True):
        t = leer(p)
        tit = re.search(r"^# (.*)", t, re.M)
        res = seccion(t, "En tres líneas") or seccion(t, "En cuatro líneas")
        puntos = [limpio(x[2:]) for x in res.splitlines() if x.startswith("- ")][:4]
        pruebas = re.search(r"([\d.]+) pruebas pasan", t)
        out.append(
            {
                "fecha": p.stem,
                "titulo": limpio(tit.group(1)) if tit else p.stem,
                "puntos": puntos,
                "pruebas": int(pruebas.group(1).replace(".", "")) if pruebas else None,
                "url": REPO + str(p.relative_to(raiz)),
            }
        )
    return out


def actividad(raiz: Path) -> dict:
    log = git("log", "-400", "--date=iso-strict", "--format=@@%H|%ad|%s", "--name-status", cwd=raiz)
    commits, archivos = [], {}
    cur = None
    for ln in log.splitlines():
        if ln.startswith("@@"):
            h, fecha, msg = ln[2:].split("|", 2)
            cur = {"h": h[:8], "fecha": fecha[:16], "msg": msg[:140], "n": 0}
            commits.append(cur)
        elif ln.strip() and cur:
            partes = ln.split("\t")
            ruta = partes[-1]
            cur["n"] += 1
            nuevo = ruta not in archivos and not ruta.endswith(("brain.json", ".png"))
            if nuevo and ("/" in ruta or ruta.endswith(".md")):
                archivos.setdefault(
                    ruta,
                    {
                        "ruta": ruta,
                        "fecha": cur["fecha"],
                        "msg": cur["msg"][:120],
                        "tipo": partes[0][0],
                        "url": REPO + ruta,
                    },
                )
    por_dia = collections.Counter(c["fecha"][:10] for c in commits)
    auto = sum(1 for c in commits if c["msg"].startswith("Regenerar"))
    return {
        "commits": commits,
        "por_dia": sorted(por_dia.items()),
        "regenerados": auto,
        "archivos_recientes": list(archivos.values())[:150],
    }


def arbol(raiz: Path) -> list[dict]:
    rutas = git("ls-files", cwd=raiz).splitlines()
    c = collections.Counter(r.split("/")[0] if "/" in r else "(raíz)" for r in rutas)
    sub = collections.defaultdict(collections.Counter)
    for r in rutas:
        p = r.split("/")
        if len(p) > 2:
            sub[p[0]][p[1]] += 1
    desc = {
        "docs": "Documentación funcional y técnica",
        "servicios": "Programas por sector",
        "processes": "Catálogo de procesos y exámenes",
        "oficina": "Oficina de agentes",
        "knowledge": "Conocimiento y kit comercial",
        "governance": "Seguridad, calidad y legal",
        "site": "Web visual del proyecto",
        "src": "Núcleo del sistema",
        "tests": "Pruebas",
        "tools": "Herramientas",
        "archive": "Versiones antiguas y originales",
        "claude": "Instrucciones de Claude",
        "web": "Web para clientes de Esclusa (borrador)",
        "negocio": "Negocio",
    }
    return [
        {
            "carpeta": k,
            "archivos": v,
            "desc": desc.get(k, ""),
            "url": REPO.replace("/blob/", "/tree/") + k,
            "sub": sub[k].most_common(12),
        }
        for k, v in c.most_common()
    ]


def tecnico(raiz: Path) -> dict:
    """Cómo está montado el repositorio: herramientas, automatizaciones, código y reglas."""
    import ast

    herramientas = []
    for f in sorted((raiz / "tools").glob("*.py")) + sorted((raiz / "tools").glob("*.sh")):
        texto = leer(f)
        if f.suffix == ".py":
            try:
                que = (ast.get_docstring(ast.parse(texto)) or "").split("\n")[0]
            except SyntaxError:
                que = ""
        else:
            que = next((ln[1:].strip() for ln in texto.splitlines()[1:4] if ln.startswith("#")), "")
        herramientas.append({"archivo": f"tools/{f.name}", "que": que})
    flujos = []
    for f in sorted((raiz / ".github/workflows").glob("*.yml")):
        t = leer(f)
        nombre = re.search(r"^name:\s*(.+)$", t, re.M)
        cuando = [
            c for c in ("push", "pull_request", "schedule", "workflow_dispatch") if re.search(rf"^\s+{c}:", t, re.M)
        ]
        cron = re.search(r'cron:\s*"([^"]+)"', t)
        pasos = [m.strip() for m in re.findall(r"^\s+- name:\s*(.+)$", t, re.M)]
        flujos.append(
            {
                "archivo": f".github/workflows/{f.name}",
                "nombre": nombre.group(1).strip() if nombre else f.stem,
                "cuando": cuando,
                "cron": cron.group(1) if cron else "",
                "pasos": pasos,
            }
        )
    py = leer(raiz / "pyproject.toml")
    deps = re.search(r"^dependencies = \[(.*?)^\]", py, re.S | re.M)
    stack = [x for x in (d.split("#")[0].strip().strip('",') for d in deps.group(1).splitlines()) if x] if deps else []
    ext = {
        ".py": "Python",
        ".js": "JavaScript",
        ".html": "HTML",
        ".css": "CSS",
        ".md": "Markdown",
        ".json": "JSON",
        ".yml": "YAML",
        ".sql": "SQL",
        ".sh": "Shell",
    }
    carpetas: dict[str, dict] = {}
    lenguajes: collections.Counter = collections.Counter()
    for ruta in git("ls-files").splitlines():
        f = raiz / ruta
        tipo = ext.get(f.suffix)
        top = ruta.split("/")[0] if "/" in ruta else "(raíz)"
        c = carpetas.setdefault(top, {"carpeta": top, "archivos": 0, "lineas": 0})
        c["archivos"] += 1
        if tipo and tipo not in ("JSON",) and f.is_file() and f.stat().st_size < 2_000_000:
            n = leer(f).count("\n")
            c["lineas"] += n
            lenguajes[tipo] += n
    pruebas = 0
    archivos_prueba = 0
    for ruta in git("ls-files").splitlines():
        if ruta.endswith(".py") and "/test_" in "/" + ruta.split("/")[-1] and ("tests/" in ruta or "/tests/" in ruta):
            archivos_prueba += 1
            pruebas += len(re.findall(r"^\s*def test_", leer(raiz / ruta), re.M))
    src = []
    base = raiz / "src/varios"
    for d in sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith("__")):
        src.append({"paquete": f"src/varios/{d.name}", "archivos": len(list(d.rglob("*.py")))})
    ramas = []
    for linea in git(
        "for-each-ref",
        "--sort=-committerdate",
        "--format=%(refname:short)|%(committerdate:iso-strict)|%(subject)",
        "refs/remotes/origin",
    ).splitlines():
        nombre, fecha, msg = (linea.split("|", 2) + ["", ""])[:3]
        if nombre.endswith("/HEAD") or nombre == "origin":
            continue
        ramas.append({"rama": nombre.removeprefix("origin/"), "fecha": fecha, "msg": msg[:140]})
    claude_md = leer(raiz / "CLAUDE.md")

    def apartado(titulo: str) -> list[str]:
        m = re.search(rf"^## {titulo}\n(.*?)(?=^## |\Z)", claude_md, re.S | re.M)
        lineas = [ln.strip() for ln in (m.group(1).splitlines() if m else []) if ln.strip()]
        return [ln[2:] if ln.startswith("- ") else ln for ln in lineas]

    return {
        "herramientas": herramientas,
        "flujos": flujos,
        "stack": stack,
        "carpetas": sorted(carpetas.values(), key=lambda c: -c["archivos"]),
        "lenguajes": lenguajes.most_common(),
        "pruebas": pruebas,
        "archivos_prueba": archivos_prueba,
        "src": src,
        "ramas": ramas,
        "reglas": apartado("Reglas"),
        "estructura": apartado("Estructura"),
        "stack_previsto": apartado("Stack previsto para el piloto"),
        "documentos": len(list((raiz / "docs").glob("*.md"))),
        "comprobar": [
            ln.strip()
            for ln in leer(raiz / "tools/comprobar.sh").splitlines()
            if ln.strip() and not ln.strip().startswith(("#", "set ", "cd ", "echo"))
        ],
    }


def modelo() -> dict:
    """Cifras del modelo de Álvaro (tools/modelo_datos.py), sin nombres de empresas."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from modelo_datos import extraer

    return extraer()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("salida")
    ap.add_argument("--agentes", type=Path, default=RAIZ)
    ap.add_argument("--calendario", type=Path)
    ap.add_argument("--rama", default="")
    a = ap.parse_args()
    datos = {
        "generado": dt.datetime.now().astimezone().isoformat(timespec="minutes"),
        "commit": git("rev-parse", "--short", "HEAD").strip(),
        "oficina": agentes(a.agentes),
        "rama_agentes": a.rama or git("rev-parse", "--abbrev-ref", "HEAD", cwd=a.agentes).strip(),
        "noche": noche(RAIZ),
        "decisiones": decisiones(RAIZ),
        "terminado": terminado(RAIZ),
        "informes": informes(RAIZ),
        "actividad": actividad(RAIZ),
        "arbol": arbol(RAIZ),
        "calendario": json.loads(leer(a.calendario)) if a.calendario else [],
        # Catálogo y diagnóstico enteros, para que la IA del panel los tenga como contexto.
        "catalogo": leer(RAIZ / "docs/37-catalogo-herramientas.md"),
        "diagnostico": leer(RAIZ / "docs/38-diagnostico-empresa.md"),
        "modelo": modelo(),
        "tecnico": tecnico(RAIZ),
        "hitos": [
            {"fecha": "2027-02-12", "texto": "Proceso de referencia listo con datos inventados (D-011)"},
            {"fecha": "2027-02-15", "texto": "Primeros clientes, según el plan (D-011)"},
        ],
    }
    Path(a.salida).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
