"""Ventas del TPV traídas de un CSV o un Excel (Hostelería, HO10): descuentan del almacén y dan el coste de verdad.

Sin conexión con ningún TPV: el dueño saca el cierre de su programa y dice qué columna es cada cosa (el lector es el
mismo de las importaciones, `importar.leer`). El primer día dice a qué plato corresponde cada nombre del TPV; después
se acuerda.

De un día solo se sabe el total, no la hora. Por eso las ventas se apuntan a las `HORA_VENTAS`: un recuento hecho antes
de esa hora es de antes de vender y uno hecho después, de después. La pantalla lo dice.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import re
import sqlite3
from datetime import date, timedelta
from fractions import Fraction

from . import almacen, carta, importar
from .db import transaccion
from .errores import Conflicto, DatoNoValido, NoEncontrado

HORA_VENTAS = "16:00:00"
MAX_DIAS = 400
MAX_CABECERA = 20  # líneas del principio en las que se buscan los títulos
MAX_UNIDADES_D = 10_000_000  # lo que admite la base de datos: un millón de raciones de un plato en un día
CAMPOS = [
    {"clave": "plato", "etiqueta": "Plato", "obligatorio": True,
     "titulos": ("plato", "articulo", "producto", "nombre", "descripcion", "concepto", "item")},
    {"clave": "unidades", "etiqueta": "Unidades vendidas", "obligatorio": True,
     "titulos": ("unidades", "uds", "ud", "cantidad", "cant", "vendidos", "vendidas", "numero", "qty")},
    {"clave": "fecha", "etiqueta": "Día", "obligatorio": False,
     "titulos": ("fecha", "dia", "fecha cierre", "fecha venta", "jornada")},
    {"clave": "importe", "etiqueta": "Importe, con IVA", "obligatorio": False,
     "titulos": ("importe", "total", "venta", "ventas", "importe total", "total con iva", "pvp total")},
]
_TOTALES = re.compile(r"(suma )?(sub)?total(es)?( general| del dia| ventas"
                      r"| (de )?(la )?(familia|grupo|seccion|categoria).*)?")


def _columnas(titulos: list[str]) -> dict[str, int]:
    normal = [importar.normaliza(t) for t in titulos]
    columnas: dict[str, int] = {}
    for c in CAMPOS:
        for t in c["titulos"]:
            if t in normal and normal.index(t) not in columnas.values():
                columnas[c["clave"]] = normal.index(t)
                break
    return columnas


def _cabecera(filas: list[list[str]]) -> int:
    """Fila de los títulos. Muchos cierres llevan encima el nombre del local y la fecha: esas líneas no son ventas."""
    for i, f in enumerate(filas[:MAX_CABECERA]):
        if {"plato", "unidades"} <= _columnas(f).keys():
            return i
    return 0


def analizar(contenido_base64: str, nombre: str, hoja: str | None = None) -> dict:
    a = importar.leer(contenido_base64, nombre, hoja)
    filas = a["filas"][_cabecera(a["filas"]):]
    return {"hojas": a["hojas"], "hoja": a["hoja"], "titulos": filas[0], "muestra": filas[1:5],
            "filas": len(filas) - 1, "columnas": _columnas(filas[0]),
            "campos": [{k: c[k] for k in ("clave", "etiqueta", "obligatorio")} for c in CAMPOS]}


def _punto_decimal(unidades: list[str], importes: list[str]) -> tuple[bool, bool]:
    """Si el punto de esas columnas son decimales y no millares. Hay TPV que sacan siempre tres decimales («2.000»,
    «1.500», «0.500»): leído como millares, una ración y media descontaba del almacén mil quinientas."""
    def limpia(textos):
        return [x for x in (re.sub(r"[^\d.,-]", "", t) for t in textos) if x]

    u, e = limpia(unidades), limpia(importes)
    # Mil raciones justas de un plato en un día no las vende nadie: «12.000» son doce, y las demás van igual.
    en_unidades = (importar.punto_decimal(u) or any(re.fullmatch(r"-?\d+\.000", t) for t in u)
                   or (bool(u) and all(re.fullmatch(r"-?\d+\.\d{3}", t) for t in u)))
    return en_unidades, importar.punto_decimal(e) or (en_unidades and not any("," in t for t in e))


def _signo_delante(texto: str) -> str:
    """Algunos TPV escriben la devolución con el signo detrás: «11,00-»."""
    t = texto.strip()
    return f"-{t[:-1].strip()}" if re.fullmatch(r"\d[\d.,]*\s*(€\s*)?[-−]", t) else t


def _unidades(texto: str) -> int:
    t = re.sub(r"(?i)(uds?|unidades|raciones)\.?$", "", _signo_delante(texto).replace(" ", ""))
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", t) and not re.fullmatch(r"-?\d+\.0+", t):
        t = t.replace(".", "")  # 1.234 son mil doscientas treinta y cuatro raciones
    try:
        return round(float(t.replace(",", ".")) * 10)
    except (ValueError, OverflowError):
        raise DatoNoValido(f"«{texto}» no es una cantidad") from None


def _importe(texto: str) -> int | None:
    t = _signo_delante(texto or "")
    if not t:
        return None
    return -(importar.centimos(t[1:], "Importe") or 0) if t[:1] in "-−" else importar.centimos(t, "Importe", 10**9)


def _lee(conn: sqlite3.Connection, ahora: str, datos: dict) -> dict:
    """El archivo, sumado por día y plato, con lo que falta por decir y lo que no se entiende."""
    col = datos["columnas"]
    if "plato" not in col or "unidades" not in col:
        raise DatoNoValido("Di qué columna es el plato y cuál las unidades.")
    filas = importar.leer(datos["contenido_base64"], datos["nombre"], datos.get("hoja"))["filas"]
    primera = 0
    if datos.get("con_titulos", True):
        primera = _cabecera(filas) + 1
        filas = filas[primera:]
    dia_unico = None
    if "fecha" not in col:
        if not datos.get("dia"):
            raise DatoNoValido("El archivo no trae el día: di de qué día es el cierre.")
        dia_unico = importar.fecha(datos["dia"], "Día")
    sumas: dict[tuple[str, str], list] = {}
    errores, totales, sin_datos, con_importe = [], 0, [], "importe" in col
    celdas = [{k: f[i].strip() if i < len(f) else "" for k, i in col.items()} for f in filas]
    con_punto = _punto_decimal([c["unidades"] for c in celdas], [c.get("importe", "") for c in celdas])
    for n, c in enumerate(celdas, primera + 1):
        clave = importar.normaliza(c["plato"])
        if _TOTALES.fullmatch(clave) or (not clave and c["unidades"]):
            totales += 1  # la fila del total: sumarla sería contar todo dos veces
            continue
        if not clave:
            continue
        if not c["unidades"] and not c.get("importe"):
            sin_datos.append(c["plato"])  # el título de una familia («ENTRANTES»): se dice, por si no lo es
            continue
        try:
            u = _unidades(importar.con_coma(c["unidades"]) if con_punto[0] else c["unidades"])
            dia = dia_unico or importar.fecha(c["fecha"], "Día")
            if dia is None:
                raise DatoNoValido("falta el día")
            if dia > ahora[:10]:
                raise DatoNoValido("ese día todavía no ha llegado")
            if abs(u) > MAX_UNIDADES_D:
                raise DatoNoValido("son demasiadas unidades: mira si esa columna es la de las unidades")
            importe = c.get("importe", "")
            euros = _importe(importar.con_coma(importe) if con_punto[1] else importe) if con_importe else None
        except DatoNoValido as e:
            errores.append({"fila": n, "texto": f"{c['plato']}: {e}"})
            continue
        s = sumas.setdefault((dia, clave), [c["plato"], 0, 0 if con_importe else None])
        s[1] += u
        # Si una fila no dice lo cobrado, la suma quedaría corta y el coste parecería más alto: mejor sin importe.
        s[2] = None if s[2] is None or (euros is None and u) else s[2] + (euros or 0)
    for (dia, _clave), s in sumas.items():
        if s[1] < 0:
            errores.append({"fila": None, "texto": f"{s[0]}, el {date.fromisoformat(dia):%d/%m/%Y}: hay más"
                                                   " devoluciones que ventas"})
        elif s[1] > MAX_UNIDADES_D:
            errores.append({"fila": None, "texto": f"{s[0]}, el {date.fromisoformat(dia):%d/%m/%Y}: son demasiadas"
                                                   " unidades"})
    dias = sorted({d for d, _ in sumas})
    if len(dias) > MAX_DIAS:
        raise DatoNoValido("El archivo trae más de un año: pártelo.")
    return {"sumas": sumas, "errores": errores, "dias": dias, "totales": totales, "sin_datos": sin_datos}


def _nombres(conn: sqlite3.Connection, claves: dict[str, str]) -> tuple[dict[str, int | None], dict[str, int | None]]:
    """Lo que ya se sabe de cada nombre del TPV y, de lo demás, a qué plato se parece (alguien lo confirma)."""
    platos = {f["id"]: f["nombre"] for f in conn.execute("SELECT id, nombre FROM plato WHERE tipo = 'plato'")}
    por_nombre = {importar.normaliza(n): i for i, n in platos.items()}
    dichos = {f["clave"]: f["plato_id"] for f in conn.execute("SELECT clave, plato_id FROM venta_nombre")}
    sabidos: dict[str, int | None] = {}
    parecidos: dict[str, int | None] = {}
    for clave in claves:
        if clave in dichos:
            sabidos[clave] = dichos[clave]
        elif clave in por_nombre:
            sabidos[clave] = por_nombre[clave]
        else:
            m = difflib.get_close_matches(clave, por_nombre, 1, 0.62)
            parecidos[clave] = por_nombre[m[0]] if m else None
    return sabidos, parecidos


def _dias_ya(conn: sqlite3.Connection, dias: list[str]) -> list[str]:
    ya = {f[0] for f in conn.execute("SELECT DISTINCT v.fecha FROM venta_dia v LEFT JOIN venta_archivo_deshecho d ON"
                                     " d.archivo_id = v.archivo_id WHERE d.archivo_id IS NULL")}
    return [d for d in dias if d in ya]


def vista(conn: sqlite3.Connection, ahora: str, datos: dict) -> dict:
    """Lo que entraría, sin guardar nada."""
    r = _lee(conn, ahora, datos)
    claves = {c: s[0] for (_d, c), s in r["sumas"].items()}
    sabidos, parecidos = _nombres(conn, claves)
    libro = carta.Libro(conn)
    unidades: dict[str, int] = {}
    for (_d, c), s in r["sumas"].items():
        unidades[c] = unidades.get(c, 0) + s[1]
    importes = [s[2] for s in r["sumas"].values() if s[2] is not None]
    return {"dias": r["dias"], "dias_ya": _dias_ya(conn, r["dias"]), "errores": r["errores"][:50],
            "n_errores": len(r["errores"]), "totales": r["totales"],
            "sin_datos": list(dict.fromkeys(x[:60] for x in r["sin_datos"]))[:12], "n_sin_datos": len(r["sin_datos"]),
            "importe_cent": sum(importes) if importes else None, "raciones_d": sum(unidades.values()),
            "nombres": [{"clave": c, "nombre": n, "unidades_d": unidades[c], "sabido": c in sabidos,
                         "plato_id": sabidos.get(c, parecidos.get(c)),
                         "sin_receta": c in sabidos and sabidos[c] is not None and libro.a_medias(sabidos[c])}
                        for c, n in sorted(claves.items(), key=lambda x: (x[0] in sabidos, -unidades[x[0]]))],
            "platos": [{"id": p["id"], "nombre": p["nombre"]} for p in sorted(
                libro.platos.values(), key=lambda p: p["nombre"].casefold()) if p["tipo"] == "plato"]}


def traer(conn: sqlite3.Connection, persona_id: int, ahora: str, datos: dict, nombres: dict[str, int | None]) -> dict:
    """Guarda el archivo: cada día una sola vez y con todos los nombres dichos. O entra entero o no entra nada."""
    r = _lee(conn, ahora, datos)
    if r["errores"]:
        raise DatoNoValido(f"Hay {len(r['errores'])} filas que no se entienden: arréglalas en el archivo. La primera:"
                           f" {r['errores'][0]['texto']}.")
    if not r["sumas"]:
        raise DatoNoValido("El archivo no trae ninguna venta.")
    with transaccion(conn):
        ya = _dias_ya(conn, r["dias"])
        if ya:
            raise Conflicto("Ya están las ventas del " + ", ".join(f"{date.fromisoformat(d):%d/%m}" for d in ya[:6])
                            + (f" y {len(ya) - 6} días más" if len(ya) > 6 else "") + ". Deshaz antes ese archivo.")
        claves = {c: s[0] for (_d, c), s in r["sumas"].items()}
        sabidos, _ = _nombres(conn, claves)
        libro = carta.Libro(conn)
        for c, p in nombres.items():
            if c not in claves:
                continue
            if p is not None and (p not in libro.platos or libro.platos[p]["tipo"] != "plato"):
                raise NoEncontrado("Ese plato no existe.")
            sabidos[c] = p
            conn.execute("INSERT INTO venta_nombre (clave, plato_id, persona_id, momento) VALUES (?, ?, ?, ?) ON"
                         " CONFLICT (clave) DO UPDATE SET plato_id = excluded.plato_id, persona_id ="
                         " excluded.persona_id, momento = excluded.momento", (c, p, persona_id, ahora))
        faltan = [n for c, n in claves.items() if c not in sabidos]
        if faltan:
            raise DatoNoValido(f"Falta decir qué es: {', '.join(faltan[:5])}"
                               + (f" y {len(faltan) - 5} más" if len(faltan) > 5 else "") + ".")
        huella = hashlib.sha256(datos["contenido_base64"].encode()).hexdigest()
        a = conn.execute("INSERT INTO venta_archivo (nombre, huella, persona_id, momento) VALUES (?, ?, ?, ?)",
                         (datos["nombre"][:200], huella, persona_id, ahora)).lastrowid
        gasto: dict[tuple[str, int], Fraction] = {}
        sin_receta = set()
        for (dia, c), (nombre, u, euros) in sorted(r["sumas"].items()):
            p = sabidos[c]
            conn.execute("INSERT INTO venta_dia (archivo_id, fecha, nombre, plato_id, unidades_d, importe_cent)"
                         " VALUES (?, ?, ?, ?, ?, ?)", (a, dia, nombre[:120], p, u, euros))
            if p is None:
                continue
            suyo = libro.gasto(p, u)
            if u and libro.a_medias(p):
                sin_receta.add(libro.platos[p]["nombre"])
            for k, x in suyo.items():
                gasto[dia, k] = gasto.get((dia, k), Fraction(0)) + x
        for (dia, k), x in sorted(gasto.items()):
            if round(x):
                almacen._movimiento(conn, k, "venta", -round(x), f"{dia}T{HORA_VENTAS}", venta_archivo_id=a)
    return {"id": a, "dias": len(r["dias"]), "sin_receta": sorted(sin_receta)}


def deshacer(conn: sqlite3.Connection, persona_id: int, ahora: str, archivo_id: int) -> None:
    with transaccion(conn):
        if conn.execute("SELECT 1 FROM venta_archivo WHERE id = ?", (archivo_id,)).fetchone() is None:
            raise NoEncontrado("Ese archivo no existe.")
        if conn.execute("SELECT 1 FROM venta_archivo_deshecho WHERE archivo_id = ?", (archivo_id,)).fetchone():
            raise Conflicto("Ya estaba deshecho.")
        for m in conn.execute("SELECT * FROM almacen_movimiento WHERE venta_archivo_id = ?", (archivo_id,)).fetchall():
            almacen._movimiento(conn, m["ingrediente_id"], "venta", -m["cantidad_d"], m["momento"],
                                venta_archivo_id=archivo_id)
        conn.execute("INSERT INTO venta_archivo_deshecho (archivo_id, persona_id, momento) VALUES (?, ?, ?)",
                     (archivo_id, persona_id, ahora))


def archivos(conn: sqlite3.Connection) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT a.id, a.nombre, a.momento, p.nombre AS persona, MIN(v.fecha) AS desde, MAX(v.fecha) AS hasta,"
        " COUNT(DISTINCT v.fecha) AS dias, SUM(v.importe_cent) AS importe_cent, SUM(v.unidades_d) AS unidades_d,"
        " d.momento AS deshecho_en FROM venta_archivo a JOIN persona p ON p.id = a.persona_id JOIN venta_dia v ON"
        " v.archivo_id = a.id LEFT JOIN venta_archivo_deshecho d ON d.archivo_id = a.id GROUP BY a.id ORDER BY a.id"
        " DESC LIMIT 60")]


# ---------- el coste de verdad ----------

def _precio_en(conn: sqlite3.Connection, ingrediente_id: int, dia: str) -> Fraction | None:
    f = conn.execute("SELECT precio_cent, cantidad_d FROM ingrediente_precio WHERE ingrediente_id = ? ORDER BY"
                     " fecha <= ? DESC, CASE WHEN fecha <= ? THEN fecha END DESC, fecha, id DESC LIMIT 1",
                     (ingrediente_id, dia, dia)).fetchone()
    return Fraction(f["precio_cent"], f["cantidad_d"]) if f else None


def periodos(conn: sqlite3.Connection, maximo: int = 8) -> list[dict]:
    """Entre un recuento y el siguiente: lo que salió de verdad, lo que dicen las recetas de lo vendido, lo que se tiró
    y lo que queda sin explicar. Con los precios que había el día del recuento."""
    iva = carta.ajustes(conn)["iva_bp"]
    nombres = {f["id"]: (f["nombre"], f["unidad"]) for f in conn.execute("SELECT id, nombre, unidad FROM ingrediente")}
    ms = almacen._movimientos(conn)
    por_recuento: dict[int, list[tuple]] = {}
    for ing, suyos in ms.items():
        antes = None
        for m in suyos:
            if m["tipo"] != "recuento":
                continue
            if antes is not None:
                por_recuento.setdefault(m["recuento_id"], []).append((ing, antes, m, suyos))
            antes = m
    con_ventas = {f[0] for f in conn.execute(
        "SELECT DISTINCT v.fecha FROM venta_dia v LEFT JOIN venta_archivo_deshecho d ON d.archivo_id = v.archivo_id"
        " WHERE d.archivo_id IS NULL")}
    anuladas = {f[0] for f in conn.execute("SELECT merma_id FROM merma_anulada")}
    libro = carta.Libro(conn)
    salida = []
    for rid in sorted(por_recuento, reverse=True)[:maximo]:
        lineas, sumas, sin_precio = [], {"salio": Fraction(0), "receta": Fraction(0), "tirado": Fraction(0)}, []
        desde = min(a["momento"] for _i, a, _m, _s in por_recuento[rid])
        hasta = max(m["momento"] for _i, _a, m, _s in por_recuento[rid])
        for ing, a, m, suyos in por_recuento[rid]:
            entro = sum(x["cantidad_d"] for x in suyos if x["tipo"] == "recepcion" and a["id"] < x["id"] < m["id"])
            tirado = -sum(x["cantidad_d"] for x in suyos if x["tipo"] == "merma" and a["id"] < x["id"] < m["id"]
                          and x["merma_id"] not in anuladas)
            receta = -sum(x["cantidad_d"] for x in suyos if x["tipo"] == "venta" and a["momento"] < x["momento"]
                          <= m["momento"])
            salio = a["contado_d"] + entro - m["contado_d"]
            p = _precio_en(conn, ing, m["momento"][:10])
            if p is None:
                sin_precio.append(nombres[ing][0])
                continue
            for k, v in (("salio", salio), ("receta", receta), ("tirado", tirado)):
                sumas[k] += v * p
            resto = salio - receta - tirado
            lineas.append({"nombre": nombres[ing][0], "unidad": nombres[ing][1], "salio_d": salio, "receta_d": receta,
                           "tirado_d": tirado, "resto_d": resto, "resto_cent": round(resto * p)})
        d, dias = date.fromisoformat(desde[:10]), []
        while d <= date.fromisoformat(hasta[:10]):
            if desde < f"{d}T{HORA_VENTAS}" <= hasta:
                dias.append(d.isoformat())
            d += timedelta(days=1)
        faltan = [x for x in dias if x not in con_ventas]
        # Solo lo cobrado por los platos: con las bebidas dentro, la comida parecería más barata de lo que es.
        importe = conn.execute(
            "SELECT SUM(v.importe_cent), COUNT(*) - COUNT(v.importe_cent) FROM venta_dia v LEFT JOIN"
            " venta_archivo_deshecho d ON d.archivo_id = v.archivo_id WHERE d.archivo_id IS NULL AND"
            " v.plato_id IS NOT NULL AND v.fecha IN"
            " (SELECT value FROM json_each(?))", (json.dumps(dias),)).fetchone()
        # Lo que se ha vendido tiene que estar contado al principio y al final, y con precio. Si solo se cuenta la
        # carne, o cada cosa desde un día distinto, dividir entre todas las ventas daría una cocina baratísima.
        comparados = {ing for ing, a, _m, _s in por_recuento[rid] if a["momento"] == desde}
        gastado: dict[int, int] = {}
        for ing, suyos in ms.items():
            for x in suyos:
                if x["tipo"] == "venta" and desde < x["momento"] <= hasta:
                    gastado[ing] = gastado.get(ing, 0) - x["cantidad_d"]
        sin_comparar = sorted(nombres[i][0] for i in {k for k, v in gastado.items() if v} - comparados)
        sin_receta = sorted({libro.platos[f[0]]["nombre"] for f in conn.execute(
            "SELECT DISTINCT v.plato_id FROM venta_dia v LEFT JOIN venta_archivo_deshecho d ON d.archivo_id ="
            " v.archivo_id WHERE d.archivo_id IS NULL AND v.plato_id IS NOT NULL AND v.unidades_d > 0 AND v.fecha IN"
            " (SELECT value FROM json_each(?))", (json.dumps(dias),)) if libro.a_medias(f[0])})
        distintos = any(a["momento"] != desde for _i, a, _m, _s in por_recuento[rid])
        entero = not faltan and not sin_comparar and not sin_precio and not distintos
        completo = importe[0] and not importe[1] and iva is not None
        ventas = Fraction(importe[0] * 10000, 10000 + iva) if completo else None
        r = {"recuento_id": rid, "desde": desde, "hasta": hasta, "dias": len(dias), "dias_sin_ventas": faltan,
             "sin_precio": sin_precio, "sin_comparar": sin_comparar, "sin_receta": sin_receta,
             "distintos": distintos, "hay_ventas": len(faltan) < len(dias),
             **{f"{k}_cent": round(v) for k, v in sumas.items()},
             "resto_cent": round(sumas["salio"] - sumas["receta"] - sumas["tirado"]),
             "ventas_cent": round(ventas) if ventas else None,
             # Con un día sin traer o algo sin contar, el porcentaje no sería el de verdad: mejor ninguno.
             "real_bp": round(sumas["salio"] / ventas * 10000) if ventas and entero else None,
             "receta_bp": round(sumas["receta"] / ventas * 10000) if ventas and entero and not sin_receta else None,
             "lineas": sorted(lineas, key=lambda x: -abs(x["resto_cent"]))}
        salida.append(r)
    return salida


def pendientes(conn: sqlite3.Connection, ahora: str) -> int:
    """Días de la última semana sin traer, si el local ya trae sus ventas."""
    u = conn.execute("SELECT MAX(v.fecha) FROM venta_dia v LEFT JOIN venta_archivo_deshecho d ON d.archivo_id ="
                     " v.archivo_id WHERE d.archivo_id IS NULL").fetchone()[0]
    if u is None:
        return 0
    return max(0, (date.fromisoformat(ahora[:10]) - date.fromisoformat(u)).days - 1)
