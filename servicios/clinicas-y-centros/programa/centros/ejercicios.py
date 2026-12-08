"""Biblioteca de ejercicios propia del centro y planes de ejercicios para casa (fisio, C5).

- La **biblioteca** la hace cada centro con sus palabras: nombre, zona, cómo se hace, series y repeticiones de
  partida. Se cambia y se retira, pero no se borra.
- Cada ejercicio puede llevar una **imagen** (D5): una foto o un dibujo de la postura, en JPEG, PNG o WebP,
  guardada por su huella en la carpeta de archivos del centro. Sale en la hoja impresa del plan.
- Un **plan** se entrega al paciente impreso (A4) o por WhatsApp. Guarda una copia exacta de cada ejercicio
  tal como se le dio: cambiar luego la biblioteca no cambia lo entregado. Un plan no se modifica ni se borra;
  si cambia, se hace otro y el último es el vigente.
"""

from __future__ import annotations

import base64
import binascii
import sqlite3
from datetime import datetime
from pathlib import Path

from . import archivos
from .errores import DatoNoValido, NoEncontrado

MAX_LINEAS = 15
MAX_IMAGEN = 3 * 1024 * 1024  # una imagen por ejercicio, para la hoja impresa: no hace falta más


def _texto(valor: str | None, nombre: str, maximo: int, obligatorio: bool = False) -> str | None:
    valor = (valor or "").strip()
    if not valor:
        if obligatorio:
            raise DatoNoValido(f"Escribe {nombre}.")
        return None
    if len(valor) > maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} tiene como mucho {maximo} caracteres.")
    return valor


def _series(valor: int | None) -> int | None:
    if valor is None:
        return None
    if not 1 <= int(valor) <= 20:
        raise DatoNoValido("Las series van de 1 a 20.")
    return int(valor)


def _nombre_libre(conn: sqlite3.Connection, nombre: str, salvo: int | None = None) -> None:
    for f in conn.execute("SELECT id, nombre FROM ejercicio"):
        if f["id"] != salvo and f["nombre"].casefold() == nombre.casefold():
            raise DatoNoValido(f"Ya hay un ejercicio que se llama «{f['nombre']}».")


def crear(conn: sqlite3.Connection, nombre: str, descripcion: str, persona_id: int | None = None,
          zona: str | None = None, series: int | None = None, repeticiones: str | None = None,
          momento: datetime | None = None) -> int:
    nombre = _texto(nombre, "el nombre", 80, obligatorio=True)
    _nombre_libre(conn, nombre)
    return conn.execute(
        "INSERT INTO ejercicio (nombre, zona, descripcion, series, repeticiones, creado_por, creado_en)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (nombre, _texto(zona, "la zona", 40), _texto(descripcion, "cómo se hace", 1000, obligatorio=True),
         _series(series), _texto(repeticiones, "las repeticiones", 40), persona_id,
         (momento or datetime.now()).isoformat(timespec="seconds"))).lastrowid


def cambiar(conn: sqlite3.Connection, ejercicio_id: int, **datos) -> None:
    if not conn.execute("SELECT 1 FROM ejercicio WHERE id = ?", (ejercicio_id,)).fetchone():
        raise NoEncontrado(f"No existe el ejercicio {ejercicio_id}.")
    cambios: dict = {}
    if datos.get("nombre") is not None:
        cambios["nombre"] = _texto(datos["nombre"], "el nombre", 80, obligatorio=True)
        _nombre_libre(conn, cambios["nombre"], ejercicio_id)
    if datos.get("descripcion") is not None:
        cambios["descripcion"] = _texto(datos["descripcion"], "cómo se hace", 1000, obligatorio=True)
    for clave, nombre, maximo in (("zona", "la zona", 40), ("repeticiones", "las repeticiones", 40)):
        if datos.get(clave) is not None:  # "" lo deja vacío
            cambios[clave] = _texto(datos[clave], nombre, maximo)
    if "series" in datos and datos["series"] is not None:
        cambios["series"] = _series(datos["series"])
    if datos.get("activo") is not None:
        cambios["activo"] = int(bool(datos["activo"]))
    if cambios:
        conn.execute("UPDATE ejercicio SET " + ", ".join(f"{k} = ?" for k in cambios) + " WHERE id = ?",
                     (*cambios.values(), ejercicio_id))


