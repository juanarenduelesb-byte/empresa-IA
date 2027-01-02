#!/usr/bin/env python3
"""Lo que el asistente de la oficina sabe del proyecto y los invitados no ven: plan, precios, decisiones de socios.

    python3 tools/faro_privado.py CEREBRO_DE_LA_OFICINA.json CARPETA

Compara el cerebro completo (oficina/brain.json) con el que está puesto en la oficina (el de invitados) y deja en
CARPETA, fuera del repositorio, los trozos que faltan o han cambiado,
en archivos que caben en un documento de la base de datos.
Se guardan en la zona privada del dueño, data/users/<su id>/lists/docs: nunca en una colección compartida.
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Ni respuestas de examen, ni manuales de Claude, ni diarios de trabajo: no ayudan a contestar y tapan lo que sí
FUERA = ("processes/examenes-puestos/", "claude/", "precedents/oficina/", "web/", "CLAUDE.md",
         "docs/21-", "docs/informes/20", "docs/atlas/")
TOPE = 200_000  # bytes por documento; la base admite 256 KiB


def trozos(cerebro):
    docs = {d["id"]: d for d in cerebro["docs"]}
    return [{"p": docs[c["d"]]["p"], "t": docs[c["d"]]["t"], "h": c["h"], "x": c["t"]} for c in cerebro["chunks"]]


def faltan(todo, puesto):
    hay = {(c["p"], c["h"], c["x"]) for c in trozos(puesto)}
    return [c for c in trozos(todo) if (c["p"], c["h"], c["x"]) not in hay and not c["p"].startswith(FUERA)]


def reparte(lista, tope=TOPE):
    partes, actual, peso = [], [], 0
    for c in lista:
        n = len(json.dumps(c, ensure_ascii=False).encode())
        if actual and peso + n > tope:
            partes.append(actual)
            actual, peso = [], 0
        actual.append(c)
        peso += n
    return partes + ([actual] if actual else [])


def main(puesto, carpeta):
    carpeta = os.path.abspath(carpeta)
    if os.path.commonpath([carpeta, ROOT]) == ROOT:
        raise SystemExit("La carpeta tiene que estar fuera del repositorio")
    with open(os.path.join(ROOT, "oficina", "brain.json"), encoding="utf-8") as f:
        todo = json.load(f)
    with open(puesto, encoding="utf-8") as f:
        partes = reparte(faltan(todo, json.load(f)))
    os.makedirs(carpeta, exist_ok=True)
    for viejo in glob.glob(os.path.join(carpeta, "d*.json")):
        os.remove(viejo)
    for i, C in enumerate(partes):
        with open(os.path.join(carpeta, f"d{i}.json"), "w", encoding="utf-8") as f:
            json.dump({"de": todo["built"], "n": len(partes), "C": C}, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{sum(map(len, partes))} trozos en {len(partes)} documentos, del {todo['built']}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
