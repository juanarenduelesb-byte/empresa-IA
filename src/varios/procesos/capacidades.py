"""Catálogo de capacidades y validación de parámetros (P3, P21; D-056 propuesta).

El catálogo es `processes/capacidades.json`. Aquí solo hay código puro: cargarlo, comprobar los parámetros contra las
entradas declaradas (denegar por defecto: ni campos de más ni de menos) y redactar lo que no debe quedar en el registro
de uso. Quién puede usar qué lo decide la puerta (`varios.db.puerta`).
"""

from __future__ import annotations

import json
import uuid
from datetime import date
from functools import lru_cache

from .estados import RAIZ

CATALOGO = RAIZ / "processes" / "capacidades.json"
ESTADOS_USABLES = frozenset({"tested", "approved"})
TIPOS_ENTRADA = frozenset({"texto", "uuid", "fecha"})
REDACTADO = "[redactado]"
LARGO_REGISTRO = 200  # en el registro de uso, ningún texto pasa de aquí


class ParametrosNoValidos(ValueError):
    pass


@lru_cache(maxsize=1)
def catalogo() -> dict[str, dict]:
    datos = json.loads(CATALOGO.read_text(encoding="utf-8"))
    return {c["id"]: c for c in datos["capacidades"]}


def validar_catalogo(caps: dict[str, dict] | None = None) -> list[str]:
    errores = []
    for cid, c in (caps or catalogo()).items():
        for campo in ("finalidad", "dueno", "estado", "riesgo", "timeout_s", "entradas", "datos"):
            if campo not in c:
                errores.append(f"{cid}: falta {campo}")
        if c.get("externa") and not c.get("requiere_aprobacion"):
            errores.append(f"{cid}: una acción externa necesita aprobación (CLAUDE.md)")
        if not c.get("simulada"):
            errores.append(f"{cid}: en el piloto todas las capacidades son simuladas (D-011)")
        for nombre, spec in c.get("entradas", {}).items():
            if spec.get("tipo") not in TIPOS_ENTRADA:
                errores.append(f"{cid}.{nombre}: tipo {spec.get('tipo')} desconocido")
        if set(c.get("redactar", [])) - set(c.get("entradas", {})):
            errores.append(f"{cid}: redacta campos que no son entradas")
    return errores


def validar_parametros(cap: dict, parametros: object) -> dict:
    """Devuelve los parámetros normalizados o lanza ParametrosNoValidos. Nunca interpola nada."""
    if not isinstance(parametros, dict):
        raise ParametrosNoValidos("Los parámetros van en un objeto")
    entradas = cap["entradas"]
    sobran, faltan = set(parametros) - set(entradas), set(entradas) - set(parametros)
    if sobran or faltan:
        raise ParametrosNoValidos(f"Sobran {sorted(sobran)} y faltan {sorted(faltan)}")
    limpio = {}
    for nombre, spec in entradas.items():
        v = parametros[nombre]
        if not isinstance(v, str):
            raise ParametrosNoValidos(f"{nombre}: se espera texto")
        try:
            if spec["tipo"] == "uuid":
                v = str(uuid.UUID(v))
            elif spec["tipo"] == "fecha":
                v = date.fromisoformat(v).isoformat()
        except ValueError as e:
            raise ParametrosNoValidos(f"{nombre}: no es un {spec['tipo']}") from e
        if spec["tipo"] == "texto" and (not v.strip() or len(v) > spec.get("max", 2000)):
            raise ParametrosNoValidos(f"{nombre}: vacío o de más de {spec.get('max', 2000)} caracteres")
        limpio[nombre] = v
    return limpio


def redactar(cap: dict | None, parametros: object) -> dict:
    """Lo que queda en `uso_herramienta`: sin los campos marcados y sin textos largos. Si los parámetros ni siquiera
    son un objeto, solo se dice de qué tipo eran."""
    if not isinstance(parametros, dict):
        return {"_tipo": type(parametros).__name__}
    ocultar = set(cap.get("redactar", [])) if cap else set(parametros)  # capacidad desconocida: se oculta todo
    salida = {}
    for k, v in list(parametros.items())[:20]:
        k = str(k)[:60]
        salida[k] = REDACTADO if k in ocultar else (v[:LARGO_REGISTRO] if isinstance(v, str) else type(v).__name__)
    return salida
