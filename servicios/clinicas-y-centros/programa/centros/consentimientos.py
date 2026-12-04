"""Consentimientos firmados en la tablet: documento, imagen de la firma, fecha, hora y huella SHA-256.

Al firmar se compone el documento con los datos del centro y del cliente, la plantilla y la explicación que
escribe el profesional; se guarda ese texto tal cual, su huella SHA-256 (sobre el texto en UTF-8), la imagen
PNG de la firma y su huella, y la fecha y hora. Nada de eso se puede cambiar ni borrar (disparadores en la
base); retirar un consentimiento es otra fila en `consentimiento_revocado`. `verificar` recalcula las huellas
para comprobar que nadie ha tocado el documento ni la firma.

Las plantillas (`consentimientos.json`) son BORRADORES inventados sin revisión legal ni sanitaria.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import sqlite3
import struct
from datetime import datetime
from pathlib import Path

from .errores import DatoNoValido, NoEncontrado

ARCHIVO_PLANTILLAS = Path(__file__).parent / "consentimientos.json"
FIRMA_MIN, FIRMA_MAX = 100, 300 * 1024
PNG = b"\x89PNG\r\n\x1a\n"
MAX_EXPLICACION = 3000
AVISO_BORRADOR = "BORRADOR SIN REVISIÓN LEGAL. NO USAR CON CLIENTES REALES."


def plantillas() -> dict[str, dict]:
    datos = json.loads(ARCHIVO_PLANTILLAS.read_text(encoding="utf-8"))
    return {k: v for k, v in datos.items() if not k.startswith("_")}


def disponibles(nombres_perfil: list[str]) -> list[dict]:
    """Plantillas del perfil que ya tienen texto (las que no, aún no se pueden firmar)."""
    todas = plantillas()
    return [{"nombre": n, "version": todas[n]["version"], "pide_explicacion": todas[n]["pide_explicacion"],
             "parrafos": todas[n]["parrafos"]} for n in nombres_perfil if n in todas]


def huella(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def leer_firma(firma_base64: str) -> bytes:
    """Decodifica la imagen de la firma (PNG en base64, con o sin prefijo `data:image/png;base64,`)."""
    texto = (firma_base64 or "").strip().removeprefix("data:image/png;base64,")
    try:
        datos = base64.b64decode(texto, validate=True)
    except (binascii.Error, ValueError):
        raise DatoNoValido("La firma no llega bien (base64 no válido).") from None
    if not FIRMA_MIN <= len(datos) <= FIRMA_MAX:
        raise DatoNoValido("La imagen de la firma está vacía o es demasiado grande.")
    if not datos.startswith(PNG) or datos[12:16] != b"IHDR":
        raise DatoNoValido("La firma tiene que ser una imagen PNG.")
    ancho, alto = struct.unpack(">II", datos[16:24])
    if not (100 <= ancho <= 4000 and 40 <= alto <= 4000):
        raise DatoNoValido("La imagen de la firma no tiene un tamaño razonable.")
    return datos


def componer(centro: dict, cliente: dict, plantilla: str, datos: dict, explicacion: str | None,
             firmado_en: str) -> str:
    """El documento exacto que se firma. Cambiar una coma cambia la huella."""
    lineas = [
        centro["nombre"] + (f" · NIF {centro['nif']}" if centro.get("nif") else ""),
        f"CONSENTIMIENTO: {plantilla} (plantilla {datos['version']})",
        AVISO_BORRADOR,
        "",
        f"Cliente: {' '.join(x for x in (cliente['nombre'], cliente.get('apellidos')) if x)} (ficha {cliente['id']})",
        "",
        *datos["parrafos"],
    ]
    if explicacion:
        lineas += ["", "Explicación del profesional:", explicacion]
    dia = f"{firmado_en[8:10]}/{firmado_en[5:7]}/{firmado_en[:4]}"  # 04/12/2026, como lo lee el cliente
    lineas += ["", f"Firmado en el centro el {dia} a las {firmado_en[11:19]}."]
    return "\n".join(lineas)


def firmar(
    conn: sqlite3.Connection,
    cliente_id: int,
    plantilla: str,
    firma_base64: str,
    persona_id: int,
    nombres_perfil: list[str],
    explicacion: str | None = None,
    momento: datetime | None = None,
    disponibles_centro: list[dict] | None = None,
) -> int:
    """Guarda el consentimiento firmado. `nombres_perfil`: consentimientos que el sector permite.

    `disponibles_centro` (de `gestion.plantillas`): las plantillas activas del centro, con sus cambios y las
    propias; si se pasa, manda sobre `nombres_perfil` y el archivo del programa.
    """
    if disponibles_centro is not None:
        datos = next((p for p in disponibles_centro if p["nombre"] == plantilla), None)
        if datos is None:
            raise DatoNoValido(f"El centro no tiene activo el consentimiento «{plantilla[:80]}».")
    else:
        if plantilla not in nombres_perfil:
            raise DatoNoValido(f"Este sector no tiene el consentimiento «{plantilla}».")
        datos = plantillas().get(plantilla)
    if datos is None:
        raise DatoNoValido(f"El consentimiento «{plantilla}» todavía no tiene texto.")
    explicacion = (explicacion or "").strip() or None
    if datos["pide_explicacion"] and not explicacion:
        raise DatoNoValido("Este consentimiento necesita que el profesional escriba qué ha explicado.")
    if explicacion and len(explicacion) > MAX_EXPLICACION:
        raise DatoNoValido(f"La explicación tiene como mucho {MAX_EXPLICACION} caracteres.")
    firma = leer_firma(firma_base64)
    cliente = conn.execute("SELECT id, nombre, apellidos FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
    if not cliente:
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    centro = dict(conn.execute("SELECT nombre, nif FROM centro").fetchone())
    firmado_en = (momento or datetime.now()).isoformat(timespec="seconds")
    documento = componer(centro, dict(cliente), plantilla, datos, explicacion, firmado_en)
    return conn.execute(
        "INSERT INTO consentimiento (cliente_id, plantilla, version, documento, documento_sha256, firma_png,"
        " firma_sha256, firmado_en, persona_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (cliente_id, plantilla, datos["version"], documento, huella(documento.encode("utf-8")), firma,
         huella(firma), firmado_en, persona_id),
    ).lastrowid


def revocar(conn: sqlite3.Connection, consentimiento_id: int, persona_id: int, motivo: str | None = None) -> None:
    if not conn.execute("SELECT 1 FROM consentimiento WHERE id = ?", (consentimiento_id,)).fetchone():
        raise NoEncontrado(f"No existe el consentimiento {consentimiento_id}.")
    if conn.execute("SELECT 1 FROM consentimiento_revocado WHERE consentimiento_id = ?",
                    (consentimiento_id,)).fetchone():
        raise DatoNoValido("Ese consentimiento ya estaba retirado.")
    if motivo is not None and len(motivo) > 300:
        raise DatoNoValido("El motivo tiene como mucho 300 caracteres.")
    conn.execute("INSERT INTO consentimiento_revocado (consentimiento_id, revocado_en, persona_id, motivo)"
                 " VALUES (?, ?, ?, ?)",
                 (consentimiento_id, datetime.now().isoformat(timespec="seconds"), persona_id, motivo))


def vigente(conn: sqlite3.Connection, cliente_id: int, plantilla: str) -> bool:
    """¿Tiene el cliente firmado ese consentimiento y sin retirar?"""
    return conn.execute(
        "SELECT 1 FROM consentimiento c LEFT JOIN consentimiento_revocado r ON r.consentimiento_id = c.id"
        " WHERE c.cliente_id = ? AND c.plantilla = ? AND r.consentimiento_id IS NULL", (cliente_id, plantilla)
    ).fetchone() is not None


def de_cliente(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT c.id, c.plantilla, c.version, c.firmado_en, c.documento_sha256, p.nombre AS persona,"
        " r.revocado_en FROM consentimiento c JOIN persona p ON p.id = c.persona_id"
        " LEFT JOIN consentimiento_revocado r ON r.consentimiento_id = c.id WHERE c.cliente_id = ?"
        " ORDER BY c.firmado_en DESC, c.id DESC", (cliente_id,))]


def ver(conn: sqlite3.Connection, consentimiento_id: int) -> dict:
    """El consentimiento completo, con la firma como imagen, quién lo recogió y la comprobación de las huellas.

    El documento que se enseña e imprime es el texto guardado tal cual (lo que se firmó), no uno recompuesto."""
    fila = conn.execute(
        "SELECT c.*, r.revocado_en, r.motivo, TRIM(cl.nombre || ' ' || IFNULL(cl.apellidos, '')) AS cliente,"
        " p.nombre AS persona, pr.nombre AS retirado_por FROM consentimiento c"
        " JOIN cliente cl ON cl.id = c.cliente_id JOIN persona p ON p.id = c.persona_id"
        " LEFT JOIN consentimiento_revocado r ON r.consentimiento_id = c.id"
        " LEFT JOIN persona pr ON pr.id = r.persona_id WHERE c.id = ?", (consentimiento_id,)
    ).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el consentimiento {consentimiento_id}.")
    datos = dict(fila)
    firma = datos.pop("firma_png")
    datos["firma"] = "data:image/png;base64," + base64.b64encode(firma).decode("ascii")
    datos["integro"] = verificar(conn, consentimiento_id)
    return datos


def verificar(conn: sqlite3.Connection, consentimiento_id: int) -> bool:
    """Recalcula las huellas del documento y de la firma y las compara con las guardadas."""
    fila = conn.execute("SELECT documento, documento_sha256, firma_png, firma_sha256 FROM consentimiento"
                        " WHERE id = ?", (consentimiento_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el consentimiento {consentimiento_id}.")
    return (huella(fila["documento"].encode("utf-8")) == fila["documento_sha256"]
            and huella(fila["firma_png"]) == fila["firma_sha256"])
