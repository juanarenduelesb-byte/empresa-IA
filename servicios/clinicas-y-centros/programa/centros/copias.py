"""Copias de seguridad de la base del centro (C0, N20).

Cómo lo resuelven otros y qué tomamos: SQLite recomienda su API de copia en caliente
(https://www.sqlite.org/backup.html), que Python trae en `sqlite3.Connection.backup`
(https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.backup): copia la base entera, coherente,
aunque el programa esté abierto y en modo WAL. Copiar el archivo a mano con el programa en marcha puede dar
una copia rota, así que no se hace nunca.

- Cada copia es un archivo `centro-AAAAMMDD-HHMMSS-motivo.sqlite` en la carpeta elegida en Gestión (la de
  Google Drive, OneDrive o Dropbox que ya se sincroniza en ese ordenador). Sin carpeta elegida, va a una
  carpeta junto a la base (`centro-copias/`), que no protege si se rompe el disco: la pantalla lo avisa.
- Se escribe primero con un nombre temporal, se **comprueba que abre** (`PRAGMA integrity_check`, versión
  conocida y tabla del centro) y solo entonces toma su nombre: lo que hay en la carpeta con ese nombre está
  comprobado. Un sincronizador nunca sube una copia a medias con el nombre bueno.
- Fotos y documentos de las fichas se guardan por su huella (ver `archivos.py`), así que se copian a
  `archivos/` dentro de la carpeta de copias solo los que falten: no se repiten cada noche.
- Se guardan `dias` días (30 por defecto); las 5 más recientes no se borran nunca, aunque sean más antiguas
  (un centro cerrado un mes en verano no se queda sin copias).
- Restaurar comprueba la copia, guarda antes una copia del estado actual («antes de restaurar»), vuelca la
  copia en la base abierta con la misma API y aplica las migraciones que le falten. Se puede deshacer
  restaurando esa copia previa.
- Cada copia y cada restauración se apuntan en `registro-copias.txt` en la propia carpeta (no en la base: al
  restaurar, la base vuelve atrás y el registro no debe).

La lista de copias no se guarda en la base: la verdad es la carpeta.
"""

from __future__ import annotations

import os
import re
import shutil
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from . import db
from .errores import DatoNoValido, NoEncontrado

MOTIVOS = {
    "noche": "Copia de cada noche",
    "actualizacion": "Antes de actualizar el programa",
    "manual": "Hecha a mano",
    "antes-de-restaurar": "Estado justo antes de restaurar",
}
PATRON = re.compile(r"^centro-(\d{8})-(\d{6})-(noche|actualizacion|manual|antes-de-restaurar)(?:-(\d+))?\.sqlite$")
SIEMPRE_SE_GUARDAN = 5
AVISO_DIAS = 2
REGISTRO = "registro-copias.txt"


# --- Dónde -------------------------------------------------------------------------------------------------


def ruta_de(conn: sqlite3.Connection) -> Path | None:
    """Archivo de la base abierta (None si está en memoria, como en las pruebas)."""
    for fila in conn.execute("PRAGMA database_list"):
        if fila[1] == "main":
            return Path(fila[2]) if fila[2] else None
    return None


def carpeta_por_defecto(base: Path) -> Path:
    """`centro.sqlite` → `centro-copias/`, junto a la base."""
    return base.with_name(f"{base.stem}-copias")


def config(conn: sqlite3.Connection) -> dict:
    fila = conn.execute("SELECT carpeta, dias, hora FROM copia_config WHERE id = 1").fetchone()
    return dict(fila) if fila else {"carpeta": None, "dias": 30, "hora": "21:00"}


def carpeta_de(conn: sqlite3.Connection) -> Path | None:
    """Carpeta donde van las copias: la elegida o, si no hay, la de junto a la base."""
    elegida = config(conn)["carpeta"]
    if elegida:
        return Path(elegida)
    base = ruta_de(conn)
    return carpeta_por_defecto(base) if base else None


