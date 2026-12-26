"""Reformas (R2, RE9): presupuesto de obra por capítulos, partidas y mediciones, aceptado con firma, e imprimible.

Es RE1 **sin IA**: lo monta la oficina a mano desde el banco de precios (R1). Como lo hacen Presto («líneas de
medición»), Menfis («mediciones desglosadas»), Midex y Tree construcción (leídos en R0, fuentes en
`servicios/oficios/TERMINADO.md`), y con lo que ya hacía el presupuesto del Taller (documento exacto con su huella,
que no cambia una vez presentado, y aceptación con firma en la tablet).

- **Borrador.** Cada obra tiene sus **capítulos** (Demoliciones, Fontanería…) y en cada uno sus **líneas**: una
  partida del banco (se copian código, descripción, unidad, precio sin IVA y descompuesto: cambiar el banco después
  no cambia el presupuesto) o una escrita a mano. La cantidad de cada línea es la suma de sus **líneas de medición**
  (comentario, unidades, largo, ancho y alto; el parcial es el producto de los que se escriban, y unas unidades
  negativas restan, como un hueco de ventana), o se escribe directamente si no hay mediciones. Las cantidades van en
  milésimas; cada parcial y cada importe se redondean a la milésima y al céntimo con las mitades hacia arriba.
- **Totales.** Importe de cada línea = cantidad × precio; total de cada capítulo; base imponible (sin IVA) = suma de
  capítulos; cuota y total con IVA.
- **IVA.** El presupuesto lleva el tipo que elige la empresa, con una **propuesta** a la vista que sale de la Ley
  37/1992, art. 91.Uno.2.10.º (redacción del RDL 29/2026, desde el 1/12/2026; copia literal en
  `servicios/oficios/reformas/normativa.md`): 10 % solo si se cumplen a) el tipo de obra (vivienda de un particular
  para su uso, comunidad de propietarios o vivienda alquilada como vivienda habitual), b) la vivienda terminó al menos
  dos años antes del inicio de la obra y c) los materiales no pasan del 40 % de la base, calculado con el descompuesto
  de cada línea. Si falla o falta algo, 21 % (art. 90.Uno). El medio de pago del a) (tarjeta, transferencia, cheque
  nominativo o ingreso en cuenta) no se sabe al presupuestar: el documento lo avisa y lo comprueba la caja (R3).
  Si la empresa elige otro tipo que el propuesto, escribe por qué (por ejemplo, el 91.Uno.3, que no se calcula).
  **El IVA definitivo es el de cada factura** (R3, RE11). Borrador: lo confirma el asesor (pregunta 19 de docs/21).
- **Validez.** Ninguna norma leída fija un plazo para un presupuesto de obra (el art. 14.1 del RD 1457/1986 es de
  talleres de vehículos): la pone la empresa, en días naturales, 30 si no dice otra cosa.
- **Presentar.** Copia el borrador entero con el texto exacto del documento y su huella. Presentado no cambia (lo
  protege la base, migración 0047); presentar otro sustituye al anterior.
- **Aceptar.** El cliente, o quien firma en su nombre, firma con el dedo en la tablet dentro de la validez, y puede
  aceptar **por capítulos**. El documento de aceptación lleva la huella del presupuesto, qué capítulos acepta y cuáles
  no, y el importe aceptado. La obra pasa a «aceptada». Lo que no se acepta no se hace (ni se certificará, R3).

- **Desistir** (repaso del 22/12/2026; RDLeg 1/2007, leído en el BOE). Una reforma se firma muchas veces en casa del
  cliente: es un contrato «fuera del establecimiento» (art. 92.2.a) y, si es un consumidor (también una comunidad),
  tiene catorce días para echarse atrás, o treinta si la visita no la pidió (art. 102.1). Al presentar se dice quién
  contrata y dónde firma; entonces el documento lleva la información y el formulario del anexo I, y al firmar
  se pregunta si quiere que se empiece antes (art. 99.3). No se aplica a «la transformación sustancial de edificios
  existentes» (art. 93.f): si la obra lo es lo dice la empresa, no el programa. Un presupuesto sin ese dato (los de
  antes, o por la API) sale como siempre.

No hecho y dicho: presupuestos de ampliación o reformados de una obra ya aceptada, mover líneas de un capítulo a otro
de golpe, BC3 (RE15, formato no leído) y retenciones de garantía (sin fuente).
"""

from __future__ import annotations

import base64
import sqlite3
from datetime import date, datetime, timedelta

from . import banco_precios, obras, visto
from .consentimientos import AVISO_BORRADOR, entre, huella, leer_firma
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

TIPOS_IVA = {1000: "10 %", 2100: "21 %"}
REDUCIDO, GENERAL = 1000, 2100  # Ley 37/1992, art. 91.Uno.2.10.º y art. 90.Uno
MATERIAL_MAX_PCT = 40  # art. 91.Uno.2.10.º c): «su coste no exceda del 40 por ciento de la base imponible»
VALIDEZ_DIAS = 30  # hipótesis: ninguna norma leída fija la validez de un presupuesto de obra; la pone la empresa
MAX_VALIDEZ = 365
MAX_MIL = 1_000_000_000  # 1.000.000 de unidades, en milésimas
MAX_CAPITULOS, MAX_LINEAS, MAX_MEDICIONES = 99, 999, 200
ESTADOS = {"presentado": "Presentado", "aceptado": "Aceptado", "rechazado": "Rechazado", "sustituido": "Sustituido"}
PARTES = banco_precios.PARTES
# Quién contrata y dónde firma (RDLeg 1/2007). Consumidor es también una comunidad de propietarios (art. 3.1).
CONTRATOS = {
    "fuera": "Un consumidor o una comunidad, y firma en su casa o fuera de nuestro local",
    "local": "Un consumidor o una comunidad, y firma en nuestro local",
    "visita": "Un consumidor al que visitamos sin que lo pidiera",
    "urgente": "Un consumidor que pidió la visita para una reparación o un mantenimiento urgente",
    "sustancial": "Un consumidor, y la obra transforma de forma sustancial el edificio (art. 93.f)",
    "empresa": "Una empresa o un profesional",
}
DESISTIMIENTO = {"fuera": 14, "visita": 30}  # días naturales: RDLeg 1/2007, arts. 102.1 y 104.a


# --- Cifras ---------------------------------------------------------------------------------------------------------

def _redondea(numerador: int, denominador: int) -> int:
    """División entera redondeada a la más cercana, con las mitades hacia arriba (lejos del cero)."""
    signo = -1 if (numerador < 0) != (denominador < 0) else 1
    n, d = abs(numerador), abs(denominador)
    return signo * ((2 * n + d) // (2 * d))


def parcial(uds: int | None, largo: int | None, ancho: int | None, alto: int | None) -> int:
    """Parcial de una línea de medición, en milésimas: el producto de los factores que se han escrito."""
    factores = [f for f in (uds, largo, ancho, alto) if f is not None]
    if not factores:
        raise DatoNoValido("Escribe al menos las unidades, el largo, el ancho o el alto.")
    producto = 1
    for f in factores:
        producto *= f
    return _redondea(producto, 1000 ** (len(factores) - 1))


def importe(cantidad_mil: int, precio_cent: int) -> int:
    """Importe de una línea en céntimos: cantidad × precio por unidad, al céntimo."""
    return _redondea(cantidad_mil * precio_cent, 1000)


def cuota(base_cent: int, tipo_bp: int) -> int:
    return _redondea(base_cent * tipo_bp, 10000)


def _eur(cent: int) -> str:
    signo = "-" if cent < 0 else ""
    entero, resto = divmod(abs(cent), 100)
    return signo + f"{entero:,}".replace(",", ".") + f",{resto:02d} €"


def num(mil: int | None) -> str:
    """Cantidad en milésimas con coma decimal: 2 decimales como poco y 3 si hacen falta (12,50 · 2,355)."""
    if mil is None:
        return ""
    signo = "-" if mil < 0 else ""
    entero, resto = divmod(abs(mil), 1000)
    dec = f"{resto:03d}"
    dec = dec[:2] if dec.endswith("0") else dec
    return signo + f"{entero:,}".replace(",", ".") + "," + dec


def _dia(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def _pct(bp: int) -> str:
    return f"{bp / 100:g}".replace(".", ",") + " %"


def _texto(valor, nombre: str, maximo: int, minimo: int = 1) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    valor = " ".join((valor or "").split())
    if not valor:
        return None
    if any(ord(c) < 32 for c in valor):  # un carácter de control no se ve y la base lo cuenta como final del texto
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} lleva un carácter que no se puede guardar.")
    if len(valor) < minimo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} necesita al menos {minimo} caracteres.")
    if len(valor) > maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} tiene como mucho {maximo} caracteres.")
    return valor


