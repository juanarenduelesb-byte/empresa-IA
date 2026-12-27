"""Taller (T4, TA6 y TA7): presupuesto previo escrito, renuncia al presupuesto y resguardo de depósito.

Hecho siguiendo el **Real Decreto 1457/1986, art. 14** (texto consolidado del BOE, BOE-A-1986-18896, última
modificación 20/06/2020, leído el 12/12/2026; copia literal del artículo en `servicios/oficios/taller/normativa.md`).
Cada regla cita su apartado aquí y en `tests/centros/test_taller_t4.py`. Borrador sin revisión legal.

- **Presupuesto** (art. 14.1 y 14.2). Se presenta con los trabajos propuestos de la orden (mano de obra y piezas).
  El documento lleva: NIF y domicilio del taller (a), nombre y domicilio del cliente (b), marca, modelo, matrícula
  y kilómetros (c), cada reparación o pieza con su precio y el total desglosado (d), fecha y firma del taller (e),
  fecha prevista de entrega a partir de la aceptación (f), validez (g) y espacio para la fecha y la firma de
  aceptación (h). La validez es de **doce días hábiles como mínimo** (14.1); el taller puede dar más.
- **Días hábiles.** El RD no dice qué es un día hábil. Se cuentan desde el día siguiente y se saltan sábados,
  domingos y los festivos del taller (Gestión › Horario); es la lectura que da más plazo al cliente. Para el abogado.
- **Aceptación** (14.2.h y 14.5): el cliente, o quien venga en su nombre (14.1, «quien actúe en su nombre»), firma
  con el dedo dentro de la validez. Solo entonces se puede trabajar (`puede_trabajar`). Si no lo acepta, se apunta
  el rechazo: el coche se devuelve como entró (14.4; lo dice la recepción firmada, T3).
- **Aceptación por partes** (T5, TA8; no lo pide el RD: es como lo hacen los programas de taller conocidos, Tekmetric).
  El cliente elige qué trabajos acepta; el documento de aceptación que firma dice qué acepta, qué no y el importe
  aceptado. Lo que no acepta queda rechazado por el cliente y se le ofrece en la siguiente visita de ese coche
  (`rechazados_antes` y `recuperar`). Solo se trabaja en lo aceptado (14.5).
- **Renuncia** (14.5): «haya renunciado de forma fehaciente a la elaboración del mismo». Se firma un documento con
  lo que encarga; con ella también se puede trabajar.
- **Resguardo de depósito** (14.7 y 14.7.1) cuando el coche se queda, para el presupuesto o para la reparación ya
  aceptada, con su contenido (a a f) y la firma del taller. El presupuesto aceptado, firmado por los dos, **hace las
  veces de resguardo** (14.7). Sin uno de los dos no se entrega el coche (`puede_entregar`; la pantalla de entrega
  es de T5, que además pide enseñar el resguardo o identificarse, 14.7.2 y 14.7.3).

No hecho y dicho: el coste del presupuesto (14.3 lo deja a normas de desarrollo que no se han leído), las averías
ocultas en 48 horas (14.6, TA9), el desistimiento (14.9), los gastos de estancia (art. 15.2), la factura (art. 15.1)
y la garantía (art. 16). No se ha leído la norma de ninguna comunidad autónoma.
"""

from __future__ import annotations

import base64
import sqlite3
from datetime import date, datetime, timedelta

from . import vehiculos, visto
from .consentimientos import AVISO_BORRADOR, entre, huella, leer_firma
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .facturacion import base_y_cuota

VALIDEZ_MINIMA = 12  # RD 1457/1986, art. 14.1: «validez mínima de doce días hábiles»
MAX_DIAS = 120
TIPOS = {"mano_obra": "Mano de obra", "pieza": "Pieza"}
FINALIDADES = {"presupuesto": "para hacer el presupuesto", "reparacion": "para la reparación"}
ESTADOS = {"presentado": "Presentado", "aceptado": "Aceptado", "rechazado": "Rechazado", "sustituido": "Sustituido"}


def _cuando(momento: datetime | None) -> datetime:
    return momento or datetime.now()


def _dia(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def _eur(cent: int) -> str:
    entero, resto = divmod(cent, 100)
    return f"{entero:,}".replace(",", ".") + f",{resto:02d} €"


def _texto(valor, nombre: str, maximo: int, minimo: int = 1) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    valor = " ".join((valor or "").split())
    if not valor:
        return None
    if len(valor) < minimo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} necesita al menos {minimo} caracteres.")
    if len(valor) > maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} tiene como mucho {maximo} caracteres.")
    return valor


def _entero(valor, nombre: str, minimo: int, maximo: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int) or not minimo <= valor <= maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va de {minimo} a {maximo}.")
    return valor


# --- Días hábiles ---------------------------------------------------------------------------------------------

def festivos(conn: sqlite3.Connection) -> set[str]:
    """Festivos del taller (los de Gestión › Horario sin persona)."""
    return {f[0] for f in conn.execute("SELECT fecha FROM festivo WHERE persona_id IS NULL")}


def habil(dia: date, cerrados: set[str]) -> bool:
    return dia.weekday() < 5 and dia.isoformat() not in cerrados


def sumar_habiles(conn: sqlite3.Connection, desde: date, n: int) -> date:
    """El n-ésimo día hábil después de `desde` (0 = el mismo día). Sin sábados, domingos ni festivos del taller:
    el RD 1457/1986 (art. 14.1) no define día hábil y se toma la lectura que da más plazo."""
    cerrados = festivos(conn)
    dia = desde
    while n > 0:
        dia += timedelta(days=1)
        if habil(dia, cerrados):
            n -= 1
    return dia


# --- Trabajos de la orden (mano de obra y piezas) -----------------------------------------------------------------

def _orden(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM orden WHERE id = ?", (orden_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la orden {orden_id}.")
    return f


