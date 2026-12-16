"""Reformas (R9, RP1): la pantalla «Hoy» de la empresa de reformas. Lo que el dueño, la oficina y el jefe de obra miran
al abrir el programa. Como «Hoy» del Taller (`hoy_taller.py`, T14): todo se calcula de lo que ya hay; no guarda nada.

**Qué enseña:**
- **Obras por estado**: las abiertas (`obras.ABIERTAS`: en presupuesto, aceptadas, en obra, paradas y terminadas sin
  cerrar), cada una con su cliente, su dirección, su jefe de obra y si va retrasada (fin previsto pasado, como en la
  lista de obras, R1).
- **Partes de hoy** (R4): los de hoy (abiertos o cerrados, con sus horas, fotos y si el cliente firmó), las obras **en
  obra** que todavía no tienen el de hoy (la misma regla que la ficha de la obra, `partes_obra.de_obra` →
  «falta_hoy») y los partes de otros días que siguen abiertos (sin cerrar no cuentan como firmados ni cambian solos).
- **Certificaciones por emitir este mes** (R3): obras que se pueden certificar (`certificacion_obra.puede_certificar`:
  con presupuesto aceptado y en obra, parada o terminada) a las que les queda algo por certificar y no tienen ninguna
  certificación vigente que llegue a este mes. Con lo certificado a origen, lo que falta y hasta qué día llega la
  última. Es un recordatorio: qué se certifica lo decide la empresa con lo ejecutado.
- **Obras con desvío** (R5, RE4): las de `coste_obra.con_desvio`, con su primer aviso.
- **Pendiente de cobrar** (R3, RE5): las facturas de certificaciones vigentes con algo por cobrar
  (`certificacion_obra.sin_cobrar`), las más antiguas primero, con los días que llevan. Las del 10 % llevan la nota
  del cobro: la Ley 37/1992, art. 91.Uno.2.10.º a), párrafo tercero, condiciona el tipo reducido a que se pague
  «mediante tarjeta de crédito o débito, transferencia bancaria, cheque nominativo o ingreso en cuentas en entidades
  de crédito» (copia del BOE en `servicios/oficios/reformas/normativa.md`). Las de inversión del sujeto pasivo (art.
  84.Uno.2.º f) van sin cuota: se cobra la base.
- **Caja**: lo cobrado hoy de facturas de obra (`caja.resumen_dia` → «facturas_obra_cobradas»), por forma de pago, y
  si la caja de hoy está cerrada.

**Quién ve qué.** El dueño y la oficina lo ven todo. El **jefe de obra** ve las obras, sus partes y los que faltan
(sus obras primero, marcadas), pero **ni importes de facturas ni de cobros** (RP1): ni certificaciones por emitir, ni
desvíos (el coste real es del dueño y la oficina, R5), ni pendiente de cobrar, ni caja. Las horas de los partes sí:
son su trabajo.

Sin norma nueva: lo único legal que se dice es la nota del cobro al 10 % y la de la inversión del sujeto pasivo, ya
leídas en el BOE (R0 y R6). Borrador sin revisión legal ni fiscal.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime

from . import caja, coste_obra, obras
from . import certificacion_obra as co
from . import partes_obra as pa

# Obras «abiertas», en el orden en que se ven en «Hoy»: primero las que tienen gente trabajando.
ORDEN = ("en_obra", "parada", "aceptada", "terminada", "presupuesto")
# Ley 37/1992, art. 91.Uno.2.10.º a), párrafo tercero (redacción del RDL 29/2026), literal.
COBRO_DEL_10 = ("tarjeta de crédito o débito, transferencia bancaria, cheque nominativo o ingreso en cuentas en"
                " entidades de crédito")
NOTA_COBRO_10 = (f"Al 10 %: se cobra con {COBRO_DEL_10} (Ley 37/1992, art. 91.Uno.2.10.º a, párrafo tercero).")
NOTA_ISP = "Inversión del sujeto pasivo: sin cuota (Ley 37/1992, art. 84.Uno.2.º f)."


def _obras(conn: sqlite3.Connection, hoy: date, persona_id: int | None) -> list[dict]:
    salida = []
    for o in obras.lista(conn, "abiertas", hoy=hoy):
        salida.append({k: o[k] for k in ("id", "numero", "nombre", "estado", "estado_texto", "tipo", "tipo_texto",
                                         "cliente", "telefono", "direccion", "codigo_postal", "municipio", "jefe",
                                         "jefe_id", "inicio", "fin_previsto", "retrasada")}
                      | {"mia": persona_id is not None and o["jefe_id"] == persona_id})
    return salida


def _partes(conn: sqlite3.Connection, hoy: date, abiertas: list[dict], persona_id: int | None) -> dict:
    dia = hoy.isoformat()
    filas = [dict(f) for f in conn.execute(
        "SELECT p.id, p.obra_id, p.fecha, p.estado, p.trabajo, p.incidencias, p.firmante_nombre, p.sin_firma_motivo,"
        " o.numero AS obra, o.nombre AS obra_nombre, o.jefe_id, pe.nombre AS hecho_por,"
        " (SELECT IFNULL(SUM(horas_dec), 0) FROM obra_parte_horas h WHERE h.parte_id = p.id) AS total_dec,"
        " (SELECT COUNT(*) FROM obra_parte_foto f WHERE f.parte_id = p.id) AS fotos"
        " FROM obra_parte p JOIN obra o ON o.id = p.obra_id JOIN persona pe ON pe.id = p.creado_por"
        " WHERE p.estado != 'anulado' AND (p.fecha = ? OR (p.estado = 'abierto' AND p.fecha < ?))"
        " ORDER BY p.fecha DESC, o.numero", (dia, dia))]
    for x in filas:
        x["estado_texto"] = pa.ESTADOS[x["estado"]]
        x["horas_texto"] = pa.horas_texto(x["total_dec"])
        x["firmado"] = bool(x["firmante_nombre"])
        x["mia"] = persona_id is not None and x["jefe_id"] == persona_id
    de_hoy = [x for x in filas if x["fecha"] == dia]
    con_parte = {x["obra_id"] for x in de_hoy}
    # La misma regla que la ficha de la obra (partes_obra.de_obra → «falta_hoy»): en obra y sin parte vivo de hoy.
    faltan = [o for o in abiertas if o["estado"] == "en_obra" and o["id"] not in con_parte]
    faltan.sort(key=lambda o: (not o["mia"], o["numero"]))
    return {"hoy": de_hoy, "faltan": faltan, "abiertos_antes": [x for x in filas if x["fecha"] < dia]}


def _por_certificar(conn: sqlite3.Connection, hoy: date) -> list[dict]:
    mes = hoy.replace(day=1).isoformat()
    salida = []
    for o in conn.execute("SELECT id, numero, nombre, estado FROM obra WHERE estado IN (?, ?, ?) ORDER BY numero",
                          co.ESTADOS_CERTIFICABLES):
        puede, _ = co.puede_certificar(conn, o["id"])
        if not puede:
            continue
        a = co.po.aceptado(conn, o["id"])
        presupuestado = sum(p["presupuestado_cent"] for p in co._partidas(conn, a["id"]))
        vig = co._vigentes(conn, o["id"])
        certificado = vig[-1]["origen_cent"] if vig else 0
        ultima = vig[-1]["periodo_hasta"] if vig else None
        if certificado >= presupuestado or (ultima and ultima >= mes):
            continue
        salida.append({"obra_id": o["id"], "numero": o["numero"], "nombre": o["nombre"], "estado": o["estado"],
                       "estado_texto": obras.ESTADOS[o["estado"]], "presupuestado_cent": presupuestado,
                       "certificado_cent": certificado, "falta_cent": presupuestado - certificado,
                       "pct": certificado * 100 // presupuestado if presupuestado else 0,
                       "certificaciones": len(vig), "ultima_hasta": ultima,
                       "inversion_sp": bool(co._isp_aplica(conn, o["id"]))})
    return salida


def _sin_cobrar(conn: sqlite3.Connection, hoy: date) -> list[dict]:
    salida = []
    for f in co.sin_cobrar(conn):
        nota = NOTA_ISP if f["inversion_sp"] else NOTA_COBRO_10 if f["tipo_iva_bp"] == co.po.REDUCIDO else None
        cliente = conn.execute(
            "SELECT TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS n, c.telefono FROM obra o JOIN cliente c"
            " ON c.id = o.cliente_id WHERE o.id = ?", (f["obra_id"],)).fetchone()
        salida.append({k: f[k] for k in ("id", "numero", "factura_id", "factura", "fecha", "total_cent",
                                         "cobrado_cent", "pendiente_cent", "tipo_iva_bp", "iva_texto",
                                         "inversion_sp", "fuera_de_condicion", "obra_id", "obra", "obra_nombre")}
                      | {"cliente": cliente["n"], "telefono": cliente["telefono"], "nota": nota,
                         "dias": (hoy - date.fromisoformat(f["fecha"][:10])).days})
    return salida


def resumen(conn: sqlite3.Connection, ahora: datetime | None = None, con_importes: bool = True,
            persona_id: int | None = None) -> dict:
    """Lo del día de la empresa de reformas. `con_importes=False` para el jefe de obra: sin certificaciones, desvíos,
    cobros ni caja. `persona_id`: quién mira, para marcar sus obras («mia») y poner primero sus partes que faltan."""
    ahora = ahora or datetime.now()
    hoy = ahora.date()
    abiertas = _obras(conn, hoy, persona_id)
    por_estado = [{"estado": e, "texto": obras.ESTADOS[e],
                   "obras": sorted((o for o in abiertas if o["estado"] == e), key=lambda o: (not o["mia"],
                                                                                         o["numero"]))}
                  for e in ORDEN]
    salida = {
        "dia": hoy.isoformat(),
        "por_estado": por_estado,
        "total_abiertas": len(abiertas),
        "en_obra": sum(1 for o in abiertas if o["estado"] == "en_obra"),
        "retrasadas": sum(1 for o in abiertas if o["retrasada"]),
        "partes": _partes(conn, hoy, abiertas, persona_id),
        "con_importes": con_importes,
    }
    if con_importes:
        pendientes = _sin_cobrar(conn, hoy)
        r = caja.resumen_dia(conn, hoy.isoformat())
        de_obra = r["facturas_obra_cobradas"]
        salida["por_certificar"] = _por_certificar(conn, hoy)
        salida["desvios"] = coste_obra.con_desvio(conn)
        salida["sin_cobrar"] = pendientes
        salida["sin_cobrar_cent"] = sum(f["pendiente_cent"] for f in pendientes)
        salida["caja"] = {"cobros": de_obra["cobros"], "obras_cent": de_obra["importe_cent"],
                          "total_cent": r["cobrado_cent"], "por_forma": r["por_forma"],
                          "cerrada": caja.caja_cerrada(conn, hoy.isoformat())}
    return salida
