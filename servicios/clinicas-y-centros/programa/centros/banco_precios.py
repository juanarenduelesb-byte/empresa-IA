"""Reformas (R1, RE8): el banco de precios propio de la empresa, con el descompuesto de cada partida.

**Partida.** Código (el que use la empresa, por ejemplo «E08PFA010» o «ALB-012»; no se repite, sin distinguir
mayúsculas), capítulo opcional («Albañilería»), descripción, unidad (ud, m, m², m³, kg, h, l, pa…; libre, porque
no se ha leído el formato FIEBDC-3 que fija las suyas) y precio por unidad **sin IVA**. Como Presto («recursos
unitarios») y Menfis («descomposiciones por unitarios»), cada partida lleva su **descompuesto**: cuánto de ese precio
es mano de obra, material, maquinaria y subcontrata. Las cuatro partes suman el precio, céntimo a céntimo (lo
protege la base, migración 0045).

**Por qué el descompuesto.** La Ley 37/1992, art. 91.Uno.2.10.º c), pide para el 10 % que quien hace la obra no
aporte materiales o que «su coste no exceda del 40 por ciento de la base imponible de la operación». Sin saber cuánto
de cada partida es material, el programa no puede comprobarlo (lo hará R3 con las partidas certificadas). El
descompuesto puede faltar (una partida importada solo con su precio): entonces la partida dice «sin descompuesto» y R3
avisará de que no puede comprobar el 40 %. **Hipótesis (pregunta 19 de docs/21, para el asesor):** la parte de
material del precio de venta incluye el margen, así que comparar con ella es más prudente que comparar con el coste.

**Baja.** Las partidas no se borran: se dan de baja y dejan de salir al presupuestar. Una baja vuelve con «Dar de
alta». El presupuesto (R2) copia el precio: cambiar una partida no cambia los presupuestos hechos.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from . import visto
from .errores import DatoNoValido, NoEncontrado

PARTES = ("mano_obra_cent", "material_cent", "maquinaria_cent", "subcontrata_cent")
NOMBRE_PARTE = {"mano_obra_cent": "Mano de obra", "material_cent": "Material", "maquinaria_cent": "Maquinaria",
                "subcontrata_cent": "Subcontrata"}
UNIDADES = ("ud", "m", "m²", "m³", "kg", "h", "l", "pa")  # las que propone la pantalla; se puede escribir otra
_UNIDAD_ESCRITA = {"m2": "m²", "m3": "m³", "u": "ud", "uds": "ud", "un": "ud", "unidad": "ud", "p.a.": "pa",
                   "pa.": "pa", "hora": "h", "horas": "h"}
MAX_CENT = 100_000_000  # 1.000.000 € por unidad: más es casi seguro un error al escribirlo


def limpiar_codigo(valor) -> str:
    if valor is None or not isinstance(valor, str | int):
        raise DatoNoValido("Escribe el código de la partida.")
    t = str(valor).strip().upper()
    if not t:
        raise DatoNoValido("Escribe el código de la partida.")
    if any(c.isspace() for c in t):
        raise DatoNoValido("El código de la partida va sin espacios (por ejemplo, ALB-012).")
    if len(t) > 20:
        raise DatoNoValido("El código de la partida tiene como mucho 20 caracteres.")
    return t


def limpiar_unidad(valor) -> str:
    t = " ".join(str(valor or "").split())
    if not t:
        raise DatoNoValido("Escribe la unidad de la partida (ud, m, m², m³, kg, h, l o pa).")
    bajo = t.lower()
    t = _UNIDAD_ESCRITA[bajo] if bajo in _UNIDAD_ESCRITA else bajo if bajo in UNIDADES else t
    if len(t) > 10:
        raise DatoNoValido("La unidad tiene como mucho 10 caracteres.")
    return t


def _texto(valor, nombre: str, maximo: int, obligatorio: bool) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    t = " ".join((valor or "").split())
    if not t:
        if obligatorio:
            raise DatoNoValido(f"Escribe {nombre}.")
        return None
    if len(t) > maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} tiene como mucho {maximo} caracteres.")
    return t


def _cent(valor, nombre: str) -> int | None:
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise DatoNoValido(f"{nombre}: escribe un importe.")
    if not 0 <= valor <= MAX_CENT:
        raise DatoNoValido(f"{nombre}: entre 0 y 1.000.000 € por unidad.")
    return valor


def precio_y_descompuesto(precio_cent, partes: dict) -> dict:
    """Comprueba el precio y el descompuesto. Sin precio, el precio es la suma de las partes.

    Las cuatro partes van todas o ninguna (una que falte es 0 si se ha escrito alguna otra)."""
    precio = _cent(precio_cent, "Precio")
    valores = {k: _cent(partes.get(k), NOMBRE_PARTE[k]) for k in PARTES}
    if all(v is None for v in valores.values()):
        if precio is None:
            raise DatoNoValido("Escribe el precio de la partida o su descompuesto.")
        return {"precio_cent": precio, **valores}
    valores = {k: v or 0 for k, v in valores.items()}
    suma = sum(valores.values())
    if precio is None:
        precio = suma
    elif precio != suma:
        raise DatoNoValido(f"El descompuesto suma {_euros(suma)} y el precio es {_euros(precio)}: tienen que"
                           " coincidir.")
    return {"precio_cent": precio, **valores}


def _euros(c: int) -> str:
    return f"{c / 100:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def _repetido(conn: sqlite3.Connection, codigo: str, salvo: int | None = None) -> bool:
    return conn.execute("SELECT 1 FROM partida WHERE upper(codigo) = ? AND id IS NOT ?", (codigo, salvo)).fetchone() \
        is not None


def limpiar(datos: dict) -> dict:
    """Los datos de una partida, comprobados (los usan el alta, el cambio y la importación)."""
    limpio = {"codigo": limpiar_codigo(datos.get("codigo")),
              "capitulo": _texto(datos.get("capitulo"), "el capítulo", 60, False),
              "descripcion": _texto(datos.get("descripcion"), "la descripción", 500, True),
              "unidad": limpiar_unidad(datos.get("unidad"))}
    limpio.update(precio_y_descompuesto(datos.get("precio_cent"), datos))
    return limpio


def crear(conn: sqlite3.Connection, datos: dict, momento: datetime | None = None, ejemplo: bool = False) -> int:
    limpio = limpiar(datos)
    if _repetido(conn, limpio["codigo"]):
        raise DatoNoValido(f"Ya hay una partida con el código {limpio['codigo']}.")
    momento = momento or datetime.now()
    columnas = [*limpio, "precio_ejemplo", "creado"]
    valores = [*limpio.values(), int(ejemplo), momento.isoformat(timespec="seconds")]
    return conn.execute(f"INSERT INTO partida ({', '.join(columnas)}) VALUES ({', '.join('?' * len(valores))})",  # noqa: S608
                        valores).lastrowid


def codigo_libre(conn: sqlite3.Connection) -> str:
    """El siguiente código T-001, T-002… (Presupuestos, B1: la tarifa se puede dar de alta sin pensar un código)."""
    ultimo = conn.execute("SELECT MAX(CAST(substr(codigo, 3) AS INTEGER)) FROM partida WHERE codigo GLOB 'T-[0-9]*'"
                          ).fetchone()[0] or 0
    return f"T-{ultimo + 1:03d}"


def _fila(conn: sqlite3.Connection, partida_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM partida WHERE id = ?", (partida_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la partida {partida_id}.")
    return f


def huella(f: sqlite3.Row | dict) -> str:
    return visto.huella([f[k] for k in ("codigo", "capitulo", "descripcion", "unidad", "precio_cent", *PARTES)])


def cambiar(conn: sqlite3.Connection, partida_id: int, datos: dict, momento: datetime | None = None,
            huella_vista: str | None = None) -> None:
    """Cambia la partida (todo lo que no venga se queda como estaba). `activa` la da de baja o de alta.

    Si cambia el descompuesto y no viene el precio, el precio es la nueva suma. Si cambia el precio y no viene el
    descompuesto, el anterior ya no suma: hay que mandarlo también (o quitarlo)."""
    actual = dict(_fila(conn, partida_id))
    visto.comprobar(huella_vista, huella(actual), "este precio")
    nuevo = {**actual, **{k: v for k, v in datos.items() if k != "activa"}}
    if set(PARTES) & datos.keys() and "precio_cent" not in datos:
        nuevo["precio_cent"] = None  # cambia el descompuesto: el precio es su nueva suma
    limpio = limpiar(nuevo)
    if _repetido(conn, limpio["codigo"], salvo=partida_id):
        raise DatoNoValido(f"Ya hay una partida con el código {limpio['codigo']}.")
    if "activa" in datos:
        if not isinstance(datos["activa"], bool):
            raise DatoNoValido("Di si la partida está de alta o de baja.")
        limpio["activa"] = int(datos["activa"])
    cambios = {k: v for k, v in limpio.items() if actual.get(k) != v}
    if not cambios:
        return
    if {"precio_cent", *PARTES} & cambios.keys():
        cambios["precio_ejemplo"] = 0  # el precio ya es de la empresa
    cambios["cambiado"] = (momento or datetime.now()).isoformat(timespec="seconds")
    conn.execute(f"UPDATE partida SET {', '.join(f'{k} = ?' for k in cambios)} WHERE id = ?",  # noqa: S608
                 (*cambios.values(), partida_id))


def _salida(f: sqlite3.Row) -> dict:
    d = dict(f)
    d["huella"] = huella(f)
    d["con_descompuesto"] = d["mano_obra_cent"] is not None
    # Parte de material sobre el precio, en puntos básicos (4000 = 40 %): el dato que R3 sumará para el
    # art. 91.Uno.2.10.º c). Sin descompuesto, None.
    d["material_bp"] = (round(d["material_cent"] * 10000 / d["precio_cent"]) if d["con_descompuesto"]
                        and d["precio_cent"] else (0 if d["con_descompuesto"] else None))
    d["activa"] = bool(d["activa"])
    d["precio_ejemplo"] = bool(d["precio_ejemplo"])
    return d


def ver(conn: sqlite3.Connection, partida_id: int) -> dict:
    return _salida(_fila(conn, partida_id))


def lista(conn: sqlite3.Connection, q: str = "", capitulo: str | None = None, con_bajas: bool = False) -> list[dict]:
    """Partidas por capítulo y código; `q` busca en el código, el capítulo y la descripción."""
    donde, params = [], []
    if not con_bajas:
        donde.append("activa = 1")
    if capitulo:
        donde.append("capitulo = ?")
        params.append(capitulo)
    q = " ".join((q or "").split())[:60]
    if q:
        donde.append("(codigo LIKE ? OR IFNULL(capitulo, '') LIKE ? OR descripcion LIKE ?)")
        params += [f"%{q}%"] * 3
    sql = ("SELECT * FROM partida" + (" WHERE " + " AND ".join(donde) if donde else "")
           + " ORDER BY capitulo IS NULL, capitulo, codigo LIMIT 2000")
    return [_salida(f) for f in conn.execute(sql, params)]


def capitulos(conn: sqlite3.Connection) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT capitulo, COUNT(*) AS partidas FROM partida WHERE activa = 1 AND capitulo IS NOT NULL"
        " GROUP BY capitulo ORDER BY capitulo")]


def resumen(conn: sqlite3.Connection) -> dict:
    f = conn.execute("SELECT COUNT(*) AS total, SUM(mano_obra_cent IS NULL) AS sin_descompuesto,"
                     " SUM(precio_ejemplo) AS de_ejemplo FROM partida WHERE activa = 1").fetchone()
    return {"total": f["total"], "sin_descompuesto": f["sin_descompuesto"] or 0, "de_ejemplo": f["de_ejemplo"] or 0}
