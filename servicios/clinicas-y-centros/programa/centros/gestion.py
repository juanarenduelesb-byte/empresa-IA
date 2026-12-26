"""Gestión del centro desde la pantalla (B2): equipo, servicios, productos, salas, horario, festivos,
plantillas de consentimiento y textos de avisos.

Reglas que no cambian:
- Nunca se borra nada que tenga historia: personas, servicios, productos y salas se dan de **baja** (dejan de
  salir para citas y ventas nuevas) y se pueden volver a dar de alta. Lo cobrado y lo firmado no cambia.
- Siempre queda al menos una persona activa con rol de dirección (`admin`).
- No se da de baja a una persona ni una sala con citas pendientes por delante: primero se mueven o se anulan.
  Tampoco si está en el horario de clases (Fit).
- Cambiar un precio quita la marca de «precio de ejemplo»: ya es el del centro.
- El horario propio de una persona tiene que caber en el del centro.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import date, datetime, timedelta

from . import clases, consentimientos, perfiles
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .seguridad import hash_pin

ROLES = ("admin", "recepcion", "profesional")
_HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
MAX_TRAMOS_DIA = 4
MAX_DIAS_FESTIVO = 62


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _hoy_texto() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M")


def _texto(valor: str | None, campo: str, maximo: int, obligatorio: bool = True) -> str | None:
    v = (valor or "").strip()
    v = re.sub(r"\s+", " ", v)
    if not v:
        if obligatorio:
            raise DatoNoValido(f"Falta {campo}.")
        return None
    if len(v) > maximo:
        raise DatoNoValido(f"{campo[0].upper()}{campo[1:]} tiene como mucho {maximo} caracteres.")
    return v


def _bp(valor: int | None, campo: str) -> int | None:
    if valor is None:
        return None
    if isinstance(valor, bool) or not 0 <= valor <= 10000:
        raise DatoNoValido(f"La comisión de {campo} va del 0 % al 100 %.")
    return valor


# --- Equipo ---------------------------------------------------------------------------------------------------


def equipo(conn: sqlite3.Connection) -> list[dict]:
    """Todas las personas, también las de baja, con sus citas pendientes de hoy en adelante y su horario."""
    ahora = _hoy_texto()
    filas = conn.execute(
        "SELECT p.id, p.nombre, p.rol, p.tiene_agenda, p.activa, p.comision_servicios_bp, p.comision_productos_bp,"
        " p.enlace_video,"
        " (SELECT COUNT(*) FROM cita c WHERE c.persona_id = p.id AND c.estado = 'pendiente' AND c.inicio >= ?)"
        "   AS citas_pendientes"
        " FROM persona p ORDER BY p.activa DESC, p.nombre COLLATE NOCASE", (ahora,)).fetchall()
    salida = []
    for f in filas:
        d = dict(f)
        d["tiene_agenda"] = bool(d["tiene_agenda"])
        d["activa"] = bool(d["activa"])
        d["horario"] = horario_persona(conn, f["id"])
        salida.append(d)
    return salida


def _persona(conn: sqlite3.Connection, persona_id: int) -> sqlite3.Row:
    fila = conn.execute("SELECT * FROM persona WHERE id = ?", (persona_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe la persona {persona_id}.")
    return fila


def _quedan_admins(conn: sqlite3.Connection) -> None:
    if not conn.execute("SELECT 1 FROM persona WHERE rol = 'admin' AND activa = 1").fetchone():
        raise DatoNoValido("Tiene que quedar al menos una persona activa con rol de dirección.")


def _nombre_libre(conn: sqlite3.Connection, tabla: str, nombre: str, excluir: int | None = None) -> None:
    fila = conn.execute(f"SELECT id FROM {tabla} WHERE nombre = ? COLLATE NOCASE AND id IS NOT ?",
                        (nombre, excluir)).fetchone()
    if fila:
        cosa = {"persona": "una persona", "servicio": "un servicio", "producto": "un producto", "sala": "una sala"}
        raise DatoNoValido(f"Ya hay {cosa[tabla]} que se llama «{nombre}».")


def alta_persona(conn: sqlite3.Connection, nombre: str, rol: str, pin: str, tiene_agenda: bool = True,
                 comision_servicios_bp: int = 0, comision_productos_bp: int = 0) -> int:
    nombre = _texto(nombre, "el nombre", 120)
    if rol not in ROLES:
        raise DatoNoValido("El rol tiene que ser dirección, recepción o profesional.")
    _bp(comision_servicios_bp, "servicios")
    _bp(comision_productos_bp, "productos")
    pin_hash = hash_pin(pin)
    with transaccion(conn):
        _nombre_libre(conn, "persona", nombre)
        return conn.execute(
            "INSERT INTO persona (nombre, rol, pin_hash, tiene_agenda, comision_servicios_bp, comision_productos_bp)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (nombre, rol, pin_hash, int(bool(tiene_agenda)), comision_servicios_bp, comision_productos_bp),
        ).lastrowid


def cambiar_persona(conn: sqlite3.Connection, persona_id: int, quien: int, nombre: str | None = None,
                    rol: str | None = None, tiene_agenda: bool | None = None,
                    comision_servicios_bp: int | None = None, comision_productos_bp: int | None = None) -> None:
    """Cambia datos de una persona. Nadie se quita a sí mismo la dirección (así siempre queda alguien)."""
    with transaccion(conn):
        p = _persona(conn, persona_id)
        cambios: dict = {}
        if nombre is not None:
            cambios["nombre"] = _texto(nombre, "el nombre", 120)
            _nombre_libre(conn, "persona", cambios["nombre"], persona_id)
        if rol is not None:
            if rol not in ROLES:
                raise DatoNoValido("El rol tiene que ser dirección, recepción o profesional.")
            if persona_id == quien and p["rol"] == "admin" and rol != "admin":
                raise DatoNoValido("No puedes quitarte a ti mismo la dirección: que lo haga otra persona de dirección.")
            cambios["rol"] = rol
        if tiene_agenda is not None:
            if not tiene_agenda and _citas_pendientes(conn, "persona_id", persona_id):
                raise DatoNoValido(f"{p['nombre']} tiene citas pendientes: muévelas o anúlalas"
                                   " antes de quitarle la agenda.")
            cambios["tiene_agenda"] = int(bool(tiene_agenda))
        if comision_servicios_bp is not None:
            cambios["comision_servicios_bp"] = _bp(comision_servicios_bp, "servicios")
        if comision_productos_bp is not None:
            cambios["comision_productos_bp"] = _bp(comision_productos_bp, "productos")
        if not cambios:
            return
        conn.execute(f"UPDATE persona SET {', '.join(f'{k} = ?' for k in cambios)} WHERE id = ?",
                     (*cambios.values(), persona_id))
        _quedan_admins(conn)


def _citas(n: int) -> str:
    return f"{n} cita{'s' if n != 1 else ''} pendiente{'s' if n != 1 else ''}"


def _citas_pendientes(conn: sqlite3.Connection, columna: str, valor: int) -> int:
    return conn.execute(f"SELECT COUNT(*) AS n FROM cita WHERE {columna} = ? AND estado = 'pendiente'"
                        " AND inicio >= ?", (valor, _hoy_texto())).fetchone()["n"]


def activar_persona(conn: sqlite3.Connection, persona_id: int, activa: bool, quien: int) -> None:
    """Baja o vuelta de una persona. La baja no borra nada: deja de poder entrar y de salir en la agenda."""
    with transaccion(conn):
        p = _persona(conn, persona_id)
        if not activa:
            if persona_id == quien:
                raise DatoNoValido("No puedes darte de baja a ti mismo.")
            n = _citas_pendientes(conn, "persona_id", persona_id)
            if n:
                raise DatoNoValido(f"{p['nombre']} tiene {_citas(n)}: muévelas a otra persona o anúlalas"
                                   " antes de darle de baja.")
            if clases.lineas_de(conn, "persona_id", persona_id):
                raise DatoNoValido(f"{p['nombre']} está en el horario de clases: ponlas a otro monitor o quítalas"
                                   " antes de darle de baja.")
        conn.execute("UPDATE persona SET activa = ? WHERE id = ?", (int(bool(activa)), persona_id))
        _quedan_admins(conn)


def cambiar_pin(conn: sqlite3.Connection, persona_id: int, pin: str) -> None:
    pin_hash = hash_pin(pin)  # valida el PIN (4 a 8 cifras, no trivial)
    _persona(conn, persona_id)
    conn.execute("UPDATE persona SET pin_hash = ? WHERE id = ?", (pin_hash, persona_id))


# --- Horario y festivos ---------------------------------------------------------------------------------------


def _validar_tramos(tramos: list[dict]) -> list[tuple[int, str, str]]:
    """Comprueba una semana de tramos: horas bien escritas, abre antes de cerrar, sin solapes y como mucho 4 por día."""
    limpios = []
    for t in tramos:
        dia, abre, cierra = t.get("dia_semana"), str(t.get("abre", "")), str(t.get("cierra", ""))
        if isinstance(dia, bool) or not isinstance(dia, int) or not 0 <= dia <= 6:
            raise DatoNoValido("El día de la semana va de 0 (lunes) a 6 (domingo).")
        if not (_HORA.match(abre) and _HORA.match(cierra)):
            raise DatoNoValido(f"Hora no válida: «{abre[:5]}–{cierra[:5]}» (formato HH:MM).")
        if abre >= cierra:
            raise DatoNoValido(f"El {NOMBRE_DIA[dia]} abre a las {abre} y cierra a las {cierra}:"
                               " tiene que cerrar después.")
        limpios.append((dia, abre, cierra))
    limpios.sort()
    for dia in range(7):
        del_dia = [t for t in limpios if t[0] == dia]
        if len(del_dia) > MAX_TRAMOS_DIA:
            raise DatoNoValido(f"Como mucho {MAX_TRAMOS_DIA} tramos por día ({NOMBRE_DIA[dia]}).")
        for a, b in zip(del_dia, del_dia[1:], strict=False):
            if b[1] < a[2]:
                raise DatoNoValido(f"Los tramos del {NOMBRE_DIA[dia]} se pisan ({a[1]}–{a[2]} y {b[1]}–{b[2]}).")
    return limpios


NOMBRE_DIA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


def horario_centro(conn: sqlite3.Connection) -> list[dict]:
    return [dict(f) for f in conn.execute("SELECT dia_semana, abre, cierra FROM horario ORDER BY dia_semana, abre")]


def horario_persona(conn: sqlite3.Connection, persona_id: int) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT dia_semana, abre, cierra FROM horario_persona WHERE persona_id = ? ORDER BY dia_semana, abre",
        (persona_id,))]


def _fuera_de_horario(conn: sqlite3.Connection, persona_id: int | None = None) -> list[dict]:
    """Citas pendientes de hoy en adelante que ya no caben en el horario (del centro o de esa persona)."""
    from . import agenda  # evita la importación circular

    filtro, args = "", [_hoy_texto()]
    if persona_id is not None:
        filtro, args = " AND ci.persona_id = ?", [_hoy_texto(), persona_id]
    salida = []
    for c in conn.execute(
        "SELECT ci.id, ci.inicio, ci.fin, ci.persona_id, TRIM(cl.nombre || ' ' || IFNULL(cl.apellidos, '')) AS cliente"
        " FROM cita ci JOIN cliente cl ON cl.id = ci.cliente_id WHERE ci.estado = 'pendiente' AND ci.inicio >= ?"
        + filtro + " ORDER BY ci.inicio", args
    ):
        ini, fin = agenda.a_fecha(c["inicio"]), agenda.a_fecha(c["fin"])
        if agenda.por_que_fuera(conn, ini, fin, c["persona_id"]):
            salida.append({"id": c["id"], "inicio": c["inicio"], "cliente": c["cliente"]})
    return salida


def guardar_horario_centro(conn: sqlite3.Connection, tramos: list[dict]) -> list[dict]:
    """Sustituye el horario semanal del centro. Devuelve las citas pendientes que quedan fuera (para avisar)."""
    limpios = _validar_tramos(tramos)
    if not limpios:
        raise DatoNoValido("El centro tiene que abrir al menos un día. Para cerrar unos días, usa los festivos.")
    with transaccion(conn):
        conn.execute("DELETE FROM horario")
        conn.executemany("INSERT INTO horario (dia_semana, abre, cierra) VALUES (?, ?, ?)", limpios)
    return _fuera_de_horario(conn)


def guardar_horario_persona(conn: sqlite3.Connection, persona_id: int, tramos: list[dict]) -> list[dict]:
    """Horario propio de una persona; vacío = el del centro. Cada tramo tiene que caber en el del centro."""
    p = _persona(conn, persona_id)
    limpios = _validar_tramos(tramos)
    centro = horario_centro(conn)
    for dia, abre, cierra in limpios:
        if not any(t["dia_semana"] == dia and t["abre"] <= abre and cierra <= t["cierra"] for t in centro):
            abierto = ", ".join(f"{t['abre']}–{t['cierra']}" for t in centro if t["dia_semana"] == dia)
            raise DatoNoValido(
                f"El {NOMBRE_DIA[dia]} de {p['nombre']} ({abre}–{cierra}) tiene que caber en el horario del centro"
                + (f" ({abierto})." if abierto else ": ese día el centro está cerrado."))
    with transaccion(conn):
        conn.execute("DELETE FROM horario_persona WHERE persona_id = ?", (persona_id,))
        conn.executemany("INSERT INTO horario_persona (persona_id, dia_semana, abre, cierra) VALUES (?, ?, ?, ?)",
                         [(persona_id, *t) for t in limpios])
    return _fuera_de_horario(conn, persona_id)


def festivos(conn: sqlite3.Connection, desde: str | None = None) -> list[dict]:
    """Festivos y ausencias desde un día (por defecto, hoy), agrupando los días seguidos con el mismo motivo."""
    desde = desde or date.today().isoformat()
    filas = conn.execute(
        "SELECT f.id, f.fecha, f.persona_id, f.motivo, p.nombre AS persona FROM festivo f"
        " LEFT JOIN persona p ON p.id = f.persona_id WHERE f.fecha >= ? ORDER BY IFNULL(f.persona_id, 0), f.motivo,"
        " f.fecha", (desde,)).fetchall()
    grupos: list[dict] = []
    for f in filas:
        g = grupos[-1] if grupos else None
        if (g and g["persona_id"] == f["persona_id"] and g["motivo"] == f["motivo"]
                and date.fromisoformat(f["fecha"]) == date.fromisoformat(g["hasta"]) + timedelta(days=1)):
            g["hasta"] = f["fecha"]
            g["ids"].append(f["id"])
        else:
            grupos.append({"desde": f["fecha"], "hasta": f["fecha"], "persona_id": f["persona_id"],
                           "persona": f["persona"], "motivo": f["motivo"], "ids": [f["id"]]})
    grupos.sort(key=lambda g: (g["desde"], g["persona_id"] or 0))
    return grupos


def anadir_festivo(conn: sqlite3.Connection, desde: str, hasta: str | None, motivo: str, quien: int,
                   persona_id: int | None = None) -> dict:
    """Cierra uno o varios días seguidos para todo el centro o para una persona. Devuelve las citas que había y, en
    un gimnasio, las clases a las que afecta (`clases.en_dias`)."""
    motivo = _texto(motivo, "el motivo", 80)
    try:
        d0 = date.fromisoformat(desde)
        d1 = date.fromisoformat(hasta) if hasta else d0
    except (TypeError, ValueError):
        raise DatoNoValido("Las fechas van en formato AAAA-MM-DD.") from None
    if d1 < d0:
        raise DatoNoValido("La fecha final va después de la inicial.")
    if (d1 - d0).days + 1 > MAX_DIAS_FESTIVO:
        raise DatoNoValido(f"Como mucho {MAX_DIAS_FESTIVO} días seguidos de una vez.")
    if persona_id is not None:
        _persona(conn, persona_id)
    dias = [(d0 + timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1)]
    with transaccion(conn):
        for d in dias:
            if conn.execute("SELECT 1 FROM festivo WHERE fecha = ? AND persona_id IS ?", (d, persona_id)).fetchone():
                raise DatoNoValido(f"El {d[8:10]}/{d[5:7]}/{d[:4]} ya estaba marcado"
                                   + (" para esa persona." if persona_id else " como festivo."))
            conn.execute("INSERT INTO festivo (fecha, persona_id, motivo, creado_por, creado_en)"
                         " VALUES (?, ?, ?, ?, ?)",
                         (d, persona_id, motivo, quien, _ahora()))
    citas = [dict(f) for f in conn.execute(
        "SELECT ci.id, ci.inicio, TRIM(cl.nombre || ' ' || IFNULL(cl.apellidos, '')) AS cliente, p.nombre AS persona"
        " FROM cita ci JOIN cliente cl ON cl.id = ci.cliente_id JOIN persona p ON p.id = ci.persona_id"
        " WHERE ci.estado = 'pendiente' AND substr(ci.inicio, 1, 10) BETWEEN ? AND ?"
        " AND (? IS NULL OR ci.persona_id = ?)"
        " ORDER BY ci.inicio", (dias[0], dias[-1], persona_id, persona_id))]
    return {"dias": len(dias), "citas_afectadas": citas,
            "clases_afectadas": clases.en_dias(conn, d0, d1, datetime.now(), persona_id)}


def quitar_festivo(conn: sqlite3.Connection, ids: list[int]) -> int:
    if not ids:
        raise DatoNoValido("No has dicho qué días quitar.")
    with transaccion(conn):
        n, del_centro = 0, []
        for i in ids:
            f = conn.execute("SELECT fecha, persona_id FROM festivo WHERE id = ?", (i,)).fetchone()
            if f and f["persona_id"] is None:
                del_centro.append(f["fecha"])
            n += conn.execute("DELETE FROM festivo WHERE id = ?", (i,)).rowcount
        clases.reabrir_dias(conn, del_centro, datetime.now())
    if not n:
        raise NoEncontrado("Esos días ya no estaban marcados.")
    return n


# --- Salas ----------------------------------------------------------------------------------------------------


def salas(conn: sqlite3.Connection) -> list[dict]:
    return [{**dict(f), "activa": bool(f["activa"]), "quirofano": bool(f["quirofano"])} for f in conn.execute(
        "SELECT s.id, s.nombre, s.activa, s.quirofano, (SELECT COUNT(*) FROM cita c WHERE c.sala_id = s.id"
        " AND c.estado = 'pendiente' AND c.inicio >= ?) AS citas_pendientes FROM sala s ORDER BY s.activa DESC, s.id",
        (_hoy_texto(),))]


def alta_sala(conn: sqlite3.Connection, nombre: str, quirofano: bool = False) -> int:
    """Nueva sala. Con `quirofano` (veterinaria, VE3), solo se reserva para los servicios de quirófano."""
    nombre = _texto(nombre, "el nombre", 60)
    with transaccion(conn):
        _nombre_libre(conn, "sala", nombre)
        return conn.execute("INSERT INTO sala (nombre, quirofano) VALUES (?, ?)",
                            (nombre, int(bool(quirofano)))).lastrowid


def cambiar_sala(conn: sqlite3.Connection, sala_id: int, nombre: str | None = None, activa: bool | None = None,
                 quirofano: bool | None = None) -> None:
    with transaccion(conn):
        fila = conn.execute("SELECT * FROM sala WHERE id = ?", (sala_id,)).fetchone()
        if not fila:
            raise NoEncontrado(f"No existe la sala {sala_id}.")
        if nombre is not None:
            nombre = _texto(nombre, "el nombre", 60)
            _nombre_libre(conn, "sala", nombre, sala_id)
            conn.execute("UPDATE sala SET nombre = ? WHERE id = ?", (nombre, sala_id))
        if activa is False:
            n = _citas_pendientes(conn, "sala_id", sala_id)
            if n:
                raise DatoNoValido(f"«{fila['nombre']}» tiene {_citas(n)}: muévelas a otra antes de darla de baja.")
            if clases.lineas_de(conn, "sala_id", sala_id):
                raise DatoNoValido(f"«{fila['nombre']}» está en el horario de clases: pásalas a otra sala o quítalas"
                                   " antes de darla de baja.")
            if not conn.execute("SELECT 1 FROM sala WHERE activa = 1 AND id != ?", (sala_id,)).fetchone():
                raise DatoNoValido("Tiene que quedar al menos una activa.")
        if activa is not None:
            conn.execute("UPDATE sala SET activa = ? WHERE id = ?", (int(bool(activa)), sala_id))
        if quirofano is not None and bool(quirofano) != bool(fila["quirofano"]):
            n = _citas_pendientes(conn, "sala_id", sala_id)
            if n:  # las citas que tiene dejarían de cumplir la regla del quirófano
                raise DatoNoValido(f"«{fila['nombre']}» tiene {_citas(n)}: muévelas antes de cambiar si es quirófano.")
            conn.execute("UPDATE sala SET quirofano = ? WHERE id = ?", (int(bool(quirofano)), sala_id))


# --- Servicios y productos ------------------------------------------------------------------------------------


def servicios(conn: sqlite3.Connection) -> list[dict]:
    return [{**dict(f), **{k: bool(f[k]) for k in ("necesita_sala", "precio_ejemplo", "exento_iva", "activo",
                                                    "online", "quirofano")}}
            for f in conn.execute(
                "SELECT id, nombre, duracion_min, precio_cent, necesita_sala, precio_ejemplo, exento_iva, activo,"
                " consentimiento, online, quirofano, mano_obra_decimas FROM servicio"
                " ORDER BY activo DESC, nombre COLLATE NOCASE")]


def _duracion(v: int) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not 5 <= v <= 600 or v % 5:
        raise DatoNoValido("La duración va de 5 a 600 minutos, de 5 en 5.")
    return v


def _precio(v: int) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 10_000_000:
        raise DatoNoValido("El precio va de 0 a 100.000 €.")
    return v


def _mano_obra(v: int | None, con_ordenes: bool) -> int | None:
    """Horas de mano de obra del servicio en décimas de hora (5 = media hora), solo en el taller (T1)."""
    if v is None:
        return None
    if not con_ordenes:
        raise DatoNoValido("Las horas de mano de obra son del taller: este sector no las lleva.")
    if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 400:
        raise DatoNoValido("Las horas de mano de obra van de 0,1 a 40, con un decimal.")
    return v


def _consentimiento(nombre: str | None, validos: list[str] | None) -> str | None:
    """Consentimiento que pide un servicio: vacío para ninguno; si no, uno de los que el centro puede firmar."""
    nombre = (nombre or "").strip()
    if not nombre:
        return None
    if validos is not None and nombre not in validos:
        raise DatoNoValido(f"El centro no tiene el consentimiento «{nombre[:80]}».")
    return nombre


def _quirofano(conn: sqlite3.Connection, quirofano: bool, necesita_sala: bool, online: bool) -> None:
    """Un servicio de quirófano (VE3) usa sala, no es online y el centro tiene al menos un quirófano activo."""
    if not quirofano:
        return
    if online or not necesita_sala:
        raise DatoNoValido("Un servicio de quirófano se hace en el quirófano: no puede ser online ni ir sin sala.")
    if not conn.execute("SELECT 1 FROM sala WHERE quirofano = 1 AND activa = 1").fetchone():
        raise DatoNoValido("El centro no tiene ningún quirófano: márcalo antes en Gestión.")


def alta_servicio(conn: sqlite3.Connection, nombre: str, duracion_min: int, precio_cent: int,
                  necesita_sala: bool = True, exento_iva: bool = False, consentimiento: str | None = None,
                  consentimientos_validos: list[str] | None = None, online: bool = False,
                  quirofano: bool = False, mano_obra_decimas: int | None = None, con_ordenes: bool = False) -> int:
    nombre = _texto(nombre, "el nombre", 80)
    _duracion(duracion_min)
    _precio(precio_cent)
    mano_obra_decimas = _mano_obra(mano_obra_decimas, con_ordenes)
    consentimiento = _consentimiento(consentimiento, consentimientos_validos)
    with transaccion(conn):
        _nombre_libre(conn, "servicio", nombre)
        _quirofano(conn, quirofano, necesita_sala, online)
        return conn.execute(
            "INSERT INTO servicio (nombre, duracion_min, precio_cent, necesita_sala, exento_iva, consentimiento,"
            " online, quirofano, mano_obra_decimas) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (nombre, duracion_min, precio_cent, int(bool(necesita_sala)), int(bool(exento_iva)),
             consentimiento, int(bool(online)), int(bool(quirofano)), mano_obra_decimas)).lastrowid


def cambiar_servicio(conn: sqlite3.Connection, servicio_id: int, nombre: str | None = None,
                     duracion_min: int | None = None, precio_cent: int | None = None,
                     necesita_sala: bool | None = None, exento_iva: bool | None = None,
                     activo: bool | None = None, consentimiento: str | None = None,
                     consentimientos_validos: list[str] | None = None, online: bool | None = None,
                     quirofano: bool | None = None, mano_obra_decimas: int | None = None,
                     con_ordenes: bool = False) -> None:
    """Las citas ya dadas guardan su hora de fin y lo cobrado guarda su precio y su IVA: cambiar el servicio solo
    vale para lo nuevo. Si es de quirófano o no (VE3) solo cambia sin citas pendientes."""
    with transaccion(conn):
        actual = conn.execute("SELECT * FROM servicio WHERE id = ?", (servicio_id,)).fetchone()
        if not actual:
            raise NoEncontrado(f"No existe el servicio {servicio_id}.")
        cambios: dict = {}
        if nombre is not None:
            cambios["nombre"] = _texto(nombre, "el nombre", 80)
            _nombre_libre(conn, "servicio", cambios["nombre"], servicio_id)
        if duracion_min is not None:
            cambios["duracion_min"] = _duracion(duracion_min)
        if precio_cent is not None:
            cambios["precio_cent"] = _precio(precio_cent)
            cambios["precio_ejemplo"] = 0
        if necesita_sala is not None:
            cambios["necesita_sala"] = int(bool(necesita_sala))
        if exento_iva is not None:
            cambios["exento_iva"] = int(bool(exento_iva))
        if activo is not None:
            cambios["activo"] = int(bool(activo))
        if online is not None:
            cambios["online"] = int(bool(online))
        if mano_obra_decimas is not None:  # las órdenes ya abiertas guardan sus horas: solo vale para lo nuevo
            cambios["mano_obra_decimas"] = _mano_obra(mano_obra_decimas, con_ordenes)
        if consentimiento is not None:  # "" lo quita
            cambios["consentimiento"] = _consentimiento(consentimiento, consentimientos_validos)
        if quirofano is not None and bool(quirofano) != bool(actual["quirofano"]):
            n = _citas_pendientes(conn, "servicio_id", servicio_id)
            if n:
                raise DatoNoValido(f"«{actual['nombre']}» tiene {_citas(n)}: cámbialo cuando no tenga citas"
                                   " pendientes.")
            cambios["quirofano"] = int(bool(quirofano))
        if {"quirofano", "necesita_sala", "online"} & cambios.keys():
            _quirofano(conn, bool(cambios.get("quirofano", actual["quirofano"])),
                       bool(cambios.get("necesita_sala", actual["necesita_sala"])),
                       bool(cambios.get("online", actual["online"])))
        if cambios:
            conn.execute(f"UPDATE servicio SET {', '.join(f'{k} = ?' for k in cambios)} WHERE id = ?",
                         (*cambios.values(), servicio_id))


def productos(conn: sqlite3.Connection) -> list[dict]:
    return [{**dict(f), "activo": bool(f["activo"]), "bajo": bool(f["activo"] and f["stock"] <= f["stock_minimo"]
                                                                 and f["stock_minimo"] > 0)}
            for f in conn.execute("SELECT id, nombre, precio_cent, stock, stock_minimo, activo FROM producto"
                                  " ORDER BY activo DESC, nombre COLLATE NOCASE")]


def _minimo(v: int) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 100_000:
        raise DatoNoValido("El mínimo va de 0 a 100.000 unidades.")
    return v


def alta_producto(conn: sqlite3.Connection, nombre: str, precio_cent: int, stock_minimo: int, quien: int,
                  stock_inicial: int = 0) -> int:
    nombre = _texto(nombre, "el nombre", 80)
    _precio(precio_cent)
    _minimo(stock_minimo)
    if isinstance(stock_inicial, bool) or not 0 <= stock_inicial <= 100_000:
        raise DatoNoValido("El stock inicial va de 0 a 100.000 unidades.")
    with transaccion(conn):
        _nombre_libre(conn, "producto", nombre)
        pid = conn.execute("INSERT INTO producto (nombre, precio_cent, stock_minimo) VALUES (?, ?, ?)",
                           (nombre, precio_cent, stock_minimo)).lastrowid
        if stock_inicial:
            from . import stock

            stock.entrada(conn, pid, stock_inicial, quien, "Stock inicial al dar de alta")
        return pid


def cambiar_producto(conn: sqlite3.Connection, producto_id: int, nombre: str | None = None,
                     precio_cent: int | None = None, stock_minimo: int | None = None,
                     activo: bool | None = None) -> None:
    """El stock no se cambia aquí: se hace con una entrada o un ajuste por recuento, que quedan apuntados."""
    with transaccion(conn):
        if not conn.execute("SELECT 1 FROM producto WHERE id = ?", (producto_id,)).fetchone():
            raise NoEncontrado(f"No existe el producto {producto_id}.")
        cambios: dict = {}
        if nombre is not None:
            cambios["nombre"] = _texto(nombre, "el nombre", 80)
            _nombre_libre(conn, "producto", cambios["nombre"], producto_id)
        if precio_cent is not None:
            cambios["precio_cent"] = _precio(precio_cent)
        if stock_minimo is not None:
            cambios["stock_minimo"] = _minimo(stock_minimo)
        if activo is not None:
            cambios["activo"] = int(bool(activo))
        if cambios:
            conn.execute(f"UPDATE producto SET {', '.join(f'{k} = ?' for k in cambios)} WHERE id = ?",
                         (*cambios.values(), producto_id))


# --- Plantillas de consentimiento -----------------------------------------------------------------------------


def plantillas(conn: sqlite3.Connection, perfil: perfiles.Perfil, todas: bool = False) -> list[dict]:
    """Plantillas que se pueden firmar en el centro: las del programa para el sector (cambiadas o no por el
    centro) y las que ha creado el centro. Con `todas`, también las desactivadas (para la pantalla de gestión)."""
    del_programa = consentimientos.plantillas()
    propias = {f["nombre"]: f for f in conn.execute("SELECT * FROM plantilla_consentimiento")}
    salida = []
    for nombre in [*perfil.consentimientos, *sorted(n for n in propias if n not in perfil.consentimientos)]:
        f = propias.get(nombre)
        if f is not None:
            d = {"nombre": nombre, "version": f["version"], "pide_explicacion": bool(f["pide_explicacion"]),
                 "parrafos": json.loads(f["parrafos"]), "activa": bool(f["activa"]),
                 "origen": "cambiada" if nombre in del_programa else "propia", "cambiada_en": f["cambiada_en"],
                 "menores": bool(del_programa.get(nombre, {}).get("menores")),
                 "por_cita": bool(del_programa.get(nombre, {}).get("por_cita"))}
        elif nombre in del_programa:
            p = del_programa[nombre]
            d = {"nombre": nombre, "version": p["version"], "pide_explicacion": p["pide_explicacion"],
                 "parrafos": p["parrafos"], "activa": True, "origen": "programa", "cambiada_en": None,
                 "menores": bool(p.get("menores")), "por_cita": bool(p.get("por_cita"))}
        else:
            continue
        if todas or d["activa"]:
            salida.append({**d, "huella": consentimientos.huella_texto(d)})
    return salida


def guardar_plantilla(conn: sqlite3.Connection, nombre: str, parrafos: list[str], pide_explicacion: bool,
                      quien: int, activa: bool = True) -> dict:
    """Crea o cambia una plantilla del centro. Cada cambio tiene versión nueva; lo ya firmado no cambia."""
    nombre = _texto(nombre, "el nombre", 80)
    limpios = [re.sub(r"[ \t]+", " ", (p or "").strip()) for p in parrafos]
    limpios = [p for p in limpios if p]
    if not limpios:
        raise DatoNoValido("La plantilla necesita al menos un párrafo de texto.")
    if len(limpios) > 30 or any(len(p) > 1500 for p in limpios):
        raise DatoNoValido("Como mucho 30 párrafos de 1.500 caracteres cada uno.")
    version = "centro-" + datetime.now().strftime("%Y-%m-%d-%H%M%S")
    with transaccion(conn):
        conn.execute(
            "INSERT INTO plantilla_consentimiento (nombre, version, pide_explicacion, parrafos, activa, cambiada_por,"
            " cambiada_en) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (nombre) DO UPDATE SET version = excluded.version,"
            " pide_explicacion = excluded.pide_explicacion, parrafos = excluded.parrafos, activa = excluded.activa,"
            " cambiada_por = excluded.cambiada_por, cambiada_en = excluded.cambiada_en",
            (nombre, version, int(bool(pide_explicacion)), json.dumps(limpios, ensure_ascii=False), int(bool(activa)),
             quien, _ahora()))
    return {"nombre": nombre, "version": version}


def activar_plantilla(conn: sqlite3.Connection, perfil: perfiles.Perfil, nombre: str, activa: bool, quien: int) -> None:
    actual = next((p for p in plantillas(conn, perfil, todas=True) if p["nombre"] == nombre), None)
    if actual is None:
        raise NoEncontrado(f"No hay plantilla «{nombre[:80]}».")
    with transaccion(conn):
        if actual["origen"] == "programa":
            guardar_plantilla(conn, nombre, actual["parrafos"], actual["pide_explicacion"], quien, activa=activa)
            # sin cambiar el texto: mantiene la versión del programa
            conn.execute("UPDATE plantilla_consentimiento SET version = ? WHERE nombre = ?",
                         (actual["version"], nombre))
        else:
            conn.execute("UPDATE plantilla_consentimiento SET activa = ?, cambiada_por = ?, cambiada_en = ?"
                         " WHERE nombre = ?", (int(bool(activa)), quien, _ahora(), nombre))


def volver_a_la_del_programa(conn: sqlite3.Connection, nombre: str) -> None:
    if nombre not in consentimientos.plantillas():
        raise DatoNoValido("Esta plantilla es del centro: no hay una del programa a la que volver.")
    if not conn.execute("DELETE FROM plantilla_consentimiento WHERE nombre = ?", (nombre,)).rowcount:
        raise DatoNoValido("Esta plantilla ya es la del programa.")