def _mil(valor, nombre: str, minimo: int, permite_nulo: bool = True) -> int | None:
    if valor is None and permite_nulo:
        return None
    if isinstance(valor, bool) or not isinstance(valor, int) or not minimo <= valor <= MAX_MIL:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es una cantidad válida.")
    return valor


# --- Obra y borrador -----------------------------------------------------------------------------------------------

def _obra(conn: sqlite3.Connection, obra_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM obra WHERE id = ?", (obra_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la obra {obra_id}.")
    return f


def aceptado(conn: sqlite3.Connection, obra_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM obra_presupuesto WHERE obra_id = ? AND estado = 'aceptado'",
                        (obra_id,)).fetchone()


def _presentado(conn: sqlite3.Connection, obra_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM obra_presupuesto WHERE obra_id = ? AND estado = 'presentado'",
                        (obra_id,)).fetchone()


def _editable(conn: sqlite3.Connection, obra_id: int) -> sqlite3.Row:
    """El borrador se cambia mientras la obra está en presupuesto y no tiene un presupuesto aceptado."""
    o = _obra(conn, obra_id)
    a = aceptado(conn, obra_id)
    if a:
        raise DatoNoValido(f"La obra tiene el presupuesto {a['numero']} aceptado y firmado: ya no se cambia.")
    if o["estado"] != "presupuesto":
        raise DatoNoValido(f"La obra está {obras.ESTADOS[o['estado']].lower()}: el presupuesto se hace con la obra"
                           " en presupuesto.")
    return o


def _capitulo(conn: sqlite3.Connection, capitulo_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM obra_capitulo WHERE id = ?", (capitulo_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el capítulo {capitulo_id}.")
    return f


def _linea(conn: sqlite3.Connection, linea_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM obra_linea WHERE id = ?", (linea_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la línea {linea_id}.")
    return f


def obra_de_capitulo(conn: sqlite3.Connection, capitulo_id: int) -> int:
    return _capitulo(conn, capitulo_id)["obra_id"]


def obra_de_linea(conn: sqlite3.Connection, linea_id: int) -> int:
    return _linea(conn, linea_id)["obra_id"]


