"""Alojamientos (A9, 19/12/2026; AP1 de `servicios/oficios/TERMINADO.md`): la pantalla «Hoy» del alojamiento, por
rol. Como «Hoy» del Taller (`hoy_taller.py`, T14) y de Reformas (`hoy_obras.py`, R9): todo se calcula de lo que ya hay
en los módulos de alojamientos; **no guarda nada ni envía nada**.

**Qué enseña** (lo que pide AP1):
- **Llegadas de hoy por unidad**: a qué hora, cuántas personas y, para el dueño y recepción, el titular, el origen,
  cuántos datos le faltan al parte (`alojamientos_parte.faltan`, cada uno con su inciso del anexo I del RD 933/2021),
  cuántas firmas quedan (art. 4.2, `alojamientos_firma.pendientes`), si la llegada ya está apuntada (empieza el plazo
  de 24 horas del art. 6.3 b) y cómo está la unidad (si está sucia y alguien llega hoy, se dice).
- **Salidas de hoy por unidad**: a qué hora, la limpieza que crea la reserva (AL4) con su estado y quién la lleva
  y, para el dueño y recepción, el titular y si la estancia tiene ya factura (AL6).
- **Estado de cada unidad** (`alojamientos_salida.estado_unidades`): lista, ocupada, sucia o limpiando.
- **Limpiezas por hacer hoy** y las atrasadas: el dueño y recepción, todas con quién las lleva; Limpieza, las suyas y
  las libres (`alojamientos_salida.para_mi`), como en su móvil.
- **Lo que hay que comunicar a Interior** (art. 6.3), las **llegadas de hoy y mañana con el parte incompleto** (AL2) y
  los **solapes** con el calendario importado (AL14): los enseña la tarjeta «Para hoy» que ya existía
  (`/api/alojamiento/avisos`, A5). Aquí van solo las cuentas para las tarjetas de arriba (vencidos y pendientes).
- **Firmas que faltan** en las estancias de hoy (`alojamientos_firma.hoy_pendientes`, A8).
- **Ocupación**: unidades ocupadas esta noche y noches ocupadas del mes (de las reservas confirmadas).
- Para el dueño y recepción, con importes: **alojamiento vendido este mes** (el precio de cada reserva repartido por
  noches; las noches de este mes, con IVA, como el precio de la reserva) y **salidas de los últimos 7 días sin
  factura en el programa** (recordatorio: si factura otro, como una plataforma, lo dice el asesor, pregunta 20.e de
  docs/21; aquí no se afirma ninguna obligación).
- Solo el dueño: **partes que se proponen bloquear** (AL12, art. 5.3), porque bloquear es suyo.
- El dueño y recepción: **reseñas preparadas** para mandar a mano (AL5).

**Quién ve qué.** El dueño (`admin`) y recepción ven lo de los huéspedes, como en Reservas. **Limpieza** (el rol
`profesional`, como en `alojamientos_salida.ROL_LIMPIEZA`) ve la unidad, no los viajeros: ni nombres, ni número de la
reserva, ni origen, ni importes, ni partes, ni firmas (lo mismo que su móvil, AL15). Cualquier otro rol, como Limpieza.

Normas: ninguna nueva. Lo que se cita (RD 933/2021, arts. 4.2, 5.3 y 6.3 y anexo I) está leído en el BOE y copiado en
`servicios/oficios/alojamientos/normativa.md` (A0, A2, A6 y A8). Borrador sin revisión legal.
"""

from __future__ import annotations

import calendar
import sqlite3
from datetime import date, datetime, timedelta

from . import alojamientos as al
from . import alojamientos_conservacion as acons
from . import alojamientos_firma as afi
from . import alojamientos_parte as ap
from . import alojamientos_salida as sal

ROLES_HUESPEDES = ("admin", "recepcion")  # ven titulares, partes e importes, como en Reservas
DIAS_SIN_FACTURA = 7  # salidas de los últimos 7 días sin factura: recordatorio, no plazo legal


def rol_de(rol: str) -> str:
    """El rol de la pantalla: dueño, recepción o limpieza (cualquier otro, como limpieza: lo que menos ve)."""
    return {"admin": "dueno", "recepcion": "recepcion"}.get(rol, "limpieza")


