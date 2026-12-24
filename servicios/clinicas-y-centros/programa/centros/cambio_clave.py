"""Pasar a la clave de este ordenador lo que la base guarda cifrado con la clave del ordenador anterior.

Al restaurar una copia en un ordenador nuevo cambian la base y las fotos, pero la clave del centro no: es la de este
ordenador (`cifrado.py`). Lo cifrado dentro de la base (documentos y firmas de los viajeros, medio de pago, partes
bloqueados y la clave de las notas confidenciales de cada profesional) seguía con la clave anterior y no se podía
abrir. Aquí se descifra con la de la copia y se vuelve a cifrar con la de este ordenador, sin cambiar el contenido.

- Se trabaja sobre la copia ya puesta al día y todavía aparte, antes de que sea la base del centro: si algo falla,
  la base de ahora no se ha tocado.
- Esas filas llevan disparadores que impiden cambiarlas. Se quitan y se vuelven a crear iguales en la misma
  transacción, solo en las tablas afectadas.
- Un parte bloqueado (LO 3/2018, art. 32) lleva dentro datos ya cifrados y la huella de todo el texto. Se comprueba
  la huella de antes; solo si coincide se pasan también los de dentro y se calcula la huella nueva. Si no coincide,
  se deja como está: un parte manipulado no se convierte en uno bueno.
- Lo que no abre con la clave de la copia (de un cambio de ordenador aún más antiguo) se deja igual y se cuenta.
- La contraseña del correo tiene su propio paso (`correo.cifrar_contrasena_guardada`).
"""

from __future__ import annotations

import hashlib
import json
import sqlite3

from . import cifrado, confidencial
from .errores import DatoNoValido

_APARTE = ("correo_config", "clave_notas", "parte_bloqueo")


def _pasa(texto: str, vieja: bytes, nueva: bytes) -> str:
    return cifrado.cifrar_texto(cifrado.descifrar_texto(texto, vieja), nueva)


def _pasa_dentro(dato, vieja: bytes, nueva: bytes):
    """Los valores cifrados que haya dentro de un JSON, a cualquier profundidad."""
    if isinstance(dato, dict):
        return {k: _pasa_dentro(v, vieja, nueva) for k, v in dato.items()}
    if isinstance(dato, list):
        return [_pasa_dentro(v, vieja, nueva) for v in dato]
    if isinstance(dato, str) and dato.startswith(cifrado.PREFIJO_TEXTO):
        return _pasa(dato, vieja, nueva)
    return dato


def _sueltos(conn: sqlite3.Connection, vieja: bytes, nueva: bytes) -> tuple[list[tuple], int]:
    """Cambios de las columnas `…_cifrado` y `…_cifrada`: `(tabla, {columna: valor}, rowid)`."""
    cambios, sin_abrir = [], 0
    for (tabla,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall():
        if tabla in _APARTE:
            continue
        columnas = [c[1] for c in conn.execute(f'PRAGMA table_info("{tabla}")')
                    if c[1].endswith(("_cifrado", "_cifrada"))]
        for columna in columnas:
            for rowid, valor in conn.execute(f'SELECT rowid, "{columna}" FROM "{tabla}" WHERE "{columna}" GLOB ?',
                                             (f"{cifrado.PREFIJO_TEXTO}*",)).fetchall():
                try:
                    cambios.append((tabla, {columna: _pasa(valor, vieja, nueva)}, rowid))
                except DatoNoValido:
                    sin_abrir += 1
    return cambios, sin_abrir


def _bloqueados(conn: sqlite3.Connection, vieja: bytes, nueva: bytes) -> tuple[list[tuple], int]:
    cambios, sin_abrir = [], 0
    for rowid, guardado, huella in conn.execute("SELECT rowid, copia_cifrada, huella FROM parte_bloqueo"
                                                " WHERE copia_cifrada IS NOT NULL").fetchall():
        try:
            texto = cifrado.descifrar_texto(guardado, vieja)
            if hashlib.sha256(texto.encode()).hexdigest() != huella:
                raise DatoNoValido("El parte bloqueado no coincide con su huella.")
            texto = json.dumps(_pasa_dentro(json.loads(texto), vieja, nueva), ensure_ascii=False, sort_keys=True)
        except DatoNoValido:
            sin_abrir += 1
            continue
        cambios.append(("parte_bloqueo", {"copia_cifrada": cifrado.cifrar_texto(texto, nueva),
                                          "huella": hashlib.sha256(texto.encode()).hexdigest()}, rowid))
    return cambios, sin_abrir


def _notas(conn: sqlite3.Connection, vieja: bytes, nueva: bytes) -> tuple[list[tuple], int]:
    cambios, sin_abrir = [], 0
    for persona_id, envuelta in conn.execute("SELECT persona_id, envuelta FROM clave_notas").fetchall():
        try:
            cambios.append(("clave_notas", {"envuelta": confidencial.reenvolver(envuelta, persona_id, vieja, nueva)},
                            persona_id))
        except DatoNoValido:
            sin_abrir += 1
    return cambios, sin_abrir


def pasar(conn: sqlite3.Connection, vieja: bytes, nueva: bytes) -> dict:
    """Deja lo cifrado de esa base con la clave `nueva`. Devuelve cuántos secretos pasa y cuántos no se abren."""
    if vieja == nueva:
        return {"pasados": 0, "sin_abrir": 0}
    cambios, sin_abrir = [], 0
    for paso in (_sueltos, _bloqueados, _notas):
        hechos, cerrados = paso(conn, vieja, nueva)
        cambios += hechos
        sin_abrir += cerrados
    tablas = sorted({tabla for tabla, _, _ in cambios})
    conn.execute("BEGIN")
    try:
        disparadores = [f for t in tablas for f in conn.execute(
            "SELECT name, sql FROM sqlite_master WHERE type = 'trigger' AND tbl_name = ? ORDER BY name",
            (t,)).fetchall()]
        for nombre, _ in disparadores:
            conn.execute(f'DROP TRIGGER "{nombre}"')
        for tabla, valores, rowid in cambios:
            puestos = ", ".join(f'"{c}" = ?' for c in valores)
            conn.execute(f'UPDATE "{tabla}" SET {puestos} WHERE rowid = ?', (*valores.values(), rowid))
        for _, sql in disparadores:
            conn.execute(sql)
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    return {"pasados": len(cambios), "sin_abrir": sin_abrir}
