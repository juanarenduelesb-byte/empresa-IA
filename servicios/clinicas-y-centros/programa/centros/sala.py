"""Reservas, plano de mesas y grupos (Hostelería, HO21 a HO23). Por teléfono y en el local: sin reservas por internet.

- Las alergias que avisa una mesa se cruzan con la carta vigente (`carta.consulta`): el programa dice lo que lleva cada
  plato, no que alguien «pueda» comerlo.
- Son datos de salud (RGPD, art. 9): se guarda el código, sin texto ni nombre de quién, y se borra con el nombre, el
  teléfono y la nota a los pocos días del servicio. La base legal y el plazo los tiene que confirmar el abogado.
- Más de 40 personas por encargo: hay que guardar comida testigo de cada plato (RD 1086/2020, art. 30.8.e).
- Ni cobra ni guarda tarjetas: la señal se cobra en el TPV y aquí solo se apunta.
"""

from __future__ import annotations

import re
import sqlite3
from datetime import date, timedelta
from itertools import combinations

from . import carta, visto
from .avisos import euros
from .db import transaccion
from .errores import Conflicto, DatoNoValido, NoEncontrado

HORA = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
VIVAS = ("reservada", "confirmada", "sentada")
TESTIGO_DESDE = 40  # «grupos o eventos de más de 40 personas»
JUNTAR_MAX = 6
# De qué estado a cuál se puede pasar. Volver atrás está permitido: en una sala con prisa se toca lo que no es.
PASOS = {
    "espera": ("reservada", "anulada"),
    "reservada": ("confirmada", "sentada", "no_vino", "anulada"),
    "confirmada": ("reservada", "sentada", "no_vino", "anulada"),
    "sentada": ("terminada", "confirmada"),
    "terminada": ("sentada",),
    "no_vino": ("sentada", "confirmada"),
    "anulada": ("reservada", "espera"),
}
NOMBRE_PASO = {"reservada": "Reservada", "confirmada": "Confirma que viene", "sentada": "Sentada",
               "terminada": "Se ha ido", "no_vino": "No vino", "anulada": "Anulada", "espera": "En lista de espera"}


def _texto(t: str | None, que: str, minimo: int, maximo: int) -> str:
    return carta._texto(t, que, minimo, maximo)


def _dia(t: str) -> date:
    try:
        return date.fromisoformat(t)
    except ValueError as e:
        raise DatoNoValido("Revisa la fecha.") from e


def _min(hora: str) -> int:
    return int(hora[:2]) * 60 + int(hora[3:])


def _fila(conn: sqlite3.Connection, tabla: str, id_: int, que: str) -> sqlite3.Row:
    f = conn.execute(f"SELECT * FROM {tabla} WHERE id = ?", (id_,)).fetchone()  # noqa: S608 (nombre de tabla fijo)
    if f is None:
        raise NoEncontrado(f"{que} no existe.")
    return f


def _libre(conn: sqlite3.Connection, tabla: str, nombre: str, propio: int | None) -> None:
    for f in conn.execute(f"SELECT id, nombre FROM {tabla}"):  # noqa: S608
        if f["nombre"].casefold() == nombre.casefold() and f["id"] != propio:
            raise Conflicto(f"Ya hay algo que se llama «{f['nombre']}».")


# ---------- el local: servicios, zonas, mesas y menús ----------

def local(conn: sqlite3.Connection, todo: bool = False) -> dict:
    donde = "" if todo else "WHERE activo = 1"
    juntas: dict[int, list[int]] = {}
    for j in conn.execute("SELECT * FROM sala_junta"):
        juntas.setdefault(j["mesa_a"], []).append(j["mesa_b"])
        juntas.setdefault(j["mesa_b"], []).append(j["mesa_a"])
    mesas = [{**dict(m), "juntas": sorted(juntas.get(m["id"], []))} for m in conn.execute(
        f"SELECT * FROM sala_mesa {donde} ORDER BY id")]  # noqa: S608
    return {"servicios": [dict(f) for f in conn.execute(f"SELECT * FROM sala_servicio {donde} ORDER BY desde")],  # noqa: S608
            "zonas": [dict(f) for f in conn.execute(f"SELECT * FROM sala_zona {donde} ORDER BY id")],  # noqa: S608
            "mesas": mesas,
            "borrar_dias": conn.execute("SELECT borrar_dias FROM sala_ajuste").fetchone()[0]}