def _factura(conn: sqlite3.Connection, reserva_id: int) -> str | None:
    """El código de la factura vigente de la estancia (sin rectificar), si la hay."""
    f = conn.execute("SELECT f.codigo FROM reserva_factura x JOIN factura f ON f.id = x.factura_id"
                     " WHERE x.reserva_id = ? AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id ="
                     " x.factura_id)", (reserva_id,)).fetchone()
    return f["codigo"] if f else None


def _limpieza_de(conn: sqlite3.Connection, reserva_id: int, huespedes: bool, persona_id: int | None) -> dict | None:
    """La limpieza de la salida. Limpieza no ve quién lleva las de otra persona (en su móvil tampoco, AL15): solo si es
    suya o está libre, y entonces la puede abrir."""
    f = conn.execute("SELECT l.id, l.estado, l.persona_id, p.nombre AS persona FROM limpieza l LEFT JOIN persona p"
                     " ON p.id = l.persona_id WHERE l.reserva_id = ? AND l.estado != 'anulada' ORDER BY l.id LIMIT 1",
                     (reserva_id,)).fetchone()
    if f is None:
        return None
    d = {"estado": f["estado"], "estado_texto": sal.ESTADOS[f["estado"]], "mia": f["persona_id"] == persona_id,
         "libre": f["persona_id"] is None}
    if huespedes:
        d.update({"id": f["id"], "persona": f["persona"]})
    elif d["mia"] or d["libre"]:
        d["id"] = f["id"]
    return d


def _llegadas(conn: sqlite3.Connection, hoy: date, huespedes: bool, estado_unidad: dict) -> list[dict]:
    salida = []
    for f in conn.execute("SELECT r.*, u.nombre AS unidad FROM reserva r JOIN unidad u ON u.id = r.unidad_id"
                          " WHERE r.estado = 'confirmada' AND r.llegada = ? ORDER BY r.hora_llegada, u.nombre",
                          (hoy.isoformat(),)):
        d = {"unidad_id": f["unidad_id"], "unidad": f["unidad"], "hora": f["hora_llegada"], "personas": f["viajeros"],
             "unidad_estado": estado_unidad.get(f["unidad_id"])}
        if huespedes:
            falta = ap.faltan(conn, f["id"])
            d.update({"reserva_id": f["id"], "numero": f["numero"], "titular": al._quien(conn, f["cliente_id"]),
                      "origen_texto": al.ORIGENES[f["origen"]], "noches": al.noches(f["llegada"], f["salida"]),
                      "faltan": len(falta), "primera_falta": falta[0] if falta else None,
                      "firmas_pendientes": len(afi.pendientes(conn, f["id"])),
                      "llegada_apuntada": conn.execute("SELECT momento FROM reserva_llegada WHERE reserva_id = ?",
                                                       (f["id"],)).fetchone() is not None})
        salida.append(d)
    return salida


def _salidas(conn: sqlite3.Connection, hoy: date, huespedes: bool, persona_id: int | None) -> list[dict]:
    salida = []
    for f in conn.execute("SELECT r.*, u.nombre AS unidad FROM reserva r JOIN unidad u ON u.id = r.unidad_id"
                          " WHERE r.estado = 'confirmada' AND r.salida = ? ORDER BY r.hora_salida, u.nombre",
                          (hoy.isoformat(),)):
        d = {"unidad_id": f["unidad_id"], "unidad": f["unidad"], "hora": f["hora_salida"],
             "limpieza": _limpieza_de(conn, f["id"], huespedes, persona_id)}
        if huespedes:
            d.update({"reserva_id": f["id"], "numero": f["numero"], "titular": al._quien(conn, f["cliente_id"]),
                      "origen_texto": al.ORIGENES[f["origen"]], "factura": _factura(conn, f["id"])})
        salida.append(d)
    return salida


