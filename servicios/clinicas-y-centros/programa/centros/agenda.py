"""Agenda: citas sin solapes por profesional ni por sala, y búsqueda del primer hueco libre.

Dos citas se solapan si `a.inicio < b.fin` y `b.inicio < a.fin` (intervalos semiabiertos): una cita que
acaba a las 10:00 y otra que empieza a las 10:00 no se solapan. Las citas anuladas no ocupan hueco.
Las horas son las del centro, sin zona horaria, en texto 'AAAA-MM-DDTHH:MM'.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from . import clases
from .db import transaccion
from .errores import DatoNoValido, FueraDeHorario, NoEncontrado, Solape

FORMATO = "%Y-%m-%dT%H:%M"
OCUPAN = ("pendiente", "hecha", "no_vino")


def a_texto(momento: datetime) -> str:
    return f"{momento.strftime(FORMATO):0>16}"  # el año 1 son cuatro cifras, no una


def a_fecha(texto: str) -> datetime:
    try:
        return datetime.strptime(texto, FORMATO)
    except (TypeError, ValueError):
        raise DatoNoValido(f"Fecha y hora no válida: «{texto}» (formato AAAA-MM-DDTHH:MM).") from None


@dataclass(frozen=True)
class Hueco:
    inicio: str
    fin: str
    persona_id: int
    sala_id: int | None


def _servicio(conn: sqlite3.Connection, servicio_id: int) -> sqlite3.Row:
    fila = conn.execute("SELECT * FROM servicio WHERE id = ? AND activo = 1", (servicio_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el servicio {servicio_id} o está dado de baja.")
    return fila


def _comprobar_persona(conn: sqlite3.Connection, persona_id: int) -> None:
    fila = conn.execute("SELECT activa, tiene_agenda FROM persona WHERE id = ?", (persona_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe la persona {persona_id}.")
    if not (fila["activa"] and fila["tiene_agenda"]):
        raise DatoNoValido("Esa persona no tiene agenda o está dada de baja.")


def _comprobar_sala(conn: sqlite3.Connection, sala_id: int, servicio: sqlite3.Row | None = None) -> None:
    """La sala existe y está activa. Con servicio (VE3): los de quirófano van a un quirófano, y el quirófano solo se
    reserva para ellos (así no se llena de consultas)."""
    fila = conn.execute("SELECT nombre, activa, quirofano FROM sala WHERE id = ?", (sala_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe la sala {sala_id}.")
    if not fila["activa"]:
        raise DatoNoValido("Esa sala está dada de baja.")
    if servicio is not None and bool(servicio["quirofano"]) != bool(fila["quirofano"]):
        if servicio["quirofano"]:
            raise DatoNoValido(f"«{servicio['nombre']}» se hace en el quirófano: elige un quirófano, no"
                               f" «{fila['nombre']}».")
        raise DatoNoValido(f"«{fila['nombre']}» es un quirófano: solo se reserva para cirugías.")


def solapes(
    conn: sqlite3.Connection,
    inicio: str,
    fin: str,
    persona_id: int | None = None,
    sala_id: int | None = None,
    excluir_cita: int | None = None,
) -> list[int]:
    """Citas que ocupan a esa persona o esa sala en algún momento de [inicio, fin)."""
    condiciones, valores = [], []
    if persona_id is not None:
        condiciones.append("persona_id = ?")
        valores.append(persona_id)
    if sala_id is not None:
        condiciones.append("sala_id = ?")
        valores.append(sala_id)
    if not condiciones:
        return []
    sql = (
        f"SELECT id FROM cita WHERE ({' OR '.join(condiciones)}) AND inicio < ? AND ? < fin"
        f" AND estado IN ({','.join('?' * len(OCUPAN))}) AND id IS NOT ?"
        " ORDER BY inicio"
    )
    return [f["id"] for f in conn.execute(sql, (*valores, fin, inicio, *OCUPAN, excluir_cita))]


def _tramos_centro(conn: sqlite3.Connection, dia: date) -> list[tuple[datetime, datetime]]:
    filas = conn.execute(
        "SELECT abre, cierra FROM horario WHERE dia_semana = ? ORDER BY abre", (dia.weekday(),)
    ).fetchall()
    base = dia.isoformat()
    return [(a_fecha(f"{base}T{f['abre']}"), a_fecha(f"{base}T{f['cierra']}")) for f in filas]


def cierre_del_dia(conn: sqlite3.Connection, dia: date, persona_id: int | None = None) -> str | None:
    """Motivo si ese día no hay citas: festivo del centro o, si se dice persona, su ausencia."""
    fila = conn.execute(
        "SELECT motivo FROM festivo WHERE fecha = ? AND (persona_id IS NULL OR persona_id IS ?)"
        " ORDER BY persona_id IS NOT NULL LIMIT 1", (dia.isoformat(), persona_id)).fetchone()
    return fila["motivo"] if fila else None


def tiene_horario_propio(conn: sqlite3.Connection, persona_id: int) -> bool:
    fila = conn.execute("SELECT 1 FROM horario_persona WHERE persona_id = ? LIMIT 1", (persona_id,)).fetchone()
    return fila is not None


def _cruce(a: list[tuple[datetime, datetime]], b: list[tuple[datetime, datetime]]) -> list[tuple[datetime, datetime]]:
    """Lo que se solapa de dos listas de tramos (las dos ordenadas o no; el resultado, ordenado)."""
    salida = []
    for a0, a1 in a:
        for b0, b1 in b:
            ini, fin = max(a0, b0), min(a1, b1)
            if ini < fin:
                salida.append((ini, fin))
    return sorted(salida)


def tramos_del_dia(conn: sqlite3.Connection, dia: date,
                   persona_id: int | None = None) -> list[tuple[datetime, datetime]]:
    """Tramos abiertos de un día. Sin persona, los del centro (nada si es festivo). Con persona, los suyos: nada
    si está ausente; su horario propio cruzado con el del centro, o el del centro si no tiene horario propio."""
    if cierre_del_dia(conn, dia, persona_id):
        return []
    centro = _tramos_centro(conn, dia)
    if persona_id is None or not tiene_horario_propio(conn, persona_id):
        return centro
    base = dia.isoformat()
    propios = [(a_fecha(f"{base}T{f['abre']}"), a_fecha(f"{base}T{f['cierra']}")) for f in conn.execute(
        "SELECT abre, cierra FROM horario_persona WHERE persona_id = ? AND dia_semana = ? ORDER BY abre",
        (persona_id, dia.weekday()))]
    return _cruce(propios, centro)


def dentro_de_horario(conn: sqlite3.Connection, inicio: datetime, fin: datetime, persona_id: int | None = None) -> bool:
    return any(a <= inicio and fin <= c for a, c in tramos_del_dia(conn, inicio.date(), persona_id))


def por_que_fuera(conn: sqlite3.Connection, inicio: datetime, fin: datetime, persona_id: int | None) -> str | None:
    """Explica por qué no cabe una cita en el horario (o None si cabe)."""
    dia = inicio.date()
    festivo = cierre_del_dia(conn, dia)
    if festivo:
        return f"Ese día el centro está cerrado ({festivo})."
    if not dentro_de_horario(conn, inicio, fin):
        return "La cita queda fuera del horario del centro."
    if persona_id is not None and not dentro_de_horario(conn, inicio, fin, persona_id):
        nombre = conn.execute("SELECT nombre FROM persona WHERE id = ?", (persona_id,)).fetchone()["nombre"]
        ausencia = cierre_del_dia(conn, dia, persona_id)
        if ausencia:
            return f"{nombre} no trabaja ese día ({ausencia})."
        return f"{nombre} no trabaja a esa hora."
    return None


def _quien(conn, tabla: str, id_: int) -> str:
    f = conn.execute(f"SELECT nombre FROM {tabla} WHERE id = ?", (id_,)).fetchone()  # tabla fija: persona o sala
    return f["nombre"] if f else ("Esa persona" if tabla == "persona" else "Esa sala")


def _tramo(conn, citas: list[int]) -> str:
    """«de 12:30 a 13:00»: la primera cita que choca, para que recepción sepa a qué hora mover (B6)."""
    f = conn.execute("SELECT inicio, fin FROM cita WHERE id = ?", (citas[0],)).fetchone()
    return f"de {f['inicio'][11:16]} a {f['fin'][11:16]}" if f else "a esa hora"


def _clase_que_choca(conn, inicio: str, fin: str, persona_id=None, sala_id=None) -> str | None:
    """Fit (F3, FT4): un entrenamiento personal no cae a la hora de una clase del entrenador ni en la sala de una
    clase. Devuelve «Ciclo indoor de 18:00 a 18:45» o None."""
    k = clases.ocupa(conn, inicio, fin, persona_id=persona_id, sala_id=sala_id)
    return f"{k['tipo']} de {k['inicio'][11:16]} a {k['fin'][11:16]}" if k else None


def _no_es_cita(servicio) -> None:
    if servicio["solo_caja"]:
        raise DatoNoValido(f"«{servicio['nombre']}» se cobra en la caja (suelta o en bono) y se gasta al pasar lista"
                           " en la clase: no se da como cita.")


def _validar_hueco(conn, persona_id, sala_id, servicio, inicio_dt, excluir_cita=None, forzar_horario=False):
    fin_dt = inicio_dt + timedelta(minutes=servicio["duracion_min"])
    _no_es_cita(servicio)
    _comprobar_persona(conn, persona_id)
    if servicio["necesita_sala"] and sala_id is None:
        raise DatoNoValido(f"El servicio «{servicio['nombre']}» necesita sala.")
    if sala_id is not None:
        _comprobar_sala(conn, sala_id, servicio)
    if not forzar_horario:
        motivo = por_que_fuera(conn, inicio_dt, fin_dt, persona_id)
        if motivo:
            raise FueraDeHorario(motivo)
    inicio, fin = a_texto(inicio_dt), a_texto(fin_dt)
    de_persona = solapes(conn, inicio, fin, persona_id=persona_id, excluir_cita=excluir_cita)
    if de_persona:
        raise Solape(f"{_quien(conn, 'persona', persona_id)} ya tiene una cita {_tramo(conn, de_persona)}.", de_persona)
    clase = _clase_que_choca(conn, inicio, fin, persona_id=persona_id)
    if clase:
        raise Solape(f"{_quien(conn, 'persona', persona_id)} da la clase de {clase}.", [])
    if sala_id is not None:
        de_sala = solapes(conn, inicio, fin, sala_id=sala_id, excluir_cita=excluir_cita)
        if de_sala:
            raise Solape(f"{_quien(conn, 'sala', sala_id)} ya tiene una cita {_tramo(conn, de_sala)}.", de_sala)
        clase = _clase_que_choca(conn, inicio, fin, sala_id=sala_id)
        if clase:
            raise Solape(f"{_quien(conn, 'sala', sala_id)} tiene la clase de {clase}.", [])
    return inicio, fin


def crear_cita(
    conn: sqlite3.Connection,
    cliente_id: int,
    persona_id: int,
    servicio_id: int,
    inicio: str,
    sala_id: int | None = None,
    notas: str | None = None,
    forzar_horario: bool = False,
    animal_id: int | None = None,
) -> int:
    """Crea la cita si la persona y la sala están libres. La duración sale del servicio. En veterinaria lleva el
    animal (la base comprueba que sea del cliente)."""
    with transaccion(conn):  # BEGIN IMMEDIATE: nadie más escribe entre comprobar y guardar
        if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
            raise NoEncontrado(f"No existe el cliente {cliente_id}.")
        servicio = _servicio(conn, servicio_id)
        ini, fin = _validar_hueco(conn, persona_id, sala_id, servicio, a_fecha(inicio), forzar_horario=forzar_horario)
        cur = conn.execute(
            "INSERT INTO cita (cliente_id, persona_id, sala_id, servicio_id, inicio, fin, notas, animal_id)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (cliente_id, persona_id, sala_id, servicio_id, ini, fin, notas, animal_id),
        )
        return cur.lastrowid


def _cita(conn: sqlite3.Connection, cita_id: int) -> sqlite3.Row:
    fila = conn.execute("SELECT * FROM cita WHERE id = ?", (cita_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe la cita {cita_id}.")
    return fila


def mover_cita(
    conn: sqlite3.Connection,
    cita_id: int,
    inicio: str,
    persona_id: int | None = None,
    sala_id: int | None = None,
    forzar_horario: bool = False,
    quitar_sala: bool = False,
) -> None:
    """Cambia hora, persona o sala. Solo se mueven citas pendientes; la propia cita no cuenta como solape.

    Sin `sala_id` sigue en la suya, salvo con `quitar_sala` («Sin cabina» en la pantalla). Si cambia de hora deja de
    estar confirmada, y si cambia de día, también deja de haber llegado: eso era de la hora de antes."""
    with transaccion(conn):
        cita = _cita(conn, cita_id)
        if cita["estado"] != "pendiente":
            raise DatoNoValido(f"Solo se mueven citas pendientes (esta está {NOMBRE_ESTADO[cita['estado']]}).")
        servicio = conn.execute("SELECT * FROM servicio WHERE id = ?", (cita["servicio_id"],)).fetchone()
        persona = cita["persona_id"] if persona_id is None else persona_id
        sala = cita["sala_id"] if sala_id is None and not quitar_sala else sala_id
        ini, fin = _validar_hueco(
            conn, persona, sala, servicio, a_fecha(inicio), excluir_cita=cita_id, forzar_horario=forzar_horario
        )
        conn.execute(
            "UPDATE cita SET inicio = ?, fin = ?, persona_id = ?, sala_id = ?, confirmada_en = ?, llego_en = ?"
            " WHERE id = ?",
            (ini, fin, persona, sala, cita["confirmada_en"] if ini == cita["inicio"] else None,
             cita["llego_en"] if ini[:10] == cita["inicio"][:10] else None, cita_id),
        )


def coincide_cliente(conn: sqlite3.Connection, cita_id: int) -> str | None:
    """Aviso (no bloquea) si el cliente ya tiene otra cita a la misma hora con otra persona del equipo (D6).

    En peluquería o estética puede ser a propósito (manicura mientras actúa el tinte), así que no se prohíbe;
    recepción lo ve al guardar. En veterinaria cuenta el animal: dos animales del mismo dueño sí pueden ir a la vez.
    """
    c = _cita(conn, cita_id)
    if c["animal_id"] is not None:
        filtro, valor = "o.animal_id = ?", c["animal_id"]
        quien = conn.execute("SELECT nombre FROM animal WHERE id = ?", (c["animal_id"],)).fetchone()["nombre"]
    else:
        filtro, valor = "o.cliente_id = ?", c["cliente_id"]
        quien = conn.execute("SELECT nombre FROM cliente WHERE id = ?", (c["cliente_id"],)).fetchone()["nombre"]
    otra = conn.execute(
        f"SELECT o.inicio, o.fin, p.nombre AS persona FROM cita o JOIN persona p ON p.id = o.persona_id"
        f" WHERE {filtro} AND o.id != ? AND o.estado != 'anulada' AND o.inicio < ? AND o.fin > ?"
        " ORDER BY o.inicio LIMIT 1", (valor, cita_id, c["fin"], c["inicio"])).fetchone()  # filtro fijo, sin datos
    if not otra:
        return None
    return (f"Ojo: {quien} ya tiene otra cita de {otra['inicio'][11:16]} a {otra['fin'][11:16]} con "
            f"{otra['persona']}. Si no es a propósito, mueve una de las dos.")


def anular_cita(conn: sqlite3.Connection, cita_id: int) -> None:
    with transaccion(conn):
        cita = _cita(conn, cita_id)
        if cita["estado"] != "pendiente":
            raise DatoNoValido(f"Solo se anulan citas pendientes (esta está {NOMBRE_ESTADO[cita['estado']]}).")
        conn.execute("UPDATE cita SET estado = 'anulada' WHERE id = ?", (cita_id,))


def huecos(
    conn: sqlite3.Connection,
    servicio_id: int,
    desde: str,
    persona_id: int | None = None,
    sala_id: int | None = None,
    paso_min: int = 15,
    dias: int = 30,
    limite: int = 1,
    uno_por_hora: bool = False,
) -> list[Hueco]:
    """Los primeros `limite` momentos desde `desde` en que cabe el servicio entero, en horario, con persona y
    sala libres.

    Si no se dice persona o sala, vale cualquiera activa (por orden de id). Las horas candidatas van en
    pasos de `paso_min` contados desde la apertura de cada tramo. Con `uno_por_hora`, solo se da el primer
    hueco de cada hora (para enseñar opciones repartidas en vez de 10:00, 10:15, 10:30…).
    """
    if paso_min <= 0 or dias <= 0 or limite <= 0:
        raise DatoNoValido("El paso, los días y el número de huecos tienen que ser positivos.")
    servicio = _servicio(conn, servicio_id)
    _no_es_cita(servicio)
    duracion = timedelta(minutes=servicio["duracion_min"])
    if persona_id is not None:
        _comprobar_persona(conn, persona_id)
        personas = [persona_id]
    else:
        personas = [f["id"] for f in conn.execute(
            "SELECT id FROM persona WHERE activa = 1 AND tiene_agenda = 1 ORDER BY id")]
    if not servicio["necesita_sala"]:
        salas: list[int | None] = [sala_id]
    elif sala_id is not None:
        _comprobar_sala(conn, sala_id, servicio)
        salas = [sala_id]
    else:  # las cirugías, en un quirófano; lo demás, en las otras salas (VE3)
        salas = [f["id"] for f in conn.execute("SELECT id FROM sala WHERE activa = 1 AND quirofano = ? ORDER BY id",
                                                (servicio["quirofano"],))]
    if not personas or not salas:
        return []

    encontrados: list[Hueco] = []
    horas_dadas: set[str] = set()
    desde_dt = a_fecha(desde)
    for d in range(dias):
        dia = desde_dt.date() + timedelta(days=d)
        de_cada = {p: tramos_del_dia(conn, dia, p) for p in personas}  # horario propio, ausencias
        for abre, cierra in tramos_del_dia(conn, dia):
            momento = abre
            while momento < desde_dt:
                momento += timedelta(minutes=paso_min)
            while momento + duracion <= cierra:
                ini, fin = a_texto(momento), a_texto(momento + duracion)
                trabajan = [p for p in personas
                            if any(a <= momento and momento + duracion <= c for a, c in de_cada[p])]
                if trabajan and not (uno_por_hora and ini[:13] in horas_dadas):
                    hueco = _libre(conn, ini, fin, trabajan, salas)
                    if hueco:
                        encontrados.append(Hueco(ini, fin, *hueco))
                        horas_dadas.add(ini[:13])
                        if len(encontrados) >= limite:
                            return encontrados
                momento += timedelta(minutes=paso_min)
    return encontrados


def _libre(conn, ini: str, fin: str, personas: list[int], salas: list[int | None]) -> tuple | None:
    for p in personas:
        if solapes(conn, ini, fin, persona_id=p) or clases.ocupa(conn, ini, fin, persona_id=p):
            continue
        for s in salas:
            if s is None or not (solapes(conn, ini, fin, sala_id=s) or clases.ocupa(conn, ini, fin, sala_id=s)):
                return p, s
    return None


def primer_hueco(
    conn: sqlite3.Connection,
    servicio_id: int,
    desde: str,
    persona_id: int | None = None,
    sala_id: int | None = None,
    paso_min: int = 15,
    dias: int = 30,
) -> Hueco | None:
    """Primer hueco libre (ver `huecos`). Devuelve None si no hay ninguno en `dias`."""
    lista = huecos(conn, servicio_id, desde, persona_id, sala_id, paso_min, dias, limite=1)
    return lista[0] if lista else None


def marcar_llegada(conn: sqlite3.Connection, cita_id: int, momento: str) -> None:
    """Recepción marca que el cliente ha llegado. Solo en citas pendientes; volver a marcar no cambia la hora. Si la
    cita se cobró por adelantado, al llegar queda hecha, como cualquier cita cobrada."""
    from .caja import SQL_CITA_COBRADA  # aquí: caja importa este módulo a través de otros

    with transaccion(conn):
        cita = _cita(conn, cita_id)
        if cita["estado"] != "pendiente":
            raise DatoNoValido(
                f"Solo se marca la llegada en citas pendientes (esta está {NOMBRE_ESTADO[cita['estado']]}).")
        if cita["llego_en"] is None:
            conn.execute(f"UPDATE cita AS ci SET llego_en = ?, estado = CASE WHEN {SQL_CITA_COBRADA} THEN 'hecha'"  # noqa: S608
                         " ELSE 'pendiente' END WHERE id = ?", (momento, cita_id))


def al_final_vino(conn: sqlite3.Connection, cita_id: int, momento: str) -> None:
    """Deshace un «no vino» puesto por error (llegó tarde): la cita vuelve a estar pendiente, con su llegada."""
    with transaccion(conn):
        if _cita(conn, cita_id)["estado"] != "no_vino":
            raise DatoNoValido("Esta cita no está marcada como «no vino».")
        conn.execute("UPDATE cita SET estado = 'pendiente' WHERE id = ?", (cita_id,))
        marcar_llegada(conn, cita_id, momento)


def marcar_no_vino(conn: sqlite3.Connection, cita_id: int) -> None:
    """El cliente no se ha presentado. Solo en citas pendientes en las que no se marcó la llegada."""
    with transaccion(conn):
        cita = _cita(conn, cita_id)
        if cita["estado"] != "pendiente":
            raise DatoNoValido(
                f"Solo se marca «no vino» en citas pendientes (esta está {NOMBRE_ESTADO[cita['estado']]}).")
        if cita["llego_en"] is not None:
            raise DatoNoValido("Esta cita ya tiene la llegada marcada.")
        conn.execute("UPDATE cita SET estado = 'no_vino' WHERE id = ?", (cita_id,))


def marcar_confirmada(conn: sqlite3.Connection, cita_id: int, momento: str) -> None:
    """El cliente confirma que viene (por teléfono, en persona…). Solo en citas pendientes sin llegada; volver a
    confirmar no cambia la hora. Nada se envía: la recepción lo apunta."""
    with transaccion(conn):
        cita = _cita(conn, cita_id)
        if cita["estado"] != "pendiente":
            raise DatoNoValido(f"Solo se confirman citas pendientes (esta está {NOMBRE_ESTADO[cita['estado']]}).")
        if cita["llego_en"] is not None:
            raise DatoNoValido("El cliente ya está en el centro: no hace falta confirmar.")
        if cita["confirmada_en"] is None:
            conn.execute("UPDATE cita SET confirmada_en = ? WHERE id = ?", (momento, cita_id))


# Estado que se ve en pantalla: el guardado más las marcas de confirmación y llegada.
ESTADOS_VISIBLES = ("pendiente", "confirmada", "en_centro", "hecha", "no_vino", "anulada")
NOMBRE_ESTADO = {"pendiente": "«pendiente»", "confirmada": "«confirmada»", "en_centro": "«en el centro»",
                 "hecha": "«hecha»", "no_vino": "«no vino»", "anulada": "«anulada»"}


def estado_visible(estado: str, llego_en: str | None, confirmada_en: str | None) -> str:
    if estado != "pendiente":
        return estado
    if llego_en:
        return "en_centro"
    return "confirmada" if confirmada_en else "pendiente"
