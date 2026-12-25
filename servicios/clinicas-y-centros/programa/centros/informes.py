"""Informes del centro (C3, N19): cuánto se ha facturado y cómo, para dirección.

Todo sale de lo que ya guarda el programa, sin tablas nuevas:
- Facturación: lo cobrado en caja (tickets no anulados), con IVA incluido, por día (o por mes si el periodo pasa
  de un trimestre), por profesional (quien hizo el servicio o vendió el producto en cada línea) y por servicio.
  Las sesiones de bono gastadas valen 0 € en su ticket (el dinero entró al vender el bono): cuentan como veces
  hechas, no como facturación.
- Ticket medio: lo cobrado entre los tickets con importe (los de solo gastar una sesión de bono no cuentan).
- Ocupación: minutos con cita (sin contar las anuladas ni las de «no vino») sobre los minutos que cada persona
  tiene abiertos en su horario (el suyo cruzado con el del centro, sin festivos ni ausencias).
- Clientes atendidos: los que tienen una cita hecha o un ticket en el periodo. Nuevos, los que vienen por primera
  vez (su primera cita hecha o su primer ticket cae dentro); recurrentes, el resto.
- Bonos: vendidos en el periodo (sin los anulados) y sesiones gastadas.
- Comparación con el periodo anterior de la misma duración.
- Reformas (R11, F2 de la auditoría R10): una obra no se cobra en caja, se factura por certificación. «Facturado»
  suma también las facturas de las certificaciones de obra por su fecha de expedición, con IVA (las de inversión del
  sujeto pasivo, sin cuota: Ley 37/1992, art. 84.Uno.2.º f) y restando sus rectificativas. El ticket medio sigue
  siendo solo de los tickets. En los demás perfiles no hay certificaciones y no cambia nada.
- Alojamientos (A11, F2 de la auditoría A10): una estancia no se cobra en caja, se factura desde su reserva
  (`alojamientos_factura.py`, A7). «Facturado» suma también las facturas de estancia por su fecha de expedición, con
  IVA y restando sus rectificativas, y hay una **ocupación de las unidades**: noches ocupadas por reservas confirmadas
  sobre las noches posibles (unidades de alta hoy por días del periodo; una unidad dada de alta a mitad cuenta el
  periodo entero). Sin estancias ni unidades no cambia nada.
- Taller y Fit (repaso del 24/12): una reparación se factura desde su orden y la cuota de un socio, en su recibo del
  mes. «Facturado» suma también esas facturas por su fecha, con IVA y restando sus rectificativas. «Por profesional»
  y «Servicios» siguen saliendo solo de los tickets.

Referencia (sin copiar textos ni diseño): los informes de resumen de ventas, de periodo y de clientes de Fresha
(https://www.fresha.com/help-center/knowledge-base/reports/614-reporting-and-analytics-overview) y las
estadísticas de Booksy (https://biz.booksy.com/en-za/features/stats-and-reports).
"""

from __future__ import annotations

import csv
import io
import sqlite3
from datetime import date, timedelta

from .agenda import a_fecha, tramos_del_dia
from .errores import DatoNoValido
from .exportar import _texto as texto_csv

MAX_DIAS = 400  # algo más de un año
MAX_DIAS_POR_DIA = 93  # hasta un trimestre, la gráfica va por días; si no, por meses
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
TABLAS_CSV = ("dias", "profesionales", "servicios", "productos", "ocupacion")


def _fechas(desde: str, hasta: str) -> tuple[date, date]:
    try:
        d, h = date.fromisoformat(desde), date.fromisoformat(hasta)
    except (TypeError, ValueError):
        raise DatoNoValido("Las fechas van en formato AAAA-MM-DD.") from None
    if h < d:
        raise DatoNoValido("La fecha final es anterior a la inicial.")
    if (h - d).days >= MAX_DIAS:
        raise DatoNoValido("El periodo de un informe es de un año como mucho.")
    return d, h


# R11 (F2): las facturas de las certificaciones de obra y sus rectificativas (Reformas).
FACTURAS_OBRA = ("(f.id IN (SELECT factura_id FROM obra_certificacion)"
                 " OR f.rectifica_id IN (SELECT factura_id FROM obra_certificacion))")