def comprobar_carpeta(carpeta: str) -> Path:
    """Ruta completa en la que se pueda escribir. Si no existe pero sí la de encima (la de Google Drive), se crea:
    así vale la sugerencia «…/Copias del centro». Si tampoco existe la de encima, casi siempre es un error al
    escribirla y no se crea nada."""
    texto = (carpeta or "").strip()
    if not texto:
        raise DatoNoValido("Escribe la carpeta donde guardar las copias.")
    ruta = Path(texto).expanduser()
    if not ruta.is_absolute():
        raise DatoNoValido("Escribe la ruta completa de la carpeta (por ejemplo, la de Google Drive).")
    if not ruta.is_dir():
        if not ruta.parent.is_dir() or ruta.exists():
            raise DatoNoValido(f"No existe la carpeta «{ruta}». Créala primero o elige otra.")
        try:
            ruta.mkdir()
        except OSError:
            raise DatoNoValido(f"No se puede crear la carpeta «{ruta}». Elige otra.") from None
    prueba = ruta / ".prueba-escritura-centro"
    try:
        prueba.write_bytes(b"ok")
        prueba.unlink()
    except OSError:
        raise DatoNoValido(f"No se puede escribir en «{ruta}». Elige otra carpeta.") from None
    return ruta


def poner_config(conn: sqlite3.Connection, carpeta: str | None, dias: int) -> dict:
    if not 7 <= dias <= 365:
        raise DatoNoValido("Las copias se guardan entre 7 y 365 días.")
    ruta = str(comprobar_carpeta(carpeta)) if carpeta else None
    conn.execute("UPDATE copia_config SET carpeta = ?, dias = ? WHERE id = 1", (ruta, dias))
    return config(conn)


def sugerencias(casa: Path | None = None) -> list[dict]:
    """Carpetas de Google Drive, OneDrive o Dropbox que ya se sincronizan en este ordenador (Windows y Mac)."""
    casa = casa or Path.home()
    candidatas: list[tuple[str, Path]] = []
    for nombre, servicio in (("Google Drive", "Google Drive"), ("My Drive", "Google Drive"),
                             ("Mi unidad", "Google Drive"), ("OneDrive", "OneDrive"), ("Dropbox", "Dropbox")):
        candidatas.append((servicio, casa / nombre))
    for patron, servicio in (("OneDrive*", "OneDrive"), ("Dropbox*", "Dropbox")):
        candidatas += [(servicio, p) for p in sorted(casa.glob(patron))]
    nube = casa / "Library" / "CloudStorage"  # Mac
    if nube.is_dir():
        for p in sorted(nube.iterdir()):
            servicio = ("Google Drive" if p.name.startswith("GoogleDrive") else "OneDrive"
                        if p.name.startswith("OneDrive") else "Dropbox" if p.name.startswith("Dropbox") else None)
            if servicio:
                dentro = [d for d in (p / "My Drive", p / "Mi unidad") if d.is_dir()]
                candidatas.append((servicio, dentro[0] if dentro else p))
    vistas, salida = set(), []
    for servicio, p in candidatas:
        if p.is_dir() and p.resolve() not in vistas:
            vistas.add(p.resolve())
            salida.append({"servicio": servicio, "carpeta": str(p / "Copias del centro")})
    return salida


# --- Hacer, comprobar y listar ------------------------------------------------------------------------------


def comprobar(ruta: Path) -> dict:
    """Abre la copia solo para leer y comprueba que está entera y es una base del centro."""
    try:
        c = sqlite3.connect(f"file:{ruta}?mode=ro", uri=True)
    except sqlite3.Error:
        raise DatoNoValido("La copia no se puede abrir.") from None
    try:
        integridad = c.execute("PRAGMA integrity_check").fetchone()[0]
        if integridad != "ok":
            raise DatoNoValido("La copia está dañada (no pasa la comprobación de SQLite).")
        version = c.execute("PRAGMA user_version").fetchone()[0]
        ultima = db.migraciones()[-1][0]
        if not 1 <= version <= ultima:
            raise DatoNoValido("La copia es de una versión del programa que no se conoce.")
        centro = c.execute("SELECT nombre FROM centro").fetchone()
        if not centro:
            raise DatoNoValido("La copia no tiene ningún centro dado de alta.")
        return {
            "version": version,
            "centro": centro[0],
            "clientes": c.execute("SELECT COUNT(*) FROM cliente").fetchone()[0],
            "citas": c.execute("SELECT COUNT(*) FROM cita").fetchone()[0],
        }
    except sqlite3.Error:
        raise DatoNoValido("La copia no es una base del programa o está dañada.") from None
    finally:
        c.close()


