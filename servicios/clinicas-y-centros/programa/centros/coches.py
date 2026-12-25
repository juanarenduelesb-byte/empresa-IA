"""Concesionario (K1; CO4, CO7, CO9 y CO10): el stock de coches de la casa.

Cada coche entra con su **compra** (a quién, con qué papel, cuánto y **cómo tributó**, que decide el IVA de la venta:
`coches_cuentas.regimen_que_cabe`), va sumando **gastos** (base e IVA aparte) y tiene su **precio de venta** con la
historia de lo que se ha bajado. De ahí salen el coste real, los días en stock y lo que dejaría si se vende hoy.

**El año para vender (CO9).** Dos motivos distintos, los dos leídos el 22/12/2026
(`servicios/oficios/concesionario/normativa.md`):
- RDLeg 1/1993, art. 45.I.B).17: lo comprado a un particular para revender está exento de ITP «con carácter
  provisional» y «para elevarse a definitiva deberá justificarse la venta del vehículo adquirido dentro del año
  siguiente a la fecha de su adquisición».
- La ayuda de la DGT «Notificación de venta» (no es norma): si en un año desde la entrega el compraventa no lo ha
  vendido, «deberá solicitar el cambio de titularidad para poner el vehículo a su nombre».
El año se cuenta de fecha a fecha. Avisar 60 días antes es una decisión de la pantalla.

**Papeles (CO10).** Lo que se pide para poder venderlo es una lista de trabajo nuestra (hipótesis), no una norma: no se
ha leído el Reglamento General de Vehículos. El programa no impide vender por eso; lo enseña.

**Quién ve qué.** El comercial no ve la compra, los gastos ni el margen: `sin_costes` los quita aquí, no en la pantalla.

Los formatos de matrícula y bastidor no se comprueban (igual que en `vehiculos.py`, de donde salen las ayudas).
"""

from __future__ import annotations

import base64
import binascii
import json
import sqlite3
from datetime import date, datetime
from pathlib import Path

from . import archivos, visto
from . import coches_cuentas as cuentas
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .vehiculos import COMBUSTIBLES, _fecha, _km, _texto, limpiar, limpiar_bastidor

ESTADOS = {"en_camino": "En camino", "preparacion": "En preparación", "a_la_venta": "A la venta",
           "reservado": "Reservado", "vendido": "Vendido", "baja": "De baja"}
EN_STOCK = ("en_camino", "preparacion", "a_la_venta", "reservado")
A_MANO = ("en_camino", "preparacion", "a_la_venta")  # reservar y vender tienen su propio paso (K3)
CAMBIOS = {"manual": "Manual", "automatico": "Automático"}
CANALES = {"subasta": "Subasta", "particular": "Particular", "empresa": "Empresa o concesionario",
           "cambio": "Entregado a cambio de otro"}
GASTOS = {"transporte": "Transporte", "taller": "Taller y puesta a punto", "gestoria": "Gestoría",
          "subasta": "Comisión de la subasta (con su factura)", "garantia": "Garantía", "otro": "Otro"}
DOCUMENTOS = {"permiso": "Permiso de circulación", "ficha_tecnica": "Ficha técnica",
              "compra": "Contrato o factura de compra", "itv": "ITV", "informe_dgt": "Informe de la DGT",
              "entrega_dgt": "Entrega a compraventa notificada a la DGT", "otro": "Otro"}
PARA_VENDER = ("permiso", "ficha_tecnica", "compra", "itv", "informe_dgt")
AVISO_ANIO_DIAS = 60  # cuánto antes avisa del año para vender (de la pantalla, no de ninguna norma)
AVISO_ITV_DIAS = 30
PARADO_DIAS = 90  # a partir de cuántos días la pantalla dice que un coche está parado (hipótesis nuestra)
CAMPOS_TEXTO = {"marca": ("la marca", 40), "modelo": ("el modelo", 60), "version": ("la versión", 60),
                "color": ("el color", 40), "notas": ("las notas", 1000), "defectos": ("los defectos", 2000)}
# Lo que un comercial no puede ver nunca, a cualquier profundidad.
SOLO_GESTION = ("compra", "compras", "gastos", "resultado", "coste_cent", "regimen", "documentos_detalle", "previsto")


def _persona(conn: sqlite3.Connection, persona_id: int) -> None:
    if not conn.execute("SELECT 1 FROM persona WHERE id = ? AND activa = 1", (persona_id,)).fetchone():
        raise NoEncontrado("La persona no existe o está dada de baja.")