def _abierta(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row:
    o = _orden(conn, orden_id)
    if o["estado"] in vehiculos.ORDEN_CERRADA:
        raise DatoNoValido(f"La orden {o['numero']} está {vehiculos.ESTADOS_ORDEN[o['estado']].lower()}.")
    return o


def _aceptado(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM orden_presupuesto WHERE orden_id = ? AND estado = 'aceptado'",
                        (orden_id,)).fetchone()


def _presentado(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM orden_presupuesto WHERE orden_id = ? AND estado = 'presentado'",
                        (orden_id,)).fetchone()


def _renuncia(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM orden_renuncia WHERE orden_id = ?", (orden_id,)).fetchone()


def anadir_trabajo(conn: sqlite3.Connection, orden_id: int, persona_id: int, tipo: str = "mano_obra",
                   servicio_id: int | None = None, producto_id: int | None = None, descripcion: str | None = None,
                   mano_obra_decimas: int | None = None, cantidad: int = 1, precio_unit_cent: int | None = None,
                   momento: datetime | None = None) -> int:
    """Un trabajo propuesto para el presupuesto: mano de obra (un servicio del taller o por horas al precio por
    hora) o una pieza (del almacén o escrita, con su cantidad y precio por unidad). Art. 14.2.d: «reparaciones a
    efectuar, elementos a reparar o sustituir … con indicación del precio total desglosado»."""
    _abierta(conn, orden_id)
    if _aceptado(conn, orden_id):
        raise DatoNoValido("El presupuesto ya está aceptado. Lo que aparezca ahora es una avería oculta: se avisa al "
                           "cliente con su importe y solo se hace si da su conformidad (RD 1457/1986, art. 14.6): "
                           "apúntala en «Averías ocultas» de la orden.")
    if tipo not in TIPOS:
        raise DatoNoValido("El trabajo es mano de obra o una pieza.")
    descripcion = _texto(descripcion, "la descripción", 300)
    if tipo == "mano_obra":
        if servicio_id is not None:
            s = conn.execute("SELECT nombre, precio_cent, mano_obra_decimas, activo FROM servicio WHERE id = ?",
                             (servicio_id,)).fetchone()
            if not s or not s["activo"]:
                raise NoEncontrado("Ese servicio no existe o está retirado.")
            descripcion = descripcion or s["nombre"]
            horas, precio = s["mano_obra_decimas"], s["precio_cent"]
        else:
            if not descripcion:
                raise DatoNoValido("Escribe qué se hace (por ejemplo, «Cambiar el termostato»).")
            horas = _entero(mano_obra_decimas, "las horas (en décimas)", 1, 400) \
                if mano_obra_decimas is not None else None
            if precio_unit_cent is None:
                hora = conn.execute("SELECT precio_hora_cent FROM centro").fetchone()[0]
                if horas is None or not hora:
                    raise DatoNoValido("Escribe las horas (con el precio por hora del taller) o el precio.")
                precio = round(horas * hora / 10)
            else:
                precio = _entero(precio_unit_cent, "el precio en céntimos", 0, 10**8)
        return conn.execute(
            "INSERT INTO orden_trabajo (orden_id, servicio_id, descripcion, mano_obra_decimas, precio_cent, estado,"
            " creado, tipo) VALUES (?, ?, ?, ?, ?, 'propuesto', ?, 'mano_obra')",
            (orden_id, servicio_id, descripcion, horas, precio,
             _cuando(momento).isoformat(timespec="seconds"))).lastrowid
    cantidad = _entero(cantidad, "la cantidad", 1, 999)
    if producto_id is not None:
        p = conn.execute("SELECT nombre, precio_cent, activo FROM producto WHERE id = ?", (producto_id,)).fetchone()
        if not p or not p["activo"]:
            raise NoEncontrado("Esa pieza no existe o está retirada del almacén.")
        descripcion = descripcion or p["nombre"]
        unidad = p["precio_cent"] if precio_unit_cent is None else _entero(precio_unit_cent, "el precio", 0, 10**8)
    else:
        if not descripcion:
            raise DatoNoValido("Escribe qué pieza es.")
        if precio_unit_cent is None:
            raise DatoNoValido("Escribe el precio por unidad de la pieza.")
        unidad = _entero(precio_unit_cent, "el precio en céntimos", 0, 10**8)
    return conn.execute(
        "INSERT INTO orden_trabajo (orden_id, descripcion, precio_cent, estado, creado, tipo, cantidad,"
        " precio_unit_cent, producto_id) VALUES (?, ?, ?, 'propuesto', ?, 'pieza', ?, ?, ?)",
        (orden_id, descripcion, unidad * cantidad, _cuando(momento).isoformat(timespec="seconds"), cantidad, unidad,
         producto_id)).lastrowid


def retirar_trabajo(conn: sqlite3.Connection, orden_id: int, trabajo_id: int) -> None:
    """Quita un trabajo propuesto (queda como rechazado). Un presupuesto ya presentado no cambia por esto."""
    _abierta(conn, orden_id)
    t = conn.execute("SELECT orden_id, estado FROM orden_trabajo WHERE id = ?", (trabajo_id,)).fetchone()
    if not t or t["orden_id"] != orden_id:
        raise NoEncontrado("Ese trabajo no es de esta orden.")
    if t["estado"] != "propuesto":
        raise DatoNoValido("Solo se quita un trabajo propuesto.")
    conn.execute("UPDATE orden_trabajo SET estado = 'rechazado', rechazo = 'taller' WHERE id = ?", (trabajo_id,))


# --- Lo rechazado en otra visita se ofrece en la siguiente (TA8) ---------------------------------------------------

def rechazados_antes(conn: sqlite3.Connection, orden_id: int) -> list[dict]:
    """Lo que el cliente no aceptó en otras órdenes de este coche y todavía no se le ha vuelto a ofrecer."""
    o = _orden(conn, orden_id)
    return [dict(f) for f in conn.execute(
        "SELECT t.id, t.tipo, t.descripcion, t.cantidad, t.mano_obra_decimas, t.precio_unit_cent, t.precio_cent,"
        " o.numero AS orden_numero, o.entrada AS orden_entrada FROM orden_trabajo t JOIN orden o ON o.id = t.orden_id"
        " WHERE o.vehiculo_id = ? AND o.id != ? AND t.estado = 'rechazado' AND t.rechazo = 'cliente'"
        " AND NOT EXISTS (SELECT 1 FROM orden_trabajo c WHERE c.viene_de_trabajo_id = t.id)"
        " ORDER BY o.entrada DESC, t.id", (o["vehiculo_id"], orden_id))]


def recuperar(conn: sqlite3.Connection, orden_id: int, trabajo_id: int, persona_id: int,
              momento: datetime | None = None) -> int:
    """Vuelve a proponer, en esta orden, un trabajo que el cliente rechazó en una visita anterior del mismo coche.
    Va con la descripción, las horas, la cantidad y el precio de entonces; si el precio ha cambiado, se quita y se
    apunta otro. Cada trabajo rechazado se ofrece una sola vez: quitar la copia es «ya no se le ofrece»."""
    _abierta(conn, orden_id)
    if _aceptado(conn, orden_id):
        raise DatoNoValido("El presupuesto de esta orden ya está aceptado: lo nuevo es una avería oculta "
                           "(RD 1457/1986, art. 14.6): apúntala en «Averías ocultas» de la orden.")
    t = next((x for x in rechazados_antes(conn, orden_id) if x["id"] == trabajo_id), None)
    if not t:
        raise NoEncontrado("Ese trabajo no está entre lo rechazado en otras visitas de este coche.")
    original = conn.execute("SELECT servicio_id, producto_id FROM orden_trabajo WHERE id = ?", (trabajo_id,)).fetchone()
    return conn.execute(
        "INSERT INTO orden_trabajo (orden_id, servicio_id, descripcion, mano_obra_decimas, precio_cent, estado, creado,"
        " tipo, cantidad, precio_unit_cent, producto_id, viene_de_trabajo_id) VALUES (?, ?, ?, ?, ?, 'propuesto', ?, ?,"
        " ?, ?, ?, ?)",
        (orden_id, original["servicio_id"], t["descripcion"], t["mano_obra_decimas"], t["precio_cent"],
         _cuando(momento).isoformat(timespec="seconds"), t["tipo"], t["cantidad"], t["precio_unit_cent"],
         original["producto_id"], trabajo_id)).lastrowid


# --- Datos que piden el presupuesto y el resguardo ----------------------------------------------------------------

def _taller(conn: sqlite3.Connection) -> dict:
    """Art. 14.2.a y 14.7.1.a: NIF y domicilio del taller."""
    c = dict(conn.execute("SELECT nombre, nif, direccion FROM centro").fetchone())
    if not (c["nif"] or "").strip() or not (c["direccion"] or "").strip():
        raise DatoNoValido("Faltan el NIF y el domicilio del taller (Caja › Facturas, datos fiscales): los pide el "
                           "RD 1457/1986, art. 14.2.a y 14.7.1.a.")
    return c


def _cliente(conn: sqlite3.Connection, cliente_id: int, domicilio: str | None) -> tuple[str, str]:
    """Art. 14.2.b y 14.7.1.b: nombre y domicilio del cliente."""
    c = conn.execute("SELECT nombre, apellidos, fiscal_direccion FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
    nombre = " ".join(x for x in (c["nombre"], c["apellidos"]) if x)
    domicilio = _texto(domicilio, "el domicilio del cliente", 300, minimo=5) or _texto(
        c["fiscal_direccion"], "el domicilio del cliente", 300, minimo=5)
    if not domicilio:
        raise DatoNoValido("Escribe el domicilio del cliente: lo pide el RD 1457/1986, art. 14.2.b y 14.7.1.b.")
    return nombre, domicilio


def _coche(conn: sqlite3.Connection, o: sqlite3.Row) -> dict:
    """Art. 14.2.c y 14.7.1.c: marca, modelo, matrícula y kilómetros."""
    v = dict(conn.execute("SELECT * FROM vehiculo WHERE id = ?", (o["vehiculo_id"],)).fetchone())
    if not v["matricula"]:
        raise DatoNoValido("El coche no tiene matrícula apuntada y el RD 1457/1986 (art. 14.2.c y 14.7.1.c) la pide: "
                           "apúntala en su ficha.")
    if o["km_entrada"] is None:
        raise DatoNoValido("Faltan los kilómetros de la entrada (RD 1457/1986, art. 14.2.c).")
    return {"marca": v["marca"], "modelo": v["modelo"], "matricula": v["matricula"], "km": o["km_entrada"]}


def _km(n: int) -> str:
    return f"{n:,}".replace(",", ".") + " km"


def _linea_texto(ln: dict) -> str:
    if ln["tipo"] == "pieza":
        return (f"- Pieza: {ln['descripcion']} · {ln['cantidad']} × {_eur(ln['precio_unit_cent'])} = "
                f"{_eur(ln['precio_cent'])}")
    horas = f" · {ln['mano_obra_decimas'] / 10:g} h".replace('.', ',') if ln["mano_obra_decimas"] else ""
    return f"- Mano de obra: {ln['descripcion']}{horas} · {_eur(ln['precio_cent'])}"


def _numero(conn: sqlite3.Connection, tabla: str, prefijo: str, anio: int) -> str:
    ultimo = conn.execute(f"SELECT MAX(CAST(substr(numero, 9) AS INTEGER)) FROM {tabla} WHERE numero GLOB ?",
                          (f"{prefijo}-{anio}-*",)).fetchone()[0] or 0
    return f"{prefijo}-{anio}-{ultimo + 1:04d}"


def _persona(conn: sqlite3.Connection, persona_id: int) -> str:
    f = conn.execute("SELECT nombre FROM persona WHERE id = ?", (persona_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la persona {persona_id}.")
    return f["nombre"]


def _cambia_estado(conn: sqlite3.Connection, orden_id: int, hasta: str, persona_id: int, cuando: str,
                   nota: str) -> None:
    desde = _orden(conn, orden_id)["estado"]
    if desde == hasta:
        return
    conn.execute("INSERT INTO orden_estado (orden_id, desde, hasta, persona_id, momento, nota) VALUES (?, ?, ?, ?, ?,"
                 " ?)", (orden_id, desde, hasta, persona_id, cuando, nota[:300]))
    conn.execute("UPDATE orden SET estado = ? WHERE id = ?", (hasta, orden_id))


# --- Presupuesto ---------------------------------------------------------------------------------------------------

def componer_presupuesto(p: dict, lineas: list[dict], firmante_taller: str) -> str:
    """El presupuesto exacto que firma el taller, con cada apartado del art. 14.2. Cambiar una coma cambia la huella."""
    base, cuota = base_y_cuota(p["total_cent"], p["tipo_iva_bp"])
    tipo = f"{p['tipo_iva_bp'] / 100:g}".replace(".", ",")
    n = p["entrega_dias_habiles"]
    entrega = ("el mismo día de la aceptación" if n == 0
               else f"{n} {'día hábil' if n == 1 else 'días hábiles'} a partir de la aceptación")
    texto = [
        f"{p['taller_nombre']} · NIF {p['taller_nif']} · {p['taller_domicilio']}",  # art. 14.2.a
        f"PRESUPUESTO {p['numero']} · Orden {p['orden_numero']}",
        AVISO_BORRADOR,
        "",
        f"Cliente: {p['cliente_nombre']} · Domicilio: {p['cliente_domicilio']}",  # art. 14.2.b
        f"Vehículo: {p['marca']} {p['modelo']} · Matrícula {p['matricula']} · {_km(p['km'])}",  # art. 14.2.c
        "",
        "Reparaciones y piezas:",  # art. 14.2.d
        *[_linea_texto(ln) for ln in lineas],
        "",
        f"Total a pagar: {_eur(p['total_cent'])} (IVA incluido; base {_eur(base)} y IVA del {tipo} % {_eur(cuota)}).",
        f"Fecha prevista de entrega del vehículo reparado: {entrega}.",  # art. 14.2.f
        f"Validez: {p['validez_dias_habiles']} días hábiles, hasta el {_dia(p['valido_hasta'])} incluido.",  # 14.2.g
        "Días hábiles: de lunes a viernes, sin los festivos del taller.",
        "",
        f"Fecha y firma del taller: {_dia(p['presentado_en'])} · {firmante_taller}.",  # art. 14.2.e
        "",
        "Aceptación del cliente (fecha y firma): ____________________",  # art. 14.2.h
        "",
        "RD 1457/1986, art. 14: no se empieza la reparación sin la conformidad firmada en este presupuesto (14.5). Si "
        "no lo acepta, el vehículo se devuelve como se entregó (14.4). Las averías ocultas que aparezcan se avisan en "
        "48 horas como mucho, con su importe, y solo se reparan con su conformidad expresa (14.6). Firmado por los "
        "dos, este presupuesto hace de resguardo de depósito (14.7).",
    ]
    return "\n".join(texto)


def huella_propuestos(conn: sqlite3.Connection, orden_id: int) -> str:
    """Los trabajos que va a llevar el presupuesto: quien lo firma por el taller firma los que ha visto."""
    return visto.huella([tuple(f) for f in conn.execute(
        "SELECT id, tipo, descripcion, cantidad, mano_obra_decimas, precio_unit_cent, precio_cent FROM orden_trabajo"
        " WHERE orden_id = ? AND estado = 'propuesto' ORDER BY id", (orden_id,))])


def presentar(conn: sqlite3.Connection, orden_id: int, persona_id: int, firma_taller_base64: str,
              entrega_dias_habiles: int, validez_dias_habiles: int = VALIDEZ_MINIMA,
              cliente_domicilio: str | None = None, momento: datetime | None = None,
              huella_vista: str | None = None) -> int:
    """Presenta el presupuesto con los trabajos propuestos de la orden y la firma del taller. Si ya había uno
    presentado, queda sustituido por este. Todo o nada."""
    momento = _cuando(momento)
    with transaccion(conn):
        return _presentar(conn, orden_id, persona_id, firma_taller_base64, entrega_dias_habiles,
                          validez_dias_habiles, cliente_domicilio, momento, huella_vista)


def _presentar(conn, orden_id, persona_id, firma_taller_base64, entrega_dias_habiles, validez_dias_habiles,
               cliente_domicilio, momento, huella_vista=None) -> int:
    o = _abierta(conn, orden_id)
    if _aceptado(conn, orden_id):
        raise DatoNoValido("Esta orden ya tiene el presupuesto aceptado.")
    if _renuncia(conn, orden_id):
        raise DatoNoValido("El cliente renunció al presupuesto en esta orden.")
    visto.comprobar(huella_vista, huella_propuestos(conn, orden_id), "los trabajos de este presupuesto",
                    "presentarlo")
    validez = _entero(validez_dias_habiles, "la validez (días hábiles)", 1, MAX_DIAS)
    if validez < VALIDEZ_MINIMA:  # art. 14.1
        raise DatoNoValido(f"El presupuesto vale como mínimo {VALIDEZ_MINIMA} días hábiles (RD 1457/1986, "
                           "art. 14.1).")
    entrega = _entero(entrega_dias_habiles, "la entrega prevista (días hábiles desde la aceptación)", 0, MAX_DIAS)
    taller = _taller(conn)
    nombre, domicilio = _cliente(conn, o["cliente_id"], cliente_domicilio)
    coche = _coche(conn, o)
    lineas = [dict(f) for f in conn.execute(
        "SELECT id AS trabajo_id, tipo, descripcion, cantidad, mano_obra_decimas, precio_unit_cent, precio_cent"
        " FROM orden_trabajo WHERE orden_id = ? AND estado = 'propuesto' ORDER BY id", (orden_id,))]
    if not lineas:
        raise DatoNoValido("El presupuesto no tiene ningún trabajo: añade la mano de obra o las piezas.")
    firma = leer_firma(firma_taller_base64 or "")  # art. 14.2.e: firma del prestador del servicio
    quien = _persona(conn, persona_id)
    cuando = momento.isoformat(timespec="seconds")
    anterior = _presentado(conn, orden_id)
    numero = _numero(conn, "orden_presupuesto", "PT", momento.year)
    if anterior:
        conn.execute("UPDATE orden_presupuesto SET estado = 'sustituido', decidido_en = ?, decidido_por = ?,"
                     " nota_decision = ? WHERE id = ?",
                     (cuando, persona_id, f"Sustituido por {numero}", anterior["id"]))
    p = {"numero": numero, "orden_numero": o["numero"], "taller_nombre": taller["nombre"],
         "taller_nif": taller["nif"].strip(), "taller_domicilio": taller["direccion"].strip(),
         "cliente_nombre": nombre, "cliente_domicilio": domicilio, **coche,
         "total_cent": sum(ln["precio_cent"] for ln in lineas),
         "tipo_iva_bp": conn.execute("SELECT tipo_iva_bp FROM facturacion_config").fetchone()[0],
         "entrega_dias_habiles": entrega, "validez_dias_habiles": validez, "presentado_en": cuando,
         "valido_hasta": sumar_habiles(conn, momento.date(), validez).isoformat()}
    documento = componer_presupuesto(p, lineas, quien)
    pid = conn.execute(
        "INSERT INTO orden_presupuesto (orden_id, numero, taller_nombre, taller_nif, taller_domicilio, cliente_nombre,"
        " cliente_domicilio, marca, modelo, matricula, km, total_cent, tipo_iva_bp, entrega_dias_habiles,"
        " validez_dias_habiles, presentado_en, valido_hasta, documento, documento_sha256, firma_taller_png,"
        " firma_taller_sha256, persona_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (orden_id, numero, p["taller_nombre"], p["taller_nif"], p["taller_domicilio"], nombre, domicilio,
         coche["marca"], coche["modelo"], coche["matricula"], coche["km"], p["total_cent"], p["tipo_iva_bp"], entrega,
         validez, cuando, p["valido_hasta"], documento, huella(documento.encode("utf-8")), firma, huella(firma),
         persona_id)).lastrowid
    conn.executemany(
        "INSERT INTO orden_presupuesto_linea (presupuesto_id, trabajo_id, tipo, descripcion, cantidad,"
        " mano_obra_decimas, precio_unit_cent, precio_cent, orden) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(pid, ln["trabajo_id"], ln["tipo"], ln["descripcion"], ln["cantidad"], ln["mano_obra_decimas"],
          ln["precio_unit_cent"], ln["precio_cent"], i) for i, ln in enumerate(lineas)])
    if o["estado"] == "recepcion":
        _cambia_estado(conn, orden_id, "esperando_aceptacion", persona_id, cuando, f"Presupuesto {numero}")
    return pid


def _presupuesto(conn: sqlite3.Connection, presupuesto_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM orden_presupuesto WHERE id = ?", (presupuesto_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el presupuesto {presupuesto_id}.")
    return f


def _lineas(conn: sqlite3.Connection, presupuesto_id: int) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT trabajo_id, tipo, descripcion, cantidad, mano_obra_decimas, precio_unit_cent, precio_cent"
        " FROM orden_presupuesto_linea WHERE presupuesto_id = ? ORDER BY orden, id", (presupuesto_id,))]


