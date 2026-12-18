"""Saca del modelo de Álvaro (Excel) las cifras que enseña el panel de control.

Lee los valores que el Excel tiene guardados (los del último recálculo), sin
fórmulas y sin librerías externas: zipfile y ElementTree, como negocio_texto.py.
Solo se leen cifras agregadas: de la hoja Clientes no sale ningún nombre de empresa.

Uso: python3 tools/modelo_datos.py [ARCHIVO.xlsx]  -> JSON por la salida estándar
"""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MODELO = RAIZ / "negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.xlsx"
FICHA = MODELO.with_suffix(".md")
NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}
MESES = "F G H I J K L M N O P Q R S T U V W X Y Z AA AB AC".split()


def leer(path: Path) -> dict[str, dict[str, object]]:
    """Devuelve {hoja: {"B4": valor}} con los valores guardados."""
    zf = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in zf.namelist():
        for si in ET.fromstring(zf.read("xl/sharedStrings.xml")).findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
    wb = ET.fromstring(zf.read("xl/workbook.xml"))
    rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    destino = {r.get("Id"): r.get("Target") for r in rels.findall("rel:Relationship", NS)}
    out: dict[str, dict[str, object]] = {}
    for s in wb.find("m:sheets", NS).findall("m:sheet", NS):
        t = destino.get(s.get(f"{{{NS['r']}}}id"), "").lstrip("/")
        ruta = t if t.startswith("xl/") else "xl/" + t
        celdas: dict[str, object] = {}
        for c in ET.fromstring(zf.read(ruta)).iter(f"{{{NS['m']}}}c"):
            v, tipo = c.find("m:v", NS), c.get("t")
            if tipo == "inlineStr":
                celdas[c.get("r")] = "".join(x.text or "" for x in c.iter(f"{{{NS['m']}}}t"))
            elif v is None or v.text is None:
                continue
            elif tipo == "s":
                celdas[c.get("r")] = shared[int(v.text)]
            elif tipo in ("str", "e"):
                celdas[c.get("r")] = v.text
            elif tipo == "b":
                celdas[c.get("r")] = v.text == "1"
            else:
                f = float(v.text)
                celdas[c.get("r")] = int(f) if f.is_integer() else round(f, 4)
        out[s.get("name")] = celdas
    return out