def poner_imagen(conn: sqlite3.Connection, carpeta: Path | None, ejercicio_id: int,
                 contenido_base64: str | None) -> None:
    """Pone (o, con None, quita) la imagen del ejercicio. Los planes ya entregados conservan la suya."""
    if not conn.execute("SELECT 1 FROM ejercicio WHERE id = ?", (ejercicio_id,)).fetchone():
        raise NoEncontrado(f"No existe el ejercicio {ejercicio_id}.")
    if contenido_base64 is None:
        conn.execute("UPDATE ejercicio SET imagen_sha256 = NULL, imagen_mime = NULL WHERE id = ?", (ejercicio_id,))
        return
    if carpeta is None:
        raise DatoNoValido("Este programa no tiene carpeta de archivos: no se pueden guardar imágenes.")
    try:
        datos = base64.b64decode(contenido_base64, validate=True)
    except (binascii.Error, ValueError):
        raise DatoNoValido("La imagen no llega bien (base64 no válido).") from None
    if not datos:
        raise DatoNoValido("La imagen está vacía.")
    if len(datos) > MAX_IMAGEN:
        raise DatoNoValido(f"La imagen pasa de {MAX_IMAGEN // (1024 * 1024)} MB: hazla más pequeña.")
    mime = archivos.tipo_mime(datos)
    if mime is None or not mime.startswith("image/"):
        raise DatoNoValido("La imagen tiene que ser JPEG, PNG o WebP.")
    sha = archivos.escribir(carpeta, datos)
    conn.execute("UPDATE ejercicio SET imagen_sha256 = ?, imagen_mime = ? WHERE id = ?", (sha, mime, ejercicio_id))


def imagen(conn: sqlite3.Connection, carpeta: Path | None, ejercicio_id: int) -> tuple[str, bytes]:
    f = conn.execute("SELECT imagen_sha256, imagen_mime FROM ejercicio WHERE id = ?", (ejercicio_id,)).fetchone()
    if f is None:
        raise NoEncontrado(f"No existe el ejercicio {ejercicio_id}.")
    if not f["imagen_sha256"] or carpeta is None:
        raise NoEncontrado("Ese ejercicio no tiene imagen.")
    return f["imagen_mime"], archivos.leer_huella(carpeta, f["imagen_sha256"])


def imagen_de_plan(conn: sqlite3.Connection, carpeta: Path | None, plan_id: int, orden: int) -> tuple[str, bytes]:
    """La imagen tal como se entregó en el plan (aunque luego se cambiara en la biblioteca)."""
    f = conn.execute("SELECT imagen_sha256, imagen_mime FROM plan_ejercicios_linea WHERE plan_id = ? AND orden = ?",
                     (plan_id, orden)).fetchone()
    if f is None:
        raise NoEncontrado("No existe ese ejercicio en el plan.")
    if not f["imagen_sha256"] or carpeta is None:
        raise NoEncontrado("Ese ejercicio no tiene imagen.")
    return f["imagen_mime"], archivos.leer_huella(carpeta, f["imagen_sha256"])


def biblioteca(conn: sqlite3.Connection, todos: bool = False) -> list[dict]:
    """Ejercicios por zona y nombre, con cuántas veces se han dado en un plan."""
    return [dict(f) for f in conn.execute(
        "SELECT e.id, e.nombre, e.zona, e.descripcion, e.series, e.repeticiones, e.activo,"
        " e.imagen_sha256 IS NOT NULL AS tiene_imagen,"
        " (SELECT COUNT(*) FROM plan_ejercicios_linea l WHERE l.ejercicio_id = e.id) AS usos"
        " FROM ejercicio e WHERE ? OR e.activo = 1 ORDER BY e.activo DESC, IFNULL(e.zona, 'zzz'), e.nombre",
        (int(todos),))]


