"""Taller (T7, TA15): el tablero del mecánico. Empezar y parar cada trabajo, horas previstas frente a reales por
trabajo y por mecánico, y lo que se pierde (la diferencia) a la vista del jefe de taller.

**Qué se cuenta.** Solo la mano de obra: cada trabajo de tipo `mano_obra` tiene sus horas previstas (las del
servicio o las que se escriben al presupuestarlo, `mano_obra_decimas`) y, desde T7, sus tramos de tiempo reales
(`trabajo_tiempo`, migración 0038). Las piezas no tienen reloj.

**Cuándo se puede empezar.** Con la orden «en el taller» y el trabajo aceptado, o, si el cliente renunció al
presupuesto, con el trabajo apuntado y sin rechazar. Es lo que pide el RD 1457/1986, art. 14.5: «Únicamente podrá
procederse a la prestación del servicio una vez el usuario, o persona autorizada, haya concedido su conformidad
mediante la firma del presupuesto o haya renunciado de forma fehaciente a la elaboración del mismo» (la comprobación
es `presupuesto_taller.puede_trabajar`). Con la orden esperando piezas o lista, no se empieza nada; al pasar a
cualquiera de esos estados, los relojes de esa orden se paran solos (`parar_orden`, lo llama `orden_taller.py`).

**Un reloj por persona** (como el «Tech Board» de Tekmetric: el mecánico ficha en un trabajo cada vez). Empezar otro
para el que tenía en marcha. Si la orden no la lleva nadie, quien empieza se la queda (lo apunta en la historia de
quién lleva el coche, `tablero_taller.asignar`). Ayudar en un coche que lleva otro se puede: el tiempo es de quien lo
hace.

**Parar** lo hace cada uno con el suyo. El jefe de taller (o recepción) para el de otro y, si se olvidó de pararlo,
lo cierra con la hora buena (`fin`), siempre con una nota: queda que lo corrigió quién. Un tramo cerrado no cambia.

**Terminar** un trabajo para su reloj (si alguien lo tiene en marcha) y ya no se puede volver a empezar. Las horas
previstas de un trabajo terminado son las que se cobran por él (están en el presupuesto aceptado); las reales, las
de sus tramos. **Diferencia** = reales − previstas: si es positiva, se pierde tiempo (se trabaja más de lo que se
cobra); si es negativa, se gana.

**Por mecánico** (`horas`, para el jefe de taller): horas trabajadas en el periodo (los tramos, cortados al periodo)
y, de los trabajos terminados en el periodo, las horas previstas que le tocan (repartidas entre quienes lo hicieron
según el tiempo de cada uno) frente a las reales. Esto no es el registro de jornada (que es otra cosa y no está en el
programa): son los minutos en cada coche.

Borrador sin revisión legal ni laboral: cómo se usan estos tiempos con el equipo (y si hay que informarles antes) lo
dice el abogado o el asesor laboral.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

from . import presupuesto_taller as pt
from . import tablero_taller, vehiculos
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

ESTADOS_PARA_EMPEZAR = ("en_taller",)
MOTIVOS_PARAR = {"pausa": "Pausa", "otro_trabajo": "Empezó otro trabajo", "terminado": "Trabajo terminado",
                 "estado": "La orden cambió de estado", "corregido": "Corregido por el jefe de taller"}
ROLES = tablero_taller.ROLES_RESPONSABLE  # mecánico o jefe de taller
MAX_DIAS_INFORME = 92


def _cuando(momento: datetime | None) -> datetime:
    return (momento or datetime.now()).replace(microsecond=0)


def _iso(m: datetime) -> str:
    return m.isoformat(timespec="seconds")


def _minutos(inicio: str, fin: str | None, ahora: datetime) -> int:
    fin_ = datetime.fromisoformat(fin) if fin else ahora
    return max(0, int((fin_ - datetime.fromisoformat(inicio)).total_seconds() // 60))


def _trabajo(conn: sqlite3.Connection, trabajo_id: int) -> sqlite3.Row:
    t = conn.execute(
        "SELECT t.*, o.numero, o.estado AS estado_orden, o.responsable_id, o.cliente_id FROM orden_trabajo t"
        " JOIN orden o ON o.id = t.orden_id WHERE t.id = ?", (trabajo_id,)).fetchone()
    if not t:
        raise NoEncontrado(f"No existe el trabajo {trabajo_id}.")
    return t


def _persona(conn: sqlite3.Connection, persona_id: int) -> sqlite3.Row:
    p = conn.execute("SELECT id, nombre, rol, activa FROM persona WHERE id = ?", (persona_id,)).fetchone()
    if not p:
        raise NoEncontrado(f"No existe la persona {persona_id}.")
    return p


def en_marcha(conn: sqlite3.Connection, persona_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM trabajo_tiempo WHERE persona_id = ? AND fin IS NULL", (persona_id,)).fetchone()


def _cerrar(conn: sqlite3.Connection, tramo: sqlite3.Row, por_id: int, motivo: str, fin: datetime,
            nota: str | None = None) -> None:
    conn.execute("UPDATE trabajo_tiempo SET fin = ?, parado_por = ?, motivo = ?, nota = ? WHERE id = ?",
                 (_iso(max(fin, datetime.fromisoformat(tramo["inicio"]))), por_id, motivo, nota, tramo["id"]))


def puede_empezar(conn: sqlite3.Connection, trabajo_id: int) -> tuple[bool, str]:
    t = _trabajo(conn, trabajo_id)
    if t["tipo"] != "mano_obra":
        return False, "Las piezas no llevan reloj: solo la mano de obra."
    if t["terminado_en"]:
        return False, "Este trabajo ya está terminado."
    if t["estado"] == "rechazado":
        return False, "Este trabajo está rechazado: no se hace."
    if t["estado_orden"] not in ESTADOS_PARA_EMPEZAR:
        return False, (f"La orden {t['numero']} está «{vehiculos.ESTADOS_ORDEN[t['estado_orden']].lower()}»: se "
                       "empieza con el coche en el taller.")
    ok, porque = pt.puede_trabajar(conn, t["orden_id"])
    if not ok:  # art. 14.5
        return False, porque
    if pt._aceptado(conn, t["orden_id"]) and t["estado"] != "aceptado":
        return False, "El cliente no ha aceptado este trabajo: no se hace (RD 1457/1986, art. 14.5)."
    return True, porque


def empezar(conn: sqlite3.Connection, trabajo_id: int, persona_id: int, momento: datetime | None = None) -> int:
    """Abre el reloj de `persona_id` en el trabajo. Si tenía otro en marcha, lo para («empezó otro trabajo»)."""
    cuando = _cuando(momento)
    with transaccion(conn):
        p = _persona(conn, persona_id)
        if not p["activa"] or p["rol"] not in ROLES:
            raise DatoNoValido("El tiempo de un trabajo lo apunta un mecánico o el jefe de taller.")
        ok, porque = puede_empezar(conn, trabajo_id)
        if not ok:
            raise DatoNoValido(porque)
        actual = en_marcha(conn, persona_id)
        if actual and actual["trabajo_id"] == trabajo_id:
            raise DatoNoValido("Ya tienes este trabajo en marcha.")
        if actual:
            _cerrar(conn, actual, persona_id, "otro_trabajo", cuando)
        t = _trabajo(conn, trabajo_id)
        if t["responsable_id"] is None:  # si no lo lleva nadie, quien empieza se lo queda
            tablero_taller.asignar(conn, t["orden_id"], persona_id, persona_id, momento=cuando)
        return conn.execute("INSERT INTO trabajo_tiempo (trabajo_id, persona_id, inicio) VALUES (?, ?, ?)",
                            (trabajo_id, persona_id, _iso(cuando))).lastrowid


def parar(conn: sqlite3.Connection, persona_id: int, por_id: int, motivo: str = "pausa", nota: str | None = None,
          fin: datetime | None = None, momento: datetime | None = None) -> int:
    """Para el reloj de `persona_id`. Quién puede parar el de otro lo comprueba `app.py`; aquí, que lleve nota y que
    la hora corregida (`fin`) esté entre el inicio y ahora."""
    cuando = _cuando(momento)
    nota = (nota or "").strip() or None
    if nota and len(nota) > 300:
        raise DatoNoValido("La nota tiene como mucho 300 caracteres.")
    with transaccion(conn):
        tramo = en_marcha(conn, persona_id)
        if not tramo:
            raise DatoNoValido("No hay ningún trabajo en marcha.")
        if motivo not in ("pausa", "corregido"):
            raise DatoNoValido("Se para por una pausa o, el jefe de taller, corrigiendo la hora.")
        if por_id != persona_id and not nota:
            raise DatoNoValido("Para el reloj de otra persona, escribe por qué (queda apuntado).")
        if fin is not None or motivo == "corregido":
            if not nota:
                raise DatoNoValido("Para corregir la hora, escribe por qué (por ejemplo, «se olvidó de parar»).")
            fin = (fin or cuando).replace(microsecond=0)
            if not datetime.fromisoformat(tramo["inicio"]) <= fin <= cuando:
                raise DatoNoValido("La hora de parar va entre la de empezar y ahora.")
            motivo = "corregido"
        _cerrar(conn, tramo, por_id, motivo, fin or cuando, nota)
        return tramo["id"]


def terminar(conn: sqlite3.Connection, trabajo_id: int, por_id: int, momento: datetime | None = None) -> None:
    """Da el trabajo por terminado: para los relojes que lo tengan en marcha y ya no se vuelve a empezar."""
    cuando = _cuando(momento)
    with transaccion(conn):
        t = _trabajo(conn, trabajo_id)
        if t["terminado_en"]:
            raise DatoNoValido("Este trabajo ya está terminado.")
        if t["tipo"] != "mano_obra" or t["estado"] == "rechazado":
            raise DatoNoValido("Se termina un trabajo de mano de obra que se hace.")
        if t["estado_orden"] in vehiculos.ORDEN_CERRADA:
            raise DatoNoValido(f"La orden {t['numero']} está cerrada.")
        ok, porque = pt.puede_trabajar(conn, t["orden_id"])
        if not ok:
            raise DatoNoValido(porque)
        if pt._aceptado(conn, t["orden_id"]) and t["estado"] != "aceptado":
            raise DatoNoValido("El cliente no ha aceptado este trabajo (RD 1457/1986, art. 14.5).")
        for tramo in conn.execute("SELECT * FROM trabajo_tiempo WHERE trabajo_id = ? AND fin IS NULL",
                                  (trabajo_id,)).fetchall():
            _cerrar(conn, tramo, por_id, "terminado", cuando)
        conn.execute("UPDATE orden_trabajo SET terminado_en = ?, terminado_por = ? WHERE id = ?",
                     (_iso(cuando), por_id, trabajo_id))


def parar_orden(conn: sqlite3.Connection, orden_id: int, por_id: int, hasta: str,
                momento: datetime | None = None) -> int:
    """Al salir la orden de «en el taller» (esperando piezas, lista…), se paran sus relojes. Devuelve cuántos."""
    cuando = _cuando(momento)
    tramos = conn.execute("SELECT tt.* FROM trabajo_tiempo tt JOIN orden_trabajo t ON t.id = tt.trabajo_id"
                          " WHERE t.orden_id = ? AND tt.fin IS NULL", (orden_id,)).fetchall()
    for tramo in tramos:
        _cerrar(conn, tramo, por_id, "estado", cuando, f"La orden pasa a «{vehiculos.ESTADOS_ORDEN[hasta].lower()}»")
    return len(tramos)


# --- Lo que ve cada uno -------------------------------------------------------------------------------------------

def _resumen_trabajo(conn: sqlite3.Connection, t: sqlite3.Row, ahora: datetime) -> dict:
    tramos = conn.execute("SELECT tt.*, p.nombre FROM trabajo_tiempo tt JOIN persona p ON p.id = tt.persona_id"
                          " WHERE tt.trabajo_id = ? ORDER BY tt.id", (t["id"],)).fetchall()
    reales = sum(_minutos(x["inicio"], x["fin"], ahora) for x in tramos)
    previstas = t["mano_obra_decimas"] * 6 if t["mano_obra_decimas"] else None
    return {
        "id": t["id"], "orden_id": t["orden_id"], "descripcion": t["descripcion"], "estado": t["estado"],
        "previstas_min": previstas, "reales_min": reales,
        "diferencia_min": reales - previstas if previstas is not None else None,
        "terminado_en": t["terminado_en"],
        "en_marcha": [{"persona_id": x["persona_id"], "persona": x["nombre"], "desde": x["inicio"]}
                      for x in tramos if x["fin"] is None],
        "quienes": sorted({x["nombre"] for x in tramos}),
        "puede_empezar": puede_empezar(conn, t["id"])[0],
    }


def trabajos_de_orden(conn: sqlite3.Connection, orden_id: int, ahora: datetime | None = None) -> list[dict]:
    ahora = _cuando(ahora)
    return [_resumen_trabajo(conn, t, ahora) for t in conn.execute(
        "SELECT * FROM orden_trabajo WHERE orden_id = ? AND tipo = 'mano_obra' AND estado != 'rechazado'"
        " ORDER BY id", (orden_id,))]


def _ordenes_con_trabajo(conn: sqlite3.Connection, ids: list[int], ahora: datetime) -> list[dict]:
    salida = []
    for oid in ids:
        o = conn.execute("SELECT o.id, o.numero, o.estado, o.motivo, o.responsable_id, p.nombre AS responsable,"
                         " v.matricula, v.marca, v.modelo FROM orden o JOIN vehiculo v ON v.id = o.vehiculo_id"
                         " LEFT JOIN persona p ON p.id = o.responsable_id WHERE o.id = ?", (oid,)).fetchone()
        trabajos = [t for t in trabajos_de_orden(conn, oid, ahora) if t["previstas_min"] is not None
                    or t["reales_min"] or t["puede_empezar"] or t["terminado_en"]]
        if not trabajos:
            continue
        salida.append({
            "id": o["id"], "numero": o["numero"], "estado": o["estado"], "motivo": o["motivo"],
            "matricula": o["matricula"], "coche": f"{o['marca']} {o['modelo']}".strip(),
            "responsable_id": o["responsable_id"], "responsable": o["responsable"], "trabajos": trabajos,
        })
    return salida


def tablero_mecanico(conn: sqlite3.Connection, persona_id: int, ahora: datetime | None = None) -> dict:
    """Lo que ve el mecánico en la tablet: lo que tiene en marcha, los coches que lleva (con sus trabajos), los que no
    lleva nadie y su tiempo de hoy. Sin nombres de clientes ni importes: no le hacen falta para trabajar."""
    ahora = _cuando(ahora)
    p = _persona(conn, persona_id)
    abiertas = ("en_taller", "esperando_piezas", "listo")
    marcha = en_marcha(conn, persona_id)
    actual = None
    if marcha:
        t = _trabajo(conn, marcha["trabajo_id"])
        o = conn.execute("SELECT v.matricula, v.marca, v.modelo FROM orden o JOIN vehiculo v ON v.id = o.vehiculo_id"
                         " WHERE o.id = ?", (t["orden_id"],)).fetchone()
        actual = {"trabajo_id": t["id"], "orden_id": t["orden_id"], "numero": t["numero"],
                  "descripcion": t["descripcion"], "matricula": o["matricula"],
                  "coche": f"{o['marca']} {o['modelo']}".strip(), "desde": marcha["inicio"],
                  "minutos": _minutos(marcha["inicio"], None, ahora),
                  **{k: v for k, v in _resumen_trabajo(conn, t, ahora).items()
                     if k in ("previstas_min", "reales_min", "diferencia_min")}}
    marca = ",".join("?" * len(abiertas))
    mias = [f[0] for f in conn.execute(
        f"SELECT DISTINCT o.id FROM orden o LEFT JOIN orden_trabajo t ON t.orden_id = o.id"
        f" LEFT JOIN trabajo_tiempo tt ON tt.trabajo_id = t.id AND tt.persona_id = ?"
        f" WHERE o.estado IN ({marca}) AND (o.responsable_id = ? OR tt.id IS NOT NULL) ORDER BY o.id",
        (persona_id, *abiertas, persona_id))]
    libres = [f[0] for f in conn.execute(
        "SELECT id FROM orden WHERE estado = 'en_taller' AND responsable_id IS NULL ORDER BY id")]
    inicio_dia = ahora.replace(hour=0, minute=0, second=0)
    hoy_min = sum(_corta(x["inicio"], x["fin"], inicio_dia, ahora, ahora) for x in conn.execute(
        "SELECT inicio, fin FROM trabajo_tiempo WHERE persona_id = ? AND (fin IS NULL OR fin >= ?)",
        (persona_id, _iso(inicio_dia))))
    return {"persona": {"id": p["id"], "nombre": p["nombre"]}, "en_marcha": actual,
            "mios": _ordenes_con_trabajo(conn, mias, ahora),
            "sin_nadie": _ordenes_con_trabajo(conn, [x for x in libres if x not in mias], ahora),
            "hoy_min": hoy_min, "ahora": ahora.isoformat(timespec="minutes")}


def _corta(inicio: str, fin: str | None, desde: datetime, hasta: datetime, ahora: datetime) -> int:
    """Minutos del tramo que caen entre `desde` y `hasta`."""
    a = max(datetime.fromisoformat(inicio), desde)
    b = min(datetime.fromisoformat(fin) if fin else ahora, hasta)
    return max(0, int((b - a).total_seconds() // 60))


# --- Lo que ve el jefe de taller ----------------------------------------------------------------------------------

def horas(conn: sqlite3.Connection, desde: date, hasta: date, ahora: datetime | None = None) -> dict:
    """Horas por mecánico entre `desde` y `hasta` (incluidos), trabajos terminados en el periodo con su diferencia
    (primero donde más se pierde) y lo que está en marcha ahora, con los que ya pasan de lo previsto."""
    ahora = _cuando(ahora)
    if hasta < desde:
        raise DatoNoValido("La fecha final va después de la inicial.")
    if (hasta - desde).days >= MAX_DIAS_INFORME:
        raise DatoNoValido(f"El periodo es como mucho de {MAX_DIAS_INFORME} días.")
    a = datetime.combine(desde, datetime.min.time())
    b = datetime.combine(hasta + timedelta(days=1), datetime.min.time())
    personas = {f["id"]: {"id": f["id"], "nombre": f["nombre"], "rol": f["rol"], "trabajadas_min": 0,
                          "previstas_min": 0, "reales_min": 0, "trabajos": 0, "sin_previstas": 0}
                for f in conn.execute("SELECT id, nombre, rol FROM persona WHERE activa = 1 AND rol IN (?, ?)"
                                      " ORDER BY rol = 'admin', nombre", ROLES)}

    def fila(pid: int) -> dict:
        if pid not in personas:  # alguien que ya no está en el equipo pero trabajó en el periodo
            q = _persona(conn, pid)
            personas[pid] = {"id": pid, "nombre": q["nombre"], "rol": q["rol"], "trabajadas_min": 0,
                             "previstas_min": 0, "reales_min": 0, "trabajos": 0, "sin_previstas": 0}
        return personas[pid]

    for x in conn.execute("SELECT persona_id, inicio, fin FROM trabajo_tiempo WHERE inicio < ? AND (fin IS NULL"
                          " OR fin > ?)", (_iso(b), _iso(a))):
        fila(x["persona_id"])["trabajadas_min"] += _corta(x["inicio"], x["fin"], a, b, ahora)

    terminados = []
    for t in conn.execute(
            "SELECT t.*, o.numero, v.matricula FROM orden_trabajo t JOIN orden o ON o.id = t.orden_id"
            " JOIN vehiculo v ON v.id = o.vehiculo_id WHERE t.terminado_en >= ? AND t.terminado_en < ?"
            " ORDER BY t.terminado_en", (_iso(a), _iso(b))):
        r = _resumen_trabajo(conn, t, ahora)
        por: dict[int, int] = {}
        for f in conn.execute("SELECT persona_id, inicio, fin FROM trabajo_tiempo WHERE trabajo_id = ?", (t["id"],)):
            por[f["persona_id"]] = por.get(f["persona_id"], 0) + _minutos(f["inicio"], f["fin"], ahora)
        total = sum(por.values())
        for pid, m in por.items():
            q = fila(pid)
            q["trabajos"] += 1
            q["reales_min"] += m
            if r["previstas_min"] is None:
                q["sin_previstas"] += 1
            elif total:
                q["previstas_min"] += round(r["previstas_min"] * m / total)
        terminados.append({**r, "numero": t["numero"], "matricula": t["matricula"],
                           "sin_tiempo": total == 0})
    for q in personas.values():
        q["diferencia_min"] = q["reales_min"] - q["previstas_min"]
    terminados.sort(key=lambda r: -(r["diferencia_min"] or 0))

    marcha = []
    for x in conn.execute("SELECT tt.trabajo_id, tt.persona_id, tt.inicio, p.nombre FROM trabajo_tiempo tt"
                          " JOIN persona p ON p.id = tt.persona_id WHERE tt.fin IS NULL ORDER BY tt.inicio"):
        t = _trabajo(conn, x["trabajo_id"])
        r = _resumen_trabajo(conn, t, ahora)
        mat = conn.execute("SELECT v.matricula FROM orden o JOIN vehiculo v ON v.id = o.vehiculo_id WHERE o.id = ?",
                           (t["orden_id"],)).fetchone()[0]
        marcha.append({"persona_id": x["persona_id"], "persona": x["nombre"], "desde": x["inicio"],
                       "minutos": _minutos(x["inicio"], None, ahora), "numero": t["numero"], "matricula": mat,
                       "orden_id": t["orden_id"], "trabajo_id": t["id"], "descripcion": t["descripcion"],
                       "previstas_min": r["previstas_min"], "reales_min": r["reales_min"],
                       "pasado": r["diferencia_min"] is not None and r["diferencia_min"] > 0})
    gente = sorted(personas.values(), key=lambda q: (q["rol"] == "admin", q["nombre"]))
    return {
        "desde": desde.isoformat(), "hasta": hasta.isoformat(), "personas": gente,
        "total": {k: sum(q[k] for q in gente) for k in ("trabajadas_min", "previstas_min", "reales_min")},
        "terminados": terminados, "en_marcha": marcha, "ahora": ahora.isoformat(timespec="minutes"),
    }