def caducado(p: sqlite3.Row | dict, dia: date) -> bool:
    return p["estado"] == "presentado" and dia.isoformat() > p["valido_hasta"]


def componer_aceptacion(p: dict, firmante: str, autorizado: bool, aceptado_en: str, entrega_prevista: str,
                        lineas: list[dict] | None = None, aceptados: set[int] | None = None) -> str:
    """Art. 14.2.h: fecha y firma de aceptación por el usuario. Lleva la huella del presupuesto que acepta y, línea a
    línea, qué acepta y qué no (aceptación por partes, TA8). Sin `aceptados`, lo acepta todo."""
    quien = (f"{firmante}, en nombre de {p['cliente_nombre']} (persona autorizada)" if autorizado
             else firmante)
    lineas = lineas or []
    si = [ln for ln in lineas if aceptados is None or ln["trabajo_id"] in aceptados]
    no = [ln for ln in lineas if aceptados is not None and ln["trabajo_id"] not in aceptados]
    importe = sum(ln["precio_cent"] for ln in si) if lineas else p["total_cent"]
    texto = [
        f"{p['taller_nombre']} · NIF {p['taller_nif']}",
        f"ACEPTACIÓN DEL PRESUPUESTO {p['numero']}",
        AVISO_BORRADOR,
        "",
        f"Vehículo: {p['marca']} {p['modelo']} · Matrícula {p['matricula']}",
    ]
    if si:
        texto += ["", "Acepta:", *[_linea_texto(ln) for ln in si]]
    if no:
        texto += ["", "No acepta (no se hace):", *[_linea_texto(ln) for ln in no]]
    texto += [
        "",
        f"Importe aceptado: {_eur(importe)} (IVA incluido)"
        + (", el del presupuesto." if not no else f" de los {_eur(p['total_cent'])} del presupuesto."),
        f"Huella SHA-256 del presupuesto aceptado: {p['documento_sha256']}",
        f"Fecha prevista de entrega del vehículo reparado: {_dia(entrega_prevista)}.",
        "",
        f"Acepta: {quien}, el {_dia(aceptado_en)} a las {aceptado_en[11:19]}.",
        "Con esta firma da su conformidad para empezar la reparación de lo que acepta (RD 1457/1986, art. 14.5).",
    ]
    return "\n".join(texto)