def obra_de_medicion(conn: sqlite3.Connection, medicion_id: int) -> int:
    f = conn.execute("SELECT l.obra_id FROM obra_medicion m JOIN obra_linea l ON l.id = m.linea_id WHERE m.id = ?",
                     (medicion_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la medición {medicion_id}.")
    return f["obra_id"]


def obra_de_presupuesto(conn: sqlite3.Connection, presupuesto_id: int) -> int:
    return _presupuesto(conn, presupuesto_id)["obra_id"]


def _siguiente(conn: sqlite3.Connection, tabla: str, campo: str, valor: int) -> int:
    return (conn.execute(f"SELECT MAX(orden) FROM {tabla} WHERE {campo} = ?",  # noqa: S608
                         (valor,)).fetchone()[0] or 0) + 1


def nuevo_capitulo(conn: sqlite3.Connection, obra_id: int, nombre: str) -> int:
    _editable(conn, obra_id)
    nombre = _texto(nombre, "el nombre del capítulo", 80)
    if not nombre:
        raise DatoNoValido("Escribe el nombre del capítulo (por ejemplo, «Demoliciones»).")
    if conn.execute("SELECT COUNT(*) FROM obra_capitulo WHERE obra_id = ?", (obra_id,)).fetchone()[0] >= MAX_CAPITULOS:
        raise DatoNoValido(f"Un presupuesto tiene como mucho {MAX_CAPITULOS} capítulos.")
    if conn.execute("SELECT 1 FROM obra_capitulo WHERE obra_id = ? AND lower(nombre) = lower(?)",
                    (obra_id, nombre)).fetchone():
        raise DatoNoValido(f"Ya hay un capítulo «{nombre}» en esta obra.")
    return conn.execute("INSERT INTO obra_capitulo (obra_id, nombre, orden) VALUES (?, ?, ?)",
                        (obra_id, nombre, _siguiente(conn, "obra_capitulo", "obra_id", obra_id))).lastrowid


def cambiar_capitulo(conn: sqlite3.Connection, capitulo_id: int, nombre: str | None = None,
                     mover: str | None = None) -> None:
    """Cambia el nombre o lo sube o baja un puesto."""
    c = _capitulo(conn, capitulo_id)
    _editable(conn, c["obra_id"])
    if nombre is not None:
        nombre = _texto(nombre, "el nombre del capítulo", 80)
        if not nombre:
            raise DatoNoValido("Escribe el nombre del capítulo.")
        if conn.execute("SELECT 1 FROM obra_capitulo WHERE obra_id = ? AND lower(nombre) = lower(?) AND id != ?",
                        (c["obra_id"], nombre, capitulo_id)).fetchone():
            raise DatoNoValido(f"Ya hay un capítulo «{nombre}» en esta obra.")
        conn.execute("UPDATE obra_capitulo SET nombre = ? WHERE id = ?", (nombre, capitulo_id))
    if mover is not None:
        if mover not in ("arriba", "abajo"):
            raise DatoNoValido("El capítulo se mueve arriba o abajo.")
        ids = [f[0] for f in conn.execute("SELECT id FROM obra_capitulo WHERE obra_id = ? ORDER BY orden, id",
                                          (c["obra_id"],))]
        i = ids.index(capitulo_id)
        j = i - 1 if mover == "arriba" else i + 1
        if 0 <= j < len(ids):
            ids[i], ids[j] = ids[j], ids[i]
            conn.executemany("UPDATE obra_capitulo SET orden = ? WHERE id = ?",
                             [(n, x) for n, x in enumerate(ids, start=1)])


def quitar_capitulo(conn: sqlite3.Connection, capitulo_id: int) -> None:
    c = _capitulo(conn, capitulo_id)
    _editable(conn, c["obra_id"])
    if conn.execute("SELECT 1 FROM obra_linea WHERE capitulo_id = ?", (capitulo_id,)).fetchone():
        raise DatoNoValido(f"El capítulo «{c['nombre']}» tiene partidas: quítalas antes.")
    conn.execute("DELETE FROM obra_capitulo WHERE id = ?", (capitulo_id,))


def _capitulo_de_partida(conn: sqlite3.Connection, obra_id: int, nombre: str | None) -> int:
    """El capítulo de la obra con el nombre del capítulo de la partida (sin distinguir mayúsculas); si no hay, se
    crea. Una partida sin capítulo va a «Varios»."""
    nombre = nombre or "Varios"
    f = conn.execute("SELECT id FROM obra_capitulo WHERE obra_id = ? AND lower(nombre) = lower(?)",
                     (obra_id, nombre)).fetchone()
    return f["id"] if f else nuevo_capitulo(conn, obra_id, nombre)


def anadir_linea(conn: sqlite3.Connection, obra_id: int, partida_id: int | None = None,
                 capitulo_id: int | None = None, codigo: str | None = None, descripcion: str | None = None,
                 unidad: str | None = None, precio_cent: int | None = None, cantidad_mil: int | None = None,
                 momento: datetime | None = None, **partes) -> int:
    """Una partida del banco (se copia tal cual está hoy) o una escrita. Sin capítulo, la del banco va al capítulo de
    su mismo nombre (se crea si no está) y la escrita lo necesita."""
    _editable(conn, obra_id)
    if set(partes) - set(PARTES):
        raise DatoNoValido("Las partes del descompuesto son mano de obra, material, maquinaria y subcontrata.")
    if conn.execute("SELECT COUNT(*) FROM obra_linea WHERE obra_id = ?", (obra_id,)).fetchone()[0] >= MAX_LINEAS:
        raise DatoNoValido(f"Un presupuesto tiene como mucho {MAX_LINEAS} partidas.")
    cantidad_mil = _mil(cantidad_mil, "la cantidad", 1)
    if partida_id is not None:
        p = conn.execute("SELECT * FROM partida WHERE id = ?", (partida_id,)).fetchone()
        if not p or not p["activa"]:
            raise NoEncontrado("Esa partida no está en el banco de precios o está de baja.")
        datos = {"partida_id": p["id"], "codigo": p["codigo"], "descripcion": p["descripcion"], "unidad": p["unidad"],
                 "precio_cent": p["precio_cent"], **{k: p[k] for k in PARTES}}
        if capitulo_id is None:
            capitulo_id = _capitulo_de_partida(conn, obra_id, p["capitulo"])
    else:
        desc = _texto(descripcion, "la descripción", 500)
        if not desc:
            raise DatoNoValido("Escribe qué es la partida o elígela del banco de precios.")
        datos = {"partida_id": None,
                 "codigo": banco_precios.limpiar_codigo(codigo) if codigo not in (None, "") else None,
                 "descripcion": desc, "unidad": banco_precios.limpiar_unidad(unidad),
                 **banco_precios.precio_y_descompuesto(precio_cent, partes)}
        if capitulo_id is None:
            raise DatoNoValido("Elige el capítulo de la partida.")
    if _capitulo(conn, capitulo_id)["obra_id"] != obra_id:
        raise DatoNoValido("Ese capítulo es de otra obra.")
    momento = momento or datetime.now()
    columnas = ["obra_id", "capitulo_id", "cantidad_mil", "orden", "creado", *datos]
    valores = [obra_id, capitulo_id, cantidad_mil, _siguiente(conn, "obra_linea", "capitulo_id", capitulo_id),
               momento.isoformat(timespec="seconds"), *datos.values()]
    return conn.execute(f"INSERT INTO obra_linea ({', '.join(columnas)}) VALUES ({', '.join('?' * len(valores))})",  # noqa: S608
                        valores).lastrowid


def huella_linea(ln: sqlite3.Row | dict) -> str:
    """Lo que enseña el formulario de una partida. Las mediciones no: se añaden y se quitan de una en una."""
    return visto.huella([ln[k] for k in ("capitulo_id", "descripcion", "unidad", "cantidad_mil", "precio_cent",
                                         *PARTES)])


def cambiar_linea(conn: sqlite3.Connection, linea_id: int, datos: dict, huella_vista: str | None = None) -> None:
    """Cambia la descripción, la unidad, la cantidad (sin mediciones), el precio o su descompuesto, o el capítulo."""
    ln = _linea(conn, linea_id)
    _editable(conn, ln["obra_id"])
    visto.comprobar(huella_vista, huella_linea(ln), "esta partida")
    cambios: dict = {}
    if "descripcion" in datos:
        cambios["descripcion"] = _texto(datos["descripcion"], "la descripción", 500)
        if not cambios["descripcion"]:
            raise DatoNoValido("Escribe qué es la partida.")
    if "unidad" in datos:
        cambios["unidad"] = banco_precios.limpiar_unidad(datos["unidad"])
    if "cantidad_mil" in datos:
        cambios["cantidad_mil"] = _mil(datos["cantidad_mil"], "la cantidad", 1)
    if "precio_cent" in datos or set(PARTES) & set(datos):
        if set(PARTES) & set(datos):
            partes = {k: datos.get(k) for k in PARTES}
        else:  # solo el precio: si la línea tenía descompuesto, ya no suma y se pierde (se avisa en la pantalla)
            partes = dict.fromkeys(PARTES)
        cambios.update(banco_precios.precio_y_descompuesto(datos.get("precio_cent"), partes))
    if "capitulo_id" in datos:
        if _capitulo(conn, datos["capitulo_id"])["obra_id"] != ln["obra_id"]:
            raise DatoNoValido("Ese capítulo es de otra obra.")
        if datos["capitulo_id"] != ln["capitulo_id"]:
            cambios["capitulo_id"] = datos["capitulo_id"]
            cambios["orden"] = _siguiente(conn, "obra_linea", "capitulo_id", datos["capitulo_id"])
    if cambios:
        conn.execute(f"UPDATE obra_linea SET {', '.join(f'{k} = ?' for k in cambios)} WHERE id = ?",  # noqa: S608
                     (*cambios.values(), linea_id))


def quitar_linea(conn: sqlite3.Connection, linea_id: int) -> None:
    ln = _linea(conn, linea_id)
    _editable(conn, ln["obra_id"])
    conn.execute("DELETE FROM obra_medicion WHERE linea_id = ?", (linea_id,))
    conn.execute("DELETE FROM obra_linea WHERE id = ?", (linea_id,))


def anadir_medicion(conn: sqlite3.Connection, linea_id: int, comentario: str | None = None,
                    uds_mil: int | None = None, largo_mil: int | None = None, ancho_mil: int | None = None,
                    alto_mil: int | None = None) -> int:
    """Una línea de medición. El parcial es el producto de lo que se escriba; unas unidades negativas restan."""
    ln = _linea(conn, linea_id)
    _editable(conn, ln["obra_id"])
    if conn.execute("SELECT COUNT(*) FROM obra_medicion WHERE linea_id = ?", (linea_id,)).fetchone()[0] \
            >= MAX_MEDICIONES:
        raise DatoNoValido(f"Una partida tiene como mucho {MAX_MEDICIONES} líneas de medición.")
    comentario = _texto(comentario, "el comentario", 120)
    if uds_mil is not None and (isinstance(uds_mil, bool) or not isinstance(uds_mil, int)
                                or not -MAX_MIL <= uds_mil <= MAX_MIL or uds_mil == 0):
        raise DatoNoValido("Las unidades no son una cantidad válida (unas negativas restan; cero, no).")
    largo = _mil(largo_mil, "el largo", 1)
    ancho = _mil(ancho_mil, "el ancho", 1)
    alto = _mil(alto_mil, "el alto", 1)
    parcial(uds_mil, largo, ancho, alto)  # pide al menos un factor
    return conn.execute("INSERT INTO obra_medicion (linea_id, comentario, uds_mil, largo_mil, ancho_mil, alto_mil,"
                        " orden) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (linea_id, comentario, uds_mil, largo, ancho, alto,
                         _siguiente(conn, "obra_medicion", "linea_id", linea_id))).lastrowid


def quitar_medicion(conn: sqlite3.Connection, medicion_id: int) -> None:
    _editable(conn, obra_de_medicion(conn, medicion_id))
    conn.execute("DELETE FROM obra_medicion WHERE id = ?", (medicion_id,))


def _mediciones(conn: sqlite3.Connection, linea_id: int) -> list[dict]:
    salida = []
    for f in conn.execute("SELECT * FROM obra_medicion WHERE linea_id = ? ORDER BY orden, id", (linea_id,)):
        m = dict(f)
        m["parcial_mil"] = parcial(m["uds_mil"], m["largo_mil"], m["ancho_mil"], m["alto_mil"])
        salida.append(m)
    return salida


def _calcula_linea(ln: dict, mediciones: list[dict]) -> dict:
    ln["huella"] = huella_linea(ln)
    ln["mediciones"] = mediciones
    ln["cantidad_calculada_mil"] = sum(m["parcial_mil"] for m in mediciones) if mediciones else ln["cantidad_mil"]
    cant = ln["cantidad_calculada_mil"]
    ln["importe_cent"] = importe(cant, ln["precio_cent"]) if cant and cant > 0 else 0
    ln["con_descompuesto"] = ln["material_cent"] is not None
    if not mediciones and not ln["cantidad_mil"]:
        ln["falta"] = "Falta la cantidad o sus mediciones."
    elif cant is None or cant <= 0:
        ln["falta"] = "Las mediciones dan cero o menos."
    elif cant > MAX_MIL:
        ln["falta"] = "La cantidad es demasiado grande."
    else:
        ln["falta"] = None
    return ln


def borrador(conn: sqlite3.Connection, obra_id: int) -> dict:
    """Capítulos, líneas y mediciones del borrador, con sus importes y totales."""
    capitulos = []
    for c in conn.execute("SELECT * FROM obra_capitulo WHERE obra_id = ? ORDER BY orden, id", (obra_id,)):
        cap = dict(c)
        cap["lineas"] = [_calcula_linea(dict(f), _mediciones(conn, f["id"])) for f in conn.execute(
            "SELECT * FROM obra_linea WHERE capitulo_id = ? ORDER BY orden, id", (c["id"],))]
        cap["base_cent"] = sum(ln["importe_cent"] for ln in cap["lineas"])
        capitulos.append(cap)
    for n, cap in enumerate(capitulos, start=1):
        cap["numero"] = n
        for k, ln in enumerate(cap["lineas"], start=1):
            ln["numero"] = f"{n:02d}.{k:02d}"
    return {"capitulos": capitulos, "base_cent": sum(c["base_cent"] for c in capitulos),
            "huella": visto.huella([(c["nombre"], [(ln["id"], ln["huella"], ln["mediciones"]) for ln in c["lineas"]])
                                    for c in capitulos])}


# --- IVA propuesto -------------------------------------------------------------------------------------------------

def iva_propuesto(o: sqlite3.Row | dict, lineas: list[dict], hoy: date) -> dict:
    """Propuesta de tipo para el presupuesto según la Ley 37/1992, art. 91.Uno.2.10.º (requisitos a, b y c). El
    medio de pago del a) se comprueba al cobrar. Si falla o falta algo, 21 % (art. 90.Uno)."""
    req = []
    if o["tipo"] in obras.VIVIENDAS:
        req.append({"letra": "a", "estado": "cumple", "texto": f"Tipo de obra: {obras.TIPOS[o['tipo']].lower()}"
                    " (art. 91.Uno.2.10.º a). Que el cliente y el uso sean esos lo confirma la empresa."})
    else:
        extra = (" Si la empresa trabaja para un promotor o como subcontratista en una urbanización, construcción o"
                 " rehabilitación, puede ir con inversión del sujeto pasivo (art. 84.Uno.2.º f): la factura va sin"
                 " cuota. Se apunta en la obra, en Certificaciones, con lo que comunique el destinatario."
                 if o["tipo"] == "otra_constructora" else "")
        req.append({"letra": "a", "estado": "no_cumple", "texto": f"Tipo de obra: {obras.TIPOS[o['tipo']].lower()}."
                    f" El 10 % del art. 91.Uno.2.10.º es para viviendas.{extra}"})
    # b) Dos años hasta el inicio. Sin inicio todavía, se mira con hoy: si ya han pasado, con un inicio más tarde
    # también; si no, no se sabe aún.
    if o["tipo"] in obras.VIVIENDAS:
        b = obras.dos_anios(o["vivienda_terminada"], o["inicio"] or hoy.isoformat(), o["tipo"])
        if not o["inicio"] and b["estado"] == "cumple":
            b = {"estado": "cumple", "texto": "La vivienda terminó hace más de dos años: se cumple con cualquier"
                                              " inicio de la obra desde hoy (art. 91.Uno.2.10.º b)."}
        elif not o["inicio"] and b["estado"] == "no_cumple" and o["vivienda_terminada"]:
            b = {"estado": "falta", "texto": "Hoy no han pasado dos años desde que terminó la vivienda: depende de"
                                             " cuándo empiece la obra (art. 91.Uno.2.10.º b)."}
        req.append({"letra": "b", **b})
    # c) Materiales hasta el 40 % de la base, con el descompuesto de cada línea.
    base = sum(ln["importe_cent"] for ln in lineas)
    sin = [ln for ln in lineas if ln["material_cent"] is None]
    material = sum(importe(ln["cantidad_calculada_mil"], ln["material_cent"]) for ln in lineas
                   if ln["material_cent"] is not None and ln["cantidad_calculada_mil"]
                   and ln["cantidad_calculada_mil"] > 0)
    material_bp = _redondea(material * 10000, base) if base else None
    if not base:
        req.append({"letra": "c", "estado": "falta", "texto": "Sin partidas no se puede comprobar el 40 % de"
                                                             " materiales (art. 91.Uno.2.10.º c)."})
    elif sin:
        # R11 (F6 de la auditoría R10): además de lo que falta, lo que ya se sabe. El material conocido solo puede
        # crecer al poner el descompuesto que falta, así que si ya pasa del 40 % la obra no cumple el c) en ningún
        # caso. Si los sanitarios cuentan como «material aportado» y si el 40 % va sobre el precio es la pregunta
        # 19.d al asesor: el programa lo mide como hasta ahora, con el descompuesto del banco sobre la base.
        conocido = (f" Con lo que se sabe, los materiales ya son {_eur(material)}, el {_pct(material_bp)} de la base")
        if material * 100 > MATERIAL_MAX_PCT * base:
            conocido += f": ya pasan del {MATERIAL_MAX_PCT} %, así que con el descompuesto que falta tampoco se cumple."
        else:
            conocido += "."
        req.append({"letra": "c", "estado": "falta",
                    "texto": f"{len(sin)} {'partida no tiene' if len(sin) == 1 else 'partidas no tienen'} descompuesto"
                             " y sin él no se sabe cuánto es material (art. 91.Uno.2.10.º c)." + conocido,
                    "material_conocido_bp": material_bp,
                    "pasa_ya": material * 100 > MATERIAL_MAX_PCT * base})
    elif material * 100 <= MATERIAL_MAX_PCT * base:
        req.append({"letra": "c", "estado": "cumple", "texto": f"Materiales: {_eur(material)}, el {_pct(material_bp)}"
                    f" de la base; no pasan del {MATERIAL_MAX_PCT} % (art. 91.Uno.2.10.º c)."})
    else:
        req.append({"letra": "c", "estado": "no_cumple", "texto": f"Materiales: {_eur(material)}, el"
                    f" {_pct(material_bp)} de la base; pasan del {MATERIAL_MAX_PCT} % (art. 91.Uno.2.10.º c)."})
    req.append({"letra": "pago", "estado": "pendiente", "texto": "El 10 % pide además cobrar con tarjeta,"
                " transferencia, cheque nominativo o ingreso en cuenta (art. 91.Uno.2.10.º a, desde el 1/12/2026):"
                " se comprueba al cobrar."})
    cumple = o["tipo"] in obras.VIVIENDAS and all(r["estado"] == "cumple" for r in req if r["letra"] != "pago")
    return {"propuesto_bp": REDUCIDO if cumple else GENERAL, "requisitos": req, "material_cent": material,
            "material_bp": material_bp}


# --- Presentar -----------------------------------------------------------------------------------------------------

def _empresa(conn: sqlite3.Connection) -> dict:
    c = dict(conn.execute("SELECT nombre, nif, direccion FROM centro").fetchone())
    if not (c["nif"] or "").strip() or not (c["direccion"] or "").strip():
        raise DatoNoValido("Faltan el NIF y el domicilio de la empresa (Caja › Facturas, datos fiscales): van en el"
                           " presupuesto y después en cada factura (RD 1619/2012, art. 6.1.c y e).")
    return {"nombre": c["nombre"], "nif": c["nif"].strip(), "domicilio": c["direccion"].strip()}


def _numero(conn: sqlite3.Connection, anio: int) -> str:
    ultimo = conn.execute("SELECT MAX(CAST(substr(numero, 9) AS INTEGER)) FROM obra_presupuesto WHERE numero GLOB ?",
                          (f"PO-{anio}-*",)).fetchone()[0] or 0
    return f"PO-{anio}-{ultimo + 1:04d}"


def _lugar(o: sqlite3.Row | dict) -> str:
    resto = " ".join(x for x in (o["codigo_postal"], o["municipio"]) if x)
    return o["direccion"] + (f" · {resto}" if resto else "")


def _medicion_texto(m: dict) -> str:
    factores = [num(m[k]) for k in ("uds_mil", "largo_mil", "ancho_mil", "alto_mil") if m[k] is not None]
    nombres = [n for k, n in (("uds_mil", "uds"), ("largo_mil", "largo"), ("ancho_mil", "ancho"), ("alto_mil", "alto"))
               if m[k] is not None]
    quien = f"{m['comentario']}: " if m["comentario"] else ""
    return f"      {quien}{' × '.join(factores)} ({' × '.join(nombres)}) = {num(m['parcial_mil'])}"


def _desistimiento(conn: sqlite3.Connection, p: dict) -> str | None:
    """La información y el formulario del anexo I del RDLeg 1/2007, con el texto de Presupuestos (B1), o nada."""
    if p["contrato"] not in (*DESISTIMIENTO, "urgente"):
        return None
    from .presupuestos import texto_desistimiento  # usa este módulo: se importa aquí para no hacer un ciclo
    correo = conn.execute("SELECT remitente FROM correo_config").fetchone()
    telefono = conn.execute("SELECT telefono FROM centro").fetchone()["telefono"]
    return "\n".join(texto_desistimiento({
        "contrato": p["contrato"], "titulo": p["obra_nombre"], "numero": p["numero"],
        "emisor": {"nombre": p["empresa_nombre"], "direccion": p["empresa_domicilio"],
                   "telefono": (telefono or "").strip() or None, "correo": correo["remitente"] if correo else None}}))


def fin_desistimiento(p: sqlite3.Row | dict, celebrado: date) -> date | None:
    """Último día para desistir si el contrato se celebra ese día (arts. 102.1 y 104.a), o None si no hay plazo."""
    dias = DESISTIMIENTO.get(dict(p).get("contrato"))
    return celebrado + timedelta(days=dias) if dias else None


def esperar_hasta(conn: sqlite3.Connection, obra_id: int) -> str | None:
    """Hasta qué día conviene no empezar: el cliente puede desistir y al firmar no pidió que se empezara antes (art.
    99.3). Si se empieza sin esa petición y desiste, no paga lo hecho (art. 108.5.a.2.º)."""
    a = aceptado(conn, obra_id)
    fin = fin_desistimiento(a, date.fromisoformat(a["decidido_en"][:10])) if a else None
    return fin.isoformat() if fin and not a["empezar_antes"] else None


def componer_presupuesto(p: dict, capitulos: list[dict], presentado_por: str) -> str:
    """El presupuesto exacto que se entrega al cliente. Cambiar una coma cambia la huella."""
    texto = [
        f"{p['empresa_nombre']} · NIF {p['empresa_nif']} · {p['empresa_domicilio']}",
        f"PRESUPUESTO {p['numero']} · Obra {p['obra_numero']}",
        AVISO_BORRADOR,
        "",
        f"Cliente: {p['cliente_nombre']}" + (f" · NIF {p['cliente_nif']}" if p["cliente_nif"] else ""),
        f"Obra: {p['obra_nombre']} · {p['obra_lugar']}",
        "",
        "Precios por unidad sin IVA. Partidas por capítulos, con su medición:",
    ]
    for c in capitulos:
        texto += ["", f"{c['numero']:02d} {c['nombre'].upper()}"]
        for ln in c["lineas"]:
            codigo = f"{ln['codigo']} · " if ln["codigo"] else ""
            texto.append(f"{c['numero']:02d}.{ln['numero']:02d} {codigo}{ln['descripcion']}")
            texto += [_medicion_texto(m) for m in ln["mediciones"]]
            texto.append(f"      {num(ln['cantidad_mil'])} {ln['unidad']} × {_eur(ln['precio_cent'])} ="
                         f" {_eur(ln['importe_cent'])}")
        texto.append(f"Total del capítulo {c['numero']:02d}: {_eur(c['base_cent'])}")
    tipo = TIPOS_IVA[p["tipo_iva_bp"]]
    texto += ["", "Resumen:"]
    texto += [f"{c['numero']:02d} {c['nombre']}: {_eur(c['base_cent'])}" for c in capitulos]
    texto += [
        "",
        f"Base imponible (sin IVA): {_eur(p['base_cent'])}",
        f"IVA del {tipo}: {_eur(p['cuota_cent'])}",
        f"Total con IVA: {_eur(p['total_cent'])}",
    ]
    if p["iva_motivo"]:
        texto.append(f"Tipo de IVA elegido por la empresa: {p['iva_motivo']}")
    if p["tipo_iva_bp"] == REDUCIDO:
        texto.append("IVA del 10 % (Ley 37/1992, art. 91.Uno.2.10.º): exige pagar con tarjeta, transferencia, cheque"
                     " nominativo o ingreso en cuenta. Pagado de otra forma, no se cumple esa condición del tipo"
                     " reducido.")
    texto += [
        "El IVA de cada factura es el que corresponda según la ley el día que se emite.",
        "",
        f"Validez: {p['validez_dias']} {'día' if p['validez_dias'] == 1 else 'días'}, hasta el"
        f" {_dia(p['valido_hasta'])} incluido.",
        "Las mediciones son las previstas. Se factura lo que se ejecuta de cada partida, al precio de este"
        " presupuesto, en certificaciones con su factura.",
        "",
        f"Presentado el {_dia(p['presentado_en'])} por {presentado_por}, en nombre de {p['empresa_nombre']}.",
        "",
        "Aceptación del cliente (fecha y firma): ____________________",
    ]
    if p.get("desistimiento"):
        texto += ["", p["desistimiento"]]
    return "\n".join(texto)


def presentar(conn: sqlite3.Connection, obra_id: int, persona_id: int, tipo_iva_bp: int,
              validez_dias: int = VALIDEZ_DIAS, motivo_iva: str | None = None, momento: datetime | None = None,
              contrato: str | None = None, huella_vista: str | None = None) -> int:
    """Presenta el presupuesto con el borrador entero. Si había otro presentado, queda sustituido. Todo o nada.
    `contrato`: quién contrata y dónde firma (`CONTRATOS`); la pantalla lo pide siempre."""
    momento = momento or datetime.now()
    with transaccion(conn):
        return _presentar(conn, obra_id, persona_id, tipo_iva_bp, validez_dias, motivo_iva, momento, contrato,
                          huella_vista)


def _presentar(conn, obra_id, persona_id, tipo_iva_bp, validez_dias, motivo_iva, momento, contrato=None,
               huella_vista=None) -> int:
    o = _editable(conn, obra_id)
    if isinstance(validez_dias, bool) or not isinstance(validez_dias, int) or not 1 <= validez_dias <= MAX_VALIDEZ:
        raise DatoNoValido(f"La validez va de 1 a {MAX_VALIDEZ} días.")
    if tipo_iva_bp not in TIPOS_IVA:
        raise DatoNoValido("El IVA del presupuesto es del 10 % o del 21 % (Ley 37/1992, arts. 91.Uno.2.10.º y"
                           " 90.Uno).")
    if contrato is not None and contrato not in CONTRATOS:
        raise DatoNoValido("Di quién contrata y dónde firma: decide si puede desistir (RDLeg 1/2007, art. 102.1).")
    if contrato not in (None, "empresa") and o["tipo"] == "otra_constructora":
        raise DatoNoValido("Una obra para otra constructora la contrata una empresa.")
    b = borrador(conn, obra_id)
    visto.comprobar(huella_vista, b["huella"], "este presupuesto", "presentarlo")
    caps = [c for c in b["capitulos"] if c["lineas"]]
    lineas = [ln for c in caps for ln in c["lineas"]]
    if not lineas:
        raise DatoNoValido("El presupuesto no tiene ninguna partida: añádelas desde el banco de precios.")
    malas = [ln for ln in lineas if ln["falta"]]
    if malas:
        raise DatoNoValido(f"{malas[0]['numero']} {malas[0]['descripcion']}: {malas[0]['falta'][0].lower()}"
                           f"{malas[0]['falta'][1:]}")
    hoy = momento.date()
    propuesta = iva_propuesto(o, lineas, hoy)
    motivo = _texto(motivo_iva, "el motivo del tipo de IVA", 300, minimo=5)
    if tipo_iva_bp != propuesta["propuesto_bp"] and not motivo:
        raise DatoNoValido(f"La propuesta es el {TIPOS_IVA[propuesta['propuesto_bp']]}: si eliges el"
                           f" {TIPOS_IVA[tipo_iva_bp]}, escribe por qué (queda en el presupuesto).")
    if tipo_iva_bp == propuesta["propuesto_bp"]:
        motivo = None
    empresa = _empresa(conn)
    cl = conn.execute("SELECT nombre, apellidos, fiscal_nombre, fiscal_nif FROM cliente WHERE id = ?",
                      (o["cliente_id"],)).fetchone()
    cliente = cl["fiscal_nombre"] or " ".join(x for x in (cl["nombre"], cl["apellidos"]) if x)
    quien = conn.execute("SELECT nombre FROM persona WHERE id = ?", (persona_id,)).fetchone()
    if not quien:
        raise NoEncontrado(f"No existe la persona {persona_id}.")
    cuando = momento.isoformat(timespec="seconds")
    numero = _numero(conn, momento.year)
    anterior = _presentado(conn, obra_id)
    if anterior:
        conn.execute("UPDATE obra_presupuesto SET estado = 'sustituido', decidido_en = ?, decidido_por = ?,"
                     " nota_decision = ? WHERE id = ?",
                     (cuando, persona_id, f"Sustituido por {numero}", anterior["id"]))
    base = sum(c["base_cent"] for c in caps)
    iva = cuota(base, tipo_iva_bp)
    p = {"numero": numero, "obra_numero": o["numero"], "empresa_nombre": empresa["nombre"],
         "empresa_nif": empresa["nif"], "empresa_domicilio": empresa["domicilio"], "cliente_nombre": cliente,
         "cliente_nif": cl["fiscal_nif"] or None, "obra_nombre": o["nombre"], "obra_lugar": _lugar(o),
         "base_cent": base, "tipo_iva_bp": tipo_iva_bp, "cuota_cent": iva, "total_cent": base + iva,
         "iva_propuesto_bp": propuesta["propuesto_bp"], "iva_motivo": motivo, "validez_dias": validez_dias,
         "presentado_en": cuando, "valido_hasta": (hoy + timedelta(days=validez_dias)).isoformat()}
    if contrato is not None:  # sin decirlo, el presupuesto se guarda y sale como los de antes
        p["contrato"] = contrato
        p["desistimiento"] = _desistimiento(conn, p)
    # Lo que se guarda y lo que dice el documento sale de lo mismo, con la numeración de la copia.
    copia = [{"numero": n, "nombre": c["nombre"], "base_cent": c["base_cent"],
              "lineas": [{"numero": k, "partida_id": ln["partida_id"], "codigo": ln["codigo"],
                          "descripcion": ln["descripcion"], "unidad": ln["unidad"],
                          "cantidad_mil": ln["cantidad_calculada_mil"], "precio_cent": ln["precio_cent"],
                          "importe_cent": ln["importe_cent"], **{x: ln[x] for x in PARTES},
                          "mediciones": [{"numero": j, **{x: m[x] for x in ("comentario", "uds_mil", "largo_mil",
                                                                          "ancho_mil", "alto_mil", "parcial_mil")}}
                                         for j, m in enumerate(ln["mediciones"], start=1)]}
                         for k, ln in enumerate(c["lineas"], start=1)]}
             for n, c in enumerate(caps, start=1)]
    documento = componer_presupuesto(p, copia, quien["nombre"])
    pid = conn.execute(
        f"INSERT INTO obra_presupuesto (obra_id, {', '.join(p)}, documento, documento_sha256, persona_id)"  # noqa: S608
        f" VALUES ({', '.join('?' * (len(p) + 4))})",
        (obra_id, *p.values(), documento, huella(documento.encode("utf-8")), persona_id)).lastrowid
    for c in copia:
        cid = conn.execute("INSERT INTO obra_presupuesto_capitulo (presupuesto_id, numero, nombre, base_cent)"
                           " VALUES (?, ?, ?, ?)", (pid, c["numero"], c["nombre"], c["base_cent"])).lastrowid
        for ln in c["lineas"]:
            lid = conn.execute(
                "INSERT INTO obra_presupuesto_linea (capitulo_id, numero, partida_id, codigo, descripcion, unidad,"
                " cantidad_mil, precio_cent, importe_cent, mano_obra_cent, material_cent, maquinaria_cent,"
                " subcontrata_cent) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (cid, ln["numero"], ln["partida_id"], ln["codigo"], ln["descripcion"], ln["unidad"],
                 ln["cantidad_mil"], ln["precio_cent"], ln["importe_cent"], *(ln[x] for x in PARTES))).lastrowid
            conn.executemany(
                "INSERT INTO obra_presupuesto_medicion (linea_id, numero, comentario, uds_mil, largo_mil, ancho_mil,"
                " alto_mil, parcial_mil) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [(lid, m["numero"], m["comentario"], m["uds_mil"], m["largo_mil"], m["ancho_mil"], m["alto_mil"],
                  m["parcial_mil"]) for m in ln["mediciones"]])
    return pid