def guardar_servicio(conn: sqlite3.Connection, datos: dict, servicio_id: int | None = None, ahora: str = "") -> int:
    nombre = _texto(datos["nombre"], "El nombre", 2, 30)
    desde, hasta = datos["desde"], datos["hasta"]
    if not HORA.fullmatch(desde) or not HORA.fullmatch(hasta) or hasta <= desde:
        raise DatoNoValido("Di desde qué hora y hasta qué hora entra gente en ese servicio.")
    if not 30 <= datos["estancia_min"] <= 360:
        raise DatoNoValido("Una mesa se queda entre media hora y seis horas.")
    dias = "".join(str(d) for d in sorted(set(datos["dias"])) if 0 <= d <= 6)
    if not dias:
        raise DatoNoValido("Di qué días se da ese servicio.")
    v = (nombre, desde, hasta, datos["estancia_min"], dias, int(datos.get("activo", True)))
    with transaccion(conn):
        _libre(conn, "sala_servicio", nombre, servicio_id)
        if servicio_id is None:
            return conn.execute("INSERT INTO sala_servicio (nombre, desde, hasta, estancia_min, dias, activo)"
                                " VALUES (?, ?, ?, ?, ?, ?)", v).lastrowid
        _fila(conn, "sala_servicio", servicio_id, "Ese servicio")
        # Un día que deja de darse no sale en la pantalla, y con él sus reservas: la gente llegaría igual.
        for f in conn.execute("SELECT fecha, COUNT(*) AS n FROM sala_reserva WHERE servicio_id = ? AND fecha >= ? AND"
                              " estado IN ('espera', 'reservada', 'confirmada', 'sentada') GROUP BY fecha ORDER BY"
                              " fecha", (servicio_id, ahora[:10])):
            if not v[5] or str(_dia(f["fecha"]).weekday()) not in dias:
                raise Conflicto(f"El {_dia(f['fecha']):%d/%m} hay reservas en ese servicio ({f['n']}): cámbialas o"
                                " anúlalas antes.")
        conn.execute("UPDATE sala_servicio SET nombre = ?, desde = ?, hasta = ?, estancia_min = ?, dias = ?, activo = ?"
                     " WHERE id = ?", (*v, servicio_id))
    return servicio_id


def _con_reservas(conn: sqlite3.Connection, ahora: str, donde: str, id_: int) -> bool:
    return conn.execute("SELECT 1 FROM sala_reserva r LEFT JOIN sala_reserva_mesa m ON m.reserva_id = r.id LEFT JOIN"  # noqa: S608
                        " sala_mesa t ON t.id = m.mesa_id WHERE r.fecha >= ? AND r.estado IN ('reservada',"
                        f" 'confirmada', 'sentada') AND {donde} = ?", (ahora[:10], id_)).fetchone() is not None


def guardar_zona(conn: sqlite3.Connection, ahora: str, nombre: str, activo: bool = True,
                 zona_id: int | None = None) -> int:
    nombre = _texto(nombre, "El nombre", 2, 30)
    with transaccion(conn):
        _libre(conn, "sala_zona", nombre, zona_id)
        if zona_id is None:
            return conn.execute("INSERT INTO sala_zona (nombre) VALUES (?)", (nombre,)).lastrowid
        _fila(conn, "sala_zona", zona_id, "Esa zona")
        if not activo and _con_reservas(conn, ahora, "t.zona_id", zona_id):
            raise Conflicto("Tiene mesas con reservas por delante: cámbialas antes de sitio.")
        conn.execute("UPDATE sala_zona SET nombre = ?, activo = ? WHERE id = ?", (nombre, int(activo), zona_id))
        if not activo:
            conn.execute("UPDATE sala_mesa SET activo = 0 WHERE zona_id = ?", (zona_id,))
    return zona_id


def guardar_mesa(conn: sqlite3.Connection, ahora: str, datos: dict, mesa_id: int | None = None) -> int:
    nombre = _texto(datos["nombre"], "El nombre de la mesa", 1, 12)
    if not 1 <= datos["plazas"] <= 30:
        raise DatoNoValido("Una mesa tiene entre 1 y 30 plazas.")
    activo = bool(datos.get("activo", True))
    with transaccion(conn):
        if not _fila(conn, "sala_zona", datos["zona_id"], "Esa zona")["activo"]:
            raise DatoNoValido("Esa zona está quitada.")
        _libre(conn, "sala_mesa", nombre, mesa_id)
        if mesa_id is None:
            mesa_id = conn.execute("INSERT INTO sala_mesa (zona_id, nombre, plazas) VALUES (?, ?, ?)",
                                   (datos["zona_id"], nombre, datos["plazas"])).lastrowid
        else:
            _fila(conn, "sala_mesa", mesa_id, "Esa mesa")
            if not activo and _con_reservas(conn, ahora, "t.id", mesa_id):
                raise Conflicto("Esa mesa tiene reservas por delante: cámbialas antes de sitio.")
            conn.execute("UPDATE sala_mesa SET zona_id = ?, nombre = ?, plazas = ?, activo = ? WHERE id = ?",
                         (datos["zona_id"], nombre, datos["plazas"], int(activo), mesa_id))
        conn.execute("DELETE FROM sala_junta WHERE mesa_a = ?1 OR mesa_b = ?1", (mesa_id,))
        for otra in set(datos.get("juntas") or []):
            o = _fila(conn, "sala_mesa", otra, "Esa mesa")
            if otra == mesa_id or o["zona_id"] != datos["zona_id"]:
                raise DatoNoValido("Solo se juntan mesas distintas de la misma zona.")
            conn.execute("INSERT INTO sala_junta (mesa_a, mesa_b) VALUES (?, ?)",
                         (min(otra, mesa_id), max(otra, mesa_id)))
    return mesa_id