def _fila(conn: sqlite3.Connection, coche_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM coche WHERE id = ?", (coche_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el coche {coche_id}.")
    return f


def _cent(valor, nombre: str, minimo: int = 1) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise DatoNoValido(f"{nombre}: escribe un importe.")
    if valor < minimo:
        raise DatoNoValido(f"{nombre}: tiene que ser " + ("mayor que cero." if minimo else "cero o más."))
    return valor


def _dia(valor: str | None, nombre: str, hoy: date) -> date:
    d = _fecha(valor, nombre)
    if d is None:
        raise DatoNoValido(f"Escribe la fecha {nombre}.")
    if d > hoy:
        raise DatoNoValido(f"La fecha {nombre} todavía no ha llegado.")
    return d


def describe(c) -> str:
    return f"{c['matricula'] or 'Bastidor ' + c['bastidor']} · {c['marca']} {c['modelo']}"


def un_anio_despues(d: date) -> date:
    """De fecha a fecha; el 29 de febrero vence el 28 del año siguiente (no hay equivalente: último día del mes)."""
    try:
        return d.replace(year=d.year + 1)
    except ValueError:
        return d.replace(year=d.year + 1, day=28)


# --- Datos del coche -----------------------------------------------------------------------------------------------

def en_casa(conn: sqlite3.Connection, matricula: str | None, bastidor: str | None,
            menos: int | None = None) -> sqlite3.Row | None:
    """El coche con esa matrícula o ese bastidor que está en casa (ni vendido ni de baja), quitando `menos`."""
    return conn.execute("SELECT * FROM coche WHERE estado NOT IN ('vendido', 'baja') AND (matricula = ?1 OR bastidor ="
                        " ?2) AND id IS NOT ?3 ORDER BY id LIMIT 1", (matricula, bastidor, menos)).fetchone()


def _otras_veces(conn: sqlite3.Connection, c) -> list[dict]:
    """Las otras fichas del mismo coche (vendido y vuelto a comprar, o dado de baja), de la última a la primera."""
    return [{"id": f["id"], "referencia": f["referencia"], "estado_texto": ESTADOS[f["estado"]]} for f in conn.execute(
        "SELECT * FROM coche WHERE (matricula = ? OR bastidor = ?) AND id <> ? ORDER BY id DESC",
        (c["matricula"], c["bastidor"], c["id"]))]


def _no_antes_de_venderlo(conn: sqlite3.Connection, coche_id: int, dia: str) -> None:
    """Un coche que vuelve se compra el día que se vendió o después. Si no, es el mismo apuntado dos veces."""
    c = _fila(conn, coche_id)
    f = conn.execute(
        "SELECT o.referencia, f.fecha FROM coche o JOIN coche_venta v ON v.coche_id = o.id JOIN factura f ON f.id ="
        " v.factura_id WHERE o.estado = 'vendido' AND o.id < ?3 AND (o.matricula = ?1 OR o.bastidor = ?2) AND f.fecha >"
        " ?4 ORDER BY f.fecha DESC LIMIT 1", (c["matricula"], c["bastidor"], coche_id, dia)).fetchone()
    if f:
        raise DatoNoValido(f"Ese coche ya se vendió con la ficha {f['referencia']}, después de ese día. Si ha vuelto,"
                           " la compra es de ese día o posterior.")


def _limpiar(conn: sqlite3.Connection, datos: dict, hoy: date, coche_id: int | None = None) -> dict:
    salida: dict = {}
    for clave, (nombre, maximo) in CAMPOS_TEXTO.items():
        if clave in datos:
            salida[clave] = _texto(datos[clave], nombre, maximo, obligatorio=clave in ("marca", "modelo"))
    for clave, limpia, que in (("matricula", limpiar, "Esa matrícula"), ("bastidor", limpiar_bastidor,
                                                                      "Ese bastidor")):
        if clave in datos:
            salida[clave] = limpia(datos[clave])
            otro = salida[clave] and en_casa(conn, *((salida[clave], None) if clave == "matricula"
                                                     else (None, salida[clave])), coche_id)
            if otro:
                raise DatoNoValido(f"{que} ya es de otro coche: {otro['referencia']} ({describe(otro)}).")
    for clave, tabla, nombre in (("combustible", COMBUSTIBLES, "el combustible"), ("cambio", CAMBIOS, "el cambio")):
        if clave in datos:
            if datos[clave] not in (None, "", *tabla):
                raise DatoNoValido(f"Elige {nombre}: " + ", ".join(v.lower() for v in tabla.values()) + ".")
            salida[clave] = datos[clave] or None
    if "matriculado" in datos:
        d = _fecha(datos["matriculado"], "de la primera matriculación")
        if d and not date(1900, 1, 1) <= d <= hoy:
            raise DatoNoValido("La primera matriculación va de 1900 a hoy.")
        salida["matriculado"] = d.isoformat() if d else None
    if "km" in datos:
        salida["km"] = None if datos["km"] in (None, "") else _km(datos["km"])
    if "uso_propio" in datos:
        salida["uso_propio"] = int(bool(datos["uso_propio"]))
    return salida


