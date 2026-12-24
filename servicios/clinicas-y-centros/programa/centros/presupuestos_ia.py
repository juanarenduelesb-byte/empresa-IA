"""Presupuestos (B4, PR1 ◐): de una descripción a un borrador, con el hueco para la IA **apagado**.

El programa no trae ningún modelo ni llama a ninguno: `crear_app` admite un `redactor` y nadie se lo pasa. En las
pruebas es uno simulado. Encender uno de verdad es otra decisión (D-057): proveedor, coste, contrato de encargado del
tratamiento y que la descripción sale del ordenador.

Qué hace cada parte:
- **El modelo** solo lee la descripción y la lista de tarifas (código, texto y unidad) y dice qué tarifa encaja con cada
  cosa y cuánto. **No ve los precios ni los puede devolver**: la forma de su respuesta no tiene dónde ponerlos, y con
  cualquier campo de más se tira entera.
- **El código** pone el precio, siempre el de la tarifa de hoy. Lo que no encaja entra sin precio y marcado. Una
  cantidad que no está escrita en la descripción entra marcada.
- **La persona** revisa cada línea: mientras quede una por revisar, no se puede presentar.

Lo que saldría del ordenador va sin el nombre ni los apellidos del cliente (también sueltos y sin tildes), sin su
teléfono, su correo, su NIF ni su dirección fiscal si están en su ficha, y sin nada con forma de teléfono español,
correo, NIF o IBAN. Es un filtro, no una garantía: si alguien escribe «el piso de mi vecina Rosa», «Rosa» pasa.
"""

from __future__ import annotations

import re
import sqlite3
import unicodedata
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from . import presupuestos as pr
from .db import transaccion
from .errores import DatoNoValido

MAX_TEXTO = 4000
MAX_TARIFAS = 1000
MAX_PROPUESTAS = 60

# Un redactor recibe la descripción limpia y las tarifas, y devuelve un diccionario con la forma de `Respuesta`.
Redactor = Callable[[str, list[dict]], dict]


class LineaPropuesta(BaseModel):
    model_config = ConfigDict(extra="forbid")  # un «precio», por ejemplo, invalida la respuesta entera

    texto: str = Field(min_length=1, max_length=500)
    codigo: str | None = Field(default=None, max_length=20)
    cantidad: Decimal | None = Field(default=None, gt=0, le=1_000_000, allow_inf_nan=False)


class Respuesta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lineas: list[LineaPropuesta] = Field(max_length=MAX_PROPUESTAS)


_PERSONALES = (
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[correo]"),
    (re.compile(r"\b[A-Z]{2}\d{2}(?:[ -]?\d{4}){5}\b", re.IGNORECASE), "[cuenta]"),
    (re.compile(r"\b(?:\d{8}|[XYZ]\d{7}|[A-HJ-NP-SUVW]\d{7})[ -]?[A-Z0-9]\b", re.IGNORECASE), "[NIF]"),
    (re.compile(r"(?<!\d)(?:(?:\+|00)34[ .-]?)?[6789]\d{2}(?:[ .-]?\d{3}){2}(?!\d)"), "[teléfono]"),
    (re.compile(r"(?<!\d)(?:(?:\+|00)34[ .-]?)?[6789]\d{2}(?:[ .-]?\d{2}){3}(?!\d)"), "[teléfono]"),
)


# Trozos de un nombre que no identifican a nadie y que aparecen en cualquier descripción.
_CORRIENTES = {"del", "las", "los", "san", "santa", "calle", "casa", "obra", "sala", "comunidad", "propietarios",
               "estudio", "academia", "cafeteria", "bar", "hotel", "taller", "clinica", "tienda"}


def _llano(texto: str) -> str:
    """Sin tildes y en minúsculas, letra por letra: mide lo mismo que el original, para poder cortar en su sitio."""
    return "".join((unicodedata.normalize("NFD", c)[0].lower() or c)[0] for c in texto)


def limpiar(texto: str, cliente: dict) -> str:
    """La descripción sin los datos del cliente que conoce el programa ni lo que tiene forma de dato personal."""
    texto = unicodedata.normalize("NFC", texto)

    def quita(dato: str, cambio: str) -> None:
        nonlocal texto
        llano = _llano(texto)
        for m in reversed(list(re.finditer(rf"(?<!\w){re.escape(_llano(dato))}(?!\w)", llano))):
            texto = texto[:m.start()] + cambio + texto[m.end():]

    def dato(clave: str) -> str:
        return " ".join(unicodedata.normalize("NFC", cliente.get(clave) or "").split())

    # Lo que consta en la ficha, tal cual. El teléfono, también con otros espacios o de otro país.
    for clave, cambio in (("email", "[correo]"), ("fiscal_nif", "[NIF]"), ("fiscal_direccion", "[dirección]")):
        if len(dato(clave)) >= 5:
            quita(dato(clave), cambio)
    cifras = re.sub(r"\D", "", dato("telefono"))
    if len(cifras) >= 6:
        texto = re.sub(r"(?<!\d)\+?" + r"[ .\-]?".join(cifras) + r"(?!\d)", "[teléfono]", texto)
    for patron, cambio in _PERSONALES:
        texto = patron.sub(cambio, texto)
    enteros = [dato(k) for k in ("nombre_completo", "fiscal_nombre", "apellidos", "nombre")]
    sueltos = {x for k in ("nombre", "apellidos") for x in dato(k).split() if _llano(x) not in _CORRIENTES}
    for x in [*enteros, *sorted(sueltos, key=len, reverse=True)]:
        if len(x) >= 3:
            quita(x, "[cliente]")
    return texto


