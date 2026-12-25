"""Fit I (F1): horario semanal de clases, reservas, lista de espera y asistencia (FT1) y reservas de los socios (FT2).

**Horario.** Cada línea del horario semanal es un tipo de clase un día de la semana a una hora, en una sala, con
un monitor y unas plazas («Pilates suelo, lunes 10:00, Sala 1, Marta, 12 plazas»). Una sala o un monitor no
pueden tener dos clases a la vez. Las clases de cada día salen del horario la primera vez que se miran (desde hoy
en adelante) y copian sala, monitor y plazas: cambiar el horario cambia las clases que aún no han empezado, nunca
las que ya pasaron. Quitar una línea del horario anula sus clases futuras y las reservas que tenían.

**Reservas y lista de espera.** Mientras quedan plazas, reservar da plaza; con la clase llena, el socio entra en
la lista de espera por orden de llegada. Cuando se libera una plaza (alguien anula o el centro sube las plazas),
el primero de la lista **sube solo** y queda marcado para que recepción le avise por WhatsApp (nada se envía
solo). La base de datos no deja que haya más reservas con plaza que plazas.

**Última hora (G1, 09/12).** Como Momence, bsport o WodBoard, la lista deja de subir sola `CORTE_ESPERA` antes
de la clase (60 minutos): a quien sube a última hora nadie le avisa a tiempo y acaba como «No vino». La plaza
que se libera después queda libre a la vista: la coge quien la reserve primero, también alguien de la lista
(desde su móvil o recepción con «Darle la plaza»), y «Hoy» avisa a recepción de las clases con plaza libre y
lista de espera. Anular sigue valiendo hasta que empieza la clase, pero dentro de `ANULACION_TARDE` (60 minutos)
queda como **anulada a última hora** (en la clase y en la ficha, junto a las faltas). El programa no cobra ni
castiga nada por ello: eso lo decide cada centro en sus normas, con su abogado.
Fuentes leídas el 09/12/2026: Momence (corte de la lista, «nadie es avisado después»),
https://help.momence.com/en/articles/12028307-waitlist-faq-s-classes; bsport («Stop automatic booking before the
session»), https://intercom.help/bsport-helpcenter/en/articles/16096632-waitlist-management; WodBoard (otro modo
de lista a partir de X horas antes), https://help.wodboard.com/article/99-waitlist; Glofox (ventana de anulación
tardía; quien anula dentro no recupera el crédito), https://support.glofox.com/hc/en-us/articles/46477528454676;
Mindbody («waitlist lock window» y política de anulación), https://www.mindbodyonline.com/business/education/product-waitlist-improvements.
Ninguna da un valor por defecto: los 60 minutos salen de los ejemplos de Momence y Glofox (una hora).

**Asistencia.** El monitor pasa lista en su tablet desde 15 minutos antes de la clase hasta que acaba el día:
«Vino» o «No vino» por cada reserva con plaza; quien llega sin reserva se apunta en la puerta si queda sitio. Un
monitor solo pasa lista en sus clases; dirección y recepción, en todas.

**Días de cierre y ausencias (repaso del 24/12).** Un festivo del centro no tiene clases: no se crean ni se
reservan. Si se marca cuando ya había reservas, esas clases se siguen viendo para anularlas y avisar a cada socio.
Si quien falta es el monitor, sus clases no se quitan solas (puede darlas otro): se avisa de cuáles son.

**Socios (FT2).** El socio entra en la página de reservas del centro (en su wifi) con su código de socio y su PIN
(con hash, como el del equipo). Solo ve las clases de los próximos 14 días con las plazas libres, nunca quién
más va, y solo puede reservar o anular lo suyo: el cliente sale de la sesión, nunca de lo que manda el móvil.
Reserva o anula hasta que empieza la clase.
"""

from __future__ import annotations

import re
import secrets
import sqlite3
from datetime import date, datetime, timedelta

from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .seguridad import hash_pin

DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
DIAS_PLURAL = ("los lunes", "los martes", "los miércoles", "los jueves", "los viernes", "los sábados",
               "los domingos")
DIAS_SOCIO = 14  # cuántos días por delante ve y reserva el socio
ANTES_ASISTENCIA = timedelta(minutes=15)
CORTE_ESPERA = timedelta(minutes=60)  # G1: la lista de espera deja de subir sola tanto antes de la clase
ANULACION_TARDE = timedelta(minutes=60)  # G1: anular dentro de este margen cuenta como «a última hora»


def _sube_sola(inicio: str, ahora: datetime) -> bool:
    """La lista de espera sube sola hasta `CORTE_ESPERA` antes de empezar la clase."""
    return ahora < datetime.fromisoformat(inicio) - CORTE_ESPERA


def es_tarde(inicio: str, ahora: datetime) -> bool:
    """Anular una plaza ahora sería «a última hora»: dentro de `ANULACION_TARDE` antes de la clase."""
    return ahora >= datetime.fromisoformat(inicio) - ANULACION_TARDE


def _cierre(conn: sqlite3.Connection, dia: str) -> str | None:
    """Motivo si ese día el centro está cerrado (festivo). Las ausencias de una persona no cierran el centro."""
    f = conn.execute("SELECT motivo FROM festivo WHERE fecha = ? AND persona_id IS NULL", (dia,)).fetchone()
    return f["motivo"] if f else None


# En un día de cierre solo se ven las clases que ya tenían a alguien, para anularlas y avisar.
_A_LA_VISTA = (" AND (NOT EXISTS (SELECT 1 FROM festivo f WHERE f.fecha = substr(c.inicio, 1, 10)"
               " AND f.persona_id IS NULL) OR EXISTS (SELECT 1 FROM reserva_clase v WHERE v.clase_id = c.id"
               " AND (v.estado != 'anulada' OR v.anulada_por = 'clase')))")