def _referencia(conn: sqlite3.Connection, anio: int) -> str:
    n = conn.execute("SELECT COUNT(*) FROM coche WHERE referencia LIKE ?", (f"C{anio}-%",)).fetchone()[0]
    return f"C{anio}-{n + 1:04d}"


def crear(conn: sqlite3.Connection, datos: dict, compra: dict, persona_id: int,
          momento: datetime | None = None) -> int:
    """Da de alta un coche con su compra, todo o nada. `datos` puede traer `precio_cent` (el de venta)."""
    momento = momento or datetime.now()
    hoy = momento.date()
    _persona(conn, persona_id)
    precio = datos.get("precio_cent")
    with transaccion(conn):
        v = _limpiar(conn, {k: x for k, x in datos.items() if k not in ("precio_cent", "estado")}, hoy)
        if not v.get("matricula") and not v.get("bastidor"):
            raise DatoNoValido("Escribe la matrícula o el bastidor (uno de los dos, como mínimo).")
        for clave, nombre in (("marca", "la marca"), ("modelo", "el modelo")):
            if not v.get(clave):
                raise DatoNoValido(f"Escribe {nombre}.")
        estado = datos.get("estado") or "en_camino"
        if estado not in A_MANO:
            raise DatoNoValido("Un coche entra en camino, en preparación o a la venta.")
        columnas = ["referencia", "estado", "creado_por", "creado", *v]
        cid = conn.execute(
            f"INSERT INTO coche ({', '.join(columnas)}) VALUES ({', '.join('?' * len(columnas))})",  # noqa: S608
            (_referencia(conn, hoy.year), estado, persona_id, momento.isoformat(timespec="seconds"),
             *v.values())).lastrowid
        apuntar_compra(conn, cid, compra, persona_id, momento)
        if precio is not None:
            poner_precio(conn, cid, precio, persona_id, momento)
        elif estado == "a_la_venta":
            raise DatoNoValido("Para ponerlo a la venta, escribe el precio.")
    return cid


def huella(c: sqlite3.Row) -> str:
    """Los datos que se cambian en «Datos del coche»; el estado, la compra y el precio van por su sitio."""
    return visto.huella([c[k] for k in (*CAMPOS_TEXTO, "matricula", "bastidor", "combustible", "cambio",
                                        "matriculado", "km", "uso_propio")])


def cambiar(conn: sqlite3.Connection, coche_id: int, datos: dict, hoy: date | None = None) -> None:
    hoy = hoy or date.today()
    actual = _fila(conn, coche_id)
    visto.comprobar(datos.pop("huella_vista", None), huella(actual), "los datos de este coche")
    if actual["estado"] in ("vendido", "baja"):
        raise DatoNoValido(f"El coche está {ESTADOS[actual['estado']].lower()}: sus datos ya no cambian.")
    v = _limpiar(conn, datos, hoy, coche_id)
    if not v.get("matricula", actual["matricula"]) and not v.get("bastidor", actual["bastidor"]):
        raise DatoNoValido("El coche tiene que quedarse con matrícula o bastidor (uno de los dos, como mínimo).")
    if v:
        conn.execute("UPDATE coche SET " + ", ".join(f"{k} = ?" for k in v) + " WHERE id = ?",  # noqa: S608
                     (*v.values(), coche_id))


def mover(conn: sqlite3.Connection, coche_id: int, estado: str, motivo: str | None = None) -> None:
    """Cambia el estado a mano: en camino, en preparación, a la venta o de baja (con su motivo)."""
    c = _fila(conn, coche_id)
    if c["estado"] in ("reservado", "vendido"):
        raise DatoNoValido(f"El coche está {ESTADOS[c['estado']].lower()}: antes hay que anular la "
                           + ("reserva." if c["estado"] == "reservado" else "venta."))
    if estado == "baja":
        motivo = _texto(motivo, "el motivo de la baja", 300, obligatorio=True)
        if len(motivo) < 5:
            raise DatoNoValido("Escribe el motivo de la baja (siniestro, devuelto al vendedor, desguace…).")
    elif estado not in A_MANO:
        raise DatoNoValido("Reservar y vender se hacen con su propio botón.")
    elif estado == "a_la_venta" and precio_actual(conn, coche_id) is None:
        raise DatoNoValido("Para ponerlo a la venta, escribe antes el precio.")
    elif c["estado"] == "baja" and (otro := en_casa(conn, c["matricula"], c["bastidor"], coche_id)):
        raise DatoNoValido(f"Ese coche ya está en casa con otra ficha: {otro['referencia']}.")
    conn.execute("UPDATE coche SET estado = ?, baja_motivo = ? WHERE id = ?",
                 (estado, motivo if estado == "baja" else None, coche_id))