def preparar(conn: sqlite3.Connection, pres_id: int, texto: str) -> tuple[str, list[dict]]:
    """Lo único que vería el modelo. Comprueba antes que el presupuesto se puede cambiar."""
    p = pr._editable(conn, pres_id)
    texto = (texto or "").strip()
    if len(texto) < 10:
        raise DatoNoValido("Cuenta el trabajo con algo más de detalle (qué hay que hacer y cuánto).")
    if len(texto) > MAX_TEXTO:
        raise DatoNoValido(f"La descripción tiene como mucho {MAX_TEXTO} letras.")
    c = dict(conn.execute("SELECT nombre, apellidos, fiscal_nombre, fiscal_nif, fiscal_direccion,"
                          " telefono, email FROM cliente WHERE id = ?",
                          (p["cliente_id"],)).fetchone())
    c["nombre_completo"] = " ".join(x for x in (c["nombre"], c["apellidos"]) if x)
    tarifas = [dict(f) for f in conn.execute(
        "SELECT codigo, descripcion, unidad FROM partida WHERE activa = 1 ORDER BY codigo LIMIT ?", (MAX_TARIFAS,))]
    if not tarifas:
        raise DatoNoValido("Pon antes tus tarifas: los precios del borrador salen siempre de ellas.")
    return limpiar(texto, c), tarifas


def pedir(redactor: Redactor, texto: str, tarifas: list[dict]) -> Respuesta:
    """Llama al redactor y comprueba su respuesta. Si falla o no tiene la forma pedida, no se guarda nada."""
    try:
        return Respuesta.model_validate(redactor(texto, tarifas))
    except ValidationError:
        raise DatoNoValido("La propuesta no ha llegado bien y no se ha guardado nada. Prueba otra vez o haz el"
                           " presupuesto a mano.") from None
    except Exception:  # noqa: BLE001  (red, cuota, lo que sea: el presupuesto a mano sigue funcionando)
        raise DatoNoValido("Ahora mismo no se puede preparar el borrador. Haz el presupuesto a mano.") from None


def _numeros(texto: str) -> set[Decimal]:
    """Los números escritos en la descripción: 12, 2,5, 1.200…"""
    salida = set()
    for t in re.findall(r"\d+(?:[.,]\d+)*", texto):
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", t):
            salida.add(Decimal(t.replace(".", "").replace(",", ".")))
        if t.count(",") + t.count(".") <= 1:
            salida.add(Decimal(t.replace(",", ".")))
    return salida


def guardar(conn: sqlite3.Connection, pres_id: int, texto: str, respuesta: Respuesta,
            momento: datetime | None = None) -> dict:
    """Añade las líneas propuestas al borrador, todas por revisar. El precio es el de la tarifa; aquí no llega."""
    escritos = _numeros(texto)
    con, sin = 0, 0
    with transaccion(conn):
        for x in respuesta.lineas:
            tarifa = conn.execute("SELECT id FROM partida WHERE upper(codigo) = upper(?) AND activa = 1",
                                  (x.codigo or "",)).fetchone()
            cantidad = None if x.cantidad is None else int((x.cantidad * 1000).to_integral_value()) or None
            dudas = []
            if tarifa is None:
                dudas.append("no está en tus tarifas: pon tú el precio")
            if cantidad is not None and x.cantidad not in escritos:
                dudas.append("la cantidad no estaba escrita en tu descripción")
            aviso = "Propuesto a partir de tu descripción"
            aviso += f"; {'; '.join(dudas)}." if dudas else ": compruébalo."
            datos = {"cantidad_mil": cantidad}
            if tarifa is not None:
                datos["partida_id"] = tarifa["id"]
                con += 1
            else:
                datos |= {"descripcion": x.texto, "precio_cent": None}
                sin += 1
            pr.anadir_linea(conn, pres_id, datos, momento, origen="propuesta", por_revisar=aviso)
    return {"con_tarifa": con, "sin_tarifa": sin}
