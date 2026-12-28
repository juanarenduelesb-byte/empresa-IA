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

- **Cifradas** (D0, D-042): con la clave del centro (`cifrado.py`), cada copia sale ya cifrada a la carpeta
  de la nube como `centro-…-motivo.cifrada` (la base se copia y se comprueba antes en una carpeta temporal de
  este ordenador, nunca en la de la nube), y las fotos y documentos como `…/huella.cifrado`. Restaurar una
  copia cifrada pide la clave impresa; con una clave equivocada no se toca nada. Las copias antiguas
  `.sqlite`, sin cifrar, se siguen pudiendo restaurar, con aviso.

La lista de copias no se guarda en la base: la verdad es la carpeta.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import sqlite3
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from . import archivos, cambio_clave, cifrado, db, disco
from .errores import DatoNoValido, ErrorCentro, NoEncontrado

MOTIVOS = {
    "noche": "Copia de cada noche",
    "actualizacion": "Antes de actualizar el programa",
    "manual": "Hecha a mano",
    "antes-de-restaurar": "Estado justo antes de restaurar",
}
PATRON = re.compile(
    r"^centro-(\d{8})-(\d{6})-(noche|actualizacion|manual|antes-de-restaurar)(?:-(\d+))?\.(sqlite|cifrada)$")
AVISO_SIN_CIFRAR = ("Esta copia es de antes del cifrado: no estaba cifrada en la nube. Las nuevas ya salen "
                    "cifradas con la clave del centro.")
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
    if any(ord(c) < 32 for c in texto):
        raise DatoNoValido("La ruta lleva un carácter que no se ve: vuelve a escribirla.")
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


def comprobar(ruta: Path, clave: bytes | None = None) -> dict:
    """Abre la copia solo para leer y comprueba que está entera y es una base del centro. Una copia cifrada se
    descifra antes en una carpeta temporal de este ordenador (hace falta la clave)."""
    ruta = Path(ruta)
    with open(ruta, "rb") as f:
        cabecera = f.read(len(cifrado.MAGIA))
    if cifrado.es_cifrado(cabecera):
        with _descifrada(ruta, clave) as plana:
            return comprobar(plana)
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


class _descifrada:
    """`with _descifrada(ruta, clave) as plana:` la copia descifrada en un archivo temporal que se borra al salir."""

    def __init__(self, ruta: Path, clave: bytes | None):
        if clave is None:
            raise DatoNoValido("Esta copia está cifrada: escribe la clave de las copias para abrirla.")
        self.datos = cifrado.descifrar(Path(ruta).read_bytes(), clave)

    def __enter__(self) -> Path:
        self.dir = tempfile.TemporaryDirectory(prefix="centro-restaurar-")
        plana = Path(self.dir.name) / "copia.sqlite"
        descriptor = os.open(plana, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "wb") as f:
            f.write(self.datos)
        return plana

    def __exit__(self, *_):
        self.dir.cleanup()


def apuntar(carpeta: Path, texto: str, ahora: datetime | None = None) -> None:
    """Apunta un hecho en el registro de la carpeta de copias."""
    _apunta(Path(carpeta), texto, ahora or datetime.now())


def _apunta(carpeta: Path, texto: str, ahora: datetime) -> None:
    with open(carpeta / REGISTRO, "a", encoding="utf-8") as f:
        f.write(f"{ahora.strftime('%d/%m/%Y %H:%M:%S')} · {texto}\n")


def _devuelve_archivos(origen: Path, destino: Path, clave: bytes | None) -> list[str]:
    """Al restaurar: trae de la carpeta de copias los archivos de fichas que falten (descifrando los cifrados).
    Devuelve los que no se han podido traer porque están cifrados con otra clave."""
    if not Path(origen).is_dir():
        return []
    sin_traer = set()
    for f in Path(origen).glob("*/*"):
        if not f.is_file() or f.name.startswith((".", "tmp")):
            continue
        cifrado_ = f.suffix == ".cifrado"
        d = Path(destino) / f.parent.name / (f.name.split(".")[0] if cifrado_ else f.name)
        estaba = d.exists()
        if estaba and archivos.esta_bien(d):
            continue
        try:
            datos = cifrado.descifrar(f.read_bytes(), clave) if cifrado_ and clave else None
        except DatoNoValido:
            datos = None  # de otra clave: no se trae
        if cifrado_ and datos is None:
            sin_traer.add(d)
            continue
        # El de aquí se ha estropeado: se cambia por el de la copia, si ese sí está bien.
        if estaba and hashlib.sha256(datos if datos is not None else f.read_bytes()).hexdigest() != d.name:
            continue
        d.parent.mkdir(parents=True, exist_ok=True)
        temporal = d.with_name(f".{d.name}.tmp")
        if datos is not None:
            temporal.write_bytes(datos)
        else:
            shutil.copyfile(f, temporal)
        disco.pon(temporal, d)
    return sorted(d.name for d in sin_traer if not d.exists())  # puede haber otra copia suya que sí se abre