# --- Compra, gastos y precio ---------------------------------------------------------------------------------------

def compra_vigente(conn: sqlite3.Connection, coche_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM coche_compra WHERE coche_id = ? ORDER BY id DESC LIMIT 1", (coche_id,)).fetchone()
    if not f:
        raise NoEncontrado("Ese coche no tiene apuntada la compra.")
    return f


def apuntar_compra(conn: sqlite3.Connection, coche_id: int, datos: dict, persona_id: int,
                   momento: datetime | None = None) -> int:
    """Apunta la compra. Si ya había una, la corrige (pide el motivo) y la anterior se queda en la historia."""
    momento = momento or datetime.now()
    c = _fila(conn, coche_id)
    _persona(conn, persona_id)
    ya = conn.execute("SELECT 1 FROM coche_compra WHERE coche_id = ?", (coche_id,)).fetchone()
    if c["estado"] in ("vendido", "baja"):
        raise DatoNoValido(f"El coche está {ESTADOS[c['estado']].lower()}: la compra ya no se corrige.")
    motivo = _texto(datos.get("motivo"), "el motivo", 300)
    if ya and (not motivo or len(motivo) < 5):
        raise DatoNoValido("Para corregir la compra, escribe el motivo.")
    if datos.get("canal") not in CANALES:
        raise DatoNoValido("Di dónde se compró: " + ", ".join(x.lower() for x in CANALES.values()) + ".")
    trib = datos.get("tributacion")
    if trib not in cuentas.TRIBUTACION:
        raise DatoNoValido("Di cómo tributó la compra: de eso depende el IVA de la venta.")
    dia = _dia(datos.get("fecha"), "de la compra", momento.date())
    _no_antes_de_venderlo(conn, coche_id, dia.isoformat())
    precio = _cent(datos.get("precio_cent"), "Precio de compra")
    iva = datos.get("iva_cent") or 0
    if trib == "iva":
        iva = _cent(iva, "IVA de la factura de compra")
        esperado = cuentas.base_y_cuota(precio, cuentas.TIPO_GENERAL_BP)[1]
        if abs(iva - esperado) > 2:  # dos céntimos: el redondeo de la factura del vendedor
            raise DatoNoValido("El IVA no cuadra con el precio: en un total con el 21 % dentro serían"
                               f" {_euros(esperado)} €. Escribe el total de la factura con su IVA.")
    elif iva:
        raise DatoNoValido("Solo una factura con el IVA desglosado lleva IVA de compra.")
    if trib == "particular" and datos["canal"] == "empresa":
        raise DatoNoValido("Dices que lo vendió una empresa y que tributó como de un particular: revisa cuál es.")
    vendedor = _texto(datos.get("vendedor_nombre"), "el nombre de quien lo vendió", 120, obligatorio=True)
    if len(vendedor) < 2:
        raise DatoNoValido("Escribe el nombre de quien lo vendió.")
    nif = _texto(datos.get("vendedor_nif"), "el NIF de quien lo vendió", 20)
    documento = _texto(datos.get("documento_numero"), "el número de la factura o del contrato de compra", 60,
                       obligatorio=True)
    return conn.execute(
        "INSERT INTO coche_compra (coche_id, fecha, canal, tributacion, vendedor_nombre, vendedor_nif,"
        " documento_numero, precio_cent, iva_cent, motivo, persona_id, momento)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (coche_id, dia.isoformat(), datos["canal"], trib, vendedor, nif.upper().replace(" ", "") if nif else None,
         documento, precio, iva, motivo if ya else None, persona_id,
         momento.isoformat(timespec="seconds"))).lastrowid


def _euros(cent: int) -> str:
    entero = f"{abs(cent) // 100:,}".replace(",", ".")
    return f"{'-' if cent < 0 else ''}{entero},{abs(cent) % 100:02d}"