def _min(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _hhmm(minutos: int) -> str:
    return f"{minutos // 60:02d}:{minutos % 60:02d}"


def _texto(v: str | None, campo: str, maximo: int) -> str:
    v = " ".join((v or "").split())
    if not v or len(v) > maximo:
        raise DatoNoValido(f"{campo}: entre 1 y {maximo} letras.")
    return v


def _hora(v: str) -> str:
    if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", v or ""):
        raise DatoNoValido("La hora va como 10:30.")
    return v


# --- Tipos de clase ---------------------------------------------------------------------------------------------


def tipos(conn: sqlite3.Connection, todas: bool = False) -> list[dict]:
    sql = "SELECT id, nombre, duracion_min, plazas, activa FROM clase_tipo"
    sql += "" if todas else " WHERE activa = 1"
    return [dict(f) for f in conn.execute(sql + " ORDER BY nombre")]


def _valida_tipo(duracion_min: int, plazas: int) -> None:
    if not 15 <= duracion_min <= 240:
        raise DatoNoValido("La clase dura entre 15 y 240 minutos.")
    if not 1 <= plazas <= 200:
        raise DatoNoValido("Las plazas van de 1 a 200.")


def crear_tipo(conn: sqlite3.Connection, nombre: str, duracion_min: int, plazas: int) -> int:
    nombre = _texto(nombre, "Nombre de la clase", 60)
    _valida_tipo(duracion_min, plazas)
    if conn.execute("SELECT 1 FROM clase_tipo WHERE nombre = ?", (nombre,)).fetchone():
        raise DatoNoValido(f"Ya hay una clase que se llama «{nombre}».")
    return conn.execute("INSERT INTO clase_tipo (nombre, duracion_min, plazas) VALUES (?, ?, ?)",
                        (nombre, duracion_min, plazas)).lastrowid


def cambiar_tipo(conn: sqlite3.Connection, tipo_id: int, cambios: dict) -> None:
    """Nombre, duración y plazas que se proponen al poner la clase en el horario; o darla de baja (`activa`)."""
    t = conn.execute("SELECT * FROM clase_tipo WHERE id = ?", (tipo_id,)).fetchone()
    if not t:
        raise NoEncontrado("No existe ese tipo de clase.")
    nombre = _texto(cambios["nombre"], "Nombre de la clase", 60) if "nombre" in cambios else t["nombre"]
    duracion = cambios.get("duracion_min", t["duracion_min"])
    plazas = cambios.get("plazas", t["plazas"])
    _valida_tipo(duracion, plazas)
    if conn.execute("SELECT 1 FROM clase_tipo WHERE nombre = ? AND id != ?", (nombre, tipo_id)).fetchone():
        raise DatoNoValido(f"Ya hay una clase que se llama «{nombre}».")
    activa = int(cambios.get("activa", t["activa"]))
    conn.execute("UPDATE clase_tipo SET nombre = ?, duracion_min = ?, plazas = ?, activa = ? WHERE id = ?",
                 (nombre, duracion, plazas, activa, tipo_id))


# --- Horario semanal --------------------------------------------------------------------------------------------


def horario(conn: sqlite3.Connection) -> list[dict]:
    """Líneas del horario que siguen en vigor, por día y hora."""
    filas = conn.execute(
        "SELECT h.id, h.tipo_id, t.nombre AS tipo, h.dia_semana, h.hora, h.duracion_min, h.sala_id,"
        " s.nombre AS sala, h.persona_id, p.nombre AS monitor, h.plazas, h.desde, h.hasta"
        " FROM clase_horario h JOIN clase_tipo t ON t.id = h.tipo_id JOIN sala s ON s.id = h.sala_id"
        " JOIN persona p ON p.id = h.persona_id WHERE h.hasta IS NULL"
        " ORDER BY h.dia_semana, h.hora, s.nombre")
    salida = []
    for f in filas:
        d = dict(f)
        d["fin"] = _hhmm(_min(d["hora"]) + d["duracion_min"])
        d["dia"] = DIAS[d["dia_semana"]]
        salida.append(d)
    return salida


def _choque_horario(conn: sqlite3.Connection, dia: int, hora: str, duracion: int, sala_id: int, persona_id: int,
                    desde: str, salvo: int | None = None) -> None:
    ini, fin = _min(hora), _min(hora) + duracion
    if fin > 24 * 60:
        raise DatoNoValido("La clase tiene que acabar el mismo día.")
    for o in conn.execute(
            "SELECT h.id, h.hora, h.duracion_min, h.sala_id, h.persona_id, t.nombre, s.nombre AS sala,"
            " p.nombre AS monitor FROM clase_horario h JOIN clase_tipo t ON t.id = h.tipo_id"
            " JOIN sala s ON s.id = h.sala_id JOIN persona p ON p.id = h.persona_id"
            " WHERE h.dia_semana = ? AND h.hasta IS NULL AND h.id IS NOT ?",
            (dia, salvo)):
        oi = _min(o["hora"])
        of = oi + o["duracion_min"]
        if oi < fin and ini < of:
            franja = f"{o['nombre']} de {o['hora']} a {_hhmm(of)} {DIAS_PLURAL[dia]}"
            if o["sala_id"] == sala_id:
                raise DatoNoValido(f"{o['sala']} ya tiene {franja}.")
            if o["persona_id"] == persona_id:
                raise DatoNoValido(f"{o['monitor']} ya da {franja}.")


def citas_que_pisa(conn: sqlite3.Connection, horario_id: int, hoy: date) -> list[dict]:
    """F3 (FT4): citas de hoy en adelante (entrenamientos personales) que caen a la hora de una línea del horario, en
    la agenda de su monitor o en su sala. No impiden poner la clase (el horario es semanal y la cita, de un día):
    salen como aviso al guardarla para mover la cita. A partir de ahí la agenda ya no deja dar citas encima."""
    h = conn.execute("SELECT * FROM clase_horario WHERE id = ?", (horario_id,)).fetchone()
    if not h:
        raise NoEncontrado("No existe esa clase del horario.")
    fin = _hhmm(_min(h["hora"]) + h["duracion_min"])
    return [{**dict(c), "texto": f"{c['persona']} tiene «{c['servicio']}» con {c['cliente']} el "
                                 f"{_fecha_corta(c['inicio'])}"} for c in conn.execute(
        "SELECT ci.id, ci.inicio, ci.fin, p.nombre AS persona, s.nombre AS servicio,"
        " cl.nombre || COALESCE(' ' || cl.apellidos, '') AS cliente"
        " FROM cita ci JOIN persona p ON p.id = ci.persona_id JOIN servicio s ON s.id = ci.servicio_id"
        " JOIN cliente cl ON cl.id = ci.cliente_id"
        " WHERE ci.estado = 'pendiente'"
        " AND substr(ci.inicio, 1, 10) >= max(?, ?) AND (? IS NULL OR substr(ci.inicio, 1, 10) <= ?)"
        " AND CAST(strftime('%w', substr(ci.inicio, 1, 10)) AS INTEGER) = ?"
        " AND substr(ci.inicio, 12, 5) < ? AND substr(ci.fin, 12, 5) > ? AND (ci.persona_id = ? OR ci.sala_id = ?)"
        " ORDER BY ci.inicio LIMIT 20",
        (hoy.isoformat(), h["desde"], h["hasta"], h["hasta"], (h["dia_semana"] + 1) % 7, fin, h["hora"],
         h["persona_id"], h["sala_id"]))]


def ocupa(conn: sqlite3.Connection, inicio: str, fin: str, persona_id: int | None = None,
          sala_id: int | None = None) -> dict | None:
    """F3 (FT4): la primera clase que ocupa a ese monitor o esa sala en algún momento de [inicio, fin), del mismo
    día: las clases ya creadas que no están anuladas y las que saldrán del horario ese día. La agenda la usa para
    que un entrenamiento personal no caiga a la hora de una clase del entrenador ni en la sala de una clase."""
    if persona_id is None and sala_id is None:
        return None
    dia = inicio[:10]
    f = conn.execute(
        "SELECT t.nombre AS tipo, c.inicio, c.fin FROM clase c JOIN clase_tipo t ON t.id = c.tipo_id"
        " WHERE c.anulada IS NULL AND c.inicio < ? AND ? < c.fin AND (c.persona_id = ? OR c.sala_id = ?)"
        " ORDER BY c.inicio LIMIT 1", (fin, inicio, persona_id, sala_id)).fetchone()
    if f:
        return dict(f)
    for h in conn.execute(
            "SELECT h.id, h.hora, h.duracion_min, t.nombre AS tipo FROM clase_horario h JOIN clase_tipo t"
            " ON t.id = h.tipo_id WHERE h.dia_semana = ? AND h.desde <= ? AND (h.hasta IS NULL OR h.hasta >= ?)"
            " AND (h.persona_id = ? OR h.sala_id = ?) ORDER BY h.hora",
            (date.fromisoformat(dia).weekday(), dia, dia, persona_id, sala_id)):
        k_ini = f"{dia}T{h['hora']}"
        k_fin = f"{dia}T{_hhmm(_min(h['hora']) + h['duracion_min'])}"
        if k_ini < fin and inicio < k_fin and not conn.execute(
                "SELECT 1 FROM clase WHERE horario_id = ? AND inicio = ?", (h["id"], k_ini)).fetchone():
            return {"tipo": h["tipo"], "inicio": k_ini, "fin": k_fin}
    return None


def del_rango(conn: sqlite3.Connection, desde: date, hasta: date, hoy: date,
              persona_id: int | None = None) -> list[dict]:
    """Clases no anuladas entre dos días (ambos incluidos), para pintarlas en la agenda del monitor."""
    with transaccion(conn):
        asegurar(conn, desde, hasta, hoy)
    return [dict(f) for f in conn.execute(
        "SELECT c.id, t.nombre AS tipo, c.inicio, c.fin, c.persona_id, c.sala_id, s.nombre AS sala, c.plazas,"
        " (SELECT COUNT(*) FROM reserva_clase r WHERE r.clase_id = c.id AND r.estado = 'reservada') AS reservadas"
        " FROM clase c JOIN clase_tipo t ON t.id = c.tipo_id JOIN sala s ON s.id = c.sala_id"
        " WHERE c.anulada IS NULL AND substr(c.inicio, 1, 10) BETWEEN ? AND ? AND (? IS NULL OR c.persona_id = ?)"
        + _A_LA_VISTA + " ORDER BY c.inicio", (desde.isoformat(), hasta.isoformat(), persona_id, persona_id))]


def _valida_monitor_y_sala(conn: sqlite3.Connection, persona_id: int, sala_id: int) -> None:
    if not conn.execute("SELECT 1 FROM persona WHERE id = ? AND activa = 1", (persona_id,)).fetchone():
        raise DatoNoValido("Elige un monitor del equipo.")
    if not conn.execute("SELECT 1 FROM sala WHERE id = ? AND activa = 1", (sala_id,)).fetchone():
        raise DatoNoValido("Elige una sala del centro.")


def crear_horario(conn: sqlite3.Connection, tipo_id: int, dia_semana: int, hora: str, sala_id: int,
                  persona_id: int, hoy: date, plazas: int | None = None, duracion_min: int | None = None,
                  momento: datetime | None = None) -> int:
    t = conn.execute("SELECT * FROM clase_tipo WHERE id = ? AND activa = 1", (tipo_id,)).fetchone()
    if not t:
        raise DatoNoValido("Elige un tipo de clase de la lista.")
    if not 0 <= dia_semana <= 6:
        raise DatoNoValido("Elige el día de la semana.")
    hora = _hora(hora)
    plazas = t["plazas"] if plazas is None else plazas
    duracion = t["duracion_min"] if duracion_min is None else duracion_min
    _valida_tipo(duracion, plazas)
    _valida_monitor_y_sala(conn, persona_id, sala_id)
    _choque_horario(conn, dia_semana, hora, duracion, sala_id, persona_id, hoy.isoformat())
    momento = momento or datetime.now()
    return conn.execute(
        "INSERT INTO clase_horario (tipo_id, dia_semana, hora, duracion_min, sala_id, persona_id, plazas, desde,"
        " creado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (tipo_id, dia_semana, hora, duracion, sala_id, persona_id, plazas, hoy.isoformat(),
         momento.isoformat(timespec="seconds"))).lastrowid