def facturas_obra(conn: sqlite3.Connection, d: str, h: str) -> dict[str, tuple[int, int]]:
    """Por día: total con IVA de las facturas de certificaciones de obra (las rectificativas restan) y cuántas
    certificaciones se facturaron (sin contar las rectificativas)."""
    return {f["dia"]: (f["total"], f["n"]) for f in conn.execute(
        "SELECT substr(f.fecha, 1, 10) AS dia, SUM(f.total_cent) AS total, SUM(f.rectifica_id IS NULL) AS n"
        f" FROM factura f WHERE {FACTURAS_OBRA} AND substr(f.fecha, 1, 10) BETWEEN ? AND ? GROUP BY dia",  # noqa: S608
        (d, h))}


# A11 (F2 de la auditoría A10): las facturas de estancia y sus rectificativas (Alojamientos). La misma condición que
# `alojamientos_factura.FACTURAS_ESTANCIA` (impuestos): se repite aquí para no importar el módulo del perfil.
FACTURAS_ESTANCIA = ("(f.id IN (SELECT factura_id FROM reserva_factura)"
                     " OR f.rectifica_id IN (SELECT factura_id FROM reserva_factura))")


def facturas_estancia(conn: sqlite3.Connection, d: str, h: str) -> dict[str, tuple[int, int]]:
    """Por día: total con IVA de las facturas de estancia (las rectificativas restan) y cuántas estancias se
    facturaron (sin contar las rectificativas)."""
    return {f["dia"]: (f["total"], f["n"]) for f in conn.execute(
        "SELECT substr(f.fecha, 1, 10) AS dia, SUM(f.total_cent) AS total, SUM(f.rectifica_id IS NULL) AS n"
        f" FROM factura f WHERE {FACTURAS_ESTANCIA} AND substr(f.fecha, 1, 10) BETWEEN ? AND ? GROUP BY dia",  # noqa: S608
        (d, h))}


# K3: las facturas de coches y sus rectificativas (Concesionario). La misma condición que `venta_coches.FACTURAS_COCHE`.
FACTURAS_COCHE = ("(f.id IN (SELECT factura_id FROM coche_venta)"
                  " OR f.rectifica_id IN (SELECT factura_id FROM coche_venta))")


def facturas_coche(conn: sqlite3.Connection, d: str, h: str) -> dict[str, tuple[int, int]]:
    """Por día: total de las facturas de coches (las rectificativas restan) y cuántos coches se facturaron."""
    return {f["dia"]: (f["total"], f["n"]) for f in conn.execute(
        "SELECT substr(f.fecha, 1, 10) AS dia, SUM(f.total_cent) AS total, SUM(f.rectifica_id IS NULL) AS n"
        f" FROM factura f WHERE {FACTURAS_COCHE} AND substr(f.fecha, 1, 10) BETWEEN ? AND ? GROUP BY dia",  # noqa: S608
        (d, h))}


# Repaso del 24/12/2026: las facturas de las órdenes del Taller y las de las cuotas de Fit no salen de un ticket y no se
# contaban. Con sus rectificativas; las que cuelgan de un ticket ya están contadas en él.
FACTURAS_ORDEN = ("(f.ticket_id IS NULL AND (f.id IN (SELECT factura_id FROM orden_factura)"
                  " OR f.rectifica_id IN (SELECT factura_id FROM orden_factura)))")
FACTURAS_CUOTA = ("(f.ticket_id IS NULL AND (f.id IN (SELECT factura_id FROM recibo)"
                  " OR f.rectifica_id IN (SELECT factura_id FROM recibo)))")


def facturas_orden_y_cuota(conn: sqlite3.Connection, d: str, h: str) -> dict[str, tuple[int, int]]:
    """Por día: total con IVA de las facturas de órdenes y de cuotas (las rectificativas restan) y cuántas."""
    return {f["dia"]: (f["total"], f["n"]) for f in conn.execute(
        "SELECT substr(f.fecha, 1, 10) AS dia, SUM(f.total_cent) AS total, SUM(f.rectifica_id IS NULL) AS n"
        f" FROM factura f WHERE ({FACTURAS_ORDEN} OR {FACTURAS_CUOTA})"  # noqa: S608
        " AND substr(f.fecha, 1, 10) BETWEEN ? AND ? GROUP BY dia", (d, h))}