def apuntar_gasto(conn: sqlite3.Connection, coche_id: int, datos: dict, persona_id: int,
                  momento: datetime | None = None) -> int:
    """Un gasto del coche. También después de vendido (una factura del taller que llega tarde): cambia el margen real,
    no la factura de la venta."""
    momento = momento or datetime.now()
    c = _fila(conn, coche_id)
    _persona(conn, persona_id)
    if c["estado"] == "baja":
        raise DatoNoValido("El coche está de baja.")
    if datos.get("tipo") not in GASTOS:
        raise DatoNoValido("Elige el tipo de gasto: " + ", ".join(x.lower() for x in GASTOS.values()) + ".")
    concepto = _texto(datos.get("concepto"), "el concepto", 200, obligatorio=True)
    if len(concepto) < 2:
        raise DatoNoValido("Escribe el concepto del gasto.")
    base = _cent(datos.get("base_cent"), "Importe sin IVA")
    iva = _cent(datos.get("iva_cent") or 0, "IVA del gasto", 0)
    if iva > base:
        raise DatoNoValido("El IVA no puede ser mayor que el importe sin IVA.")
    dia = _dia(datos.get("fecha"), "del gasto", momento.date())
    return conn.execute(
        "INSERT INTO coche_gasto (coche_id, tipo, concepto, proveedor, factura_numero, fecha, base_cent, iva_cent,"
        " persona_id, momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (coche_id, datos["tipo"], concepto, _texto(datos.get("proveedor"), "el proveedor", 120),
         _texto(datos.get("factura_numero"), "el número de factura", 60), dia.isoformat(), base, iva, persona_id,
         momento.isoformat(timespec="seconds"))).lastrowid


def anular_gasto(conn: sqlite3.Connection, gasto_id: int, motivo: str, persona_id: int,
                 momento: datetime | None = None) -> int:
    """Anula un gasto mal apuntado. Devuelve el coche."""
    g = conn.execute("SELECT * FROM coche_gasto WHERE id = ?", (gasto_id,)).fetchone()
    if not g:
        raise NoEncontrado(f"No existe el gasto {gasto_id}.")
    if g["anulado_por"]:
        raise DatoNoValido("Ese gasto ya está anulado.")
    motivo = _texto(motivo, "el motivo", 300, obligatorio=True)
    if len(motivo) < 5:
        raise DatoNoValido("Escribe el motivo.")
    _persona(conn, persona_id)
    conn.execute("UPDATE coche_gasto SET anulado_por = ?, anulado_en = ?, nota_anulacion = ? WHERE id = ?",
                 (persona_id, (momento or datetime.now()).isoformat(timespec="seconds"), motivo, gasto_id))
    return g["coche_id"]


def precio_actual(conn: sqlite3.Connection, coche_id: int) -> int | None:
    f = conn.execute("SELECT precio_cent FROM coche_precio WHERE coche_id = ? ORDER BY id DESC LIMIT 1",
                     (coche_id,)).fetchone()
    return f["precio_cent"] if f else None


def poner_precio(conn: sqlite3.Connection, coche_id: int, precio_cent: int, persona_id: int,
                 momento: datetime | None = None) -> None:
    c = _fila(conn, coche_id)
    if c["estado"] in ("vendido", "baja"):
        raise DatoNoValido(f"El coche está {ESTADOS[c['estado']].lower()}: el precio ya no cambia.")
    precio = _cent(precio_cent, "Precio de venta")
    _persona(conn, persona_id)
    if precio != precio_actual(conn, coche_id):
        conn.execute("INSERT INTO coche_precio (coche_id, precio_cent, persona_id, momento) VALUES (?, ?, ?, ?)",
                     (coche_id, precio, persona_id, (momento or datetime.now()).isoformat(timespec="seconds")))


# --- Papeles -------------------------------------------------------------------------------------------------------