def extraer(path: Path = MODELO) -> dict:
    if not path.exists():
        return {}
    x = leer(path)

    def g(hoja, ref, defecto=None):
        return x.get(hoja, {}).get(ref, defecto)

    def fila(hoja, r, cols=MESES):
        return [g(hoja, f"{c}{r}", 0) or 0 for c in cols]

    op, mi, ue, ms, bp = "Oferta_Programas", "Mercados_interesantes", "UE_Programas", "Mercado_Sizing", "BP"
    programas = []
    for i, r in enumerate(range(23, 39)):
        m, u, s = 12 + i, 17 + i, 12 + i
        programas.append(
            {
                "id": g(op, f"D{r}"),
                "sector": g(op, f"E{r}"),
                "nombre": g(op, f"F{r}"),
                "que": g(op, f"G{r}"),
                "riesgo": g(op, f"H{r}"),
                "precio": g(op, f"I{r}"),
                "mant": g(op, f"J{r}"),
                "lanzamiento": g(op, f"K{r}"),
                "horas": g(op, f"L{r}"),
                "hecho": g(op, f"W{r}"),
                "horas_pend": g(op, f"X{r}"),
                "coste_a1": g(op, f"Q{r}"),
                "margen_a1": g(op, f"R{r}"),
                "margen_pct": g(op, f"S{r}"),
                "valor_3a": g(op, f"U{r}"),
                "filtros": [g(mi, f"{c}{m}") for c in "IJKL"],
                "motivo": g(mi, f"N{m}"),
                "notas": [g(mi, f"{c}{m}") for c in ("O", "Q", "S", "U", "W", "Y", "AA")],
                "evidencia": [g(mi, f"{c}{m}") for c in ("P", "R", "T", "V", "X", "Z", "AB")],
                "total": g(mi, f"AC{m}"),
                "estado": g(mi, f"AE{m}"),
                "ranking": g(mi, f"AF{m}"),
                "elegido": g(mi, f"AG{m}") == "Sí",
                "comprador": g(mi, f"G{m}"),
                "competencia": g(ue, f"P{u}"),
                "ahorro_3a": g(ue, f"Q{u}"),
                "cac": g(ue, f"K{u}"),
                "ltv": g(ue, f"N{u}"),
                "ltv_cac": g(ue, f"O{u}"),
                "lectura": g(ue, f"S{u}"),
                "base": g(ms, f"F{s}"),
                "base_que": g(ms, f"G{s}"),
                "obj_es": g(ms, f"I{s}"),
                "obj_mad": g(ms, f"K{s}"),
                "tam": g(ms, f"N{s}"),
                "sam": g(ms, f"O{s}"),
                "clientes_a3": g(ms, f"Q{s}"),
                "licencias_24m": sum(fila(bp, 41 + i)) * (g(bp, "F15", 1) or 1),
            }
        )
    criterios = [
        {
            "codigo": g("Ponderacion", f"D{r}"),
            "nombre": g("Ponderacion", f"E{r}"),
            "mide": g("Ponderacion", f"F{r}"),
            "peso": g("Ponderacion", f"G{r}"),
        }
        for r in range(12, 19)
    ]
    supuestos = [{"que": g(bp, f"D{r}"), "valor": g(bp, f"F{r}")} for r in range(11, 24) if g(bp, f"D{r}")]
    supuestos += [
        {"que": g(op, f"D{r}"), "valor": g(op, f"G{r}"), "nota": g(op, f"H{r}")}
        for r in range(11, 21)
        if g(op, f"D{r}")
    ]
    fijos = [{"que": g(bp, f"D{r}"), "valor": g(bp, f"F{r}")} for r in range(26, 33)]
    fin = [
        {"que": g("Fin_Supuestos", f"D{r}"), "valor": g("Fin_Supuestos", f"F{r}"), "nota": g("Fin_Supuestos", f"H{r}")}
        for r in range(11, 28)
        if g("Fin_Supuestos", f"D{r}")
    ]

    def bloque(hoja, filas):
        return [
            {
                "fila": r,
                "que": g(hoja, f"D{r}") or g(hoja, f"E{r}"),
                "meses": fila(hoja, r),
                "a1": g(hoja, f"AD{r}"),
                "a2": g(hoja, f"AE{r}"),
            }
            for r in filas
            if g(hoja, f"D{r}") or g(hoja, f"E{r}")
        ]

    periodos = [g(bp, f"{c}37") for c in MESES]
    clientes = x.get("Clientes", {})
    resumen_clientes: dict[str, dict[str, int]] = {}
    for ref, v in clientes.items():
        m = re.fullmatch(r"F(\d+)", ref)
        if not m or int(m.group(1)) < 12 or not v:
            continue
        r = m.group(1)
        d = resumen_clientes.setdefault(str(v), {"A": 0, "B": 0, "C": 0, "Excluida": 0, "total": 0, "revisar": 0})
        pr = clientes.get(f"U{r}")
        if pr in d:
            d[pr] += 1
        d["total"] += 1
        if "Revisar fuente" in str(clientes.get(f"AF{r}", "")):
            d["revisar"] += 1
    embudo = [{"estado": g("Embudo", f"D{r}"), "n": g("Embudo", f"E{r}", 0)} for r in range(12, 20)]
    cambios = [
        {
            "donde": g("Cambios_v4", f"E{r}"),
            "que": str(g("Cambios_v4", f"F{r}", "")).split(" Motivo:")[0],
            "efecto": g("Cambios_v4", f"G{r}"),
        }
        for r in range(12, 30)
        if isinstance(g("Cambios_v4", f"D{r}"), int)
    ]
    pendientes = [g("Cambios_v4", f"E{r}") for r in range(12, 40) if g("Cambios_v4", f"D{r}") == "·"]
    return {
        "archivo": str(path.relative_to(RAIZ)) if path.is_relative_to(RAIZ) else path.name,
        "ficha": str(FICHA.relative_to(RAIZ)) if FICHA.exists() else "",
        "version": g("Cover", "B5"),
        "titulo": g("Cover", "B4"),
        "escenario": g(bp, "G11"),
        "periodos": periodos,
        "programas": programas,
        "criterios": criterios,
        "umbral": g("Ponderacion", "G22"),
        "reserva": g("Ponderacion", "G23"),
        "minimo": g("Ponderacion", "G24"),
        "supuestos": supuestos,
        "fijos": fijos,
        "fin": fin,
        "bp": bloque(bp, [81, 82, 83, 84, 85, 87, 88, 89, 91, 92, 93, 95, 96, 99, 100, 102, 103, 104, 105]),
        "pyg": bloque("PyG", range(15, 38)),
        "balance": bloque("Balance", range(16, 36)),
        "caja": bloque("Cash_Flow", range(15, 35)),
        "caja_min": g("Cash_Flow", "F39"),
        "caja_min_mes": g("Cash_Flow", "F40"),
        "falta_caja": g("Cash_Flow", "F41"),
        "is": [
            {"que": g("Fin_Supuestos", f"D{r}"), "a1": g("Fin_Supuestos", f"F{r}"), "a2": g("Fin_Supuestos", f"G{r}")}
            for r in range(31, 37)
        ],
        "mercado_total": {
            "obj_es": g(ms, "I28"),
            "obj_mad": g(ms, "K28"),
            "tam": g(ms, "N28"),
            "sam": g(ms, "O28"),
            "clientes_a3": g(ms, "Q28"),
            "lic_bp": g(ms, "Q32"),
            "check": g(ms, "R32"),
        },
        "clientes": resumen_clientes,
        "embudo": embudo,
        "cambios": cambios,
        "pendientes": pendientes,
    }


if __name__ == "__main__":
    print(json.dumps(extraer(Path(sys.argv[1]) if len(sys.argv) > 1 else MODELO), ensure_ascii=False, indent=1))