def poner_borrado(conn: sqlite3.Connection, dias: int) -> None:
    if not 1 <= dias <= 90:
        raise DatoNoValido("Los datos se borran entre 1 y 90 días después.")
    conn.execute("UPDATE sala_ajuste SET borrar_dias = ? WHERE id = 1", (dias,))


def guardar_menu(conn: sqlite3.Connection, nombre: str, precio_cent: int, platos: list[int], activo: bool = True,
                 menu_id: int | None = None) -> int:
    nombre = _texto(nombre, "El nombre del menú", 2, 60)
    if not 0 <= precio_cent <= 1_000_000:
        raise DatoNoValido("Revisa el precio por persona.")
    if not platos:
        raise DatoNoValido("Pon los platos del menú: de ellos salen los alérgenos.")
    with transaccion(conn):
        _libre(conn, "menu_cerrado", nombre, menu_id)
        for p in set(platos):
            f = _fila(conn, "plato", p, "Ese plato")
            if f["tipo"] != "plato" or not f["activo"]:
                raise DatoNoValido(f"«{f['nombre']}» no es un plato que se sirva.")
        if menu_id is None:
            menu_id = conn.execute("INSERT INTO menu_cerrado (nombre, precio_cent, activo) VALUES (?, ?, ?)",
                                   (nombre, precio_cent, int(activo))).lastrowid
        else:
            _fila(conn, "menu_cerrado", menu_id, "Ese menú")
            conn.execute("UPDATE menu_cerrado SET nombre = ?, precio_cent = ?, activo = ? WHERE id = ?",
                         (nombre, precio_cent, int(activo), menu_id))
            conn.execute("DELETE FROM menu_cerrado_plato WHERE menu_id = ?", (menu_id,))
        conn.executemany("INSERT INTO menu_cerrado_plato (menu_id, plato_id) VALUES (?, ?)",
                         [(menu_id, p) for p in dict.fromkeys(platos)])
    return menu_id


def menus(conn: sqlite3.Connection, todos: bool = False) -> list[dict]:
    """Cada menú con sus platos y lo que lleva cada uno, con las recetas de ahora (también lo que no está en carta)."""
    libro = carta.Libro(conn)
    salida = []
    for m in conn.execute(f"SELECT * FROM menu_cerrado {'' if todos else 'WHERE activo = 1'} ORDER BY nombre"):  # noqa: S608
        ps = [{"id": f["plato_id"], "nombre": libro.platos[f["plato_id"]]["nombre"], **libro.alergenos(f["plato_id"])}
              for f in conn.execute("SELECT plato_id FROM menu_cerrado_plato WHERE menu_id = ? ORDER BY rowid",
                                    (m["id"],))]
        for p in ps:
            if p["vacio"]:  # de un plato sin receta no se sabe qué lleva: no es «ninguno»
                p["sin_revisar"] = ["su receta"]
        salida.append({**dict(m), "activo": bool(m["activo"]), "platos": ps})
    return salida


# ---------- mesas libres ----------

def _ocupadas(conn: sqlite3.Connection, fecha: str, hora: str, estancia: int, menos: int | None = None,
              ahora: str = "") -> dict[int, str]:
    """Las mesas que tienen a otra gente a esa hora, con la hora de su reserva. Quien sigue sentado ocupa hasta que se
    va, aunque se haya pasado su rato."""
    a, salida = _min(hora), {}
    for f in conn.execute("SELECT m.mesa_id, r.id, r.hora, r.estado, s.estancia_min FROM sala_reserva_mesa m JOIN"
                          " sala_reserva r ON r.id = m.reserva_id JOIN sala_servicio s ON s.id = r.servicio_id WHERE"
                          " r.fecha = ? AND r.estado IN ('reservada', 'confirmada', 'sentada')", (fecha,)):
        b = _min(f["hora"])
        fin = b + f["estancia_min"]
        if f["estado"] == "sentada" and fecha == ahora[:10]:
            b, fin = min(b, _min(ahora[11:16])), max(fin, _min(ahora[11:16]) + 1)  # también quien se sentó pronto
        if f["id"] != menos and a < fin and b < a + estancia:
            salida[f["mesa_id"]] = f["hora"]
    return salida