def apuntar_documento(conn: sqlite3.Connection, coche_id: int, datos: dict, persona_id: int,
                      carpeta: Path | None = None, momento: datetime | None = None) -> int:
    momento = momento or datetime.now()
    c = _fila(conn, coche_id)
    _persona(conn, persona_id)
    if c["estado"] == "baja":
        raise DatoNoValido("El coche está de baja.")
    if datos.get("tipo") not in DOCUMENTOS:
        raise DatoNoValido("Elige qué papel es: " + ", ".join(x.lower() for x in DOCUMENTOS.values()) + ".")
    dia = _dia(datos.get("fecha"), "del papel", momento.date())
    caduca = _fecha(datos.get("caduca"), "en que caduca")
    if datos["tipo"] == "itv" and caduca is None:
        raise DatoNoValido("Escribe hasta cuándo vale la ITV (sale en la pegatina y en la ficha técnica).")
    if caduca and caduca < dia:
        raise DatoNoValido("El papel no puede caducar antes de su fecha.")
    sha = mime = tamano = None
    if datos.get("contenido_base64"):
        if carpeta is None:
            raise DatoNoValido("Este programa no tiene carpeta de archivos configurada.")
        try:
            contenido = base64.b64decode(datos["contenido_base64"], validate=True)
        except (binascii.Error, ValueError):
            raise DatoNoValido("El archivo no llega bien (base64 no válido).") from None
        if len(contenido) > archivos.MAX_BYTES:
            raise DatoNoValido(f"El archivo pasa de {archivos.MAX_BYTES // (1024 * 1024)} MB.")
        mime, tamano = archivos.tipo_mime(contenido), len(contenido)
        if mime is None:
            raise DatoNoValido("Solo se guardan fotos JPEG, PNG o WebP y PDF.")
        sha = archivos.escribir(carpeta, contenido)
    return conn.execute(
        "INSERT INTO coche_documento (coche_id, tipo, fecha, caduca, nota, sha256, mime, tamano, persona_id, momento)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (coche_id, datos["tipo"], dia.isoformat(), caduca.isoformat() if caduca else None,
         _texto(datos.get("nota"), "la nota", 300), sha, mime, tamano, persona_id,
         momento.isoformat(timespec="seconds"))).lastrowid


def _documento(conn: sqlite3.Connection, documento_id: int) -> sqlite3.Row:
    d = conn.execute("SELECT * FROM coche_documento WHERE id = ?", (documento_id,)).fetchone()
    if not d:
        raise NoEncontrado(f"No existe el documento {documento_id}.")
    return d


def retirar_documento(conn: sqlite3.Connection, documento_id: int, motivo: str, persona_id: int,
                      momento: datetime | None = None) -> int:
    d = _documento(conn, documento_id)
    if d["retirado_por"]:
        raise DatoNoValido("Ese papel ya está retirado.")
    motivo = _texto(motivo, "el motivo", 300, obligatorio=True)
    if len(motivo) < 5:
        raise DatoNoValido("Escribe el motivo.")
    _persona(conn, persona_id)
    conn.execute("UPDATE coche_documento SET retirado_por = ?, retirado_en = ?, retirado_motivo = ? WHERE id = ?",
                 (persona_id, (momento or datetime.now()).isoformat(timespec="seconds"), motivo, documento_id))
    return d["coche_id"]


def leer_documento(conn: sqlite3.Connection, carpeta: Path, documento_id: int) -> tuple[dict, bytes]:
    d = _documento(conn, documento_id)
    if not d["sha256"]:
        raise NoEncontrado("Ese papel se apuntó sin archivo.")
    return dict(d), archivos.leer_huella(carpeta, d["sha256"])


def papeles(conn: sqlite3.Connection, coche_id: int, hoy: date) -> dict:
    """Lo que hay de cada papel para vender y lo que falta (o ha caducado)."""
    vivos = {}
    for d in conn.execute("SELECT * FROM coche_documento WHERE coche_id = ? AND retirado_por IS NULL ORDER BY fecha,"
                          " id", (coche_id,)):
        vivos[d["tipo"]] = d
    lista, faltan = [], []
    for tipo in PARA_VENDER:
        d = vivos.get(tipo)
        estado = "falta"
        if d:
            caduca = date.fromisoformat(d["caduca"]) if d["caduca"] else None
            estado = ("caducado" if caduca and caduca < hoy
                      else "pronto" if caduca and (caduca - hoy).days <= AVISO_ITV_DIAS else "bien")
        lista.append({"tipo": tipo, "texto": DOCUMENTOS[tipo], "estado": estado,
                      "fecha": d["fecha"] if d else None, "caduca": d["caduca"] if d else None})
        if estado in ("falta", "caducado"):
            faltan.append(DOCUMENTOS[tipo] + (" (caducada)" if estado == "caducado" else ""))
    return {"lista": lista, "faltan": faltan}


# --- Consultas -----------------------------------------------------------------------------------------------------