def aceptar(conn: sqlite3.Connection, presupuesto_id: int, persona_id: int, firma_base64: str,
            firmante_nombre: str, autorizado: bool = False, momento: datetime | None = None,
            trabajos: list[int] | None = None) -> None:
    """El cliente (o quien actúe en su nombre, art. 14.1 y 14.5) acepta y firma dentro de la validez. La orden pasa a
    «en el taller»: con la conformidad firmada ya se puede trabajar (art. 14.5).

    Aceptación por partes (TA8): `trabajos` son los que acepta (al menos uno; sin lista, todos). Los demás quedan
    rechazados por el cliente y se le ofrecen en la siguiente visita del coche. Si no acepta ninguno, es `rechazar`."""
    momento = _cuando(momento)
    with transaccion(conn):
        p = _presupuesto(conn, presupuesto_id)
        if p["estado"] != "presentado":
            raise DatoNoValido(f"El presupuesto {p['numero']} está {ESTADOS[p['estado']].lower()}.")
        if caducado(p, momento.date()):
            raise DatoNoValido(f"El presupuesto {p['numero']} valía hasta el {_dia(p['valido_hasta'])}: haz otro.")
        _abierta(conn, p["orden_id"])
        firmante = _texto(firmante_nombre, "el nombre de quien firma", 120, minimo=2)
        if not firmante:
            raise DatoNoValido("Escribe el nombre de quien firma la aceptación.")
        lineas = _lineas(conn, presupuesto_id)
        ids = [ln["trabajo_id"] for ln in lineas]
        if trabajos is None:
            aceptados = set(ids)
        else:
            if not isinstance(trabajos, list) or any(isinstance(t, bool) or not isinstance(t, int) for t in trabajos):
                raise DatoNoValido("Los trabajos aceptados van en una lista de números.")
            aceptados = set(trabajos)
            if not aceptados:
                raise DatoNoValido("Si no acepta ningún trabajo, apunta que no acepta el presupuesto.")
            if aceptados - set(ids):
                raise DatoNoValido(f"Solo se aceptan trabajos del presupuesto {p['numero']}.")
        estados = {f["id"]: f["estado"] for f in conn.execute(
            f"SELECT id, estado FROM orden_trabajo WHERE id IN ({','.join('?' * len(ids))})", ids)}
        quitados = [ln["descripcion"] for ln in lineas if ln["trabajo_id"] in aceptados
                    and estados[ln["trabajo_id"]] != "propuesto"]
        if quitados:
            raise DatoNoValido(f"«{quitados[0]}» se quitó después de presentar el presupuesto: no se puede aceptar. "
                               "Presenta otro presupuesto o deja ese trabajo sin aceptar.")
        firma = leer_firma(firma_base64 or "")
        cuando = momento.isoformat(timespec="seconds")
        entrega = sumar_habiles(conn, momento.date(), p["entrega_dias_habiles"]).isoformat()  # art. 14.2.f
        doc = componer_aceptacion(dict(p), firmante, bool(autorizado), cuando, entrega, lineas, aceptados)
        importe = sum(ln["precio_cent"] for ln in lineas if ln["trabajo_id"] in aceptados)
        conn.execute(
            "UPDATE orden_presupuesto SET estado = 'aceptado', decidido_en = ?, decidido_por = ?, firmante_nombre = ?,"
            " firmante_autorizado = ?, entrega_prevista = ?, aceptacion_documento = ?, aceptacion_sha256 = ?,"
            " firma_cliente_png = ?, firma_cliente_sha256 = ?, aceptado_cent = ? WHERE id = ?",
            (cuando, persona_id, firmante, int(bool(autorizado)), entrega, doc, huella(doc.encode("utf-8")), firma,
             huella(firma), importe, presupuesto_id))
        conn.executemany("UPDATE orden_trabajo SET estado = 'aceptado' WHERE id = ?",
                         [(i,) for i in ids if i in aceptados])
        conn.executemany("UPDATE orden_trabajo SET estado = 'rechazado', rechazo = 'cliente' WHERE id = ?",
                         [(i,) for i in ids if i not in aceptados and estados[i] == "propuesto"])
        conn.execute("UPDATE orden SET entrega_prevista = ? WHERE id = ?", (entrega, p["orden_id"]))
        _cambia_estado(conn, p["orden_id"], "en_taller", persona_id, cuando, f"Presupuesto {p['numero']} aceptado")