# --- Presupuesto presentado ----------------------------------------------------------------------------------------

def _presupuesto(conn: sqlite3.Connection, presupuesto_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM obra_presupuesto WHERE id = ?", (presupuesto_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el presupuesto {presupuesto_id}.")
    return f


def capitulos_de(conn: sqlite3.Connection, presupuesto_id: int) -> list[dict]:
    """Los capítulos guardados, con sus líneas y mediciones, como salieron en el documento."""
    caps = []
    for c in conn.execute("SELECT * FROM obra_presupuesto_capitulo WHERE presupuesto_id = ? ORDER BY numero",
                          (presupuesto_id,)):
        cap = dict(c)
        cap["lineas"] = []
        for f in conn.execute("SELECT * FROM obra_presupuesto_linea WHERE capitulo_id = ? ORDER BY numero",
                              (c["id"],)):
            ln = dict(f)
            ln["mediciones"] = [dict(m) for m in conn.execute(
                "SELECT * FROM obra_presupuesto_medicion WHERE linea_id = ? ORDER BY numero", (f["id"],))]
            cap["lineas"].append(ln)
        caps.append(cap)
    return caps


def caducado(p: sqlite3.Row | dict, dia: date) -> bool:
    return p["estado"] == "presentado" and dia.isoformat() > p["valido_hasta"]