def _unidas(ids: tuple[int, ...], por: dict[int, dict]) -> bool:
    """Si esas mesas se tocan todas, directamente o a través de otra del grupo."""
    vistas, cola = {ids[0]}, [ids[0]]
    while cola:
        for j in por[cola.pop()]["juntas"]:
            if j in ids and j not in vistas:
                vistas.add(j)
                cola.append(j)
    return len(vistas) == len(ids)


def proponer(conn: sqlite3.Connection, fecha: str, servicio_id: int, hora: str, personas: int,
             zona_id: int | None = None, menos: int | None = None, ahora: str = "") -> list[dict]:
    """Dónde cabe: primero la mesa suelta que menos sitio pierde y, si no hay, las que se pueden juntar."""
    s = _fila(conn, "sala_servicio", servicio_id, "Ese servicio")
    ocupadas = _ocupadas(conn, _dia(fecha).isoformat(), hora, s["estancia_min"], menos, ahora)
    mesas = [m for m in local(conn)["mesas"] if m["id"] not in ocupadas and zona_id in (None, m["zona_id"])]
    por = {m["id"]: m for m in mesas}
    sueltas = sorted((m for m in mesas if m["plazas"] >= personas), key=lambda m: (m["plazas"], m["id"]))
    salida = [{"mesas": [m["id"]], "plazas": m["plazas"]} for m in sueltas[:3]]
    if salida:
        return salida
    for n in range(2, JUNTAR_MAX + 1):
        grupos = []
        for z in {m["zona_id"] for m in mesas}:
            suyas = [m["id"] for m in mesas if m["zona_id"] == z and m["juntas"]]
            if len(suyas) > 18:  # más combinaciones que segundos: que elija la persona
                continue
            for c in combinations(suyas, n):
                plazas = sum(por[i]["plazas"] for i in c)
                if plazas >= personas and _unidas(c, por):
                    grupos.append({"mesas": list(c), "plazas": plazas})
        if grupos:
            return sorted(grupos, key=lambda g: (g["plazas"], g["mesas"]))[:3]
    return []


# ---------- reservas ----------

def _paso(conn: sqlite3.Connection, reserva_id: int, que: str, quien: int | None, ahora: str) -> None:
    conn.execute("INSERT INTO sala_reserva_paso (reserva_id, que, persona_id, momento) VALUES (?, ?, ?, ?)",
                 (reserva_id, que, quien, ahora))


def _huella(r: sqlite3.Row | dict, mesas: list[int], alergias: list[int]) -> str:
    """Lo que enseña el formulario de una reserva. El estado no: confirmarla no estorba a quien cambia la hora."""
    return visto.huella([r[c] for c in ("fecha", "servicio_id", "hora", "personas", "nombre", "telefono", "nota",
                                        "zona_id", "menu_id", "senal_cent")], int(r["encargo"]), mesas, alergias)


def huella(conn: sqlite3.Connection, reserva_id: int) -> str:
    return _huella(_reserva(conn, reserva_id), *(
        [f[0] for f in conn.execute(sql, (reserva_id,))] for sql in (
            "SELECT mesa_id FROM sala_reserva_mesa WHERE reserva_id = ? ORDER BY mesa_id",
            "SELECT codigo FROM sala_reserva_alergia WHERE reserva_id = ? ORDER BY codigo")))


def _reserva(conn: sqlite3.Connection, reserva_id: int) -> sqlite3.Row:
    return _fila(conn, "sala_reserva", reserva_id, "Esa reserva")


def _sienta(conn: sqlite3.Connection, r: dict, mesas: list[int], menos: int | None, ahora: str) -> None:
    if len(set(mesas)) != len(mesas):
        raise DatoNoValido("Hay una mesa dos veces.")
    por = {m["id"]: m for m in local(conn)["mesas"]}
    if any(m not in por for m in mesas):
        raise NoEncontrado("Esa mesa no existe o está quitada.")
    ocupadas = _ocupadas(conn, r["fecha"], r["hora"], r["estancia_min"], menos, ahora)
    choca = [m for m in mesas if m in ocupadas]
    if choca and choca[0] not in _ocupadas(conn, r["fecha"], r["hora"], r["estancia_min"], menos):
        raise Conflicto(f"La mesa {por[choca[0]]['nombre']} sigue ocupada por quien entró a las {ocupadas[choca[0]]}."
                        " Si ya se han ido, dilo en su reserva.")
    if choca:
        raise Conflicto(f"La mesa {por[choca[0]]['nombre']} ya está dada a las {ocupadas[choca[0]]}.")
    if len(mesas) > 1 and not _unidas(tuple(mesas), por):
        raise DatoNoValido("Esas mesas no se pueden juntar. Se dice en «El local» cuáles sí.")