def anio_para_vender(compra, hoy: date) -> dict:
    limite = un_anio_despues(date.fromisoformat(compra["fecha"]))
    dias = (limite - hoy).days
    motivos = []
    if compra["tributacion"] == "particular":
        motivos.append("La exención del ITP de la compra es provisional: hay que venderlo en un año (RDLeg 1/1993, art."
                       " 45.I.B).17).")
    motivos.append("Pasado un año desde la entrega, la DGT pide poner el coche a nombre de la empresa (ayuda"
                   " «Notificación de venta»).")
    return {"limite": limite.isoformat(), "dias": dias, "motivos": motivos,
            "estado": "pasado" if dias < 0 else "pronto" if dias <= AVISO_ANIO_DIAS else "bien"}


def _gastos(conn: sqlite3.Connection, coche_id: int) -> list[dict]:
    return [{**dict(g), "tipo_texto": GASTOS[g["tipo"]]} for g in conn.execute(
        "SELECT g.*, p.nombre AS persona FROM coche_gasto g JOIN persona p ON p.id = g.persona_id"
        " WHERE g.coche_id = ? ORDER BY g.fecha, g.id", (coche_id,))]


def regimen(conn: sqlite3.Connection, coche_id: int) -> dict:
    """Qué régimen de IVA cabe hoy en este coche (CO7), con lo comprado y lo gastado hasta ahora."""
    c, compra = _fila(conn, coche_id), compra_vigente(conn, coche_id)
    taller = conn.execute("SELECT IFNULL(SUM(base_cent), 0) FROM coche_gasto WHERE coche_id = ? AND tipo = 'taller'"
                          " AND anulado_por IS NULL", (coche_id,)).fetchone()[0]
    return cuentas.regimen_que_cabe(compra["tributacion"], compra["precio_cent"], taller, bool(c["uso_propio"]))


def _presenta(conn: sqlite3.Connection, c: sqlite3.Row, hoy: date) -> dict:
    v = dict(c)
    compra = compra_vigente(conn, c["id"])
    gastado = conn.execute("SELECT IFNULL(SUM(base_cent), 0) FROM coche_gasto WHERE coche_id = ? AND anulado_por IS"
                           " NULL", (c["id"],)).fetchone()[0]
    r = regimen(conn, c["id"])
    precio = precio_actual(conn, c["id"])
    dias = (hoy - date.fromisoformat(compra["fecha"])).days
    vendido = None
    if c["estado"] == "vendido":  # K3: lo que ha dejado de verdad, con el precio y el régimen de su factura
        from . import venta_coches  # usa este módulo: se importa aquí para no hacer un ciclo

        venta = venta_coches.venta_vigente(conn, c["id"])
        vendido = venta_coches.resultado_real(conn, venta)
        # Una factura del taller que llega tarde puede dejar sin sitio al REBU con el que ya se facturó.
        avisos = ([f"Se facturó en REBU y, con lo apuntado después, ya no cabría ({r['norma']}): pregunta a tu asesor"
                   " si hay que rectificar la factura."]
                  if venta["regimen"] == "rebu" and r["regimen"] != "rebu" else [])
        r, precio = {**r, "regimen": venta["regimen"], "norma": venta["norma"], "avisos": avisos,
                     "motivo": "Vendido en REBU." if venta["regimen"] == "rebu" else "Vendido en régimen general."
                     }, venta["precio_cent"]
    v.update({
        "descripcion": describe(c), "estado_texto": ESTADOS[c["estado"]],
        "combustible_texto": COMBUSTIBLES.get(c["combustible"]), "cambio_texto": CAMBIOS.get(c["cambio"]),
        "precio_cent": precio, "dias_en_stock": dias if c["estado"] in EN_STOCK else None,
        "parado": c["estado"] in ("preparacion", "a_la_venta") and dias >= PARADO_DIAS,
        "anio": anio_para_vender(compra, hoy) if c["estado"] in EN_STOCK else None,
        "papeles": papeles(conn, c["id"], hoy), "regimen": r,
        "coste_cent": compra["precio_cent"] - compra["iva_cent"] + gastado,
        "resultado": vendido or (
            cuentas.resultado(r["regimen"], precio, compra["precio_cent"], compra["iva_cent"], gastado)
            if precio and r["regimen"] else None),
    })
    return v


def lista(conn: sqlite3.Connection, filtro: str = "stock", texto: str = "", hoy: date | None = None) -> list[dict]:
    """`filtro`: «stock» (sin vender), «todos» o un estado. Los que más días llevan, primero."""
    hoy = hoy or date.today()
    if filtro not in ("stock", "todos", *ESTADOS):
        raise DatoNoValido("Ese filtro no existe.")
    estados = EN_STOCK if filtro == "stock" else tuple(ESTADOS) if filtro == "todos" else (filtro,)
    buscado = "".join(texto.upper().split())
    salida = []
    for c in conn.execute(f"SELECT * FROM coche WHERE estado IN ({', '.join('?' * len(estados))}) ORDER BY id",  # noqa: S608
                          estados):
        junto = "".join(f"{c['referencia']}{c['matricula'] or ''}{c['bastidor'] or ''}{c['marca']}{c['modelo']}"
                        f"{c['version'] or ''}".upper().split())
        if buscado in junto:
            salida.append(_presenta(conn, c, hoy))
    salida.sort(key=lambda v: (v["dias_en_stock"] is None, -(v["dias_en_stock"] or 0), -v["id"]))
    return salida


