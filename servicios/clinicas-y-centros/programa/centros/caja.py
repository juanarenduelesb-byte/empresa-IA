"""Caja: cobro de servicios, productos y bonos con su ticket, y cierre del día.

Todo en céntimos enteros. Un cobro es una transacción: si algo falla (sin stock, bono no válido, pagos que no
suman el total, caja ya cerrada), no queda ni ticket ni descuento de stock ni sesión gastada.
Este ticket es el justificante interno de caja; la factura con series y VERI*FACTU es la tarea C5.
"""

from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from . import bonos, limite_efectivo
from .agenda import a_fecha
from .db import transaccion
from .errores import CajaCerrada, DatoNoValido, NoEncontrado, SinStock

FORMAS = ("efectivo", "tarjeta", "bizum", "transferencia")


@dataclass
class Linea:
    tipo: Literal["servicio", "producto", "bono"]
    ref_id: int  # servicio_id para «servicio» y «bono»; producto_id para «producto»
    cantidad: int = 1
    precio_unit_cent: int | None = None  # None: el precio de la ficha del servicio o producto
    persona_id: int | None = None  # quién hizo el servicio o vendió el producto (comisiones, C3)
    cita_id: int | None = None
    bono_id: int | None = None  # pagar el servicio con una sesión de este bono
    sesiones: int | None = None  # solo para vender un bono
    caduca: str | None = None  # solo para vender un bono
    plan_linea_id: int | None = None  # dental: el tratamiento del plan que se cobra (idea 4 del 04/12)


@dataclass
class Pago:
    forma: str
    importe_cent: int


def caja_cerrada(conn: sqlite3.Connection, dia: str) -> bool:
    return conn.execute("SELECT 1 FROM cierre_caja WHERE fecha = ?", (dia,)).fetchone() is not None


def _siguiente_numero(conn: sqlite3.Connection, anio: int) -> str:
    fila = conn.execute(
        "SELECT MAX(CAST(substr(numero, 7) AS INTEGER)) AS n FROM ticket WHERE numero LIKE ?", (f"T{anio}-%",)
    ).fetchone()
    return f"T{anio}-{(fila['n'] or 0) + 1:05d}"


# La cita `ci` está cobrada: por su línea, o por el tratamiento del plan que se hizo en ella (repaso del 24/12/2026: el
# mismo empaste se cobraba dos veces, una por la cita y otra por el plan). Si en la cita se hizo otro tratamiento
# distinto del suyo, la cita se sigue cobrando aparte.
SQL_TICKET_CITA = (
    "IFNULL((SELECT t.numero FROM linea_ticket l JOIN ticket t ON t.id = l.ticket_id WHERE l.cita_id = ci.id"
    " AND t.anulado = 0 LIMIT 1), (SELECT t.numero FROM plan_linea pl JOIN linea_ticket l ON l.plan_linea_id = pl.id"
    " JOIN ticket t ON t.id = l.ticket_id WHERE pl.cita_id = ci.id AND pl.servicio_id = ci.servicio_id AND t.anulado"
    " = 0 LIMIT 1))")
SQL_CITA_COBRADA = f"({SQL_TICKET_CITA} IS NOT NULL)"


def _atiende(conn, persona_id: int) -> int | None:
    """Quien cobra, si pasa consulta: un servicio o un bono sin nadie puesto es suyo. Si cobra recepción, no se sabe."""
    p = conn.execute("SELECT tiene_agenda FROM persona WHERE id = ?", (persona_id,)).fetchone()
    return persona_id if p and p["tiene_agenda"] else None


