"""Reformas (R4, RE3): pedidos a proveedores desde la obra, con su albarán y, después, la factura del proveedor.

**Reutiliza el Taller** (`recambios_taller.py`, T8): los mismos proveedores (tabla `proveedor`, con alta, baja sin
borrar y el nombre que no cambia porque los pedidos lo citan) y la misma idea de «pedido → recibido con su factura o
anulado con el motivo». Lo que cambia, como se apuntó en R0 (`servicios/oficios/reformas/README.md`): el pedido es
**de una obra**, no de una pieza de una orden; lleva **varias líneas** (qué, cuánto y en qué unidad, y si se sabe
para qué partida del presupuesto aceptado); y el material va **directo a la obra** (o al almacén), sin pasar por el
stock. Tree construcción (leído en R0) nombra «pedidos a proveedores» junto a los partes y las desviaciones; ninguna de
las páginas leídas en R4 describe la recepción con albarán (ver TERMINADO.md): la forma de abajo es nuestra.

**Quién.** El jefe de obra pide desde la obra (lo ve allí, por eso es «desde la obra»), ve el proveedor con su teléfono
y apunta lo que llega con el número del **albarán**. No ve costes: la **factura del proveedor** (número, fecha y coste
por unidad sin IVA de cada línea) la apuntan el dueño o la oficina, y es lo que usará el coste real de la obra (RE4,
R5). Anular lo hacen el dueño, la oficina o quien lo pidió, mientras no haya llegado.

**Nada se envía.** Al pedir se compone el texto del pedido (empresa, obra, dónde y cuándo se entrega, líneas) con su
huella: la oficina lo copia o lo imprime y lo manda por su cuenta. El programa no escribe al proveedor.

**Cuándo.** Con la obra aceptada, en obra o parada (se pide antes de empezar). Lo pedido no cambia (lo protege la
base, migración 0052): si hay un error, se anula y se hace otro.

Borrador sin revisión legal ni fiscal.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime

from . import obras
from .consentimientos import huella
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .partes_obra import lineas_aceptadas

ESTADOS = {"pedido": "Pedido", "recibido": "Recibido", "anulado": "Anulado"}
ENTREGAS = {"obra": "En la obra", "almacen": "En el almacén"}
ESTADOS_OBRA = ("aceptada", "en_obra", "parada")
MAX_LINEAS = 40


def _texto(valor, nombre: str, maximo: int, minimo: int = 1) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    valor = " ".join((valor or "").split())
    if not valor:
        return None
    if not minimo <= len(valor) <= maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va de {minimo} a {maximo} caracteres.")
    return valor


def _dia(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def _fecha(valor, nombre: str) -> str | None:
    if valor in (None, ""):
        return None
    try:
        return date.fromisoformat(str(valor)).isoformat()
    except ValueError:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va como AAAA-MM-DD.") from None


def cantidad_texto(mil: int) -> str:
    entero, resto = divmod(mil, 1000)
    return f"{entero:,}".replace(",", ".") + (f",{resto:03d}".rstrip("0") if resto else "")


def _eur(cent: int) -> str:
    entero, resto = divmod(abs(cent), 100)
    return ("-" if cent < 0 else "") + f"{entero:,}".replace(",", ".") + f",{resto:02d} €"


def importe(mil: int, cent: int) -> int:
    """Cantidad (milésimas) por precio (céntimos), al céntimo con las mitades hacia arriba, como el presupuesto."""
    return (mil * cent + 500) // 1000


def _pedido(conn: sqlite3.Connection, pedido_id: int) -> sqlite3.Row:
    p = conn.execute("SELECT * FROM obra_pedido WHERE id = ?", (pedido_id,)).fetchone()
    if not p:
        raise NoEncontrado(f"No existe el pedido {pedido_id}.")
    return p


def obra_de(conn: sqlite3.Connection, pedido_id: int) -> int:
    return _pedido(conn, pedido_id)["obra_id"]


def _numero(conn: sqlite3.Connection, anio: int) -> str:
    f = conn.execute("SELECT MAX(CAST(substr(numero, 9) AS INTEGER)) AS n FROM obra_pedido WHERE numero LIKE ?",
                     (f"PE-{anio}-%",)).fetchone()
    return f"PE-{anio}-{(f['n'] or 0) + 1:04d}"


def _limpiar_lineas(conn: sqlite3.Connection, obra_id: int, lineas) -> list[dict]:
    if not isinstance(lineas, list) or not lineas:
        raise DatoNoValido("Un pedido lleva al menos una línea (qué, cuánto y en qué unidad).")
    if len(lineas) > MAX_LINEAS:
        raise DatoNoValido(f"Un pedido lleva como mucho {MAX_LINEAS} líneas.")
    aceptadas = {x["id"] for x in lineas_aceptadas(conn, obra_id)}
    limpias = []
    for i, ln in enumerate(lineas, start=1):
        if not isinstance(ln, dict):
            raise DatoNoValido(f"La línea {i} no es válida.")
        desc = _texto(ln.get("descripcion"), f"qué se pide en la línea {i}", 200, minimo=2)
        if not desc:
            raise DatoNoValido(f"Escribe qué se pide en la línea {i}.")
        unidad = _texto(ln.get("unidad"), f"la unidad de la línea {i}", 12)
        if not unidad:
            raise DatoNoValido(f"Escribe la unidad de la línea {i} (ud, m², saco, kg…).")
        cant = ln.get("cantidad_mil")
        if isinstance(cant, bool) or not isinstance(cant, int) or not 1 <= cant <= 999999999:
            raise DatoNoValido(f"La cantidad de la línea {i} no es válida.")
        linea_id = ln.get("linea_id")
        if linea_id is not None and (isinstance(linea_id, bool) or linea_id not in aceptadas):
            raise DatoNoValido(f"La partida de la línea {i} no está en lo aceptado de esta obra.")
        limpias.append({"descripcion": desc, "unidad": unidad, "cantidad_mil": cant, "linea_id": linea_id,
                        "referencia": _texto(ln.get("referencia"), f"la referencia de la línea {i}", 60)})
    return limpias


def _lineas(conn: sqlite3.Connection, pedido_id: int) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT x.*, CASE WHEN l.id IS NULL THEN NULL ELSE c.numero || '.' || l.numero || ' ' || l.descripcion END"
        " AS partida FROM obra_pedido_linea x LEFT JOIN obra_presupuesto_linea l ON l.id = x.linea_id"
        " LEFT JOIN obra_presupuesto_capitulo c ON c.id = l.capitulo_id WHERE x.pedido_id = ? ORDER BY x.numero",
        (pedido_id,))]


def componer(conn: sqlite3.Connection, pedido_id: int) -> str:
    """El texto del pedido para mandarlo al proveedor (lo manda la oficina: el programa no envía nada)."""
    p = _pedido(conn, pedido_id)
    o = conn.execute("SELECT * FROM obra WHERE id = ?", (p["obra_id"],)).fetchone()
    pr = conn.execute("SELECT * FROM proveedor WHERE id = ?", (p["proveedor_id"],)).fetchone()
    c = conn.execute("SELECT nombre, nif, direccion, telefono FROM centro").fetchone()
    quien = conn.execute("SELECT nombre FROM persona WHERE id = ?", (p["pedido_por"],)).fetchone()["nombre"]
    lugar = o["direccion"] + "".join(f" · {x}" for x in (o["codigo_postal"], o["municipio"]) if x)
    texto = [
        c["nombre"] + (f" · NIF {c['nif']}" if c["nif"] else ""),
        f"PEDIDO {p['numero']} · Obra {o['numero']} ({o['nombre']})",
        f"A: {pr['nombre']}" + (f" · NIF {pr['nif']}" if pr["nif"] else ""),
        f"Fecha del pedido: {_dia(p['pedido_en'])}",
        "",
        "Entregar: " + (f"en la obra, {lugar}" if p["entrega"] == "obra" else
                        "en nuestro almacén" + (f", {c['direccion']}" if c["direccion"] else "")),
    ]
    if p["entrega_prevista"]:
        texto.append(f"Para el {_dia(p['entrega_prevista'])}")
    texto += ["", "Material:"]
    texto += [f"{x['numero']}. {cantidad_texto(x['cantidad_mil'])} {x['unidad']} · {x['descripcion']}"
              + (f" · ref. {x['referencia']}" if x["referencia"] else "") for x in _lineas(conn, pedido_id)]
    if p["nota"]:
        texto += ["", f"Nota: {p['nota']}"]
    texto += ["", f"Pide: {quien}" + (f" · Teléfono {c['telefono']}" if c["telefono"] else ""),
              f"Con el material, el albarán con el número de pedido {p['numero']}."]
    return "\n".join(texto)


def pedir(conn: sqlite3.Connection, obra_id: int, proveedor_id: int, persona_id: int, lineas: list[dict],
          entrega: str = "obra", entrega_prevista=None, nota: str | None = None,
          momento: datetime | None = None) -> int:
    momento = momento or datetime.now()
    cuando = momento.isoformat(timespec="seconds")
    with transaccion(conn):
        o = conn.execute("SELECT * FROM obra WHERE id = ?", (obra_id,)).fetchone()
        if not o:
            raise NoEncontrado(f"No existe la obra {obra_id}.")
        if o["estado"] not in ESTADOS_OBRA:
            raise DatoNoValido(f"La obra está {obras.ESTADOS[o['estado']].lower()}: se pide material con la obra"
                               " aceptada, en obra o parada.")
        pr = conn.execute("SELECT * FROM proveedor WHERE id = ?", (proveedor_id,)).fetchone()
        if not pr:
            raise NoEncontrado(f"No existe el proveedor {proveedor_id}.")
        if not pr["activo"]:
            raise DatoNoValido(f"El proveedor «{pr['nombre']}» está de baja.")
        if entrega not in ENTREGAS:
            raise DatoNoValido("Di dónde se entrega: en la obra o en el almacén.")
        prevista = _fecha(entrega_prevista, "el día de entrega")
        if prevista and prevista < cuando[:10]:
            raise DatoNoValido("El día de entrega no puede ser anterior a hoy.")
        limpias = _limpiar_lineas(conn, obra_id, lineas)
        pid = conn.execute(
            "INSERT INTO obra_pedido (obra_id, numero, proveedor_id, entrega, entrega_prevista, nota, pedido_por,"
            " pedido_en) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (obra_id, _numero(conn, momento.year), proveedor_id, entrega, prevista, _texto(nota, "la nota", 500),
             persona_id, cuando)).lastrowid
        conn.executemany(
            "INSERT INTO obra_pedido_linea (pedido_id, numero, descripcion, referencia, unidad, cantidad_mil, linea_id)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(pid, i, x["descripcion"], x["referencia"], x["unidad"], x["cantidad_mil"], x["linea_id"])
             for i, x in enumerate(limpias, start=1)])
        doc = componer(conn, pid)
        conn.execute("UPDATE obra_pedido SET documento = ?, documento_sha256 = ? WHERE id = ?",
                     (doc, huella(doc.encode("utf-8")), pid))
    return pid


def recibir(conn: sqlite3.Connection, pedido_id: int, persona_id: int, albaran: str,
            recibido: dict[int, int] | None = None, nota: str | None = None, momento: datetime | None = None) -> None:
    """Llega el material con su albarán. `recibido`: lo que llegó de cada línea (número de línea → milésimas); sin
    él, llegó todo lo pedido. Si llega menos, se dice en la nota y lo que falta se pide aparte."""
    with transaccion(conn):
        p = _pedido(conn, pedido_id)
        if p["estado"] != "pedido":
            raise DatoNoValido(f"El pedido {p['numero']} está {ESTADOS[p['estado']].lower()}.")
        alb = _texto(albaran, "el número del albarán", 60)
        if not alb:
            raise DatoNoValido("Escribe el número del albarán que trae el material.")
        lineas = _lineas(conn, pedido_id)
        numeros = {x["numero"] for x in lineas}
        recibido = {int(k): v for k, v in (recibido or {}).items()}
        if set(recibido) - numeros:
            raise DatoNoValido(f"Solo se reciben líneas del pedido {p['numero']}.")
        for n, v in recibido.items():
            if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                raise DatoNoValido(f"Lo recibido de la línea {n} no es una cantidad válida.")
        cantidades = {x["numero"]: recibido.get(x["numero"], x["cantidad_mil"]) for x in lineas}
        if not any(cantidades.values()):
            raise DatoNoValido("No ha llegado nada: el pedido sigue pedido (o se anula).")
        faltan = [x for x in lineas if cantidades[x["numero"]] < x["cantidad_mil"]]
        nota = _texto(nota, "la nota", 300)
        if faltan and not nota:
            raise DatoNoValido("Llega menos de lo pedido: escribe en la nota qué falta (se pide aparte).")
        conn.executemany("UPDATE obra_pedido_linea SET recibido_mil = ? WHERE id = ?",
                         [(cantidades[x["numero"]], x["id"]) for x in lineas])
        conn.execute("UPDATE obra_pedido SET estado = 'recibido', recibido_por = ?, recibido_en = ?, albaran = ?,"
                     " nota_recepcion = ? WHERE id = ?",
                     (persona_id, (momento or datetime.now()).isoformat(timespec="seconds"), alb, nota, pedido_id))


def apuntar_factura(conn: sqlite3.Connection, pedido_id: int, persona_id: int, numero: str, fecha,
                    costes: dict[int, int], momento: datetime | None = None) -> None:
    """La factura del proveedor de un pedido recibido: número, fecha y coste por unidad sin IVA de cada línea que
    llegó (número de línea → céntimos). Una vez; no cambia."""
    momento = momento or datetime.now()
    with transaccion(conn):
        p = _pedido(conn, pedido_id)
        if p["estado"] != "recibido":
            raise DatoNoValido("La factura del proveedor se apunta cuando el material ha llegado.")
        if p["factura_numero"]:
            raise DatoNoValido(f"El pedido {p['numero']} ya tiene apuntada la factura {p['factura_numero']}.")
        num = _texto(numero, "el número de la factura", 60)
        if not num:
            raise DatoNoValido("Escribe el número de la factura del proveedor.")
        dia = _fecha(fecha, "la fecha de la factura")
        if not dia:
            raise DatoNoValido("Escribe la fecha de la factura del proveedor.")
        if dia > momento.date().isoformat():
            raise DatoNoValido("La fecha de la factura no puede ser futura.")
        lineas = [x for x in _lineas(conn, pedido_id) if x["recibido_mil"]]
        costes = {int(k): v for k, v in (costes or {}).items()}
        faltan = [x["numero"] for x in lineas if x["numero"] not in costes]
        if faltan:
            raise DatoNoValido("Falta el coste sin IVA de la línea " + ", ".join(map(str, faltan)) + ".")
        if set(costes) - {x["numero"] for x in lineas}:
            raise DatoNoValido("Solo llevan coste las líneas que han llegado.")
        for n, v in costes.items():
            if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 100000000:
                raise DatoNoValido(f"El coste de la línea {n} no es válido.")
        conn.executemany("UPDATE obra_pedido_linea SET coste_unit_cent = ? WHERE id = ?",
                         [(costes[x["numero"]], x["id"]) for x in lineas])
        conn.execute("UPDATE obra_pedido SET factura_numero = ?, factura_fecha = ?, factura_por = ?, factura_en = ?"
                     " WHERE id = ?", (num, dia, persona_id, momento.isoformat(timespec="seconds"), pedido_id))


def anular(conn: sqlite3.Connection, pedido_id: int, persona_id: int, nota: str,
           momento: datetime | None = None) -> None:
    with transaccion(conn):
        p = _pedido(conn, pedido_id)
        if p["estado"] != "pedido":
            raise DatoNoValido(f"El pedido {p['numero']} está {ESTADOS[p['estado']].lower()}: ya no se anula.")
        nota = _texto(nota, "el motivo", 300, minimo=3)
        if not nota:
            raise DatoNoValido("Escribe por qué se anula el pedido.")
        conn.execute("UPDATE obra_pedido SET estado = 'anulado', anulado_por = ?, anulado_en = ?, nota_anulacion = ?"
                     " WHERE id = ?",
                     (persona_id, (momento or datetime.now()).isoformat(timespec="seconds"), nota, pedido_id))


def verificar(conn: sqlite3.Connection, pedido_id: int) -> bool:
    p = _pedido(conn, pedido_id)
    return bool(p["documento"]) and huella(p["documento"].encode("utf-8")) == p["documento_sha256"]


def _salida(conn: sqlite3.Connection, p: sqlite3.Row, con_costes: bool) -> dict:
    d = dict(p)
    d["estado_texto"] = ESTADOS[p["estado"]]
    d["entrega_texto"] = ENTREGAS[p["entrega"]]
    d["proveedor"] = conn.execute("SELECT nombre FROM proveedor WHERE id = ?", (p["proveedor_id"],)).fetchone()[0]
    d["pedido_por_nombre"] = conn.execute("SELECT nombre FROM persona WHERE id = ?", (p["pedido_por"],)).fetchone()[0]
    d["lineas"] = _lineas(conn, p["id"])
    d["incompleto"] = p["estado"] == "recibido" and any(
        (x["recibido_mil"] or 0) < x["cantidad_mil"] for x in d["lineas"])
    if con_costes:
        d["coste_cent"] = (sum(importe(x["recibido_mil"], x["coste_unit_cent"]) for x in d["lineas"]
                               if x["recibido_mil"] and x["coste_unit_cent"] is not None)
                           if p["factura_numero"] else None)
        for x in d["lineas"]:
            x["coste_cent"] = (importe(x["recibido_mil"], x["coste_unit_cent"])
                               if x["recibido_mil"] and x["coste_unit_cent"] is not None else None)
    else:
        for clave in ("factura_numero", "factura_fecha", "factura_por", "factura_en"):
            d.pop(clave, None)
        d["facturado"] = bool(p["factura_numero"])
        for x in d["lineas"]:
            x.pop("coste_unit_cent", None)
    d["integro"] = verificar(conn, p["id"])
    return d


def ver(conn: sqlite3.Connection, pedido_id: int, con_costes: bool) -> dict:
    return _salida(conn, _pedido(conn, pedido_id), con_costes)


def de_obra(conn: sqlite3.Connection, obra_id: int, con_costes: bool) -> dict:
    """Pedidos de la obra, con lo que hace falta para pedir (proveedores activos y partidas aceptadas). Sin costes
    para el jefe de obra."""
    o = conn.execute("SELECT * FROM obra WHERE id = ?", (obra_id,)).fetchone()
    if not o:
        raise NoEncontrado(f"No existe la obra {obra_id}.")
    pedidos = [_salida(conn, p, con_costes) for p in conn.execute(
        "SELECT * FROM obra_pedido WHERE obra_id = ? ORDER BY id DESC", (obra_id,))]
    r = {
        "obra": {"id": o["id"], "numero": o["numero"], "nombre": o["nombre"], "estado": o["estado"],
                 "estado_texto": obras.ESTADOS[o["estado"]]},
        "pedidos": pedidos,
        "puede": o["estado"] in ESTADOS_OBRA,
        "pendientes": sum(1 for p in pedidos if p["estado"] == "pedido"),
        "proveedores": [dict(f) for f in conn.execute(
            "SELECT id, nombre, telefono FROM proveedor WHERE activo = 1 ORDER BY nombre")],
        "partidas": lineas_aceptadas(conn, obra_id),
        "entregas": ENTREGAS,
        "con_costes": con_costes,
    }
    if con_costes:
        r["coste_cent"] = sum(p["coste_cent"] or 0 for p in pedidos if p["estado"] == "recibido")
        r["sin_factura"] = sum(1 for p in pedidos if p["estado"] == "recibido" and not p["factura_numero"])
    return r