def ocupacion_unidades(conn: sqlite3.Connection, d: date, h: date) -> dict | None:
    """A11 (F2): noches ocupadas (reservas confirmadas) sobre noches posibles, por unidad de alta y en total. Las
    noches son las de los días `d` a `h` (la noche del día `h` cuenta). None si no hay unidades (no es alojamiento)."""
    unidades = conn.execute("SELECT id, nombre FROM unidad WHERE baja_fecha IS NULL ORDER BY nombre").fetchall()
    if not unidades:
        return None
    fin = h + timedelta(days=1)
    dias = (fin - d).days
    por_unidad = []
    for u in unidades:
        ocupadas = sum(
            (min(date.fromisoformat(r["salida"]), fin) - max(date.fromisoformat(r["llegada"]), d)).days
            for r in conn.execute("SELECT llegada, salida FROM reserva WHERE unidad_id = ? AND estado = 'confirmada'"
                                  " AND llegada < ? AND salida > ?", (u["id"], fin.isoformat(), d.isoformat())))
        por_unidad.append({"unidad_id": u["id"], "unidad": u["nombre"], "noches_ocupadas": ocupadas,
                           "noches_posibles": dias, "ocupacion_pct": round(100 * ocupadas / dias)})
    ocupadas = sum(u["noches_ocupadas"] for u in por_unidad)
    posibles = dias * len(por_unidad)
    return {"noches_ocupadas": ocupadas, "noches_posibles": posibles, "ocupacion_pct": round(100 * ocupadas / posibles),
            "unidades": por_unidad}


