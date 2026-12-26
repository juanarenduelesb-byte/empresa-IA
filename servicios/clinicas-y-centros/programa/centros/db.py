"""Base de datos local del centro: un archivo SQLite con migraciones propias (D-041).

Las migraciones son archivos `migraciones/NNNN_nombre.sql` que se aplican en orden. La versión aplicada se
guarda en `PRAGMA user_version`, que SQLite reserva para esto, así que no hace falta otra tabla ni otra
herramienta (Alembic es para PostgreSQL en el resto del repositorio).
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from .errores import DatoNoValido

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
    pendientes = migraciones()
    if actual > pendientes[-1][0]:  # un programa viejo sobre datos nuevos los estropearía sin decir nada (N1, 27/12)
        raise DatoNoValido("Estos datos son de una versión más nueva del programa que la que has abierto. Abre la "
                           "última versión.")
    for numero, ruta in pendientes:
        if numero <= actual:
            continue
        sql = ruta.read_text(encoding="utf-8")
        if sql.startswith(SIN_CLAVES_AJENAS):
            _migrar_rehaciendo_tablas(conn, sql, numero)
        else:
            # executescript hace COMMIT antes de empezar; la transacción se abre dentro del propio script.
            conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {numero};\nCOMMIT;")
        actual = numero
    return actual


# Primera línea de una migración que rehace una tabla a la que apuntan otras (para ampliar un CHECK). Sigue el
# procedimiento de SQLite (https://www.sqlite.org/lang_altertable.html#otheralter): claves ajenas apagadas
# mientras dura, comprobación de todas antes de confirmar y, si algo no cuadra, no se aplica nada.
SIN_CLAVES_AJENAS = "-- rehace-tablas"


def _migrar_rehaciendo_tablas(conn: sqlite3.Connection, sql: str, numero: int) -> None:
    claves = conn.execute("PRAGMA foreign_keys").fetchone()[0]
    conn.execute("PRAGMA foreign_keys = OFF")  # fuera de una transacción: dentro no tiene efecto
    try:
        conn.executescript(f"BEGIN;\n{sql}")
        rotas = conn.execute("PRAGMA foreign_key_check").fetchall()
        if rotas:
            conn.execute("ROLLBACK")
            raise RuntimeError(f"La migración {numero} deja claves ajenas rotas: {[tuple(r) for r in rotas][:5]}")
        conn.execute(f"PRAGMA user_version = {numero}")
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.execute(f"PRAGMA foreign_keys = {'ON' if claves else 'OFF'}")


def abrir(ruta: str | Path = ":memory:", hilos: bool = False) -> sqlite3.Connection:
    """Abre (o crea) la base del centro, con claves ajenas activas, y la deja migrada.

    `hilos=True` deja usar la conexión desde otros hilos (el servidor, que la protege con un candado).
    """
    # transacciones explícitas con `transaccion`
    conn = sqlite3.connect(str(ruta), isolation_level=None, check_same_thread=not hilos)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    # Sin esto, `INSERT OR REPLACE` borra la fila vieja sin pasar por los avisos «no se borra» (repaso del 24/12/2026).
    conn.execute("PRAGMA recursive_triggers = ON")
    # Lo borrado se machaca de verdad: si no, una alergia o un teléfono «borrados» seguían dentro del archivo, y de sus
    # copias, hasta que otra cosa ocupara su sitio.
    conn.execute("PRAGMA secure_delete = ON")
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
        if tipo and not self.conn.in_transaction:
            return False  # con el disco lleno, SQLite ya lo ha deshecho todo: otro ROLLBACK taparía el motivo
        if self.punto:
            if tipo:
                self.conn.execute(f"ROLLBACK TO {self.punto}")
            self.conn.execute(f"RELEASE {self.punto}")
        elif tipo:
            self.conn.execute("ROLLBACK")
        else:
            try:
                self.conn.execute("COMMIT")
            except sqlite3.Error:
                # Si se quedara abierta, lo que se guardara después iría dentro de ella y se perdería al cerrar.
                if self.conn.in_transaction:
                    self.conn.execute("ROLLBACK")
                raise
        return False