def _nadie_sentado(conn: sqlite3.Connection, fecha: str, mesas: list[int], menos: int | None) -> None:
    """Dos grupos sentados en la misma mesa, no: el plano enseñaría las alergias de uno para los dos."""
    for f in conn.execute("SELECT m.mesa_id, t.nombre, r.hora FROM sala_reserva_mesa m JOIN sala_reserva r ON r.id ="
                          " m.reserva_id JOIN sala_mesa t ON t.id = m.mesa_id WHERE r.fecha = ? AND r.estado ="
                          " 'sentada' AND r.id IS NOT ?", (fecha, menos)):
        if f["mesa_id"] in mesas:
            raise Conflicto(f"En la mesa {f['nombre']} siguen sentados los de las {f['hora']}. Si ya se han ido, dilo"
                            " en su reserva; si no, dales otra mesa.")


def guardar(conn: sqlite3.Connection, quien: int, ahora: str, datos: dict, reserva_id: int | None = None) -> dict:
    """Apunta una reserva o la cambia. Si no cabe, no la rechaza sola: lo dice y puede ir a la lista de espera."""
    fecha, hora = _dia(datos["fecha"]).isoformat(), datos["hora"]
    if not HORA.fullmatch(hora):
        raise DatoNoValido("La hora se escribe así: 14:30.")
    if not 1 <= datos["personas"] <= 500:
        raise DatoNoValido("Di cuántas personas son.")
    nombre = _texto(datos["nombre"], "A nombre de quién", 1, 80)
    telefono = (datos.get("telefono") or "").strip() or None
    if telefono and (not 9 <= sum(c.isdigit() for c in telefono) <= 15 or set(telefono) - set("+0123456789 ")
                     or len(telefono) > 20):
        raise DatoNoValido("El teléfono, con sus nueve cifras. Si es de fuera de España, con el + y el prefijo.")
    nota = _texto(datos["nota"], "La nota", 1, 200) if (datos.get("nota") or "").strip() else None
    alergias = sorted(set(datos.get("alergias") or []))
    if any(a not in carta.ALERGENOS for a in alergias):
        raise DatoNoValido("Marca las alergias de la lista.")
    mesas, espera, senal = list(datos.get("mesas") or []), bool(datos.get("espera")), datos.get("senal_cent") or 0
    if not 0 <= senal <= 100_000_000:
        raise DatoNoValido("Revisa la señal.")
    with transaccion(conn):
        antes = _reserva(conn, reserva_id) if reserva_id is not None else None
        if antes is not None and (antes["borrada_en"] or antes["estado"] in ("terminada", "no_vino", "anulada")):
            raise Conflicto("Esa reserva ya está cerrada: no se cambia.")
        if antes is not None:
            visto.comprobar(datos.get("huella_vista"), huella(conn, reserva_id), "esta reserva")
        if antes is not None and antes["estado"] == "sentada" and (espera or fecha != antes["fecha"]):
            raise DatoNoValido("Ya están sentados: no pasan a otro día ni a la lista de espera.")
        if fecha < ahora[:10] and (antes is None or antes["fecha"] != fecha):
            raise DatoNoValido("Ese día ya ha pasado.")
        s = _fila(conn, "sala_servicio", datos["servicio_id"], "Ese servicio")
        if not s["activo"] or str(_dia(fecha).weekday()) not in s["dias"]:
            raise DatoNoValido(f"Ese día no hay {s['nombre'].lower()}.")
        # A quien llega sin reserva se le sienta a la hora que sea.
        if not datos.get("sentar") and not s["desde"] <= hora <= s["hasta"]:
            raise DatoNoValido(f"En {s['nombre'].lower()} se entra de {s['desde']} a {s['hasta']}.")
        if datos.get("zona_id") is not None:
            _fila(conn, "sala_zona", datos["zona_id"], "Esa zona")
        menu, precio = datos.get("menu_id"), None
        if menu is not None:
            m = _fila(conn, "menu_cerrado", menu, "Ese menú")
            # El precio que se dijo se respeta aunque luego cambie el menú.
            precio = antes["menu_precio_cent"] if antes is not None and antes["menu_id"] == menu else m["precio_cent"]
        if mesas and espera:
            raise DatoNoValido("En la lista de espera no se dan mesas.")
        _sienta(conn, {"fecha": fecha, "hora": hora, "estancia_min": s["estancia_min"]}, mesas, reserva_id, ahora)
        if antes["estado"] == "sentada" if antes is not None else datos.get("sentar"):
            _nadie_sentado(conn, fecha, mesas, reserva_id)
        misma = antes is not None and senal and antes["senal_cent"] == senal
        senal_en = antes["senal_en"] if misma else None
        v = (fecha, datos["servicio_id"], hora, datos["personas"], nombre, telefono, nota, datos.get("zona_id"), menu,
             precio, int(bool(datos.get("encargo"))), senal, senal_en)
        if antes is None:
            estado = "espera" if espera else "sentada" if datos.get("sentar") else "reservada"
            origen = "local" if datos.get("sentar") or datos.get("origen") == "local" else "telefono"
            reserva_id = conn.execute(
                "INSERT INTO sala_reserva (fecha, servicio_id, hora, personas, nombre, telefono, nota, zona_id,"
                " menu_id, menu_precio_cent, encargo, senal_cent, senal_en, estado, origen, creada_por, creada_en)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (*v, estado, origen, quien, ahora)).lastrowid
            _paso(conn, reserva_id, NOMBRE_PASO[estado], quien, ahora)
        else:
            conn.execute("UPDATE sala_reserva SET fecha = ?, servicio_id = ?, hora = ?, personas = ?, nombre = ?,"
                         " telefono = ?, nota = ?, zona_id = ?, menu_id = ?, menu_precio_cent = ?, encargo = ?,"
                         " senal_cent = ?, senal_en = ? WHERE id = ?", (*v, reserva_id))
            cambios = [f"{t} de {antes[k]} a {n}" for t, k, n in (
                ("el día", "fecha", fecha), ("la hora", "hora", hora), ("las personas", "personas", datos["personas"]))
                if antes[k] != n]
            _paso(conn, reserva_id, f"Cambia {', '.join(cambios)}" if cambios else "Cambia los datos", quien, ahora)
            # Quien confirmó un martes no ha confirmado el jueves.
            if antes["estado"] == "confirmada" and (antes["fecha"], antes["hora"]) != (fecha, hora):
                conn.execute("UPDATE sala_reserva SET estado = 'reservada', avisada_en = NULL WHERE id = ?",
                             (reserva_id,))
            if antes["senal_en"] and not senal_en:  # el dinero ya entró: que se sepa cuánto
                _paso(conn, reserva_id, f"La señal cobrada era de {euros(antes['senal_cent'])} y ahora se pide"
                                        f" {euros(senal)}", quien, ahora)
            if espera and antes["estado"] != "espera":
                conn.execute("UPDATE sala_reserva SET estado = 'espera' WHERE id = ?", (reserva_id,))
                _paso(conn, reserva_id, NOMBRE_PASO["espera"], quien, ahora)
            if antes["estado"] == "espera" and not espera:
                conn.execute("UPDATE sala_reserva SET estado = 'reservada' WHERE id = ?", (reserva_id,))
                _paso(conn, reserva_id, "Sale de la lista de espera", quien, ahora)
        conn.execute("DELETE FROM sala_reserva_mesa WHERE reserva_id = ?", (reserva_id,))
        conn.executemany("INSERT INTO sala_reserva_mesa (reserva_id, mesa_id) VALUES (?, ?)",
                         [(reserva_id, m) for m in mesas])
        conn.execute("DELETE FROM sala_reserva_alergia WHERE reserva_id = ?", (reserva_id,))
        conn.executemany("INSERT INTO sala_reserva_alergia (reserva_id, codigo) VALUES (?, ?)",
                         [(reserva_id, a) for a in alergias])
    plazas = sum(m["plazas"] for m in local(conn)["mesas"] if m["id"] in mesas)
    aviso = (f"Son {datos['personas']} y en esas mesas caben {plazas}." if mesas and plazas < datos["personas"]
             else "Queda sin mesa: dásela antes del servicio." if not mesas and not espera else None)
    return {"id": reserva_id, "aviso": aviso}


def mover(conn: sqlite3.Connection, quien: int, ahora: str, reserva_id: int, estado: str) -> None:
    with transaccion(conn):
        r = _reserva(conn, reserva_id)
        if r["borrada_en"]:
            raise Conflicto("Los datos de esa reserva ya se han borrado.")
        if estado not in PASOS[r["estado"]]:
            raise Conflicto(f"No se puede: ahora está en «{NOMBRE_PASO[r['estado']].lower()}».")
        if estado in ("sentada", "no_vino") and r["fecha"] > ahora[:10]:
            raise DatoNoValido("Ese día todavía no ha llegado.")
        if estado == "sentada":
            suyas = [f[0] for f in conn.execute("SELECT mesa_id FROM sala_reserva_mesa WHERE reserva_id = ?",
                                                (reserva_id,))]
            _nadie_sentado(conn, r["fecha"], suyas, reserva_id)
        if estado in VIVAS and r["estado"] not in VIVAS:  # vuelve: puede que sus mesas ya sean de otros
            s = _fila(conn, "sala_servicio", r["servicio_id"], "Ese servicio")
            suyas = [f[0] for f in conn.execute("SELECT mesa_id FROM sala_reserva_mesa WHERE reserva_id = ?",
                                                (reserva_id,))]
            ocupadas = _ocupadas(conn, r["fecha"], r["hora"], s["estancia_min"], reserva_id, ahora)
            usables = {m["id"] for m in local(conn)["mesas"]}
            if any(m in ocupadas or m not in usables for m in suyas):
                conn.execute("DELETE FROM sala_reserva_mesa WHERE reserva_id = ?", (reserva_id,))
        conn.execute("UPDATE sala_reserva SET estado = ? WHERE id = ?", (estado, reserva_id))
        _paso(conn, reserva_id, NOMBRE_PASO[estado], quien, ahora)


def avisar(conn: sqlite3.Connection, quien: int, ahora: str, reserva_id: int) -> None:
    """Una persona dice que ya le ha escrito. El programa no manda nada."""
    with transaccion(conn):
        if _reserva(conn, reserva_id)["estado"] not in ("reservada", "confirmada"):
            raise Conflicto("Esa reserva no espera ningún aviso.")
        conn.execute("UPDATE sala_reserva SET avisada_en = ? WHERE id = ?", (ahora, reserva_id))
        _paso(conn, reserva_id, "Se le ha escrito", quien, ahora)


def cobrar_senal(conn: sqlite3.Connection, quien: int, ahora: str, reserva_id: int) -> None:
    with transaccion(conn):
        r = _reserva(conn, reserva_id)
        if not r["senal_cent"]:
            raise DatoNoValido("Esa reserva no lleva señal.")
        if r["senal_en"]:
            raise Conflicto("La señal ya estaba apuntada como cobrada.")
        conn.execute("UPDATE sala_reserva SET senal_en = ? WHERE id = ?", (ahora, reserva_id))
        _paso(conn, reserva_id, "Señal cobrada en el TPV", quien, ahora)


def borrar_pasadas(conn: sqlite3.Connection, ahora: str) -> int:
    """Quita el nombre, el teléfono, la nota y las alergias de las reservas de hace días. Queda cuánta gente vino."""
    dias = conn.execute("SELECT borrar_dias FROM sala_ajuste").fetchone()[0]
    tope = (_dia(ahora[:10]) - timedelta(days=dias)).isoformat()
    viejas = [f[0] for f in conn.execute("SELECT id FROM sala_reserva WHERE fecha < ? AND borrada_en IS NULL", (tope,))]
    if not viejas:
        return 0
    with transaccion(conn):
        for i in viejas:
            conn.execute("DELETE FROM sala_reserva_alergia WHERE reserva_id = ?", (i,))
            conn.execute("UPDATE sala_reserva SET nombre = NULL, telefono = NULL, nota = NULL, borrada_en = ?"
                         " WHERE id = ?", (ahora, i))
            _paso(conn, i, "Datos del cliente borrados", None, ahora)
    return len(viejas)


def _escrito(r: dict, local_: str) -> str:
    cuando = f"el {_dia(r['fecha']):%d/%m} a las {r['hora']}"
    return (f"Hola, {r['nombre']}. Somos {local_}. Te esperamos {cuando}, mesa para {r['personas']}."
            " ¿Nos confirmas que venís? Si no podéis, dínoslo y damos la mesa. Gracias.")


def dia(conn: sqlite3.Connection, fecha: str, ahora: str) -> dict:
    """Las reservas de un día con sus mesas, sus alergias, lo que falta por hacer y la ocupación de cada servicio."""
    fecha, loc = _dia(fecha).isoformat(), local(conn)
    nombre_local = conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]
    mesas: dict[int, list[int]] = {}
    for f in conn.execute("SELECT m.* FROM sala_reserva_mesa m JOIN sala_reserva r ON r.id = m.reserva_id WHERE r.fecha"
                          " = ? ORDER BY m.mesa_id", (fecha,)):
        mesas.setdefault(f["reserva_id"], []).append(f["mesa_id"])
    alergias: dict[int, list[int]] = {}
    for f in conn.execute("SELECT a.* FROM sala_reserva_alergia a JOIN sala_reserva r ON r.id = a.reserva_id WHERE"
                          " r.fecha = ? ORDER BY a.codigo", (fecha,)):
        alergias.setdefault(f["reserva_id"], []).append(f["codigo"])
    los_menus = {m["id"]: m for m in menus(conn, todos=True)}
    testigos: dict[int, set[str]] = {}
    for f in conn.execute("SELECT reserva_id, plato FROM comida_testigo WHERE reserva_id IS NOT NULL"):
        testigos.setdefault(f["reserva_id"], set()).add(f["plato"].casefold())
    salida = []
    for f in conn.execute("SELECT r.*, p.nombre AS creada_nombre FROM sala_reserva r JOIN persona p ON p.id ="
                          " r.creada_por WHERE r.fecha = ? ORDER BY r.hora, r.id", (fecha,)):
        r = {**dict(f), "encargo": bool(f["encargo"]), "mesas": mesas.get(f["id"], [])}
        cods = alergias.get(f["id"], [])
        r["huella"] = _huella(f, r["mesas"], cods)
        r["alergias"] = [{"codigo": c, "nombre": carta.ALERGENOS[c]["nombre"]} for c in cods]
        m = los_menus.get(f["menu_id"])
        r["menu"] = {"nombre": m["nombre"], "platos": [
            {"nombre": p["nombre"], "lleva": [a["nombre"] for a in p["lleva"]], "sin_revisar": p["sin_revisar"],
             "choca": [a["nombre"] for a in p["lleva"] if a["codigo"] in cods],
             "puede": [a["nombre"] for a in p["puede"] if a["codigo"] in cods]} for p in m["platos"]]} if m else None
        toca = r["encargo"] and f["personas"] > TESTIGO_DESDE and f["estado"] not in ("anulada", "no_vino", "espera")
        hechos = testigos.get(f["id"], set())
        r["testigo"] = {"toca": toca, "faltan": [p["nombre"] for p in (m["platos"] if m else [])
                                                 if p["nombre"].casefold() not in hechos] if toca else [],
                        "guardados": len(hechos)}
        r["mensaje"] = _escrito(r, nombre_local) if f["nombre"] and f["estado"] in ("reservada", "confirmada") else None
        r["pasos"] = [dict(p) for p in conn.execute(
            "SELECT s.que, s.momento, p.nombre AS persona FROM sala_reserva_paso s LEFT JOIN persona p ON p.id ="
            " s.persona_id WHERE s.reserva_id = ? ORDER BY s.id", (f["id"],))]
        salida.append(r)
    abiertos = [s for s in loc["servicios"] if str(_dia(fecha).weekday()) in s["dias"]]
    plazas = sum(m["plazas"] for m in loc["mesas"])
    for s in abiertos:
        suyas = [r for r in salida if r["servicio_id"] == s["id"]]
        vivas = [r for r in suyas if r["estado"] in (*VIVAS, "terminada")]
        s |= {"reservas": len(vivas), "personas": sum(r["personas"] for r in vivas),
              "sin_mesa": sum(1 for r in vivas if not r["mesas"] and r["estado"] != "terminada"),
              "espera": sum(1 for r in suyas if r["estado"] == "espera"), "plazas": plazas}
    return {"fecha": fecha, "ahora": ahora, "servicios": abiertos, "zonas": loc["zonas"], "mesas": loc["mesas"],
            "reservas": salida, "alergenos": [{"codigo": a["codigo"], "nombre": a["nombre"]} for a in carta.tabla()],
            "menus": [{"id": m["id"], "nombre": m["nombre"], "precio_cent": m["precio_cent"]}
                      for m in los_menus.values() if m["activo"]], "borrar_dias": loc["borrar_dias"]}


