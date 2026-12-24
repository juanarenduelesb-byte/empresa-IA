"""Notas de sesión confidenciales de psicología (D1, PS1): solo las lee quien las escribe.

Ni dirección ni recepción las ven, tampoco por la API ni en exportar (`exportar.SIN_EXPORTAR`). La historia
clínica común (motivo, antecedentes, objetivos) sí la comparte el equipo clínico; lo que el profesional apunta
de cada sesión, no.

Cómo lo resuelven otros y qué tomamos: los programas de consulta de psicología separan las «notas de
proceso» o «notas privadas» del resto de la historia y no las enseñan a nadie más (en Estados Unidos, HIPAA
les da una protección propia, las *psychotherapy notes*; en España, la Ley 41/2002 deja que el profesional
se reserve sus anotaciones subjetivas frente al derecho de acceso). Para que no dependa solo de un permiso en
el programa, cada nota va **cifrada con una clave del profesional** (sobres de claves, como hacen los
gestores de contraseñas y el cifrado de discos: una clave de datos por persona, guardada envuelta).

- **Clave de cada profesional**: 256 bits aleatorios, que se crean la primera vez que escribe una nota. Se
  guarda envuelta (AES-GCM) con una clave que sale de la del centro (`cifrado.py`) y de su número de persona
  (HKDF-SHA256): la fila de una persona no sirve para otra.
- **Cada nota**: AES-GCM con la clave del profesional y, como dato asociado, el cliente, la persona y el
  momento. Una nota copiada a otro cliente u otra persona no se descifra: da error, nunca otro texto.
- **Lectura**: la función de leer solo devuelve las notas de la persona que pregunta, descifradas con su
  propia clave. Las de otros profesionales se cuentan («hay 2 notas de otros profesionales»), sin contenido.

Límite que hay que decir al centro: quien da los PIN es dirección. Si dirección cambia el PIN de una profesional y
entra como ella, abre sus notas (repaso del 24/12/2026). La protección es frente a recepción, frente a otros
profesionales, frente a la pantalla de dirección y frente a quien se lleve la base, no frente a eso.

Hipótesis y límite (apuntado en TERMINADO y en el README): quien tenga a la vez la base y el archivo de la
clave del centro del ordenador (`centro-clave.txt`) podría descifrar las notas con un programa propio. Para
cerrar los dos hace falta envolver también con algo que solo sepa el profesional (su PIN o una frase), con una
forma de recuperarla si la olvida; queda para el instalador, junto con la base cifrada (D-042).
"""

from __future__ import annotations

import secrets
import sqlite3
from datetime import datetime

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from . import cifrado
from .errores import DatoNoValido, NoEncontrado

MAX_TEXTO = 5000
_MAGIA = b"VARIOSN1"
_NONCE = 12


def _clave_envoltorio(clave_centro: bytes, persona_id: int) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
                info=f"varios/notas-confidenciales/persona/{persona_id}".encode()).derive(clave_centro)


def puede_escribir(conn: sqlite3.Connection, persona_id: int) -> bool:
    """Quien atiende: profesionales, y dirección solo si también pasa consulta (tiene agenda)."""
    p = conn.execute("SELECT rol, tiene_agenda, activa FROM persona WHERE id = ?", (persona_id,)).fetchone()
    return bool(p and p["activa"] and (p["rol"] == "profesional" or (p["rol"] == "admin" and p["tiene_agenda"])))


def _clave_de(conn: sqlite3.Connection, persona_id: int, crear: bool) -> bytes | None:
    envoltorio = _clave_envoltorio(cifrado.clave_de(conn), persona_id)
    fila = conn.execute("SELECT envuelta FROM clave_notas WHERE persona_id = ?", (persona_id,)).fetchone()
    if fila:
        try:
            return cifrado.descifrar(bytes.fromhex(fila["envuelta"]), envoltorio)
        except (ValueError, DatoNoValido):
            raise DatoNoValido("No se puede abrir la clave de tus notas confidenciales con la clave de este centro."
                               " Si has restaurado una copia, el programa tiene que usar la clave del centro de"
                               " esa copia.") from None
    if not crear:
        return None
    clave = AESGCM.generate_key(bit_length=256)
    conn.execute("INSERT INTO clave_notas (persona_id, envuelta, creada) VALUES (?, ?, ?)",
                 (persona_id, cifrado.cifrar(clave, envoltorio).hex(), datetime.now().isoformat(timespec="seconds")))
    return clave


def reenvolver(envuelta: str, persona_id: int, vieja: bytes, nueva: bytes) -> str:
    """La misma clave de notas, envuelta con la clave de otro ordenador (`cambio_clave.py`). No toca las notas."""
    try:
        clave = cifrado.descifrar(bytes.fromhex(envuelta), _clave_envoltorio(vieja, persona_id))
    except ValueError:
        raise DatoNoValido("La clave de las notas guardada está dañada.") from None
    return cifrado.cifrar(clave, _clave_envoltorio(nueva, persona_id)).hex()


def _asociado(cliente_id: int, persona_id: int, momento: str) -> bytes:
    return _MAGIA + f"|{cliente_id}|{persona_id}|{momento}".encode()


def _cifra(texto: str, clave: bytes, asociado: bytes) -> bytes:
    nonce = secrets.token_bytes(_NONCE)
    return _MAGIA + nonce + AESGCM(clave).encrypt(nonce, texto.encode("utf-8"), asociado)


