"""Clave del centro y cifrado de copias y secretos (D0, D-042).

Cómo lo resuelven otros y qué tomamos: la biblioteca `cryptography` recomienda su cifrado autenticado AES-GCM
(https://cryptography.io/en/latest/hazmat/primitives/aead/): cifra y a la vez comprueba que nada se ha tocado,
así que una clave equivocada o un archivo dañado no dan datos basura, dan un error. Nonce aleatorio de 12 bytes
por mensaje, como pide la propia documentación (y NIST SP 800-38D). Las herramientas de copias con cifrado del
lado del cliente (restic, BorgBackup) siguen la misma idea: la nube solo ve bytes cifrados y quien pierde la
clave pierde las copias, por eso se imprime.

- **Una clave por centro**, de 256 bits, que se genera la primera vez que arranca el programa con su base
  (`centro.sqlite` → `centro-clave.txt`, junto a la base, solo legible por el usuario del ordenador). No va
  en la base ni en las copias: así una copia en la nube no lleva su propia llave.
- Se enseña en Gestión › Copias para **imprimirla** (grupos de 4 letras y cifras, base32 sin letras dudosas),
  y restaurar una copia cifrada la **pide**: sin ella la copia no se abre.
- Formato de un archivo cifrado: `VARIOSC1` + huella de la clave (8 bytes de su SHA-256, para decir «esa
  clave no es la de esta copia» en vez de «dañada») + nonce (12) + texto cifrado con su etiqueta. La cabecera
  va como dato asociado: cambiarla también se detecta.
- Los **secretos** guardados en la base (la contraseña del correo, D-043) se guardan como
  `cifrado:v1:<base64>` con la misma clave.

Hipótesis: si el centro pierde la clave y el ordenador, pierde las copias cifradas. Es el precio de que la
nube no pueda leerlas (riesgo apuntado en D-042).
"""

from __future__ import annotations

import base64
import hashlib
import os
import secrets
import sqlite3
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from . import disco
from .errores import DatoNoValido

MAGIA = b"VARIOSC1"
PREFIJO_TEXTO = "cifrado:v1:"
_NONCE = 12
_HUELLA = 8
SOBRA = len(MAGIA) + _HUELLA + _NONCE + 16  # lo que ocupa de más un archivo cifrado (16: la etiqueta de GCM)
_claves_en_memoria: dict[int, bytes] = {}  # bases en memoria (pruebas): una clave por conexión


class ClaveEquivocada(DatoNoValido):
    """La clave escrita no es la de esa copia."""


# --- La clave ---------------------------------------------------------------------------------------------


def nueva_clave() -> bytes:
    return AESGCM.generate_key(bit_length=256)


def texto_de(clave: bytes) -> str:
    """Clave para imprimir: base32 en grupos de 4 (`ABCD-EFGH-…`, 13 grupos)."""
    b32 = base64.b32encode(clave).decode().rstrip("=")
    return "-".join(b32[i:i + 4] for i in range(0, len(b32), 4))


def leer_texto(texto: str | None) -> bytes:
    """Clave escrita por una persona: admite minúsculas, espacios, guiones y 0/1/8 por O/I/B."""
    limpio = "".join(c for c in (texto or "").upper() if c.isalnum())
    limpio = limpio.translate(str.maketrans({"0": "O", "1": "I", "8": "B"}))
    if not limpio:
        raise DatoNoValido("Escribe la clave de las copias (la que imprimiste al instalar).")
    try:
        clave = base64.b32decode(limpio + "=" * (-len(limpio) % 8))
    except ValueError:
        raise DatoNoValido("Esa clave no tiene el formato de la clave de las copias.") from None
    if len(clave) != 32:
        raise DatoNoValido("A esa clave le faltan o le sobran letras: tiene 13 grupos de 4.")
    return clave


def huella(clave: bytes) -> bytes:
    return hashlib.sha256(clave).digest()[:_HUELLA]


