"""Compras y almacén (Hostelería, HO8, HO9 y HO11): mínimos, pedidos, recepción de mercancía, recuento y mermas.

Normas leídas y copiadas en `servicios/hosteleria/normativa.md`:
- Reglamento (CE) 178/2002, art. 18.2: poder identificar a quien ha suministrado cada alimento.
- Reglamento (CE) 852/2004, art. 5.2 y 5.4: vigilar, corregir, dejar registro y enseñarlo.
- RD 1021/2022, art. 4.1: temperaturas. Solo las cuatro filas leídas; para lo demás, el límite de la etiqueta.

Reglas: el programa no manda ningún pedido (lo manda una persona y lo dice); lo que llega fuera de temperatura o
caducado no entra sin que alguien diga qué hizo; si cambia el proveedor o la marca, los alérgenos vuelven a «sin
revisar»; y un ingrediente que nadie ha contado sale «sin contar», nunca a cero.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta
from fractions import Fraction

from . import carta, visto
from .cocina import REGLAS, _limite
from .db import transaccion
from .errores import Conflicto, DatoNoValido, NoEncontrado

CONSERVACION = {"ambiente": "En la despensa", "frio": "En frío, con el límite de su etiqueta",
                "pescado": REGLAS["pescado"]["texto"], "picada": REGLAS["picada"]["texto"],
                "preparados": REGLAS["preparados"]["texto"], "congelado": REGLAS["congelado"]["texto"]}
MOTIVOS = {"caducado": "Caducado", "estropeado": "Se ha estropeado", "caido": "Se cayó o se rompió",
           "cocina": "Error de cocina", "devuelto": "Devuelto de sala", "otro": "Otra cosa"}
AVISO_DIAS = 3  # las partidas que caducan en estos días salen en «Hoy»
ANTIGUA_DIAS = 7  # caducadas hace más: casi siempre se gastaron y nadie lo dijo. Van aparte para no tapar lo de hoy
_TOPE = 100_000_000


def _texto(t: str | None, que: str, minimo: int, maximo: int) -> str:
    return carta._texto(t, que, minimo, maximo)


def _opcional(t: str | None, que: str, maximo: int, minimo: int = 1) -> str | None:
    return _texto(t, que, minimo, maximo) if (t or "").strip() else None


def _dia(t: str, que: str) -> str:
    try:
        return date.fromisoformat(t).isoformat()
    except ValueError as e:
        raise DatoNoValido(f"{que}: esa fecha no existe.") from e


def _limites(i: sqlite3.Row | dict) -> tuple[int | None, int | None]:
    if i["conservacion"] == "frio":
        return None, i["frio_max_d"]
    r = REGLAS.get(i["conservacion"] or "", {})
    return r.get("min_d"), r.get("max_d")


# ---------- cómo se guarda cada cosa y a quién se le pide ----------

def poner_ficha(conn: sqlite3.Connection, ingrediente_id: int, conservacion: str | None, frio_max_d: int | None,
                minimo_d: int | None) -> None:
    carta._ingrediente(conn, ingrediente_id)
    if conservacion is not None and conservacion not in CONSERVACION:
        raise DatoNoValido("Elige cómo se guarda.")
    if conservacion == "frio" and frio_max_d is None:
        raise DatoNoValido("Pon la temperatura máxima que dice su etiqueta.")
    if frio_max_d is not None and not -1000 <= frio_max_d <= 3000:
        raise DatoNoValido("Esa temperatura no puede ser: revisa el número.")
    if minimo_d is not None and not 0 <= minimo_d <= _TOPE:
        raise DatoNoValido("Revisa el mínimo.")
    conn.execute("UPDATE ingrediente SET conservacion = ?, frio_max_d = ?, minimo_d = ? WHERE id = ?",
                 (conservacion, frio_max_d if conservacion == "frio" else None, minimo_d, ingrediente_id))


def poner_proveedor(conn: sqlite3.Connection, nombre: str, telefono: str | None, nota: str | None) -> None:
    nombre, nota = _texto(nombre, "El proveedor", 2, 80), _opcional(nota, "La nota", 200)
    telefono = _opcional(telefono, "El teléfono", 20)
    if telefono is not None and (not 9 <= sum(c.isdigit() for c in telefono) <= 15
                                 or set(telefono) - set("+0123456789 ")):
        raise DatoNoValido("El teléfono, con sus nueve cifras. Si es de fuera de España, con el + y el prefijo.")
    with transaccion(conn):
        ya = next((f["id"] for f in conn.execute("SELECT id, nombre FROM proveedor_contacto")
                   if f["nombre"].casefold() == nombre.casefold()), None)
        if ya:
            conn.execute("UPDATE proveedor_contacto SET telefono = ?, nota = ? WHERE id = ?", (telefono, nota, ya))
        else:
            conn.execute("INSERT INTO proveedor_contacto (nombre, telefono, nota) VALUES (?, ?, ?)",
                         (nombre, telefono, nota))


def proveedores(conn: sqlite3.Connection) -> list[dict]:
    """Todos los que salen en un precio, un pedido, una recepción o en la agenda, una sola vez cada uno."""
    fichas = {f["nombre"].casefold(): dict(f) for f in conn.execute("SELECT * FROM proveedor_contacto")}
    nombres = {k: f["nombre"] for k, f in fichas.items()}
    for t in ("ingrediente_precio", "compra_pedido", "mercancia"):
        for f in conn.execute(f"SELECT DISTINCT proveedor FROM {t} ORDER BY id DESC"):  # noqa: S608 (nombre fijo)
            nombres.setdefault(f["proveedor"].casefold(), f["proveedor"])
    return [{"nombre": n, "telefono": fichas.get(k, {}).get("telefono"), "nota": fichas.get(k, {}).get("nota")}
            for k, n in sorted(nombres.items())]


# ---------- lo que hay ----------

def _movimiento(conn: sqlite3.Connection, ingrediente_id: int, tipo: str, cantidad_d: int, momento: str,
                **mas) -> None:
    campos = {"ingrediente_id": ingrediente_id, "tipo": tipo, "cantidad_d": cantidad_d, "momento": momento, **mas}
    conn.execute(f"INSERT INTO almacen_movimiento ({', '.join(campos)}) VALUES ({', '.join('?' * len(campos))})",  # noqa: S608
                 tuple(campos.values()))


def _coste(i: dict, cantidad_d: Fraction | int) -> Fraction | None:
    p = i["precio"]
    return Fraction(cantidad_d) * p["precio_cent"] / p["cantidad_d"] if p else None


def _anuladas(conn: sqlite3.Connection) -> set[int]:
    return {f[0] for f in conn.execute("SELECT merma_id FROM merma_anulada")}


def _movimientos(conn: sqlite3.Connection) -> dict[int, list[sqlite3.Row]]:
    salida: dict[int, list[sqlite3.Row]] = {}
    for f in conn.execute("SELECT * FROM almacen_movimiento ORDER BY id"):
        salida.setdefault(f["ingrediente_id"], []).append(f)
    return salida


def _hay(ms: list[sqlite3.Row], con_ventas: bool = True) -> int | None:
    """Lo que tiene que haber: lo último contado, más lo que entró y menos lo tirado y lo vendido desde entonces. Las
    ventas de antes del recuento ya no estaban en la cámara cuando se contó, aunque se traigan después (HO10)."""
    k = next((i for i in range(len(ms) - 1, -1, -1) if ms[i]["tipo"] == "recuento"), None)
    if k is None:
        return None
    return ms[k]["contado_d"] + sum(m["cantidad_d"] for m in ms[k + 1:] if m["tipo"] != "venta") + (
        sum(m["cantidad_d"] for m in ms if m["tipo"] == "venta" and m["momento"] > ms[k]["momento"])
        if con_ventas else 0)


def _gasto_diario(ms: list[sqlite3.Row], anuladas: set[int]) -> Fraction | None:
    """Lo que se gasta al día, en décimas: sale de los dos últimos recuentos separados por un día o más. Lo tirado que
    luego se anuló no se tiró: lo gastó la cocina."""
    cuentas = [k for k, m in enumerate(ms) if m["tipo"] == "recuento"]
    if len(cuentas) < 2:
        return None
    b = cuentas[-1]
    hasta = datetime.fromisoformat(ms[b]["momento"])
    for a in reversed(cuentas[:-1]):
        dias = Fraction(int((hasta - datetime.fromisoformat(ms[a]["momento"])).total_seconds()), 86400)
        if dias < 1:
            continue
        # Entre medias, solo lo que entró y lo que se tiró: un recuento intermedio no es un movimiento de género.
        entre = sum(m["cantidad_d"] for m in ms[a + 1:b] if m["tipo"] == "recepcion"
                    or (m["tipo"] == "merma" and m["merma_id"] not in anuladas))
        gastado = ms[a]["contado_d"] + entre - ms[b]["contado_d"]
        return max(Fraction(gastado), Fraction(0)) / dias
    return None


def _en_camino(conn: sqlite3.Connection) -> dict[int, int]:
    """Lo pedido que falta por llegar. Lo rechazado sigue faltando."""
    camino: dict[int, int] = {}
    for f in conn.execute(
            "SELECT l.ingrediente_id, l.envases * l.cantidad_d AS pedido, IFNULL((SELECT SUM(r.cantidad_d) FROM"
            " mercancia_linea r JOIN mercancia c ON c.id = r.mercancia_id WHERE c.pedido_id = p.id AND r.aceptado = 1"
            " AND r.ingrediente_id = l.ingrediente_id), 0) AS llegado FROM compra_pedido_linea l JOIN compra_pedido p"
            " ON p.id = l.pedido_id WHERE p.estado = 'pedido'"):
        camino[f["ingrediente_id"]] = camino.get(f["ingrediente_id"], 0) + max(0, f["pedido"] - f["llegado"])
    return camino


def existencias(conn: sqlite3.Connection, con_cifras: bool = True) -> list[dict]:
    """Lo que hay de cada ingrediente. El equipo no recibe cifras: quien cuenta no debe saber qué tiene que salir."""
    ms, camino, anuladas = _movimientos(conn), _en_camino(conn), _anuladas(conn)
    fichas = {f["id"]: f for f in conn.execute("SELECT id, conservacion, frio_max_d, minimo_d FROM ingrediente")}
    salida = []
    for i in carta.ingredientes(conn):
        if not i["activo"]:
            continue
        f, suyos = fichas[i["id"]], ms.get(i["id"], [])
        cuentas = [m for m in suyos if m["tipo"] == "recuento"]
        hay = _hay(suyos)
        minimo = f["minimo_d"]
        estado = ("sin_contar" if hay is None else "recontar" if hay < 0
                  else "bajo" if minimo is not None and hay < minimo else "bien")
        min_t, max_t = _limites(f)
        x = {"id": i["id"], "nombre": i["nombre"], "unidad": i["unidad"], "estado": estado,
             "conservacion": f["conservacion"], "frio_max_d": f["frio_max_d"], "min_d": min_t, "max_d": max_t,
             "limite": _limite(min_t, max_t) if (min_t, max_t) != (None, None) else None,
             "contado_en": cuentas[-1]["momento"] if cuentas else None, "revisado": i["revisado_en"] is not None}
        if con_cifras:
            uso = _gasto_diario(suyos, anuladas)
            valor = _coste(i, hay) if hay and hay > 0 else None
            p = i["precio"]
            x |= {"hay_d": hay, "minimo_d": minimo, "en_camino_d": camino.get(i["id"], 0),
                  # En gramos enteros; las piezas, con su décima: media lechuga al día no es ninguna.
                  "uso_dia_d": None if uso is None else round(uso) if i["unidad"] == "ud" else round(uso / 10) * 10,
                  "quedan_dias": int(hay / uso) if uso and hay is not None and hay >= 0 else None,
                  "valor_cent": round(valor) if valor is not None else None,
                  "precio": {k: p[k] for k in ("proveedor", "formato", "cantidad_d", "precio_cent")} if p else None}
        salida.append(x)
    return salida


# ---------- pedidos ----------

def sugerencias(conn: sqlite3.Connection, dias: int) -> dict:
    """Qué pedir a cada proveedor para no bajar del mínimo en los próximos días, contando lo que ya está en camino."""
    if not 1 <= dias <= 30:
        raise DatoNoValido("Pide para entre 1 y 30 días.")
    grupos: dict[str, dict] = {}
    sin_contar, sin_precio = [], []
    ms, anuladas = _movimientos(conn), _anuladas(conn)
    sin_mandar = {f[0]: f[1] for f in conn.execute(
        "SELECT l.ingrediente_id, SUM(l.envases * l.cantidad_d) FROM compra_pedido_linea l JOIN compra_pedido p ON"
        " p.id = l.pedido_id WHERE p.estado = 'preparado' GROUP BY 1")}
    for i in existencias(conn):
        if i["minimo_d"] is None:
            continue
        if i["hay_d"] is None:
            sin_contar.append(i["nombre"])
            continue
        # Con el gasto exacto: redondear antes de multiplicar dejaba en nada lo que sale poco a poco.
        previsto = round((_gasto_diario(ms.get(i["id"], []), anuladas) or 0) * dias / 10) * 10
        falta = i["minimo_d"] + previsto - max(i["hay_d"], 0) - i["en_camino_d"]
        if falta <= 0:
            continue
        p = i["precio"]
        if p is None:
            sin_precio.append(i["nombre"])
            continue
        g = grupos.setdefault(p["proveedor"].casefold(), {"proveedor": p["proveedor"], "lineas": []})
        g["lineas"].append({"ingrediente_id": i["id"], "nombre": i["nombre"], "unidad": i["unidad"],
                            "envases": min(10000, -(-falta // p["cantidad_d"])), **{k: p[k] for k in
                                                                    ("formato", "cantidad_d", "precio_cent")},
                            "hay_d": i["hay_d"], "minimo_d": i["minimo_d"], "en_camino_d": i["en_camino_d"],
                            "sin_mandar_d": sin_mandar.get(i["id"], 0),
                            "previsto_d": previsto if i["uso_dia_d"] is not None else None})
    for g in grupos.values():
        g["total_cent"] = sum(x["envases"] * x["precio_cent"] for x in g["lineas"])
    return {"dias": dias, "proveedores": sorted(grupos.values(), key=lambda g: g["proveedor"].casefold()),
            "sin_contar": sin_contar, "sin_precio": sin_precio}


def _pedido(conn: sqlite3.Connection, pedido_id: int, *estados: str) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM compra_pedido WHERE id = ?", (pedido_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Ese pedido no existe.")
    if estados and f["estado"] not in estados:
        raise Conflicto({"preparado": "Ese pedido todavía no se ha mandado.", "pedido": "Ese pedido ya está mandado.",
                         "recibido": "Ese pedido ya se recibió.", "anulado": "Ese pedido está anulado."}[f["estado"]])
    return f


def huella_pedido(conn: sqlite3.Connection, pedido_id: int) -> str:
    p = conn.execute("SELECT proveedor, para_dia, nota FROM compra_pedido WHERE id = ?", (pedido_id,)).fetchone()
    return visto.huella(tuple(p), [tuple(x) for x in conn.execute(
        "SELECT ingrediente_id, envases, formato FROM compra_pedido_linea WHERE pedido_id = ? ORDER BY id",
        (pedido_id,))])


def guardar_pedido(conn: sqlite3.Connection, persona_id: int, ahora: str, proveedor: str, lineas: list[dict],
                   para_dia: str | None = None, nota: str | None = None, pedido_id: int | None = None,
                   huella_vista: str | None = None) -> int:
    """Prepara un pedido o cambia uno que todavía no se ha mandado."""
    proveedor, nota = _texto(proveedor, "El proveedor", 2, 80), _opcional(nota, "La nota", 300)
    if para_dia is not None:
        para_dia = _dia(para_dia, "El día de entrega")
        if para_dia < ahora[:10]:
            raise DatoNoValido("El día de entrega ya ha pasado.")
    if not lineas:
        raise DatoNoValido("Pon al menos una cosa en el pedido.")
    if len({x["ingrediente_id"] for x in lineas}) != len(lineas):
        raise DatoNoValido("Hay algo dos veces: júntalo en una línea.")
    with transaccion(conn):
        filas = []
        for x in lineas:
            i, p = carta._ingrediente(conn, x["ingrediente_id"]), carta.precio(conn, x["ingrediente_id"])
            if not i["activo"]:
                raise DatoNoValido(f"«{i['nombre']}» está retirado.")
            if p is None:
                raise DatoNoValido(f"«{i['nombre']}» no tiene precio ni envase: apúntalo antes en Ingredientes.")
            if not 1 <= x["envases"] <= 10000:
                raise DatoNoValido(f"«{i['nombre']}»: di cuántos envases.")
            filas.append((x["ingrediente_id"], x["envases"], p["formato"], p["cantidad_d"], p["precio_cent"]))
        if pedido_id is None:
            pedido_id = conn.execute("INSERT INTO compra_pedido (proveedor, para_dia, nota, creado_por, creado_en)"
                                     " VALUES (?, ?, ?, ?, ?)",
                                     (proveedor, para_dia, nota, persona_id, ahora)).lastrowid
        else:
            _pedido(conn, pedido_id, "preparado")
            visto.comprobar(huella_vista, huella_pedido(conn, pedido_id), "este pedido")
            conn.execute("UPDATE compra_pedido SET proveedor = ?, para_dia = ?, nota = ? WHERE id = ?",
                         (proveedor, para_dia, nota, pedido_id))
            conn.execute("DELETE FROM compra_pedido_linea WHERE pedido_id = ?", (pedido_id,))
        conn.executemany("INSERT INTO compra_pedido_linea (pedido_id, ingrediente_id, envases, formato, cantidad_d,"
                         " precio_cent) VALUES (?, ?, ?, ?, ?, ?)", [(pedido_id, *f) for f in filas])
    return pedido_id


def marcar_pedido(conn: sqlite3.Connection, persona_id: int, ahora: str, pedido_id: int,
                  huella_vista: str | None = None) -> None:
    """Una persona dice que ya lo ha mandado: el programa no puede saberlo. Lo que mandó es lo que tenía delante: si
    otra lo ha cambiado después, no se da por mandado."""
    with transaccion(conn):
        _pedido(conn, pedido_id, "preparado")
        visto.comprobar(huella_vista, huella_pedido(conn, pedido_id), "este pedido")
        conn.execute("UPDATE compra_pedido SET estado = 'pedido', pedido_por = ?, pedido_en = ? WHERE id = ?",
                     (persona_id, ahora, pedido_id))


def cerrar_pedido(conn: sqlite3.Connection, persona_id: int, ahora: str, pedido_id: int) -> str:
    """Lo que falta ya no va a venir. Si no llegó nada, queda anulado; si llegó una parte, recibido."""
    with transaccion(conn):
        _pedido(conn, pedido_id, "preparado", "pedido")
        algo = conn.execute("SELECT 1 FROM mercancia r JOIN mercancia_linea l ON l.mercancia_id = r.id"
                            " WHERE r.pedido_id = ? AND l.aceptado = 1", (pedido_id,)).fetchone()
        estado = "recibido" if algo else "anulado"
        conn.execute("UPDATE compra_pedido SET estado = ?, cerrado_por = ?, cerrado_en = ? WHERE id = ?",
                     (estado, persona_id, ahora, pedido_id))
    return estado


def _cuanto(x: dict) -> str:
    """«2 × Caja de 6 kg»; y lo que se compra al peso, «5 kg»."""
    if not x["formato"].lower().startswith("por "):
        return f"{x['envases']} × {x['formato']}"
    total, u = Fraction(x["envases"] * x["cantidad_d"], 10), x["unidad"]
    if u != "ud" and total >= 1000:
        total, u = total / 1000, {"g": "kg", "ml": "l"}[u]
    return f"{float(total):g}".replace(".", ",") + f" {u}"


def _texto_pedido(local: str, p: dict) -> str:
    cab = f"Hola, somos {local}. Pedido"
    if p["para_dia"]:
        cab += f" para el {date.fromisoformat(p['para_dia']):%d/%m/%Y}"
    return "\n".join([cab + ":", *(f"- {x['nombre']}: {_cuanto(x)}" for x in p["lineas"]),
                      *([p["nota"]] if p["nota"] else []), "¿Nos lo confirmáis? Gracias."])


def pedidos(conn: sqlite3.Connection, con_precios: bool, abiertos: bool = False) -> list[dict]:
    """Los pedidos. El equipo solo ve los que están por llegar, sin precios."""
    local = conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]
    fichas = {p["nombre"].casefold(): p for p in proveedores(conn)}
    llegado: dict[tuple[int, int], int] = {}
    for f in conn.execute("SELECT r.pedido_id, l.ingrediente_id, SUM(l.cantidad_d) AS c FROM mercancia_linea l JOIN"
                          " mercancia r ON r.id = l.mercancia_id WHERE l.aceptado = 1 AND r.pedido_id IS NOT NULL"
                          " GROUP BY 1, 2"):
        llegado[f["pedido_id"], f["ingrediente_id"]] = f["c"]
    lineas: dict[int, list[dict]] = {}
    for x in conn.execute("SELECT l.*, i.nombre, i.unidad FROM compra_pedido_linea l JOIN ingrediente i"
                          " ON i.id = l.ingrediente_id ORDER BY l.id"):
        lineas.setdefault(x["pedido_id"], []).append(
            {k: x[k] for k in ("ingrediente_id", "nombre", "unidad", "envases", "formato", "cantidad_d")}
            | {"llegado_d": llegado.get((x["pedido_id"], x["ingrediente_id"]), 0)}
            | ({"precio_cent": x["precio_cent"]} if con_precios else {}))
    salida = []
    for f in conn.execute("SELECT c.*, a.nombre AS creado_nombre, b.nombre AS pedido_nombre FROM compra_pedido c"  # noqa: S608
                          " JOIN persona a ON a.id = c.creado_por LEFT JOIN persona b ON b.id = c.pedido_por"
                          f" WHERE c.estado {'=' if abiertos else '<>'} ? ORDER BY c.id DESC LIMIT 200",
                          ("pedido" if abiertos else "",)):
        p = {k: f[k] for k in ("id", "proveedor", "para_dia", "nota", "estado", "creado_en", "creado_nombre",
                               "pedido_en", "pedido_nombre", "cerrado_en")} | {
                                   "lineas": lineas.get(f["id"], []), "huella": huella_pedido(conn, f["id"])}
        if con_precios:
            p["total_cent"] = sum(x["envases"] * x["precio_cent"] for x in p["lineas"])
            p["texto"] = _texto_pedido(local, p)
            p["telefono"] = fichas.get(f["proveedor"].casefold(), {}).get("telefono")
        salida.append(p)
    return salida


# ---------- recepción ----------

def recibir(conn: sqlite3.Connection, persona_id: int, ahora: str, proveedor: str, lineas: list[dict],
            pedido_id: int | None = None, albaran: str | None = None, queda_abierto: bool = False,
            con_precios: bool = False) -> dict:
    """Apunta lo que llega. Lo aceptado entra en el almacén; lo rechazado queda escrito y no entra."""
    if not lineas:
        raise DatoNoValido("Apunta al menos una cosa.")
    albaran = _opcional(albaran, "El albarán", 40)
    revisar: list[str] = []
    fuera_n = 0
    with transaccion(conn):
        pedido = _pedido(conn, pedido_id, "pedido") if pedido_id is not None else None
        proveedor = pedido["proveedor"] if pedido else _texto(proveedor, "El proveedor", 2, 80)
        rid = conn.execute("INSERT INTO mercancia (pedido_id, proveedor, albaran, persona_id, momento)"
                           " VALUES (?, ?, ?, ?, ?)", (pedido_id, proveedor, albaran, persona_id, ahora)).lastrowid
        for x in lineas:
            i = carta._ingrediente(conn, x["ingrediente_id"])
            nombre, aceptado = i["nombre"], bool(x.get("aceptado", True))
            if not i["activo"]:
                raise DatoNoValido(f"«{nombre}» está retirado.")
            if not 1 <= x["cantidad_d"] <= _TOPE:
                raise DatoNoValido(f"«{nombre}»: di cuánto ha llegado.")
            temp, (min_d, max_d) = x.get("temp_d"), _limites(i)
            if temp is not None and not -1000 <= temp <= 3000:
                raise DatoNoValido(f"«{nombre}»: esa temperatura no puede ser.")
            limite = (min_d, max_d) != (None, None)
            if limite and temp is None and aceptado:
                raise DatoNoValido(f"«{nombre}»: mide la temperatura antes de aceptarlo ({_limite(min_d, max_d)}).")
            fuera = temp is not None and ((max_d is not None and temp > max_d) or (min_d is not None and temp < min_d))
            tipo = x.get("fecha_tipo") if x.get("fecha_limite") else None
            hasta = _dia(x["fecha_limite"], nombre) if x.get("fecha_limite") else None
            if hasta and tipo not in ("caducidad", "preferente"):
                raise DatoNoValido(f"«{nombre}»: di si esa fecha es de caducidad o de consumo preferente.")
            pasado = hasta is not None and hasta < ahora[:10]
            if aceptado and pasado and tipo == "caducidad":
                raise DatoNoValido(f"«{nombre}» está caducado: no se puede aceptar.")
            motivo = _opcional(x.get("motivo"), f"«{nombre}», qué has hecho", 200, 3)
            if motivo is None and not aceptado:
                raise DatoNoValido(f"«{nombre}»: di por qué lo devuelves.")
            if motivo is None and (fuera or pasado):
                raise DatoNoValido(f"«{nombre}» llega {'fuera de temperatura' if fuera else 'pasado de fecha'}:"
                                   " devuélvelo o escribe por qué lo aceptas.")
            sustituto = _opcional(x.get("sustituto"), f"«{nombre}», qué ha llegado en su lugar", 80, 2)
            antes = carta.ultimo_proveedor(conn, i["id"])
            # Si lo último que entró fue un sustituto, los alérgenos revisados son los suyos y no los de este.
            vuelve = conn.execute("SELECT l.sustituto FROM mercancia_linea l WHERE l.ingrediente_id = ? AND l.aceptado"
                                  " = 1 ORDER BY l.id DESC LIMIT 1", (i["id"],)).fetchone()
            vuelve = sustituto is None and vuelve is not None and vuelve["sustituto"] is not None
            linea = conn.execute(
                "INSERT INTO mercancia_linea (mercancia_id, ingrediente_id, cantidad_d, temp_d, min_d, max_d, fuera,"
                " lote, fecha_limite, fecha_tipo, sustituto, aceptado, motivo) VALUES"
                " (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (rid, i["id"], x["cantidad_d"], temp, min_d, max_d, int(fuera), _opcional(x.get("lote"), "El lote", 40),
                 hasta, tipo, sustituto, int(aceptado), motivo)).lastrowid
            fuera_n += fuera
            if not aceptado:
                continue
            _movimiento(conn, i["id"], "recepcion", x["cantidad_d"], ahora, mercancia_linea_id=linea)
            otro = sustituto or vuelve or (antes is not None and antes.casefold() != proveedor.casefold())
            if otro and i["revisado_en"] is not None:
                carta.volver_a_revisar(conn, persona_id, ahora, i["id"],
                                       f"Llega {sustituto} en lugar de {nombre}" if sustituto
                                       else f"Vuelve a llegar {nombre}" if vuelve
                                       else f"{nombre} llega de otro proveedor")
                revisar.append(nombre)
            if x.get("precio_cent") is not None:
                if not con_precios:
                    raise DatoNoValido("Los precios los apunta el dueño o el encargado.")
                p = carta.precio(conn, i["id"])
                suya = conn.execute("SELECT formato, cantidad_d FROM compra_pedido_linea WHERE pedido_id = ? AND"
                                    " ingrediente_id = ?", (pedido_id, i["id"])).fetchone() or p
                if suya is None:
                    raise DatoNoValido(f"«{nombre}»: apunta antes en Ingredientes cómo viene.")
                carta.poner_precio(conn, persona_id, ahora, i["id"], proveedor, suya["formato"], suya["cantidad_d"],
                                   x["precio_cent"], ahora[:10])
        if pedido and not queda_abierto:
            conn.execute("UPDATE compra_pedido SET estado = 'recibido', cerrado_por = ?, cerrado_en = ? WHERE id = ?",
                         (persona_id, ahora, pedido_id))
    return {"id": rid, "revisar": revisar, "fuera": fuera_n}


def anotar_recepcion(conn: sqlite3.Connection, persona_id: int, ahora: str, mercancia_id: int, texto: str) -> None:
    texto = _texto(texto, "La nota", 3, 300)
    if conn.execute("SELECT 1 FROM mercancia WHERE id = ?", (mercancia_id,)).fetchone() is None:
        raise NoEncontrado("Esa recepción no existe.")
    conn.execute("INSERT INTO mercancia_nota (mercancia_id, texto, persona_id, momento) VALUES (?, ?, ?, ?)",
                 (mercancia_id, texto, persona_id, ahora))


def recepciones(conn: sqlite3.Connection, desde: str | None = None, hasta: str | None = None,
                busca: str | None = None, maximo: int = 100) -> list[dict]:
    """Lo recibido, lo último primero. `busca` mira el lote, el producto, el proveedor y el albarán."""
    notas: dict[int, list[dict]] = {}
    for n in conn.execute("SELECT n.*, p.nombre AS persona FROM mercancia_nota n JOIN persona p ON p.id = n.persona_id"
                          " ORDER BY n.id"):
        notas.setdefault(n["mercancia_id"], []).append({k: n[k] for k in ("texto", "persona", "momento")})
    filas: dict[int, list[dict]] = {}
    for x in conn.execute("SELECT l.*, i.nombre, i.unidad FROM mercancia_linea l JOIN ingrediente i"
                          " ON i.id = l.ingrediente_id ORDER BY l.id"):
        filas.setdefault(x["mercancia_id"], []).append(
            {k: x[k] for k in ("id", "ingrediente_id", "nombre", "unidad", "cantidad_d", "temp_d", "lote",
                               "fecha_limite", "fecha_tipo", "sustituto", "motivo")}
            | {"fuera": bool(x["fuera"]), "aceptado": bool(x["aceptado"]),
               "limite": _limite(x["min_d"], x["max_d"]) if (x["min_d"], x["max_d"]) != (None, None) else None})
    q, salida = (busca or "").strip().casefold(), []
    for r in conn.execute("SELECT r.*, p.nombre AS persona FROM mercancia r JOIN persona p ON p.id = r.persona_id"
                          " WHERE substr(r.momento, 1, 10) BETWEEN ? AND ? ORDER BY r.momento DESC, r.id DESC",
                          (desde or "0000", hasta or "9999")):
        ls = filas.get(r["id"], [])
        if q and not any(q in (t or "").casefold() for t in (r["proveedor"], r["albaran"])):
            ls = [x for x in ls if any(q in (t or "").casefold() for t in (x["lote"], x["nombre"], x["sustituto"]))]
            if not ls:
                continue
        salida.append({k: r[k] for k in ("id", "pedido_id", "proveedor", "albaran", "persona", "momento")}
                      | {"lineas": ls, "notas": notas.get(r["id"], [])})
        if len(salida) >= maximo:
            break
    return salida


# ---------- fechas ----------

def partidas(conn: sqlite3.Connection, ahora: str, dias: int = AVISO_DIAS) -> list[dict]:
    """Lo recibido que caduca pronto o ya ha caducado y que nadie ha dado por gastado ni por tirado. Lo que caducó hace
    más de una semana (`antigua`), al final: si no, a los pocos meses lo de mañana quedaba debajo de cientos."""
    hoy = date.fromisoformat(ahora[:10])
    lista = [{**dict(f), "dias": (date.fromisoformat(f["fecha_limite"]) - hoy).days} for f in conn.execute(
        "SELECT l.id, l.ingrediente_id, l.cantidad_d, l.lote, l.fecha_limite, l.fecha_tipo, i.nombre, i.unidad,"
        " r.proveedor, r.momento FROM mercancia_linea l JOIN mercancia r ON r.id = l.mercancia_id JOIN ingrediente i"
        " ON i.id = l.ingrediente_id LEFT JOIN lote_cerrado c ON c.linea_id = l.id WHERE l.aceptado = 1 AND c.linea_id"
        " IS NULL AND l.fecha_limite <= ? ORDER BY l.fecha_limite, i.nombre",
        ((hoy + timedelta(days=dias)).isoformat(),))]
    return sorted(({**p, "antigua": p["dias"] < -ANTIGUA_DIAS} for p in lista), key=lambda p: p["antigua"])


def cerrar_antiguas(conn: sqlite3.Connection, persona_id: int, ahora: str, ids: list[int]) -> int:
    """Dirección o recepción dicen de una vez que de las antiguas ya no queda nada. Solo las que han visto (`ids`), y
    solo si siguen siendo antiguas y abiertas: ninguna de estos días se cierra así."""
    abiertas = {p["id"] for p in partidas(conn, ahora) if p["antigua"]}
    if not ids or not set(ids) <= abiertas:
        raise Conflicto("Alguien ha cambiado esas partidas mientras las mirabas. No se ha apuntado nada: vuelve a"
                        " mirarlas.")
    with transaccion(conn):
        for i in sorted(set(ids)):
            cerrar_partida(conn, persona_id, ahora, i)
    return len(set(ids))


def cerrar_partida(conn: sqlite3.Connection, persona_id: int, ahora: str, linea_id: int,
                   tirado_d: int | None = None) -> None:
    """Ya no queda nada de esa partida: se gastó o, si se dice cuánto, se ha tirado el resto."""
    f = conn.execute("SELECT * FROM mercancia_linea WHERE id = ? AND aceptado = 1", (linea_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Esa partida no existe.")
    if tirado_d is not None and tirado_d > f["cantidad_d"]:
        raise DatoNoValido("No se puede tirar más de lo que llegó.")
    with transaccion(conn):
        if conn.execute("SELECT 1 FROM lote_cerrado WHERE linea_id = ?", (linea_id,)).fetchone():
            raise Conflicto("Ya estaba apuntado que no queda.")
        m = None
        if tirado_d is not None:
            pasado = f["fecha_limite"] is not None and f["fecha_limite"] < ahora[:10]
            m = tirar(conn, persona_id, ahora, "caducado" if pasado else "estropeado", tirado_d,
                      ingrediente_id=f["ingrediente_id"], nota=f"Lote {f['lote']}" if f["lote"] else None)
        conn.execute("INSERT INTO lote_cerrado (linea_id, como, merma_id, persona_id, momento) VALUES (?, ?, ?, ?, ?)",
                     (linea_id, "tirado" if m else "gastado", m, persona_id, ahora))


# ---------- mermas ----------

def tirar(conn: sqlite3.Connection, persona_id: int, ahora: str, motivo: str, cantidad_d: int,
          ingrediente_id: int | None = None, plato_id: int | None = None, nota: str | None = None) -> int:
    """Apunta lo que se tira. De un plato o una elaboración se descuentan los ingredientes de su receta."""
    if motivo not in MOTIVOS:
        raise DatoNoValido("Di por qué se tira.")
    nota = _opcional(nota, "La nota", 200)
    if motivo == "otro" and nota is None:
        raise DatoNoValido("Escribe qué ha pasado.")
    if (ingrediente_id is None) == (plato_id is None):
        raise DatoNoValido("Di qué se tira: un ingrediente o un plato.")
    if not 1 <= cantidad_d <= _TOPE:
        raise DatoNoValido("Di cuánto se tira.")
    with transaccion(conn):
        libro = carta.Libro(conn)
        if ingrediente_id is not None:
            carta._ingrediente(conn, ingrediente_id)
            gasto = {ingrediente_id: Fraction(cantidad_d)}
        else:
            carta._plato(conn, plato_id)
            gasto = libro.gasto(plato_id, cantidad_d)
            if not gasto:
                raise DatoNoValido("Ese plato no tiene receta: apunta los ingredientes.")
        costes = [_coste(libro.ing[k], c) for k, c in gasto.items()]
        if plato_id is not None and libro.a_medias(plato_id):
            costes.append(None)  # falta la receta de algo que lleva dentro: no se sabe lo que cuesta
        total = None if any(c is None for c in costes) else round(sum(costes))
        n = conn.execute("INSERT INTO merma (ingrediente_id, plato_id, cantidad_d, motivo, nota, coste_cent,"
                         " persona_id, momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                         (ingrediente_id, plato_id, cantidad_d, motivo, nota, total, persona_id, ahora)).lastrowid
        for k, c in gasto.items():
            if round(c):  # menos de media décima de gramo no se apunta
                _movimiento(conn, k, "merma", -round(c), ahora, merma_id=n)
    return n


def anular_merma(conn: sqlite3.Connection, persona_id: int, ahora: str, merma_id: int, motivo: str) -> None:
    motivo = _texto(motivo, "Por qué se anula", 3, 200)
    with transaccion(conn):
        if conn.execute("SELECT 1 FROM merma WHERE id = ?", (merma_id,)).fetchone() is None:
            raise NoEncontrado("Eso no está apuntado.")
        if conn.execute("SELECT 1 FROM merma_anulada WHERE merma_id = ?", (merma_id,)).fetchone():
            raise Conflicto("Ya estaba anulada.")
        # Si después se contó, el recuento ya puso la cifra buena: devolverlo la estropearía.
        for m in conn.execute("SELECT * FROM almacen_movimiento WHERE merma_id = ?", (merma_id,)).fetchall():
            if not conn.execute("SELECT 1 FROM almacen_movimiento WHERE ingrediente_id = ? AND tipo = 'recuento' AND"
                                " id > ?", (m["ingrediente_id"], m["id"])).fetchone():
                _movimiento(conn, m["ingrediente_id"], "merma", -m["cantidad_d"], ahora, merma_id=merma_id)
        conn.execute("INSERT INTO merma_anulada (merma_id, motivo, persona_id, momento) VALUES (?, ?, ?, ?)",
                     (merma_id, motivo, persona_id, ahora))
        # Si no se tiró, sigue en la cámara: su fecha tiene que volver a avisar.
        conn.execute("DELETE FROM lote_cerrado WHERE merma_id = ?", (merma_id,))


def mermas(conn: sqlite3.Connection, desde: str, hasta: str) -> dict:
    desde, hasta = _dia(desde, "Desde"), _dia(hasta, "Hasta")
    lista = [{**dict(f), "motivo_texto": MOTIVOS[f["motivo"]]} for f in conn.execute(
        "SELECT m.id, m.cantidad_d, m.motivo, m.nota, m.coste_cent, m.momento, IFNULL(i.nombre, l.nombre) AS que,"
        " IFNULL(i.unidad, l.unidad) AS unidad, p.nombre AS persona, a.motivo AS anulada, ap.nombre AS anulada_por"
        " FROM merma m LEFT JOIN ingrediente i ON i.id = m.ingrediente_id LEFT JOIN plato l ON l.id = m.plato_id"
        " JOIN persona p ON p.id = m.persona_id LEFT JOIN merma_anulada a ON a.merma_id = m.id LEFT JOIN persona ap"
        " ON ap.id = a.persona_id WHERE substr(m.momento, 1, 10) BETWEEN ? AND ? ORDER BY m.momento DESC, m.id DESC",
        (desde, hasta))]
    valen = [m for m in lista if m["anulada"] is None]
    por: dict[str, int] = {}
    for m in valen:
        por[m["motivo"]] = por.get(m["motivo"], 0) + (m["coste_cent"] or 0)
    return {"desde": desde, "hasta": hasta, "mermas": lista, "total_cent": sum(por.values()),
            "sin_coste": sum(1 for m in valen if m["coste_cent"] is None),
            "por_motivo": [{"motivo": MOTIVOS[k], "coste_cent": v}
                           for k, v in sorted(por.items(), key=lambda x: -x[1])]}


# ---------- recuento ----------

def contar(conn: sqlite3.Connection, persona_id: int, ahora: str, lineas: list[dict], nota: str | None = None) -> int:
    """Lo contado manda. La diferencia con lo que decía el programa queda apuntada, con su coste de ese día."""
    if not lineas:
        raise DatoNoValido("No has contado nada todavía.")
    if len({x["ingrediente_id"] for x in lineas}) != len(lineas):
        raise DatoNoValido("Hay algo contado dos veces.")
    nota = _opcional(nota, "La nota", 200)
    with transaccion(conn):
        ms, ing = _movimientos(conn), {i["id"]: i for i in carta.ingredientes(conn)}
        n = conn.execute("INSERT INTO recuento (nota, persona_id, momento) VALUES (?, ?, ?)",
                         (nota, persona_id, ahora)).lastrowid
        for x in lineas:
            i = ing.get(x["ingrediente_id"])
            if i is None:
                raise NoEncontrado("Ese ingrediente no existe.")
            if not 0 <= x["contado_d"] <= _TOPE:
                raise DatoNoValido(f"«{i['nombre']}»: revisa la cantidad.")
            suyos = ms.get(i["id"], [])
            # Sin las ventas: se cruzan al leerlo, porque pueden llegar después del recuento.
            antes = _hay(suyos, con_ventas=False)
            contado_antes = antes is not None
            habia = antes if contado_antes else sum(m["cantidad_d"] for m in suyos if m["tipo"] != "venta")
            dif = x["contado_d"] - habia
            coste = _coste(i, dif) if contado_antes else None
            _movimiento(conn, i["id"], "recuento", dif, ahora, recuento_id=n, contado_d=x["contado_d"],
                        teorico_d=habia if contado_antes else None,
                        coste_cent=round(coste) if coste is not None else None)
    return n


def recuentos(conn: sqlite3.Connection, maximo: int = 30) -> list[dict]:
    salida = []
    for r in conn.execute("SELECT r.*, p.nombre AS persona FROM recuento r JOIN persona p ON p.id = r.persona_id"
                          " ORDER BY r.id DESC LIMIT ?", (maximo,)):
        ls = [dict(f) for f in conn.execute(
            "SELECT i.nombre, i.unidad, m.contado_d, m.teorico_d, m.cantidad_d AS diferencia_d, m.coste_cent FROM"
            " almacen_movimiento m JOIN ingrediente i ON i.id = m.ingrediente_id WHERE m.recuento_id = ?"
            " ORDER BY IFNULL(m.coste_cent, 0), i.nombre", (r["id"],))]
        for x in ls:
            if x["teorico_d"] is None:
                x["diferencia_d"] = None
        salida.append({k: r[k] for k in ("id", "momento", "persona", "nota")}
                      | {"lineas": ls, "diferencia_cent": sum(x["coste_cent"] or 0 for x in ls),
                         "primero": all(x["teorico_d"] is None for x in ls)})
    return salida


# ---------- «Hoy» ----------

def hoy(conn: sqlite3.Connection, ahora: str, con_cifras: bool) -> dict:
    llegan = [{"id": p["id"], "proveedor": p["proveedor"], "para_dia": p["para_dia"], "cosas": len(p["lineas"]),
               "tarde": p["para_dia"] is not None and p["para_dia"] < ahora[:10]}
              for p in pedidos(conn, False, abiertos=True) if p["para_dia"] is None or p["para_dia"] <= ahora[:10]]
    r = {"llegan": llegan, "caducan": partidas(conn, ahora)}
    if con_cifras:
        ex = existencias(conn)
        r["bajo"] = [{k: i[k] for k in ("id", "nombre", "unidad", "hay_d", "minimo_d", "en_camino_d")} for i in ex
                     if i["estado"] == "bajo"]
        r["preparados"] = conn.execute("SELECT COUNT(*) FROM compra_pedido WHERE estado = 'preparado'").fetchone()[0]
    return r
