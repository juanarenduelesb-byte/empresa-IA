"""Tareas para el paciente entre sesiones (psicología, PS3).

- Las **plantillas** las escribe cada centro con sus palabras (registro de pensamientos, actividades
  agradables, respiración…). Se cambian y se retiran, pero no se borran.
- Una **tarea entregada** se da impresa (A4) o por WhatsApp. Guarda una copia exacta del título y las
  instrucciones tal como se dieron: cambiar luego la plantilla no cambia lo entregado. No se modifica ni se
  borra; si cambia, se entrega otra.

El texto de WhatsApp lo abre la persona en su teléfono: el programa no envía nada.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from .errores import DatoNoValido, NoEncontrado


def _texto(valor: str | None, nombre: str, maximo: int, obligatorio: bool = False) -> str | None:
    valor = (valor or "").strip()
    if not valor:
        if obligatorio:
            raise DatoNoValido(f"Escribe {nombre}.")
        return None
    if len(valor) > maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} tiene como mucho {maximo} caracteres.")
    return valor


def _titulo_libre(conn: sqlite3.Connection, titulo: str, salvo: int | None = None) -> None:
    for f in conn.execute("SELECT id, titulo FROM tarea_plantilla"):
        if f["id"] != salvo and f["titulo"].casefold() == titulo.casefold():
            raise DatoNoValido(f"Ya hay una plantilla que se llama «{f['titulo']}».")


def crear_plantilla(conn: sqlite3.Connection, titulo: str, instrucciones: str, persona_id: int | None = None,
                    momento: datetime | None = None) -> int:
    titulo = _texto(titulo, "el título", 80, obligatorio=True)
    _titulo_libre(conn, titulo)
    return conn.execute(
        "INSERT INTO tarea_plantilla (titulo, instrucciones, creada_por, creada_en) VALUES (?, ?, ?, ?)",
        (titulo, _texto(instrucciones, "las instrucciones", 2000, obligatorio=True), persona_id,
         (momento or datetime.now()).isoformat(timespec="seconds"))).lastrowid


def cambiar_plantilla(conn: sqlite3.Connection, plantilla_id: int, titulo: str | None = None,
                      instrucciones: str | None = None, activa: bool | None = None) -> None:
    if not conn.execute("SELECT 1 FROM tarea_plantilla WHERE id = ?", (plantilla_id,)).fetchone():
        raise NoEncontrado(f"No existe la plantilla de tarea {plantilla_id}.")
    cambios: dict = {}
    if titulo is not None:
        cambios["titulo"] = _texto(titulo, "el título", 80, obligatorio=True)
        _titulo_libre(conn, cambios["titulo"], plantilla_id)
    if instrucciones is not None:
        cambios["instrucciones"] = _texto(instrucciones, "las instrucciones", 2000, obligatorio=True)
    if activa is not None:
        cambios["activa"] = int(bool(activa))
    if cambios:
        conn.execute("UPDATE tarea_plantilla SET " + ", ".join(f"{k} = ?" for k in cambios) + " WHERE id = ?",
                     (*cambios.values(), plantilla_id))


def plantillas(conn: sqlite3.Connection, todas: bool = False) -> list[dict]:
    """Plantillas por título, con cuántas veces se han entregado."""
    return [{**dict(f), "activa": bool(f["activa"])} for f in conn.execute(
        "SELECT p.id, p.titulo, p.instrucciones, p.activa,"
        " (SELECT COUNT(*) FROM tarea_paciente t WHERE t.plantilla_id = p.id) AS usos"
        " FROM tarea_plantilla p WHERE ? OR p.activa = 1 ORDER BY p.activa DESC, p.titulo", (int(todas),))]


def entregar(conn: sqlite3.Connection, cliente_id: int, persona_id: int, titulo: str | None = None,
             instrucciones: str | None = None, plantilla_id: int | None = None, para_cuando: str | None = None,
             momento: datetime | None = None) -> int:
    """Entrega una tarea. Con `plantilla_id`, el título y las instrucciones salen de la plantilla salvo que se
    escriban otros para este paciente."""
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    if plantilla_id is not None:
        p = conn.execute("SELECT * FROM tarea_plantilla WHERE id = ?", (plantilla_id,)).fetchone()
        if not p:
            raise NoEncontrado(f"No existe la plantilla de tarea {plantilla_id}.")
        if not p["activa"]:
            raise DatoNoValido(f"La plantilla «{p['titulo']}» está retirada.")
        titulo = (titulo or "").strip() or p["titulo"]
        instrucciones = (instrucciones or "").strip() or p["instrucciones"]
    return conn.execute(
        "INSERT INTO tarea_paciente (cliente_id, persona_id, plantilla_id, momento, titulo, instrucciones,"
        " para_cuando) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (cliente_id, persona_id, plantilla_id, (momento or datetime.now()).isoformat(timespec="seconds"),
         _texto(titulo, "el título", 80, obligatorio=True),
         _texto(instrucciones, "las instrucciones", 2000, obligatorio=True),
         _texto(para_cuando, "para cuándo", 60))).lastrowid


def una(conn: sqlite3.Connection, tarea_id: int) -> dict:
    f = conn.execute(
        "SELECT t.*, p.nombre AS persona, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente,"
        " c.nombre AS nombre_pila, c.telefono FROM tarea_paciente t JOIN persona p ON p.id = t.persona_id"
        " JOIN cliente c ON c.id = t.cliente_id WHERE t.id = ?", (tarea_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la tarea {tarea_id}.")
    return dict(f)


def de_cliente(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    """Tareas del cliente, la más reciente primero."""
    return [una(conn, f["id"]) for f in conn.execute(
        "SELECT id FROM tarea_paciente WHERE cliente_id = ? ORDER BY momento DESC, id DESC", (cliente_id,))]


def texto_whatsapp(tarea: dict, centro: str) -> str:
    """Mensaje para mandar la tarea por WhatsApp (lo abre la persona; nada se envía solo)."""
    lineas = [f"Hola, {tarea['nombre_pila']}. Te dejo la tarea para estos días: {tarea['titulo']}", "",
              tarea["instrucciones"]]
    if tarea["para_cuando"]:
        lineas += ["", f"Para: {tarea['para_cuando']}."]
    lineas += ["", "Tráela a la próxima sesión y la vemos juntos. Si algo te cuesta, no pasa nada: lo hablamos.",
               f"{centro} · {tarea['persona']}"]
    return "\n".join(lineas)