def _totales(conn: sqlite3.Connection, d: str, h: str) -> dict:
    obra = facturas_obra(conn, d, h)
    obra_total, obra_n = sum(v[0] for v in obra.values()), sum(v[1] for v in obra.values())
    est = facturas_estancia(conn, d, h)
    est_total, est_n = sum(v[0] for v in est.values()), sum(v[1] for v in est.values())
    coc = facturas_coche(conn, d, h)
    coc_total, coc_n = sum(v[0] for v in coc.values()), sum(v[1] for v in coc.values())
    otras = facturas_orden_y_cuota(conn, d, h)
    otras_total, otras_n = sum(v[0] for v in otras.values()), sum(v[1] for v in otras.values())
    f = conn.execute(
        "SELECT COUNT(*) AS tickets, COALESCE(SUM(total_cent), 0) AS total,"
        " COALESCE(SUM(CASE WHEN total_cent > 0 THEN 1 END), 0) AS con_importe"
        " FROM ticket WHERE anulado = 0 AND substr(fecha, 1, 10) BETWEEN ? AND ?", (d, h)).fetchone()
    return {"total_cent": f["total"] + obra_total + est_total + coc_total + otras_total, "tickets": f["con_importe"],
            "ticket_medio_cent": (f["total"] + f["con_importe"] // 2) // f["con_importe"] if f["con_importe"] else 0,
            "certificaciones": obra_n, "certificaciones_cent": obra_total,
            "estancias": est_n, "estancias_cent": est_total,
            **({"facturas_aparte": otras_n, "facturas_aparte_cent": otras_total} if otras else {}),
            **({"coches": coc_n, "coches_cent": coc_total} if coc else {})}  # solo si se vendió alguno


def _serie(conn: sqlite3.Connection, d: date, h: date) -> dict:
    por_dia = {f["dia"]: (f["total"], f["n"]) for f in conn.execute(
        "SELECT substr(fecha, 1, 10) AS dia, SUM(total_cent) AS total, SUM(total_cent > 0) AS n FROM ticket"
        " WHERE anulado = 0 AND substr(fecha, 1, 10) BETWEEN ? AND ? GROUP BY dia", (d.isoformat(), h.isoformat()))}
    for fuente in (facturas_obra, facturas_estancia, facturas_coche, facturas_orden_y_cuota):
        for dia, (total, _n) in fuente(conn, d.isoformat(), h.isoformat()).items():
            t, n = por_dia.get(dia, (0, 0))
            por_dia[dia] = (t + total, n)
    if (h - d).days < MAX_DIAS_POR_DIA:
        puntos = []
        dia = d
        while dia <= h:
            total, n = por_dia.get(dia.isoformat(), (0, 0))
            puntos.append({"clave": dia.isoformat(), "total_cent": total, "tickets": n})
            dia += timedelta(days=1)
        return {"por": "dia", "puntos": puntos}
    meses: dict[str, list[int]] = {}
    dia = d
    while dia <= h:
        clave = dia.isoformat()[:7]
        total, n = por_dia.get(dia.isoformat(), (0, 0))
        m = meses.setdefault(clave, [0, 0])
        m[0] += total
        m[1] += n
        dia += timedelta(days=1)
    return {"por": "mes", "puntos": [{"clave": k, "total_cent": v[0], "tickets": v[1]} for k, v in meses.items()]}


def _por_profesional(conn: sqlite3.Connection, d: str, h: str) -> list[dict]:
    filas = {}
    for f in conn.execute(
            "SELECT l.persona_id, IFNULL(p.nombre, 'Sin profesional') AS nombre,"
            " SUM(CASE WHEN l.tipo = 'producto' THEN 0 ELSE l.total_cent END) AS servicios,"
            " SUM(CASE WHEN l.tipo = 'producto' THEN l.total_cent ELSE 0 END) AS productos"
            " FROM linea_ticket l JOIN ticket t ON t.id = l.ticket_id LEFT JOIN persona p ON p.id = l.persona_id"
            " WHERE t.anulado = 0 AND substr(t.fecha, 1, 10) BETWEEN ? AND ? GROUP BY l.persona_id", (d, h)):
        filas[f["persona_id"]] = {"persona_id": f["persona_id"], "persona": f["nombre"],
                                  "servicios_cent": f["servicios"], "productos_cent": f["productos"], "citas_hechas": 0}
    for f in conn.execute(
            "SELECT c.persona_id, p.nombre, COUNT(*) AS n FROM cita c JOIN persona p ON p.id = c.persona_id"
            " WHERE c.estado = 'hecha' AND substr(c.inicio, 1, 10) BETWEEN ? AND ? GROUP BY c.persona_id", (d, h)):
        r = filas.setdefault(f["persona_id"], {"persona_id": f["persona_id"], "persona": f["nombre"],
                                               "servicios_cent": 0, "productos_cent": 0, "citas_hechas": 0})
        r["citas_hechas"] = f["n"]
    for r in filas.values():
        r["total_cent"] = r["servicios_cent"] + r["productos_cent"]
    return sorted(filas.values(), key=lambda r: (-r["total_cent"], r["persona"]))


def _por_servicio(conn: sqlite3.Connection, d: str, h: str) -> list[dict]:
    """Servicios hechos y cobrados: veces (también con sesión de bono) e importe; los bonos vendidos, aparte."""
    return [dict(f) for f in conn.execute(
        "SELECT l.ref_id AS servicio_id, s.nombre AS servicio, SUM(l.cantidad) AS veces,"
        " SUM(CASE WHEN l.bono_id IS NOT NULL THEN l.cantidad ELSE 0 END) AS con_bono,"
        " SUM(l.total_cent) AS total_cent"
        " FROM linea_ticket l JOIN ticket t ON t.id = l.ticket_id JOIN servicio s ON s.id = l.ref_id"
        " WHERE t.anulado = 0 AND l.tipo = 'servicio' AND substr(t.fecha, 1, 10) BETWEEN ? AND ?"
        " GROUP BY l.ref_id ORDER BY total_cent DESC, veces DESC, servicio", (d, h))]


def _por_producto(conn: sqlite3.Connection, d: str, h: str) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT l.ref_id AS producto_id, pr.nombre AS producto, SUM(l.cantidad) AS unidades,"
        " SUM(l.total_cent) AS total_cent"
        " FROM linea_ticket l JOIN ticket t ON t.id = l.ticket_id JOIN producto pr ON pr.id = l.ref_id"
        " WHERE t.anulado = 0 AND l.tipo = 'producto' AND substr(t.fecha, 1, 10) BETWEEN ? AND ?"
        " GROUP BY l.ref_id ORDER BY total_cent DESC, producto", (d, h))]


