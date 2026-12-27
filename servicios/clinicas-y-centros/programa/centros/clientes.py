"""Clientes del centro: alta, cambios, búsqueda y registro de quién abre cada ficha.

La ficha de cada sector (campos del perfil) va en `ficha` como JSON. Solo se aceptan los campos que el perfil
define y con su tipo, para que nadie guarde por error en la ficha algo que el centro no ha decidido recoger.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from datetime import date, datetime

from . import limpio
from .errores import Cambiado, DatoNoValido, NoEncontrado

MAX_TEXTO = 2000
FISCALES = ("fiscal_nombre", "fiscal_nif", "fiscal_direccion")  # para la factura completa (B1)
CAMBIABLES = ("nombre", "apellidos", "telefono", "email", "fecha_nacimiento", "acepta_comunicaciones", "avisos",
              "notas", *FISCALES)


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def validar_ficha(ficha: dict, campos: list | None) -> dict:
    """Comprueba la ficha contra los campos del perfil (`perfiles.CampoFicha`). Sin perfil, no comprueba."""
    if not isinstance(ficha, dict):
        raise DatoNoValido("La ficha tiene que ser un conjunto de campos.")
    if campos is None:
        return ficha
    por_clave = {c.clave: c for c in campos}
    limpia = {}
    for clave, valor in ficha.items():
        campo = por_clave.get(clave)
        if campo is None:
            raise DatoNoValido(f"La ficha de este sector no tiene el campo «{clave}».")
        if valor is None or valor == "":
            continue
        if campo.tipo == "texto":
            if not isinstance(valor, str) or len(valor) > MAX_TEXTO:
                raise DatoNoValido(f"«{campo.etiqueta}» tiene que ser un texto de hasta {MAX_TEXTO} caracteres.")
        elif campo.tipo == "fecha":
            try:
                date.fromisoformat(valor)
            except (TypeError, ValueError):
                raise DatoNoValido(f"«{campo.etiqueta}» tiene que ser una fecha AAAA-MM-DD.") from None
        elif campo.tipo == "si_no":
            if not isinstance(valor, bool):
                raise DatoNoValido(f"«{campo.etiqueta}» es sí o no.")
        elif campo.tipo == "numero":
            if isinstance(valor, bool) or not isinstance(valor, int | float):
                raise DatoNoValido(f"«{campo.etiqueta}» tiene que ser un número.")
        elif campo.tipo == "opcion":
            if valor not in (campo.opciones or []):
                raise DatoNoValido(f"«{campo.etiqueta}» no admite «{valor}».")
        limpia[clave] = valor
    return limpia


_CORREO = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")


def _validar_basicos(datos: dict) -> None:
    for clave, valor in datos.items():
        if clave == "acepta_comunicaciones":
            if not isinstance(valor, bool):
                raise DatoNoValido("«Acepta comunicaciones» es sí o no.")
        elif valor is not None and (not isinstance(valor, str) or len(valor) > MAX_TEXTO):
            raise DatoNoValido(f"«{clave}» tiene que ser un texto de hasta {MAX_TEXTO} caracteres.")
    if datos.get("fecha_nacimiento"):
        try:
            nacido = date.fromisoformat(datos["fecha_nacimiento"])
        except ValueError:
            raise DatoNoValido("La fecha de nacimiento tiene que ser AAAA-MM-DD.") from None
        if nacido.isoformat() != datos["fecha_nacimiento"]:
            raise DatoNoValido("La fecha de nacimiento tiene que ser AAAA-MM-DD.")
        if not date(1900, 1, 1) <= nacido <= date.today():
            raise DatoNoValido("La fecha de nacimiento tiene que estar entre 1900 y hoy.")
    if datos.get("email") and not _CORREO.fullmatch(datos["email"].strip()):
        raise DatoNoValido(f"El correo «{datos['email'][:80]}» no es válido: va como nombre@dominio.es, sin tildes,"
                           " «ñ» ni espacios.")


def _nif(nif: str | None) -> str | None:
    """NIF en mayúsculas y sin espacios ni guiones; vacío pasa a None. No se comprueba la letra: lo hace la AEAT."""
    if nif is None:
        return None
    limpio = "".join(ch for ch in nif.upper() if ch.isalnum())
    return limpio or None


def registrar_acceso(conn: sqlite3.Connection, persona_id: int, cliente_id: int, accion: str) -> None:
    conn.execute("INSERT INTO acceso_ficha (persona_id, cliente_id, accion, momento) VALUES (?, ?, ?, ?)",
                 (persona_id, cliente_id, accion, _ahora()))


def crear_cliente(
    conn: sqlite3.Connection,
    nombre: str,
    apellidos: str | None = None,
    telefono: str | None = None,
    email: str | None = None,
    fecha_nacimiento: str | None = None,
    acepta_comunicaciones: bool = False,
    avisos: str | None = None,
    ficha: dict | None = None,
    campos: list | None = None,
    notas: str | None = None,
    fiscal_nombre: str | None = None,
    fiscal_nif: str | None = None,
    fiscal_direccion: str | None = None,
) -> int:
    if not nombre or not nombre.strip():
        raise DatoNoValido("El cliente necesita al menos un nombre.")
    _validar_basicos({"nombre": nombre, "apellidos": apellidos, "telefono": telefono, "email": email,
                      "fecha_nacimiento": fecha_nacimiento, "acepta_comunicaciones": acepta_comunicaciones,
                      "avisos": avisos, "notas": notas, "fiscal_nombre": fiscal_nombre, "fiscal_nif": fiscal_nif,
                      "fiscal_direccion": fiscal_direccion})
    ficha = validar_ficha(ficha or {}, campos)
    cur = conn.execute(
        "INSERT INTO cliente (nombre, apellidos, telefono, email, fecha_nacimiento, acepta_comunicaciones, avisos,"
        " notas, ficha, creado, fiscal_nombre, fiscal_nif, fiscal_direccion) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,"
        " ?, ?)",
        (nombre.strip(), apellidos, telefono, email, fecha_nacimiento, int(acepta_comunicaciones), avisos, notas,
         json.dumps(ficha, ensure_ascii=False), _ahora(), fiscal_nombre, _nif(fiscal_nif), fiscal_direccion),
    )
    return cur.lastrowid


def huella_ficha(conn: sqlite3.Connection, cliente_id: int) -> str:
    """Resumen de los datos de la ficha que se pueden cambiar, para saber si otra persona los ha cambiado."""
    f = conn.execute("SELECT * FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
    texto = json.dumps([f[c] for c in sorted(CAMBIABLES)] + [f["ficha"]], ensure_ascii=False)
    return hashlib.sha256(texto.encode()).hexdigest()[:16]


def actualizar_cliente(
    conn: sqlite3.Connection, cliente_id: int, cambios: dict, ficha: dict | None = None, campos: list | None = None,
    huella_vista: str | None = None,
) -> None:
    """Cambia los datos que vengan en `cambios` y, si viene `ficha`, la sustituye entera.

    `huella_vista`: la de los datos con los que se abrió la pantalla. Si alguien los ha cambiado mientras tanto, no se
    guarda nada: la pantalla manda la ficha entera y borraría, por ejemplo, una alergia recién apuntada."""
    fila = conn.execute("SELECT id FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    if huella_vista is not None and huella_vista != huella_ficha(conn, cliente_id):
        raise Cambiado("Otra persona ha cambiado esta ficha mientras la tenías abierta. No se ha guardado nada:"
                       " vuelve a abrirla y repite tu cambio.")
    desconocidos = set(cambios) - set(CAMBIABLES)
    if desconocidos:
        raise DatoNoValido(f"No se pueden cambiar: {', '.join(sorted(desconocidos))}.")
    if "nombre" in cambios and not (cambios["nombre"] or "").strip():
        raise DatoNoValido("El cliente necesita al menos un nombre.")
    _validar_basicos(cambios)
    for clave, valor in cambios.items():
        valor = int(valor) if clave == "acepta_comunicaciones" else valor
        valor = _nif(valor) if clave == "fiscal_nif" else valor
        conn.execute(f"UPDATE cliente SET {clave} = ? WHERE id = ?", (valor, cliente_id))  # clave de CAMBIABLES
    if ficha is not None:
        conn.execute("UPDATE cliente SET ficha = ? WHERE id = ?",
                     (json.dumps(validar_ficha(ficha, campos), ensure_ascii=False), cliente_id))


def _plano(texto: str) -> str:
    """Minúsculas, sin tildes ni espacios de más: «  ÁLVARO » y «alvaro» se encuentran igual."""
    t = "".join(c for c in unicodedata.normalize("NFKD", limpio.texto(texto)) if not unicodedata.combining(c)).lower()
    return " ".join(t.split())


def buscar(conn: sqlite3.Connection, texto: str = "", limite: int = 30) -> list[dict]:
    """Busca por nombre, apellidos o teléfono, sin distinguir mayúsculas ni tildes («maria» encuentra a «María»).

    Sin texto, los últimos dados de alta. El filtro se hace en Python porque LIKE de SQLite solo ignora las
    mayúsculas sin tilde; un centro tiene pocos miles de fichas, así que recorrerlas es inmediato.
    """
    limite = max(1, min(limite, 100))
    buscado = _plano(texto)
    # Un teléfono se busca por sus cifras, lleve espacios, guiones o prefijo: «611 22 33 44» y «+34 611-22-33-44».
    cifras = "".join(c for c in buscado if c.isdigit()) if re.fullmatch(r"[\d\s+().-]+", buscado) else ""
    if texto.strip() and not buscado:
        return []
    filas = conn.execute("SELECT id, nombre, apellidos, telefono FROM cliente ORDER BY id DESC")
    salida = []
    for f in filas:
        nombre = _plano(f"{f['nombre']} {f['apellidos'] or ''}")
        telefono = "".join(c for c in f["telefono"] or "" if c.isdigit())
        if not buscado or buscado in nombre or (cifras and (cifras in telefono or (
                len(telefono) >= 9 and cifras.removeprefix("34") == telefono))):
            salida.append(dict(f))
            if len(salida) >= limite:
                break
    return salida


_NADA = {"no", "ninguna", "ninguno", "ningunas", "ningunos", "ninguna conocida", "ninguno conocido",
         "ningunas conocidas", "ningunos conocidos", "no conocidas", "no conocida", "nada", "sin alergias",
         "no tiene", "-", "—"}


def _sin_nada(valor) -> bool:
    """«Ninguna conocida», «No» o «-» en un campo de texto: no hay nada que avisar (una alarma roja falsa enseña a
    no mirar las de verdad)."""
    if not isinstance(valor, str):
        return False
    t = unicodedata.normalize("NFKD", valor).encode("ascii", "ignore").decode().strip().strip(".").lower()
    return " ".join(t.split()) in _NADA


def alertas(ficha: str | dict | None, campos: list | None) -> list[str]:
    """Avisos que salen en cada cita del cliente: los campos del perfil con `alerta_cita` que tienen valor.

    Un sí/no solo avisa si es sí («Toma anticoagulantes»); un texto avisa con su contenido («Alergias: …»).
    """
    if not campos:
        return []
    datos = json.loads(ficha) if isinstance(ficha, str) else (ficha or {})
    salida = []
    for campo in campos:
        if not getattr(campo, "alerta_cita", False):
            continue
        valor = datos.get(campo.clave)
        if valor is None or valor == "" or valor is False or _sin_nada(valor):
            continue
        salida.append(campo.etiqueta if valor is True else f"{campo.etiqueta}: {valor}")
    return salida
