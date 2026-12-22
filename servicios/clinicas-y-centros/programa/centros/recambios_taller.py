"""Taller (T8, TA14): recambios. Proveedores, pedir la pieza desde la orden, «esperando piezas», entrada con la
factura y el precio, y el margen de cada pieza.

**Qué se pide.** Cada pieza de una orden (un trabajo de tipo `pieza`, con su cantidad y su precio de venta) se pide
a un proveedor, con su referencia y el día que se espera. Una pieza tiene como mucho un pedido vivo; si el proveedor
no la tiene, se anula el pedido (con el motivo) y se pide a otro. Lo pedido no cambia (la base, migración 0039).

**Cuándo se pide.** Con la orden en el taller o esperando piezas y la pieza aceptada por el cliente, o con la
renuncia al presupuesto firmada. Es la misma regla que para empezar a trabajar, el RD 1457/1986, art. 14.5:
«Únicamente podrá procederse a la prestación del servicio una vez el usuario, o persona autorizada, haya concedido su
conformidad mediante la firma del presupuesto o haya renunciado de forma fehaciente a la elaboración del mismo»
(texto en `servicios/oficios/taller/normativa.md`; la comprobación es `presupuesto_taller.puede_trabajar`). Así el
taller no carga con piezas que el cliente no ha aceptado. Pedir antes de la aceptación no está: es una decisión del
taller, no del RD, y se puede abrir más adelante.

**Esperando piezas.** Al pedir se puede marcar que el coche espera la pieza: la orden pasa de «en el taller» a
«esperando piezas» con la nota de qué se ha pedido y a quién (y se paran los relojes de esa orden, T7). Cuando llega
la última pieza que faltaba de esa orden, vuelve sola a «en el taller» con la nota de lo que ha llegado. Es como el
estado «Waiting on Parts» de Tekmetric.

**Entrada.** Al llegar se apunta el número y la fecha de la factura del proveedor y el coste por unidad **sin IVA**
(la base de la factura). Con eso, cada pieza de la orden dice de dónde salió (proveedor, su NIF si se apuntó, la
referencia y la factura) y a qué precio. Es lo que pide el RD 1457/1986, **art. 9.6** (leído del BOE el 13/12/2026,
T10; copia literal en `servicios/oficios/taller/normativa.md`): «Todos los talleres están obligados a tener a
disposición del público justificación documental que acredite el origen y precio de los repuestos utilizados en las
reparaciones.» `justificacion` lo da por orden: cada pieza usada con su proveedor y la factura que la justifica, y
las que no tienen justificación apuntada aquí (las del almacén, con `producto_id` y sin pedido, salen del stock y su
factura no se liga a la pieza; las que no se han pedido). La factura y el coste los sigue viendo solo el jefe de
taller (como en T8): él es quien la enseña a quien la pida. Que la justificación sea la factura del proveedor, y si
se enseña también su precio de compra o basta con tenerla, lo dirá el abogado. La entrada de una pieza pedida para
un coche no pasa por el stock: va a ese coche. Las del almacén bajan del stock cuando la orden pasa a «listo», una vez
(`sacar_del_almacen`, repaso del 22/12/2026: hasta entonces no bajaban).

**Margen** de cada pieza recibida: venta sin IVA (el precio por unidad del presupuesto, que lleva el IVA incluido,
desglosado con el tipo del presupuesto aceptado) menos el coste sin IVA de la factura, por la cantidad. Los costes y
los márgenes solo los ve el jefe de taller (quien administra el centro); el mecánico ve si la pieza está pedida y
cuándo llega.

Borrador sin revisión legal ni fiscal.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime

from . import presupuesto_taller as pt
from . import vehiculos
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .facturacion import base_y_cuota

ESTADOS_PARA_PEDIR = ("en_taller", "esperando_piezas")
ESTADOS_PEDIDO = {"pedido": "Pedida", "recibido": "Recibida", "anulado": "Anulado"}
MAX_DIAS_INFORME = 92


def _cuando(momento: datetime | None) -> str:
    return (momento or datetime.now()).replace(microsecond=0).isoformat(timespec="seconds")


def _dia(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def _texto(valor, nombre: str, maximo: int, minimo: int = 1) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    valor = " ".join((valor or "").split())
    if not valor:
        return None
    if not minimo <= len(valor) <= maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va de {minimo} a {maximo} caracteres.")
    return valor


def _fecha(valor, nombre: str) -> str | None:
    if valor in (None, ""):
        return None
    try:
        return date.fromisoformat(str(valor)).isoformat()
    except ValueError:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va como AAAA-MM-DD.") from None


# --- Proveedores ----------------------------------------------------------------------------------------------------

def crear_proveedor(conn: sqlite3.Connection, nombre: str, persona_id: int, nif: str | None = None,
                    telefono: str | None = None, email: str | None = None, nota: str | None = None,
                    momento: datetime | None = None) -> int:
    nombre = _texto(nombre, "el nombre del proveedor", 120, minimo=2)
    if not nombre:
        raise DatoNoValido("Escribe el nombre del proveedor.")
    email = _texto(email, "el correo", 200, minimo=3)
    if email and "@" not in email:
        raise DatoNoValido("El correo del proveedor no parece un correo.")
    with transaccion(conn):
        if conn.execute("SELECT 1 FROM proveedor WHERE lower(nombre) = lower(?)", (nombre,)).fetchone():
            raise DatoNoValido(f"Ya hay un proveedor «{nombre}».")
        return conn.execute(
            "INSERT INTO proveedor (nombre, nif, telefono, email, nota, persona_id, creado)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (nombre, _texto(nif, "el NIF", 20), _texto(telefono, "el teléfono", 30), email,
             _texto(nota, "la nota", 300), persona_id, _cuando(momento))).lastrowid


def cambiar_proveedor(conn: sqlite3.Connection, proveedor_id: int, activo: bool) -> None:
    with transaccion(conn):
        _proveedor(conn, proveedor_id)
        conn.execute("UPDATE proveedor SET activo = ? WHERE id = ?", (1 if activo else 0, proveedor_id))


def _proveedor(conn: sqlite3.Connection, proveedor_id: int) -> sqlite3.Row:
    p = conn.execute("SELECT * FROM proveedor WHERE id = ?", (proveedor_id,)).fetchone()
    if not p:
        raise NoEncontrado(f"No existe el proveedor {proveedor_id}.")
    return p


def proveedores(conn: sqlite3.Connection, solo_activos: bool = False) -> list[dict]:
    filas = conn.execute(
        "SELECT p.id, p.nombre, p.nif, p.telefono, p.email, p.nota, p.activo,"
        " (SELECT COUNT(*) FROM pedido_pieza x WHERE x.proveedor_id = p.id AND x.estado = 'pedido') AS pendientes"
        f" FROM proveedor p {'WHERE p.activo = 1' if solo_activos else ''} ORDER BY p.activo DESC, p.nombre")
    return [dict(f) for f in filas]


# --- Pedir, recibir y anular -----------------------------------------------------------------------------------------

def _pieza(conn: sqlite3.Connection, trabajo_id: int) -> sqlite3.Row:
    t = conn.execute(
        "SELECT t.*, o.numero, o.estado AS estado_orden FROM orden_trabajo t JOIN orden o ON o.id = t.orden_id"
        " WHERE t.id = ?", (trabajo_id,)).fetchone()
    if not t:
        raise NoEncontrado(f"No existe el trabajo {trabajo_id}.")
    return t


def _pedido(conn: sqlite3.Connection, pedido_id: int) -> sqlite3.Row:
    p = conn.execute("SELECT * FROM pedido_pieza WHERE id = ?", (pedido_id,)).fetchone()
    if not p:
        raise NoEncontrado(f"No existe el pedido {pedido_id}.")
    return p


def vivo(conn: sqlite3.Connection, trabajo_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM pedido_pieza WHERE trabajo_id = ? AND estado != 'anulado'",
                        (trabajo_id,)).fetchone()


def puede_pedir(conn: sqlite3.Connection, trabajo_id: int) -> tuple[bool, str]:
    t = _pieza(conn, trabajo_id)
    if t["tipo"] != "pieza":
        raise DatoNoValido("Se piden las piezas, no la mano de obra.")
    if t["estado"] == "rechazado":
        return False, "El cliente no ha aceptado esta pieza: no se pide."
    if vivo(conn, trabajo_id):
        return False, "Esta pieza ya está pedida."
    if t["estado_orden"] not in ESTADOS_PARA_PEDIR:
        return False, (f"La orden {t['numero']} está «{vehiculos.ESTADOS_ORDEN[t['estado_orden']].lower()}»: se pide "
                       "con el coche en el taller o esperando piezas.")
    ok, porque = pt.puede_trabajar(conn, t["orden_id"])
    if not ok:  # art. 14.5
        return False, porque
    if pt._aceptado(conn, t["orden_id"]) and t["estado"] != "aceptado":
        return False, "El cliente no ha aceptado esta pieza: no se pide (RD 1457/1986, art. 14.5)."
    return True, porque


def pedir(conn: sqlite3.Connection, trabajo_id: int, proveedor_id: int, persona_id: int,
          referencia: str | None = None, llegada_prevista=None, esperar: bool = False,
          momento: datetime | None = None) -> int:
    """Pide la pieza `trabajo_id` al proveedor. Con `esperar`, la orden pasa a «esperando piezas»."""
    cuando = _cuando(momento)
    with transaccion(conn):
        ok, porque = puede_pedir(conn, trabajo_id)
        if not ok:
            raise DatoNoValido(porque)
        p = _proveedor(conn, proveedor_id)
        if not p["activo"]:
            raise DatoNoValido(f"El proveedor «{p['nombre']}» está de baja.")
        llegada = _fecha(llegada_prevista, "el día que llega")
        if llegada and llegada < cuando[:10]:
            raise DatoNoValido("El día que llega no puede ser anterior a hoy.")
        t = _pieza(conn, trabajo_id)
        pid = conn.execute(
            "INSERT INTO pedido_pieza (orden_id, trabajo_id, proveedor_id, referencia, cantidad, llegada_prevista,"
            " pedido_por, pedido_en) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (t["orden_id"], trabajo_id, proveedor_id, _texto(referencia, "la referencia", 60), t["cantidad"], llegada,
             persona_id, cuando)).lastrowid
        if esperar and t["estado_orden"] == "en_taller":
            from . import orden_taller
            nota = f"Pedido a {p['nombre']}: {t['descripcion']}" + (f", llega el {_dia(llegada)}" if llegada else "")
            orden_taller.cambiar_estado(conn, t["orden_id"], "esperando_piezas", persona_id, nota[:300],
                                        momento=datetime.fromisoformat(cuando))
    return pid


def recibir(conn: sqlite3.Connection, pedido_id: int, persona_id: int, factura_numero: str, factura_fecha,
            coste_unit_cent: int, momento: datetime | None = None) -> dict:
    """Entrada de la pieza con la factura del proveedor y el coste por unidad sin IVA. Si era la última que faltaba
    de una orden que espera piezas, la orden vuelve al taller. Devuelve el margen de la pieza."""
    cuando = _cuando(momento)
    with transaccion(conn):
        pe = _pedido(conn, pedido_id)
        if pe["estado"] != "pedido":
            raise DatoNoValido(f"Este pedido ya está {ESTADOS_PEDIDO[pe['estado']].lower()}.")
        numero = _texto(factura_numero, "el número de factura", 60)
        if not numero:
            raise DatoNoValido("Escribe el número de la factura (o del albarán) del proveedor.")
        fecha_f = _fecha(factura_fecha, "la fecha de la factura")
        if not fecha_f:
            raise DatoNoValido("Escribe la fecha de la factura.")
        if fecha_f > cuando[:10]:
            raise DatoNoValido("La fecha de la factura no puede ser posterior a hoy.")
        if fecha_f < pe["pedido_en"][:10]:
            raise DatoNoValido("La factura no puede ser anterior al pedido.")
        if not isinstance(coste_unit_cent, int) or isinstance(coste_unit_cent, bool) \
                or not 0 <= coste_unit_cent <= 10**8:
            raise DatoNoValido("Escribe el coste por unidad sin IVA (en céntimos).")
        conn.execute("UPDATE pedido_pieza SET estado = 'recibido', recibido_por = ?, recibido_en = ?,"
                     " factura_numero = ?, factura_fecha = ?, coste_unit_cent = ? WHERE id = ?",
                     (persona_id, cuando, numero, fecha_f, coste_unit_cent, pedido_id))
        o = conn.execute("SELECT estado FROM orden WHERE id = ?", (pe["orden_id"],)).fetchone()
        faltan = conn.execute("SELECT COUNT(*) FROM pedido_pieza WHERE orden_id = ? AND estado = 'pedido'",
                              (pe["orden_id"],)).fetchone()[0]
        if o["estado"] == "esperando_piezas" and not faltan:
            from . import orden_taller
            desc = conn.execute("SELECT descripcion FROM orden_trabajo WHERE id = ?", (pe["trabajo_id"],)).fetchone()[0]
            orden_taller.cambiar_estado(conn, pe["orden_id"], "en_taller", persona_id,
                                        f"Han llegado las piezas (la última: {desc})"[:300],
                                        momento=datetime.fromisoformat(cuando))
    return _linea(conn, pe["trabajo_id"], con_costes=True)


def anular(conn: sqlite3.Connection, pedido_id: int, persona_id: int, nota: str,
           momento: datetime | None = None) -> None:
    with transaccion(conn):
        pe = _pedido(conn, pedido_id)
        if pe["estado"] != "pedido":
            raise DatoNoValido(f"Este pedido ya está {ESTADOS_PEDIDO[pe['estado']].lower()}: no se anula.")
        nota = _texto(nota, "el motivo", 300, minimo=3)
        if not nota:
            raise DatoNoValido("Escribe por qué se anula (por ejemplo, «el proveedor no la tiene»).")
        conn.execute("UPDATE pedido_pieza SET estado = 'anulado', anulado_por = ?, anulado_en = ?, nota_anulacion = ?"
                     " WHERE id = ?", (persona_id, _cuando(momento), nota, pedido_id))


def sacar_del_almacen(conn: sqlite3.Connection, orden_id: int, persona_id: int, momento: datetime) -> None:
    """Descuenta del stock las piezas aceptadas de la orden que salen del almacén (con producto y sin pedido a un
    proveedor), una vez cada una. Lo llama `orden_taller.cambiar_estado` al pasar a «listo». Si el stock dice que no
    hay tantas, no se para el coche: se descuenta lo que haya y la nota del movimiento pide un recuento."""
    cuando = _cuando(momento)
    numero = conn.execute("SELECT numero FROM orden WHERE id = ?", (orden_id,)).fetchone()[0]
    # Lo mismo que se factura (`factura_taller.lineas`): lo aceptado o, con la renuncia firmada, lo apuntado.
    estados = ("aceptado", "aceptado") if pt._aceptado(conn, orden_id) or not pt._renuncia(conn, orden_id) \
        else ("aceptado", "propuesto")
    for t in conn.execute(
            "SELECT t.id, t.producto_id, t.cantidad FROM orden_trabajo t WHERE t.orden_id = ? AND t.tipo = 'pieza'"
            " AND t.producto_id IS NOT NULL AND t.estado IN (?, ?)"
            " AND NOT EXISTS (SELECT 1 FROM pedido_pieza x WHERE x.trabajo_id = t.id AND x.estado != 'anulado')"
            " AND NOT EXISTS (SELECT 1 FROM orden_pieza_stock s WHERE s.trabajo_id = t.id) ORDER BY t.id",
            (orden_id, *estados)).fetchall():
        # El stock se lee otra vez: dos líneas de la misma pieza en una orden salen del mismo montón.
        stock = conn.execute("SELECT stock FROM producto WHERE id = ?", (t["producto_id"],)).fetchone()[0]
        salen = min(stock, t["cantidad"])
        conn.execute("INSERT INTO orden_pieza_stock (trabajo_id, producto_id, cantidad, descontado, persona_id,"
                     " momento) VALUES (?, ?, ?, ?, ?, ?)",
                     (t["id"], t["producto_id"], t["cantidad"], salen, persona_id, cuando))
        if not salen:
            continue
        nota = f"Montado en la orden {numero}"
        if salen < t["cantidad"]:
            nota += f": se montaron {t['cantidad']} y el stock decía {stock}. Haz un recuento"
        conn.execute("UPDATE producto SET stock = stock - ? WHERE id = ?", (salen, t["producto_id"]))
        conn.execute("INSERT INTO movimiento_stock (producto_id, cantidad, motivo, stock_despues, persona_id, nota,"
                     " momento) VALUES (?, ?, 'ajuste', ?, ?, ?, ?)",
                     (t["producto_id"], -salen, stock - salen, persona_id, nota, cuando))


# --- Lo que se ve: cada pieza con su origen y su margen ------------------------------------------------------------

def _iva(conn: sqlite3.Connection, orden_id: int) -> int:
    p = pt._aceptado(conn, orden_id)
    if p:
        return p["tipo_iva_bp"]
    return conn.execute("SELECT tipo_iva_bp FROM facturacion_config").fetchone()[0]


def margen(precio_unit_cent: int, coste_unit_cent: int, cantidad: int, tipo_iva_bp: int) -> dict:
    """Margen de una pieza: venta sin IVA (del precio con IVA incluido) menos el coste sin IVA, por la cantidad."""
    venta = base_y_cuota(precio_unit_cent, tipo_iva_bp)[0]
    unidad = venta - coste_unit_cent
    return {"venta_base_unit_cent": venta, "margen_unit_cent": unidad, "margen_cent": unidad * cantidad,
            "venta_base_cent": venta * cantidad, "coste_cent": coste_unit_cent * cantidad,
            "margen_bp": round(unidad * 10000 / venta) if venta else None}


_SQL_PEDIDO = (
    "SELECT x.*, pr.nombre AS proveedor, pr.nif AS proveedor_nif, pp.nombre AS pedido_por_nombre,"
    " pr2.nombre AS recibido_por_nombre FROM pedido_pieza x JOIN proveedor pr ON pr.id = x.proveedor_id"
    " JOIN persona pp ON pp.id = x.pedido_por LEFT JOIN persona pr2 ON pr2.id = x.recibido_por")


def _pedido_dict(f: sqlite3.Row, con_costes: bool) -> dict:
    d = {k: f[k] for k in ("id", "trabajo_id", "estado", "proveedor", "referencia", "cantidad", "llegada_prevista",
                            "pedido_en", "recibido_en", "anulado_en", "nota_anulacion")}
    d["estado_texto"] = ESTADOS_PEDIDO[f["estado"]]
    d["pedido_por"] = f["pedido_por_nombre"]
    d["recibido_por"] = f["recibido_por_nombre"]
    if con_costes:
        d.update(proveedor_nif=f["proveedor_nif"], factura_numero=f["factura_numero"],
                 factura_fecha=f["factura_fecha"], coste_unit_cent=f["coste_unit_cent"])
    return d


def _linea(conn: sqlite3.Connection, trabajo_id: int, con_costes: bool, dia: date | None = None) -> dict:
    t = _pieza(conn, trabajo_id)
    pedidos = [_pedido_dict(f, con_costes) for f in conn.execute(_SQL_PEDIDO + " WHERE x.trabajo_id = ? ORDER BY x.id",
                                                                (trabajo_id,))]
    actual = next((p for p in pedidos if p["estado"] != "anulado"), None)
    if actual and actual["estado"] == "recibido":
        origen = "proveedor"
    elif actual:
        origen = "pedida"
    elif t["producto_id"] is not None:
        origen = "almacen"
    else:
        origen = "sin_pedir"
    ok, porque = puede_pedir(conn, trabajo_id) if not actual else (False, "Ya está pedida.")
    d = {"trabajo_id": t["id"], "descripcion": t["descripcion"], "cantidad": t["cantidad"], "estado": t["estado"],
         "origen": origen, "pedido": actual, "anulados": [p for p in pedidos if p["estado"] == "anulado"],
         "puede_pedir": ok, "motivo_pedir": porque,
         "con_retraso": bool(actual and actual["estado"] == "pedido" and actual["llegada_prevista"]
                             and actual["llegada_prevista"] < (dia or date.today()).isoformat())}
    if con_costes:
        d["precio_unit_cent"] = t["precio_unit_cent"]
        if actual and actual["estado"] == "recibido":
            d["margen"] = margen(t["precio_unit_cent"], actual["coste_unit_cent"], t["cantidad"],
                                 _iva(conn, t["orden_id"]))
    return d


def de_orden(conn: sqlite3.Connection, orden_id: int, con_costes: bool = False, dia: date | None = None) -> dict:
    """Las piezas de la orden (menos las rechazadas) con su pedido, su origen y, para el jefe de taller, su margen."""
    piezas = [_linea(conn, f[0], con_costes, dia) for f in conn.execute(
        "SELECT id FROM orden_trabajo WHERE orden_id = ? AND tipo = 'pieza' AND estado != 'rechazado' ORDER BY id",
        (orden_id,))]
    salida = {"piezas": piezas, "faltan": sum(1 for p in piezas if p["origen"] == "pedida"),
              "por_pedir": sum(1 for p in piezas if p["puede_pedir"]), "con_costes": con_costes}
    if con_costes:
        recibidas = [p["margen"] for p in piezas if "margen" in p]
        salida["margen_cent"] = sum(m["margen_cent"] for m in recibidas) if recibidas else None
        salida["coste_cent"] = sum(m["coste_cent"] for m in recibidas) if recibidas else None
    return salida


def recambios(conn: sqlite3.Connection, desde: date, hasta: date, dia: date) -> dict:
    """Para recepción y el jefe de taller: lo que falta por llegar (con retraso si pasó el día), lo que hay por pedir
    en los coches del taller y lo recibido en el periodo con su coste y su margen, por proveedor."""
    if hasta < desde:
        raise DatoNoValido("La fecha de fin es anterior a la de inicio.")
    if (hasta - desde).days > MAX_DIAS_INFORME:
        raise DatoNoValido(f"El periodo es de {MAX_DIAS_INFORME} días como mucho.")
    coche = ("SELECT o.numero, o.estado AS estado_orden, v.matricula, v.marca, v.modelo FROM orden o"
             " JOIN vehiculo v ON v.id = o.vehiculo_id WHERE o.id = ?")

    def con_coche(d: dict, orden_id: int) -> dict:
        c = conn.execute(coche, (orden_id,)).fetchone()
        d.update(orden_id=orden_id, numero=c["numero"], matricula=c["matricula"],
                 coche=f"{c['marca']} {c['modelo']}".strip(),
                 estado_orden=c["estado_orden"], estado_orden_texto=vehiculos.ESTADOS_ORDEN[c["estado_orden"]])
        return d

    pendientes = []
    for f in conn.execute(_SQL_PEDIDO + " WHERE x.estado = 'pedido' ORDER BY x.llegada_prevista IS NULL,"
                                        " x.llegada_prevista, x.id"):
        d = _pedido_dict(f, True)
        d["descripcion"] = conn.execute("SELECT descripcion FROM orden_trabajo WHERE id = ?",
                                        (f["trabajo_id"],)).fetchone()[0]
        d["dias_esperando"] = (dia - date.fromisoformat(f["pedido_en"][:10])).days
        d["con_retraso"] = bool(f["llegada_prevista"] and f["llegada_prevista"] < dia.isoformat())
        pendientes.append(con_coche(d, f["orden_id"]))
    por_pedir = []
    for f in conn.execute(
            "SELECT t.id, t.orden_id FROM orden_trabajo t JOIN orden o ON o.id = t.orden_id WHERE t.tipo = 'pieza'"
            " AND t.estado != 'rechazado' AND o.estado IN ('en_taller', 'esperando_piezas') AND t.producto_id IS NULL"
            " AND NOT EXISTS (SELECT 1 FROM pedido_pieza x WHERE x.trabajo_id = t.id AND x.estado != 'anulado')"
            " ORDER BY o.entrada, t.id"):
        if puede_pedir(conn, f["id"])[0]:
            t = _pieza(conn, f["id"])
            por_pedir.append(con_coche({"trabajo_id": t["id"], "descripcion": t["descripcion"],
                                        "cantidad": t["cantidad"]}, f["orden_id"]))
    recibidas, por_prov = [], {}
    for f in conn.execute(_SQL_PEDIDO + " WHERE x.estado = 'recibido' AND substr(x.recibido_en, 1, 10) BETWEEN ? AND ?"
                                        " ORDER BY x.recibido_en", (desde.isoformat(), hasta.isoformat())):
        t = _pieza(conn, f["trabajo_id"])
        d = _pedido_dict(f, True)
        d["descripcion"] = t["descripcion"]
        d["precio_unit_cent"] = t["precio_unit_cent"]
        d["margen"] = margen(t["precio_unit_cent"], f["coste_unit_cent"], t["cantidad"], _iva(conn, t["orden_id"]))
        d["dias_entrega"] = (date.fromisoformat(f["recibido_en"][:10]) - date.fromisoformat(f["pedido_en"][:10])).days
        recibidas.append(con_coche(d, f["orden_id"]))
        p = por_prov.setdefault(f["proveedor"], {"proveedor": f["proveedor"], "piezas": 0, "coste_cent": 0,
                                                 "venta_base_cent": 0, "margen_cent": 0, "dias": 0})
        p["piezas"] += 1
        p["coste_cent"] += d["margen"]["coste_cent"]
        p["venta_base_cent"] += d["margen"]["venta_base_cent"]
        p["margen_cent"] += d["margen"]["margen_cent"]
        p["dias"] += d["dias_entrega"]
    for p in por_prov.values():
        p["dias_medios"] = round(p.pop("dias") / p["piezas"], 1)
        p["margen_bp"] = round(p["margen_cent"] * 10000 / p["venta_base_cent"]) if p["venta_base_cent"] else None
    total = {k: sum(m["margen"][k] for m in recibidas) for k in ("coste_cent", "venta_base_cent", "margen_cent")}
    total["margen_bp"] = round(total["margen_cent"] * 10000 / total["venta_base_cent"]) \
        if total["venta_base_cent"] else None
    total["piezas"] = len(recibidas)
    return {"desde": desde.isoformat(), "hasta": hasta.isoformat(), "pendientes": pendientes,
            "con_retraso": sum(1 for p in pendientes if p["con_retraso"]), "por_pedir": por_pedir,
            "recibidas": recibidas, "por_proveedor": sorted(por_prov.values(), key=lambda p: -p["margen_cent"]),
            "total": total, "proveedores": proveedores(conn)}


def sin_costes(informe: dict) -> dict:
    """El informe para recepción: lo que falta y lo que hay por pedir, sin costes ni márgenes."""
    quita = ("proveedor_nif", "factura_numero", "factura_fecha", "coste_unit_cent")
    return {"desde": informe["desde"], "hasta": informe["hasta"], "con_retraso": informe["con_retraso"],
            "pendientes": [{k: v for k, v in p.items() if k not in quita} for p in informe["pendientes"]],
            "por_pedir": informe["por_pedir"], "proveedores": informe["proveedores"], "con_costes": False}


def justificacion(conn: sqlite3.Connection, orden_id: int, con_costes: bool = False) -> dict:
    """Art. 9.6: «justificación documental que acredite el origen y precio de los repuestos utilizados en las
    reparaciones». Las piezas aceptadas de la orden con el proveedor que las justifica y, con `con_costes` (el jefe
    de taller, que es quien la enseña), la factura (número y fecha) y el coste sin IVA; y las que no tienen
    justificación en el programa, con el porqué."""
    pt._orden(conn, orden_id)
    justificadas, sin = [], []
    for (tid,) in conn.execute("SELECT id FROM orden_trabajo WHERE orden_id = ? AND tipo = 'pieza'"
                               " AND estado = 'aceptado' ORDER BY id", (orden_id,)):
        t = _pieza(conn, tid)
        f = conn.execute(_SQL_PEDIDO + " WHERE x.trabajo_id = ? AND x.estado = 'recibido'", (tid,)).fetchone()
        linea = {"trabajo_id": tid, "descripcion": t["descripcion"], "cantidad": t["cantidad"],
                 "precio_unit_cent": t["precio_unit_cent"]}
        if f:
            linea.update(proveedor=f["proveedor"], referencia=f["referencia"], con_factura=True)
            if con_costes:  # la factura y el coste, solo el jefe de taller (como en T8)
                linea.update(proveedor_nif=f["proveedor_nif"], factura_numero=f["factura_numero"],
                             factura_fecha=f["factura_fecha"], coste_unit_cent=f["coste_unit_cent"])
            justificadas.append(linea)
        else:
            linea["porque"] = ("Sale del almacén: su factura está en las compras del stock, no ligada a esta pieza."
                               if t["producto_id"] is not None else
                               "No consta su entrada: pídela al proveedor y apunta su factura al recibirla.")
            sin.append(linea)
    return {"norma": "RD 1457/1986, art. 9.6: justificación documental del origen y precio de los repuestos.",
            "justificadas": justificadas, "sin_justificar": sin, "con_costes": con_costes}