def _linea_servicio(conn, ln: Linea, cliente_id: int | None, momento: str):
    servicio = conn.execute("SELECT * FROM servicio WHERE id = ?", (ln.ref_id,)).fetchone()
    if not servicio:
        raise NoEncontrado(f"No existe el servicio {ln.ref_id}.")
    if ln.cantidad != 1 and (ln.cita_id or ln.bono_id):
        raise DatoNoValido("Una línea con cita o bono es de un solo servicio.")
    persona = ln.persona_id
    if ln.cita_id is not None:
        cita = conn.execute("SELECT * FROM cita WHERE id = ?", (ln.cita_id,)).fetchone()
        if not cita:
            raise NoEncontrado(f"No existe la cita {ln.cita_id}.")
        if cita["estado"] == "anulada":
            raise DatoNoValido("No se cobra una cita anulada.")
        if cita["servicio_id"] != ln.ref_id:
            raise DatoNoValido("La línea no es del servicio de la cita.")
        if cliente_id is not None and cita["cliente_id"] != cliente_id:
            raise DatoNoValido("La cita es de otro cliente.")
        cobrada = conn.execute(f"SELECT {SQL_TICKET_CITA} FROM cita ci WHERE ci.id = ?",  # noqa: S608
                               (ln.cita_id,)).fetchone()[0]
        if cobrada:
            raise DatoNoValido(f"Esa cita ya está cobrada (ticket {cobrada}).")
        persona = persona or cita["persona_id"]
    plan = _linea_plan(conn, ln, cliente_id) if ln.plan_linea_id is not None else None
    if ln.bono_id is not None:
        if plan is not None:
            raise DatoNoValido("Un tratamiento del plan no se paga con sesiones de bono.")
        if ln.cita_id is None and cliente_id is None:
            raise DatoNoValido("Para gastar una sesión de bono, elige el cliente del ticket.")
        if ln.cita_id is None and conn.execute(
                "SELECT 1 FROM reserva_clase r JOIN bono_uso u ON u.id = r.bono_uso_id JOIN clase c ON c.id ="
                " r.clase_id"
                " WHERE u.bono_id = ? AND substr(c.inicio, 1, 10) = ?", (ln.bono_id, momento[:10])).fetchone():
            raise DatoNoValido("Hoy ya se gastó una sesión de ese bono al pasar lista en su clase.")
        bonos.descontar_sesion(conn, ln.bono_id, ln.cita_id, cliente_id=cliente_id, servicio_id=ln.ref_id,
                               fecha=momento)
        precio = 0
    elif plan is not None:  # el precio del presupuesto aceptado, salvo que se cambie a mano (descuento)
        precio = plan["precio_cent"] if ln.precio_unit_cent is None else ln.precio_unit_cent
    else:
        precio = servicio["precio_cent"] if ln.precio_unit_cent is None else ln.precio_unit_cent
    if ln.cita_id is not None:
        # Una cita de otro día cobrada por adelantado sigue pendiente: se puede mover, anular y recordar.
        conn.execute("UPDATE cita SET estado = 'hecha' WHERE id = ? AND substr(inicio, 1, 10) <= ?",
                     (ln.cita_id, momento[:10]))
    if plan is not None:
        persona = persona or plan["hecha_por"]
        return plan["descripcion"], precio, persona
    nombre = servicio["nombre"] + (" · sesión de bono" if ln.bono_id is not None else "")
    return nombre, precio, persona


