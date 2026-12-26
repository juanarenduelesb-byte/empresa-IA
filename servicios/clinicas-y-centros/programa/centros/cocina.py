"""Registros de cocina del día (Hostelería, HO12 a HO17): temperaturas, enfriado, recalentado, limpieza y testigos.

Normas leídas el 13/12/2026 y copiadas en `servicios/hosteleria/normativa.md`:
- Reglamento (CE) 852/2004, art. 5.2 (límites, vigilancia, medidas y registros) y 5.4 (enseñarlos a la autoridad).
- RD 1021/2022, art. 4.1 (temperaturas de refrigeración) y 20 (persona responsable).
- RD 1086/2020, art. 30.2, 30.3, 30.6, 30.7 y 30.8 a 30.10.

El programa lleva los registros; el plan es del local y lo firma su responsable. Nunca dice que el local «cumple».
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import date, datetime, timedelta

from .db import transaccion
from .errores import Conflicto, DatoNoValido, NoEncontrado

# Límites con su artículo, en décimas de grado. El local puede ponerse uno más estricto, nunca uno más flojo.
REGLAS: dict[str, dict] = {
    "pescado": {"texto": "Pescado fresco", "min_d": 0, "max_d": 40, "norma": "RD 1021/2022, art. 4.1"},
    "picada": {"texto": "Carne picada", "max_d": 20, "norma": "RD 1021/2022, art. 4.1"},
    "preparados": {"texto": "Preparados de carne", "max_d": 40, "norma": "RD 1021/2022, art. 4.1"},
    "congelado": {"texto": "Congelados", "max_d": -180, "norma": "RD 1021/2022, art. 4.1"},
    "frio_largo": {"texto": "Comida preparada, más de 24 horas", "max_d": 40, "norma": "RD 1086/2020, art. 30.3"},
    "frio_corto": {"texto": "Comida preparada, menos de 24 horas", "max_d": 80, "norma": "RD 1086/2020, art. 30.3"},
    "caliente": {"texto": "Comida caliente lista para servir", "min_d": 630, "norma": "RD 1086/2020, art. 30.2"},
    "propia": {"texto": "Otro, con el límite del plan del local", "norma": None},
}
MEDIDAS = ["Cerrar bien la puerta y repetir en 30 minutos", "Pasar el género a otra cámara",
           "Subir la temperatura y repetir", "Tirar el género", "Avisar al técnico"]
ENFRIAR_MIN, RECALENTAR_MIN = 120, 60
DIAS_TESTIGO = 7
DIAS_SIN_MEDIDA = 7  # hasta cuándo se recuerda una lectura fuera de límite sin decir qué se hizo


def _momento(ahora: str) -> datetime:
    return datetime.fromisoformat(ahora)


def _pasado(desde: str, hasta: str) -> timedelta:
    """Tiempo de verdad entre dos horas del local. La noche en que se atrasa el reloj, de 2:00 a 2:59 pasa dos veces y
    lo apuntado no dice en cuál fue: se cuenta lo más largo, porque de esto depende si la comida se puede servir."""
    a, b = _momento(desde).replace(fold=0), _momento(hasta).replace(fold=1)
    return timedelta(seconds=b.timestamp() - a.timestamp())


def _limite(min_d: int | None, max_d: int | None) -> str:
    def g(v: int) -> str:
        return (f"{v / 10:.1f}".rstrip("0").rstrip(".") or "0").replace(".", ",").replace("-", "−")

    if min_d is not None and max_d is not None:
        return f"Entre {g(min_d)} y {g(max_d)} °C"
    return f"{g(max_d)} °C o menos" if max_d is not None else f"{g(min_d)} °C o más"


# ---------- plan ----------

def _revisa_punto(d: dict) -> tuple:
    nombre = " ".join(d["nombre"].split())
    if not 2 <= len(nombre) <= 60:
        raise DatoNoValido("Ponle un nombre al punto de control (hasta 60 letras).")
    r = REGLAS.get(d["regla"])
    if r is None:
        raise DatoNoValido("Elige qué se guarda ahí.")
    min_d, max_d = d.get("min_d"), d.get("max_d")
    if d["regla"] != "propia":
        min_d = r.get("min_d") if min_d is None else min_d
        max_d = r.get("max_d") if max_d is None else max_d
        flojo = ((r.get("max_d") is not None and (max_d is None or max_d > r["max_d"]))
                 or (r.get("min_d") is not None and (min_d is None or min_d < r["min_d"])))
        if flojo:
            raise DatoNoValido(f"{r['texto']}: el límite legal es «{_limite(r.get('min_d'), r.get('max_d'))}»"
                               f" ({r['norma']}). El tuyo puede ser más estricto, no más flojo.")
    if min_d is None and max_d is None:
        raise DatoNoValido("Pon al menos un límite de temperatura.")
    if min_d is not None and max_d is not None and min_d >= max_d:
        raise DatoNoValido("La temperatura mínima tiene que ser menor que la máxima.")
    horas = [d["hora_1"], d.get("hora_2")]
    if any(x is not None and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", x) for x in horas):
        raise DatoNoValido("La hora se escribe así: 10:00.")
    if horas[1] is not None and horas[1] <= horas[0]:
        raise DatoNoValido("La segunda lectura va después de la primera.")
    return nombre, d["regla"], min_d, max_d, horas[0], horas[1]


def guardar_punto(conn: sqlite3.Connection, datos: dict, punto_id: int | None = None) -> int:
    v = _revisa_punto(datos)
    with transaccion(conn):
        if any(f["nombre"].casefold() == v[0].casefold() and f["id"] != punto_id
               for f in conn.execute("SELECT id, nombre FROM cocina_punto")):
            raise Conflicto(f"Ya hay un punto que se llama «{v[0]}».")
        if punto_id is None:
            return conn.execute("INSERT INTO cocina_punto (nombre, regla, min_d, max_d, hora_1, hora_2)"
                                " VALUES (?, ?, ?, ?, ?, ?)", v).lastrowid
        _punto(conn, punto_id)
        conn.execute("UPDATE cocina_punto SET nombre = ?, regla = ?, min_d = ?, max_d = ?, hora_1 = ?, hora_2 = ?,"
                     " activo = ? WHERE id = ?", (*v, int(datos.get("activo", True)), punto_id))
    return punto_id


def _punto(conn: sqlite3.Connection, punto_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM cocina_punto WHERE id = ?", (punto_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Ese punto de control no existe.")
    return f


def guardar_zona(conn: sqlite3.Connection, datos: dict, zona_id: int | None = None) -> int:
    nombre, como = " ".join(datos["nombre"].split()), " ".join(datos["como"].split())
    if not 2 <= len(nombre) <= 60 or not 3 <= len(como) <= 300:
        raise DatoNoValido("Di qué se limpia y cómo.")
    if datos["cada_dias"] not in (1, 7, 30):
        raise DatoNoValido("Se limpia cada día, cada semana o cada mes.")
    with transaccion(conn):
        if any(f["nombre"].casefold() == nombre.casefold() and f["id"] != zona_id
               for f in conn.execute("SELECT id, nombre FROM limpieza_zona")):
            raise Conflicto(f"Ya hay una zona que se llama «{nombre}».")
        if zona_id is None:
            return conn.execute("INSERT INTO limpieza_zona (nombre, como, cada_dias) VALUES (?, ?, ?)",
                                (nombre, como, datos["cada_dias"])).lastrowid
        n = conn.execute("UPDATE limpieza_zona SET nombre = ?, como = ?, cada_dias = ?, activo = ? WHERE id = ?",
                         (nombre, como, datos["cada_dias"], int(datos.get("activo", True)), zona_id)).rowcount
        if not n:
            raise NoEncontrado("Esa zona no existe.")
    return zona_id


def _contenido_plan(conn: sqlite3.Connection) -> dict:
    return {"puntos": [{"nombre": p["nombre"], "que": REGLAS[p["regla"]]["texto"], "norma": REGLAS[p["regla"]]["norma"],
                        "limite": _limite(p["min_d"], p["max_d"]),
                        "horas": [h for h in (p["hora_1"], p["hora_2"]) if h]}
                       for p in conn.execute("SELECT * FROM cocina_punto WHERE activo = 1 ORDER BY hora_1, id")],
            "zonas": [{"nombre": z["nombre"], "como": z["como"], "cada_dias": z["cada_dias"]} for z in conn.execute(
                "SELECT * FROM limpieza_zona WHERE activo = 1 ORDER BY cada_dias, id")]}


def firmar_plan(conn: sqlite3.Connection, persona_id: int, ahora: str, responsable: str) -> int:
    responsable = " ".join(responsable.split())
    if not 3 <= len(responsable) <= 80:
        raise DatoNoValido("Escribe el nombre de la persona responsable del plan.")
    contenido = _contenido_plan(conn)
    if not contenido["puntos"]:
        raise DatoNoValido("Antes de firmar, pon los puntos de control del local.")
    texto = json.dumps(contenido, ensure_ascii=False, sort_keys=True)
    with transaccion(conn):
        n = conn.execute("SELECT IFNULL(MAX(numero), 0) + 1 FROM cocina_plan").fetchone()[0]
        huella = hashlib.sha256(f"{n}|{ahora}|{responsable}|{texto}".encode()).hexdigest()
        conn.execute("INSERT INTO cocina_plan (numero, responsable, persona_id, momento, contenido, huella)"
                     " VALUES (?, ?, ?, ?, ?, ?)", (n, responsable, persona_id, ahora, texto, huella))
    return n


def plan(conn: sqlite3.Connection) -> dict:
    f = conn.execute("SELECT c.*, p.nombre AS persona FROM cocina_plan c JOIN persona p ON p.id = c.persona_id"
                     " ORDER BY numero DESC LIMIT 1").fetchone()
    ahora_mismo = json.dumps(_contenido_plan(conn), ensure_ascii=False, sort_keys=True)
    return {"puntos": [{**dict(p), "limite": _limite(p["min_d"], p["max_d"]), "que": REGLAS[p["regla"]]["texto"],
                        "norma": REGLAS[p["regla"]]["norma"]}
                       for p in conn.execute("SELECT * FROM cocina_punto ORDER BY activo DESC, hora_1, id")],
            "zonas": [dict(z) for z in conn.execute("SELECT * FROM limpieza_zona ORDER BY activo DESC, cada_dias, id")],
            "reglas": [{"clave": k, "texto": r["texto"], "norma": r["norma"], "min_d": r.get("min_d"),
                        "max_d": r.get("max_d"),
                        "limite": _limite(r.get("min_d"), r.get("max_d")) if k != "propia" else None}
                       for k, r in REGLAS.items()],
            "firma": {"numero": f["numero"], "responsable": f["responsable"], "momento": f["momento"],
                      "persona": f["persona"], "al_dia": f["contenido"] == ahora_mismo} if f else None}


# ---------- lecturas ----------

def apuntar(conn: sqlite3.Connection, persona_id: int, ahora: str, punto_id: int, turno: int, valor_d: int,
            nota: str | None = None) -> dict:
    """Una lectura de hoy. Si ya había otra de ese turno, la nueva la corrige y tiene que decir por qué."""
    p = _punto(conn, punto_id)
    if not p["activo"]:
        raise DatoNoValido("Ese punto ya no está en el plan.")
    if turno not in (1, 2) or (turno == 2 and p["hora_2"] is None):
        raise DatoNoValido("Ese punto no tiene esa lectura.")
    if not -1000 <= valor_d <= 3000:
        raise DatoNoValido("Esa temperatura no puede ser: revisa el número.")
    nota = " ".join((nota or "").split()) or None
    if nota and len(nota) > 200:
        raise DatoNoValido("La nota, hasta 200 letras.")
    dia = ahora[:10]
    with transaccion(conn):
        antes = conn.execute("SELECT fuera FROM cocina_lectura WHERE fecha = ? AND punto_id = ? AND turno = ?"
                             " ORDER BY id DESC LIMIT 1", (dia, punto_id, turno)).fetchone()
        if antes is not None and not antes["fuera"] and nota is None:
            raise DatoNoValido("Ya hay una lectura. Lo apuntado no se borra: escribe por qué la repites.")
        fuera = (p["max_d"] is not None and valor_d > p["max_d"]) or (p["min_d"] is not None and valor_d < p["min_d"])
        n = conn.execute("INSERT INTO cocina_lectura (punto_id, fecha, turno, valor_d, min_d, max_d, fuera, nota,"
                         " persona_id, momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         (punto_id, dia, turno, valor_d, p["min_d"], p["max_d"], int(fuera), nota, persona_id,
                          ahora)).lastrowid
    return {"id": n, "fuera": bool(fuera)}


def medida(conn: sqlite3.Connection, persona_id: int, ahora: str, lectura_id: int, texto: str) -> None:
    texto = " ".join(texto.split())
    if not 3 <= len(texto) <= 300:
        raise DatoNoValido("Di qué has hecho.")
    f = conn.execute("SELECT fuera FROM cocina_lectura WHERE id = ?", (lectura_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Esa lectura no existe.")
    if not f["fuera"]:
        raise DatoNoValido("Esa lectura está dentro del límite: no necesita medida.")
    if conn.execute("SELECT 1 FROM cocina_medida WHERE lectura_id = ?", (lectura_id,)).fetchone():
        raise Conflicto("Esa lectura ya tiene su medida apuntada.")
    conn.execute("INSERT INTO cocina_medida (lectura_id, texto, persona_id, momento) VALUES (?, ?, ?, ?)",
                 (lectura_id, texto, persona_id, ahora))


_SQL_LECTURAS = ("SELECT l.*, p.nombre AS persona, c.nombre AS punto, m.texto AS medida, m.momento AS medida_en,"
                 " mp.nombre AS medida_por FROM cocina_lectura l JOIN persona p ON p.id = l.persona_id"
                 " JOIN cocina_punto c ON c.id = l.punto_id LEFT JOIN cocina_medida m ON m.lectura_id = l.id"
                 " LEFT JOIN persona mp ON mp.id = m.persona_id")


def rondas(conn: sqlite3.Connection, ahora: str) -> list[dict]:
    """Los puntos de hoy, uno por lectura, con lo apuntado y lo que falta."""
    dia, hora = ahora[:10], ahora[11:16]
    hechas: dict[tuple[int, int], list[dict]] = {}
    for f in conn.execute(f"{_SQL_LECTURAS} WHERE l.fecha = ? ORDER BY l.id", (dia,)):
        hechas.setdefault((f["punto_id"], f["turno"]), []).append(dict(f))
    salida = []
    for p in conn.execute("SELECT * FROM cocina_punto WHERE activo = 1 ORDER BY id"):
        for turno, tope in ((1, p["hora_1"]), (2, p["hora_2"])):
            if tope is None:
                continue
            ls = hechas.get((p["id"], turno), [])
            u = ls[-1] if ls else None
            sin_medida = next((x for x in ls if x["fuera"] and not x["medida"]), None)
            if u is None:
                estado = "tarde" if hora > tope else "pendiente"
            else:
                estado = "falta_medida" if sin_medida else "fuera" if u["fuera"] else "bien"
            salida.append({"punto_id": p["id"], "turno": turno, "nombre": p["nombre"], "tope": tope,
                           "limite": _limite(p["min_d"], p["max_d"]), "min_d": p["min_d"], "max_d": p["max_d"],
                           "que": REGLAS[p["regla"]]["texto"], "norma": REGLAS[p["regla"]]["norma"], "estado": estado,
                           "sin_medida_id": sin_medida["id"] if sin_medida else None,
                           "lecturas": [{k: x[k] for k in ("id", "valor_d", "fuera", "nota", "persona", "momento",
                                                           "medida", "medida_por")} for x in ls]})
    salida.sort(key=lambda r: (r["tope"], r["punto_id"]))
    return salida


def sin_medida_antes(conn: sqlite3.Connection, ahora: str) -> list[dict]:
    """Lecturas fuera de límite de otros días que nadie ha dicho cómo se arreglaron. Al cambiar de día dejaban de verse,
    y en la carpeta de la inspección salen como «Falta la medida»."""
    desde = (date.fromisoformat(ahora[:10]) - timedelta(days=DIAS_SIN_MEDIDA)).isoformat()
    return [{k: f[k] for k in ("id", "punto", "valor_d", "momento", "persona")}
            | {"limite": _limite(f["min_d"], f["max_d"])}
            for f in conn.execute(f"{_SQL_LECTURAS} WHERE l.fuera = 1 AND m.lectura_id IS NULL AND l.fecha >= ? AND"
                                  " l.fecha < ? ORDER BY l.id DESC", (desde, ahora[:10]))]


# ---------- enfriar y recalentar ----------

def empezar(conn: sqlite3.Connection, persona_id: int, ahora: str, tipo: str, nombre: str,
            valor_d: int | None = None) -> int:
    nombre = " ".join(nombre.split())
    if tipo not in ("enfriar", "recalentar"):
        raise DatoNoValido("Elige enfriar o recalentar.")
    if not 2 <= len(nombre) <= 80:
        raise DatoNoValido("Di qué es.")
    if tipo == "enfriar" and (valor_d is None or valor_d < 600):
        raise DatoNoValido("La cuenta empieza cuando está a 60 °C o más: apunta la temperatura de ahora"
                           " (RD 1086/2020, art. 30.6).")
    with transaccion(conn):
        n = conn.execute("INSERT INTO cocina_proceso (tipo, nombre, inicio, persona_id) VALUES (?, ?, ?, ?)",
                         (tipo, nombre, ahora, persona_id)).lastrowid
        if valor_d is not None:
            conn.execute("INSERT INTO cocina_proceso_lectura (proceso_id, valor_d, persona_id, momento)"
                         " VALUES (?, ?, ?, ?)", (n, valor_d, persona_id, ahora))
    return n


def _proceso_abierto(conn: sqlite3.Connection, proceso_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT c.*, f.resultado FROM cocina_proceso c LEFT JOIN cocina_proceso_fin f"
                     " ON f.proceso_id = c.id WHERE c.id = ?", (proceso_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Eso no está apuntado.")
    if f["resultado"]:
        raise Conflicto("Ya está terminado.")
    return f


def leer_proceso(conn: sqlite3.Connection, persona_id: int, ahora: str, proceso_id: int, valor_d: int,
                 quince: bool = False) -> dict:
    """Una temperatura de un enfriado o un recalentado. Si llega a tiempo, se cierra solo; si no, hay que tirarlo."""
    f = _proceso_abierto(conn, proceso_id)
    if not -1000 <= valor_d <= 3000:
        raise DatoNoValido("Esa temperatura no puede ser: revisa el número.")
    pasado = _pasado(f["inicio"], ahora)
    if f["tipo"] == "enfriar":  # «de 60 °C a 10 °C en menos de dos horas»
        llega, a_tiempo = valor_d <= 100, pasado < timedelta(minutes=ENFRIAR_MIN)
    else:  # «74 °C durante al menos quince segundos … en el término de una hora»
        llega, a_tiempo = valor_d >= 740 and quince, pasado <= timedelta(minutes=RECALENTAR_MIN)
    with transaccion(conn):
        conn.execute("INSERT INTO cocina_proceso_lectura (proceso_id, valor_d, quince, persona_id, momento)"
                     " VALUES (?, ?, ?, ?, ?)", (proceso_id, valor_d, int(quince), persona_id, ahora))
        if llega and a_tiempo:
            conn.execute("INSERT INTO cocina_proceso_fin (proceso_id, resultado, persona_id, momento)"
                         " VALUES (?, 'bien', ?, ?)", (proceso_id, persona_id, ahora))
    return {"terminado": llega and a_tiempo, "a_tiempo": a_tiempo}


def descartar(conn: sqlite3.Connection, persona_id: int, ahora: str, proceso_id: int, nota: str) -> None:
    _proceso_abierto(conn, proceso_id)
    nota = " ".join(nota.split())
    if not 3 <= len(nota) <= 300:
        raise DatoNoValido("Di por qué se tira.")
    conn.execute("INSERT INTO cocina_proceso_fin (proceso_id, resultado, nota, persona_id, momento)"
                 " VALUES (?, 'descartado', ?, ?, ?)", (proceso_id, nota, persona_id, ahora))


def _procesos(conn: sqlite3.Connection, donde: str, args: tuple, ahora: str) -> list[dict]:
    salida = []
    for f in conn.execute("SELECT c.*, p.nombre AS persona, f.resultado, f.nota, f.momento AS fin, fp.nombre AS fin_por"  # noqa: S608
                          " FROM cocina_proceso c JOIN persona p ON p.id = c.persona_id LEFT JOIN cocina_proceso_fin f"
                          " ON f.proceso_id = c.id LEFT JOIN persona fp ON fp.id = f.persona_id"
                          f" WHERE {donde} ORDER BY c.inicio DESC, c.id DESC", args):
        minutos = ENFRIAR_MIN if f["tipo"] == "enfriar" else RECALENTAR_MIN
        limite = datetime.fromtimestamp(_momento(f["inicio"]).timestamp() + minutos * 60)
        ls = [dict(x) for x in conn.execute(
            "SELECT l.valor_d, l.quince, l.momento, p.nombre AS persona FROM cocina_proceso_lectura l JOIN persona p"
            " ON p.id = l.persona_id WHERE proceso_id = ? ORDER BY l.id", (f["id"],))]
        quedan = int((timedelta(minutes=minutos) - _pasado(f["inicio"], ahora)).total_seconds() // 60)
        salida.append({**dict(f), "tope": limite.isoformat(timespec="seconds"), "quedan_min": quedan, "lecturas": ls,
                       "fuera_de_tiempo": f["resultado"] is None and quedan <= 0})
    return salida


# ---------- limpieza y comidas testigo ----------

def limpieza(conn: sqlite3.Connection, ahora: str) -> list[dict]:
    hoy = date.fromisoformat(ahora[:10])
    salida = []
    for z in conn.execute("SELECT * FROM limpieza_zona WHERE activo = 1 ORDER BY cada_dias, id"):
        u = conn.execute("SELECT h.fecha, h.momento, h.nota, p.nombre AS persona FROM limpieza_zona_hecha h"
                         " JOIN persona p ON p.id = h.persona_id WHERE zona_id = ? ORDER BY fecha DESC LIMIT 1",
                         (z["id"],)).fetchone()
        toca = date.fromisoformat(u["fecha"]) + timedelta(days=z["cada_dias"]) if u else hoy
        salida.append({**dict(z), "ultima": dict(u) if u else None, "toca": toca.isoformat(),
                       "hecha_hoy": bool(u and u["fecha"] == hoy.isoformat()), "pendiente": toca <= hoy,
                       "atrasada": toca < hoy})
    return salida


def limpiar(conn: sqlite3.Connection, persona_id: int, ahora: str, zona_id: int, nota: str | None = None) -> None:
    z = conn.execute("SELECT activo FROM limpieza_zona WHERE id = ?", (zona_id,)).fetchone()
    if z is None or not z["activo"]:
        raise NoEncontrado("Esa zona no está en el plan.")
    nota = " ".join((nota or "").split())[:200] or None
    try:
        conn.execute("INSERT INTO limpieza_zona_hecha (zona_id, fecha, nota, persona_id, momento)"
                     " VALUES (?, ?, ?, ?, ?)", (zona_id, ahora[:10], nota, persona_id, ahora))
    except sqlite3.IntegrityError as e:
        raise Conflicto("Hoy ya está apuntada.") from e


def guardar_testigo(conn: sqlite3.Connection, persona_id: int, ahora: str, plato: str, motivo: str, gramos: int,
                    donde: str, reserva_id: int | None = None) -> int:
    plato, motivo = " ".join(plato.split()), " ".join(motivo.split())
    if not 2 <= len(plato) <= 80 or not 3 <= len(motivo) <= 120:
        raise DatoNoValido("Di qué plato es y para qué servicio o encargo.")
    if not 100 <= gramos <= 5000:
        raise DatoNoValido("La ración testigo es de 100 g como mínimo (RD 1086/2020, art. 30.8 a 30.10).")
    if donde not in ("nevera", "congelador"):
        raise DatoNoValido("Di si va a la nevera o al congelador.")
    if reserva_id is not None and not conn.execute("SELECT 1 FROM sala_reserva WHERE id = ?", (reserva_id,)).fetchone():
        raise NoEncontrado("Ese encargo no existe.")
    hasta = (date.fromisoformat(ahora[:10]) + timedelta(days=DIAS_TESTIGO)).isoformat()
    return conn.execute("INSERT INTO comida_testigo (plato, motivo, fecha, gramos, donde, guardar_hasta, persona_id,"
                        " momento, reserva_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (plato, motivo, ahora[:10], gramos, donde, hasta, persona_id, ahora, reserva_id)).lastrowid


def tirar_testigo(conn: sqlite3.Connection, persona_id: int, ahora: str, testigo_id: int) -> None:
    f = conn.execute("SELECT guardar_hasta FROM comida_testigo WHERE id = ?", (testigo_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Esa comida testigo no existe.")
    if ahora[:10] < f["guardar_hasta"]:
        d = date.fromisoformat(f["guardar_hasta"])
        raise DatoNoValido(f"Hay que guardarla siete días, hasta el {d:%d/%m/%Y} (RD 1086/2020, art. 30).")
    try:
        conn.execute("INSERT INTO comida_testigo_tirada (testigo_id, persona_id, momento) VALUES (?, ?, ?)",
                     (testigo_id, persona_id, ahora))
    except sqlite3.IntegrityError as e:
        raise Conflicto("Ya estaba apuntada como tirada.") from e


def testigos(conn: sqlite3.Connection, ahora: str, donde: str = "r.testigo_id IS NULL",
             args: tuple = ()) -> list[dict]:
    return [{**dict(f), "se_puede_tirar": f["tirada_en"] is None and ahora[:10] >= f["guardar_hasta"]}
            for f in conn.execute("SELECT t.*, p.nombre AS persona, r.momento AS tirada_en, rp.nombre AS tirada_por"  # noqa: S608
                                  " FROM comida_testigo t JOIN persona p ON p.id = t.persona_id"
                                  " LEFT JOIN comida_testigo_tirada r ON r.testigo_id = t.id LEFT JOIN persona rp"
                                  f" ON rp.id = r.persona_id WHERE {donde} ORDER BY t.guardar_hasta, t.id", args)]


# ---------- el día y la carpeta ----------

def dia(conn: sqlite3.Connection, ahora: str) -> dict:
    return {"dia": ahora[:10], "ahora": ahora, "rondas": rondas(conn, ahora),
            "sin_medida_antes": sin_medida_antes(conn, ahora),
            "procesos": _procesos(conn, "f.resultado IS NULL OR substr(c.inicio, 1, 10) = ?", (ahora[:10],), ahora),
            "limpieza": limpieza(conn, ahora), "testigos": testigos(conn, ahora), "medidas": MEDIDAS,
            "firma": plan(conn)["firma"]}


def carpeta(conn: sqlite3.Connection, desde: str, hasta: str, ahora: str) -> dict:
    """Lo apuntado entre dos días, para enseñarlo en una inspección, con lo que falta a la vista."""
    try:
        d1, d2 = date.fromisoformat(desde), date.fromisoformat(hasta)
    except ValueError as e:
        raise DatoNoValido("Revisa las fechas.") from e
    if d1 > d2 or (d2 - d1).days > 366:
        raise DatoNoValido("Elige un periodo de un año como mucho, con la primera fecha antes que la última.")
    entre = (desde, hasta)
    from . import almacen, carta

    v = carta.version(conn)
    recibido = list(reversed(almacen.recepciones(conn, desde, hasta, maximo=5000)))
    r = {
        "desde": desde, "hasta": hasta, "hecha_en": ahora,
        "centro": conn.execute("SELECT nombre FROM centro").fetchone()["nombre"],
        "firma": plan(conn)["firma"],
        "lecturas": [{k: f[k] for k in ("fecha", "turno", "punto", "valor_d", "fuera", "nota", "persona", "momento",
                                        "medida", "medida_por", "medida_en")}
                     | {"limite": _limite(f["min_d"], f["max_d"])}
                     for f in conn.execute(f"{_SQL_LECTURAS} WHERE l.fecha BETWEEN ? AND ? ORDER BY l.fecha, l.id",
                                           entre)],
        "procesos": list(reversed(_procesos(conn, "substr(c.inicio, 1, 10) BETWEEN ? AND ?", entre, ahora))),
        "limpieza": [dict(f) for f in conn.execute(
            "SELECT h.fecha, z.nombre AS zona, z.como, h.nota, p.nombre AS persona, h.momento FROM limpieza_zona_hecha"
            " h JOIN limpieza_zona z ON z.id = h.zona_id JOIN persona p ON p.id = h.persona_id"
            " WHERE h.fecha BETWEEN ? AND ? ORDER BY h.fecha, h.id", entre)],
        "testigos": testigos(conn, ahora, "t.fecha BETWEEN ? AND ?", entre),
        "recepcion": [{k: x[k] for k in ("nombre", "unidad", "cantidad_d", "temp_d", "limite", "fuera", "lote",
                                         "fecha_limite", "fecha_tipo", "sustituto", "aceptado", "motivo")}
                      | {k: c[k] for k in ("momento", "proveedor", "albaran", "persona")} for c in recibido
                      for x in c["lineas"]],
        "recepcion_notas": [n | {"proveedor": c["proveedor"], "recibido": c["momento"]} for c in recibido
                            for n in c["notas"]],
        "carta": {k: v[k] for k in ("numero", "momento", "persona", "huella")} if v else None,
    }
    con_lecturas = {x["fecha"] for x in r["lecturas"]}
    # Los días sin nada apuntado se dicen: esconderlos sería peor que tenerlos. Puede que el local cerrara.
    fin = min(d2, date.fromisoformat(ahora[:10]))
    r["dias_sin_lecturas"] = [x for x in ((d1 + timedelta(days=i)).isoformat() for i in range((fin - d1).days + 1))
                              if x not in con_lecturas]
    r["resumen"] = {"lecturas": len(r["lecturas"]), "fuera": sum(1 for x in r["lecturas"] if x["fuera"]),
                    "sin_medida": sum(1 for x in r["lecturas"] if x["fuera"] and not x["medida"]),
                    "limpiezas": len(r["limpieza"]), "procesos": len(r["procesos"]),
                    "descartados": sum(1 for x in r["procesos"] if x["resultado"] == "descartado"),
                    "recibido": len(r["recepcion"]), "devuelto": sum(1 for x in r["recepcion"] if not x["aceptado"]),
                    "recibido_fuera": sum(1 for x in r["recepcion"] if x["fuera"])}
    r["huella"] = hashlib.sha256(json.dumps(r, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    return r


def hoy(conn: sqlite3.Connection, ahora: str) -> dict:
    rs, zs = rondas(conn, ahora), limpieza(conn, ahora)
    return {"lecturas": len(rs), "hechas": sum(1 for r in rs if r["lecturas"]),
            "tarde": [r for r in rs if r["estado"] == "tarde"],
            "fuera": [r for r in rs if r["estado"] in ("fuera", "falta_medida")],
            "siguientes": [r for r in rs if r["estado"] == "pendiente"],
            "sin_medida_antes": sin_medida_antes(conn, ahora),
            "procesos": [p for p in _procesos(conn, "f.resultado IS NULL", (), ahora)],
            "limpieza_pendiente": [z for z in zs if z["pendiente"]], "limpieza_total": len(zs),
            "limpieza_hecha": sum(1 for z in zs if z["hecha_hoy"]),
            "testigos_tirar": [t for t in testigos(conn, ahora) if t["se_puede_tirar"]], "firma": plan(conn)["firma"]}
