"""Base de datos local del centro: un archivo SQLite con migraciones propias (D-041).

Las migraciones son archivos `migraciones/NNNN_nombre.sql` que se aplican en orden. La versión aplicada se
guarda en `PRAGMA user_version`, que SQLite reserva para esto, así que no hace falta otra tabla ni otra
herramienta (Alembic es para PostgreSQL en el resto del repositorio).
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

CARPETA_MIGRACIONES = Path(__file__).parent / "migraciones"
_NOMBRE = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")


def migraciones() -> list[tuple[int, Path]]:
    """Migraciones disponibles, en orden. Falla si falta un número o hay uno repetido."""
    lista = []
    for ruta in CARPETA_MIGRACIONES.iterdir():
        m = _NOMBRE.match(ruta.name)
        if m:
            lista.append((int(m.group(1)), ruta))
    lista.sort()
    numeros = [n for n, _ in lista]
    if numeros != list(range(1, len(numeros) + 1)):
        raise RuntimeError(f"Migraciones con huecos o repetidas: {numeros}")
    return lista


def version(conn: sqlite3.Connection) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def migrar(conn: sqlite3.Connection) -> int:
    """Aplica las migraciones pendientes, cada una en su transacción. Devuelve la versión final."""
    actual = version(conn)
    for numero, ruta in migraciones():
        if numero <= actual:
            continue
        sql = ruta.read_text(encoding="utf-8")
        # executescript hace COMMIT antes de empezar; la transacción se abre dentro del propio script.
        conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {numero};\nCOMMIT;")
        actual = numero
    return actual


def abrir(ruta: str | Path = ":memory:", hilos: bool = False) -> sqlite3.Connection:
    """Abre (o crea) la base del centro, con claves ajenas activas, y la deja migrada.

    `hilos=True` deja usar la conexión desde otros hilos (el servidor, que la protege con un candado).
    """
    # transacciones explícitas con `transaccion`
    conn = sqlite3.connect(str(ruta), isolation_level=None, check_same_thread=not hilos)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if str(ruta) != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")
    migrar(conn)
    return conn


class transaccion:
    """`with transaccion(conn):` agrupa varias escrituras; si algo falla, no queda ninguna.

    Se puede anidar: dentro de otra transacción abre un punto de guardado (SAVEPOINT), así que, por ejemplo,
    cobrar y emitir la factura en la misma operación es todo o nada aunque cada función abra la suya.
    """

    _contador = 0

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.punto: str | None = None

    def __enter__(self):
        if self.conn.in_transaction:
            transaccion._contador += 1
            self.punto = f"punto_{transaccion._contador}"
            self.conn.execute(f"SAVEPOINT {self.punto}")
        else:
            self.conn.execute("BEGIN IMMEDIATE")
        return self.conn

    def __exit__(self, tipo, valor, traza):
        if self.punto:
            if tipo:
                self.conn.execute(f"ROLLBACK TO {self.punto}")
            self.conn.execute(f"RELEASE {self.punto}")
        else:
            self.conn.execute("ROLLBACK" if tipo else "COMMIT")
        return False
