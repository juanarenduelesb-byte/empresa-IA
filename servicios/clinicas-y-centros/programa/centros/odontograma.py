"""Odontograma (dental): estado de cada pieza y de cada cara, con numeración FDI.

Numeración FDI (dos dígitos: cuadrante y posición desde la línea media):
- Permanentes, 32 piezas: cuadrantes 1 a 4 (superior derecho, superior izquierdo, inferior izquierdo, inferior
  derecho), posiciones 1 a 8.
- Temporales (de leche), 20 piezas: cuadrantes 5 a 8, posiciones 1 a 5.

Caras: O (oclusal; en incisivos y caninos, incisal), M (mesial), D (distal), V (vestibular) y L (lingual; en
la arcada superior, palatina). Hay estados de pieza entera (ausente, implante…) y estados de cara (caries,
obturación…). Cada anotación es una fila nueva: el estado actual es la última y el historial no se pierde.
«sana» deja una pieza o cara como sin hallazgos.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from .errores import DatoNoValido, NoEncontrado

PERMANENTES = [c * 10 + p for c in (1, 2, 3, 4) for p in range(1, 9)]
TEMPORALES = [c * 10 + p for c in (5, 6, 7, 8) for p in range(1, 6)]
CARAS = {"O": "oclusal", "M": "mesial", "D": "distal", "V": "vestibular", "L": "lingual"}
ESTADOS_PIEZA = {
    "sana": "Sana",
    "ausente": "Ausente",
    "extraer": "Para extraer",
    "endodoncia": "Endodoncia",
    "corona": "Corona",
    "implante": "Implante",
    "puente": "Pieza de puente",
    "fractura": "Fractura",
}
ESTADOS_CARA = {
    "sana": "Sana",
    "caries": "Caries",
    "obturacion": "Obturación",
    "sellador": "Sellador",
    "fractura": "Fractura",
}
MAX_NOTA = 300


def es_pieza(pieza: object) -> bool:
    return isinstance(pieza, int) and not isinstance(pieza, bool) and (pieza in PERMANENTES or pieza in TEMPORALES)


def nombre_cara(pieza: int, cara: str) -> str:
    """Nombre de la cara según la pieza: incisal en incisivos y caninos, palatina en la arcada superior."""
    if cara == "O" and pieza % 10 <= 3:
        return "incisal"
    if cara == "L" and pieza // 10 in (1, 2, 5, 6):
        return "palatina"
    return CARAS[cara]


SIN_CARAS = ("ausente", "implante")


def validar(pieza: object, cara: str | None, estado: str) -> str:
    """Comprueba pieza, cara y estado. Devuelve la cara normalizada ('' = pieza entera)."""
    if not es_pieza(pieza):
        raise DatoNoValido(f"«{pieza}» no es una pieza FDI (11–48 permanentes, 51–85 temporales).")
    cara = (cara or "").upper()
    if cara and cara not in CARAS:
        raise DatoNoValido(f"Cara desconocida: «{cara}». Son O, M, D, V y L.")
    estados = ESTADOS_CARA if cara else ESTADOS_PIEZA
    if estado not in estados:
        donde = "una cara" if cara else "la pieza entera"
        raise DatoNoValido(f"«{estado}» no es un estado para {donde}. Valen: {', '.join(estados)}.")
    return cara


def anotar(
    conn: sqlite3.Connection,
    cliente_id: int,
    persona_id: int,
    pieza: int,
    estado: str,
    cara: str | None = None,
    nota: str | None = None,
    plan_linea_id: int | None = None,
    momento: str | None = None,
) -> int:
    cara = validar(pieza, cara, estado)
    if nota is not None and (not isinstance(nota, str) or len(nota) > MAX_NOTA):
        raise DatoNoValido(f"La nota tiene como mucho {MAX_NOTA} caracteres.")
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    if cara and (actual(conn, cliente_id).get(pieza) or {}).get("estado") in SIN_CARAS:
        raise DatoNoValido(f"La pieza {pieza} no está o es un implante: no se anota nada en sus caras.")
    return conn.execute(
        "INSERT INTO odontograma (cliente_id, pieza, cara, estado, nota, plan_linea_id, persona_id, momento)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (cliente_id, pieza, cara, estado, nota, plan_linea_id, persona_id,
         momento or datetime.now().isoformat(timespec="seconds")),
    ).lastrowid


def actual(conn: sqlite3.Connection, cliente_id: int) -> dict[int, dict]:
    """Estado actual por pieza: {pieza: {"estado": ..., "caras": {"O": ..., ...}}}. Solo piezas con anotaciones;
    las que quedan «sana» no salen."""
    filas = conn.execute(
        "SELECT o.pieza, o.cara, o.estado, o.nota, o.momento FROM odontograma o"
        " WHERE o.cliente_id = ? AND o.id = (SELECT MAX(id) FROM odontograma u"
        "   WHERE u.cliente_id = o.cliente_id AND u.pieza = o.pieza AND u.cara = o.cara)"
        " ORDER BY o.pieza, o.cara", (cliente_id,))
    resultado: dict[int, dict] = {}
    for f in filas:
        if f["estado"] == "sana":
            continue
        pieza = resultado.setdefault(f["pieza"], {"estado": None, "caras": {}})
        if f["cara"]:
            pieza["caras"][f["cara"]] = f["estado"]
        else:
            pieza["estado"] = f["estado"]
            pieza["nota"] = f["nota"]
    for pieza in resultado.values():
        if pieza["estado"] in SIN_CARAS:  # lo que se anotó en las caras era del diente que ya no está
            pieza["caras"] = {}
    return resultado


def historial(conn: sqlite3.Connection, cliente_id: int, pieza: int | None = None) -> list[dict]:
    if pieza is not None and not es_pieza(pieza):
        raise DatoNoValido(f"«{pieza}» no es una pieza FDI.")
    sql = ("SELECT o.id, o.pieza, o.cara, o.estado, o.nota, o.plan_linea_id, o.momento, p.nombre AS persona"
           " FROM odontograma o JOIN persona p ON p.id = o.persona_id WHERE o.cliente_id = ?")
    valores: list = [cliente_id]
    if pieza is not None:
        sql += " AND o.pieza = ?"
        valores.append(pieza)
    return [dict(f) for f in conn.execute(sql + " ORDER BY o.id DESC LIMIT 500", valores)]


def leyenda() -> dict:
    return {"permanentes": PERMANENTES, "temporales": TEMPORALES, "caras": CARAS,
            "estados_pieza": ESTADOS_PIEZA, "estados_cara": ESTADOS_CARA}