def _apunta(carpeta: Path, texto: str, ahora: datetime) -> None:
    with open(carpeta / REGISTRO, "a", encoding="utf-8") as f:
        f.write(f"{ahora.strftime('%d/%m/%Y %H:%M:%S')} · {texto}\n")


def _copia_archivos(origen: Path | None, destino: Path) -> int:
    """Copia los archivos de las fichas que falten en `destino` (van por huella: nunca se pisan)."""
    if not origen or not Path(origen).is_dir():
        return 0
    nuevos = 0
    for f in Path(origen).glob("*/*"):
        if not f.is_file() or f.name.startswith("tmp"):
            continue
        d = destino / f.parent.name / f.name
        if not d.exists():
            d.parent.mkdir(parents=True, exist_ok=True)
            temporal = d.with_name(f".{d.name}.tmp")
            shutil.copyfile(f, temporal)
            os.replace(temporal, d)
            nuevos += 1
    return nuevos


def hacer(conn: sqlite3.Connection, carpeta: Path, motivo: str, ahora: datetime | None = None,
          carpeta_archivos: Path | None = None, quien: str | None = None, dias: int | None = None) -> dict:
    """Hace una copia comprobada en `carpeta` y borra las que pasen de `dias`. Devuelve sus datos."""
    if motivo not in MOTIVOS:
        raise DatoNoValido(f"Motivo de copia desconocido: «{motivo}».")
    ahora = ahora or datetime.now()
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = f"centro-{ahora.strftime('%Y%m%d-%H%M%S')}-{motivo}.sqlite"
    n = 2
    while (carpeta / nombre).exists():
        nombre = f"centro-{ahora.strftime('%Y%m%d-%H%M%S')}-{motivo}-{n}.sqlite"
        n += 1
    temporal = carpeta / f".{nombre}.tmp"
    try:
        destino = sqlite3.connect(temporal)
        try:
            conn.backup(destino)
            # La copia hereda el modo WAL de la base; en modo normal es un solo archivo, sin «-wal» ni «-shm»
            # que el sincronizador suba a medias.
            destino.execute("PRAGMA journal_mode = DELETE")
        finally:
            destino.close()
        datos = comprobar(temporal)
        os.replace(temporal, carpeta / nombre)
    finally:
        temporal.unlink(missing_ok=True)
    fotos = _copia_archivos(carpeta_archivos, carpeta / "archivos")
    tamano = (carpeta / nombre).stat().st_size
    _apunta(carpeta, f"{MOTIVOS[motivo]}: {nombre} ({_kb(tamano)}, comprobada; {datos['clientes']} clientes y"
                     f" {datos['citas']} citas){f'; {fotos} archivos de fichas nuevos' if fotos else ''}"
                     f"{f' · {quien}' if quien else ''}", ahora)
    if dias:
        podar(carpeta, dias, ahora)
    return {"nombre": nombre, "momento": ahora.isoformat(timespec="seconds"), "motivo": motivo,
            "tamano": tamano, "archivos_nuevos": fotos, **datos}


def _kb(n: int) -> str:
    return f"{max(1, round(n / 1024))} KB" if n < 1024 * 1024 else f"{n / 1024 / 1024:.1f} MB".replace(".", ",")


def listar(carpeta: Path | None) -> list[dict]:
    """Copias de la carpeta, de la más reciente a la más antigua."""
    if not carpeta or not Path(carpeta).is_dir():
        return []
    copias = []
    for f in Path(carpeta).iterdir():
        m = PATRON.match(f.name)
        if m and f.is_file():
            momento = datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S")
            copias.append({"nombre": f.name, "momento": momento.isoformat(timespec="seconds"),
                           "motivo": m.group(3), "motivo_texto": MOTIVOS[m.group(3)], "tamano": f.stat().st_size})
    copias.sort(key=lambda x: (x["momento"], x["nombre"]), reverse=True)
    return copias


def podar(carpeta: Path, dias: int, ahora: datetime | None = None) -> list[str]:
    """Borra las copias de más de `dias` días, salvo las `SIEMPRE_SE_GUARDAN` más recientes."""
    limite = ((ahora or datetime.now()) - timedelta(days=dias)).isoformat(timespec="seconds")
    borradas = []
    for c in listar(carpeta)[SIEMPRE_SE_GUARDAN:]:
        if c["momento"] < limite:
            (Path(carpeta) / c["nombre"]).unlink(missing_ok=True)
            borradas.append(c["nombre"])
    return borradas