def _ocupacion(conn: sqlite3.Connection, d: date, h: date) -> list[dict]:
    personas = conn.execute("SELECT id, nombre FROM persona WHERE tiene_agenda = 1 AND activa = 1 ORDER BY nombre"
                            ).fetchall()
    salida = []
    for p in personas:
        abiertos, ocupados = 0, 0
        tramos_por_dia = {}
        dia = d
        while dia <= h:
            tramos = tramos_del_dia(conn, dia, p["id"])
            tramos_por_dia[dia.isoformat()] = tramos
            abiertos += sum(int((b - a).total_seconds() // 60) for a, b in tramos)
            dia += timedelta(days=1)
        for c in conn.execute(
                "SELECT inicio, fin FROM cita WHERE persona_id = ? AND estado NOT IN ('anulada', 'no_vino')"
                " AND substr(inicio, 1, 10) BETWEEN ? AND ?", (p["id"], d.isoformat(), h.isoformat())):
            ini, fin = a_fecha(c["inicio"]), a_fecha(c["fin"])
            # Solo cuenta lo que cae dentro de su horario (una cita forzada fuera de hora no sube del 100 %).
            for a, b in tramos_por_dia.get(c["inicio"][:10], []):
                x, y = max(a, ini), min(b, fin)
                if x < y:
                    ocupados += int((y - x).total_seconds() // 60)
        no_vino = conn.execute(
            "SELECT COUNT(*) FROM cita WHERE persona_id = ? AND estado = 'no_vino'"
            " AND substr(inicio, 1, 10) BETWEEN ? AND ?", (p["id"], d.isoformat(), h.isoformat())).fetchone()[0]
        if abiertos == 0 and ocupados == 0:
            continue
        salida.append({"persona_id": p["id"], "persona": p["nombre"], "minutos_abiertos": abiertos,
                       "minutos_ocupados": ocupados, "no_vino": no_vino,
                       "ocupacion_pct": round(100 * ocupados / abiertos) if abiertos else 0})
    return salida


def _clientes(conn: sqlite3.Connection, d: str, h: str) -> dict:
    visitas = ("SELECT cliente_id, substr(inicio, 1, 10) AS dia FROM cita WHERE estado = 'hecha'"
               " UNION ALL SELECT cliente_id, substr(fecha, 1, 10) FROM ticket"
               " WHERE anulado = 0 AND cliente_id IS NOT NULL")
    f = conn.execute(
        f"WITH v AS ({visitas}), primera AS (SELECT cliente_id, MIN(dia) AS dia FROM v GROUP BY cliente_id),"
        " atendidos AS (SELECT DISTINCT cliente_id FROM v WHERE dia BETWEEN ? AND ?)"
        " SELECT COUNT(*) AS atendidos,"
        " COALESCE(SUM(CASE WHEN p.dia BETWEEN ? AND ? THEN 1 END), 0) AS nuevos"
        " FROM atendidos a JOIN primera p ON p.cliente_id = a.cliente_id", (d, h, d, h)).fetchone()  # noqa: S608
    altas = conn.execute("SELECT COUNT(*) FROM cliente WHERE substr(creado, 1, 10) BETWEEN ? AND ?",
                         (d, h)).fetchone()[0]
    return {"atendidos": f["atendidos"], "nuevos": f["nuevos"], "recurrentes": f["atendidos"] - f["nuevos"],
            "fichas_nuevas": altas}


def _bonos(conn: sqlite3.Connection, d: str, h: str) -> dict:
    v = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(precio_cent), 0) AS total, COALESCE(SUM(sesiones_total), 0)"
                     " AS sesiones FROM bono b WHERE anulado = 0 AND vendido BETWEEN ? AND ? AND EXISTS (SELECT 1 FROM"
                     " linea_ticket l WHERE l.bono_id = b.id AND l.tipo = 'bono')", (d, h)).fetchone()
    gastadas = conn.execute(
        "SELECT COUNT(*) FROM bono_uso u JOIN bono b ON b.id = u.bono_id"
        " WHERE b.anulado = 0 AND substr(u.fecha, 1, 10) BETWEEN ? AND ?", (d, h)).fetchone()[0]
    pendientes = conn.execute(
        "SELECT COALESCE(SUM(sesiones_total - sesiones_usadas), 0) FROM bono WHERE anulado = 0"
        " AND (caduca IS NULL OR caduca >= ?)", (h,)).fetchone()[0]
    return {"vendidos": v["n"], "vendidos_cent": v["total"], "sesiones_vendidas": v["sesiones"],
            "sesiones_gastadas": gastadas, "sesiones_pendientes": pendientes}


def _variacion(actual: int, anterior: int) -> int | None:
    return None if anterior == 0 else round(100 * (actual - anterior) / anterior)


def resumen(conn: sqlite3.Connection, desde: str, hasta: str) -> dict:
    d, h = _fechas(desde, hasta)
    di, hi = d.isoformat(), h.isoformat()
    dias = (h - d).days + 1
    ant_h = d - timedelta(days=1)
    ant_d = ant_h - timedelta(days=dias - 1)
    tot = _totales(conn, di, hi)
    ant = _totales(conn, ant_d.isoformat(), ant_h.isoformat())
    for clave in ("certificaciones", "certificaciones_cent"):  # R11: el periodo anterior, con lo de siempre
        ant.pop(clave)
    est_ant = ant.pop("estancias_cent"), ant.pop("estancias")
    ocupacion = _ocupacion(conn, d, h)
    abiertos = sum(o["minutos_abiertos"] for o in ocupacion)
    ocupados = sum(o["minutos_ocupados"] for o in ocupacion)
    clientes = _clientes(conn, di, hi)
    clientes_ant = _clientes(conn, ant_d.isoformat(), ant_h.isoformat())
    return {
        "desde": di, "hasta": hi, "dias": dias,
        "anterior": {"desde": ant_d.isoformat(), "hasta": ant_h.isoformat(), **ant,
                     "clientes": clientes_ant["atendidos"]},
        **tot,
        "variacion_total_pct": _variacion(tot["total_cent"], ant["total_cent"]),
        "variacion_ticket_pct": _variacion(tot["ticket_medio_cent"], ant["ticket_medio_cent"]),
        "variacion_clientes_pct": _variacion(clientes["atendidos"], clientes_ant["atendidos"]),
        "serie": _serie(conn, d, h),
        "profesionales": _por_profesional(conn, di, hi),
        "servicios": _por_servicio(conn, di, hi),
        "productos": _por_producto(conn, di, hi),
        "ocupacion": ocupacion,
        "ocupacion_pct": round(100 * ocupados / abiertos) if abiertos else None,
        "clientes": clientes,
        "bonos": _bonos(conn, di, hi),
        # A11 (F2): en un alojamiento, la ocupación es de las unidades, no de la agenda (None si no hay unidades).
        "ocupacion_unidades": ocupacion_unidades(conn, d, h),
        "variacion_estancias_pct": _variacion(tot["estancias_cent"], est_ant[0]),
    }


def _euros(cent: int) -> str:
    signo = "-" if cent < 0 else ""
    return f"{signo}{abs(cent) // 100},{abs(cent) % 100:02d}"


def _fecha(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}" if len(iso) == 10 else f"{MESES[int(iso[5:7]) - 1]} {iso[:4]}"


def informe_csv(conn: sqlite3.Connection, desde: str, hasta: str, tabla: str) -> str:
    """Una tabla del informe en CSV para la hoja de cálculo (separado por «;», coma decimal)."""
    if tabla not in TABLAS_CSV:
        raise DatoNoValido(f"Tabla desconocida: «{tabla}».")
    r = resumen(conn, desde, hasta)
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    if tabla == "dias":
        w.writerow(["Día" if r["serie"]["por"] == "dia" else "Mes", "Tickets", "Facturado (IVA incluido)"])
        for p in r["serie"]["puntos"]:
            w.writerow([_fecha(p["clave"]), p["tickets"], _euros(p["total_cent"])])
    elif tabla == "profesionales":
        w.writerow(["Persona", "Citas hechas", "Servicios", "Producto", "Total"])
        for p in r["profesionales"]:
            w.writerow([texto_csv(p["persona"]), p["citas_hechas"], _euros(p["servicios_cent"]),
                        _euros(p["productos_cent"]), _euros(p["total_cent"])])
    elif tabla == "servicios":
        w.writerow(["Servicio", "Veces", "De ellas con bono", "Facturado"])
        for s in r["servicios"]:
            w.writerow([texto_csv(s["servicio"]), s["veces"], s["con_bono"], _euros(s["total_cent"])])
    elif tabla == "productos":
        w.writerow(["Producto", "Unidades", "Facturado"])
        for p in r["productos"]:
            w.writerow([texto_csv(p["producto"]), p["unidades"], _euros(p["total_cent"])])
    else:
        w.writerow(["Persona", "Horas abiertas", "Horas con cita", "Ocupación (%)", "No vino"])
        for o in r["ocupacion"]:
            w.writerow([texto_csv(o["persona"]), f"{o['minutos_abiertos'] / 60:.1f}".replace(".", ","),
                        f"{o['minutos_ocupados'] / 60:.1f}".replace(".", ","), o["ocupacion_pct"], o["no_vino"]])
    return salida.getvalue()