def _es_mia(archivo: Path, clave: bytes | None) -> bool:
    """La copia está cifrada con esta clave (lo dice su cabecera). Sin cifrar, no se sabe de quién es: cuenta como
    mía."""
    if not archivo.name.endswith((".cifrada", ".cifrado")):
        return True
    if clave is None:
        return False
    cabecera = cifrado.MAGIA + cifrado.huella(clave)
    with open(archivo, "rb") as f:
        return f.read(len(cabecera)) == cabecera


def _copia_archivos(origen: Path | None, destino: Path, clave: bytes | None = None) -> int:
    """Copia los archivos de las fichas que falten en `destino` (van por huella: nunca se pisan). Con `clave`,
    cada uno va cifrado como `huella.cifrado`; si ese ya está con otra clave (la del ordenador anterior, o la de otro
    centro que usa la misma carpeta), va al lado como `huella.clave.cifrado`: sin eso, la foto no se podía recuperar."""
    if not origen or not Path(origen).is_dir():
        return 0
    nuevos = 0
    for f in Path(origen).glob("*/*"):
        if not f.is_file() or f.name.startswith((".", "tmp")):
            continue
        d = destino / f.parent.name / (f"{f.name}.cifrado" if clave else f.name)
        if clave and d.exists() and not _es_mia(d, clave):
            d = d.with_name(f"{f.name}.{cifrado.huella(clave).hex()}.cifrado")
        # Una copia que se quedó corta (un corte, el disco lleno) se rehace, si el de aquí está bien: si no, nunca
        # habría copia buena.
        debe = f.stat().st_size + (cifrado.SOBRA if clave else 0)
        if not d.exists() or (d.stat().st_size != debe and archivos.esta_bien(f)):
            d.parent.mkdir(parents=True, exist_ok=True)
            temporal = d.with_name(f".{d.name}.tmp")
            if clave:
                temporal.write_bytes(cifrado.cifrar(f.read_bytes(), clave))
            else:
                shutil.copyfile(f, temporal)
            disco.pon(temporal, d)
            nuevos += 1
    return nuevos


def hacer(conn: sqlite3.Connection, carpeta: Path, motivo: str, ahora: datetime | None = None,
          carpeta_archivos: Path | None = None, quien: str | None = None, dias: int | None = None,
          clave: bytes | None = None) -> dict:
    """Hace una copia comprobada en `carpeta` y borra las que pasen de `dias`. Devuelve sus datos.

    Con `clave` (lo normal en el programa: la del centro) la copia sale cifrada (`.cifrada`); la base se copia
    y se comprueba antes en una carpeta temporal de este ordenador, así que a la nube nunca llega en claro."""
    if motivo not in MOTIVOS:
        raise DatoNoValido(f"Motivo de copia desconocido: «{motivo}».")
    ahora = ahora or datetime.now()
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    extension = "cifrada" if clave else "sqlite"
    nombre = f"centro-{ahora.strftime('%Y%m%d-%H%M%S')}-{motivo}.{extension}"
    n = 2
    while (carpeta / nombre).exists():
        nombre = f"centro-{ahora.strftime('%Y%m%d-%H%M%S')}-{motivo}-{n}.{extension}"
        n += 1
    temporal = carpeta / f".{nombre}.tmp"
    local = tempfile.TemporaryDirectory(prefix="centro-copia-") if clave else None
    plana = Path(local.name) / "copia.sqlite" if local else temporal
    try:
        destino = sqlite3.connect(plana)
        try:
            conn.backup(destino)
            # La copia hereda el modo WAL de la base; en modo normal es un solo archivo, sin «-wal» ni «-shm»
            # que el sincronizador suba a medias.
            destino.execute("PRAGMA journal_mode = DELETE")
        finally:
            destino.close()
        datos = comprobar(plana)
        if clave:
            temporal.write_bytes(cifrado.cifrar(plana.read_bytes(), clave))
            if comprobar(temporal, clave) != datos:  # lo que llega a la nube se descifra y abre igual
                raise DatoNoValido("La copia cifrada no coincide con la base: no se guarda.")
        disco.pon(temporal, carpeta / nombre)
    finally:
        temporal.unlink(missing_ok=True)
        if local:
            local.cleanup()
    fotos = _copia_archivos(carpeta_archivos, carpeta / "archivos", clave)
    tamano = (carpeta / nombre).stat().st_size
    cifrada = "cifrada y " if clave else ""
    _apunta(carpeta, f"{MOTIVOS[motivo]}: {nombre} ({_kb(tamano)}, {cifrada}comprobada; {datos['clientes']} clientes y"
                     f" {datos['citas']} citas){f'; {fotos} archivos de fichas nuevos' if fotos else ''}"
                     f"{f' · {quien}' if quien else ''}", ahora)
    if dias:
        podar(carpeta, dias, ahora, clave)
    disco.limpia_restos(carpeta_archivos, carpeta)
    return {"nombre": nombre, "momento": ahora.isoformat(timespec="seconds"), "motivo": motivo,
            "tamano": tamano, "archivos_nuevos": fotos, "cifrada": bool(clave), **datos}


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
                           "motivo": m.group(3), "motivo_texto": MOTIVOS[m.group(3)], "tamano": f.stat().st_size,
                           "cifrada": m.group(5) == "cifrada"})
    copias.sort(key=lambda x: (x["momento"], x["nombre"]), reverse=True)
    return copias