def _horario_vigente(conn: sqlite3.Connection, horario_id: int, hoy: date) -> sqlite3.Row:
    h = conn.execute("SELECT * FROM clase_horario WHERE id = ?", (horario_id,)).fetchone()
    if not h:
        raise NoEncontrado("No existe esa clase del horario.")
    if h["hasta"] is not None:
        raise DatoNoValido("Esa clase ya no está en el horario.")
    return h


def cambiar_horario(conn: sqlite3.Connection, horario_id: int, cambios: dict, ahora: datetime) -> dict:
    """Cambia plazas, monitor o sala de una línea del horario y de sus clases que aún no han empezado.

    Bajar plazas por debajo de las reservas de alguna clase ya reservada no se deja. Si se suben, la lista de
    espera de esas clases sube sola. Devuelve cuántas clases cambian y quién ha subido de la lista.
    """
    h = _horario_vigente(conn, horario_id, ahora.date())
    plazas = cambios.get("plazas", h["plazas"])
    persona_id = cambios.get("persona_id", h["persona_id"])
    sala_id = cambios.get("sala_id", h["sala_id"])
    _valida_tipo(h["duracion_min"], plazas)
    _valida_monitor_y_sala(conn, persona_id, sala_id)
    _choque_horario(conn, h["dia_semana"], h["hora"], h["duracion_min"], sala_id, persona_id,
                    ahora.date().isoformat(), salvo=horario_id)
    with transaccion(conn):  # la de hoy, si ya pasó y nadie la había abierto, se queda como estaba
        asegurar(conn, ahora.date(), ahora.date(), ahora.date())
    futuras = conn.execute("SELECT id, inicio FROM clase WHERE horario_id = ? AND inicio > ? AND anulada IS NULL",
                           (horario_id, ahora.isoformat(timespec="minutes"))).fetchall()
    for c in futuras:
        n = _contar(conn, c["id"])["reservadas"]
        if plazas < n:
            raise DatoNoValido(f"La clase del {_fecha_corta(c['inicio'])} ya tiene {n} reservas: no se pueden "
                               f"dejar {plazas} plazas. Anula antes alguna reserva o deja al menos {n}.")
    subidos = []
    with transaccion(conn):
        conn.execute("UPDATE clase_horario SET plazas = ?, persona_id = ?, sala_id = ? WHERE id = ?",
                     (plazas, persona_id, sala_id, horario_id))
        for c in futuras:
            conn.execute("UPDATE clase SET plazas = ?, persona_id = ?, sala_id = ? WHERE id = ?",
                         (plazas, persona_id, sala_id, c["id"]))
            subidos += promover(conn, c["id"], ahora)
    return {"clases": len(futuras), "subidos": subidos}


def quitar_horario(conn: sqlite3.Connection, horario_id: int, persona_id: int, ahora: datetime) -> dict:
    """Quita una línea del horario desde hoy: sus clases que no han empezado se anulan con sus reservas."""
    _horario_vigente(conn, horario_id, ahora.date())
    with transaccion(conn):
        # La clase de hoy se crea antes (si aún no estaba) para poder anularla: así no reaparece más tarde.
        asegurar(conn, ahora.date(), ahora.date(), ahora.date())
        conn.execute("UPDATE clase_horario SET hasta = ? WHERE id = ?", (ahora.date().isoformat(), horario_id))
        afectadas = 0
        clases = conn.execute("SELECT id FROM clase WHERE horario_id = ? AND inicio > ? AND anulada IS NULL",
                              (horario_id, ahora.isoformat(timespec="minutes"))).fetchall()
        for c in clases:
            afectadas += _anular(conn, c["id"], "Clase quitada del horario", persona_id, ahora)
    return {"clases": len(clases), "reservas_anuladas": afectadas}


# --- Clases de cada día -----------------------------------------------------------------------------------------


def _fecha_corta(inicio: str) -> str:
    d = datetime.fromisoformat(inicio)
    return f"{DIAS[d.weekday()]} {d.day:02d}/{d.month:02d} a las {inicio[11:16]}"