def componer_aceptacion(p: dict, capitulos: list[dict], aceptados: set[int], firmante: str, autorizado: bool,
                        aceptado_en: str, base: int, total: int) -> str:
    """Lo que firma el cliente: la huella del presupuesto, qué capítulos acepta y cuáles no, y el importe aceptado."""
    quien = f"{firmante}, en nombre de {p['cliente_nombre']} (persona autorizada)" if autorizado else firmante
    si = [c for c in capitulos if c["numero"] in aceptados]
    no = [c for c in capitulos if c["numero"] not in aceptados]
    texto = [
        f"{p['empresa_nombre']} · NIF {p['empresa_nif']}",
        f"ACEPTACIÓN DEL PRESUPUESTO {p['numero']} · Obra {p['obra_numero']}",
        AVISO_BORRADOR,
        "",
        f"Obra: {p['obra_nombre']} · {p['obra_lugar']}",
        "",
        "Acepta:",
        *[f"- {c['numero']:02d} {c['nombre']}: {_eur(c['base_cent'])}" for c in si],
    ]
    if no:
        texto += ["", "No acepta (no se hace):", *[f"- {c['numero']:02d} {c['nombre']}: {_eur(c['base_cent'])}"
                                                    for c in no]]
    texto += [
        "",
        f"Importe aceptado: {_eur(base)} sin IVA; {_eur(total)} con el IVA del {TIPOS_IVA[p['tipo_iva_bp']]}"
        + (" (todo el presupuesto)." if not no else f", de los {_eur(p['total_cent'])} del presupuesto."),
        f"Huella SHA-256 del presupuesto aceptado: {p['documento_sha256']}",
        "",
        f"Acepta: {quien}, el {_dia(aceptado_en)} a las {aceptado_en[11:19]}.",
        "Con esta firma da su conformidad para empezar la obra de lo que acepta, a los precios del presupuesto.",
    ]
    fin = fin_desistimiento(p, date.fromisoformat(aceptado_en[:10]))
    if fin and p["empezar_antes"]:
        texto += ["", "Pide expresamente que la obra empiece antes de que acabe el plazo para desistir"
                  f" ({_dia(fin.isoformat())}). Sabe que, cuando esté completamente hecha, habrá perdido su derecho de"
                  " desistimiento, y que si desiste antes pagará la parte ya hecha (Real Decreto Legislativo 1/2007,"
                  " arts. 99.3, 103.a y 108)."]
    elif fin:
        texto += ["", "No pide que la obra empiece antes de que acabe el plazo para desistir"
                  f" ({_dia(fin.isoformat())}): se empieza después."]
    return "\n".join(texto)