def _propias(conn: sqlite3.Connection) -> list[dict]:
    """Las copias de este centro: en la misma carpeta puede haber las de otro, y no cuentan como suyas."""
    carpeta, base = carpeta_de(conn), ruta_de(conn)
    clave = cifrado.clave_de_base(base, crear=False) if base else cifrado.clave_de(conn)
    return [c for c in listar(carpeta) if _es_mia(Path(carpeta) / c["nombre"], clave)]


def podar(carpeta: Path, dias: int, ahora: datetime | None = None, clave: bytes | None = None) -> list[str]:
    """Borra las copias de más de `dias` días, salvo las `SIEMPRE_SE_GUARDAN` más recientes. Las que están cifradas con
    otra clave son de otro centro o de antes de cambiar de ordenador: ni se borran ni cuentan."""
    limite = ((ahora or datetime.now()) - timedelta(days=dias)).isoformat(timespec="seconds")
    borradas = []
    for c in [x for x in listar(carpeta) if _es_mia(Path(carpeta) / x["nombre"], clave)][SIEMPRE_SE_GUARDAN:]:
        if c["momento"] < limite:
            (Path(carpeta) / c["nombre"]).unlink(missing_ok=True)
            borradas.append(c["nombre"])
    return borradas


def resumen(conn: sqlite3.Connection, ahora: datetime | None = None) -> dict:
    """Para «Hoy» y Gestión: cuándo fue la última copia y si hay que avisar (ninguna o de hace más de 2 días)."""
    ahora = ahora or datetime.now()
    copias = _propias(conn)
    ultima = copias[0] if copias else None
    dias = (ahora.date() - datetime.fromisoformat(ultima["momento"]).date()).days if ultima else None
    return {"ultima": ultima["momento"] if ultima else None, "dias": dias,
            "aviso": ultima is None or dias > AVISO_DIAS, "carpeta_elegida": bool(config(conn)["carpeta"])}


def toca_copia_nocturna(conn: sqlite3.Connection, ahora: datetime | None = None) -> bool:
    """Cada noche desde la hora fijada (21:00) si no hay copia de esa noche; y en cualquier momento si la última
    copia tiene más de un día (el ordenador estuvo apagado por la noche)."""
    ahora = ahora or datetime.now()
    copias = _propias(conn)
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
        if not conn.execute("SELECT 1 FROM centro LIMIT 1").fetchone():
            return None  # lo abrieron una vez y no dieron el alta: no hay nada que copiar, y sin esto no abriría más
        try:
            fila = conn.execute("SELECT carpeta, dias FROM copia_config WHERE id = 1").fetchone()
        except sqlite3.Error:  # versión anterior a las copias
            fila = None
        carpeta = Path(fila[0]) if fila and fila[0] else carpeta_por_defecto(base)
        return hacer(conn, carpeta, "actualizacion", ahora, dias=fila[1] if fila else 30,
                     clave=cifrado.clave_de_base(base))
    finally:
        conn.close()


