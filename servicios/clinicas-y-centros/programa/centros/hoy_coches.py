"""Concesionario (K5, 22/12/2026; CP1 de `servicios/oficios/TERMINADO.md`): la pantalla «Hoy» de la compraventa, por
rol. Como «Hoy» del Taller, de Reformas y de Alojamientos: todo se calcula de lo que ya hay en el stock (`coches.py`),
la mesa de compra (`mesa_coches.py`) y las ventas (`venta_coches.py`); **no guarda nada ni envía nada**.

**Qué enseña:**
- **Lotes por decidir** (dueño y administración): los que siguen abiertos, por la hora en que cierran, con su puja
  máxima; los que ya cerraron sin que nadie apunte qué pasó, aparte.
- **Coches parados** (`coches.PARADO_DIAS`), los que **se acercan al año** para venderse o ya lo han pasado, y **lo que
  hay metido en el stock** (dueño y administración).
- **Papeles que faltan** en los coches preparados, a la venta o reservados, y las ITV que caducan pronto.
- **Señales**: los coches reservados, hasta cuándo, y los que tienen la fecha pasada.
- **Entregas pendientes**: vendidos con factura en vigor y sin entregar, con lo que falta por cobrar.
- **Arreglos en garantía** abiertos, y dinero **por devolver** (señales y ventas anuladas ya cobradas).

**Quién ve qué.** El comercial (`profesional`) ve el stock con su precio, las señales, las entregas y los arreglos en
garantía. **Ni compra, ni gastos, ni margen, ni lotes, ni lo que hay metido en el stock, ni la caja** (lo mismo que en
`coches.sin_costes`). Los papeles, solo que faltan, sin sus archivos.

Normas: ninguna nueva. El año para vender y la garantía están citados en `coches.py` y `venta_coches.py`.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from . import coches, lotes_coches, mesa_coches, venta_coches

CON_PAPELES = ("preparacion", "a_la_venta", "reservado")  # el que viene de camino aún no los trae
_COCHE = ("id", "referencia", "matricula", "marca", "modelo", "version", "estado", "estado_texto", "precio_cent",
          "dias_en_stock")


def _coche(c: dict) -> dict:
    """Lo que cualquiera de los tres roles puede ver de un coche en una línea."""
    return {k: c[k] for k in _COCHE}


def _lotes(conn: sqlite3.Connection, ahora: datetime) -> dict:
    por_decidir, sin_resultado = [], []
    encajan = {x["id"] for x in lotes_coches.que_encajan(conn, ahora)}
    for x in mesa_coches.lista(conn, "abiertos", ahora):
        fila = {**{k: x[k] for k in ("id", "origen", "numero", "marca", "modelo", "version", "km", "cierra", "estado",
                                     "estado_texto", "salida_cent", "puja_maxima_cent", "fuera_de_precio")},
                "encaja": x["id"] in encajan,
                "pujado_cent": x["ultimo_calculo"]["puja_cent"]
                if x["estado"] == "pujado" and x["ultimo_calculo"] else None}
        (sin_resultado if x["cerrado"] else por_decidir).append(fila)
    return {"por_decidir": por_decidir, "sin_resultado": sin_resultado}


def _vendidos(conn: sqlite3.Connection, ahora: datetime) -> tuple[list[dict], list[dict], list[dict]]:
    """Entregas pendientes, entregados con dinero por cobrar y arreglos en garantía abiertos."""
    entregas, por_cobrar, arreglos = [], [], []
    for f in conn.execute("SELECT DISTINCT coche_id FROM coche_venta ORDER BY coche_id"):
        c = conn.execute("SELECT * FROM coche WHERE id = ?", (f["coche_id"],)).fetchone()
        v = venta_coches.de_coche(conn, c["id"], ahora.date())["venta"]
        if not v:
            continue
        fila = {"id": c["id"], "referencia": c["referencia"], "matricula": c["matricula"], "marca": c["marca"],
                "modelo": c["modelo"], "cliente": v["cliente"], "telefono": v["telefono"], "factura": v["factura"],
                "fecha": v["fecha"], "falta_cent": v["falta_cent"]}
        if not v["entrega"]:
            entregas.append(fila)
        elif v["falta_cent"] > 0:
            por_cobrar.append(fila)
        if v["garantia"] and v["garantia"]["en_arreglo"]:
            caso = next(x for x in v["garantia"]["casos"] if x["devuelto"] is None)
            arreglos.append({**fila, "aviso": caso["aviso"], "recibido": caso["recibido"]})
    entregas.sort(key=lambda x: (x["fecha"], x["id"]))
    return entregas, por_cobrar, arreglos


def _por_devolver(conn: sqlite3.Connection, ahora: datetime) -> list[dict]:
    salida = []
    for f in conn.execute("SELECT DISTINCT x.coche_id, c.referencia, c.marca, c.modelo FROM coche_cobro x JOIN coche c"
                          " ON c.id = x.coche_id ORDER BY x.coche_id"):
        for d in venta_coches.de_coche(conn, f["coche_id"], ahora.date())["por_devolver"]:
            falta = d["importe_cent"] - d["retenido_cent"]
            if falta <= 0:  # la señal que la casa se quedó al anular la reserva no se debe
                continue
            salida.append({"id": f["coche_id"], "referencia": f["referencia"], "marca": f["marca"],
                           "modelo": f["modelo"], "cliente": d["cliente"], "importe_cent": falta})
    return salida


def resumen(conn: sqlite3.Connection, ahora: datetime, con_importes: bool) -> dict:
    """`con_importes`: el dueño y administración. Sin ellos, lo del comercial."""
    stock = coches.lista(conn, "stock", hoy=ahora.date())
    entregas, por_cobrar, arreglos = _vendidos(conn, ahora)
    senales = []
    for c in stock:
        r = venta_coches.reserva_viva(conn, c["id"])
        if r:
            cl = conn.execute("SELECT TRIM(nombre || ' ' || IFNULL(apellidos, '')) AS n, telefono FROM cliente"
                              " WHERE id = ?", (r["cliente_id"],)).fetchone()
            senales.append({**_coche(c), "cliente": cl["n"], "telefono": cl["telefono"], "hasta": r["hasta"],
                            "senal_cent": r["senal_cent"], "acordado_cent": r["precio_cent"],
                            "vencida": r["hasta"] < ahora.date().isoformat()})
    senales.sort(key=lambda x: x["hasta"])
    papeles = []
    for c in stock:
        itv = next((p for p in c["papeles"]["lista"] if p["estado"] == "pronto"), None)
        if c["estado"] in CON_PAPELES and (c["papeles"]["faltan"] or itv):
            papeles.append({**_coche(c), "faltan": c["papeles"]["faltan"], "caduca": itv["caduca"] if itv else None})
    papeles.sort(key=lambda x: (x["estado"] != "reservado", x["estado"] != "a_la_venta"))  # lo más cerca de salir
    salida = {
        "con_importes": con_importes,
        "por_estado": [{"estado": e, "texto": t, "n": sum(1 for c in stock if c["estado"] == e)}
                       for e, t in coches.ESTADOS.items() if e in coches.EN_STOCK],
        "a_la_venta": [_coche(c) for c in stock if c["estado"] == "a_la_venta"],
        "sin_precio": sum(1 for c in stock if c["precio_cent"] is None),
        "senales": senales, "entregas": entregas, "garantias": arreglos, "papeles": papeles,
    }
    if con_importes:
        salida.update({
            **{f"lotes_{k}": v for k, v in _lotes(conn, ahora).items()},
            "sin_reglas": mesa_coches.reglas(conn) is None,
            "stock": coches.resumen_stock(stock),
            "parado_dias": coches.PARADO_DIAS,
            "parados": [{**_coche(c), "coste_cent": c["coste_cent"],
                         "margen_cent": c["resultado"]["margen_neto_cent"] if c["resultado"] else None}
                        for c in stock if c["parado"]],
            "anio": [{**_coche(c), "limite": c["anio"]["limite"], "dias": c["anio"]["dias"],
                      "situacion": c["anio"]["estado"]} for c in stock if c["anio"]["estado"] != "bien"],
            "por_cobrar": por_cobrar, "por_devolver": _por_devolver(conn, ahora),
        })
    return salida