def aceptar(conn: sqlite3.Connection, presupuesto_id: int, persona_id: int, firma_base64: str, firmante_nombre: str,
            autorizado: bool = False, capitulos: list[int] | None = None, momento: datetime | None = None,
            empezar_antes: bool | None = None) -> None:
    """El cliente (o quien firma en su nombre) acepta dentro de la validez, todo o por capítulos (`capitulos`: sus
    números, al menos uno). La obra pasa a «aceptada»."""
    momento = momento or datetime.now()
    with transaccion(conn):
        p = _presupuesto(conn, presupuesto_id)
        if p["estado"] != "presentado":
            raise DatoNoValido(f"El presupuesto {p['numero']} está {ESTADOS[p['estado']].lower()}.")
        if caducado(p, momento.date()):
            raise DatoNoValido(f"El presupuesto {p['numero']} valía hasta el {_dia(p['valido_hasta'])}: presenta otro.")
        o = _obra(conn, p["obra_id"])
        if o["estado"] != "presupuesto":
            raise DatoNoValido(f"La obra está {obras.ESTADOS[o['estado']].lower()}: no se puede aceptar ahora.")
        firmante = _texto(firmante_nombre, "el nombre de quien firma", 120, minimo=2)
        if not firmante:
            raise DatoNoValido("Escribe el nombre de quien firma la aceptación.")
        caps = capitulos_de(conn, presupuesto_id)
        numeros = {c["numero"] for c in caps}
        if capitulos is None:
            aceptados = set(numeros)
        else:
            if not isinstance(capitulos, list) or any(isinstance(x, bool) or not isinstance(x, int) for x in capitulos):
                raise DatoNoValido("Los capítulos aceptados van en una lista de números.")
            aceptados = set(capitulos)
            if not aceptados:
                raise DatoNoValido("Si no acepta ningún capítulo, apunta que no acepta el presupuesto.")
            if aceptados - numeros:
                raise DatoNoValido(f"Solo se aceptan capítulos del presupuesto {p['numero']}.")
        if dict(p).get("contrato") in DESISTIMIENTO:
            if not isinstance(empezar_antes, bool):
                raise DatoNoValido("Pregunta al cliente si quiere que la obra empiece antes de que acabe su plazo para"
                                   " desistir: si es que sí, tiene que pedirlo él y queda en lo que firma (RDLeg"
                                   " 1/2007, art. 99.3).")
        else:
            empezar_antes = None
        firma = leer_firma(firma_base64 or "")
        cuando = momento.isoformat(timespec="seconds")
        base = sum(c["base_cent"] for c in caps if c["numero"] in aceptados)
        total = base + cuota(base, p["tipo_iva_bp"])
        doc = componer_aceptacion({**dict(p), "empezar_antes": empezar_antes}, caps, aceptados, firmante,
                                  bool(autorizado), cuando, base, total)
        conn.executemany("UPDATE obra_presupuesto_capitulo SET aceptado = ? WHERE id = ?",
                         [(int(c["numero"] in aceptados), c["id"]) for c in caps])
        conn.execute(
            "UPDATE obra_presupuesto SET estado = 'aceptado', decidido_en = ?, decidido_por = ?, firmante_nombre = ?,"
            " firmante_autorizado = ?, aceptado_base_cent = ?, aceptado_total_cent = ?, aceptacion_documento = ?,"
            " aceptacion_sha256 = ?, firma_cliente_png = ?, firma_cliente_sha256 = ?"
            + (", empezar_antes = ?" if empezar_antes is not None else "") + " WHERE id = ?",
            (cuando, persona_id, firmante, int(bool(autorizado)), base, total, doc, huella(doc.encode("utf-8")), firma,
             huella(firma), *([] if empezar_antes is None else [int(empezar_antes)]), presupuesto_id))
        obras.cambiar_estado(conn, p["obra_id"], "aceptada", persona_id, nota=f"Presupuesto {p['numero']} aceptado",
                             hoy=momento.date(), momento=momento)