def rechazar(conn: sqlite3.Connection, presupuesto_id: int, persona_id: int, nota: str | None = None,
             momento: datetime | None = None) -> None:
    """El cliente no lo acepta. Sus trabajos quedan rechazados; el coche se devuelve como entró (art. 14.4)."""
    with transaccion(conn):
        p = _presupuesto(conn, presupuesto_id)
        if p["estado"] != "presentado":
            raise DatoNoValido(f"El presupuesto {p['numero']} está {ESTADOS[p['estado']].lower()}.")
        nota = _texto(nota, "la nota", 300)
        conn.execute("UPDATE orden_presupuesto SET estado = 'rechazado', decidido_en = ?, decidido_por = ?,"
                     " nota_decision = ? WHERE id = ?",
                     (_cuando(momento).isoformat(timespec="seconds"), persona_id, nota, presupuesto_id))
        ids = [ln["trabajo_id"] for ln in _lineas(conn, presupuesto_id)]
        conn.executemany("UPDATE orden_trabajo SET estado = 'rechazado', rechazo = 'cliente' WHERE id = ?"
                         " AND estado = 'propuesto'", [(i,) for i in ids])


def verificar_presupuesto(conn: sqlite3.Connection, presupuesto_id: int) -> bool:
    """Vuelve a componer el presupuesto con sus líneas y compara; recalcula las huellas de las firmas y, si está
    aceptado, la de la aceptación (que lleva la huella del presupuesto)."""
    p = dict(_presupuesto(conn, presupuesto_id))
    p["orden_numero"] = _orden(conn, p["orden_id"])["numero"]
    # El nombre, como quedó escrito: si luego se le cambia en Equipo, el documento no ha cambiado (repaso del 22/12).
    quien = entre(p["documento"], f"\nFecha y firma del taller: {_dia(p['presentado_en'])} · ", ".\n\nAceptación")
    if componer_presupuesto(p, _lineas(conn, presupuesto_id), quien) != p["documento"]:
        return False
    if huella(p["documento"].encode("utf-8")) != p["documento_sha256"]:
        return False
    if huella(p["firma_taller_png"]) != p["firma_taller_sha256"]:
        return False
    if p["estado"] == "aceptado":
        lineas = _lineas(conn, presupuesto_id)
        aceptados = {f[0] for f in conn.execute(
            "SELECT id FROM orden_trabajo WHERE estado = 'aceptado' AND id IN (SELECT trabajo_id FROM"
            " orden_presupuesto_linea WHERE presupuesto_id = ?)", (presupuesto_id,))}
        if componer_aceptacion(p, p["firmante_nombre"], bool(p["firmante_autorizado"]), p["decidido_en"],
                               p["entrega_prevista"], lineas, aceptados) != p["aceptacion_documento"]:
            return False
        if sum(ln["precio_cent"] for ln in lineas if ln["trabajo_id"] in aceptados) != p["aceptado_cent"]:
            return False
        if huella(p["aceptacion_documento"].encode("utf-8")) != p["aceptacion_sha256"]:
            return False
        if huella(p["firma_cliente_png"]) != p["firma_cliente_sha256"]:
            return False
        if f"presupuesto aceptado: {p['documento_sha256']}\n" not in p["aceptacion_documento"]:
            return False
    return True


