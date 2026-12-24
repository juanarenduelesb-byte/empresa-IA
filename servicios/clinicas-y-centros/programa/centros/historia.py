"""Historia clínica común de salud (C5): la usan fisio y, después, psicología y nutrición.

Dos partes:
- **Valoración** (motivo, antecedentes, alergias, medicación, hábitos, exploración y objetivos) guardada por
  versiones: cada cambio es una versión nueva con quién y cuándo, y se ven todas.
- **Evolución**: las notas de cada sesión (`sesiones.py`) con la escala de dolor de 0 a 10 (EVA) si se midió.

La escriben y la leen dirección y profesionales; recepción no (datos de salud). Las alergias y la medicación
salen como aviso en cada cita, porque quien da la cita también tiene que saberlo.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from .clientes import _sin_nada
from .errores import Conflicto, DatoNoValido, NoEncontrado

# (clave, etiqueta, máximo de caracteres) en el orden en que se ven y se imprimen.
CAMPOS = [
    ("motivo", "Motivo de consulta", 1000),
    ("antecedentes", "Antecedentes", 2000),
    ("alergias", "Alergias", 300),
    ("medicacion", "Medicación", 500),
    ("habitos", "Hábitos y vida diaria", 1000),
    ("exploracion", "Exploración y valoración", 3000),
    ("objetivos", "Objetivos", 1000),
]
AVISAN_EN_CITA = ("alergias", "medicacion")


def _limpio(valor: str | None, etiqueta: str, maximo: int) -> str | None:
    valor = (valor or "").strip()
    if not valor:
        return None
    if len(valor) > maximo:
        raise DatoNoValido(f"{etiqueta} tiene como mucho {maximo} caracteres.")
    return valor


def _destino(animal: bool) -> tuple[str, str]:
    """Tabla y columna de la historia: la del cliente o (veterinaria, V1) la de cada animal."""
    return ("historia_animal", "animal_id") if animal else ("historia_clinica", "cliente_id")


def guardar(conn: sqlite3.Connection, cliente_id: int, persona_id: int, datos: dict,
            momento: datetime | None = None, animal: bool = False, version_vista: int | None = None) -> int:
    """Guarda una versión nueva de la valoración. Si no cambia nada respecto a la última, no crea otra.

    Con `animal=True`, `cliente_id` es el id del animal y la historia es la suya (veterinaria). `version_vista` es la
    versión con la que se abrió la pantalla (0 si no había): si ya hay otra más nueva, no se guarda, porque quitaría
    lo que acaba de apuntar otra persona."""
    tabla, columna = _destino(animal)
    if not conn.execute(f"SELECT 1 FROM {'animal' if animal else 'cliente'} WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el {'animal' if animal else 'cliente'} {cliente_id}.")
    desconocidas = set(datos) - {c for c, _, _ in CAMPOS}
    if desconocidas:
        raise DatoNoValido(f"La historia no tiene el apartado «{sorted(desconocidas)[0]}».")
    valores = {c: _limpio(datos.get(c), e, m) for c, e, m in CAMPOS}
    if not any(valores.values()):
        raise DatoNoValido("Escribe al menos un apartado de la historia.")
    ultima = actual(conn, cliente_id, animal)
    if version_vista is not None and version_vista != (ultima["version"] if ultima else 0):
        raise Conflicto("Otra persona ha guardado una versión nueva de la valoración mientras la tenías abierta. No se"
                        " ha guardado nada: copia lo que has escrito, vuelve a abrirla y añádelo.")
    if ultima and all(ultima[c] == valores[c] for c, _, _ in CAMPOS):
        return ultima["id"]
    version = (ultima["version"] + 1) if ultima else 1
    return conn.execute(
        f"INSERT INTO {tabla} ({columna}, version, persona_id, momento, " + ", ".join(c for c, _, _ in CAMPOS)
        + ") VALUES (?, ?, ?, ?" + ", ?" * len(CAMPOS) + ")",
        (cliente_id, version, persona_id, (momento or datetime.now()).isoformat(timespec="seconds"),
         *[valores[c] for c, _, _ in CAMPOS])).lastrowid


def _select(animal: bool) -> str:
    tabla, columna = _destino(animal)
    return f"SELECT h.*, p.nombre AS persona FROM {tabla} h JOIN persona p ON p.id = h.persona_id WHERE h.{columna} = ?"


def actual(conn: sqlite3.Connection, cliente_id: int, animal: bool = False) -> dict | None:
    fila = conn.execute(_select(animal) + " ORDER BY h.version DESC LIMIT 1", (cliente_id,)).fetchone()
    return dict(fila) if fila else None


def versiones(conn: sqlite3.Connection, cliente_id: int, animal: bool = False) -> list[dict]:
    """Todas las versiones, la más reciente primero, con qué apartados cambiaron respecto a la anterior."""
    filas = [dict(f) for f in conn.execute(_select(animal) + " ORDER BY h.version", (cliente_id,))]
    anterior: dict | None = None
    for f in filas:
        f["cambios"] = [e for c, e, _ in CAMPOS if (anterior or {}).get(c) != f[c]]
        anterior = f
    return list(reversed(filas))


def evolucion_dolor(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    """Serie de la escala de dolor para la gráfica: una medida por nota, de la más antigua a la más reciente.
    Las notas corregidas no cuentan (cuenta la corrección)."""
    filas = [dict(f) for f in conn.execute(
        "SELECT n.id, n.dolor, COALESCE(ci.inicio, n.momento) AS fecha, n.zona, n.corrige_id"
        " FROM nota_sesion n LEFT JOIN cita ci ON ci.id = n.cita_id"
        " WHERE n.cliente_id = ? AND n.dolor IS NOT NULL ORDER BY fecha, n.id", (cliente_id,))]
    corregidas = {f["corrige_id"] for f in conn.execute(
        "SELECT corrige_id FROM nota_sesion WHERE cliente_id = ? AND corrige_id IS NOT NULL", (cliente_id,))}
    return [{"fecha": f["fecha"], "dolor": f["dolor"], "zona": f["zona"]} for f in filas if f["id"] not in corregidas]


def alertas(conn: sqlite3.Connection, cliente_ids: list[int]) -> dict[int, list[str]]:
    """Avisos de la última versión de la historia para cada cliente: alergias y medicación con contenido."""
    if not cliente_ids:
        return {}
    marcas = ",".join("?" * len(cliente_ids))
    salida: dict[int, list[str]] = {}
    for f in conn.execute(
            "SELECT h.cliente_id, h.alergias, h.medicacion FROM historia_clinica h WHERE h.cliente_id IN ("
            + marcas + ") AND h.version = (SELECT MAX(version) FROM historia_clinica WHERE cliente_id = h.cliente_id)",
            list(cliente_ids)):
        avisos = [f"{e}: {f[c]}" for c, e, _ in CAMPOS if c in AVISAN_EN_CITA and f[c] and not _sin_nada(f[c])]
        if avisos:
            salida[f["cliente_id"]] = avisos
    return salida