def rechazar(conn: sqlite3.Connection, presupuesto_id: int, persona_id: int, nota: str | None = None,
             momento: datetime | None = None) -> None:
    """El cliente no lo acepta. La obra sigue en presupuesto: se puede presentar otro o anularla."""
    with transaccion(conn):
        p = _presupuesto(conn, presupuesto_id)
        if p["estado"] != "presentado":
            raise DatoNoValido(f"El presupuesto {p['numero']} está {ESTADOS[p['estado']].lower()}.")
        conn.execute("UPDATE obra_presupuesto SET estado = 'rechazado', decidido_en = ?, decidido_por = ?,"
                     " nota_decision = ? WHERE id = ?",
                     ((momento or datetime.now()).isoformat(timespec="seconds"), persona_id,
                      _texto(nota, "la nota", 300), presupuesto_id))


def verificar(conn: sqlite3.Connection, presupuesto_id: int) -> bool:
    """Vuelve a componer el presupuesto con lo guardado y compara; si está aceptado, también la aceptación (que lleva
    la huella del presupuesto) y la huella de la firma. Comprueba además que las sumas cuadran."""
    p = dict(_presupuesto(conn, presupuesto_id))
    caps = capitulos_de(conn, presupuesto_id)
    for c in caps:
        if c["base_cent"] != sum(ln["importe_cent"] for ln in c["lineas"]):
            return False
        for ln in c["lineas"]:
            if ln["importe_cent"] != importe(ln["cantidad_mil"], ln["precio_cent"]):
                return False
            if ln["mediciones"] and ln["cantidad_mil"] != sum(m["parcial_mil"] for m in ln["mediciones"]):
                return False
            if any(m["parcial_mil"] != parcial(m["uds_mil"], m["largo_mil"], m["ancho_mil"], m["alto_mil"])
                   for m in ln["mediciones"]):
                return False
    if p["base_cent"] != sum(c["base_cent"] for c in caps) or p["cuota_cent"] != cuota(p["base_cent"],
                                                                                         p["tipo_iva_bp"]):
        return False
    # El nombre, como quedó escrito: si luego se le cambia en Equipo, el documento no ha cambiado (repaso del 22/12).
    quien = entre(p["documento"], f"\nPresentado el {_dia(p['presentado_en'])} por ",
                  f", en nombre de {p['empresa_nombre']}.\n")
    if componer_presupuesto(p, caps, quien) != p["documento"]:
        return False
    if huella(p["documento"].encode("utf-8")) != p["documento_sha256"]:
        return False
    if p["estado"] == "aceptado":
        aceptados = {c["numero"] for c in caps if c["aceptado"]}
        base = sum(c["base_cent"] for c in caps if c["numero"] in aceptados)
        if base != p["aceptado_base_cent"] or p["aceptado_total_cent"] != base + cuota(base, p["tipo_iva_bp"]):
            return False
        if componer_aceptacion(p, caps, aceptados, p["firmante_nombre"], bool(p["firmante_autorizado"]),
                               p["decidido_en"], base, p["aceptado_total_cent"]) != p["aceptacion_documento"]:
            return False
        if huella(p["aceptacion_documento"].encode("utf-8")) != p["aceptacion_sha256"]:
            return False
        if huella(p["firma_cliente_png"]) != p["firma_cliente_sha256"]:
            return False
    return True