def entregar(conn: sqlite3.Connection, cliente_id: int, persona_id: int, titulo: str, lineas: list[dict],
             indicaciones: str | None = None, momento: datetime | None = None) -> int:
    """Crea un plan con sus ejercicios. Cada línea: `ejercicio_id` y, si cambian, `series`, `repeticiones`,
    `frecuencia` y `nota` para este paciente."""
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    if not lineas:
        raise DatoNoValido("Añade al menos un ejercicio al plan.")
    if len(lineas) > MAX_LINEAS:
        raise DatoNoValido(f"Un plan lleva como mucho {MAX_LINEAS} ejercicios: más no se hacen en casa.")
    vistos: set[int] = set()
    filas = []
    for orden, linea in enumerate(lineas, start=1):
        ej = conn.execute("SELECT * FROM ejercicio WHERE id = ?", (linea.get("ejercicio_id"),)).fetchone()
        if not ej:
            raise NoEncontrado(f"No existe el ejercicio {linea.get('ejercicio_id')}.")
        if not ej["activo"]:
            raise DatoNoValido(f"«{ej['nombre']}» está retirado de la biblioteca.")
        if ej["id"] in vistos:
            raise DatoNoValido(f"«{ej['nombre']}» está dos veces en el plan.")
        vistos.add(ej["id"])
        series = _series(linea["series"]) if linea.get("series") is not None else ej["series"]
        filas.append((orden, ej["id"], ej["nombre"], ej["descripcion"], series,
                      _texto(linea.get("repeticiones"), "las repeticiones", 40) or ej["repeticiones"],
                      _texto(linea.get("frecuencia"), "la frecuencia", 60),
                      _texto(linea.get("nota"), "la nota", 300), ej["imagen_sha256"], ej["imagen_mime"]))
    plan_id = conn.execute(
        "INSERT INTO plan_ejercicios (cliente_id, persona_id, momento, titulo, indicaciones) VALUES (?, ?, ?, ?, ?)",
        (cliente_id, persona_id, (momento or datetime.now()).isoformat(timespec="seconds"),
         _texto(titulo, "el título", 80, obligatorio=True), _texto(indicaciones, "las indicaciones", 1000))).lastrowid
    conn.executemany(
        "INSERT INTO plan_ejercicios_linea (plan_id, orden, ejercicio_id, nombre, descripcion, series, repeticiones,"
        " frecuencia, nota, imagen_sha256, imagen_mime) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(plan_id, *f) for f in filas])
    return plan_id


def plan(conn: sqlite3.Connection, plan_id: int) -> dict:
    f = conn.execute(
        "SELECT pe.*, p.nombre AS persona, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente,"
        " c.telefono FROM plan_ejercicios pe JOIN persona p ON p.id = pe.persona_id"
        " JOIN cliente c ON c.id = pe.cliente_id WHERE pe.id = ?", (plan_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el plan de ejercicios {plan_id}.")
    datos = dict(f)
    datos["lineas"] = [dict(x) for x in conn.execute(
        "SELECT orden, ejercicio_id, nombre, descripcion, series, repeticiones, frecuencia, nota,"
        " imagen_sha256 IS NOT NULL AS tiene_imagen"
        " FROM plan_ejercicios_linea WHERE plan_id = ? ORDER BY orden", (plan_id,))]
    return datos


def de_cliente(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    """Planes del cliente, el más reciente primero; el primero es el vigente."""
    ids = [f["id"] for f in conn.execute(
        "SELECT id FROM plan_ejercicios WHERE cliente_id = ? ORDER BY momento DESC, id DESC", (cliente_id,))]
    planes = [plan(conn, i) for i in ids]
    for k, p in enumerate(planes):
        p["vigente"] = k == 0
    return planes


def _cuanto(linea: dict) -> str:
    partes = []
    if linea["series"] and linea["repeticiones"]:
        partes.append(f"{linea['series']} × {linea['repeticiones']}")
    elif linea["series"]:
        partes.append(f"{linea['series']} series")
    elif linea["repeticiones"]:
        partes.append(linea["repeticiones"])
    if linea["frecuencia"]:
        partes.append(linea["frecuencia"])
    return " · ".join(partes)


def texto_whatsapp(datos: dict, centro: str) -> str:
    """Mensaje para mandar el plan por WhatsApp (lo abre la persona; nada se envía solo)."""
    nombre = (datos["cliente"] or "").split(" ")[0]
    lineas = [f"Hola, {nombre}. Estos son tus ejercicios para casa ({datos['titulo']}):", ""]
    for x in datos["lineas"]:
        cuanto = _cuanto(x)
        lineas.append(f"{x['orden']}. {x['nombre']}" + (f" — {cuanto}" if cuanto else ""))
        lineas.append(f"   {x['descripcion']}")
        if x["nota"]:
            lineas.append(f"   Importante: {x['nota']}")
    if datos["indicaciones"]:
        lineas += ["", datos["indicaciones"]]
    lineas += ["", "Si algún ejercicio te duele más de lo normal, para y avísanos.", f"{centro} · {datos['persona']}"]
    return "\n".join(lineas)