# --- Renuncia ------------------------------------------------------------------------------------------------------

def componer_renuncia(taller: dict, o: dict, coche: dict, nombre: str, encargo: str, firmante: str,
                      autorizado: bool, firmado_en: str) -> str:
    quien = f"{firmante}, en nombre de {nombre} (persona autorizada)" if autorizado else firmante
    return "\n".join([
        f"{taller['nombre']} · NIF {taller['nif']} · {taller['direccion']}",
        f"RENUNCIA AL PRESUPUESTO PREVIO · Orden {o['numero']}",
        AVISO_BORRADOR,
        "",
        f"Cliente: {nombre}",
        f"Vehículo: {coche['marca']} {coche['modelo']} · Matrícula {coche['matricula']} · {_km(coche['km'])}",
        f"Encarga: {encargo}",
        "",
        "Renuncia expresamente a que el taller le haga un presupuesto escrito antes de la reparación, al que tiene "
        "derecho (RD 1457/1986, art. 14.1 y 14.5). Las averías ocultas que aparezcan se le avisarán con su importe y "
        "solo se repararán con su conformidad expresa (art. 14.6).",
        "",
        f"Firma: {quien}, el {_dia(firmado_en)} a las {firmado_en[11:19]}.",
    ])


def renunciar(conn: sqlite3.Connection, orden_id: int, persona_id: int, encargo: str, firmante_nombre: str,
              firma_base64: str, autorizado: bool = False, momento: datetime | None = None) -> None:
    """Art. 14.5: el cliente renuncia de forma fehaciente al presupuesto (documento firmado con lo que encarga).
    Con la renuncia se puede trabajar: la orden pasa a «en el taller»."""
    momento = _cuando(momento)
    with transaccion(conn):
        o = _abierta(conn, orden_id)
        if _renuncia(conn, orden_id):
            raise DatoNoValido("El cliente ya firmó la renuncia en esta orden.")
        if _aceptado(conn, orden_id) or _presentado(conn, orden_id):
            raise DatoNoValido("Hay un presupuesto presentado o aceptado en esta orden: decide primero ese.")
        encargo = _texto(encargo, "lo que encarga", 1000, minimo=5)
        if not encargo:
            raise DatoNoValido("Escribe lo que encarga el cliente (sale en la renuncia).")
        firmante = _texto(firmante_nombre, "el nombre de quien firma", 120, minimo=2)
        if not firmante:
            raise DatoNoValido("Escribe el nombre de quien firma la renuncia.")
        taller = _taller(conn)
        c = conn.execute("SELECT nombre, apellidos FROM cliente WHERE id = ?", (o["cliente_id"],)).fetchone()
        nombre = " ".join(x for x in (c["nombre"], c["apellidos"]) if x)
        coche = _coche(conn, o)
        firma = leer_firma(firma_base64 or "")
        cuando = momento.isoformat(timespec="seconds")
        doc = componer_renuncia(taller, dict(o), coche, nombre, encargo, firmante, bool(autorizado), cuando)
        conn.execute(
            "INSERT INTO orden_renuncia (orden_id, encargo, firmante_nombre, firmante_autorizado, documento,"
            " documento_sha256, firma_png, firma_sha256, firmado_en, persona_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (orden_id, encargo, firmante, int(bool(autorizado)), doc, huella(doc.encode("utf-8")), firma,
             huella(firma), cuando, persona_id))
        _cambia_estado(conn, orden_id, "en_taller", persona_id, cuando, "Renuncia al presupuesto firmada")


def verificar_renuncia(conn: sqlite3.Connection, orden_id: int) -> bool:
    r = _renuncia(conn, orden_id)
    return bool(r) and huella(r["documento"].encode("utf-8")) == r["documento_sha256"] \
        and huella(r["firma_png"]) == r["firma_sha256"]


# --- Resguardo de depósito -----------------------------------------------------------------------------------------

def _fecha_entrega(valor, desde: date) -> str:
    if not valor:
        raise DatoNoValido("Escribe la fecha prevista de entrega (RD 1457/1986, art. 14.7.1.e).")
    texto = str(valor)
    try:
        d = datetime.fromisoformat(texto if "T" in texto else f"{texto}T00:00")
    except ValueError:
        raise DatoNoValido("La fecha prevista de entrega no es válida.") from None
    if d.date() < desde:
        raise DatoNoValido("La fecha prevista de entrega no puede ser antes de hoy.")
    return d.isoformat(timespec="minutes") if "T" in texto else d.date().isoformat()


