"""Plan de tratamiento por fases (dental) que pasa a presupuesto, aceptado, hecho y pendiente.

Ciclo del plan:
1. **borrador**: se añaden y quitan líneas (servicio, fase, pieza y cara opcionales, precio).
2. **presupuestado**: al presentarlo recibe número (P2027-00001), fecha de validez y total; desde ese momento
   las líneas no se cambian (también lo impide la base). Si hay que cambiar algo, se hace un plan nuevo.
3. **aceptado** (todo o solo algunas líneas) o **rechazado**. No se acepta un presupuesto caducado.
4. **terminado** cuando todas las líneas aceptadas están hechas.

Cada línea: propuesta → aceptada o no_aceptada → hecha. «Pendiente» es lo aceptado que aún no está hecho.
Marcar una línea como hecha puede apuntar también el resultado en el odontograma.
Los importes van en céntimos y cada línea lleva si el servicio estaba exento de IVA al presupuestar (C5 factura).
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

from . import odontograma
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

VALIDEZ_DIAS = 30  # por defecto; cada centro puede presentar con otra validez
MAX_TITULO = 120
MAX_FASES = 20


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _plan(conn: sqlite3.Connection, plan_id: int) -> sqlite3.Row:
    fila = conn.execute("SELECT * FROM plan_tratamiento WHERE id = ?", (plan_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el plan {plan_id}.")
    return fila


def _linea(conn: sqlite3.Connection, linea_id: int) -> sqlite3.Row:
    fila = conn.execute("SELECT * FROM plan_linea WHERE id = ?", (linea_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe la línea {linea_id}.")
    return fila


def crear(conn: sqlite3.Connection, cliente_id: int, persona_id: int, titulo: str) -> int:
    if not isinstance(titulo, str) or not titulo.strip() or len(titulo) > MAX_TITULO:
        raise DatoNoValido(f"El plan necesita un título de hasta {MAX_TITULO} caracteres.")
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    return conn.execute(
        "INSERT INTO plan_tratamiento (cliente_id, titulo, creado_por, creado) VALUES (?, ?, ?, ?)",
        (cliente_id, titulo.strip(), persona_id, _ahora()),
    ).lastrowid


def anadir_linea(
    conn: sqlite3.Connection,
    plan_id: int,
    servicio_id: int,
    fase: int = 1,
    pieza: int | None = None,
    cara: str | None = None,
    precio_cent: int | None = None,
) -> int:
    plan = _plan(conn, plan_id)
    if plan["estado"] != "borrador":
        raise DatoNoValido("Este plan ya está presentado: no se cambia. Haz un plan nuevo.")
    if isinstance(fase, bool) or not isinstance(fase, int) or not 1 <= fase <= MAX_FASES:
        raise DatoNoValido(f"La fase va de 1 a {MAX_FASES}.")
    servicio = conn.execute("SELECT * FROM servicio WHERE id = ? AND activo = 1", (servicio_id,)).fetchone()
    if not servicio:
        raise NoEncontrado(f"No existe el servicio {servicio_id} o está dado de baja.")
    cara = (cara or "").upper()
    if pieza is not None:
        if not odontograma.es_pieza(pieza):
            raise DatoNoValido(f"«{pieza}» no es una pieza FDI.")
        if cara and cara not in odontograma.CARAS:
            raise DatoNoValido(f"Cara desconocida: «{cara}».")
    elif cara:
        raise DatoNoValido("Para indicar la cara hace falta la pieza.")
    if precio_cent is None:
        precio_cent = servicio["precio_cent"]
    if isinstance(precio_cent, bool) or not isinstance(precio_cent, int) or precio_cent < 0:
        raise DatoNoValido("El precio tiene que ser un número de céntimos positivo o cero.")
    descripcion = servicio["nombre"]
    if pieza is not None:
        descripcion += f" · pieza {pieza}" + (f" ({odontograma.nombre_cara(pieza, cara)})" if cara else "")
    return conn.execute(
        "INSERT INTO plan_linea (plan_id, fase, servicio_id, descripcion, pieza, cara, precio_cent, exento_iva)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (plan_id, fase, servicio_id, descripcion, pieza, cara, precio_cent, servicio["exento_iva"]),
    ).lastrowid


def quitar_linea(conn: sqlite3.Connection, linea_id: int) -> None:
    linea = _linea(conn, linea_id)
    if _plan(conn, linea["plan_id"])["estado"] != "borrador":
        raise DatoNoValido("Este plan ya está presentado: no se cambia. Haz un plan nuevo.")
    conn.execute("DELETE FROM plan_linea WHERE id = ?", (linea_id,))


def _siguiente_numero(conn: sqlite3.Connection, anio: int) -> str:
    fila = conn.execute(
        "SELECT MAX(CAST(substr(presupuesto_numero, 7) AS INTEGER)) AS n FROM plan_tratamiento"
        " WHERE presupuesto_numero LIKE ?", (f"P{anio}-%",)).fetchone()
    return f"P{anio}-{(fila['n'] or 0) + 1:05d}"


def presentar(
    conn: sqlite3.Connection, plan_id: int, persona_id: int, dia: str | None = None, validez_dias: int = VALIDEZ_DIAS
) -> str:
    """Convierte el borrador en presupuesto con número, validez y total. Devuelve el número."""
    if isinstance(validez_dias, bool) or not isinstance(validez_dias, int) or not 1 <= validez_dias <= 365:
        raise DatoNoValido("La validez del presupuesto va de 1 a 365 días.")
    try:
        d = date.fromisoformat(dia) if dia else date.today()
    except ValueError:
        raise DatoNoValido("El día va en formato AAAA-MM-DD.") from None
    with transaccion(conn):
        plan = _plan(conn, plan_id)
        if plan["estado"] != "borrador":
            raise DatoNoValido("Este plan ya está presentado.")
        total = conn.execute("SELECT COUNT(*) AS n, IFNULL(SUM(precio_cent), 0) AS t FROM plan_linea"
                             " WHERE plan_id = ?", (plan_id,)).fetchone()
        if total["n"] == 0:
            raise DatoNoValido("Un presupuesto necesita al menos una línea.")
        numero = _siguiente_numero(conn, d.year)
        conn.execute(
            "UPDATE plan_tratamiento SET estado = 'presupuestado', presupuesto_numero = ?, presupuestado_en = ?,"
            " valido_hasta = ?, total_cent = ?, decidido_por = NULL WHERE id = ?",
            (numero, d.isoformat(), (d + timedelta(days=validez_dias)).isoformat(), total["t"], plan_id),
        )
    return numero


def decidir(
    conn: sqlite3.Connection, plan_id: int, persona_id: int, aceptadas: list[int] | None = None,
    dia: str | None = None,
) -> str:
    """El cliente acepta todo (`aceptadas=None`), una parte (lista de líneas) o nada (`[]` = rechazado).

    Devuelve el estado final del plan. La aceptación la registra quien atiende; si hace falta la firma del
    cliente, va en un consentimiento aparte.
    """
    try:
        d = date.fromisoformat(dia) if dia else date.today()
    except ValueError:
        raise DatoNoValido("El día va en formato AAAA-MM-DD.") from None
    with transaccion(conn):
        plan = _plan(conn, plan_id)
        if plan["estado"] != "presupuestado":
            raise DatoNoValido("Solo se acepta o rechaza un presupuesto presentado y sin decidir.")
        if (aceptadas is None or aceptadas) and d.isoformat() > plan["valido_hasta"]:
            raise DatoNoValido(f"El presupuesto caducó el {plan['valido_hasta']}. Haz uno nuevo.")
        lineas = {f["id"] for f in conn.execute("SELECT id FROM plan_linea WHERE plan_id = ?", (plan_id,))}
        elegidas = lineas if aceptadas is None else set(aceptadas)
        ajenas = elegidas - lineas
        if ajenas:
            raise DatoNoValido(f"Esas líneas no son de este plan: {sorted(ajenas)}.")
        for linea_id in lineas:
            conn.execute("UPDATE plan_linea SET estado = ? WHERE id = ?",
                         ("aceptada" if linea_id in elegidas else "no_aceptada", linea_id))
        estado = "aceptado" if elegidas else "rechazado"
        conn.execute("UPDATE plan_tratamiento SET estado = ?, decidido_en = ?, decidido_por = ? WHERE id = ?",
                     (estado, d.isoformat(), persona_id, plan_id))
    return estado


def marcar_hecha(
    conn: sqlite3.Connection,
    linea_id: int,
    persona_id: int,
    cita_id: int | None = None,
    estado_odontograma: str | None = None,
    momento: str | None = None,
) -> str:
    """Marca hecha una línea aceptada. Si se indica, apunta el resultado en el odontograma de su pieza y cara.

    Devuelve el estado del plan (pasa a «terminado» cuando no queda nada pendiente).
    """
    momento = momento or _ahora()
    with transaccion(conn):
        linea = _linea(conn, linea_id)
        plan = _plan(conn, linea["plan_id"])
        if linea["estado"] == "hecha":
            raise DatoNoValido("Esa línea ya está hecha.")
        if linea["estado"] != "aceptada" or plan["estado"] != "aceptado":
            raise DatoNoValido("Solo se marca como hecho lo que el cliente ha aceptado.")
        if cita_id is not None:
            cita = conn.execute("SELECT cliente_id, estado FROM cita WHERE id = ?", (cita_id,)).fetchone()
            if not cita:
                raise NoEncontrado(f"No existe la cita {cita_id}.")
            if cita["cliente_id"] != plan["cliente_id"]:
                raise DatoNoValido("La cita es de otro cliente.")
            if cita["estado"] == "anulada":
                raise DatoNoValido("La cita está anulada.")
        if estado_odontograma is not None:
            if linea["pieza"] is None:
                raise DatoNoValido("Esta línea no tiene pieza: no se puede anotar en el odontograma.")
            odontograma.anotar(conn, plan["cliente_id"], persona_id, linea["pieza"], estado_odontograma,
                               cara=linea["cara"], plan_linea_id=linea_id, momento=momento)
        conn.execute("UPDATE plan_linea SET estado = 'hecha', hecha_en = ?, hecha_por = ?, cita_id = ? WHERE id = ?",
                     (momento, persona_id, cita_id, linea_id))
        queda = conn.execute("SELECT 1 FROM plan_linea WHERE plan_id = ? AND estado = 'aceptada'",
                             (plan["id"],)).fetchone()
        estado = "aceptado" if queda else "terminado"
        conn.execute("UPDATE plan_tratamiento SET estado = ? WHERE id = ?", (estado, plan["id"]))
    return estado


def ver(conn: sqlite3.Connection, plan_id: int) -> dict:
    """Plan con sus líneas por fase y las sumas: total, aceptado, hecho y pendiente (y exento o no de IVA)."""
    plan = dict(_plan(conn, plan_id))
    lineas = [dict(f) for f in conn.execute(
        "SELECT l.*, p.nombre AS hecha_por_nombre FROM plan_linea l LEFT JOIN persona p ON p.id = l.hecha_por"
        " WHERE l.plan_id = ? ORDER BY l.fase, l.id", (plan_id,))]
    sumas = {"total": 0, "aceptado": 0, "hecho": 0, "pendiente": 0, "exento_iva": 0, "con_iva": 0}
    for ln in lineas:
        ln["exento_iva"] = bool(ln["exento_iva"])
        sumas["total"] += ln["precio_cent"]
        sumas["exento_iva" if ln["exento_iva"] else "con_iva"] += ln["precio_cent"]
        if ln["estado"] in ("aceptada", "hecha"):
            sumas["aceptado"] += ln["precio_cent"]
        if ln["estado"] == "hecha":
            sumas["hecho"] += ln["precio_cent"]
        if ln["estado"] == "aceptada":
            sumas["pendiente"] += ln["precio_cent"]
    fases = sorted({ln["fase"] for ln in lineas})
    return {**plan, "lineas": lineas, "fases": fases, "sumas_cent": sumas,
            "aviso": "Presupuesto orientativo. No es factura."}


def de_cliente(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT pt.id, pt.titulo, pt.estado, pt.presupuesto_numero, pt.presupuestado_en, pt.valido_hasta,"
        " pt.total_cent, pt.creado,"
        " (SELECT IFNULL(SUM(precio_cent), 0) FROM plan_linea WHERE plan_id = pt.id AND estado = 'aceptada')"
        "   AS pendiente_cent"
        " FROM plan_tratamiento pt WHERE pt.cliente_id = ? ORDER BY pt.id DESC", (cliente_id,))]
