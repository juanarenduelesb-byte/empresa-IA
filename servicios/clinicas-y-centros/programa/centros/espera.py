"""Lista de espera (C2, N6): clientes que quieren un hueco antes del que hay, y a quién avisar cuando se libera uno.

Cada apunte dice el servicio, con quién (o cualquiera), desde y hasta qué día le vale y si prefiere mañana o
tarde. Cuando se anula una cita, `candidatos` devuelve, por orden de llegada a la lista, a quién le cabe su
servicio en ese hueco: misma persona (o le vale cualquiera), día dentro de lo que pidió, franja, horario y sala
libres (las mismas reglas que al dar una cita). Nada se envía solo: recepción abre el WhatsApp con un toque y
queda apuntado que se avisó. «Dar la cita» la crea con las reglas de siempre y saca al cliente de la lista.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

from . import agenda
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

FRANJAS = {"cualquiera": "a cualquier hora", "manana": "por la mañana", "tarde": "por la tarde"}
MEDIODIA = "14:00"  # antes, mañana; desde esta hora, tarde


def _ahora() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def _dia(texto: str | None, que: str) -> str | None:
    if texto is None or texto == "":
        return None
    try:
        return date.fromisoformat(texto[:10]).isoformat()
    except ValueError:
        raise DatoNoValido(f"Fecha no válida en «{que}»: «{texto}».") from None


def _franja_vale(franja: str, hora: str) -> bool:
    if franja == "manana":
        return hora < MEDIODIA
    if franja == "tarde":
        return hora >= MEDIODIA
    return True


def apuntar(conn: sqlite3.Connection, cliente_id: int, servicio_id: int, creado_por: int,
            desde: str, hasta: str | None = None, persona_id: int | None = None, franja: str = "cualquiera",
            nota: str | None = None, momento: str | None = None, animal_id: int | None = None) -> int:
    """Apunta al cliente en la lista. Un cliente no está dos veces esperando el mismo servicio (en veterinaria,
    el mismo animal: dos animales del mismo dueño sí)."""
    if franja not in FRANJAS:
        raise DatoNoValido(f"Franja desconocida: «{franja}».")
    d, hs = _dia(desde, "desde"), _dia(hasta, "hasta")
    if d is None:
        raise DatoNoValido("Di desde qué día le viene bien.")
    if hs is not None and hs < d:
        raise DatoNoValido("La fecha «hasta» es anterior a «desde».")
    nota = (nota or "").strip()[:300] or None
    with transaccion(conn):
        if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
            raise NoEncontrado(f"No existe el cliente {cliente_id}.")
        agenda._servicio(conn, servicio_id)
        if persona_id is not None:
            agenda._comprobar_persona(conn, persona_id)
        if conn.execute("SELECT 1 FROM espera WHERE cliente_id = ? AND servicio_id = ? AND estado = 'esperando'"
                        " AND animal_id IS ?", (cliente_id, servicio_id, animal_id)).fetchone():
            raise DatoNoValido(("Ese animal" if animal_id else "Ese cliente")
                               + " ya está en la lista de espera para ese servicio.")
        return conn.execute(
            "INSERT INTO espera (cliente_id, servicio_id, persona_id, desde, hasta, franja, nota, creado_en,"
            " creado_por, animal_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (cliente_id, servicio_id, persona_id, d, hs, franja, nota, momento or _ahora(), creado_por, animal_id),
        ).lastrowid


SQL_LISTA = (
    "SELECT e.*, TRIM(cl.nombre || ' ' || IFNULL(cl.apellidos, '')) AS cliente, cl.telefono, cl.avisos,"
    " se.nombre AS servicio, se.duracion_min, se.precio_cent, pe.nombre AS persona, an.nombre AS animal"
    " FROM espera e JOIN cliente cl ON cl.id = e.cliente_id JOIN servicio se ON se.id = e.servicio_id"
    " LEFT JOIN persona pe ON pe.id = e.persona_id LEFT JOIN animal an ON an.id = e.animal_id"
)


def _con_texto(f: dict, hoy: str) -> dict:
    f["caducada"] = bool(f["hasta"] and f["hasta"] < hoy)
    f["franja_texto"] = FRANJAS[f["franja"]]
    return f


def lista(conn: sqlite3.Connection, hoy: str | None = None) -> list[dict]:
    """Los que esperan, por orden de llegada. Los que ya pasaron su fecha «hasta» salen marcados como caducados."""
    hoy = hoy or date.today().isoformat()
    return [_con_texto(dict(f), hoy) for f in conn.execute(
        SQL_LISTA + " WHERE e.estado = 'esperando' ORDER BY e.creado_en, e.id")]


def _apunte(conn: sqlite3.Connection, espera_id: int) -> sqlite3.Row:
    fila = conn.execute("SELECT * FROM espera WHERE id = ?", (espera_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el apunte {espera_id} de la lista de espera.")
    return fila


def candidatos(conn: sqlite3.Connection, inicio: str, persona_id: int, sala_id: int | None = None,
               ahora: str | None = None, limite: int = 5) -> list[dict]:
    """A quién le cabe su servicio empezando a `inicio` con `persona_id`, por orden de llegada a la lista.

    Se comprueba como si se diera la cita: horario del centro y de la persona, sin solapes de la persona y, si el
    servicio pide sala, con una sala libre (primero la de la cita que se liberó). Un hueco que ya ha pasado no
    tiene candidatos.
    """
    inicio_dt = agenda.a_fecha(inicio)
    if inicio < (ahora or datetime.now().strftime(agenda.FORMATO)):
        return []
    dia, hora = inicio[:10], inicio[11:16]
    salida = []
    for f in conn.execute(
        SQL_LISTA + " WHERE e.estado = 'esperando' AND e.desde <= ? AND (e.hasta IS NULL OR e.hasta >= ?)"
        " AND (e.persona_id IS NULL OR e.persona_id = ?) AND se.activo = 1 ORDER BY e.creado_en, e.id",
        (dia, dia, persona_id),
    ):
        if not _franja_vale(f["franja"], hora):
            continue
        servicio = agenda._servicio(conn, f["servicio_id"])
        fin_dt = inicio_dt + timedelta(minutes=servicio["duracion_min"])
        if agenda.por_que_fuera(conn, inicio_dt, fin_dt, persona_id):
            continue
        ini, fin = agenda.a_texto(inicio_dt), agenda.a_texto(fin_dt)
        if servicio["necesita_sala"]:
            # Como al dar la cita: la cirugía, en el quirófano; lo demás, fuera de él.
            otras = [s["id"] for s in conn.execute("SELECT id FROM sala WHERE activa = 1 AND quirofano = ? ORDER BY id",
                                                   (servicio["quirofano"],))]
            salas = ([sala_id] if sala_id in otras else []) + [s for s in otras if s != sala_id]
        else:
            salas = [None]
        libre = agenda._libre(conn, ini, fin, [persona_id], salas)
        if not libre:
            continue
        salida.append({**_con_texto(dict(f), dia), "inicio": ini, "fin": fin, "persona_id_hueco": libre[0],
                       "sala_id_hueco": libre[1]})
        if len(salida) >= limite:
            break
    return salida


def marcar_avisado(conn: sqlite3.Connection, espera_id: int, momento: str | None = None) -> None:
    with transaccion(conn):
        if _apunte(conn, espera_id)["estado"] != "esperando":
            raise DatoNoValido("Ese cliente ya no está en la lista de espera.")
        conn.execute("UPDATE espera SET avisado_en = ?, avisos = avisos + 1 WHERE id = ?",
                     (momento or _ahora(), espera_id))


def citar(conn: sqlite3.Connection, espera_id: int, inicio: str, persona_id: int, sala_id: int | None = None,
          momento: str | None = None, animal_id: int | None = None) -> int:
    """Da la cita al de la lista (con las reglas de siempre) y lo saca de la lista. Todo o nada. En veterinaria,
    `animal_id` es el del apunte (o el que se elige si el apunte es de antes de guardarlo)."""
    with transaccion(conn):
        e = _apunte(conn, espera_id)
        if e["estado"] != "esperando":
            raise DatoNoValido("Ese cliente ya no está en la lista de espera.")
        cita_id = agenda.crear_cita(conn, e["cliente_id"], persona_id, e["servicio_id"], inicio, sala_id=sala_id,
                                    notas="Desde la lista de espera", animal_id=animal_id)
        conn.execute("UPDATE espera SET estado = 'citado', cita_id = ?, cerrado_en = ?,"
                     " animal_id = IFNULL(animal_id, ?) WHERE id = ?",
                     (cita_id, momento or _ahora(), animal_id, espera_id))
        return cita_id


def quitar(conn: sqlite3.Connection, espera_id: int, momento: str | None = None) -> None:
    with transaccion(conn):
        if _apunte(conn, espera_id)["estado"] != "esperando":
            raise DatoNoValido("Ese cliente ya no está en la lista de espera.")
        conn.execute("UPDATE espera SET estado = 'quitado', cerrado_en = ? WHERE id = ?",
                     (momento or _ahora(), espera_id))
