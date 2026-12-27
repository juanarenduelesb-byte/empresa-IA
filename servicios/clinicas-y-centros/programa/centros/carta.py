"""Carta con alérgenos y coste por plato (Hostelería, HO1 a HO7).

Normas leídas el 13/12/2026 y copiadas en `servicios/hosteleria/normativa.md`:
- Reglamento (UE) 1169/2011, art. 9.1.c, 9.2 y anexo II (los 14 puntos, con sus excepciones).
- RD 126/2015, art. 4.1.b (qué hay que decir), 6.5.a (de palabra, si hay un registro en el local), 6.5.b (el cartel) y
  10 (en castellano).
- Ley 1/2025, art. 8 (llevarse lo que no se ha comido).

Reglas que no se pueden saltar: un ingrediente sin revisar no sale nunca como «sin alérgenos», ni una elaboración sin
receta; un plato hereda lo que llevan sus ingredientes y no se puede quitar en el plato (se corrige en el ingrediente);
y cada cambio que se ve en la carta deja una versión.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from fractions import Fraction

from . import visto
from .db import transaccion
from .errores import Conflicto, DatoNoValido, NoEncontrado

CEREALES = ("trigo", "espelta", "trigo khorasan", "centeno", "cebada", "avena")
FRUTOS = ("almendras", "avellanas", "nueces", "anacardos", "pacanas", "nueces de Brasil", "pistachos",
          "nueces macadamia")
# (código del anexo II, nombre en la carta, cuáles hay que decir, excepciones del anexo)
ALERGENOS: dict[int, dict] = {
    1: {"nombre": "Cereales con gluten", "cuales": CEREALES,
        "salvo": "Salvo jarabes de glucosa y maltodextrinas a base de trigo, jarabes de glucosa a base de cebada y"
                 " cereales para destilados alcohólicos."},
    2: {"nombre": "Crustáceos"},
    3: {"nombre": "Huevos"},
    4: {"nombre": "Pescado", "salvo": "Salvo gelatina de pescado como soporte de vitaminas o carotenoides, y gelatina"
                                      " o ictiocola para clarificar cerveza y vino."},
    5: {"nombre": "Cacahuetes"},
    6: {"nombre": "Soja", "salvo": "Salvo aceite y grasa de semilla de soja totalmente refinados, tocoferoles"
                                   " naturales, fitosteroles y ésteres de fitostanol de soja."},
    7: {"nombre": "Leche", "salvo": "Incluida la lactosa. Salvo lactosuero para destilados alcohólicos y lactitol."},
    8: {"nombre": "Frutos de cáscara", "cuales": FRUTOS, "salvo": "Salvo los usados para destilados alcohólicos."},
    9: {"nombre": "Apio"},
    10: {"nombre": "Mostaza", "salvo": "Salvo ácido behénico de gran pureza para los emulgentes E470a, E471 y E477."},
    11: {"nombre": "Sésamo"},
    12: {"nombre": "Sulfitos", "salvo": "A partir de 10 mg por kilo o litro. Lo dice la ficha del proveedor."},
    13: {"nombre": "Altramuces"},
    14: {"nombre": "Moluscos"},
}
UNIDADES = {"g": "g", "ml": "ml", "ud": "ud"}
AVISO_ALERGENOS = ("La información sobre los alérgenos de nuestros platos está a tu disposición. Pregunta a nuestro"
                   " personal.")
AVISO_LLEVAR = "Si te sobra comida, puedes llevártela sin pagar nada más. Pídenos un envase."


def tabla() -> list[dict]:
    return [{"codigo": k, "nombre": v["nombre"], "cuales": list(v.get("cuales", ())), "salvo": v.get("salvo")}
            for k, v in ALERGENOS.items()]


def _euros(cent: int) -> str:
    return f"{cent // 100},{cent % 100:02d} €"


def _texto(t: str | None, que: str, minimo: int, maximo: int) -> str:
    t = " ".join((t or "").split())
    if not minimo <= len(t) <= maximo:
        raise DatoNoValido(f"{que}: escribe entre {minimo} y {maximo} letras.")
    return t


# ---------- ingredientes ----------

def _ingrediente(conn: sqlite3.Connection, ingrediente_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM ingrediente WHERE id = ?", (ingrediente_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Ese ingrediente no existe.")
    return f


def _nombre_libre(conn: sqlite3.Connection, tabla_: str, nombre: str, propio: int | None = None) -> None:
    # COLLATE NOCASE solo entiende la A a la Z: con tildes y eñes hay que comparar aquí.
    for f in conn.execute(f"SELECT id, nombre FROM {tabla_}"):  # noqa: S608 (nombre de tabla fijo)
        if f["nombre"].casefold() == nombre.casefold() and f["id"] != propio:
            raise Conflicto(f"Ya hay algo que se llama «{f['nombre']}».")


def crear_ingrediente(conn: sqlite3.Connection, persona_id: int, ahora: str, nombre: str, unidad: str) -> int:
    nombre = _texto(nombre, "El nombre", 2, 80)
    if unidad not in UNIDADES:
        raise DatoNoValido("La unidad es gramos, mililitros o unidades.")
    with transaccion(conn):
        _nombre_libre(conn, "ingrediente", nombre)
        return conn.execute("INSERT INTO ingrediente (nombre, unidad, creado_por, creado_en) VALUES (?, ?, ?, ?)",
                            (nombre, unidad, persona_id, ahora)).lastrowid


def huella_ingrediente(conn: sqlite3.Connection, ingrediente_id: int) -> str:
    """Lo que lleva y quién lo miró: si llega otro producto mientras alguien revisa la etiqueta del de antes, cambia."""
    f = _ingrediente(conn, ingrediente_id)
    return visto.huella(f["revisado_por"], f["revisado_en"], [tuple(a) for a in conn.execute(
        "SELECT codigo, tipo, detalle FROM ingrediente_alergeno WHERE ingrediente_id = ? ORDER BY codigo",
        (ingrediente_id,))])


def poner_alergenos(conn: sqlite3.Connection, persona_id: int, ahora: str, ingrediente_id: int,
                    lista: list[dict], huella_vista: str | None = None) -> None:
    """Lo que lleva un ingrediente, mirando su ficha o su etiqueta. Una lista vacía quiere decir «revisado: ninguno»."""
    f = _ingrediente(conn, ingrediente_id)
    visto.comprobar(huella_vista, huella_ingrediente(conn, ingrediente_id), "los alérgenos de este ingrediente")
    vistos: set[int] = set()
    filas = []
    for a in lista:
        c = a["codigo"]
        if c not in ALERGENOS:
            raise DatoNoValido("Ese alérgeno no está en el anexo II.")
        if c in vistos:
            raise DatoNoValido(f"«{ALERGENOS[c]['nombre']}» está dos veces.")
        vistos.add(c)
        tipo = a.get("tipo") or "contiene"
        if tipo not in ("contiene", "puede"):
            raise DatoNoValido("Di si lo contiene o si puede contenerlo.")
        cuales = [x for x in ALERGENOS[c].get("cuales", ()) if x in (a.get("cuales") or [])]
        if len(cuales) != len(set(a.get("cuales") or [])):
            raise DatoNoValido(f"«{ALERGENOS[c]['nombre']}»: hay un tipo que no está en el anexo II.")
        if ALERGENOS[c].get("cuales") and not cuales:
            raise DatoNoValido(f"«{ALERGENOS[c]['nombre']}»: di cuál ({', '.join(ALERGENOS[c]['cuales'])}). La norma"
                               " los nombra uno a uno.")
        filas.append((ingrediente_id, c, tipo, ", ".join(cuales) or None))
    with transaccion(conn):
        conn.execute("DELETE FROM ingrediente_alergeno WHERE ingrediente_id = ?", (ingrediente_id,))
        conn.executemany("INSERT INTO ingrediente_alergeno (ingrediente_id, codigo, tipo, detalle) VALUES (?, ?, ?, ?)",
                         filas)
        conn.execute("UPDATE ingrediente SET revisado_por = ?, revisado_en = ? WHERE id = ?",
                     (persona_id, ahora, ingrediente_id))
        _versiona(conn, persona_id, ahora, f"Alérgenos de {f['nombre']}")


def poner_precio(conn: sqlite3.Connection, persona_id: int, ahora: str, ingrediente_id: int, proveedor: str,
                 formato: str, cantidad_d: int, precio_cent: int, fecha: str) -> dict:
    """Apunta un precio de compra. Si cambia el proveedor, los alérgenos hay que volver a mirarlos: es otro producto."""
    f = _ingrediente(conn, ingrediente_id)
    proveedor, formato = _texto(proveedor, "El proveedor", 2, 80), _texto(formato, "El formato", 1, 60)
    if not 1 <= cantidad_d <= 100_000_000 or not 0 <= precio_cent <= 10_000_000:
        raise DatoNoValido("Revisa la cantidad y el precio.")
    if fecha > ahora[:10]:
        raise DatoNoValido("La fecha de la compra no puede ser de mañana en adelante.")
    with transaccion(conn):
        antes = ultimo_proveedor(conn, ingrediente_id)
        conn.execute("INSERT INTO ingrediente_precio (ingrediente_id, proveedor, formato, cantidad_d, precio_cent,"
                     " fecha, persona_id, momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                     (ingrediente_id, proveedor, formato, cantidad_d, precio_cent, fecha, persona_id, ahora))
        nuevo = ultimo_proveedor(conn, ingrediente_id)
        otro = antes is not None and nuevo.casefold() != antes.casefold() and f["revisado_en"] is not None
        if otro:
            volver_a_revisar(conn, persona_id, ahora, ingrediente_id, f"{f['nombre']} cambia de proveedor")
    return {"revisar": otro}


def volver_a_revisar(conn: sqlite3.Connection, persona_id: int, ahora: str, ingrediente_id: int, que: str) -> None:
    """Ha llegado otro producto: hasta que alguien mire su etiqueta, el ingrediente está sin revisar."""
    conn.execute("UPDATE ingrediente SET revisado_por = NULL, revisado_en = NULL WHERE id = ?", (ingrediente_id,))
    _versiona(conn, persona_id, ahora, f"{que}: hay que revisar sus alérgenos")


def ultimo_proveedor(conn: sqlite3.Connection, ingrediente_id: int) -> str | None:
    """De quién es lo último que ha entrado, sea por un precio de compra o por una recepción aceptada (HO9)."""
    f = conn.execute(
        "SELECT proveedor FROM (SELECT proveedor, fecha AS dia, momento, id FROM ingrediente_precio WHERE"
        " ingrediente_id = ?1 UNION ALL SELECT r.proveedor, substr(r.momento, 1, 10), r.momento, r.id FROM mercancia r"
        " JOIN mercancia_linea l ON l.mercancia_id = r.id WHERE l.ingrediente_id = ?1 AND l.aceptado = 1)"
        " ORDER BY dia DESC, momento DESC, id DESC LIMIT 1", (ingrediente_id,)).fetchone()
    return f["proveedor"] if f else None


def precio(conn: sqlite3.Connection, ingrediente_id: int) -> dict | None:
    f = conn.execute("SELECT * FROM ingrediente_precio WHERE ingrediente_id = ? ORDER BY fecha DESC, id DESC LIMIT 1",
                     (ingrediente_id,)).fetchone()
    return dict(f) if f else None


def cambiar_ingrediente(conn: sqlite3.Connection, persona_id: int, ahora: str, ingrediente_id: int,
                        nombre: str | None = None, activo: bool | None = None) -> None:
    f = _ingrediente(conn, ingrediente_id)
    with transaccion(conn):
        if nombre is not None:
            nombre = _texto(nombre, "El nombre", 2, 80)
            _nombre_libre(conn, "ingrediente", nombre, ingrediente_id)
            conn.execute("UPDATE ingrediente SET nombre = ? WHERE id = ?", (nombre, ingrediente_id))
        if activo is not None:
            usos = _donde(conn, ingrediente_id)
            if not activo and usos:
                raise Conflicto(f"Está en {', '.join(usos[:4])}: cambia antes esas recetas.")
            conn.execute("UPDATE ingrediente SET activo = ? WHERE id = ?", (int(activo), ingrediente_id))
        _versiona(conn, persona_id, ahora, f"{f['nombre']} pasa a llamarse {nombre}" if nombre else f["nombre"])


def _donde(conn: sqlite3.Connection, ingrediente_id: int) -> list[str]:
    return [x["nombre"] for x in conn.execute(
        "SELECT DISTINCT p.nombre FROM plato_linea l JOIN plato p ON p.id = l.plato_id WHERE l.ingrediente_id = ?"
        " AND p.activo = 1 ORDER BY p.nombre", (ingrediente_id,))]


def ingredientes(conn: sqlite3.Connection) -> list[dict]:
    ale: dict[int, list[dict]] = {}
    for a in conn.execute("SELECT * FROM ingrediente_alergeno ORDER BY codigo"):
        ale.setdefault(a["ingrediente_id"], []).append(
            {"codigo": a["codigo"], "nombre": ALERGENOS[a["codigo"]]["nombre"], "tipo": a["tipo"],
             "cuales": a["detalle"].split(", ") if a["detalle"] else []})
    precios: dict[int, list[dict]] = {}
    for p in conn.execute("SELECT * FROM ingrediente_precio ORDER BY fecha DESC, id DESC"):
        precios.setdefault(p["ingrediente_id"], []).append(dict(p))
    salida = []
    for f in conn.execute("SELECT i.*, r.nombre AS revisado_nombre FROM ingrediente i LEFT JOIN persona r"
                          " ON r.id = i.revisado_por ORDER BY i.nombre COLLATE NOCASE"):
        ps = precios.get(f["id"], [])
        subida = None
        if len(ps) > 1:
            a, b = (Fraction(x["precio_cent"], x["cantidad_d"]) for x in ps[:2])
            subida = round((a - b) / b * 10000) if b else None
        salida.append({"id": f["id"], "nombre": f["nombre"], "unidad": f["unidad"], "activo": bool(f["activo"]),
                       "revisado_en": f["revisado_en"], "revisado_por": f["revisado_nombre"],
                       "alergenos": ale.get(f["id"], []) if f["revisado_en"] else [],
                       "antes": ale.get(f["id"], []) if not f["revisado_en"] else [],
                       "precio": ps[0] if ps else None, "precios": ps[:8], "subida_bp": subida,
                       "en": _donde(conn, f["id"]), "huella": huella_ingrediente(conn, f["id"])})
    return salida


# ---------- recetas ----------

class Libro:
    """Las recetas leídas una vez, para sacar alérgenos y costes sin volver a la base por cada plato."""

    def __init__(self, conn: sqlite3.Connection):
        self.platos = {f["id"]: dict(f) for f in conn.execute("SELECT * FROM plato")}
        self.ing = {f["id"]: f for f in ingredientes(conn)}
        self.lineas: dict[int, list[dict]] = {}
        for ln in conn.execute("SELECT * FROM plato_linea ORDER BY id"):
            self.lineas.setdefault(ln["plato_id"], []).append(dict(ln))
        self.puede: dict[int, list[dict]] = {}
        for p in conn.execute("SELECT * FROM plato_puede ORDER BY codigo"):
            self.puede.setdefault(p["plato_id"], []).append(dict(p))

    def alergenos(self, plato_id: int) -> dict:
        """Lo que lleva (con de qué ingrediente viene), lo que puede llevar y lo que falta por revisar."""
        lleva: dict[int, dict] = {}
        puede: dict[int, dict] = {}
        faltan: list[str] = []

        def baja(pid: int, camino: tuple[int, ...]) -> None:
            if pid in camino:  # no puede pasar: se comprueba al guardar
                raise DatoNoValido("Una receta no puede llevarse a sí misma.")
            if camino and not self.lineas.get(pid):  # una elaboración vacía no está limpia: no se sabe qué lleva
                faltan.append(self.sin_receta(pid))
            for x in self.puede.get(pid, []):
                puede.setdefault(x["codigo"], {"motivos": []})["motivos"].append(x["motivo"])
            for ln in self.lineas.get(pid, []):
                if ln["elaboracion_id"]:
                    baja(ln["elaboracion_id"], (*camino, pid))
                    continue
                i = self.ing[ln["ingrediente_id"]]
                if not i["revisado_en"]:
                    if i["nombre"] not in faltan:
                        faltan.append(i["nombre"])
                    continue
                for a in i["alergenos"]:
                    if a["tipo"] == "puede":
                        puede.setdefault(a["codigo"], {"motivos": []})["motivos"].append(
                            f"Lo dice la etiqueta de {i['nombre'].lower()}")
                        continue
                    d = lleva.setdefault(a["codigo"], {"cuales": [], "de": []})
                    d["cuales"] += [c for c in a["cuales"] if c not in d["cuales"]]
                    if i["nombre"] not in d["de"]:
                        d["de"].append(i["nombre"])

        baja(plato_id, ())
        faltan = list(dict.fromkeys(faltan))
        return {
            "lleva": [{"codigo": c, "nombre": ALERGENOS[c]["nombre"], **lleva[c]} for c in sorted(lleva)],
            "puede": [{"codigo": c, "nombre": ALERGENOS[c]["nombre"],
                       "motivos": list(dict.fromkeys(puede[c]["motivos"]))} for c in sorted(puede) if c not in lleva],
            "sin_revisar": faltan, "vacio": not self.lineas.get(plato_id)}

    def sin_receta(self, plato_id: int) -> str:
        return f"La receta de {self.platos[plato_id]['nombre']}"

    def a_medias(self, plato_id: int) -> bool:
        """Si a su receta, o a la de algo que lleva dentro, no se le ha puesto nada."""
        ls = self.lineas.get(plato_id)
        return not ls or any(ln["elaboracion_id"] and self.a_medias(ln["elaboracion_id"]) for ln in ls)

    def coste(self, plato_id: int, camino: tuple[int, ...] = ()) -> tuple[Fraction, list[str]]:
        """Coste de la receta entera, en céntimos exactos, y los ingredientes que no tienen precio."""
        if plato_id in camino:
            raise DatoNoValido("Una receta no puede llevarse a sí misma.")
        total, faltan = Fraction(0), []
        for ln in self.lineas.get(plato_id, []):
            c, f = self.coste_linea(ln, (*camino, plato_id))
            total += c
            faltan += [x for x in f if x not in faltan]
        return total, faltan

    def gasto(self, plato_id: int, cantidad_d: Fraction | int, camino: tuple[int, ...] = ()) -> dict[int, Fraction]:
        """Cuánto se compra de cada ingrediente para hacer esa cantidad, en décimas y con la merma de la receta."""
        if plato_id in camino:
            raise DatoNoValido("Una receta no puede llevarse a sí misma.")
        parte, total = Fraction(cantidad_d) / self.platos[plato_id]["rinde_d"], {}
        for ln in self.lineas.get(plato_id, []):
            bruto = Fraction(ln["cantidad_d"] * 10000, 10000 - ln["merma_bp"]) * parte
            suyo = (self.gasto(ln["elaboracion_id"], bruto, (*camino, plato_id)) if ln["elaboracion_id"]
                    else {ln["ingrediente_id"]: bruto})
            for k, c in suyo.items():
                total[k] = total.get(k, Fraction(0)) + c
        return total

    def coste_linea(self, ln: dict, camino: tuple[int, ...] = ()) -> tuple[Fraction, list[str]]:
        bruto = Fraction(ln["cantidad_d"] * 10000, 10000 - ln["merma_bp"])
        if ln["elaboracion_id"]:
            if not self.lineas.get(ln["elaboracion_id"]):
                return Fraction(0), [self.sin_receta(ln["elaboracion_id"])]
            c, f = self.coste(ln["elaboracion_id"], camino)
            return c * bruto / self.platos[ln["elaboracion_id"]]["rinde_d"], f
        i = self.ing[ln["ingrediente_id"]]
        if i["precio"] is None:
            return Fraction(0), [i["nombre"]]
        return bruto * i["precio"]["precio_cent"] / i["precio"]["cantidad_d"], []


def ajustes(conn: sqlite3.Connection) -> dict:
    f = conn.execute("SELECT iva_bp, margen_min_bp FROM carta_ajuste WHERE id = 1").fetchone()
    return {"iva_bp": f["iva_bp"], "margen_min_bp": f["margen_min_bp"]}


def poner_ajustes(conn: sqlite3.Connection, iva_bp: int | None, margen_min_bp: int | None) -> None:
    if iva_bp is not None and not 0 <= iva_bp <= 3000:
        raise DatoNoValido("El IVA va entre 0 y 30 %.")
    if margen_min_bp is not None and not 0 <= margen_min_bp <= 9900:
        raise DatoNoValido("El margen va entre 0 y 99 %.")
    conn.execute("UPDATE carta_ajuste SET iva_bp = ?, margen_min_bp = ? WHERE id = 1", (iva_bp, margen_min_bp))


def _cuentas(libro: Libro, p: dict, aj: dict) -> dict:
    total, faltan = libro.coste(p["id"])
    por_unidad = total / Fraction(p["rinde_d"], 10)
    r = {"coste_cent": round(por_unidad) if p["tipo"] == "plato" else None,
         # Una elaboración se paga por kilo o litro: por gramo saldría siempre a cero.
         "coste_kilo_cent": round(por_unidad * (1 if p["unidad"] == "ud" else 1000)) if p["tipo"] != "plato" else None,
         "sin_precio": faltan, "margen_bp": None, "deja_cent": None, "margen_bajo": False}
    con_todo = not faltan and aj["iva_bp"] is not None and libro.lineas.get(p["id"])
    if p["tipo"] == "plato" and p["precio_cent"] and con_todo:
        sin_iva = Fraction(p["precio_cent"] * 10000, 10000 + aj["iva_bp"])
        r["deja_cent"] = round(sin_iva - por_unidad)
        r["margen_bp"] = round((sin_iva - por_unidad) / sin_iva * 10000)
        r["margen_bajo"] = aj["margen_min_bp"] is not None and r["margen_bp"] < aj["margen_min_bp"]
    return r


def _plato(conn: sqlite3.Connection, plato_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM plato WHERE id = ?", (plato_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Ese plato no existe.")
    return f


def huella_plato(conn: sqlite3.Connection, plato_id: int) -> str:
    return visto.huella(tuple(_plato(conn, plato_id)), *([tuple(x) for x in conn.execute(sql, (plato_id,))] for sql in (
        "SELECT ingrediente_id, elaboracion_id, cantidad_d, merma_bp FROM plato_linea WHERE plato_id = ? ORDER BY id",
        "SELECT codigo, motivo FROM plato_puede WHERE plato_id = ? ORDER BY codigo")))


def guardar_plato(conn: sqlite3.Connection, persona_id: int, ahora: str, datos: dict,
                  plato_id: int | None = None) -> int:
    """Crea o cambia un plato o una elaboración con su receta entera."""
    antes = dict(_plato(conn, plato_id)) if plato_id else None
    if antes:
        visto.comprobar(datos.get("huella_vista"), huella_plato(conn, plato_id), "esta receta")
    tipo = datos["tipo"]
    if tipo not in ("plato", "elaboracion"):
        raise DatoNoValido("Di si es un plato o una elaboración.")
    if antes and antes["tipo"] != tipo:
        raise DatoNoValido("Un plato no se convierte en elaboración: crea otra.")
    nombre = _texto(datos["nombre"], "El nombre", 2, 80)
    unidad = "racion" if tipo == "plato" else datos.get("unidad")
    if tipo == "elaboracion" and unidad not in UNIDADES:
        raise DatoNoValido("Di en qué se mide lo que sale: gramos, mililitros o unidades.")
    if antes and antes["unidad"] != unidad and conn.execute(
            "SELECT 1 FROM plato_linea WHERE elaboracion_id = ?", (plato_id,)).fetchone():
        raise Conflicto("Está en otras recetas con la unidad de ahora: no se puede cambiar.")
    if not 1 <= datos["rinde_d"] <= 100_000_000:
        raise DatoNoValido("Di cuánto sale de la receta.")
    categoria = _texto(datos["categoria"], "El apartado de la carta", 2, 40) if datos.get("categoria") else None
    descripcion = _texto(datos["descripcion"], "La descripción", 0, 300) if datos.get("descripcion") else None
    en_carta, activo = bool(datos.get("en_carta")), bool(datos.get("activo", True))
    precio_cent = datos.get("precio_cent") if tipo == "plato" else None
    if en_carta:
        if tipo != "plato" or not activo:
            raise DatoNoValido("En la carta solo van platos que se sirven.")
        if categoria is None or precio_cent is None:
            raise DatoNoValido("Para ponerlo en la carta hacen falta su apartado y su precio.")
    if en_carta and not datos["lineas"]:
        raise DatoNoValido("Para ponerlo en la carta hace falta su receta: de ella salen los alérgenos.")
    if not activo and plato_id:
        usos = [f["nombre"] for f in conn.execute(
            "SELECT DISTINCT p.nombre FROM plato_linea l JOIN plato p ON p.id = l.plato_id WHERE l.elaboracion_id = ?"
            " AND p.activo = 1", (plato_id,))]
        if usos:
            raise Conflicto(f"Está en {', '.join(usos[:4])}: cambia antes esas recetas.")
    lineas = []
    for ln in datos["lineas"]:
        if (ln.get("ingrediente_id") is None) == (ln.get("elaboracion_id") is None):
            raise DatoNoValido("Cada línea de la receta lleva un ingrediente o una elaboración.")
        if ln.get("ingrediente_id"):
            i = _ingrediente(conn, ln["ingrediente_id"])
            if not i["activo"]:
                raise DatoNoValido(f"«{i['nombre']}» está retirado.")
        else:
            e = _plato(conn, ln["elaboracion_id"])
            if e["tipo"] != "elaboracion" or not e["activo"]:
                raise DatoNoValido(f"«{e['nombre']}» no es una elaboración en uso.")
        if not 1 <= ln["cantidad_d"] <= 100_000_000 or not 0 <= ln.get("merma_bp", 0) <= 9000:
            raise DatoNoValido("Revisa las cantidades y la merma (hasta el 90 %).")
        lineas.append(ln)
    puede = []
    for x in datos.get("puede") or []:
        if x["codigo"] not in ALERGENOS or x["codigo"] in {c for c, _ in puede}:
            raise DatoNoValido("Revisa los «puede contener»: hay uno repetido o que no está en el anexo II.")
        puede.append((x["codigo"], _texto(x["motivo"], "El motivo de «puede contener»", 5, 200)))
    with transaccion(conn):
        _nombre_libre(conn, "plato", nombre, plato_id)
        valores = (nombre, tipo, categoria, descripcion or None, datos["rinde_d"], unidad, precio_cent, int(en_carta),
                   int(activo))
        if plato_id:
            conn.execute("UPDATE plato SET nombre = ?, tipo = ?, categoria = ?, descripcion = ?, rinde_d = ?,"
                         " unidad = ?, precio_cent = ?, en_carta = ?, activo = ? WHERE id = ?", (*valores, plato_id))
            conn.execute("DELETE FROM plato_linea WHERE plato_id = ?", (plato_id,))
            conn.execute("DELETE FROM plato_puede WHERE plato_id = ?", (plato_id,))
        else:
            plato_id = conn.execute("INSERT INTO plato (nombre, tipo, categoria, descripcion, rinde_d, unidad,"
                                    " precio_cent, en_carta, activo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                    valores).lastrowid
        conn.executemany("INSERT INTO plato_linea (plato_id, ingrediente_id, elaboracion_id, cantidad_d, merma_bp)"
                         " VALUES (?, ?, ?, ?, ?)",
                         [(plato_id, ln.get("ingrediente_id"), ln.get("elaboracion_id"), ln["cantidad_d"],
                           ln.get("merma_bp", 0)) for ln in lineas])
        conn.executemany("INSERT INTO plato_puede (plato_id, codigo, motivo) VALUES (?, ?, ?)",
                         [(plato_id, c, m) for c, m in puede])
        Libro(conn).alergenos(plato_id)  # si la receta se lleva a sí misma, no se guarda nada
        que = (f"Entra {nombre}" if en_carta and not (antes and antes["en_carta"])
               else f"Sale {nombre}" if antes and antes["en_carta"] and not en_carta
               else f"{nombre} pasa de {_euros(antes['precio_cent'])} a {_euros(precio_cent)}"
               if antes and antes["en_carta"] and antes["precio_cent"] != precio_cent else f"Cambia {nombre}")
        _versiona(conn, persona_id, ahora, que)
    return plato_id


def platos(conn: sqlite3.Connection) -> list[dict]:
    libro, aj = Libro(conn), ajustes(conn)
    orden: dict[str, int] = {}  # los apartados, en el orden en que se crearon: el mismo que en la carta
    for x in libro.platos.values():
        orden.setdefault(x["categoria"] or "", len(orden))
    return [{**p, "en_carta": bool(p["en_carta"]), "activo": bool(p["activo"]), "alergenos": libro.alergenos(p["id"]),
             "cuentas": _cuentas(libro, p, aj)}
            for p in sorted(libro.platos.values(), key=lambda x: (orden[x["categoria"] or ""], x["nombre"].casefold()))]


def ver_plato(conn: sqlite3.Connection, plato_id: int) -> dict:
    _plato(conn, plato_id)
    libro = Libro(conn)
    p = libro.platos[plato_id]
    lineas = []
    for ln in libro.lineas.get(plato_id, []):
        c, faltan = libro.coste_linea(ln)
        otro = libro.platos[ln["elaboracion_id"]] if ln["elaboracion_id"] else libro.ing[ln["ingrediente_id"]]
        lineas.append({**ln, "nombre": otro["nombre"], "unidad": otro["unidad"], "coste_cent": round(c),
                       "sin_precio": bool(faltan)})
    return {**p, "en_carta": bool(p["en_carta"]), "activo": bool(p["activo"]), "lineas": lineas,
            "puede": libro.puede.get(plato_id, []), "alergenos": libro.alergenos(plato_id),
            "cuentas": _cuentas(libro, p, ajustes(conn)), "huella": huella_plato(conn, plato_id)}


# ---------- carta y versiones ----------

def _contenido(conn: sqlite3.Connection) -> list[dict]:
    libro = Libro(conn)
    salida = []
    for p in libro.platos.values():
        if not p["en_carta"]:
            continue
        a = libro.alergenos(p["id"])
        salida.append({"id": p["id"], "nombre": p["nombre"], "categoria": p["categoria"],
                       "descripcion": p["descripcion"], "precio_cent": p["precio_cent"], "lleva": a["lleva"],
                       "puede": a["puede"], "sin_revisar": a["sin_revisar"]})
    return salida


def _versiona(conn: sqlite3.Connection, persona_id: int, ahora: str, que: str) -> None:
    """Si lo que se ve en la carta ha cambiado, deja una versión nueva. Va dentro de la misma transacción."""
    contenido = json.dumps(_contenido(conn), ensure_ascii=False, sort_keys=True)
    ultima = conn.execute("SELECT numero, contenido FROM carta_version ORDER BY numero DESC LIMIT 1").fetchone()
    if (ultima["contenido"] if ultima else "[]") == contenido:
        return
    numero = ultima["numero"] + 1 if ultima else 1
    huella = hashlib.sha256(f"{numero}|{ahora}|{persona_id}|{que}|{contenido}".encode()).hexdigest()
    conn.execute("INSERT INTO carta_version (numero, persona_id, momento, que, contenido, huella)"
                 " VALUES (?, ?, ?, ?, ?, ?)", (numero, persona_id, ahora, que, contenido, huella))


def version(conn: sqlite3.Connection, numero: int | None = None) -> dict | None:
    donde, args = ("WHERE v.numero = ?", (numero,)) if numero else ("", ())
    f = conn.execute("SELECT v.*, p.nombre AS persona FROM carta_version v JOIN persona p ON p.id = v.persona_id"  # noqa: S608
                     f" {donde} ORDER BY v.numero DESC LIMIT 1", args).fetchone()
    if f is None:
        if numero:
            raise NoEncontrado("Esa versión de la carta no existe.")
        return None
    texto = f"{f['numero']}|{f['momento']}|{f['persona_id']}|{f['que']}|{f['contenido']}"
    return {"numero": f["numero"], "momento": f["momento"], "persona": f["persona"], "que": f["que"],
            "huella": f["huella"], "integra": hashlib.sha256(texto.encode()).hexdigest() == f["huella"],
            "platos": json.loads(f["contenido"])}


def versiones(conn: sqlite3.Connection, maximo: int = 200) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT v.numero, v.momento, v.que, p.nombre AS persona FROM carta_version v JOIN persona p"
        " ON p.id = v.persona_id ORDER BY v.numero DESC LIMIT ?", (maximo,))]


def consulta(conn: sqlite3.Connection, codigos: list[int]) -> dict:
    """Las alergias de una mesa contra la carta de ahora: qué platos las llevan, cuáles pueden llevarlas, de cuáles hay
    que preguntar en cocina y cuáles no las llevan. El programa no dice «puede tomarlo»: dice lo que lleva."""
    if not codigos or any(c not in ALERGENOS for c in codigos):
        raise DatoNoValido("Marca al menos una alergia de la lista.")
    v = version(conn)
    salida = []
    for p in v["platos"] if v else []:
        lleva = [a for a in p["lleva"] if a["codigo"] in codigos]
        puede = [a for a in p["puede"] if a["codigo"] in codigos]
        # Lo que se sabe que lleva manda sobre lo que falta por revisar; lo dudoso no pasa nunca por bueno.
        estado = "lleva" if lleva else "preguntar" if p["sin_revisar"] else "puede" if puede else "no_lleva"
        salida.append({"id": p["id"], "nombre": p["nombre"], "categoria": p["categoria"], "estado": estado,
                       "lleva": lleva, "puede": puede, "sin_revisar": p["sin_revisar"]})
    return {"version": v["numero"] if v else None, "platos": salida,
            "alergias": [ALERGENOS[c]["nombre"] for c in sorted(set(codigos))]}


def hoy(conn: sqlite3.Connection, con_costes: bool) -> dict:
    ps = [p for p in platos(conn) if p["activo"]]
    v = version(conn)
    en = [p for p in ps if p["en_carta"]]
    r = {"platos": len(en), "version": {k: v[k] for k in ("numero", "momento", "persona", "que")} if v else None,
         "sin_revisar": [{"id": p["id"], "nombre": p["nombre"], "faltan": p["alergenos"]["sin_revisar"]}
                         for p in en if p["alergenos"]["sin_revisar"]],
         "ingredientes_sin_revisar": conn.execute("SELECT COUNT(*) FROM ingrediente WHERE activo = 1 AND revisado_en"
                                                  " IS NULL").fetchone()[0]}
    if con_costes:
        r["margen_bajo"] = [{"id": p["id"], "nombre": p["nombre"], **p["cuentas"]} for p in en
                            if p["cuentas"]["margen_bajo"]]
        m = [p["cuentas"]["margen_bp"] for p in en if p["cuentas"]["margen_bp"] is not None]
        r["margen_medio_bp"] = round(sum(m) / len(m)) if m else None
        r["margen_min_bp"] = ajustes(conn)["margen_min_bp"]
    return r