def componer_resguardo(taller: dict, o: dict, numero: str, nombre: str, domicilio: str, coche: dict,
                       finalidad: str, trabajos: list[dict], entrega: str, firmante: str, emitido_en: str,
                       encargo: str | None = None) -> str:
    """Art. 14.7.1: el contenido mínimo del resguardo de depósito, apartado por apartado."""
    cuando_entrega = _dia(entrega) + (f" a las {entrega[11:16]}" if len(entrega) > 10 else "")
    texto = [
        f"{taller['nombre']} · NIF {taller['nif']} · {taller['direccion']}",  # 14.7.1.a
        f"RESGUARDO DE DEPÓSITO {numero} · Orden {o['numero']}",
        AVISO_BORRADOR,
        "",
        f"Cliente: {nombre} · Domicilio: {domicilio}",  # 14.7.1.b
        f"Vehículo: {coche['marca']} {coche['modelo']} · Matrícula {coche['matricula']} · {_km(coche['km'])}",  # c
        f"El vehículo queda en el taller {FINALIDADES[finalidad]}.",  # 14.7.1.c
    ]
    if finalidad == "reparacion":  # 14.7.1.d
        # La descripción sucinta es lo que el cliente encargó al renunciar: sin líneas apuntadas, es lo único que hay.
        texto += ["", "Reparación y servicios:", *([f"Lo que encarga: {encargo}"] if encargo else []),
                  *[_linea_texto(t) for t in trabajos]]
        if trabajos:
            texto.append(f"Importe: {_eur(sum(t['precio_cent'] for t in trabajos))} (IVA incluido).")
        else:
            texto.append("- Importes todavía sin conocer.")
    texto += [
        "",
        ("Fecha prevista del presupuesto: " if finalidad == "presupuesto"
         else "Fecha prevista de entrega del vehículo reparado: ") + f"{cuando_entrega}.",  # 14.7.1.e
        f"Fecha y firma del taller: {_dia(emitido_en)} · {firmante}.",  # 14.7.1.f
        "",
        "Guarde este resguardo: se pide para recoger el presupuesto y para retirar el vehículo. Si lo pierde, tendrá "
        "que identificarse a satisfacción del taller (RD 1457/1986, art. 14.7.2 y 14.7.3).",
    ]
    return "\n".join(texto)


def emitir_resguardo(conn: sqlite3.Connection, orden_id: int, persona_id: int, finalidad: str, entrega_prevista,
                     firma_taller_base64: str, cliente_domicilio: str | None = None,
                     momento: datetime | None = None) -> int:
    """Art. 14.7: el resguardo que el taller entrega cuando el coche se queda, para el presupuesto o para una
    reparación ya aceptada. Si el presupuesto está aceptado, ese hace de resguardo y no hace falta otro."""
    momento = _cuando(momento)
    with transaccion(conn):
        o = _abierta(conn, orden_id)
        if finalidad not in FINALIDADES:
            raise DatoNoValido("El coche queda para hacer el presupuesto o para la reparación.")
        if _aceptado(conn, orden_id):
            raise DatoNoValido("El presupuesto aceptado, firmado por el taller y el cliente, ya hace de resguardo de "
                               "depósito (RD 1457/1986, art. 14.7).")
        if finalidad == "reparacion" and not _renuncia(conn, orden_id):
            raise DatoNoValido("Para la reparación hace falta antes la conformidad del cliente: presupuesto aceptado o "
                               "renuncia firmada (RD 1457/1986, art. 14.5 y 14.7).")
        taller = _taller(conn)
        nombre, domicilio = _cliente(conn, o["cliente_id"], cliente_domicilio)
        coche = _coche(conn, o)
        entrega = _fecha_entrega(entrega_prevista, momento.date())
        trabajos = [dict(f) for f in conn.execute(
            "SELECT tipo, descripcion, cantidad, mano_obra_decimas, precio_unit_cent, precio_cent FROM orden_trabajo"
            " WHERE orden_id = ? AND estado != 'rechazado' ORDER BY id", (orden_id,))] if finalidad == "reparacion" \
            else []
        firma = leer_firma(firma_taller_base64 or "")  # 14.7.1.f
        cuando = momento.isoformat(timespec="seconds")
        numero = _numero(conn, "orden_resguardo", "RD", momento.year)
        doc = componer_resguardo(taller, dict(o), numero, nombre, domicilio, coche, finalidad, trabajos, entrega,
                                 _persona(conn, persona_id), cuando,
                                 _renuncia(conn, orden_id)["encargo"] if finalidad == "reparacion" else None)
        return conn.execute(
            "INSERT INTO orden_resguardo (orden_id, numero, finalidad, entrega_prevista, documento, documento_sha256,"
            " firma_taller_png, firma_taller_sha256, emitido_en, persona_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (orden_id, numero, finalidad, entrega, doc, huella(doc.encode("utf-8")), firma, huella(firma), cuando,
             persona_id)).lastrowid


def verificar_resguardo(conn: sqlite3.Connection, resguardo_id: int) -> bool:
    r = conn.execute("SELECT * FROM orden_resguardo WHERE id = ?", (resguardo_id,)).fetchone()
    return bool(r) and huella(r["documento"].encode("utf-8")) == r["documento_sha256"] \
        and huella(r["firma_taller_png"]) == r["firma_taller_sha256"]


# --- Lo que piden el art. 14.5 y el 14.7 a la orden ----------------------------------------------------------------

def puede_trabajar(conn: sqlite3.Connection, orden_id: int) -> tuple[bool, str]:
    """Art. 14.5: solo se trabaja con el presupuesto firmado por el cliente o con su renuncia fehaciente."""
    p = _aceptado(conn, orden_id)
    if p:
        return True, f"Presupuesto {p['numero']} aceptado el {_dia(p['decidido_en'])}."
    if _renuncia(conn, orden_id):
        return True, "El cliente renunció al presupuesto por escrito."
    return False, ("Falta la conformidad del cliente: el presupuesto firmado o su renuncia por escrito "
                   "(RD 1457/1986, art. 14.5).")


def deposito(conn: sqlite3.Connection, orden_id: int) -> dict | None:
    """El documento que acredita el depósito (art. 14.7): el presupuesto aceptado o, si no, el último resguardo."""
    p = _aceptado(conn, orden_id)
    if p:
        return {"tipo": "presupuesto", "id": p["id"], "numero": p["numero"]}
    r = conn.execute("SELECT id, numero, finalidad FROM orden_resguardo WHERE orden_id = ? ORDER BY id DESC LIMIT 1",
                     (orden_id,)).fetchone()
    return {"tipo": "resguardo", "id": r["id"], "numero": r["numero"], "finalidad": r["finalidad"]} if r else None


