"""Guardar un archivo de forma que un corte de luz no lo deje vacío ni a medias (repaso del 26/12/2026).

`os.replace` cambia el nombre de golpe, pero no obliga al disco a tener ya escrito lo de dentro: si se va la luz en ese
momento, puede quedar el nombre bueno con el archivo vacío. La base sí lo espera (SQLite lo hace en cada guardado), así
que la ficha nombraría una foto que no está. Aquí se espera al disco antes de poner el nombre definitivo.
"""

from __future__ import annotations

import errno
import os
import shutil
import tempfile
import time
from contextlib import suppress
from pathlib import Path

RESTO_S = 24 * 3600  # un temporal de hace más de un día es de un corte: nadie lo está escribiendo
_TEMPORALES_DEL_SISTEMA = ("centro-copia-*", "centro-restaurar-*")  # la base sin cifrar, mientras se hace la copia


def motivo(exc: Exception) -> str | None:
    """Qué decirle a quien estaba guardando, si lo que ha fallado es el disco; si es otra cosa, None."""
    texto, numero = str(exc).lower(), getattr(exc, "errno", None) or -1
    if numero in (errno.ENOSPC, getattr(errno, "EDQUOT", None)) or "disk is full" in texto:
        return ("No queda sitio en el disco del ordenador del centro: no se ha guardado. Borra algo que no haga falta y"
                " vuelve a intentarlo.")
    if numero in (errno.EROFS, errno.EACCES, errno.EPERM) or "readonly database" in texto:
        return ("El ordenador del centro no deja escribir en esa carpeta: no se ha guardado. Mira sus permisos, o si"
                " el disco está protegido.")
    return None


def pon(temporal: Path, destino: Path) -> None:
    """Deja `temporal` con el nombre `destino` cuando lo de dentro ya está escrito en el disco."""
    with open(temporal, "rb+") as f:
        os.fsync(f.fileno())
    os.replace(temporal, destino)
    # La carpeta también se espera donde el sistema deja abrirla (Windows no deja, ni alguna carpeta de la nube).
    with suppress(OSError):
        carpeta = os.open(Path(destino).parent, os.O_RDONLY)
        try:
            os.fsync(carpeta)
        finally:
            os.close(carpeta)


def escribe(destino: Path, datos: bytes) -> None:
    """Escribe `datos` en `destino`, entero o nada. Solo lo puede leer quien usa el programa."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    fd, temporal = tempfile.mkstemp(dir=destino.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(datos)
        pon(Path(temporal), destino)
    except BaseException:
        with suppress(OSError):
            os.unlink(temporal)
        raise


def limpia_restos(archivos: Path | None = None, copias: Path | None = None, sistema: Path | None = None) -> int:
    """Borra lo que un corte dejó a medias hace más de un día: fotos a medio subir, copias a medio hacer y, en la
    carpeta temporal del ordenador, la base sin cifrar que se usa para hacer o abrir una copia. Devuelve cuántos."""
    limite, borrados = time.time() - RESTO_S, 0
    sistema = Path(sistema or tempfile.gettempdir())
    restos = [r for patron in _TEMPORALES_DEL_SISTEMA for r in sistema.glob(patron)]
    if archivos:
        restos += [*Path(archivos).glob("*/tmp*"), *Path(archivos).glob("*/.*.tmp")]
    if copias:
        restos += [*Path(copias).glob(".centro-*.tmp"), *Path(copias).glob("archivos/*/.*.tmp")]
    for r in restos:
        with suppress(OSError):  # de otra persona del ordenador, o ya no está
            if r.is_symlink() or r.stat().st_mtime > limite:
                continue
            shutil.rmtree(r) if r.is_dir() else r.unlink()
            borrados += 1
    return borrados
