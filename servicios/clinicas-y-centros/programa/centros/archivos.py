"""Archivos de la ficha: fotos antes y después y documentos, guardados en una carpeta junto a la base.

Cada archivo se guarda con el nombre de su huella SHA-256 (`carpeta/ab/abcdef…`), nunca con el nombre que
trae, así que no se puede escribir fuera de la carpeta ni pisar otro archivo. El tipo se comprueba por los
primeros bytes (JPEG, PNG o WebP para fotos; además PDF para documentos), no por lo que diga quien lo sube.
Al leerlo se recalcula la huella: si el archivo se ha cambiado en el disco, no se entrega.

Las fotos piden que el cliente tenga firmado y sin retirar el consentimiento «Fotos antes y después» cuando el
sector lo tiene en su perfil (estética). Eso lo comprueba quien llama (la API), que conoce el perfil.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import sqlite3
from datetime import datetime
from pathlib import Path

from . import disco
from .errores import DatoNoValido, NoEncontrado

MAX_BYTES = 8 * 1024 * 1024
TIPOS = ("foto_antes", "foto_despues", "documento")
CONSENTIMIENTO_FOTOS = "Fotos antes y después"


def tipo_mime(datos: bytes) -> str | None:
    if datos.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if datos.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if datos[:4] == b"RIFF" and datos[8:12] == b"WEBP":
        return "image/webp"
    if datos.startswith(b"%PDF-"):
        return "application/pdf"
    return None


def _ruta(carpeta: Path, sha: str) -> Path:
    return carpeta / sha[:2] / sha


def guardar(
    conn: sqlite3.Connection,
    carpeta: Path,
    cliente_id: int,
    tipo: str,
    contenido_base64: str,
    persona_id: int,
    zona: str | None = None,
    cita_id: int | None = None,
    nota: str | None = None,
    momento: datetime | None = None,
) -> int:
    if tipo not in TIPOS:
        raise DatoNoValido(f"Tipo de archivo desconocido: «{tipo}».")
    for nombre, valor, maximo in (("zona", zona, 60), ("nota", nota, 300)):
        if valor is not None and len(valor) > maximo:
            raise DatoNoValido(f"«{nombre}» tiene como mucho {maximo} caracteres.")
    try:
        datos = base64.b64decode(contenido_base64 or "", validate=True)
    except (binascii.Error, ValueError):
        raise DatoNoValido("El archivo no llega bien (base64 no válido).") from None
    if not datos:
        raise DatoNoValido("El archivo está vacío.")
    if len(datos) > MAX_BYTES:
        raise DatoNoValido(f"El archivo pasa de {MAX_BYTES // (1024 * 1024)} MB.")
    mime = tipo_mime(datos)
    if mime is None or (tipo != "documento" and not mime.startswith("image/")):
        raise DatoNoValido("Solo se guardan fotos JPEG, PNG o WebP y, como documento, también PDF.")
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    if cita_id is not None:
        cita = conn.execute("SELECT cliente_id FROM cita WHERE id = ?", (cita_id,)).fetchone()
        if not cita:
            raise NoEncontrado(f"No existe la cita {cita_id}.")
        if cita["cliente_id"] != cliente_id:
            raise DatoNoValido("La cita es de otro cliente.")
    sha = escribir(carpeta, datos)
    return conn.execute(
        "INSERT INTO archivo_cliente (cliente_id, tipo, zona, cita_id, sha256, mime, tamano, nota, persona_id,"
        " momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (cliente_id, tipo, zona, cita_id, sha, mime, len(datos), nota, persona_id,
         (momento or datetime.now()).isoformat(timespec="seconds")),
    ).lastrowid


def escribir(carpeta: Path, datos: bytes) -> str:
    """Guarda los bytes con el nombre de su huella y devuelve la huella. Si ya estaban y están bien, no se reescriben;
    si el del disco se ha estropeado, volver a subirlo lo arregla (24/12)."""
    sha = hashlib.sha256(datos).hexdigest()
    destino = _ruta(Path(carpeta), sha)
    if not destino.is_file() or hashlib.sha256(destino.read_bytes()).hexdigest() != sha:
        disco.escribe(destino, datos)
    return sha


def esta_bien(ruta: Path) -> bool:
    """El archivo del disco es el que dice su nombre (se llaman por su huella)."""
    return hashlib.sha256(ruta.read_bytes()).hexdigest() == ruta.name


def leer_huella(carpeta: Path, sha: str) -> bytes:
    """Los bytes guardados con esa huella, después de comprobar que el archivo del disco no ha cambiado."""
    ruta = _ruta(Path(carpeta), sha)
    if not ruta.is_file():
        raise NoEncontrado("El archivo no está en la carpeta del centro (¿se ha movido o borrado?).")
    datos = ruta.read_bytes()
    if hashlib.sha256(datos).hexdigest() != sha:
        raise DatoNoValido("El archivo del disco no coincide con el que se guardó: se ha modificado.")
    return datos


def de_cliente(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    """Archivos del cliente; las fotos de la misma zona salen juntas para compararlas."""
    return [dict(f) for f in conn.execute(
        "SELECT a.id, a.tipo, a.zona, a.cita_id, a.mime, a.tamano, a.nota, a.momento, p.nombre AS persona"
        " FROM archivo_cliente a JOIN persona p ON p.id = a.persona_id WHERE a.cliente_id = ?"
        " ORDER BY IFNULL(a.zona, ''), a.momento, a.id", (cliente_id,))]


def leer(conn: sqlite3.Connection, carpeta: Path, archivo_id: int) -> tuple[dict, bytes]:
    """Devuelve los datos del archivo y su contenido, después de comprobar que la huella cuadra."""
    fila = conn.execute("SELECT * FROM archivo_cliente WHERE id = ?", (archivo_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el archivo {archivo_id}.")
    return dict(fila), leer_huella(carpeta, fila["sha256"])