def _mes(conn: sqlite3.Connection, hoy: date, con_importes: bool) -> dict:
    """Noches ocupadas del mes (de las reservas confirmadas) y, con importes, lo vendido: el precio de cada reserva
    repartido a partes iguales por noche, solo las noches de este mes."""
    primero = hoy.replace(day=1)
    dias = calendar.monthrange(hoy.year, hoy.month)[1]
    cal = al.calendario(conn, primero, dias)
    d = {"mes": primero.isoformat()[:7], "noches_ocupadas": cal["noches_ocupadas"],
         "noches_posibles": cal["noches_posibles"]}
    if con_importes:
        hasta = primero + timedelta(days=dias)
        vendido = 0.0
        for r in cal["reservas"]:
            n = al.noches(r["llegada"], r["salida"])
            dentro = (min(date.fromisoformat(r["salida"]), hasta) - max(date.fromisoformat(r["llegada"]), primero)).days
            vendido += r["precio_cent"] * dentro / n
        d["vendido_cent"] = round(vendido)
    return d


def _sin_factura(conn: sqlite3.Connection, hoy: date) -> list[dict]:
    desde = hoy - timedelta(days=DIAS_SIN_FACTURA)
    lista = []
    for f in conn.execute("SELECT r.id, r.numero, r.salida, r.precio_cent, r.cliente_id, u.nombre AS unidad"
                          " FROM reserva r JOIN unidad u ON u.id = r.unidad_id WHERE r.estado = 'confirmada'"
                          " AND r.salida > ? AND r.salida <= ? AND r.precio_cent > 0 ORDER BY r.salida, r.id",
                          (desde.isoformat(), hoy.isoformat())):
        if _factura(conn, f["id"]) is None:
            lista.append({"reserva_id": f["id"], "numero": f["numero"], "salida": f["salida"], "unidad": f["unidad"],
                          "titular": al._quien(conn, f["cliente_id"]), "precio_cent": f["precio_cent"]})
    return lista


def resumen(conn: sqlite3.Connection, ahora: datetime, rol: str, persona_id: int | None) -> dict:
    """Todo lo de «Hoy» del alojamiento para la persona que lo abre."""
    hoy = ahora.date()
    quien = rol_de(rol)
    huespedes = rol in ROLES_HUESPEDES
    unidades = sal.estado_unidades(conn, ahora)
    estado_unidad = {u["unidad_id"]: u["estado"] for u in unidades}
    en_curso = conn.execute("SELECT COUNT(DISTINCT unidad_id) FROM reserva WHERE estado = 'confirmada'"
                            " AND llegada <= ? AND salida > ?", (hoy.isoformat(), hoy.isoformat())).fetchone()[0]
    d = {
        "rol": quien,
        "con_huespedes": huespedes,
        "con_importes": huespedes,
        "llegadas": _llegadas(conn, hoy, huespedes, estado_unidad),
        "salidas": _salidas(conn, hoy, huespedes, persona_id),
        "unidades": unidades,
        "ocupadas_esta_noche": en_curso,
        "total_unidades": len(unidades),
        "mes": _mes(conn, hoy, huespedes),
    }
    if huespedes:
        d["limpiezas"] = [x for x in sal.lista(conn, hoy, hoy, persona_id)
                          if x["estado"] in ("pendiente", "limpiando")]
        comunicar = ap.pendientes(conn, ahora)
        d["comunicar"] = {"vencidos": sum(1 for p in comunicar if p["estado"] == "vencido"),
                          "pendientes": sum(1 for p in comunicar if p["estado"] == "pendiente")}
        d["partes_incompletos"] = len(ap.avisos_llegada(conn, hoy))
        d["firmas"] = afi.hoy_pendientes(conn, hoy)
        d["sin_factura"] = _sin_factura(conn, hoy)
        d["sin_factura_dias"] = DIAS_SIN_FACTURA
        d["resenas"] = len(sal.resenas(conn))
    else:
        # Limpieza: lo de su móvil (las suyas y las libres de hoy, y las atrasadas), sin viajeros ni importes.
        d["limpiezas"] = sal.para_mi(conn, persona_id, hoy, dias=1) if persona_id is not None else []
        d["mes"].pop("vendido_cent", None)
    if rol == "admin":
        d["conservacion"] = len(acons.propuestas(conn, hoy))
    return d