# --- Restaurar ----------------------------------------------------------------------------------------------


def restaurar(conn: sqlite3.Connection, nombre: str, carpeta_archivos: Path | None = None,
              ahora: datetime | None = None, quien: str | None = None, clave: bytes | None = None,
              clave_centro: bytes | None = None) -> dict:
    """Vuelve la base al estado de la copia `nombre`, guardando antes el estado actual. Devuelve las dos.

    `clave` es la que escribe quien restaura (hace falta si la copia está cifrada); `clave_centro`, la de este
    ordenador, con la que se cifra la copia de «antes de restaurar». Si la clave no abre la copia, no se toca
    nada."""
    carpeta = carpeta_de(conn)
    if not PATRON.match(nombre or "") or carpeta is None:
        raise DatoNoValido("Esa copia no es válida.")
    ruta = carpeta / nombre
    if not ruta.is_file():
        raise NoEncontrado("No está esa copia en la carpeta de copias.")
    cifrada = ruta.suffix == ".cifrada"
    abierta = _descifrada(ruta, clave) if cifrada else None  # clave equivocada: falla aquí, sin tocar nada
    try:
        plana = abierta.__enter__() if abierta else ruta
        datos = comprobar(plana)
        ahora = ahora or datetime.now()
        ajustes = config(conn)  # dónde y cuánto se guarda es de este ordenador, no de los datos: no vuelve atrás
        # La copia se pone al día con esta versión en un sitio aparte: si no se puede, la base de ahora no se toca.
        al_dia = sqlite3.connect(":memory:", isolation_level=None)
        al_dia.row_factory = sqlite3.Row
        try:
            origen = sqlite3.connect(f"file:{plana}?mode=ro", uri=True)
            try:
                origen.backup(al_dia)
            finally:
                origen.close()
            try:
                db.migrar(al_dia)
            except (sqlite3.Error, ErrorCentro) as e:
                raise DatoNoValido("Esa copia no se puede poner al día con esta versión del programa. No se ha tocado"
                                   " nada: prueba con otra copia.") from e
            # Lo cifrado dentro de la base (viajeros, notas de psicología) pasa a la clave de este ordenador.
            secretos = (cambio_clave.pasar(al_dia, clave, clave_centro) if clave and clave_centro
                        else {"pasados": 0, "sin_abrir": 0})
            # Ordenador nuevo (N3): sin centro no hay nada que guardar antes
            hay_centro = conn.execute("SELECT 1 FROM centro").fetchone() is not None
            previa = hacer(conn, carpeta, "antes-de-restaurar", ahora, carpeta_archivos, quien,
                           clave=clave_centro) if hay_centro else None
            al_dia.backup(conn)
        finally:
            al_dia.close()
    finally:
        if abierta:
            abierta.__exit__()
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA recursive_triggers = ON")
    if ruta_de(conn):
        conn.execute("PRAGMA journal_mode = WAL")  # como la abre `db.abrir`
    conn.execute("UPDATE copia_config SET carpeta = ?, dias = ?, hora = ? WHERE id = 1",
                 (ajustes["carpeta"], ajustes["dias"], ajustes["hora"]))
    # Fotos y documentos que la base restaurada nombra y no estén en la carpeta de fichas (disco nuevo).
    sin_traer = _devuelve_archivos(carpeta / "archivos", Path(carpeta_archivos),
                                   clave or clave_centro) if carpeta_archivos else []
    guardada = f"; antes se guardó {previa['nombre']}" if previa else " en un ordenador nuevo"
    _apunta(carpeta, f"Restaurada {nombre}{guardada}{f' · {quien}' if quien else ''}", ahora)
    avisos = []
    if sin_traer:
        avisos.append(f"Hay {len(sin_traer)} fotos o documentos cifrados con otra clave: no se han podido traer.")
    if secretos["sin_abrir"]:
        avisos.append(f"Hay {secretos['sin_abrir']} datos protegidos (documentos de viajeros o notas confidenciales)"
                      " de un ordenador anterior que no se abren con esta clave.")
    if not avisos and not cifrada:
        avisos.append(AVISO_SIN_CIFRAR)
    return {"restaurada": nombre, "previa": previa["nombre"] if previa else None, "cifrada": cifrada,
            "archivos_sin_traer": len(sin_traer), "secretos": secretos, "aviso": " ".join(avisos) or None, **datos}
