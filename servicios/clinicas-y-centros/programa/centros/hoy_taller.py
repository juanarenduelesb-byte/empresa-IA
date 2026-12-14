"""Taller (T14, TP1): la pantalla «Hoy» del taller. Lo que recepción y el jefe de taller miran al abrir el programa.

**Qué enseña** (todo se calcula de las órdenes; no guarda nada):
- **Coches dentro por estado**: en recepción, esperando aceptación, en el taller, esperando piezas y listos, con las
  mismas tarjetas y avisos del tablero (`tablero_taller.py`: retraso, presupuesto que vence, sin resguardo, qué pieza
  espera, averías ocultas). Los entregados no están «dentro».
- **Entregas de hoy**: los coches con la entrega prevista hoy que aún no se han entregado (la fecha del presupuesto
  aceptado, RD 1457/1986, art. 14.2.f: «La fecha prevista de entrega del vehículo ya reparado, a partir de la
  aceptación del presupuesto», o la del resguardo, art. 14.7.1.e: «Fecha prevista de entrega, bien del presupuesto
  solicitado, bien del vehículo reparado»), y los ya entregados hoy.
- **Averías ocultas**: las que aún no se han avisado, con la cuenta atrás de las 48 horas (art. 14.6: «deberán ser
  puestos en conocimiento del usuario en el plazo máximo de cuarenta y ocho horas, con expresión de su importe»), y
  las avisadas que esperan la respuesta del cliente («solamente previa conformidad expresa del mismo podrá
  realizarse la reparación»). Las más urgentes, primero.
- **Pendiente de cobrar**: las facturas del taller vigentes con algo por cobrar (`factura_taller.sin_cobrar`, T13),
  separando lo que debe el cliente de lo que debe una aseguradora (T12).
- **Caja**: lo cobrado hoy, sumando los tickets y los cobros de facturas del taller (antes «Cobrado hoy» solo
  contaba tickets: lo apuntó T13).

**Quién ve qué.** Recepción y el jefe de taller lo ven todo. El mecánico ve los coches y las averías ocultas sin
nombres de clientes ni importes (como en «Mi trabajo», T7): ni pendiente de cobrar ni caja.

Borrador sin revisión legal.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from . import caja, factura_taller, ocultas_taller, tablero_taller

DENTRO = ("recepcion", "esperando_aceptacion", "en_taller", "esperando_piezas", "listo")


def _ocultas(conn: sqlite3.Connection, ahora: datetime, con_importes: bool) -> list[dict]:
    salida = []
    for a in conn.execute(
            "SELECT a.*, o.numero, v.matricula, v.marca, v.modelo FROM averia_oculta a"
            " JOIN orden o ON o.id = a.orden_id JOIN vehiculo v ON v.id = o.vehiculo_id"
            " WHERE a.estado IN ('detectada', 'avisada') AND o.estado NOT IN ('entregado', 'anulada')"
            " ORDER BY a.detectada_en, a.id"):
        p = ocultas_taller.plazo(a, ahora)
        d = {"id": a["id"], "orden_id": a["orden_id"], "numero": a["numero"], "matricula": a["matricula"],
             "coche": f"{a['marca']} {a['modelo']}".strip(), "descripcion": a["descripcion"], "estado": a["estado"],
             "estado_texto": ocultas_taller.ESTADOS[a["estado"]], "detectada_en": a["detectada_en"], **p}
        if con_importes:
            d["importe_cent"] = a["importe_cent"]
        salida.append(d)
    # Sin avisar primero y, entre ellas, la que menos tiempo tiene; después las que esperan respuesta.
    salida.sort(key=lambda x: (x["estado"] != "detectada", x["minutos_quedan"] if x["minutos_quedan"] is not None
                               else 0, x["detectada_en"]))
    return salida


def resumen(conn: sqlite3.Connection, ahora: datetime | None = None, con_importes: bool = True) -> dict:
    """Lo del día del taller. `con_importes=False` para el mecánico: sin clientes, importes, cobros ni caja."""
    ahora = ahora or datetime.now()
    hoy = ahora.date().isoformat()
    t = tablero_taller.tablero(conn, ahora, dias_entregados=0, pantalla=not con_importes)
    por_estado = {c["estado"]: c for c in t["columnas"]}
    dentro = [{"estado": k, "texto": por_estado[k]["texto"], "coches": por_estado[k]["coches"]} for k in DENTRO]
    coches = [x for c in dentro for x in c["coches"]]
    entregas = sorted((x for x in coches if x["entrega_prevista"] == hoy),
                      key=lambda x: (x["estado"] != "listo", x["numero"]))
    entregados = por_estado["entregado"]["coches"]  # con dias_entregados=0, solo los de hoy
    salida = {
        "dia": hoy,
        "dentro": dentro,
        "total_dentro": len(coches),
        "con_retraso": sum(1 for x in coches if x["retraso_dias"]),
        "entregas_hoy": entregas,
        "entregados_hoy": entregados,
        "ocultas": _ocultas(conn, ahora, con_importes),
        "con_importes": con_importes,
    }
    if con_importes:
        pendientes = factura_taller.sin_cobrar(conn)
        r = caja.resumen_dia(conn, hoy)
        de_taller = r["facturas_taller_cobradas"]
        salida["sin_cobrar"] = pendientes
        salida["sin_cobrar_cliente_cent"] = sum(f["pendiente_cent"] for f in pendientes if f["para"] == "cliente")
        salida["sin_cobrar_aseguradora_cent"] = sum(f["pendiente_cent"] for f in pendientes
                                                    if f["para"] == "aseguradora")
        salida["caja"] = {
            "tickets": r["tickets"], "tickets_cent": r["total_cent"], "facturas_cobros": de_taller["cobros"],
            "facturas_cent": de_taller["importe_cent"], "total_cent": r["total_cent"] + de_taller["importe_cent"],
            "por_forma": r["por_forma"], "cerrada": caja.caja_cerrada(conn, hoy),
        }
    return salida