# --- Vistas --------------------------------------------------------------------------------------------------------

_CAMPOS = ("id", "numero", "estado", "base_cent", "tipo_iva_bp", "cuota_cent", "total_cent", "iva_propuesto_bp",
           "iva_motivo", "validez_dias", "presentado_en", "valido_hasta", "decidido_en", "nota_decision",
           "firmante_nombre", "aceptado_base_cent", "aceptado_total_cent")


def ver(conn: sqlite3.Connection, obra_id: int, hoy: date | None = None) -> dict:
    """Para el dueño y la oficina: el borrador con sus importes, la propuesta de IVA y los presupuestos presentados."""
    hoy = hoy or date.today()
    o = _obra(conn, obra_id)
    b = borrador(conn, obra_id)
    lineas = [ln for c in b["capitulos"] for ln in c["lineas"]]
    presupuestos = []
    for f in conn.execute("SELECT * FROM obra_presupuesto WHERE obra_id = ? ORDER BY id DESC", (obra_id,)):
        x = {k: f[k] for k in _CAMPOS}
        x["caducado"] = caducado(f, hoy)
        x["estado_texto"] = "Caducado" if x["caducado"] else ESTADOS[f["estado"]]
        x["capitulos"] = [{"numero": c["numero"], "nombre": c["nombre"], "base_cent": c["base_cent"],
                           "aceptado": c["aceptado"]} for c in conn.execute(
            "SELECT * FROM obra_presupuesto_capitulo WHERE presupuesto_id = ? ORDER BY numero", (f["id"],))]
        presupuestos.append(x)
    a = aceptado(conn, obra_id)
    editable, motivo = True, None
    try:
        _editable(conn, obra_id)
    except DatoNoValido as e:
        editable, motivo = False, str(e)
    c = conn.execute("SELECT nif, direccion FROM centro").fetchone()
    faltan = [] if (c["nif"] or "").strip() and (c["direccion"] or "").strip() else [
        "El NIF y el domicilio de la empresa (Caja › Facturas, datos fiscales)."]
    return {"obra": {"id": o["id"], "numero": o["numero"], "nombre": o["nombre"], "estado": o["estado"],
                     "estado_texto": obras.ESTADOS[o["estado"]], "tipo": o["tipo"]},
            **b, "iva": iva_propuesto(o, lineas, hoy),
            "presupuestos": presupuestos, "aceptado_id": a["id"] if a else None, "editable": editable,
            "motivo_no_editable": motivo, "faltan": faltan, "validez_dias": VALIDEZ_DIAS,
            "contratos": ({"empresa": CONTRATOS["empresa"]} if o["tipo"] == "otra_constructora" else CONTRATOS),
            "esperar_hasta": esperar_hasta(conn, obra_id),
            "tipos_iva": {str(k): v for k, v in TIPOS_IVA.items()}}


def para_jefe(conn: sqlite3.Connection, obra_id: int) -> dict:
    """Para el jefe de obra: qué se hace (partidas y mediciones del presupuesto aceptado) sin ningún importe."""
    _obra(conn, obra_id)
    a = aceptado(conn, obra_id)
    if not a:
        return {"sin_importes": True, "numero": None, "capitulos": []}
    caps = []
    for c in capitulos_de(conn, a["id"]):
        if not c["aceptado"]:
            continue
        caps.append({"numero": c["numero"], "nombre": c["nombre"], "lineas": [
            {"numero": ln["numero"], "codigo": ln["codigo"], "descripcion": ln["descripcion"], "unidad": ln["unidad"],
             "cantidad_mil": ln["cantidad_mil"],
             "mediciones": [{k: m[k] for k in ("comentario", "uds_mil", "largo_mil", "ancho_mil", "alto_mil",
                                               "parcial_mil")} for m in ln["mediciones"]]}
            for ln in c["lineas"]]})
    return {"sin_importes": True, "numero": a["numero"], "capitulos": caps}


def _png(datos: bytes | None) -> str | None:
    return ("data:image/png;base64," + base64.b64encode(datos).decode()) if datos else None


def documento(conn: sqlite3.Connection, presupuesto_id: int, hoy: date | None = None) -> dict:
    """El presupuesto para imprimir: todo lo guardado, el texto exacto, la firma si la hay y la comprobación."""
    p = _presupuesto(conn, presupuesto_id)
    d = {k: p[k] for k in (*_CAMPOS, "empresa_nombre", "empresa_nif", "empresa_domicilio", "cliente_nombre",
                           "cliente_nif", "obra_numero", "obra_nombre", "obra_lugar", "documento",
                           "documento_sha256", "aceptacion_documento", "aceptacion_sha256", "firmante_autorizado")}
    d["obra_id"] = p["obra_id"]
    d["caducado"] = caducado(p, hoy or date.today())
    d["estado_texto"] = "Caducado" if d["caducado"] else ESTADOS[p["estado"]]
    d["capitulos"] = capitulos_de(conn, presupuesto_id)
    d["firma_cliente"] = _png(p["firma_cliente_png"])
    d["presentado_por"] = conn.execute("SELECT nombre FROM persona WHERE id = ?", (p["persona_id"],)).fetchone()[0]
    d["contrato"], d["contrato_texto"] = p["contrato"], CONTRATOS.get(p["contrato"])
    d["desistimiento"] = p["desistimiento"].split("\n") if p["desistimiento"] else []
    d["empezar_antes"] = None if p["empezar_antes"] is None else bool(p["empezar_antes"])
    celebrado = date.fromisoformat(p["decidido_en"][:10]) if p["estado"] == "aceptado" else hoy or date.today()
    fin = fin_desistimiento(p, celebrado)
    d["desistir_hasta"] = fin.isoformat() if fin else None
    d["integro"] = verificar(conn, presupuesto_id)
    return d