def alergias_de(conn: sqlite3.Connection, reserva_id: int) -> dict:
    """Lo que avisó esa mesa contra la carta de ahora."""
    _reserva(conn, reserva_id)
    cods = [f[0] for f in conn.execute("SELECT codigo FROM sala_reserva_alergia WHERE reserva_id = ?", (reserva_id,))]
    if not cods:
        raise DatoNoValido("Esa mesa no ha avisado de ninguna alergia.")
    return carta.consulta(conn, cods)


def hoy(conn: sqlite3.Connection, ahora: str) -> dict:
    borrar_pasadas(conn, ahora)
    d = dia(conn, ahora[:10], ahora)
    manana = (_dia(ahora[:10]) + timedelta(days=1)).isoformat()
    return {"servicios": [{k: s[k] for k in ("nombre", "desde", "reservas", "personas", "sin_mesa", "espera", "plazas")}
                          for s in d["servicios"]],
            "con_alergias": [{"id": r["id"], "hora": r["hora"], "nombre": r["nombre"], "personas": r["personas"],
                              "alergias": [a["nombre"] for a in r["alergias"]]} for r in d["reservas"]
                             if r["alergias"] and r["estado"] in VIVAS],
            "testigos": [{"id": r["id"], "nombre": r["nombre"], "personas": r["personas"], "faltan":
                          len(r["testigo"]["faltan"]), "sin_menu": r["menu"] is None} for r in d["reservas"]
                         if r["testigo"]["toca"] and (r["testigo"]["faltan"] or not r["testigo"]["guardados"])],
            "por_avisar": conn.execute("SELECT COUNT(*) FROM sala_reserva WHERE fecha = ? AND estado = 'reservada' AND"
                                       " avisada_en IS NULL AND telefono IS NOT NULL", (manana,)).fetchone()[0]}