def asegurar(conn: sqlite3.Connection, desde: date, hasta: date, hoy: date) -> None:
    """Crea las clases del horario entre `desde` y `hasta` (ambos incluidos) que aún no existen, desde hoy. Ni en
    los días de cierre ni la de una hora que ya había pasado cuando la línea se puso en el horario."""
    dia = max(desde, hoy)
    lineas = conn.execute("SELECT * FROM clase_horario").fetchall()
    while dia <= hasta:
        iso = dia.isoformat()
        for h in () if lineas and _cierre(conn, iso) else lineas:
            if h["dia_semana"] != dia.weekday() or h["desde"] > iso or (h["hasta"] is not None and h["hasta"] < iso):
                continue
            inicio = f"{iso}T{h['hora']}"
            if inicio < h["creado"][:16]:
                continue
            fin = (datetime.fromisoformat(inicio) + timedelta(minutes=h["duracion_min"])).isoformat(timespec="minutes")
            conn.execute(
                "INSERT OR IGNORE INTO clase (horario_id, tipo_id, inicio, fin, sala_id, persona_id, plazas)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (h["id"], h["tipo_id"], inicio, fin, h["sala_id"], h["persona_id"], h["plazas"]))
        dia += timedelta(days=1)


def _contar(conn: sqlite3.Connection, clase_id: int) -> dict:
    f = conn.execute(
        "SELECT SUM(estado = 'reservada') AS r, SUM(estado = 'espera') AS e,"
        " SUM(estado = 'reservada' AND asistencia = 'vino') AS v,"
        " SUM(estado = 'reservada' AND subio IS NOT NULL AND avisado IS NULL) AS s"
        " FROM reserva_clase WHERE clase_id = ?", (clase_id,)).fetchone()
    return {"reservadas": f["r"] or 0, "espera": f["e"] or 0, "vinieron": f["v"] or 0, "sin_avisar": f["s"] or 0}


_SELECT_CLASE = (
    "SELECT c.id, c.horario_id, c.tipo_id, t.nombre AS tipo, c.inicio, c.fin, c.sala_id, s.nombre AS sala,"
    " c.persona_id, p.nombre AS monitor, c.plazas, c.anulada, c.anulada_en"
    " FROM clase c JOIN clase_tipo t ON t.id = c.tipo_id JOIN sala s ON s.id = c.sala_id"
    " JOIN persona p ON p.id = c.persona_id")


def _con_estado(fila: sqlite3.Row, conn: sqlite3.Connection, ahora: datetime) -> dict:
    d = dict(fila)
    d.update(_contar(conn, d["id"]))
    d["libres"] = max(0, d["plazas"] - d["reservadas"])
    momento = ahora.isoformat(timespec="minutes")
    d["empezada"] = d["inicio"] <= momento
    d["terminada"] = d["fin"] <= momento
    d["cierre"] = _cierre(conn, d["inicio"][:10])  # sigue a la vista porque tenía gente: hay que anularla y avisar
    if d["anulada"]:
        d["estado"] = "anulada"
    elif d["terminada"]:
        d["estado"] = "terminada"
    elif d["libres"] == 0:
        d["estado"] = "llena"
    else:
        d["estado"] = "con_plazas"
    return d


def semana(conn: sqlite3.Connection, lunes: date, ahora: datetime, persona_id: int | None = None) -> dict:
    """Clases de los 7 días desde `lunes` con plazas, reservas y lista de espera (para el equipo)."""
    domingo = lunes + timedelta(days=6)
    with transaccion(conn):
        asegurar(conn, lunes, domingo, ahora.date())
    sql = _SELECT_CLASE + " WHERE c.inicio >= ? AND c.inicio < ?" + _A_LA_VISTA
    args: list = [lunes.isoformat(), (domingo + timedelta(days=1)).isoformat()]
    if persona_id is not None:
        sql += " AND c.persona_id = ?"
        args.append(persona_id)
    clases = [_con_estado(f, conn, ahora) for f in conn.execute(sql + " ORDER BY c.inicio, s.nombre", args)]
    return {"desde": lunes.isoformat(), "hasta": domingo.isoformat(), "clases": clases}


def del_dia(conn: sqlite3.Connection, dia: date, ahora: datetime) -> list[dict]:
    with transaccion(conn):
        asegurar(conn, dia, dia, ahora.date())
    return [_con_estado(f, conn, ahora) for f in conn.execute(
        _SELECT_CLASE + " WHERE substr(c.inicio, 1, 10) = ?" + _A_LA_VISTA + " ORDER BY c.inicio, s.nombre",
        (dia.isoformat(),))]


def en_dias(conn: sqlite3.Connection, desde: date, hasta: date, ahora: datetime,
            persona_id: int | None = None) -> list[dict]:
    """Clases por empezar a las que afecta cerrar esos días: las que ya tienen a alguien si cierra el centro o, si
    falta un monitor, todas las suyas (alguien tiene que darlas o hay que anularlas)."""
    if persona_id is not None:
        with transaccion(conn):
            asegurar(conn, desde, hasta, ahora.date())
    return [{"id": f["id"], "tipo": f["tipo"], "inicio": f["inicio"], "monitor": f["monitor"], "reservas": f["n"]}
            for f in conn.execute(
                "SELECT c.id, t.nombre AS tipo, c.inicio, p.nombre AS monitor, (SELECT COUNT(*) FROM reserva_clase r"
                " WHERE r.clase_id = c.id AND r.estado != 'anulada') AS n FROM clase c"
                " JOIN clase_tipo t ON t.id = c.tipo_id JOIN persona p ON p.id = c.persona_id"
                " WHERE c.anulada IS NULL AND c.inicio > ? AND substr(c.inicio, 1, 10) BETWEEN ? AND ?"
                " AND (c.persona_id = ? OR (? IS NULL AND n > 0)) ORDER BY c.inicio, c.id",
                (ahora.isoformat(timespec="minutes"), desde.isoformat(), hasta.isoformat(), persona_id, persona_id))]


def reabrir_dias(conn: sqlite3.Connection, dias: list[str], ahora: datetime) -> None:
    """Al quitar un festivo: si alguien anuló mientras estaba puesto, su plaza es del primero de la lista."""
    for dia in dias:
        for c in conn.execute("SELECT id FROM clase WHERE anulada IS NULL AND inicio > ? AND substr(inicio, 1, 10) = ?"
                              " ORDER BY inicio", (ahora.isoformat(timespec="minutes"), dia)).fetchall():
            promover(conn, c["id"], ahora)


def lineas_de(conn: sqlite3.Connection, columna: str, valor: int) -> int:
    """Cuántas líneas del horario en vigor da esa persona (`persona_id`) o se dan en esa sala (`sala_id`)."""
    if columna not in ("persona_id", "sala_id"):
        raise ValueError(columna)
    return conn.execute(f"SELECT COUNT(*) FROM clase_horario WHERE {columna} = ? AND hasta IS NULL",
                        (valor,)).fetchone()[0]


def _clase(conn: sqlite3.Connection, clase_id: int) -> sqlite3.Row:
    c = conn.execute("SELECT * FROM clase WHERE id = ?", (clase_id,)).fetchone()
    if not c:
        raise NoEncontrado("No existe esa clase.")
    return c


def detalle(conn: sqlite3.Connection, clase_id: int, ahora: datetime) -> dict:
    """La clase con sus reservas (quién, si vino, si subió de la lista y si ya se le avisó) y su lista de espera."""
    fila = conn.execute(_SELECT_CLASE + " WHERE c.id = ?", (clase_id,)).fetchone()
    if not fila:
        raise NoEncontrado("No existe esa clase.")
    d = _con_estado(fila, conn, ahora)
    reservas = [dict(r) for r in conn.execute(
        "SELECT r.id, r.cliente_id, cl.nombre || COALESCE(' ' || cl.apellidos, '') AS cliente, cl.telefono,"
        " r.estado, r.origen, r.creada, r.subio, r.avisado, r.asistencia, r.anulada_en, r.anulada_por, r.tarde,"
        " json_extract(cl.ficha, '$.limitaciones') AS limitaciones"
        " FROM reserva_clase r JOIN cliente cl ON cl.id = r.cliente_id WHERE r.clase_id = ?"
        " ORDER BY r.creada, r.id", (clase_id,))]
    d["reservas"] = [r for r in reservas if r["estado"] == "reservada"]
    d["reservas"].sort(key=lambda r: r["cliente"].casefold())
    for r in d["reservas"]:  # F3: con cuota, con bono (cuántas le quedan) o a cobrar suelta; y si debe recibos
        r.update(pago_de(conn, r["cliente_id"], d["inicio"][:10]))
        r["gasto_bono"] = conn.execute("SELECT bono_uso_id IS NOT NULL FROM reserva_clase WHERE id = ?",
                                       (r["id"],)).fetchone()[0] == 1
    d["lista_espera"] = [r for r in reservas if r["estado"] == "espera"]
    for i, r in enumerate(d["lista_espera"], start=1):
        r["posicion"] = i
    d["anuladas"] = [r for r in reservas if r["estado"] == "anulada"]
    d["lista_sube_sola"] = _sube_sola(d["inicio"], ahora)
    d["pasa_lista"] = not d["anulada"] and ahora >= datetime.fromisoformat(d["inicio"]) - ANTES_ASISTENCIA \
        and ahora.date() == datetime.fromisoformat(d["inicio"]).date()
    return d


def _plazas_ocupadas(conn: sqlite3.Connection, clase_id: int) -> int:
    return conn.execute("SELECT COUNT(*) FROM reserva_clase WHERE clase_id = ? AND estado = 'reservada'",
                        (clase_id,)).fetchone()[0]


def promover(conn: sqlite3.Connection, clase_id: int, ahora: datetime) -> list[dict]:
    """Sube de la lista de espera, por orden de llegada, a tantos como plazas libres haya. Devuelve quiénes.

    A menos de `CORTE_ESPERA` del inicio ya no sube nadie solo: la plaza queda libre para quien la coja. Quien ya
    tiene plaza en otra clase a esa hora no sube (no puede ir a las dos): conserva su sitio y sube el siguiente.
    """
    c = _clase(conn, clase_id)
    if c["anulada"] or not _sube_sola(c["inicio"], ahora) or _cierre(conn, c["inicio"][:10]):
        return []
    subidos = []
    with transaccion(conn):
        while _plazas_ocupadas(conn, clase_id) < c["plazas"]:
            r = conn.execute("SELECT r.id, r.cliente_id, cl.nombre FROM reserva_clase r JOIN cliente cl"
                             " ON cl.id = r.cliente_id WHERE r.clase_id = ? AND r.estado = 'espera'"
                             " AND NOT EXISTS (SELECT 1 FROM reserva_clase o JOIN clase k ON k.id = o.clase_id"
                             "  WHERE o.cliente_id = r.cliente_id AND o.estado = 'reservada' AND k.anulada IS NULL"
                             "  AND k.inicio < ? AND ? < k.fin)"
                             " ORDER BY r.creada, r.id LIMIT 1", (clase_id, c["fin"], c["inicio"])).fetchone()
            if not r:
                break
            conn.execute("UPDATE reserva_clase SET estado = 'reservada', subio = ? WHERE id = ?",
                         (ahora.isoformat(timespec="seconds"), r["id"]))
            subidos.append({"reserva_id": r["id"], "cliente_id": r["cliente_id"], "nombre": r["nombre"]})
    return subidos


def _promover_donde_espera(conn: sqlite3.Connection, cliente_ids: list[int], c: sqlite3.Row, ahora: datetime) -> None:
    """Al dejar una clase, quizá pueda subir en otra a la misma hora en la que esperaba y había sitio. Sale en
    «Hoy» para avisarle, como cualquiera que sube solo."""
    for cliente_id in cliente_ids:
        for f in conn.execute(
                "SELECT k.id FROM reserva_clase r JOIN clase k ON k.id = r.clase_id WHERE r.cliente_id = ?"
                " AND r.estado = 'espera' AND k.id != ? AND k.inicio < ? AND ? < k.fin",
                (cliente_id, c["id"], c["fin"], c["inicio"])).fetchall():
            promover(conn, f["id"], ahora)


def reservar(conn: sqlite3.Connection, clase_id: int, cliente_id: int, ahora: datetime, origen: str = "centro",
             persona_id: int | None = None) -> dict:
    """Plaza si queda; si no, lista de espera. El socio reserva hasta que empieza la clase y con 14 días de
    margen; el centro puede apuntar a alguien hasta que acaba (quien llega sin reserva, en la puerta)."""
    c = _clase(conn, clase_id)
    momento = ahora.isoformat(timespec="minutes")
    if c["anulada"]:
        raise DatoNoValido(f"La clase está anulada: {c['anulada']}.")
    cierre = _cierre(conn, c["inicio"][:10])
    if cierre:
        raise DatoNoValido(f"Ese día el centro está cerrado ({cierre}).")
    if origen == "socio":
        if c["inicio"] <= momento:
            raise DatoNoValido("La clase ya ha empezado: ya no se puede reservar.")
        if c["inicio"][:10] > (ahora.date() + timedelta(days=DIAS_SOCIO)).isoformat():
            raise DatoNoValido(f"Se reserva con {DIAS_SOCIO} días de antelación como mucho.")
    elif c["fin"] <= momento:
        raise DatoNoValido("La clase ya ha terminado.")
    cl = conn.execute("SELECT id, nombre FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
    if not cl:
        raise NoEncontrado("No existe ese socio.")
    ya = conn.execute("SELECT id, estado FROM reserva_clase WHERE clase_id = ? AND cliente_id = ?"
                      " AND estado != 'anulada'", (clase_id, cliente_id)).fetchone()
    # G1: alguien de la lista coge una plaza libre (la que queda a última hora, cuando la lista ya no sube sola). En
    # recepción también con la clase empezada, como quien llega sin reserva; el socio ya se ha parado arriba.
    coge_plaza = bool(ya) and ya["estado"] == "espera" and _plazas_ocupadas(conn, clase_id) < c["plazas"]
    if ya and not coge_plaza:
        que = "plaza" if ya["estado"] == "reservada" else "sitio en la lista de espera"
        raise DatoNoValido(f"{cl['nombre']} ya tiene {que} en esta clase.")
    otra = conn.execute(
        "SELECT t.nombre, c.inicio FROM reserva_clase r JOIN clase c ON c.id = r.clase_id"
        " JOIN clase_tipo t ON t.id = c.tipo_id WHERE r.cliente_id = ? AND r.estado = 'reservada'"
        " AND c.anulada IS NULL AND c.id != ? AND c.inicio < ? AND ? < c.fin", (cliente_id, clase_id, c["fin"],
                                                                               c["inicio"])).fetchone()
    if otra:
        raise DatoNoValido(f"{cl['nombre']} ya tiene plaza en {otra['nombre']} a las {otra['inicio'][11:16]}, "
                           "que coincide con esta.")
    if coge_plaza:
        with transaccion(conn):  # se ha avisado sola: no sale en «Hoy» para avisarla
            conn.execute("UPDATE reserva_clase SET estado = 'reservada', subio = ?, avisado = ? WHERE id = ?",
                         (ahora.isoformat(timespec="seconds"), ahora.isoformat(timespec="seconds"), ya["id"]))
        return {"id": ya["id"], "estado": "reservada", "posicion": None}
    with transaccion(conn):
        con_plaza = _plazas_ocupadas(conn, clase_id) < c["plazas"]
        if not con_plaza and c["inicio"] <= momento:
            raise DatoNoValido("La clase ya ha empezado y está llena.")
        rid = conn.execute(
            "INSERT INTO reserva_clase (clase_id, cliente_id, estado, origen, persona_id, creada)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (clase_id, cliente_id, "reservada" if con_plaza else "espera", origen, persona_id,
             ahora.isoformat(timespec="seconds"))).lastrowid
    posicion = None
    if not con_plaza:
        posicion = conn.execute("SELECT COUNT(*) FROM reserva_clase WHERE clase_id = ? AND estado = 'espera'"
                                " AND (creada, id) <= (SELECT creada, id FROM reserva_clase WHERE id = ?)",
                                (clase_id, rid)).fetchone()[0]
    return {"id": rid, "estado": "reservada" if con_plaza else "espera", "posicion": posicion}


def anular_reserva(conn: sqlite3.Connection, reserva_id: int, ahora: datetime, por: str = "centro",
                   cliente_id: int | None = None) -> dict:
    """Anula una reserva (o sale de la lista de espera). Si tenía plaza, el primero de la lista sube solo.

    Con `cliente_id` (el socio desde su móvil) solo vale si la reserva es suya.
    """
    r = conn.execute("SELECT * FROM reserva_clase WHERE id = ?", (reserva_id,)).fetchone()
    if not r or (cliente_id is not None and r["cliente_id"] != cliente_id):
        raise NoEncontrado("No existe esa reserva.")
    if r["estado"] == "anulada":
        raise DatoNoValido("Esa reserva ya está anulada.")
    c = _clase(conn, r["clase_id"])
    if c["inicio"] <= ahora.isoformat(timespec="minutes"):
        raise DatoNoValido("La clase ya ha empezado: la reserva ya no se anula (en la lista se marca «No vino»).")
    if cliente_id is not None and r["asistencia"]:  # si no, el socio recuperaría la sesión del bono con la clase dada
        raise DatoNoValido("Ya han pasado lista en esta clase: habla con recepción.")
    with transaccion(conn):
        tarde = 1 if r["estado"] == "reservada" and es_tarde(c["inicio"], ahora) else None
        devolver_bono(conn, reserva_id)  # la lista se pasa desde 15 minutos antes: pudo gastar ya su sesión
        conn.execute("UPDATE reserva_clase SET estado = 'anulada', asistencia = NULL, asistencia_por = NULL,"
                     " asistencia_en = NULL, anulada_en = ?, anulada_por = ?, tarde = ? WHERE id = ?",
                     (ahora.isoformat(timespec="seconds"), por, tarde, reserva_id))
        subidos = promover(conn, r["clase_id"], ahora) if r["estado"] == "reservada" else []
        if r["estado"] == "reservada":
            _promover_donde_espera(conn, [r["cliente_id"]], c, ahora)
    return {"subidos": subidos}


def _anular(conn: sqlite3.Connection, clase_id: int, motivo: str, persona_id: int, ahora: datetime) -> int:
    momento = ahora.isoformat(timespec="seconds")
    vivas = conn.execute("SELECT id, cliente_id, estado FROM reserva_clase WHERE clase_id = ? AND estado != 'anulada'",
                         (clase_id,)).fetchall()
    for r in vivas:
        devolver_bono(conn, r["id"])
    n = conn.execute("UPDATE reserva_clase SET estado = 'anulada', asistencia = NULL, asistencia_por = NULL,"
                     " asistencia_en = NULL, anulada_en = ?, anulada_por = 'clase'"
                     " WHERE clase_id = ? AND estado != 'anulada'", (momento, clase_id)).rowcount
    conn.execute("UPDATE clase SET anulada = ?, anulada_por = ?, anulada_en = ? WHERE id = ?",
                 (motivo, persona_id, momento, clase_id))
    _promover_donde_espera(conn, [r["cliente_id"] for r in vivas if r["estado"] == "reservada"],
                           _clase(conn, clase_id), ahora)
    return n


def anular_clase(conn: sqlite3.Connection, clase_id: int, motivo: str, persona_id: int, ahora: datetime) -> dict:
    """Anula una clase que aún no ha empezado (monitor enfermo, avería…): sus reservas quedan anuladas y la
    pantalla da el aviso de WhatsApp para cada socio que tenía plaza o estaba en la lista."""
    c = _clase(conn, clase_id)
    motivo = _texto(motivo, "Motivo", 200)
    if c["anulada"]:
        raise DatoNoValido("Esa clase ya está anulada.")
    if c["inicio"] <= ahora.isoformat(timespec="minutes"):
        raise DatoNoValido("La clase ya ha empezado: no se puede anular.")
    with transaccion(conn):
        n = _anular(conn, clase_id, motivo, persona_id, ahora)
    return {"reservas_anuladas": n}


def marcar_asistencia(conn: sqlite3.Connection, reserva_id: int, asistencia: str | None, persona_id: int,
                      rol: str, ahora: datetime) -> None:
    """«Vino» o «No vino» (o quitar la marca, `None`) en una reserva con plaza, desde 15 minutos antes de la
    clase hasta que acaba el día. Un monitor solo en sus clases."""
    if asistencia not in ("vino", "no_vino", None):
        raise DatoNoValido("La asistencia es «vino» o «no_vino».")
    r = conn.execute("SELECT * FROM reserva_clase WHERE id = ?", (reserva_id,)).fetchone()
    if not r:
        raise NoEncontrado("No existe esa reserva.")
    c = _clase(conn, r["clase_id"])
    if rol == "profesional" and c["persona_id"] != persona_id:
        raise PermissionError("Solo pasa lista el monitor de la clase (o dirección y recepción).")
    if r["estado"] != "reservada":
        raise DatoNoValido("Solo se pasa lista a quien tiene plaza.")
    if c["anulada"]:
        raise DatoNoValido("La clase está anulada.")
    inicio = datetime.fromisoformat(c["inicio"])
    if ahora < inicio - ANTES_ASISTENCIA or ahora.date() != inicio.date():
        raise DatoNoValido("La lista se pasa el día de la clase, desde 15 minutos antes.")
    with transaccion(conn):
        conn.execute("UPDATE reserva_clase SET asistencia = ?, asistencia_por = ?, asistencia_en = ? WHERE id = ?",
                     (asistencia, persona_id if asistencia else None,
                      ahora.isoformat(timespec="seconds") if asistencia else None, reserva_id))
        if asistencia == "vino":
            gastar_bono(conn, reserva_id)
        else:
            devolver_bono(conn, reserva_id)


# --- Cómo paga el socio la clase (F3, FT4) -----------------------------------------------------------------------
# Con su cuota del mes, o con una sesión de un bono de clases (un bono del servicio «Clase suelta», que se vende en
# la caja como cualquier bono). La sesión se gasta al pasar lista («Vino») y vuelve al bono si se quita la marca o se
# cambia a «No vino». Quien no tiene ni cuota ni bono puede reservar igual: sale marcado para cobrarle la clase
# suelta en recepción. Quien tiene recibos devueltos sin pagar sale con lo que debe.


def _bono_de_clases(conn: sqlite3.Connection, cliente_id: int, dia: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT b.id, b.servicio_id, b.sesiones_total - b.sesiones_usadas AS quedan FROM bono b"
        " JOIN servicio s ON s.id = b.servicio_id WHERE s.solo_caja = 1 AND b.cliente_id = ? AND b.anulado = 0"
        " AND b.sesiones_usadas < b.sesiones_total AND (b.caduca IS NULL OR b.caduca >= ?)"
        " AND substr(b.vendido, 1, 10) <= ?"  # una clase de antes de comprar el bono no lo gasta
        " ORDER BY b.caduca IS NULL, b.caduca, b.id LIMIT 1", (cliente_id, dia, dia)).fetchone()


def pago_de(conn: sqlite3.Connection, cliente_id: int, dia: str) -> dict:
    """«cuota», «bono» (con las clases que le quedan) o «sin», y lo que debe de recibos devueltos."""
    from . import cuotas
    debe = cuotas._debe(conn, cliente_id)
    if conn.execute("SELECT 1 FROM cuota WHERE cliente_id = ? AND desde <= ? AND (hasta IS NULL OR hasta >= ?)",
                    (cliente_id, dia, dia)).fetchone():
        return {"pago": "cuota", "quedan": None, "debe_cent": debe}
    b = _bono_de_clases(conn, cliente_id, dia)
    return {"pago": "bono" if b else "sin", "quedan": b["quedan"] if b else None, "debe_cent": debe}


def gastar_bono(conn: sqlite3.Connection, reserva_id: int) -> int | None:
    """Al marcar «Vino»: si el socio no tiene cuota ese día, gasta una sesión de su bono de clases (si tiene).
    Devuelve las que le quedan, o None si no se gastó nada. Una reserva gasta como mucho una sesión."""
    from . import bonos

    r = conn.execute("SELECT r.cliente_id, r.bono_uso_id, c.inicio FROM reserva_clase r JOIN clase c"
                     " ON c.id = r.clase_id WHERE r.id = ?", (reserva_id,)).fetchone()
    if r["bono_uso_id"] is not None or pago_de(conn, r["cliente_id"], r["inicio"][:10])["pago"] != "bono":
        return None
    suelto = conn.execute(  # ya se gastó en la caja, ese día, para esta clase: se apunta esa y no otra
        "SELECT u.id, u.bono_id FROM bono_uso u JOIN bono b ON b.id = u.bono_id JOIN servicio s ON s.id = b.servicio_id"
        " WHERE b.cliente_id = ? AND s.solo_caja = 1 AND u.cita_id IS NULL AND substr(u.fecha, 1, 10) = ?"
        " AND NOT EXISTS (SELECT 1 FROM reserva_clase x WHERE x.bono_uso_id = u.id) ORDER BY u.id LIMIT 1",
        (r["cliente_id"], r["inicio"][:10])).fetchone()
    if suelto:
        conn.execute("UPDATE reserva_clase SET bono_uso_id = ? WHERE id = ?", (suelto["id"], reserva_id))
        return bonos.restantes(conn, suelto["bono_id"])
    b = _bono_de_clases(conn, r["cliente_id"], r["inicio"][:10])
    quedan = bonos.descontar_sesion(conn, b["id"], cliente_id=r["cliente_id"], servicio_id=b["servicio_id"],
                                    fecha=r["inicio"])
    uso = conn.execute("SELECT id FROM bono_uso WHERE bono_id = ? ORDER BY id DESC LIMIT 1", (b["id"],)).fetchone()
    conn.execute("UPDATE reserva_clase SET bono_uso_id = ? WHERE id = ?", (uso["id"], reserva_id))
    return quedan


def devolver_bono(conn: sqlite3.Connection, reserva_id: int) -> bool:
    """La sesión que gastó la reserva vuelve a su bono (al quitar «Vino» o cambiarlo a «No vino»)."""
    r = conn.execute("SELECT bono_uso_id FROM reserva_clase WHERE id = ?", (reserva_id,)).fetchone()
    if not r or r["bono_uso_id"] is None:
        return False
    uso = conn.execute("SELECT bono_id FROM bono_uso WHERE id = ?", (r["bono_uso_id"],)).fetchone()
    conn.execute("UPDATE reserva_clase SET bono_uso_id = NULL WHERE id = ?", (reserva_id,))
    if uso:
        conn.execute("UPDATE bono SET sesiones_usadas = sesiones_usadas - 1 WHERE id = ?", (uso["bono_id"],))
        conn.execute("DELETE FROM bono_uso WHERE id = ?", (r["bono_uso_id"],))
    return True


def marcar_avisado(conn: sqlite3.Connection, reserva_id: int, persona_id: int, ahora: datetime) -> None:
    r = conn.execute("SELECT subio FROM reserva_clase WHERE id = ? AND estado = 'reservada'", (reserva_id,)).fetchone()
    if not r or not r["subio"]:
        raise NoEncontrado("No hay aviso pendiente para esa reserva.")
    conn.execute("UPDATE reserva_clase SET avisado = ?, avisado_por = ? WHERE id = ?",
                 (ahora.isoformat(timespec="seconds"), persona_id, reserva_id))


def texto_subio(nombre: str, tipo: str, inicio: str, centro: str) -> str:
    return (f"Hola, {nombre}: se ha liberado una plaza y ya la tienes en {tipo} el {_fecha_corta(inicio)}. "
            f"Si al final no puedes venir, anúlala para que pase al siguiente. {centro}")


def texto_anulada(nombre: str, tipo: str, inicio: str, motivo: str, centro: str) -> str:
    return (f"Hola, {nombre}: sentimos avisarte de que la clase de {tipo} del {_fecha_corta(inicio)} se ha "
            f"anulado ({motivo}). Puedes reservar otra en la página de reservas. {centro}")


def libres_con_espera(conn: sqlite3.Connection, ahora: datetime) -> list[dict]:
    """Clases de hoy que aún no han empezado con plaza libre y gente en la lista de espera: pasa cuando se libera
    una plaza a última hora y la lista ya no sube sola (G1). Recepción decide a quién llamar."""
    salida = []
    for f in conn.execute(_SELECT_CLASE + " WHERE c.anulada IS NULL AND c.inicio > ? AND substr(c.inicio, 1, 10) = ?"
                          " ORDER BY c.inicio", (ahora.isoformat(timespec="minutes"), ahora.date().isoformat())):
        d = _con_estado(f, conn, ahora)
        if d["libres"] > 0 and d["espera"] > 0 and not d["cierre"]:
            salida.append({"clase_id": d["id"], "tipo": d["tipo"], "inicio": d["inicio"], "libres": d["libres"],
                           "espera": d["espera"]})
    return salida


def subidas_sin_avisar(conn: sqlite3.Connection, ahora: datetime, centro: str) -> list[dict]:
    """Quienes subieron de la lista de espera a una clase que aún no ha empezado y no han sido avisados."""
    filas = conn.execute(
        "SELECT r.id, r.cliente_id, cl.nombre, cl.apellidos, cl.telefono, t.nombre AS tipo, c.inicio, c.id AS clase_id,"
        " r.subio FROM reserva_clase r JOIN clase c ON c.id = r.clase_id JOIN clase_tipo t ON t.id = c.tipo_id"
        " JOIN cliente cl ON cl.id = r.cliente_id WHERE r.estado = 'reservada' AND r.subio IS NOT NULL"
        " AND r.avisado IS NULL AND c.anulada IS NULL AND c.inicio > ?"
        " AND NOT EXISTS (SELECT 1 FROM festivo f WHERE f.fecha = substr(c.inicio, 1, 10) AND f.persona_id IS NULL)"
        " ORDER BY c.inicio",
        (ahora.isoformat(timespec="minutes"),))
    return [{**dict(f), "whatsapp": texto_subio(f["nombre"], f["tipo"], f["inicio"], centro)} for f in filas]


def anuladas_por_avisar(conn: sqlite3.Connection, clase_id: int, centro: str) -> list[dict]:
    """Socios de una clase anulada, con el WhatsApp ya escrito (lo manda la persona)."""
    c = conn.execute(_SELECT_CLASE + " WHERE c.id = ?", (clase_id,)).fetchone()
    if not c or not c["anulada"]:
        return []
    return [{**dict(f), "whatsapp": texto_anulada(f["nombre"], c["tipo"], c["inicio"], c["anulada"], centro)}
            for f in conn.execute(
                "SELECT r.id, cl.nombre, cl.apellidos, cl.telefono FROM reserva_clase r JOIN cliente cl"
                " ON cl.id = r.cliente_id WHERE r.clase_id = ? AND r.anulada_por = 'clase' ORDER BY cl.nombre",
                (clase_id,))]


def de_cliente(conn: sqlite3.Connection, cliente_id: int, ahora: datetime) -> dict:
    """Próximas reservas del socio y su asistencia de los últimos 90 días (para su ficha)."""
    momento = ahora.isoformat(timespec="minutes")
    base = ("SELECT r.id, r.estado, r.asistencia, r.subio, c.id AS clase_id, t.nombre AS tipo, c.inicio, c.fin,"
            " s.nombre AS sala, p.nombre AS monitor, c.anulada FROM reserva_clase r JOIN clase c ON c.id = r.clase_id"
            " JOIN clase_tipo t ON t.id = c.tipo_id JOIN sala s ON s.id = c.sala_id"
            " JOIN persona p ON p.id = c.persona_id WHERE r.cliente_id = ?")
    proximas = [dict(f) for f in conn.execute(base + " AND r.estado != 'anulada' AND c.inicio > ? ORDER BY c.inicio",
                                              (cliente_id, momento))]
    for r in proximas:
        if r["estado"] == "espera":
            r["posicion"] = _posicion(conn, r["id"])
    desde = (ahora - timedelta(days=90)).isoformat(timespec="minutes")
    pasadas = [dict(f) for f in conn.execute(
        base + " AND r.estado = 'reservada' AND c.anulada IS NULL AND c.inicio <= ? AND c.inicio >= ?"
        " ORDER BY c.inicio DESC", (cliente_id, momento, desde))]
    cl = conn.execute("SELECT socio_codigo, socio_pin_hash IS NOT NULL AS con_pin FROM cliente WHERE id = ?",
                      (cliente_id,)).fetchone()
    if not cl:
        raise NoEncontrado("No existe ese cliente.")
    tarde = conn.execute(
        "SELECT COUNT(*) FROM reserva_clase r JOIN clase c ON c.id = r.clase_id WHERE r.cliente_id = ?"
        " AND r.estado = 'anulada' AND r.tarde = 1 AND c.inicio <= ? AND c.inicio >= ?",
        (cliente_id, momento, desde)).fetchone()[0]
    return {"proximas": proximas, "pasadas": pasadas,
            "vino": sum(1 for r in pasadas if r["asistencia"] == "vino"),
            "no_vino": sum(1 for r in pasadas if r["asistencia"] == "no_vino"),
            "anuladas_tarde": tarde,
            "acceso": {"codigo": cl["socio_codigo"], "con_pin": bool(cl["con_pin"])}}


def _posicion(conn: sqlite3.Connection, reserva_id: int) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM reserva_clase a JOIN reserva_clase b ON a.clase_id = b.clase_id"
        " WHERE b.id = ? AND a.estado = 'espera' AND (a.creada, a.id) <= (b.creada, b.id)", (reserva_id,)).fetchone()[0]