def archivo_de_clave(base: Path) -> Path:
    """`centro.sqlite` → `centro-clave.txt`."""
    base = Path(base)
    return base.with_name(f"{base.stem}-clave.txt")


def clave_de_base(base: Path, crear: bool = True) -> bytes | None:
    """La clave del centro de esa base; la crea la primera vez (al instalar) si `crear`."""
    archivo = archivo_de_clave(base)
    if archivo.is_file():
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            if linea.strip() and not linea.startswith("#"):
                return leer_texto(linea)
        raise DatoNoValido(f"El archivo de la clave «{archivo}» está vacío.")
    if not crear:
        return None
    clave = nueva_clave()
    archivo.parent.mkdir(parents=True, exist_ok=True)
    temporal = archivo.with_name(f".{archivo.name}.tmp")
    descriptor = os.open(temporal, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as f:
        f.write("# Clave de las copias del centro. Imprímela (Gestión › Copias) y guárdala fuera del ordenador:\n"
                "# sin ella no se puede restaurar una copia cifrada. No la subas a la nube.\n"
                f"{texto_de(clave)}\n")
    disco.pon(temporal, archivo)
    return clave


def _ruta(conn: sqlite3.Connection) -> Path | None:
    for fila in conn.execute("PRAGMA database_list"):
        if fila[1] == "main":
            return Path(fila[2]) if fila[2] else None
    return None


def clave_de(conn: sqlite3.Connection) -> bytes:
    """La clave del centro de la base abierta (en memoria, una por conexión: solo pruebas y demos)."""
    base = _ruta(conn)
    if base is None:
        return _claves_en_memoria.setdefault(id(conn), nueva_clave())
    return clave_de_base(base)


# --- Cifrar y descifrar -----------------------------------------------------------------------------------


def cifrar(datos: bytes, clave: bytes) -> bytes:
    cabecera = MAGIA + huella(clave)
    nonce = secrets.token_bytes(_NONCE)
    return cabecera + nonce + AESGCM(clave).encrypt(nonce, datos, cabecera)


def es_cifrado(datos: bytes) -> bool:
    return datos[:len(MAGIA)] == MAGIA


def descifrar(datos: bytes, clave: bytes) -> bytes:
    """Devuelve los datos o lanza `ClaveEquivocada` / `DatoNoValido` (dañado). Nunca devuelve basura."""
    if not es_cifrado(datos) or len(datos) < len(MAGIA) + _HUELLA + _NONCE + 16:
        raise DatoNoValido("El archivo no es una copia cifrada del programa o está incompleto.")
    cabecera = datos[:len(MAGIA) + _HUELLA]
    if cabecera[len(MAGIA):] != huella(clave):
        raise ClaveEquivocada("Esa clave no es la de esta copia. Revisa la clave impresa.")
    nonce = datos[len(cabecera):len(cabecera) + _NONCE]
    try:
        return AESGCM(clave).decrypt(nonce, datos[len(cabecera) + _NONCE:], cabecera)
    except InvalidTag:
        raise DatoNoValido("La copia cifrada está dañada (no pasa la comprobación del cifrado).") from None


def cifrar_texto(texto: str, clave: bytes) -> str:
    return PREFIJO_TEXTO + base64.b64encode(cifrar(texto.encode("utf-8"), clave)).decode()


def descifrar_texto(guardado: str | None, clave: bytes) -> str | None:
    """Un secreto de la base. Lo que no lleva el prefijo es de antes de D0 y se devuelve tal cual."""
    if guardado is None or not guardado.startswith(PREFIJO_TEXTO):
        return guardado
    try:
        datos = base64.b64decode(guardado[len(PREFIJO_TEXTO):], validate=True)
    except ValueError:
        raise DatoNoValido("El secreto guardado está dañado.") from None
    return descifrar(datos, clave).decode("utf-8")