def resumen(conn: sqlite3.Connection, ahora: datetime | None = None) -> dict:
    """Para «Hoy» y Gestión: cuándo fue la última copia y si hay que avisar (ninguna o de hace más de 2 días)."""
    ahora = ahora or datetime.now()
    carpeta = carpeta_de(conn)
    copias = listar(carpeta)
    ultima = copias[0] if copias else None
    dias = (ahora.date() - datetime.fromisoformat(ultima["momento"]).date()).days if ultima else None
    return {"ultima": ultima["momento"] if ultima else None, "dias": dias,
            "aviso": ultima is None or dias > AVISO_DIAS, "carpeta_elegida": bool(config(conn)["carpeta"])}


def toca_copia_nocturna(conn: sqlite3.Connection, ahora: datetime | None = None) -> bool:
    """Cada noche desde la hora fijada (21:00) si no hay copia de esa noche; y en cualquier momento si la última
    copia tiene más de un día (el ordenador estuvo apagado por la noche)."""
    ahora = ahora or datetime.now()
    copias = listar(carpeta_de(conn))
    if not copias:
        return True
    if ahora - datetime.fromisoformat(copias[0]["momento"]) > timedelta(hours=24):
        return True
    if ahora.strftime("%H:%M") < config(conn)["hora"]:
        return False
    hoy = ahora.date().isoformat()
    return not any(c["motivo"] == "noche" and c["momento"][:10] == hoy for c in copias)


def antes_de_actualizar(base: Path, ahora: datetime | None = None) -> dict | None:
    """Si la base existe y el programa trae migraciones nuevas, copia antes de tocarla. Devuelve la copia o None.

    Se llama al arrancar, antes de `db.abrir` (que es quien migra). Abre la base sin migrar.
    """
    base = Path(base)
    if not base.is_file():
        return None
    conn = sqlite3.connect(base)
    try:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version == 0 or version >= db.migraciones()[-1][0]:
            return None
        try:
            fila = conn.execute("SELECT carpeta, dias FROM copia_config WHERE id = 1").fetchone()
        except sqlite3.Error:  # versión anterior a las copias
            fila = None
        carpeta = Path(fila[0]) if fila and fila[0] else carpeta_por_defecto(base)
        return hacer(conn, carpeta, "actualizacion", ahora, dias=fila[1] if fila else 30)
    finally:
        conn.close()


# --- Restaurar ----------------------------------------------------------------------------------------------


def restaurar(conn: sqlite3.Connection, nombre: str, carpeta_archivos: Path | None = None,
              ahora: datetime | None = None, quien: str | None = None) -> dict:
    """Vuelve la base al estado de la copia `nombre`, guardando antes el estado actual. Devuelve las dos."""
    carpeta = carpeta_de(conn)
    if not PATRON.match(nombre or "") or carpeta is None:
        raise DatoNoValido("Esa copia no es válida.")
    ruta = carpeta / nombre
    if not ruta.is_file():
        raise NoEncontrado("No está esa copia en la carpeta de copias.")
    datos = comprobar(ruta)
    ahora = ahora or datetime.now()
    ajustes = config(conn)  # dónde y cuánto se guarda es de este ordenador, no de los datos: no vuelve atrás
    previa = hacer(conn, carpeta, "antes-de-restaurar", ahora, carpeta_archivos, quien)
    origen = sqlite3.connect(f"file:{ruta}?mode=ro", uri=True)
    try:
        origen.backup(conn)
    finally:
        origen.close()
    conn.execute("PRAGMA foreign_keys = ON")
    if ruta_de(conn):
        conn.execute("PRAGMA journal_mode = WAL")  # como la abre `db.abrir`
    db.migrar(conn)
    conn.execute("UPDATE copia_config SET carpeta = ?, dias = ?, hora = ? WHERE id = 1",
                 (ajustes["carpeta"], ajustes["dias"], ajustes["hora"]))
    # Fotos y documentos que la base restaurada nombra y no estén en la carpeta de fichas (disco nuevo).
    if carpeta_archivos:
        _copia_archivos(carpeta / "archivos", Path(carpeta_archivos))
    _apunta(carpeta, f"Restaurada {nombre}; antes se guardó {previa['nombre']}{f' · {quien}' if quien else ''}",
            ahora)
    return {"restaurada": nombre, "previa": previa["nombre"], **datos}
