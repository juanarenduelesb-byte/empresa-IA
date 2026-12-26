"""Turnos y registro de jornada (Hostelería, HO18 a HO20).

Norma leída el 13/12/2026 y copiada en `servicios/hosteleria/normativa.md` (apartado 3), Estatuto de los Trabajadores:
- Art. 34.3: doce horas entre el final de una jornada y el comienzo de la siguiente; nueve horas diarias de trabajo
  efectivo, salvo convenio; los menores de dieciocho años, ocho.
- Art. 34.4: quince minutos de descanso si la jornada continuada pasa de seis horas; en los menores, treinta si pasa de
  cuatro y media.
- Art. 34.9: registro diario con la hora concreta de inicio y de fin, guardado cuatro años y a disposición de la
  persona, de sus representantes y de la Inspección.
No se han leído el RD 1561/1995 ni ningún convenio: el programa avisa con lo de arriba y los límites del convenio los
pone el dueño. Nunca calcula nóminas ni dice que una pausa sea o no tiempo de trabajo: enseña las dos cifras.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sqlite3
from datetime import date, datetime, timedelta

from . import visto
from .db import transaccion
from .errores import Conflicto, DatoNoValido, NoEncontrado

HORA = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
MENOR_DIA, SEGUIDO, SEGUIDO_MENOR = 480, 360, 270
OLVIDO_H = 16  # quien «lleva dentro» más de esto se olvidó de fichar la salida: la siguiente vez, entra
DUDA_H = 9  # y si lleva más de esto, puede ser que siga o que ayer se le olvidara: se le deja elegir
RETRASO_MIN = 10
PRONTO_MIN = 60  # quien entra a medianoche y ficha un poco antes, ficha ese turno y no el día de antes
TIPOS = {"entrada": "Entrada", "pausa": "Empieza la pausa", "vuelta": "Vuelve de la pausa", "salida": "Salida"}
HORA_REPETIDA = "Esa noche se atrasó el reloj y la hora de 2:00 a 2:59 pasó dos veces: puede faltar una hora"
SIN_VUELTA = "Salió sin fichar la vuelta de la pausa: todo ese rato cuenta como pausa"
DEJA = {"entrada": "dentro", "vuelta": "dentro", "pausa": "pausa", "salida": "fuera"}
SIGUE = {"fuera": ("entrada",), "dentro": ("pausa", "salida"), "pausa": ("vuelta", "salida")}


def _texto(t: str | None, que: str, minimo: int, maximo: int) -> str:
    t = " ".join((t or "").split())
    if not minimo <= len(t) <= maximo:
        raise DatoNoValido(f"{que}: escribe entre {minimo} y {maximo} letras.")
    return t


def _dia(t: str) -> date:
    try:
        return date.fromisoformat(t)
    except ValueError as e:
        raise DatoNoValido("Revisa la fecha.") from e


def lunes(t: str) -> date:
    d = _dia(t)
    return d - timedelta(days=d.weekday())


def _minutos(hora: str) -> int:
    return int(hora[:2]) * 60 + int(hora[3:])


def _tramo(t: dict) -> tuple[datetime, datetime]:
    base = datetime.fromisoformat(t["fecha"])
    a, b = _minutos(t["inicio"]), _minutos(t["fin"])
    return base + timedelta(minutes=a), base + timedelta(minutes=b if b > a else b + 1440)


def _dura(a: datetime, b: datetime) -> int:
    """Minutos de verdad entre dos horas del local, también la noche en que cambia la hora: el descanso y la jornada que
    mira el cuadrante se cuentan como el registro (`_entre`), no como los marca el reloj."""
    return int(b.timestamp() - a.timestamp()) // 60


def horas(minutos: int) -> str:
    h, m = divmod(abs(minutos), 60)
    return f"{'−' if minutos < 0 else ''}{h} h" + (f" {m} min" if m else "")


# ---------- quién, dónde y con qué límites ----------

def equipo(conn: sqlite3.Connection, todos: bool = False) -> list[dict]:
    return [{**dict(f), "menor": bool(f["menor"]), "activa": bool(f["activa"])} for f in conn.execute(
        "SELECT p.id, p.nombre, p.rol, p.activa, f.puesto_id, u.nombre AS puesto, f.semana_min, IFNULL(f.menor, 0) AS"  # noqa: S608
        " menor FROM persona p LEFT JOIN turno_ficha f ON f.persona_id = p.id LEFT JOIN puesto u ON u.id = f.puesto_id"
        f" {'' if todos else 'WHERE p.activa = 1'} ORDER BY IFNULL(f.puesto_id, 99), p.nombre COLLATE NOCASE")]


def puestos(conn: sqlite3.Connection) -> list[dict]:
    return [dict(f) for f in conn.execute("SELECT id, nombre FROM puesto WHERE activo = 1 ORDER BY id")]


def poner_ficha(conn: sqlite3.Connection, persona_id: int, puesto_id: int | None, semana_min: int | None,
                menor: bool) -> None:
    _persona(conn, persona_id)
    if puesto_id is not None:
        _puesto(conn, puesto_id)
    if semana_min is not None and not 0 <= semana_min <= 3600:
        raise DatoNoValido("Revisa las horas de contrato.")
    conn.execute("INSERT INTO turno_ficha (persona_id, puesto_id, semana_min, menor) VALUES (?, ?, ?, ?) ON CONFLICT"
                 " (persona_id) DO UPDATE SET puesto_id = excluded.puesto_id, semana_min = excluded.semana_min, menor ="
                 " excluded.menor", (persona_id, puesto_id, semana_min, int(menor)))


def ajustes(conn: sqlite3.Connection) -> dict:
    return dict(conn.execute("SELECT max_dia_min, descanso_min, convenio FROM turno_ajuste WHERE id = 1").fetchone())


def poner_ajustes(conn: sqlite3.Connection, max_dia_min: int, descanso_min: int, convenio: str | None) -> None:
    convenio = _texto(convenio, "Qué dice tu convenio", 5, 200) if (convenio or "").strip() else None
    if not 720 <= descanso_min <= 1440:
        raise DatoNoValido("Entre una jornada y la siguiente tiene que haber doce horas o más (ET, art. 34.3).")
    if not 60 <= max_dia_min <= 720:
        raise DatoNoValido("El máximo al día va de 1 a 12 horas.")
    if max_dia_min > 540 and convenio is None:
        raise DatoNoValido("Más de nueve horas al día solo con convenio o acuerdo de empresa (ET, art. 34.3): escribe"
                           " cuál.")
    conn.execute("UPDATE turno_ajuste SET max_dia_min = ?, descanso_min = ?, convenio = ? WHERE id = 1",
                 (max_dia_min, descanso_min, convenio))


def _persona(conn: sqlite3.Connection, persona_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM persona WHERE id = ?", (persona_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Esa persona no existe.")
    return f


def _puesto(conn: sqlite3.Connection, puesto_id: int) -> None:
    if not conn.execute("SELECT 1 FROM puesto WHERE id = ? AND activo = 1", (puesto_id,)).fetchone():
        raise NoEncontrado("Ese puesto no existe.")


# ---------- cuadrante ----------

_SQL = ("SELECT t.id, t.persona_id, t.fecha, t.inicio, t.fin, t.puesto_id, t.nota, u.nombre AS puesto, p.nombre AS"
        " persona FROM turno t JOIN puesto u ON u.id = t.puesto_id JOIN persona p ON p.id = t.persona_id")


def _turnos(conn: sqlite3.Connection, desde: date, hasta: date) -> list[dict]:
    return [{**dict(f), "huella": huella(f)} for f in conn.execute(
        f"{_SQL} WHERE t.fecha BETWEEN ? AND ? ORDER BY t.fecha, t.inicio, t.id",
        (desde.isoformat(), hasta.isoformat()))]


def huella(t: sqlite3.Row) -> str:
    return visto.huella([t[k] for k in ("persona_id", "fecha", "inicio", "fin", "puesto_id", "nota")])


def _sin_tocar(conn: sqlite3.Connection, turno_id: int, huella_vista: str | None) -> None:
    f = conn.execute("SELECT * FROM turno WHERE id = ?", (turno_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Ese turno no existe.")
    visto.comprobar(huella_vista, huella(f), "este turno")


def _choca(conn: sqlite3.Connection, nuevo: dict, propio: int | None = None) -> None:
    a, b = _tramo(nuevo)
    d = _dia(nuevo["fecha"])
    for t in _turnos(conn, d - timedelta(days=1), d + timedelta(days=1)):
        if t["persona_id"] != nuevo["persona_id"] or t["id"] == propio:
            continue
        c, e = _tramo(t)
        if a < e and c < b:
            raise Conflicto(f"{t['persona'].split()[0]} ya tiene un turno de {t['inicio']} a {t['fin']} que se pisa con"
                            " ese.")


def poner_turno(conn: sqlite3.Connection, quien: int, ahora: str, persona_id: int, fecha: str, inicio: str, fin: str,
                puesto_id: int, nota: str | None = None, turno_id: int | None = None,
                huella_vista: str | None = None) -> int:
    p = _persona(conn, persona_id)
    if not p["activa"]:
        raise DatoNoValido("Esa persona ya no está en el equipo.")
    fecha = _dia(fecha).isoformat()
    if not HORA.fullmatch(inicio) or not HORA.fullmatch(fin):
        raise DatoNoValido("La hora se escribe así: 12:30.")
    if inicio == fin:
        raise DatoNoValido("Un turno no puede empezar y acabar a la misma hora.")
    nota = _texto(nota, "La nota", 1, 120) if (nota or "").strip() else None
    datos = {"persona_id": persona_id, "fecha": fecha, "inicio": inicio, "fin": fin}
    with transaccion(conn):
        if turno_id is not None:
            _sin_tocar(conn, turno_id, huella_vista)
        _puesto(conn, puesto_id)
        a, b = _tramo(datos)
        if b - a > timedelta(hours=14):
            raise DatoNoValido("Ese turno dura más de catorce horas: revisa las horas.")
        _choca(conn, datos, turno_id)
        v = (persona_id, fecha, inicio, fin, puesto_id, nota, quien, ahora)
        if turno_id is None:
            return conn.execute("INSERT INTO turno (persona_id, fecha, inicio, fin, puesto_id, nota, puesto_por,"
                                " puesto_en) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", v).lastrowid
        conn.execute("UPDATE turno SET persona_id = ?, fecha = ?, inicio = ?, fin = ?, puesto_id = ?, nota = ?,"
                     " puesto_por = ?, puesto_en = ? WHERE id = ?", (*v, turno_id))
    return turno_id


def quitar_turno(conn: sqlite3.Connection, turno_id: int, huella_vista: str | None = None) -> None:
    with transaccion(conn):
        _sin_tocar(conn, turno_id, huella_vista)
        conn.execute("DELETE FROM turno WHERE id = ?", (turno_id,))


def copiar_semana(conn: sqlite3.Connection, quien: int, ahora: str, semana: str) -> dict:
    """Trae los turnos de la semana de antes. Lo que ya está puesto no se toca y lo que se pisaría, no entra."""
    ini = lunes(semana)
    puestos_ya, saltados, n = _turnos(conn, ini, ini + timedelta(days=6)), 0, 0
    dias_ya = {(t["persona_id"], t["fecha"]) for t in puestos_ya}
    activas = {p["id"] for p in equipo(conn)}
    with transaccion(conn):
        for t in _turnos(conn, ini - timedelta(days=7), ini - timedelta(days=1)):
            fecha = (_dia(t["fecha"]) + timedelta(days=7)).isoformat()
            if t["persona_id"] not in activas or (t["persona_id"], fecha) in dias_ya:
                saltados += 1
                continue
            try:
                poner_turno(conn, quien, ahora, t["persona_id"], fecha, t["inicio"], t["fin"], t["puesto_id"])
                n += 1
            except Conflicto:
                saltados += 1
    return {"copiados": n, "saltados": saltados}


def revisar(turnos: list[dict], gente: dict[int, dict], aj: dict, desde: date, hasta: date) -> list[dict]:
    """Lo que no cuadra con el art. 34 del ET o con los límites del local, entre dos días."""
    avisos = []
    por: dict[int, dict[str, list[dict]]] = {}
    for t in turnos:
        por.setdefault(t["persona_id"], {}).setdefault(t["fecha"], []).append(t)

    def avisa(clase: str, t: dict, texto: str) -> None:
        if desde.isoformat() <= t["fecha"] <= hasta.isoformat():
            avisos.append({"clase": clase, "persona_id": t["persona_id"], "fecha": t["fecha"], "texto": texto})

    for pid, dias in por.items():
        menor = gente.get(pid, {}).get("menor", False)
        antes: datetime | None = None
        for fecha in sorted(dias):
            ts = sorted(dias[fecha], key=lambda t: t["inicio"])
            nombre, tramos = ts[0]["persona"].split()[0], [_tramo(t) for t in ts]
            total = sum(_dura(a, b) for a, b in tramos)
            tope = min(MENOR_DIA, aj["max_dia_min"]) if menor else aj["max_dia_min"]
            dia = f"{_dia(fecha):%d/%m}"
            if total > tope:
                norma = ("ET, art. 34.3: los menores, ocho horas" if menor and tope == MENOR_DIA else "ET, art. 34.3"
                         if tope == 540 else "el límite que habéis puesto")
                avisa("dia", ts[0], f"{nombre}, el {dia}: {horas(total)} en un día. El máximo es de {horas(tope)}"
                                    f" ({norma}).")
            if antes is not None:
                libre = _dura(antes, tramos[0][0])
                if libre < aj["descanso_min"]:
                    avisa("descanso", ts[0], f"{nombre} sale el {antes:%d/%m} a las {antes:%H:%M}"
                                             f" y entra el {dia} a las {ts[0]['inicio']}: descansa {horas(libre)}."
                                             f" Tienen que ser {horas(aj['descanso_min'])} (ET, art. 34.3).")
            # Dos tramos pegados son una jornada seguida: sin hueco en medio no hay descanso.
            corte, hasta_aqui = tramos[0]
            for a, b in tramos:
                if a > hasta_aqui:
                    corte = a
                hasta_aqui = b
                seguido = _dura(corte, b)
                limite, pausa = (SEGUIDO_MENOR, 30) if menor else (SEGUIDO, 15)
                if seguido > limite:
                    avisa("pausa", ts[0], f"{nombre}, el {dia}: {horas(seguido)} seguidas. Le toca una pausa de"
                                          f" {pausa} minutos como mínimo (ET, art. 34.4).")
                    break
            antes = tramos[-1][1]
    return sorted(avisos, key=lambda x: (x["clase"] == "pausa", x["fecha"], x["persona_id"]))


def _publicado(conn: sqlite3.Connection, ini: date) -> dict | None:
    f = conn.execute("SELECT c.*, p.nombre AS persona FROM cuadrante_publicado c JOIN persona p ON p.id = c.persona_id"
                     " WHERE c.semana = ? ORDER BY c.id DESC LIMIT 1", (ini.isoformat(),)).fetchone()
    return {"turnos": json.loads(f["contenido"]), "persona": f["persona"], "momento": f["momento"],
            "motivo": f["motivo"]} if f else None


def _contenido(turnos: list[dict]) -> list[dict]:
    return [{k: t[k] for k in ("persona_id", "persona", "fecha", "inicio", "fin", "puesto", "nota")} for t in turnos]


def cuadrante(conn: sqlite3.Connection, semana: str, borrador: bool) -> dict:
    """La semana. Quien la hace ve el borrador con sus avisos; el equipo, lo último que se publicó."""
    ini = lunes(semana)
    dias = [(ini + timedelta(days=i)).isoformat() for i in range(7)]
    pub = _publicado(conn, ini)
    r = {"semana": ini.isoformat(), "dias": dias,
         "publicado": {k: pub[k] for k in ("persona", "momento")} if pub else None}
    if not borrador:
        gente = [{"id": p["id"], "nombre": p["nombre"], "puesto": p["puesto"]} for p in equipo(conn)]
        return r | {"turnos": pub["turnos"] if pub else [], "equipo": gente}
    # Con un día por cada lado: el descanso del lunes depende de a qué hora se salió el domingo.
    todos = _turnos(conn, ini - timedelta(days=1), ini + timedelta(days=7))
    suyos = [t for t in todos if dias[0] <= t["fecha"] <= dias[6]]
    con = {t["persona_id"] for t in suyos}
    # Quien ya no está sigue saliendo mientras tenga turnos: si no, se publicarían sin que nadie los viera.
    gente = [p for p in equipo(conn, todos=True) if p["activa"] or p["id"] in con]
    avisos = [a for a in revisar(todos, {p["id"]: p for p in gente}, ajustes(conn), ini, ini + timedelta(days=7))
              if a["fecha"] <= dias[6] or a["clase"] == "descanso"]
    for p in gente:
        p["minutos"] = sum(_dura(*_tramo(t)) for t in suyos if t["persona_id"] == p["id"])
    return r | {"turnos": suyos, "avisos": avisos, "equipo": gente, "puestos": puestos(conn), "ajustes": ajustes(conn),
                "huella": visto.huella(_contenido(suyos)),
                "cambiado": pub is not None and pub["turnos"] != _contenido(suyos), "sin_turnos": len(gente) - len(con)}


def publicar(conn: sqlite3.Connection, quien: int, ahora: str, semana: str, motivo: str | None = None,
             huella_vista: str | None = None) -> None:
    c = cuadrante(conn, semana, True)
    visto.comprobar(huella_vista, c["huella"], "esta semana", "publicarla")
    if c["publicado"] and not c["cambiado"]:
        raise Conflicto("Ya está publicado tal como está.")
    if not c["turnos"] and not (c["publicado"] and c["cambiado"]):  # vaciar una ya publicada, sí: se cierra esos días
        raise DatoNoValido("Esa semana no tiene ningún turno todavía.")
    # La pausa se hace dentro del turno: no impide publicar. Lo demás, solo diciendo por qué.
    serios = [a["texto"] for a in c["avisos"] if a["clase"] != "pausa"]
    motivo = _texto(motivo, "Por qué se publica así", 5, 300) if serios else None
    conn.execute("INSERT INTO cuadrante_publicado (semana, contenido, avisos, motivo, persona_id, momento)"
                 " VALUES (?, ?, ?, ?, ?, ?)",
                 (c["semana"], json.dumps(_contenido(c["turnos"]), ensure_ascii=False),
                  json.dumps(serios, ensure_ascii=False), motivo, quien, ahora))


# ---------- fichar ----------

def _validos(conn: sqlite3.Connection, persona_id: int, desde: str, hasta: str) -> list[dict]:
    """Los fichajes que cuentan entre dos momentos: ni los corregidos ni los que quitan a otro."""
    quedan = [dict(f) for f in conn.execute(
        "SELECT f.* FROM fichaje f WHERE f.persona_id = ? AND f.quita = 0 AND f.momento BETWEEN ? AND ? AND NOT EXISTS"
        " (SELECT 1 FROM fichaje c WHERE c.corrige_id = f.id) ORDER BY f.momento, f.id", (persona_id, desde, hasta))]
    # Una corrección no lleva segundos: salir y volver a entrar a las 16:00 son dos fichajes a la vez. Va antes el que
    # sigue al anterior, no el que se escribió primero.
    vs: list[dict] = []
    while quedan:
        a_la_vez = [f for f in quedan if f["momento"] == quedan[0]["momento"]]
        toca = SIGUE[DEJA[vs[-1]["tipo"]] if vs else "fuera"]
        f = next((x for x in a_la_vez if x["tipo"] in toca), a_la_vez[0])
        quedan.remove(f)
        vs.append(f)
    return vs


def _mas(ahora: str, **cuanto) -> str:
    return (datetime.fromisoformat(ahora) + timedelta(**cuanto)).isoformat(timespec="seconds")


def situacion(conn: sqlite3.Connection, persona_id: int, ahora: str) -> dict:
    vs = _validos(conn, persona_id, _mas(ahora, hours=-OLVIDO_H), ahora)
    u = vs[-1] if vs else None
    estado = DEJA[u["tipo"]] if u else "fuera"
    entro = next((f["momento"] for f in reversed(vs) if f["tipo"] == "entrada"), None) if estado != "fuera" else None
    if entro is None:  # paró o volvió, pero la entrada es de hace más de lo que dura un día: se olvidó de salir
        estado = "fuera"
    return {"estado": estado, "desde": u["momento"] if u else None, "entro": entro,
            "puede": [*SIGUE[estado], *(["entrada"] if entro and _mas(entro, hours=DUDA_H) < ahora else [])]}


def fichar(conn: sqlite3.Connection, persona_id: int, ahora: str, tipo: str) -> dict:
    """La persona apunta su entrada, su pausa o su salida, con la hora del ordenador del local."""
    if tipo not in TIPOS:
        raise DatoNoValido("Di si entras, sales o paras.")
    with transaccion(conn):
        s = situacion(conn, persona_id, ahora)
        if s["desde"] is not None and ahora < _mas(s["desde"], minutes=1):
            raise Conflicto("Acabas de fichar: espera un minuto.")
        if tipo not in s["puede"]:
            raise Conflicto({"fuera": "Todavía no has fichado la entrada.", "dentro": "Ya habías fichado la entrada.",
                             "pausa": "Estás en una pausa: ficha primero la vuelta."}[s["estado"]])
        conn.execute("INSERT INTO fichaje (persona_id, tipo, momento, apuntado_por, apuntado_en)"
                     " VALUES (?, ?, ?, ?, ?)", (persona_id, tipo, ahora, persona_id, ahora))
    return situacion(conn, persona_id, ahora)


def corregir(conn: sqlite3.Connection, quien: int, ahora: str, motivo: str, persona_id: int | None = None,
             fichaje_id: int | None = None, tipo: str | None = None, momento: str | None = None,
             quitar: bool = False) -> int:
    """Pone uno que faltaba, cambia la hora de otro o lo deja sin efecto. Lo de antes se sigue viendo siempre."""
    motivo = _texto(motivo, "Por qué se corrige", 5, 200)
    with transaccion(conn):
        if fichaje_id is not None:
            f = conn.execute("SELECT * FROM fichaje WHERE id = ?", (fichaje_id,)).fetchone()
            if f is None or f["quita"]:
                raise NoEncontrado("Ese fichaje no existe.")
            if conn.execute("SELECT 1 FROM fichaje WHERE corrige_id = ?", (fichaje_id,)).fetchone():
                raise Conflicto("Ese fichaje ya está corregido: corrige el último.")
            persona_id, tipo = f["persona_id"], tipo or f["tipo"]
            momento = f["momento"] if quitar else momento
        elif quitar:
            raise DatoNoValido("Di qué fichaje se quita.")
        if persona_id is None or tipo not in TIPOS:
            raise DatoNoValido("Di de quién es y qué se apunta.")
        _persona(conn, persona_id)
        try:
            cuando = datetime.fromisoformat(momento or "")
        except ValueError as e:
            raise DatoNoValido("Di el día y la hora.") from e
        if cuando.tzinfo is not None:
            raise DatoNoValido("Di el día y la hora del local.")
        momento = cuando.isoformat(timespec="seconds")
        if momento > ahora:
            raise DatoNoValido("No se puede apuntar una hora que todavía no ha llegado.")
        return conn.execute("INSERT INTO fichaje (persona_id, tipo, momento, apuntado_por, apuntado_en, corrige_id,"
                            " quita, motivo) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                            (persona_id, tipo, momento, quien, ahora, fichaje_id, int(quitar), motivo)).lastrowid


def de_quien(conn: sqlite3.Connection, fichaje_id: int) -> int:
    f = conn.execute("SELECT persona_id FROM fichaje WHERE id = ?", (fichaje_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Ese fichaje no existe.")
    return f["persona_id"]


def responder(conn: sqlite3.Connection, persona_id: int, ahora: str, fichaje_id: int, conforme: bool,
              nota: str | None = None) -> None:
    f = conn.execute("SELECT * FROM fichaje WHERE id = ? AND motivo IS NOT NULL", (fichaje_id,)).fetchone()
    if f is None or f["persona_id"] != persona_id:
        raise NoEncontrado("Esa corrección no es de tu registro.")
    nota = _texto(nota, "Qué no te cuadra", 3, 300) if not conforme or (nota or "").strip() else None
    if conn.execute("SELECT 1 FROM fichaje_visto WHERE fichaje_id = ?", (fichaje_id,)).fetchone():
        raise Conflicto("Ya habías contestado.")
    conn.execute("INSERT INTO fichaje_visto (fichaje_id, conforme, nota, momento) VALUES (?, ?, ?, ?)",
                 (fichaje_id, int(conforme), nota, ahora))


def pedir(conn: sqlite3.Connection, persona_id: int, ahora: str, fecha: str, texto: str) -> int:
    if _dia(fecha).isoformat() > ahora[:10]:
        raise DatoNoValido("Ese día todavía no ha llegado.")
    return conn.execute("INSERT INTO fichaje_peticion (persona_id, fecha, texto, momento) VALUES (?, ?, ?, ?)",
                        (persona_id, fecha, _texto(texto, "Qué hay que corregir", 5, 300), ahora)).lastrowid


def resolver(conn: sqlite3.Connection, quien: int, ahora: str, peticion_id: int, respuesta: str) -> None:
    respuesta = _texto(respuesta, "La respuesta", 3, 300)
    if not conn.execute("SELECT 1 FROM fichaje_peticion WHERE id = ?", (peticion_id,)).fetchone():
        raise NoEncontrado("Esa petición no existe.")
    if conn.execute("SELECT 1 FROM fichaje_peticion_fin WHERE peticion_id = ?", (peticion_id,)).fetchone():
        raise Conflicto("Ya estaba contestada.")
    conn.execute("INSERT INTO fichaje_peticion_fin (peticion_id, respuesta, persona_id, momento) VALUES (?, ?, ?, ?)",
                 (peticion_id, respuesta, quien, ahora))


def peticiones(conn: sqlite3.Connection, persona_id: int | None = None, abiertas: bool = False) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT q.*, p.nombre AS persona, f.respuesta, f.momento AS respondida, r.nombre AS responde FROM"  # noqa: S608
        " fichaje_peticion q JOIN persona p ON p.id = q.persona_id LEFT JOIN fichaje_peticion_fin f ON f.peticion_id ="
        " q.id LEFT JOIN persona r ON r.id = f.persona_id WHERE (?1 IS NULL OR q.persona_id = ?1)"
        f" {'AND f.peticion_id IS NULL' if abiertas else ''} ORDER BY q.id DESC LIMIT 100", (persona_id,))]


# ---------- registro de jornada ----------

def _entre(a: str, b: str) -> int:
    """Minutos de verdad entre dos horas del local: la noche en que cambia la hora, uno más o uno menos por hora."""
    return max(0, int((datetime.fromisoformat(b).astimezone() - datetime.fromisoformat(a).astimezone())
                      .total_seconds()) // 60)


def _hora_repetida(momento: str) -> bool:
    """La madrugada en que se atrasa el reloj, de 2:00 a 2:59 pasa dos veces y el fichaje no dice en cuál fue."""
    t = datetime.fromisoformat(momento)
    return t.replace(fold=0).timestamp() < t.replace(fold=1).timestamp()  # en marzo, la hora que falta da al revés


def _jornadas(vs: list[dict], ahora: str) -> list[dict]:
    """Los fichajes de una persona, en orden, hechos jornadas. Lo que no casa se dice: no se inventa ninguna hora."""
    salida: list[dict] = []
    j: dict | None = None

    def cierra(fin: str | None, falta: str | None = None) -> None:
        nonlocal j
        if j is None:
            return
        if j["_pausa"] is not None:
            if fin is not None:  # salió sin volver de la pausa: la pausa acaba con la jornada
                j["pausa_min"] += _entre(j["_pausa"], fin)
                j["sin_vuelta"] = _entre(j["_pausa"], fin) > 0
            j["_pausa"] = None
        j["salida"] = fin
        j["minutos"] = max(0, _entre(j["entrada"], fin) - j["pausa_min"]) if fin and j["entrada"] else None
        if falta:
            j["falta"] = falta
        j["hora_repetida"] = any(_hora_repetida(t) for t in (j["entrada"], fin, *j["_marcas"]) if t)
        salida.append({k: v for k, v in j.items() if k[0] != "_"})
        j = None

    def nueva(entrada: str | None, fecha: str, falta: str | None = None) -> dict:
        return {"fecha": fecha, "entrada": entrada, "salida": None, "pausa_min": 0, "minutos": None, "falta": falta,
                "abierta": False, "sin_vuelta": False, "_pausa": None, "_marcas": []}

    for f in vs:
        t, m = f["tipo"], f["momento"]
        if t != "entrada" and j is not None and j["entrada"] is not None and _mas(j["entrada"], hours=OLVIDO_H) < m:
            cierra(None, "Falta la salida")  # ya es de otro día: no se suma una jornada de treinta horas
        if t == "entrada":
            cierra(None, "Falta la salida")
            j = nueva(m, m[:10])
        elif j is None:
            j = nueva(None, m[:10], "Falta la entrada")
            if t == "salida":
                cierra(m, "Falta la entrada")
            elif t == "pausa":
                j["_pausa"] = m
        elif t == "pausa" and j["_pausa"] is None:
            j["_pausa"] = m
        elif t == "vuelta" and j["_pausa"] is not None:
            j["pausa_min"] += _entre(j["_pausa"], m)
            j["_pausa"] = None
        elif t == "salida":
            cierra(m)
        if j is not None:
            j["_marcas"].append(m)
    if j is not None:
        dentro = j["entrada"] is not None and _mas(j["entrada"], hours=OLVIDO_H) > ahora
        j["abierta"] = dentro
        cierra(None, None if dentro else j["falta"] or "Falta la salida")
    return salida


def registro(conn: sqlite3.Connection, persona_id: int, desde: str, hasta: str, ahora: str) -> dict:
    """El registro de una persona entre dos días, con cada corrección a la vista (ET, art. 34.9)."""
    d1, d2, p = _dia(desde), _dia(hasta), _persona(conn, persona_id)
    desde, hasta = d1.isoformat(), d2.isoformat()
    if d1 > d2 or (d2 - d1).days > 366:
        raise DatoNoValido("Elige un año como mucho, con la primera fecha antes que la última.")
    # Un día por cada lado, para no partir la noche; luego cuenta el día en que se entró.
    vs = _validos(conn, persona_id, (d1 - timedelta(days=1)).isoformat(), f"{d2 + timedelta(days=2)}")
    js = [x for x in _jornadas(vs, ahora) if desde <= x["fecha"] <= hasta]
    # La última noche acaba al día siguiente: lo corregido de esa madrugada va con ella, hasta que se vuelve a entrar.
    tope = f"{d2 + timedelta(days=1)}"
    if js and js[-1]["entrada"]:
        ultima = js[-1]["entrada"]
        tope = max(tope, min([_mas(ultima, hours=OLVIDO_H + 1),
                              *(f["momento"] for f in vs if f["tipo"] == "entrada" and f["momento"] > ultima)]))
    correcciones = [
        {**dict(f), "quita": bool(f["quita"]), "conforme": None if f["conforme"] is None else bool(f["conforme"])}
        for f in conn.execute(
            "SELECT f.id, f.tipo, f.momento, f.apuntado_en, f.motivo, f.quita, q.nombre AS quien, a.momento AS antes,"
            " a.tipo AS tipo_antes, v.conforme, v.nota AS respuesta FROM fichaje f JOIN persona q ON q.id ="
            " f.apuntado_por LEFT JOIN fichaje a ON a.id = f.corrige_id LEFT JOIN fichaje_visto v ON v.fichaje_id ="
            " f.id WHERE f.persona_id = ? AND f.motivo IS NOT NULL AND ((f.momento >= ? AND f.momento < ?) OR"
            " (a.momento >= ? AND a.momento < ?)) ORDER BY f.id", (persona_id, desde, tope, desde, tope))]
    centro = conn.execute("SELECT nombre, nif FROM centro").fetchone()
    r = {"persona_id": persona_id, "persona": p["nombre"], "centro": centro["nombre"], "nif": centro["nif"],
         "desde": desde, "hasta": hasta, "hecho_en": ahora, "jornadas": js, "correcciones": correcciones,
         "minutos": sum(x["minutos"] or 0 for x in js), "pausa_min": sum(x["pausa_min"] for x in js),
         "sin_cerrar": sum(1 for x in js if x["falta"])}
    r["huella"] = hashlib.sha256(json.dumps(r, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    return r


def fichajes_del_dia(conn: sqlite3.Connection, persona_id: int, fecha: str) -> list[dict]:
    d = _dia(fecha)
    return [{k: f[k] for k in ("id", "tipo", "momento", "motivo")} for f in
            _validos(conn, persona_id, d.isoformat(), f"{(d + timedelta(days=1)).isoformat()}T12:00:00")]


def registro_csv(conn: sqlite3.Connection, personas: list[int], desde: str, hasta: str, ahora: str) -> bytes:
    """Una hoja para la persona, sus representantes o la Inspección. Primero las jornadas y después las correcciones."""
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";", lineterminator="\r\n")

    def segura(v) -> str:  # que la hoja de cálculo no tome un nombre o un motivo por una fórmula
        v = "" if v is None else str(v)
        return "'" + v if v[:1] in ("=", "+", "-", "@") else v

    def fila(*c) -> None:
        w.writerow([segura(x) for x in c])

    def hm(t: str | None) -> str:
        return f"{t[8:10]}/{t[5:7]}/{t[:4]} {t[11:16]}" if t else ""

    rs = [registro(conn, p, desde, hasta, ahora) for p in personas]
    fila("Persona", "Día", "Entrada", "Salida", "Pausas (min)", "Horas sin pausas", "Observaciones")
    for r in rs:
        for j in r["jornadas"]:
            hecho = "" if j["minutos"] is None else f"{j['minutos'] // 60}:{j['minutos'] % 60:02d}"
            fila(r["persona"], f"{_dia(j['fecha']):%d/%m/%Y}", hm(j["entrada"]), hm(j["salida"]), j["pausa_min"], hecho,
                 ". ".join(x for x in (j["falta"], "En marcha" if j["abierta"] else None,
                                       HORA_REPETIDA if j["hora_repetida"] else None,
                                       SIN_VUELTA if j["sin_vuelta"] else None) if x))
    if any(r["correcciones"] for r in rs):
        fila()
        fila("Correcciones", "Qué", "Antes", "Después", "Motivo", "Quién y cuándo", "Qué dice la persona")
        for r in rs:
            for c in r["correcciones"]:
                fila(r["persona"], TIPOS[c["tipo"]], hm(c["antes"]), "Sin efecto" if c["quita"] else hm(c["momento"]),
                     c["motivo"], f"{c['quien']}, {hm(c['apuntado_en'])}",
                     "Sin contestar" if c["conforme"] is None else "De acuerdo" if c["conforme"]
                     else f"No está de acuerdo: {c['respuesta']}")
    return ("﻿" + salida.getvalue()).encode("utf-8")


# ---------- previsto frente a hecho ----------

def previsto_y_hecho(conn: sqlite3.Connection, semana: str, ahora: str) -> dict:
    """Por persona: lo publicado frente a lo fichado, día a día. No calcula nóminas ni horas extra."""
    ini = lunes(semana)
    pub = _publicado(conn, ini)
    dias = [(ini + timedelta(days=i)).isoformat() for i in range(7)]
    plan: dict[tuple[int, str], list[dict]] = {}
    # Con el lunes que viene: quien ese día entra a las 00:00 ficha el domingo.
    sig = _publicado(conn, ini + timedelta(days=7))
    for t in (pub["turnos"] if pub else []) + (sig["turnos"] if sig else []):
        plan.setdefault((t["persona_id"], t["fecha"]), []).append(t)

    def dia_de(j: dict, persona_id: int) -> str:
        if j["entrada"]:
            manana = f"{_dia(j['fecha']) + timedelta(days=1)}"
            for t in plan.get((persona_id, manana), []):
                if j["entrada"] < _tramo(t)[0].isoformat() <= _mas(j["entrada"], minutes=PRONTO_MIN):
                    return manana
        return j["fecha"]

    salida = []
    for p in equipo(conn, todos=True):
        js_todas = [(dia_de(j, p["id"]), j) for j in registro(
            conn, p["id"], (ini - timedelta(days=1)).isoformat(), dias[6], ahora)["jornadas"]]
        suyas = [j for d, j in js_todas if d in dias]
        filas, prev_ya = [], 0
        for d in dias:
            ts, js = plan.get((p["id"], d), []), [j for x, j in js_todas if x == d]
            prev = sum(_dura(a, b) for a, b in map(_tramo, ts))
            hecho = sum(j["minutos"] or 0 for j in js)
            # Solo los tramos que ya han acabado: contar el de esta noche diría que faltan horas.
            prev_ya += sum(_dura(a, b) for a, b in map(_tramo, ts) if b.isoformat() <= ahora)
            tarde = None
            if ts and js and js[0]["entrada"]:
                tarde = int((datetime.fromisoformat(js[0]["entrada"]) - _tramo(ts[0])[0]).total_seconds()) // 60
            pasado = bool(ts) and max(_tramo(t)[1] for t in ts).isoformat() < ahora
            filas.append({"fecha": d, "previsto_min": prev, "hecho_min": hecho,
                          "tarde_min": tarde if tarde is not None and tarde > RETRASO_MIN else None,
                          "falta": next((j["falta"] for j in js if j["falta"]), None),
                          "no_ficho": pasado and not js, "sin_turno": bool(js) and not ts and pub is not None,
                          "sin_vuelta": any(j["sin_vuelta"] for j in js), "abierta": any(j["abierta"] for j in js)})
        if (not p["activa"] or p["semana_min"] is None) and not any(f["previsto_min"] or f["hecho_min"] for f in filas):
            continue
        salida.append({"id": p["id"], "nombre": p["nombre"], "puesto": p["puesto"], "semana_min": p["semana_min"],
                       "dias": filas, "previsto_min": sum(f["previsto_min"] for f in filas),
                       "previsto_ya_min": prev_ya, "hecho_min": sum(j["minutos"] or 0 for j in suyas),
                       "pausa_min": sum(j["pausa_min"] for j in suyas),
                       "sin_cerrar": sum(1 for j in suyas if j["falta"])})
    return {"semana": ini.isoformat(), "dias": dias, "publicado": pub is not None, "personas": salida}


# ---------- «Hoy» ----------

def hoy(conn: sqlite3.Connection, ahora: str, persona_id: int, con_fichajes: bool) -> dict:
    """Quién entra hoy. Quién está dentro y quién falta, solo para dueño y encargado."""
    dia, ayer = ahora[:10], f"{_dia(ahora[:10]) - timedelta(days=1)}"
    pub = _publicado(conn, lunes(dia))
    pub_ayer = pub if lunes(ayer) == lunes(dia) else _publicado(conn, lunes(ayer))
    # Pasada la medianoche, el turno que empezó ayer sigue siendo el de ahora.
    turnos = [(t, True) for t in (pub_ayer["turnos"] if pub_ayer else []) if t["fecha"] == ayer]
    turnos += [(t, False) for t in (pub["turnos"] if pub else []) if t["fecha"] == dia]
    r: dict = {"publicado": pub is not None, "turnos": [], "yo": situacion(conn, persona_id, ahora)}
    acaba: dict[int, datetime] = {}  # cuándo acabó el tramo de antes de cada persona
    for t, de_ayer in sorted(turnos, key=lambda x: (not x[1], x[0]["inicio"], x[0]["persona"])):
        x = {k: t[k] for k in ("persona_id", "persona", "inicio", "fin", "puesto")} | {"ayer": de_ayer}
        a, b = _tramo(t)
        sigue = b.isoformat() > ahora
        if con_fichajes:
            s = situacion(conn, t["persona_id"], ahora)
            # En un turno partido, cada tramo mira sus fichajes: estar dentro al mediodía no es estar en el de la noche.
            # Quien llega muy pronto también ha fichado su tramo: vale desde que acabó el de antes.
            desde = max(acaba.get(t["persona_id"], a - timedelta(hours=8)), a - timedelta(hours=8)).isoformat()
            hasta, acaba[t["persona_id"]] = b.isoformat(), b
            ficho = any(f["tipo"] == "entrada" for f in _validos(conn, t["persona_id"], desde, min(hasta, ahora)))
            limite = (a + timedelta(minutes=RETRASO_MIN)).isoformat()
            x["estado"] = (s["estado"] if s["entro"] and desde <= s["entro"] < hasta else "hecho" if ficho
                           else "no_ficho" if ahora > hasta else "falta" if ahora > limite else "luego")
            sigue = x["estado"] in ("dentro", "pausa") or (sigue and x["estado"] != "hecho")
        if sigue or not de_ayer:
            r["turnos"].append(x)
    r["mias"] = conn.execute("SELECT COUNT(*) FROM fichaje f LEFT JOIN fichaje_visto v ON v.fichaje_id = f.id WHERE"
                             " f.persona_id = ? AND f.motivo IS NOT NULL AND f.apuntado_por <> f.persona_id AND"
                             " v.fichaje_id IS NULL", (persona_id,)).fetchone()[0]
    if con_fichajes:
        r["peticiones"] = len(peticiones(conn, abiertas=True))
        semana = (_dia(dia) - timedelta(days=7)).isoformat()
        r["sin_cerrar"] = [{"persona_id": p["id"], "persona": p["nombre"], "fecha": j["fecha"], "falta": j["falta"]}
                           for p in equipo(conn) for j in registro(conn, p["id"], semana, ayer, ahora)["jornadas"]
                           if j["falta"]]
        sig = (lunes(dia) + timedelta(days=7)).isoformat()
        r["sin_publicar"] = sig if _dia(dia).weekday() >= 3 and _publicado(conn, _dia(sig)) is None else None
    return r