def _descifra(contenido: bytes, clave: bytes, asociado: bytes) -> str:
    if contenido[:len(_MAGIA)] != _MAGIA:
        raise DatoNoValido("La nota confidencial no tiene el formato esperado.")
    nonce = contenido[len(_MAGIA):len(_MAGIA) + _NONCE]
    try:
        return AESGCM(clave).decrypt(nonce, contenido[len(_MAGIA) + _NONCE:], asociado).decode("utf-8")
    except InvalidTag:
        raise DatoNoValido("La nota confidencial no se puede abrir con tu clave (dañada o no es tuya).") from None


def escribir(conn: sqlite3.Connection, cliente_id: int, persona_id: int, texto: str, cita_id: int | None = None,
             corrige_id: int | None = None, momento: datetime | None = None) -> int:
    if not puede_escribir(conn, persona_id):
        raise DatoNoValido("Las notas confidenciales las escribe quien atiende al paciente.")
    texto = (texto or "").strip()
    if not texto:
        raise DatoNoValido("Escribe la nota de la sesión.")
    if len(texto) > MAX_TEXTO:
        raise DatoNoValido(f"La nota tiene como mucho {MAX_TEXTO} caracteres.")
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    if cita_id is not None:
        cita = conn.execute("SELECT cliente_id, estado FROM cita WHERE id = ?", (cita_id,)).fetchone()
        if not cita:
            raise NoEncontrado(f"No existe la cita {cita_id}.")
        if cita["cliente_id"] != cliente_id:
            raise DatoNoValido("Esa cita es de otro paciente.")
        if cita["estado"] in ("anulada", "no_vino"):
            raise DatoNoValido("Esa cita no se hizo: no lleva nota de sesión.")
    if corrige_id is not None:
        otra = conn.execute("SELECT cliente_id, persona_id FROM nota_confidencial WHERE id = ?",
                            (corrige_id,)).fetchone()
        if not otra or otra["persona_id"] != persona_id:
            raise NoEncontrado("No tienes ninguna nota con ese número.")  # no se dice si existe de otro
        if otra["cliente_id"] != cliente_id:
            raise DatoNoValido("La nota que corriges es de otro paciente.")
        if conn.execute("SELECT 1 FROM nota_confidencial WHERE corrige_id = ?", (corrige_id,)).fetchone():
            raise DatoNoValido("Esa nota ya está corregida: corrige la última.")
    cuando = (momento or datetime.now()).isoformat(timespec="seconds")
    clave = _clave_de(conn, persona_id, crear=True)
    return conn.execute(
        "INSERT INTO nota_confidencial (cliente_id, persona_id, cita_id, momento, contenido, corrige_id)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (cliente_id, persona_id, cita_id, cuando, _cifra(texto, clave, _asociado(cliente_id, persona_id, cuando)),
         corrige_id)).lastrowid


_SELECT = ("SELECT n.id, n.cliente_id, n.persona_id, n.cita_id, n.momento, n.contenido, n.corrige_id,"
           " ci.inicio AS cita_inicio, se.nombre AS servicio FROM nota_confidencial n"
           " LEFT JOIN cita ci ON ci.id = n.cita_id LEFT JOIN servicio se ON se.id = ci.servicio_id")


def _abre(fila: sqlite3.Row, clave: bytes) -> dict:
    nota = {k: fila[k] for k in fila.keys() if k != "contenido"}
    nota["texto"] = _descifra(fila["contenido"], clave, _asociado(fila["cliente_id"], fila["persona_id"],
                                                                   fila["momento"]))
    return nota


def mias(conn: sqlite3.Connection, cliente_id: int, persona_id: int) -> dict:
    """Las notas de `persona_id` sobre ese paciente, descifradas, la más reciente primero; y cuántas hay de
    otros profesionales (sin nada de su contenido)."""
    filas = conn.execute(_SELECT + " WHERE n.cliente_id = ? AND n.persona_id = ?"
                         " ORDER BY COALESCE(ci.inicio, n.momento) DESC, n.id DESC",
                         (cliente_id, persona_id)).fetchall()
    clave = _clave_de(conn, persona_id, crear=False) if filas else None
    notas = [_abre(f, clave) for f in filas] if clave else []
    corregidas = {n["corrige_id"]: n["id"] for n in notas if n["corrige_id"]}
    for n in notas:
        n["corregida_por"] = corregidas.get(n["id"])
    otras = conn.execute("SELECT COUNT(*) FROM nota_confidencial WHERE cliente_id = ? AND persona_id != ?",
                         (cliente_id, persona_id)).fetchone()[0]
    return {"notas": notas, "de_otros": otras}


def una(conn: sqlite3.Connection, nota_id: int, persona_id: int) -> dict | None:
    """La nota si es de `persona_id`; `None` si no existe o es de otro (quien llama decide el 403)."""
    fila = conn.execute(_SELECT + " WHERE n.id = ?", (nota_id,)).fetchone()
    if not fila or fila["persona_id"] != persona_id:
        return None
    return _abre(fila, _clave_de(conn, persona_id, crear=False))


def autora(conn: sqlite3.Connection, nota_id: int) -> int | None:
    fila = conn.execute("SELECT persona_id FROM nota_confidencial WHERE id = ?", (nota_id,)).fetchone()
    return fila["persona_id"] if fila else None