def puede_entregar(conn: sqlite3.Connection, orden_id: int) -> tuple[bool, str]:
    """Art. 14.7: sin resguardo de depósito (o presupuesto firmado por los dos) no se entrega el coche. La pantalla de
    entrega (T5) pide además enseñarlo o identificarse si se ha perdido (art. 14.7.2 y 14.7.3)."""
    d = deposito(conn, orden_id)
    if d:
        return True, f"{'Presupuesto' if d['tipo'] == 'presupuesto' else 'Resguardo'} {d['numero']}."
    return False, "Falta el resguardo de depósito del coche (RD 1457/1986, art. 14.7)."


# --- Consultas para la tablet --------------------------------------------------------------------------------------

def ver(conn: sqlite3.Connection, orden_id: int, dia: date | None = None) -> dict:
    """Todo lo del presupuesto de una orden, sin las firmas (se piden con `documento`)."""
    dia = dia or date.today()
    o = dict(_orden(conn, orden_id))
    o["estado_texto"] = vehiculos.ESTADOS_ORDEN[o["estado"]]
    trabajos = [dict(f) for f in conn.execute(
        "SELECT t.id, t.tipo, t.descripcion, t.cantidad, t.mano_obra_decimas, t.precio_unit_cent, t.precio_cent,"
        " t.estado, t.rechazo, t.recepcion_punto_id, t.viene_de_trabajo_id, o.numero AS viene_de_orden"
        " FROM orden_trabajo t LEFT JOIN orden_trabajo v ON v.id = t.viene_de_trabajo_id"
        " LEFT JOIN orden o ON o.id = v.orden_id WHERE t.orden_id = ? ORDER BY t.id", (orden_id,))]
    presupuestos = []
    for f in conn.execute("SELECT * FROM orden_presupuesto WHERE orden_id = ? ORDER BY id DESC", (orden_id,)):
        p = {k: f[k] for k in ("id", "numero", "estado", "total_cent", "presentado_en", "valido_hasta",
                               "validez_dias_habiles", "entrega_dias_habiles", "decidido_en", "nota_decision",
                               "firmante_nombre", "entrega_prevista", "cliente_domicilio", "aceptado_cent")}
        p["estado_texto"] = "Caducado" if caducado(f, dia) else ESTADOS[f["estado"]]
        p["caducado"] = caducado(f, dia)
        p["lineas"] = _lineas(conn, f["id"])
        presupuestos.append(p)
    r = _renuncia(conn, orden_id)
    resguardos = [dict(f) for f in conn.execute(
        "SELECT id, numero, finalidad, entrega_prevista, emitido_en FROM orden_resguardo WHERE orden_id = ?"
        " ORDER BY id DESC", (orden_id,))]
    c = conn.execute("SELECT nif, direccion FROM centro").fetchone()
    cl = conn.execute("SELECT fiscal_direccion FROM cliente WHERE id = ?", (o["cliente_id"],)).fetchone()
    v = conn.execute("SELECT matricula FROM vehiculo WHERE id = ?", (o["vehiculo_id"],)).fetchone()
    faltan = []
    if not (c["nif"] or "").strip() or not (c["direccion"] or "").strip():
        faltan.append("El NIF y el domicilio del taller (Caja › Facturas, datos fiscales; art. 14.2.a).")
    if not v["matricula"]:
        faltan.append("La matrícula del coche (su ficha; art. 14.2.c).")
    trabajar, motivo_trabajar = puede_trabajar(conn, orden_id)
    entregar, motivo_entregar = puede_entregar(conn, orden_id)
    ultimo_dom = next((p["cliente_domicilio"] for p in presupuestos), None)
    return {
        "orden": o, "trabajos": trabajos, "presupuestos": presupuestos,
        "huella": huella_propuestos(conn, orden_id),
        "renuncia": {k: r[k] for k in ("encargo", "firmante_nombre", "firmante_autorizado", "firmado_en")}
        if r else None,
        "resguardos": resguardos, "deposito": deposito(conn, orden_id),
        "puede_trabajar": trabajar, "motivo_trabajar": motivo_trabajar,
        "puede_entregar": entregar, "motivo_entregar": motivo_entregar,
        "faltan": faltan, "domicilio_sugerido": ultimo_dom or (cl["fiscal_direccion"] if cl else None),
        "validez_minima": VALIDEZ_MINIMA, "tipos": TIPOS, "finalidades": FINALIDADES,
        "total_propuesto_cent": sum(t["precio_cent"] for t in trabajos if t["estado"] == "propuesto"),
        "total_aceptado_cent": sum(t["precio_cent"] for t in trabajos if t["estado"] == "aceptado"),
        "rechazados_antes": rechazados_antes(conn, orden_id),
        "precio_hora_cent": conn.execute("SELECT precio_hora_cent FROM centro").fetchone()[0],
    }


def _png(datos: bytes | None) -> str | None:
    return ("data:image/png;base64," + base64.b64encode(datos).decode()) if datos else None


def documento(conn: sqlite3.Connection, orden_id: int, tipo: str, doc_id: int | None = None) -> dict:
    """El documento firmado («presupuesto», «renuncia» o «resguardo») con sus firmas y la comprobación de huellas."""
    numero = _orden(conn, orden_id)["numero"]
    if tipo == "presupuesto":
        p = _presupuesto(conn, doc_id or 0)
        if p["orden_id"] != orden_id:
            raise NoEncontrado("Ese presupuesto no es de esta orden.")
        return {"tipo": tipo, "numero": p["numero"], "orden": numero, "documento": p["documento"],
                "documento_sha256": p["documento_sha256"], "firma_taller": _png(p["firma_taller_png"]),
                "presentado_en": p["presentado_en"], "estado": p["estado"],
                "aceptacion": p["aceptacion_documento"], "aceptacion_sha256": p["aceptacion_sha256"],
                "firma_cliente": _png(p["firma_cliente_png"]), "aceptado_en": p["decidido_en"]
                if p["estado"] == "aceptado" else None, "aceptado_cent": p["aceptado_cent"],
                "integro": verificar_presupuesto(conn, p["id"])}
    if tipo == "renuncia":
        r = _renuncia(conn, orden_id)
        if not r:
            raise NoEncontrado("Esta orden no tiene renuncia.")
        return {"tipo": tipo, "numero": numero, "orden": numero, "documento": r["documento"],
                "documento_sha256": r["documento_sha256"], "firma_cliente": _png(r["firma_png"]),
                "firmado_en": r["firmado_en"], "integro": verificar_renuncia(conn, orden_id)}
    if tipo == "resguardo":
        r = conn.execute("SELECT * FROM orden_resguardo WHERE id = ?", (doc_id or 0,)).fetchone()
        if not r or r["orden_id"] != orden_id:
            raise NoEncontrado("Ese resguardo no es de esta orden.")
        return {"tipo": tipo, "numero": r["numero"], "orden": numero, "documento": r["documento"],
                "documento_sha256": r["documento_sha256"], "firma_taller": _png(r["firma_taller_png"]),
                "emitido_en": r["emitido_en"], "integro": verificar_resguardo(conn, r["id"])}
    raise DatoNoValido("El documento es un presupuesto, una renuncia o un resguardo.")