def _linea_plan(conn, ln: Linea, cliente_id: int | None) -> sqlite3.Row:
    """Comprueba que el tratamiento del plan se puede cobrar en este ticket y lo devuelve."""
    if cliente_id is None:
        raise DatoNoValido("Para cobrar un tratamiento del plan, elige el paciente del ticket.")
    if ln.cantidad != 1:
        raise DatoNoValido("Cada tratamiento del plan se cobra en su propia línea.")
    fila = conn.execute(
        "SELECT l.*, pt.cliente_id, pt.estado AS estado_plan FROM plan_linea l"
        " JOIN plan_tratamiento pt ON pt.id = l.plan_id WHERE l.id = ?", (ln.plan_linea_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el tratamiento {ln.plan_linea_id} del plan.")
    if fila["cliente_id"] != cliente_id:
        raise DatoNoValido("Ese tratamiento es del plan de otro paciente.")
    if fila["estado"] not in ("aceptada", "hecha"):
        raise DatoNoValido("Solo se cobra lo que el paciente ha aceptado.")
    if fila["servicio_id"] != ln.ref_id:
        raise DatoNoValido("La línea no es del servicio de ese tratamiento.")
    if conn.execute("SELECT 1 FROM linea_ticket l JOIN ticket t ON t.id = l.ticket_id"
                    " WHERE l.plan_linea_id = ? AND t.anulado = 0", (ln.plan_linea_id,)).fetchone():
        raise DatoNoValido("Ese tratamiento ya está cobrado.")
    if fila["cita_id"] is not None and conn.execute(
            f"SELECT 1 FROM cita ci WHERE ci.id = ? AND ci.servicio_id = ? AND {SQL_CITA_COBRADA}",  # noqa: S608
            (fila["cita_id"], fila["servicio_id"])).fetchone():
        raise DatoNoValido("La cita en la que se hizo ese tratamiento ya está cobrada.")
    return fila


def _linea_producto(conn, ln: Linea):
    producto = conn.execute("SELECT * FROM producto WHERE id = ?", (ln.ref_id,)).fetchone()
    if not producto:
        raise NoEncontrado(f"No existe el producto {ln.ref_id}.")
    cur = conn.execute("UPDATE producto SET stock = stock - ? WHERE id = ? AND stock >= ?",
                       (ln.cantidad, ln.ref_id, ln.cantidad))
    if cur.rowcount != 1:
        raise SinStock(f"No hay stock suficiente de «{producto['nombre']}» (quedan {producto['stock']}).")
    precio = producto["precio_cent"] if ln.precio_unit_cent is None else ln.precio_unit_cent
    return producto["nombre"], precio


def _comision_bp(conn, persona_id: int | None, tipo: str) -> int | None:
    """Porcentaje de comisión (puntos básicos) de la persona hoy; los bonos cuentan como servicio."""
    if persona_id is None:
        return None
    fila = conn.execute("SELECT comision_servicios_bp, comision_productos_bp FROM persona WHERE id = ?",
                        (persona_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe la persona {persona_id}.")
    return fila["comision_productos_bp"] if tipo == "producto" else fila["comision_servicios_bp"]


def _exento_iva(conn, ln: Linea) -> int:
    """Marca de exención del servicio al cobrar (servicios y bonos); los productos llevan IVA. Un tratamiento del
    plan lleva la del presupuesto que aceptó el paciente."""
    if ln.tipo == "producto":
        return 0
    if ln.plan_linea_id is not None:
        return conn.execute("SELECT exento_iva FROM plan_linea WHERE id = ?", (ln.plan_linea_id,)).fetchone()[0]
    return conn.execute("SELECT exento_iva FROM servicio WHERE id = ?", (ln.ref_id,)).fetchone()["exento_iva"]


def cobrar(
    conn: sqlite3.Connection,
    momento: str,
    cobrado_por: int,
    lineas: list[Linea],
    pagos: list[Pago],
    cliente_id: int | None = None,
) -> int:
    """Crea el ticket con sus líneas y pagos. Devuelve el id del ticket."""
    instante = a_fecha(momento)
    if not re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d", momento):  # «2027-1-9T9:00» no saldría en la caja de su día
        momento = instante.isoformat(timespec="minutes")
    if not lineas:
        raise DatoNoValido("Un ticket tiene al menos una línea.")
    for ln in lineas:
        if ln.cantidad <= 0:
            raise DatoNoValido("La cantidad tiene que ser positiva.")
        if ln.precio_unit_cent is not None and ln.precio_unit_cent < 0:
            raise DatoNoValido("El precio no puede ser negativo.")
        if ln.plan_linea_id is not None and ln.tipo != "servicio":
            raise DatoNoValido("Un tratamiento del plan se cobra como servicio.")
    if len({ln.plan_linea_id for ln in lineas if ln.plan_linea_id}) != sum(1 for ln in lineas if ln.plan_linea_id):
        raise DatoNoValido("El mismo tratamiento del plan está dos veces en el ticket.")
    if len({ln.cita_id for ln in lineas if ln.cita_id}) != sum(1 for ln in lineas if ln.cita_id):
        raise DatoNoValido("La misma cita está dos veces en el ticket.")
    for p in pagos:
        if p.forma not in FORMAS:
            raise DatoNoValido(f"Forma de pago desconocida: «{p.forma}».")
        if p.importe_cent <= 0:
            raise DatoNoValido("Cada pago tiene que ser de un importe positivo.")

    with transaccion(conn):
        if caja_cerrada(conn, instante.date().isoformat()):
            raise CajaCerrada(f"La caja del {instante.date().isoformat()} ya está cerrada.")
        quien = conn.execute("SELECT activa FROM persona WHERE id = ?", (cobrado_por,)).fetchone()
        if not quien or not quien["activa"]:
            raise NoEncontrado("La persona que cobra no existe o está dada de baja.")
        if cliente_id is not None and not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
            raise NoEncontrado(f"No existe el cliente {cliente_id}.")

        filas = []
        for ln in lineas:
            if ln.tipo == "servicio":
                descripcion, precio, persona = _linea_servicio(conn, ln, cliente_id, momento)
                bono_id = ln.bono_id
                if persona is None:
                    persona = _atiende(conn, cobrado_por)
            elif ln.tipo == "producto":
                descripcion, precio = _linea_producto(conn, ln)
                persona, bono_id = ln.persona_id or cobrado_por, None  # la venta, por defecto, de quien cobra
            elif ln.tipo == "bono":
                if cliente_id is None:
                    raise DatoNoValido("Un bono se vende a un cliente concreto.")
                if ln.cantidad != 1 or not ln.sesiones or ln.precio_unit_cent is None:
                    raise DatoNoValido("Para vender un bono hacen falta las sesiones y el precio, de uno en uno.")
                bono_id = bonos.crear_bono(conn, cliente_id, ln.ref_id, ln.sesiones, ln.precio_unit_cent,
                                           instante.date().isoformat(), ln.caduca)
                nombre = conn.execute("SELECT nombre FROM servicio WHERE id = ?", (ln.ref_id,)).fetchone()["nombre"]
                descripcion = f"Bono {ln.sesiones} sesiones · {nombre}"
                precio, persona = ln.precio_unit_cent, ln.persona_id or _atiende(conn, cobrado_por)
            else:
                raise DatoNoValido(f"Tipo de línea desconocido: «{ln.tipo}».")
            filas.append((ln, descripcion, precio, precio * ln.cantidad, persona, bono_id))

        total = sum(f[3] for f in filas)
        pagado = sum(p.importe_cent for p in pagos)
        if pagado != total:
            raise DatoNoValido(f"Los pagos suman {pagado / 100:.2f} € y el total es {total / 100:.2f} €.")
        limite_efectivo.comprobar(pagos, total, "Este ticket")

        numero = _siguiente_numero(conn, instante.year)
        ticket_id = conn.execute(
            "INSERT INTO ticket (numero, fecha, cliente_id, cobrado_por, total_cent) VALUES (?, ?, ?, ?, ?)",
            (numero, momento, cliente_id, cobrado_por, total),
        ).lastrowid
        # Lo que falta por apuntar de cada producto, para que cada movimiento lleve el stock que dejó.
        pendiente = {}
        for f in filas:
            if f[0].tipo == "producto":
                pendiente[f[0].ref_id] = pendiente.get(f[0].ref_id, 0) + f[0].cantidad
        for ln, descripcion, precio, importe, persona, bono_id in filas:
            conn.execute(
                "INSERT INTO linea_ticket (ticket_id, tipo, ref_id, descripcion, cantidad, precio_unit_cent,"
                " total_cent, persona_id, cita_id, bono_id, comision_bp, exento_iva, plan_linea_id)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (ticket_id, ln.tipo, ln.ref_id, descripcion, ln.cantidad, precio, importe, persona, ln.cita_id,
                 bono_id, _comision_bp(conn, persona, ln.tipo), _exento_iva(conn, ln), ln.plan_linea_id),
            )
            if ln.tipo == "producto":
                pendiente[ln.ref_id] -= ln.cantidad
                stock = conn.execute("SELECT stock FROM producto WHERE id = ?", (ln.ref_id,)).fetchone()["stock"]
                stock += pendiente[ln.ref_id]
                conn.execute(
                    "INSERT INTO movimiento_stock (producto_id, cantidad, motivo, stock_despues, persona_id,"
                    " ticket_id, momento) VALUES (?, ?, 'venta', ?, ?, ?, ?)",
                    (ln.ref_id, -ln.cantidad, stock, cobrado_por, ticket_id, momento),
                )
        for p in pagos:
            conn.execute("INSERT INTO cobro (ticket_id, forma, importe_cent) VALUES (?, ?, ?)",
                         (ticket_id, p.forma, p.importe_cent))
        # Las sesiones de bono gastadas en este cobro apuntan su ticket (para devolverlas si se anula).
        conn.execute("UPDATE bono_uso SET ticket_id = ? WHERE ticket_id IS NULL AND id IN (SELECT id FROM bono_uso"
                     " ORDER BY id DESC LIMIT ?)", (ticket_id, sum(1 for f in filas if f[0].tipo == "servicio"
                                                               and f[0].bono_id is not None)))
        return ticket_id


def anular(conn: sqlite3.Connection, ticket_id: int, motivo: str, persona_id: int, momento: str) -> dict:
    """Anula un ticket cobrado: deja de contar en la caja y en las comisiones, el stock vendido vuelve, las
    sesiones de bono gastadas vuelven a su bono, la cita vuelve a estar pendiente de cobro y, si el ticket tenía
    factura, se emite su rectificativa con el mismo motivo. Todo o nada.

    No se anula: un ticket ya anulado, el de un día con la caja cerrada (el cierre ya contó ese dinero) ni el que
    vendió un bono del que ya se ha gastado alguna sesión. Devuelve lo que ha pasado, para enseñarlo.
    """
    from . import facturacion  # aquí para no crear una importación circular

    motivo = " ".join((motivo or "").split())
    if len(motivo) < 5:
        raise DatoNoValido("Escribe el motivo de la anulación (al menos 5 letras).")
    instante = a_fecha(momento)
    with transaccion(conn):
        t = conn.execute("SELECT * FROM ticket WHERE id = ?", (ticket_id,)).fetchone()
        if not t:
            raise NoEncontrado(f"No existe el ticket {ticket_id}.")
        if t["anulado"]:
            raise DatoNoValido(f"El ticket {t['numero']} ya está anulado.")
        dia = t["fecha"][:10]
        if caja_cerrada(conn, dia):
            raise CajaCerrada(f"La caja del {dia[8:10]}/{dia[5:7]}/{dia[:4]} ya está cerrada: ese ticket no se puede"
                              " anular.")
        if not conn.execute("SELECT 1 FROM persona WHERE id = ? AND activa = 1", (persona_id,)).fetchone():
            raise NoEncontrado("La persona que anula no existe o está dada de baja.")
        lineas = conn.execute("SELECT * FROM linea_ticket WHERE ticket_id = ? ORDER BY id", (ticket_id,)).fetchall()
        # Bonos vendidos en este ticket: solo si están sin estrenar.
        for ln in lineas:
            if ln["tipo"] == "bono" and ln["bono_id"] is not None:
                b = conn.execute("SELECT sesiones_usadas FROM bono WHERE id = ?", (ln["bono_id"],)).fetchone()
                if b["sesiones_usadas"]:
                    raise DatoNoValido(f"El bono de este ticket ya tiene {b['sesiones_usadas']} sesión(es) gastada(s):"
                                       " no se puede anular.")
                conn.execute("UPDATE bono SET anulado = 1 WHERE id = ?", (ln["bono_id"],))
        sesiones = bonos.devolver_sesiones_del_ticket(conn, ticket_id)
        # Productos: vuelven al stock, cada uno con su movimiento.
        productos = 0
        for ln in lineas:
            if ln["tipo"] == "producto":
                conn.execute("UPDATE producto SET stock = stock + ? WHERE id = ?", (ln["cantidad"], ln["ref_id"]))
                stock = conn.execute("SELECT stock FROM producto WHERE id = ?", (ln["ref_id"],)).fetchone()["stock"]
                conn.execute(
                    "INSERT INTO movimiento_stock (producto_id, cantidad, motivo, stock_despues, persona_id, ticket_id,"
                    " nota, momento) VALUES (?, ?, 'anulacion', ?, ?, ?, ?, ?)",
                    (ln["ref_id"], ln["cantidad"], stock, persona_id, ticket_id, f"Anulación del ticket {t['numero']}",
                     momento))
                productos += ln["cantidad"]
        # Citas: vuelven a estar pendientes de cobro (si no se habían anulado aparte).
        citas = 0
        for ln in lineas:
            if ln["cita_id"] is not None:
                citas += conn.execute("UPDATE cita SET estado = 'pendiente' WHERE id = ?"
                                      " AND estado IN ('hecha', 'pendiente')", (ln["cita_id"],)).rowcount
        rectificativa = None
        vigente = facturacion.factura_vigente(conn, ticket_id)
        if vigente is not None:
            rid = facturacion.rectificar(conn, vigente["id"], f"Anulación del ticket {t['numero']}. {motivo}",
                                         persona_id, fecha=instante.date().isoformat())
            rectificativa = conn.execute("SELECT codigo FROM factura WHERE id = ?", (rid,)).fetchone()["codigo"]
        conn.execute("UPDATE ticket SET anulado = 1, anulado_en = ?, anulado_por = ?, motivo_anulacion = ?"
                     " WHERE id = ?", (momento, persona_id, motivo, ticket_id))
        pagos = {f["forma"]: f["s"] for f in conn.execute(
            "SELECT forma, SUM(importe_cent) AS s FROM cobro WHERE ticket_id = ? GROUP BY forma", (ticket_id,))}
        return {"ticket": t["numero"], "devolver": pagos, "total_cent": t["total_cent"], "productos": productos,
                "sesiones": sesiones, "citas": citas, "rectificativa": rectificativa}


def resumen_dia(conn: sqlite3.Connection, dia: str) -> dict:
    """Totales del día por forma de pago (tickets no anulados)."""
    por_forma = {f: 0 for f in FORMAS}
    for fila in conn.execute(
        "SELECT c.forma, SUM(c.importe_cent) AS s FROM cobro c JOIN ticket t ON t.id = c.ticket_id"
        " WHERE substr(t.fecha, 1, 10) = ? AND t.anulado = 0 GROUP BY c.forma", (dia,)
    ):
        por_forma[fila["forma"]] = fila["s"]
    t = conn.execute(
        "SELECT COUNT(*) AS n, COALESCE(SUM(total_cent), 0) AS total FROM ticket"
        " WHERE substr(fecha, 1, 10) = ? AND anulado = 0", (dia,)
    ).fetchone()
    a = conn.execute(
        "SELECT COUNT(*) AS n, COALESCE(SUM(total_cent), 0) AS total FROM ticket"
        " WHERE substr(fecha, 1, 10) = ? AND anulado = 1", (dia,)
    ).fetchone()
    # Fit (F3, FT4): recibos devueltos cobrados en recepción ese día. No son tickets (la factura del mes ya
    # existe), pero el dinero entra en la caja: suma en su forma de pago y, el efectivo, en el arqueo.
    deudas = {"recibos": 0, "importe_cent": 0}
    for fila in conn.execute(
        "SELECT deuda_forma AS forma, COUNT(*) AS n, SUM(importe_cent) AS s FROM recibo"
        " WHERE deuda_cobrada_en IS NOT NULL AND substr(deuda_cobrada_en, 1, 10) = ? GROUP BY deuda_forma", (dia,)
    ):
        por_forma[fila["forma"]] = por_forma.get(fila["forma"], 0) + fila["s"]
        deudas["recibos"] += fila["n"]
        deudas["importe_cent"] += fila["s"]
    # Taller (T13): cobros de facturas del taller ese día. Tampoco son tickets (la factura sale de la orden), pero el
    # dinero entra en la caja como los recibos devueltos: suma en su forma de pago y, el efectivo, en el arqueo.
    taller = {"cobros": 0, "importe_cent": 0}
    for fila in conn.execute(
        "SELECT forma, COUNT(*) AS n, SUM(importe_cent) AS s FROM factura_cobro"
        " WHERE substr(momento, 1, 10) = ? AND id NOT IN (SELECT cobro_id FROM factura_cobro_anulado)"  # repaso 22/12
        " GROUP BY forma", (dia,)
    ):
        por_forma[fila["forma"]] = por_forma.get(fila["forma"], 0) + fila["s"]
        taller["cobros"] += fila["n"]
        taller["importe_cent"] += fila["s"]
    # Reformas (R3): cobros de facturas de certificaciones de obra ese día, igual que los del taller. El cheque
    # nominativo (art. 91.Uno.2.10.º a de la Ley 37/1992) solo sale como forma si se ha cobrado alguno.
    obra = {"cobros": 0, "importe_cent": 0}
    for fila in conn.execute(
        "SELECT forma, COUNT(*) AS n, SUM(importe_cent) AS s FROM obra_cobro"
        " WHERE substr(momento, 1, 10) = ? AND id NOT IN (SELECT cobro_id FROM obra_cobro_anulado)"  # repaso 15/12
        " GROUP BY forma", (dia,)
    ):
        por_forma[fila["forma"]] = por_forma.get(fila["forma"], 0) + fila["s"]
        obra["cobros"] += fila["n"]
        obra["importe_cent"] += fila["s"]
    # Concesionario (K3): señales, pagos y devoluciones de coches, igual que los del taller. «La financiera» solo sale
    # como forma si ha pagado alguna.
    from . import venta_coches

    coches = venta_coches.cobros_del_dia(conn, dia)
    for forma, importe in coches["por_forma"].items():
        por_forma[forma] = por_forma.get(forma, 0) + importe
    # T16 (F1 de la auditoría del Taller): `total_cent` es solo lo de los tickets; lo que entró de verdad en la caja ese
    # día (tickets, recibos devueltos y facturas del taller) es `cobrado_cent`, la suma de las formas de pago. Es lo
    # que enseñan la cabecera de Caja, el cierre y su impresión.
    return {"tickets": t["n"], "total_cent": t["total"], "por_forma": por_forma, "anulados": a["n"],
            "anulado_cent": a["total"], "recibos_devueltos_cobrados": deudas, "facturas_taller_cobradas": taller,
            "facturas_obra_cobradas": obra, "coches_cobrados": {k: coches[k] for k in ("cobros", "importe_cent")},
            "cobrado_cent": sum(por_forma.values())}


def ultimo_dia_con_cobros(conn: sqlite3.Connection, antes_de: str) -> dict | None:
    """El último día anterior a `antes_de` con tickets o recibos devueltos cobrados y lo que entró en la caja, o None
    si no hay ninguno.

    Lo enseña «Hoy» mientras el día no tiene cobros (de madrugada o antes de abrir): «Cobrado hoy 0 €» solo no dice
    nada; con lo del último día abierto, sí."""
    dia = conn.execute(
        "SELECT MAX(dia) FROM (SELECT MAX(substr(fecha, 1, 10)) AS dia FROM ticket WHERE anulado = 0 AND"
        " substr(fecha, 1, 10) < ?1 UNION ALL SELECT MAX(substr(deuda_cobrada_en, 1, 10)) FROM recibo WHERE"
        " substr(deuda_cobrada_en, 1, 10) < ?1)", (antes_de,)).fetchone()[0]
    if dia is None:
        return None
    r = resumen_dia(conn, dia)  # lo mismo que enseña Caja ese día, con los recibos devueltos cobrados
    return {"dia": dia, "tickets": r["tickets"], "total_cent": r["cobrado_cent"]}


def cerrar_caja(
    conn: sqlite3.Connection,
    dia: str,
    efectivo_contado_cent: int,
    cerrado_por: int,
    fondo_inicial_cent: int = 0,
) -> dict:
    """Cierre del día: lo cobrado por forma de pago, el efectivo que debería haber y la diferencia con lo contado.

    Una vez cerrada, la caja de ese día no admite más cobros ni otro cierre.
    """
    try:
        dia = datetime.strptime(dia, "%Y-%m-%d").date().isoformat()
    except ValueError:
        raise DatoNoValido(f"Fecha no válida: «{dia}» (formato AAAA-MM-DD).") from None
    if efectivo_contado_cent < 0 or fondo_inicial_cent < 0:
        raise DatoNoValido("El efectivo contado y el fondo no pueden ser negativos.")
    with transaccion(conn):
        if caja_cerrada(conn, dia):
            raise CajaCerrada(f"La caja del {dia} ya está cerrada.")
        if not conn.execute("SELECT 1 FROM persona WHERE id = ? AND activa = 1", (cerrado_por,)).fetchone():
            raise NoEncontrado("La persona que cierra no existe o está dada de baja.")
        r = resumen_dia(conn, dia)
        esperado = fondo_inicial_cent + r["por_forma"]["efectivo"]
        cierre = {
            "fecha": dia,
            **r,
            "fondo_inicial_cent": fondo_inicial_cent,
            "efectivo_esperado_cent": esperado,
            "efectivo_contado_cent": efectivo_contado_cent,
            "diferencia_cent": efectivo_contado_cent - esperado,
        }
        conn.execute(
            "INSERT INTO cierre_caja (fecha, tickets, total_cent, por_forma, fondo_inicial_cent,"
            " efectivo_esperado_cent, efectivo_contado_cent, diferencia_cent, cerrado_por, cerrado_en)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (dia, r["tickets"], r["cobrado_cent"], json.dumps(r["por_forma"]), fondo_inicial_cent, esperado,
             efectivo_contado_cent, cierre["diferencia_cent"], cerrado_por,
             datetime.now().isoformat(timespec="seconds")),
        )
        return cierre