def ficha(conn: sqlite3.Connection, coche_id: int, hoy: date | None = None) -> dict:
    hoy = hoy or date.today()
    f = _fila(conn, coche_id)
    v = {**_presenta(conn, f, hoy), "huella": huella(f)}
    v["otras_veces"] = _otras_veces(conn, v)
    compras = [{**dict(f), "canal_texto": CANALES[f["canal"]],
                "tributacion_texto": cuentas.TRIBUTACION[f["tributacion"]]} for f in conn.execute(
        "SELECT c.*, p.nombre AS persona FROM coche_compra c JOIN persona p ON p.id = c.persona_id"
        " WHERE c.coche_id = ? ORDER BY c.id DESC", (coche_id,))]
    v["compra"], v["compras"] = compras[0], compras
    v["gastos"] = _gastos(conn, coche_id)
    v["precios"] = [dict(f) for f in conn.execute(
        "SELECT x.precio_cent, x.momento, p.nombre AS persona FROM coche_precio x JOIN persona p ON p.id = x.persona_id"
        " WHERE x.coche_id = ? ORDER BY x.id DESC", (coche_id,))]
    v["documentos_detalle"] = [{**dict(d), "tipo_texto": DOCUMENTOS[d["tipo"]]} for d in conn.execute(
        "SELECT d.*, p.nombre AS persona FROM coche_documento d JOIN persona p ON p.id = d.persona_id"
        " WHERE d.coche_id = ? ORDER BY d.fecha DESC, d.id DESC", (coche_id,))]
    from . import venta_coches  # K3: reserva, venta, cobros, entrega y garantía (lo ven los tres roles)

    v["comercial"] = venta_coches.de_coche(conn, coche_id, hoy)
    v["previsto"] = previsto(conn, coche_id)
    return v


def previsto(conn: sqlite3.Connection, coche_id: int) -> dict | None:
    """Lo que se calculó en la mesa al ganarlo (K7, F10 de la auditoría K6). Un coche recién llegado, sin gastos
    apuntados, parece dejar más de lo que va a dejar: la ficha enseña las dos cuentas."""
    f = conn.execute("SELECT x.cuenta, x.margen_cent FROM lote_calculo x JOIN lote l ON l.id = x.lote_id"
                     " WHERE l.coche_id = ? AND x.accion = 'ganado' ORDER BY x.id DESC LIMIT 1", (coche_id,)).fetchone()
    if not f:
        return None
    cuenta = json.loads(f["cuenta"])
    if cuenta.get("gastos_cent") is None or f["margen_cent"] is None:
        return None  # se ganó sin precio de venta previsto: no hubo cuenta
    return {"margen_cent": f["margen_cent"], "gastos_cent": cuenta["gastos_cent"], "venta_cent": cuenta["venta_cent"]}


def resumen_stock(coches: list[dict]) -> dict:
    """Lo que hay metido en el stock, para la cabecera de la lista (dueño y administración)."""
    en = [c for c in coches if c["estado"] in EN_STOCK]
    return {"coches": len(en), "coste_cent": sum(c["coste_cent"] for c in en),
            "precio_cent": sum(c["precio_cent"] or 0 for c in en),
            "margen_cent": sum(c["resultado"]["margen_neto_cent"] for c in en if c["resultado"]),
            "sin_precio": sum(1 for c in en if c["precio_cent"] is None),
            "parados": sum(1 for c in en if c["parado"]),
            "dias_medios": round(sum(c["dias_en_stock"] for c in en) / len(en)) if en else None}


def sin_costes(v: dict) -> dict:
    """Lo que ve el comercial de un coche: ni compra, ni gastos, ni margen, ni los papeles con sus archivos (el
    contrato de compra lleva el precio). Del año para vender, solo cuántos días quedan."""
    v = {k: x for k, x in v.items() if k not in SOLO_GESTION}
    if v.get("anio"):
        v["anio"] = {k: v["anio"][k] for k in ("limite", "dias", "estado")}
    return v