# --- Acceso de los socios (FT2) ---------------------------------------------------------------------------------


def dar_acceso(conn: sqlite3.Connection, cliente_id: int) -> dict:
    """Da (o renueva) el acceso del socio: código de 6 cifras que no cambia y un PIN nuevo de 6 cifras.

    El PIN se enseña una sola vez para dárselo al socio: se guarda con hash y nadie lo puede volver a ver.
    """
    cl = conn.execute("SELECT id, socio_codigo FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
    if not cl:
        raise NoEncontrado("No existe ese cliente.")
    codigo = cl["socio_codigo"]
    while codigo is None:
        prueba = f"{secrets.randbelow(900000) + 100000}"
        if not conn.execute("SELECT 1 FROM cliente WHERE socio_codigo = ?", (prueba,)).fetchone():
            codigo = prueba
    while True:
        pin = f"{secrets.randbelow(1000000):06d}"
        try:
            pin_hash = hash_pin(pin)  # descarta los PIN fáciles (todo igual o seguidos)
            break
        except DatoNoValido:
            continue
    conn.execute("UPDATE cliente SET socio_codigo = ?, socio_pin_hash = ? WHERE id = ?", (codigo, pin_hash, cliente_id))
    return {"codigo": codigo, "pin": pin}


def quitar_acceso(conn: sqlite3.Connection, cliente_id: int) -> None:
    if not conn.execute("UPDATE cliente SET socio_pin_hash = NULL WHERE id = ?", (cliente_id,)).rowcount:
        raise NoEncontrado("No existe ese cliente.")


def clases_para_socio(conn: sqlite3.Connection, cliente_id: int, ahora: datetime) -> dict:
    """Clases de hoy y de los próximos 14 días que no han empezado, con plazas libres y lo que tiene el socio.

    No lleva nombres de otros socios ni cuántos hay en la lista de espera más allá de su posición.
    """
    hoy = ahora.date()
    hasta = hoy + timedelta(days=DIAS_SOCIO)
    with transaccion(conn):
        asegurar(conn, hoy, hasta, hoy)
    mias = {r["clase_id"]: r for r in conn.execute(
        "SELECT id, clase_id, estado FROM reserva_clase WHERE cliente_id = ? AND estado != 'anulada'", (cliente_id,))}
    salida = []
    for f in conn.execute(_SELECT_CLASE + " WHERE c.inicio > ? AND substr(c.inicio, 1, 10) <= ?"
                          " ORDER BY c.inicio, s.nombre", (ahora.isoformat(timespec="minutes"), hasta.isoformat())):
        r = mias.get(f["id"])
        if r is None and _cierre(conn, f["inicio"][:10]):
            continue
        d = _con_estado(f, conn, ahora)
        salida.append({
            "id": d["id"], "tipo": d["tipo"], "inicio": d["inicio"], "fin": d["fin"], "sala": d["sala"],
            "monitor": d["monitor"], "plazas": d["plazas"], "libres": d["libres"], "anulada": d["anulada"],
            "cierre": d["cierre"],
            "hay_espera": d["espera"] > 0,
            "anular_es_tarde": es_tarde(d["inicio"], ahora),
            "lista_sube_sola": _sube_sola(d["inicio"], ahora),
            "mia": None if r is None else {"reserva_id": r["id"], "estado": r["estado"],
                                           "posicion": _posicion(conn, r["id"]) if r["estado"] == "espera" else None},
        })
    nombre = conn.execute("SELECT nombre FROM cliente WHERE id = ?", (cliente_id,)).fetchone()["nombre"]
    return {"socio": nombre, "clases": salida, "dias": DIAS_SOCIO}
