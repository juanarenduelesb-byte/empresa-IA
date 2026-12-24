"""Concesionario (K2; CO1): la mesa de compra. ¿Hasta cuánto se puede pujar por este coche?

El dueño pone **las reglas** (transporte, puesta a punto, gestoría, garantía, comisión de la subasta, imprevistos, lo
que cuesta tener un coche en casa cada día y el margen mínimo) y, en cada lote, **a cuánto cree que lo vendería**. El
programa hace la cuenta entera con `coches_cuentas.resultado` (la misma que usan el stock y la venta) y busca la **puja
máxima**: la mayor, en escalones, con la que el coche deja por lo menos el margen mínimo.

**Cómo se busca.** No se despeja una fórmula: se prueba la propia cuenta, así la puja máxima y la cuenta que se enseña
no pueden discrepar. Al subir la puja, lo que deja el coche baja siempre… dentro de un mismo régimen de IVA. Pero el
régimen puede cambiar con la puja: si la puesta a punto cuesta más que la compra, deja de caber el REBU (Ley 37/1992,
art. 136.Uno.1.º b), así que por debajo de ese importe la cuenta es otra. Por eso se busca primero en el tramo de
arriba y, si ahí no hay ninguna, en el de abajo.

**Lo que no sabe.** El precio de venta previsto lo escribe el dueño: el programa no conoce el mercado. Para que se vea
cuánto pesa, la cuenta enseña también la puja máxima si se vende un 5 % más barato.

Todos los importes de las reglas van sin IVA (se deduce). La comisión que cobra el mismo que vende el coche en su
factura es parte del precio de compra (art. 78.Dos.1.º; hipótesis, docs/21, pregunta 22.b). Nada puja solo.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime

from . import coches
from . import coches_cuentas as cuentas
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .vehiculos import _fecha, _km, _texto, limpiar, limpiar_bastidor

ESTADOS = {"estudio": "En estudio", "pujado": "Pujado", "ganado": "Ganado", "perdido": "Perdido",
           "descartado": "Descartado"}
ABIERTOS = ("estudio", "pujado")
REGLAS = {  # clave: (cómo se llama, mínimo, máximo)
    "transporte_cent": ("Transporte", 0, 100_000_000), "puesta_a_punto_cent": ("Puesta a punto", 0, 100_000_000),
    "gestoria_cent": ("Gestoría", 0, 100_000_000), "garantia_cent": ("Garantía", 0, 100_000_000),
    "comision_fija_cent": ("Comisión fija de la subasta", 0, 100_000_000),
    "comision_bp": ("Comisión de la subasta sobre la puja", 0, 5000),
    "imprevistos_bp": ("Imprevistos sobre la puja", 0, 5000),
    "coste_dia_cent": ("Coste de cada día en casa", 0, 1_000_000), "dias_previstos": ("Días hasta venderlo", 0, 365),
    "margen_min_cent": ("Margen mínimo", 0, 1_000_000_000),
    "margen_min_bp": ("Margen mínimo sobre el precio de venta", 0, 9000),
    "escalon_cent": ("Escalón de la puja", 100, 1_000_000)}
PROPIOS = ("transporte_cent", "puesta_a_punto_cent", "gestoria_cent", "garantia_cent")  # el lote los puede cambiar
BAJADA_BP = 500  # la prueba de «¿y si se vende un 5 % más barato?»


# --- Las reglas ----------------------------------------------------------------------------------------------------

def reglas(conn: sqlite3.Connection) -> dict | None:
    f = conn.execute("SELECT r.*, p.nombre AS persona FROM mesa_reglas r JOIN persona p ON p.id = r.persona_id"
                     " ORDER BY r.id DESC LIMIT 1").fetchone()
    return dict(f) if f else None


def _reglas_o_error(conn: sqlite3.Connection) -> dict:
    r = reglas(conn)
    if r is None:
        raise DatoNoValido("Antes de calcular, el dueño tiene que poner las reglas de la mesa de compra.")
    return r


def guardar_reglas(conn: sqlite3.Connection, datos: dict, persona_id: int, momento: datetime | None = None) -> dict:
    v = {}
    for clave, (nombre, minimo, maximo) in REGLAS.items():
        x = datos.get(clave)
        if isinstance(x, bool) or not isinstance(x, int):
            raise DatoNoValido(f"{nombre}: falta o no es un número.")
        if not minimo <= x <= maximo:
            raise DatoNoValido(f"{nombre}: el valor no tiene sentido. Revísalo.")
        v[clave] = x
    if not v["margen_min_cent"] and not v["margen_min_bp"]:
        raise DatoNoValido("Pon un margen mínimo, en euros o en porcentaje: sin él, la puja máxima sería la que deja"
                           " el coche a cero.")
    v["comision_en_precio"] = int(bool(datos.get("comision_en_precio")))
    actual = reglas(conn)
    if actual is None or any(actual[k] != x for k, x in v.items()):
        conn.execute(f"INSERT INTO mesa_reglas ({', '.join(v)}, persona_id, momento)"  # noqa: S608
                     f" VALUES ({', '.join('?' * len(v))}, ?, ?)",
                     (*v.values(), persona_id, (momento or datetime.now()).isoformat(timespec="seconds")))
    return reglas(conn)


# --- La cuenta -----------------------------------------------------------------------------------------------------

def _parte(cent: int, bp: int) -> int:
    return (cent * bp + 5000) // 10000


def _con_iva(cent: int) -> int:
    return cent + _parte(cent, cuentas.TIPO_GENERAL_BP)


def cuenta(lote: dict, r: dict, puja_cent: int, regimen: str | None = None) -> dict:
    """Lo que deja el lote si se gana con esa puja. `lote`: tributacion, puja_con_iva, venta_prevista_cent y, si se
    quiere, sus gastos. `regimen` fuerza uno («general» cuando cabe el REBU, para compararlos)."""
    venta = lote["venta_prevista_cent"]
    propio = {k: r[k] if lote.get(k) is None else lote[k] for k in PROPIOS}
    comision = r["comision_fija_cent"] + _parte(puja_cent, r["comision_bp"])
    con_iva = lote["tributacion"] == "iva"
    if con_iva and lote.get("puja_con_iva"):
        neto, iva = cuentas.base_y_cuota(puja_cent, cuentas.TIPO_GENERAL_BP)
        compra = puja_cent
    elif con_iva:
        neto, compra = puja_cent, _con_iva(puja_cent)
        iva = compra - neto
    else:
        neto, compra, iva = puja_cent, puja_cent, 0
    comision_gasto = comision
    if r["comision_en_precio"]:  # la cobra quien vende: sube el precio de compra (y su IVA, si la factura lo lleva)
        compra += _con_iva(comision)
        iva += _con_iva(comision) - comision if con_iva else 0
        comision_gasto = 0
    imprevistos = _parte(puja_cent, r["imprevistos_bp"])
    estancia = r["coste_dia_cent"] * r["dias_previstos"]
    lineas = [("transporte", "Transporte", propio["transporte_cent"]),
              ("taller", "Puesta a punto", propio["puesta_a_punto_cent"]),
              ("gestoria", "Gestoría", propio["gestoria_cent"]), ("garantia", "Garantía", propio["garantia_cent"]),
              ("subasta", "Comisión de la subasta", comision_gasto), ("imprevistos", "Imprevistos", imprevistos),
              ("estancia", f"{r['dias_previstos']} días en casa", estancia)]
    cabe = cuentas.regimen_que_cabe(lote["tributacion"], compra, propio["puesta_a_punto_cent"], False)
    if cabe["regimen"] is None:
        raise DatoNoValido(cabe["motivo"])
    elegido = regimen or cabe["regimen"]
    if elegido == "rebu" and cabe["regimen"] != "rebu":
        raise DatoNoValido("En este lote no cabe el REBU. " + cabe["motivo"])
    x = cuentas.resultado(elegido, venta, compra, iva, sum(g for _, _, g in lineas))
    minimo = max(r["margen_min_cent"], _parte(venta, r["margen_min_bp"]))
    return {**x, "puja_cent": puja_cent, "comision_cent": comision, "comision_en_precio": bool(r["comision_en_precio"]),
            "gastos_detalle": [{"tipo": t, "texto": n, "cent": g} for t, n, g in lineas if g],
            "margen_minimo_cent": minimo, "cumple": x["margen_neto_cent"] >= minimo, "motivo_regimen": cabe["motivo"],
            "norma_regimen": cabe["norma"], "avisos_regimen": cabe["avisos"], "dias_previstos": r["dias_previstos"]}


def puja_maxima(lote: dict, r: dict, regimen: str | None = None) -> int | None:
    """La mayor puja, en escalones, que cumple el margen mínimo. None si ninguna lo cumple."""
    paso = r["escalon_cent"]
    tope = lote["venta_prevista_cent"] // paso  # nadie puja más de lo que espera cobrar

    def deja(n: int) -> dict:
        return cuenta(lote, r, n * paso, regimen)

    if tope < 1:
        return None
    # Dónde empieza el tramo de arriba: el primer escalón con el mismo régimen que la puja más alta.
    arriba = deja(tope)["regimen"]
    a, b = 1, tope
    while a < b:
        m = (a + b) // 2
        if deja(m)["regimen"] == arriba:
            b = m
        else:
            a = m + 1
    corte = a
    for desde, hasta in ((corte, tope), (1, corte - 1)):
        if hasta < desde or not deja(desde)["cumple"]:
            continue
        a, b = desde, hasta
        while a < b:
            m = (a + b + 1) // 2
            if deja(m)["cumple"]:
                a = m
            else:
                b = m - 1
        return a * paso
    return None


def calcular(conn: sqlite3.Connection, lote: dict, puja_cent: int | None = None) -> dict:
    """Todo lo de la pantalla: la puja máxima con su cuenta, la de la puja que se escriba, el otro régimen y qué pasa
    si se vende más barato."""
    r = _reglas_o_error(conn)
    if not lote.get("venta_prevista_cent"):
        raise DatoNoValido("Escribe a cuánto crees que lo venderías: de ahí sale todo lo demás.")
    maxima = puja_maxima(lote, r)
    salida = {"reglas_id": r["id"], "puja_maxima_cent": maxima, "cuenta_maxima": None, "cuenta_puja": None,
              "otro_regimen": None, "escalon_cent": r["escalon_cent"],
              "por_que_no": None if maxima else _por_que_no(lote, r)}
    if maxima:
        salida["cuenta_maxima"] = cuenta(lote, r, maxima)
        if salida["cuenta_maxima"]["regimen"] == "rebu":  # art. 135.Dos: puede ir en general; casi nunca compensa
            otra = puja_maxima(lote, r, "general")
            salida["otro_regimen"] = {"puja_maxima_cent": otra, "cuenta": cuenta(lote, r, maxima, "general")}
    barato = lote["venta_prevista_cent"] - _parte(lote["venta_prevista_cent"], BAJADA_BP)
    salida["mas_barato"] = {"venta_cent": barato, "puja_maxima_cent":
                            puja_maxima({**lote, "venta_prevista_cent": barato}, r)}
    if puja_cent:
        salida["cuenta_puja"] = cuenta(lote, r, puja_cent)
    return salida


def _por_que_no(lote: dict, r: dict) -> str:
    c = cuenta(lote, r, r["escalon_cent"])
    return (f"Ninguna puja deja el margen mínimo de {coches._euros(c['margen_minimo_cent'])} €: aun casi regalado,"
            f" dejaría {coches._euros(c['margen_neto_cent'])} €.")


# --- Los lotes -----------------------------------------------------------------------------------------------------

def _limpiar(datos: dict) -> dict:
    v: dict = {}
    for clave, (nombre, maximo, obligatorio) in {
            "origen": ("la subasta o quién lo vende", 80, True), "numero": ("el número de lote", 40, False),
            "marca": ("la marca", 40, True), "modelo": ("el modelo", 60, True), "version": ("la versión", 60, False),
            "danos": ("los daños", 1000, False), "enlace": ("el enlace", 500, False)}.items():
        if clave in datos:
            v[clave] = _texto(datos[clave], nombre, maximo, obligatorio)
    if v.get("origen") and len(v["origen"]) < 2:
        raise DatoNoValido("Escribe la subasta o quién lo vende.")
    if v.get("enlace") and not v["enlace"].startswith("https://"):
        raise DatoNoValido("El enlace tiene que empezar por https://")
    for clave, limpia in (("matricula", limpiar), ("bastidor", limpiar_bastidor)):
        if clave in datos:
            v[clave] = limpia(datos[clave])
    for clave, tabla, nombre in (("combustible", coches.COMBUSTIBLES, "el combustible"),
                                 ("cambio", coches.CAMBIOS, "el cambio")):
        if clave in datos:
            if datos[clave] not in (None, "", *tabla):
                raise DatoNoValido(f"Elige {nombre}: " + ", ".join(x.lower() for x in tabla.values()) + ".")
            v[clave] = datos[clave] or None
    if "matriculado" in datos:
        d = _fecha(datos["matriculado"], "de la primera matriculación")
        v["matriculado"] = d.isoformat() if d else None
        v["solo_anio"] = int(bool(d) and bool(datos.get("solo_anio")))  # K4: del archivo solo vino el año
    if "km" in datos:
        v["km"] = None if datos["km"] in (None, "") else _km(datos["km"])
    if "cierra" in datos:
        try:
            v["cierra"] = (datetime.fromisoformat(datos["cierra"]).strftime("%Y-%m-%dT%H:%M")
                           if datos["cierra"] else None)
        except (TypeError, ValueError):
            raise DatoNoValido("El día y la hora en que cierra el lote no son válidos.") from None
    if "tributacion" in datos:
        if datos["tributacion"] not in cuentas.TRIBUTACION:
            raise DatoNoValido("Di cómo va el IVA del lote: de eso depende la cuenta.")
        v["tributacion"] = datos["tributacion"]
    if "puja_con_iva" in datos:
        v["puja_con_iva"] = int(bool(datos["puja_con_iva"]))
    for clave, nombre, minimo in (("salida_cent", "Precio de salida", 1), ("venta_prevista_cent", "Precio de venta", 1),
                                  *((k, REGLAS[k][0], 0) for k in PROPIOS)):
        if clave in datos:
            v[clave] = None if datos[clave] is None else coches._cent(datos[clave], nombre, minimo)
    return v


def _fila(conn: sqlite3.Connection, lote_id: int) -> dict:
    f = conn.execute("SELECT * FROM lote WHERE id = ?", (lote_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el lote {lote_id}.")
    return dict(f)


def crear(conn: sqlite3.Connection, datos: dict, persona_id: int, momento: datetime | None = None) -> int:
    v = _limpiar(datos)
    for clave, nombre in (("origen", "la subasta o quién lo vende"), ("marca", "la marca"), ("modelo", "el modelo")):
        if not v.get(clave):
            raise DatoNoValido(f"Escribe {nombre}.")
    if "tributacion" not in v:
        raise DatoNoValido("Di cómo va el IVA del lote: de eso depende la cuenta.")
    v = {**v, "creado_por": persona_id, "creado": (momento or datetime.now()).isoformat(timespec="seconds")}
    return conn.execute(f"INSERT INTO lote ({', '.join(v)}) VALUES ({', '.join('?' * len(v))})",  # noqa: S608
                        tuple(v.values())).lastrowid


def cambiar(conn: sqlite3.Connection, lote_id: int, datos: dict) -> None:
    f = _fila(conn, lote_id)
    if f["estado"] not in ABIERTOS:
        raise DatoNoValido(f"El lote está {ESTADOS[f['estado']].lower()}: vuelve a abrirlo para cambiarlo.")
    v = _limpiar(datos)
    if v:
        conn.execute("UPDATE lote SET " + ", ".join(f"{k} = ?" for k in v) + " WHERE id = ?",  # noqa: S608
                     (*v.values(), lote_id))


def _guardar_calculo(conn: sqlite3.Connection, lote: dict, accion: str, puja: int, motivo: str | None,
                     persona_id: int, momento: datetime) -> None:
    c = calcular(conn, lote, puja)
    x = c["cuenta_puja"]
    conn.execute(
        "INSERT INTO lote_calculo (lote_id, reglas_id, accion, puja_cent, puja_maxima_cent, venta_prevista_cent,"
        " gastos_cent, dias_previstos, margen_cent, regimen, cuenta, motivo, persona_id, momento)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (lote["id"], c["reglas_id"], accion, puja, c["puja_maxima_cent"], lote["venta_prevista_cent"],
         x["gastos_cent"], x["dias_previstos"], x["margen_neto_cent"], x["regimen"],
         json.dumps(x, ensure_ascii=False, sort_keys=True), motivo, persona_id, momento.isoformat(timespec="seconds")))


def decidir(conn: sqlite3.Connection, lote_id: int, accion: str, persona_id: int, importe_cent: int | None = None,
            motivo: str | None = None, es_dueno: bool = False, momento: datetime | None = None) -> None:
    """`pujado` (con la puja que se ha dado en la subasta), `ganado` (con el remate), `perdido` (con el remate, si se
    sabe), `descartado` (con el porqué) o `estudio` (volver a abrirlo). El programa no puja: apunta lo que se hizo."""
    momento = momento or datetime.now()
    lote = _fila(conn, lote_id)
    if lote["coche_id"]:
        raise DatoNoValido("Ese lote ya es un coche del stock.")
    motivo = _texto(motivo, "el motivo", 300)
    permitido = {"pujado": ABIERTOS, "ganado": ABIERTOS, "perdido": ABIERTOS, "descartado": ABIERTOS,
                 "estudio": ("pujado", "ganado", "perdido", "descartado")}
    if accion not in permitido:
        raise DatoNoValido("Eso no se puede hacer con un lote.")
    if lote["estado"] not in permitido[accion]:
        raise DatoNoValido(f"El lote está {ESTADOS[lote['estado']].lower()}.")
    if accion in ("pujado", "ganado") and lote["tributacion"] == "fuera":  # no hay cuenta que guardar
        raise DatoNoValido("La mesa no sabe hacer la cuenta de un coche de fuera de España, importado o de Canarias,"
                           " Ceuta o Melilla. Descarta el lote y, si lo compras, dalo de alta en Stock › Nuevo coche.")
    remate = None
    with transaccion(conn):
        if accion in ("pujado", "ganado"):
            importe = coches._cent(importe_cent, "Puja" if accion == "pujado" else "Remate")
            if accion == "pujado":
                maxima = calcular(conn, lote)["puja_maxima_cent"]
                if maxima is None or importe > maxima:
                    if not es_dueno:
                        raise DatoNoValido("Esa puja pasa de la máxima"
                                           + (f" ({coches._euros(maxima)} €)" if maxima else "")
                                           + ": solo la decide el dueño, con su motivo.")
                    if not motivo or len(motivo) < 5:
                        raise DatoNoValido("Esa puja pasa de la máxima: escribe por qué.")
            _guardar_calculo(conn, lote, accion, importe, motivo, persona_id, momento)
            remate = importe if accion == "ganado" else None
        elif accion == "perdido":
            remate = None if importe_cent is None else coches._cent(importe_cent, "Remate")
        elif accion == "descartado" and (not motivo or len(motivo) < 3):
            raise DatoNoValido("Escribe por qué se descarta: al repasar los lotes, sirve.")
        conn.execute("UPDATE lote SET estado = ?, remate_cent = ?, motivo = ? WHERE id = ?",
                     (accion, remate, motivo if accion != "estudio" else None, lote_id))


def al_stock(conn: sqlite3.Connection, lote_id: int, coche: dict, compra: dict, persona_id: int,
             momento: datetime | None = None) -> int:
    """Un lote ganado pasa a ser un coche del stock, con la compra de su factura. Devuelve el coche."""
    lote = _fila(conn, lote_id)
    if lote["estado"] != "ganado" or lote["coche_id"]:
        raise DatoNoValido("Solo un lote ganado, y una sola vez, pasa al stock.")
    with transaccion(conn):
        cid = coches.crear(conn, coche, compra, persona_id, momento)
        conn.execute("UPDATE lote SET coche_id = ? WHERE id = ?", (cid, lote_id))
    return cid


def _presenta(conn: sqlite3.Connection, f: dict, ahora: datetime, r: dict | None) -> dict:
    v = {**f, "estado_texto": ESTADOS[f["estado"]], "tributacion_texto": cuentas.TRIBUTACION[f["tributacion"]],
         "combustible_texto": coches.COMBUSTIBLES.get(f["combustible"]),
         "cerrado": bool(f["cierra"] and f["cierra"] <= ahora.strftime("%Y-%m-%dT%H:%M"))}
    v["puja_maxima_cent"] = (puja_maxima(f, r) if r and f["venta_prevista_cent"] and f["tributacion"] != "fuera"
                             and f["estado"] in ABIERTOS else None)
    # Si la salida ya pasa de la máxima, no hay nada que hacer: que se vea en la lista.
    v["fuera_de_precio"] = bool(f["salida_cent"] and v["puja_maxima_cent"] and f["salida_cent"] > v["puja_maxima_cent"])
    ultimo = conn.execute("SELECT accion, puja_cent, puja_maxima_cent, margen_cent, momento FROM lote_calculo"
                          " WHERE lote_id = ? ORDER BY id DESC LIMIT 1", (f["id"],)).fetchone()
    v["ultimo_calculo"] = dict(ultimo) if ultimo else None
    return v


def lista(conn: sqlite3.Connection, filtro: str = "abiertos", ahora: datetime | None = None) -> list[dict]:
    """Los abiertos, por la hora en que cierran (los que no la tienen, al final); los demás, del último al primero."""
    ahora = ahora or datetime.now()
    if filtro not in ("abiertos", "todos", *ESTADOS):
        raise DatoNoValido("Ese filtro no existe.")
    estados = ABIERTOS if filtro == "abiertos" else tuple(ESTADOS) if filtro == "todos" else (filtro,)
    orden = "cierra IS NULL, cierra, id" if filtro in ("abiertos", "estudio", "pujado") else "id DESC"
    r = reglas(conn)
    return [_presenta(conn, dict(f), ahora, r) for f in conn.execute(
        f"SELECT * FROM lote WHERE estado IN ({', '.join('?' * len(estados))}) ORDER BY {orden}", estados)]  # noqa: S608


def ficha(conn: sqlite3.Connection, lote_id: int, ahora: datetime | None = None) -> dict:
    ahora = ahora or datetime.now()
    f = _fila(conn, lote_id)
    r = reglas(conn)
    v = _presenta(conn, f, ahora, r)
    v["reglas"] = r
    v["calculo"] = v["no_calcula"] = None
    try:
        v["calculo"] = calcular(conn, f)
    except DatoNoValido as e:
        v["no_calcula"] = str(e)
    v["decisiones"] = [{**dict(x), "accion_texto": ESTADOS[x["accion"]], "cuenta": json.loads(x["cuenta"])}
                       for x in conn.execute(
        "SELECT c.*, p.nombre AS persona FROM lote_calculo c JOIN persona p ON p.id = c.persona_id"
        " WHERE c.lote_id = ? ORDER BY c.id DESC", (lote_id,))]
    return v
