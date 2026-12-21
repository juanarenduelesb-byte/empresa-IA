"""Validación de definiciones de workflow (P34).

Una definición es válida si:
- sus tareas tienen id único, proceso existente, tipo conocido, timeout y criterio;
- el flujo solo une tareas declaradas y todas son alcanzables desde la primera;
- las aprobaciones declaran rol y solo riesgos conocidos;
- los errores no reintentables incluyen autorización, seguridad y política, y ninguna tarea los vuelve a reintentar:
  `reintentar_solo` solo admite los tipos reintentables de P22 (repaso del 29/11: antes no se miraba).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .capacidades import catalogo
from .estados import DEFINICIONES, RAIZ
from .motor import RIESGOS
from .reintentos import REINTENTABLES

TIPOS = frozenset({"regla", "ia", "humano", "sistema"})
OBLIGATORIOS_NO_REINTENTAR = frozenset({"autorizacion", "seguridad", "politica"})


def procesos_catalogo(carpeta: Path = RAIZ / "processes" / "catalog") -> set[str]:
    return {p.name[:3] for p in carpeta.glob("P[0-9][0-9]-*.md")}


def _entero(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)  # en JSON, true no es un número de segundos


def validar(defn: dict, procesos: set[str]) -> list[str]:
    errores: list[str] = []
    tareas = defn.get("tareas", [])
    ids = [t.get("id") for t in tareas]
    if len(ids) != len(set(ids)):
        errores.append("Ids de tarea repetidos")
    for t in tareas:
        tid = t.get("id", "?")
        if t.get("proceso") not in procesos:
            errores.append(f"{tid}: proceso {t.get('proceso')} no existe en el catálogo")
        if t.get("tipo") not in TIPOS:
            errores.append(f"{tid}: tipo {t.get('tipo')} desconocido")
        if not _entero(t.get("timeout_s")) or t["timeout_s"] <= 0:
            errores.append(f"{tid}: timeout_s debe ser un entero positivo")
        if not _entero(t.get("max_intentos")) or t["max_intentos"] < 1:
            errores.append(f"{tid}: max_intentos debe ser al menos 1")
        reintentar = t.get("reintentar_solo", [])
        if not isinstance(reintentar, list) or set(reintentar) - REINTENTABLES:
            otros = sorted(set(reintentar) - REINTENTABLES) if isinstance(reintentar, list) else reintentar
            errores.append(f"{tid}: reintentar_solo solo admite {sorted(REINTENTABLES)}, no {otros}")
        if not t.get("criterio_aceptacion"):
            errores.append(f"{tid}: falta criterio de aceptación")
        caps = t.get("capacidades", [])
        if not isinstance(caps, list) or set(caps) - set(catalogo()):
            # P3: un paso solo puede pedir capacidades del catálogo (processes/capacidades.json)
            errores.append(f"{tid}: capacidades fuera del catálogo: {caps}")
        aprob = t.get("aprobacion")
        if aprob is not None and not aprob.get("rol"):
            errores.append(f"{tid}: aprobación sin rol")
        if aprob is not None and (not aprob.get("si_riesgo") or set(aprob["si_riesgo"]) - set(RIESGOS)):
            errores.append(f"{tid}: aprobación con riesgos vacíos o desconocidos (se esperan {list(RIESGOS)})")
    conocidas = set(ids)
    for de, a in defn.get("flujo", []):
        if de not in conocidas or a not in conocidas:
            errores.append(f"Flujo con tarea desconocida: {de} → {a}")
    if tareas:
        vistos, pila = set(), [tareas[0]["id"]]
        while pila:
            n = pila.pop()
            if n in vistos:
                continue
            vistos.add(n)
            pila.extend(a for de, a in defn.get("flujo", []) if de == n)
        sueltas = conocidas - vistos
        if sueltas:
            errores.append(f"Tareas inalcanzables: {sorted(sueltas)}")
    falta = OBLIGATORIOS_NO_REINTENTAR - set(defn.get("errores", {}).get("no_reintentar", []))
    if falta:
        errores.append(f"Deben ser no reintentables: {sorted(falta)}")
    return errores


def validar_archivo(nombre: str = "ciclo-encargo", carpeta: Path = DEFINICIONES) -> list[str]:
    defn = json.loads((carpeta / f"{nombre}.json").read_text(encoding="utf-8"))
    return validar(defn, procesos_catalogo())


class DefinicionNoValida(ValueError):
    pass


# Definiciones de las que se puede crear un plan (P1). Lista cerrada: el nombre nunca llega de fuera hasta un archivo.
PLANIFICABLES = frozenset({"apertura-siniestro"})


def cargar_definicion(nombre: str, carpeta: Path = DEFINICIONES) -> dict:
    """Carga una definición planificable y la valida; si no es válida, no se usa (P34)."""
    if nombre not in PLANIFICABLES:
        raise DefinicionNoValida(f"No hay plan para la definición {nombre!r}")
    defn = json.loads((carpeta / f"{nombre}.json").read_text(encoding="utf-8"))
    errores = validar(defn, procesos_catalogo())
    if errores:
        raise DefinicionNoValida(f"{nombre}: {'; '.join(errores)}")
    return defn


def huella_definicion(defn: dict) -> str:
    """SHA-256 del contenido de la definición (claves ordenadas). El plan la guarda al crearse para que la puerta note
    un cambio aunque nadie haya subido la versión (repaso del 20/12)."""
    return hashlib.sha256(json.dumps(defn, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def cambio_desde_el_plan(contenido: dict, defn: dict) -> bool:
    """¿La definición vigente ya no es la del plan? Versión distinta, o la misma versión con otro contenido. Los planes
    anteriores al 20/12 no guardan la huella y solo se compara la versión."""
    huella = contenido.get("huella")
    return defn["version"] != contenido.get("version") or (huella is not None and huella != huella_definicion(defn))


def predecesores(defn: dict, paso: str) -> list[str]:
    return [de for de, a in defn.get("flujo", []) if a == paso]
