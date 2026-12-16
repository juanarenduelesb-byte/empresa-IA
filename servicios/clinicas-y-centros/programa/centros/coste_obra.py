"""Reformas (R5, RE4 y RE14 en parte): coste real de cada obra frente a lo presupuestado, con aviso de desvío.

**Cómo lo hacen otros** (leído el 15/12/2026; páginas comerciales, sin comprobar): Tree construcción (leído en R0)
nombra las «desviaciones» junto a los partes y los pedidos; Cegid, https://www.cegid.com/ib/es/blog/gestion-obras-reformas-
costes-planificacion/ — «Desviación presupuestaria: Se produce cuando los costes reales del proyecto superan los
previstos inicialmente», «un registro diario del gasto. De este modo, es factible detectar posibles desviaciones» y
«Se puede comparar lo ejecutado con lo previsto»; Procore, https://www.procore.com/es-es/cost-management — «costes con
pedido, previstos y finales» y «detectar desviaciones con antelación». Ninguna de las dos describe por qué partes
comparar ni cuándo avisar: lo de abajo es nuestro y está dicho.

**Lo presupuestado** es lo aceptado por el cliente (solo los capítulos aceptados), partida a partida, y repartido con
el **descompuesto** de cada partida (mano de obra, material, maquinaria y subcontrata, R1). Una partida sin
descompuesto cuenta en el total pero no en las partes («sin desglose»). Ojo: en el banco de precios el descompuesto
suma el **precio de venta**, así que lo presupuestado incluye el margen; pasar de ahí es perder dinero, no solo ir
justo.

**El coste real** sale de lo que ya apunta el programa, sin teclear dos veces:
- **Mano de obra**: las horas de los partes (abiertos y cerrados; los anulados no) por lo que cuesta la hora a la
  empresa el día del parte (`obra_coste_hora`: de esa persona si lo tiene, si no el general). Lo pone el dueño; si no
  hay, las horas se cuentan pero sin coste, y se dice.
- **Material**: los pedidos recibidos con la factura del proveedor apuntada (R4), más el material comprado sin pedido
  que se apunte como gasto. Un pedido recibido sin factura no tiene coste todavía, y se dice.
- **Subcontratas, maquinaria y otros**: las facturas que apuntan el dueño o la oficina (`obra_gasto`), con su
  proveedor, número, fecha e importe sin IVA y, si se sabe, la partida (es la parte de RE14 que hace falta para el
  coste; quién hace qué partida y su presupuesto propio están en `subcontratas_obra`, R7).
Todo sin IVA.

**Avisos de desvío** (en la ficha de la obra y en la lista de obras, solo para el dueño y la oficina):
1. **Se ha pasado**: el coste real pasa de lo presupuestado de la obra.
2. **Una parte se ha pasado**: mano de obra, material, maquinaria o subcontrata pasa de lo suyo (solo si todo lo
   aceptado tiene descompuesto; un gasto de una parte que no estaba presupuestada también avisa).
3. **Va por delante del avance**: el coste real, en % de lo presupuestado, va más de N puntos por delante de lo
   ejecutado (lo certificado a origen, en % de lo aceptado; con la obra terminada o cerrada, el 100 %). N lo pone el
   dueño (`centro.desvio_puntos`); 10 si no se pone, una hipótesis nuestra a confirmar con los dueños (RP5).
El jefe de obra no ve nada de esto (no ve costes, como en R4).

Borrador sin revisión fiscal ni contable: el coste por hora lo calcula el dueño con su gestoría.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime

from . import obras
from . import presupuesto_obra as po
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .partes_obra import lineas_aceptadas

PARTES = {"mano_obra": "Mano de obra", "material": "Material", "maquinaria": "Maquinaria",
          "subcontrata": "Subcontrata"}
TIPOS_GASTO = {"subcontrata": "Subcontrata", "maquinaria": "Maquinaria (alquiler)",
               "material": "Material sin pedido", "otro": "Otro gasto"}
PARTE_DE_GASTO = {"subcontrata": "subcontrata", "maquinaria": "maquinaria", "material": "material", "otro": None}
DESVIO_PUNTOS = 10  # hipótesis nuestra (ver arriba): se cambia en Gestión
ESTADOS_CON_COSTE = ("aceptada", "en_obra", "parada", "terminada", "cerrada")
HECHAS = ("terminada", "cerrada")


def _texto(valor, nombre: str, maximo: int, minimo: int = 2) -> str:
    t = " ".join(str(valor or "").split())
    if len(t) < minimo:
        raise DatoNoValido(f"Escribe {nombre}.")
    if len(t) > maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} tiene como mucho {maximo} caracteres.")
    return t


def _fecha(valor, nombre: str) -> str:
    try:
        return date.fromisoformat(str(valor)).isoformat()
    except ValueError:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es una fecha válida.") from None


def _cent(valor, nombre: str, minimo: int, maximo: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int) or not minimo <= valor <= maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un importe válido.")
    return valor


def _obra(conn: sqlite3.Connection, obra_id: int) -> sqlite3.Row:
    o = conn.execute("SELECT * FROM obra WHERE id = ?", (obra_id,)).fetchone()
    if not o:
        raise NoEncontrado(f"No existe la obra {obra_id}.")
    return o


# --- Coste por hora ------------------------------------------------------------------------------------------------

def apuntar_coste_hora(conn: sqlite3.Connection, coste_hora_cent: int, desde, apuntado_por: int,
                       persona_id: int | None = None, momento: datetime | None = None) -> int:
    """Lo que cuesta una hora a la empresa desde un día, general (`persona_id` None) o de una persona del equipo.
    No cambia: si cambia el sueldo, se apunta otro desde otro día."""
    cent = _cent(coste_hora_cent, "el coste por hora", 1, 100000)
    dia = _fecha(desde, "el día desde el que vale")
    with transaccion(conn):
        if persona_id is not None and not conn.execute("SELECT 1 FROM persona WHERE id = ?", (persona_id,)).fetchone():
            raise NoEncontrado(f"No existe la persona {persona_id}.")
        if conn.execute("SELECT 1 FROM obra_coste_hora WHERE IFNULL(persona_id, 0) = ? AND desde = ?",
                        (persona_id or 0, dia)).fetchone():
            raise DatoNoValido("Ya hay un coste por hora desde ese día: apunta el nuevo desde otro día.")
        return conn.execute(
            "INSERT INTO obra_coste_hora (persona_id, desde, coste_hora_cent, apuntado_por, momento)"
            " VALUES (?, ?, ?, ?, ?)", (persona_id, dia, cent, apuntado_por,
                                        (momento or datetime.now()).isoformat(timespec="seconds"))).lastrowid


def costes_hora(conn: sqlite3.Connection) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT h.id, h.persona_id, p.nombre AS persona, h.desde, h.coste_hora_cent, h.momento,"
        " a.nombre AS apuntado_por FROM obra_coste_hora h LEFT JOIN persona p ON p.id = h.persona_id"
        " JOIN persona a ON a.id = h.apuntado_por ORDER BY h.persona_id IS NOT NULL, p.nombre, h.desde DESC")]


def tarifa(conn: sqlite3.Connection, persona_id: int | None, dia: str) -> int | None:
    """Lo que costaba la hora el día del parte: la de la persona si la tiene; si no, la general; si no, None."""
    if persona_id is not None:
        f = conn.execute("SELECT coste_hora_cent FROM obra_coste_hora WHERE persona_id = ? AND desde <= ?"
                         " ORDER BY desde DESC LIMIT 1", (persona_id, dia)).fetchone()
        if f:
            return f[0]
    f = conn.execute("SELECT coste_hora_cent FROM obra_coste_hora WHERE persona_id IS NULL AND desde <= ?"
                     " ORDER BY desde DESC LIMIT 1", (dia,)).fetchone()
    return f[0] if f else None


def desvio_puntos(conn: sqlite3.Connection) -> int:
    f = conn.execute("SELECT desvio_puntos FROM centro").fetchone()
    return (f[0] if f and f[0] else None) or DESVIO_PUNTOS


def cambiar_desvio_puntos(conn: sqlite3.Connection, puntos: int | None) -> None:
    if puntos is not None:
        puntos = _cent(puntos, "el margen del aviso (puntos)", 1, 100)
    conn.execute("UPDATE centro SET desvio_puntos = ?", (puntos,))


# --- Gastos de la obra (subcontratas, maquinaria, material sin pedido y otros) -----------------------------------

def apuntar_gasto(conn: sqlite3.Connection, obra_id: int, persona_id: int, tipo: str, concepto: str,
                  factura_numero: str, factura_fecha, importe_cent: int, proveedor_id: int | None = None,
                  proveedor_nombre: str | None = None, linea_id: int | None = None,
                  momento: datetime | None = None, subcontrata_id: int | None = None) -> int:
    """La factura de una subcontrata, un alquiler o un gasto de la obra, sin IVA. No cambia: se anula.
    R7 (RE14): la de una subcontrata puede ir a la subcontrata apuntada en la obra (`subcontratas_obra`); entonces
    se paga a ella y la partida, si se dice, es una de las suyas."""
    momento = momento or datetime.now()
    if tipo not in TIPOS_GASTO:
        raise DatoNoValido(f"Tipo de gasto desconocido: «{tipo}».")
    concepto = _texto(concepto, "el concepto", 200)
    numero = _texto(factura_numero, "el número de la factura", 60, minimo=1)
    dia = _fecha(factura_fecha, "la fecha de la factura")
    if dia > momento.date().isoformat():
        raise DatoNoValido("La fecha de la factura no puede ser futura.")
    importe_cent = _cent(importe_cent, "el importe sin IVA", 1, 10000000000)
    with transaccion(conn):
        o = _obra(conn, obra_id)
        if o["estado"] not in ESTADOS_CON_COSTE:
            raise DatoNoValido(f"La obra {o['numero']} está {obras.ESTADOS[o['estado']].lower()}: sus gastos se "
                               "apuntan cuando el cliente la acepta.")
        if subcontrata_id is not None:
            if tipo != "subcontrata":
                raise DatoNoValido("Solo la factura de una subcontrata va a una subcontrata.")
            sub = conn.execute("SELECT * FROM obra_subcontrata WHERE id = ? AND obra_id = ?",
                               (subcontrata_id, obra_id)).fetchone()
            if not sub:
                raise NoEncontrado("Esa subcontrata no es de esta obra.")
            if sub["anulado_por"]:
                raise DatoNoValido("Esa subcontrata está anulada.")
            proveedor_id, nombre = sub["proveedor_id"], sub["nombre"]
            suyas = {f[0] for f in conn.execute("SELECT linea_id FROM obra_subcontrata_partida"
                                                " WHERE subcontrata_id = ?", (subcontrata_id,))}
            if linea_id is not None and suyas and linea_id not in suyas:
                raise DatoNoValido(f"Esa partida no es de las que hace {nombre} en esta obra.")
        elif proveedor_id is not None:
            p = conn.execute("SELECT nombre FROM proveedor WHERE id = ?", (proveedor_id,)).fetchone()
            if not p:
                raise NoEncontrado(f"No existe el proveedor {proveedor_id}.")
            nombre = p["nombre"]
        else:
            nombre = _texto(proveedor_nombre, "a quién se paga (proveedor o subcontrata)", 120)
        if linea_id is not None and linea_id not in {x["id"] for x in lineas_aceptadas(conn, obra_id)}:
            raise DatoNoValido("Esa partida no está en lo aceptado de esta obra.")
        if conn.execute("SELECT 1 FROM obra_gasto WHERE obra_id = ? AND proveedor_nombre = ? AND factura_numero = ?"
                        " AND anulado_por IS NULL", (obra_id, nombre, numero)).fetchone():
            raise DatoNoValido(f"La factura {numero} de {nombre} ya está apuntada en esta obra.")
        return conn.execute(
            "INSERT INTO obra_gasto (obra_id, tipo, proveedor_id, proveedor_nombre, concepto, factura_numero,"
            " factura_fecha, importe_cent, linea_id, persona_id, momento, subcontrata_id)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (obra_id, tipo, proveedor_id, nombre, concepto, numero, dia, importe_cent, linea_id, persona_id,
             momento.isoformat(timespec="seconds"), subcontrata_id)).lastrowid


def obra_de_gasto(conn: sqlite3.Connection, gasto_id: int) -> int:
    f = conn.execute("SELECT obra_id FROM obra_gasto WHERE id = ?", (gasto_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el gasto {gasto_id}.")
    return f[0]


def anular_gasto(conn: sqlite3.Connection, gasto_id: int, persona_id: int, nota: str,
                 momento: datetime | None = None) -> None:
    nota = _texto(nota, "por qué se anula", 300, minimo=3)
    with transaccion(conn):
        g = conn.execute("SELECT * FROM obra_gasto WHERE id = ?", (gasto_id,)).fetchone()
        if not g:
            raise NoEncontrado(f"No existe el gasto {gasto_id}.")
        if g["anulado_por"]:
            raise DatoNoValido("Ese gasto ya está anulado.")
        conn.execute("UPDATE obra_gasto SET anulado_por = ?, anulado_en = ?, nota_anulacion = ? WHERE id = ?",
                     (persona_id, (momento or datetime.now()).isoformat(timespec="seconds"), nota, gasto_id))


def gastos(conn: sqlite3.Connection, obra_id: int) -> list[dict]:
    salida = []
    for f in conn.execute(
        "SELECT g.*, p.nombre AS apuntado_por, l.descripcion AS partida, s.nombre AS subcontrata FROM obra_gasto g"
        " JOIN persona p ON p.id = g.persona_id LEFT JOIN obra_presupuesto_linea l ON l.id = g.linea_id"
        " LEFT JOIN obra_subcontrata s ON s.id = g.subcontrata_id"
        " WHERE g.obra_id = ? ORDER BY g.factura_fecha DESC, g.id DESC", (obra_id,)):
        d = dict(f)
        d["tipo_texto"] = TIPOS_GASTO[f["tipo"]]
        d["anulado"] = bool(f["anulado_por"])
        salida.append(d)
    return salida


# --- Coste real frente a lo presupuestado --------------------------------------------------------------------------

def _presupuestado(conn: sqlite3.Connection, obra_id: int) -> dict:
    p = po.aceptado(conn, obra_id)
    total, partes, sin = 0, dict.fromkeys(PARTES, 0), 0
    if p is not None:
        for ln in conn.execute(
            "SELECT l.* FROM obra_presupuesto_linea l JOIN obra_presupuesto_capitulo c ON c.id = l.capitulo_id"
            " WHERE c.presupuesto_id = ? AND c.aceptado = 1", (p["id"],)):
            total += ln["importe_cent"]
            if ln["mano_obra_cent"] is None:
                sin += ln["importe_cent"]
                continue
            for k in PARTES:
                partes[k] += po.importe(ln["cantidad_mil"], ln[f"{k}_cent"] or 0)
    return {"presupuesto_id": p["id"] if p else None, "numero": p["numero"] if p else None, "total_cent": total,
            "partes": partes, "sin_desglose_cent": sin}


def _horas(conn: sqlite3.Connection, obra_id: int) -> dict:
    coste, dec, sin_coste = 0, 0, 0
    for h in conn.execute(
        "SELECT h.horas_dec, h.persona_id, p.fecha FROM obra_parte_horas h JOIN obra_parte p ON p.id = h.parte_id"
        " WHERE p.obra_id = ? AND p.estado != 'anulado'", (obra_id,)):
        dec += h["horas_dec"]
        t = tarifa(conn, h["persona_id"], h["fecha"])
        if t is None:
            sin_coste += h["horas_dec"]
        else:
            coste += (h["horas_dec"] * t + 5) // 10  # décimas de hora × céntimos por hora, al céntimo
    return {"coste_cent": coste, "horas_dec": dec, "sin_coste_dec": sin_coste}


def _pedidos(conn: sqlite3.Connection, obra_id: int) -> dict:
    coste, sin_factura = 0, 0
    for p in conn.execute("SELECT id, factura_numero FROM obra_pedido WHERE obra_id = ? AND estado = 'recibido'",
                          (obra_id,)):
        if not p["factura_numero"]:
            sin_factura += 1
            continue
        for x in conn.execute("SELECT recibido_mil, coste_unit_cent FROM obra_pedido_linea WHERE pedido_id = ?",
                              (p["id"],)):
            if x["recibido_mil"] and x["coste_unit_cent"] is not None:
                coste += po.importe(x["recibido_mil"], x["coste_unit_cent"])
    return {"coste_cent": coste, "sin_factura": sin_factura}


def _avance(conn: sqlite3.Connection, o: sqlite3.Row, total_cent: int) -> int:
    """Lo ejecutado en puntos básicos (10000 = 100 %): lo certificado a origen de la última certificación vigente."""
    if o["estado"] in HECHAS:
        return 10000
    if not total_cent:
        return 0
    f = conn.execute(
        "SELECT c.origen_cent FROM obra_certificacion c WHERE c.obra_id = ?"
        " AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = c.factura_id)"
        " ORDER BY c.numero DESC LIMIT 1", (o["id"],)).fetchone()
    return min(10000, (f[0] * 10000) // total_cent) if f else 0


def calcular(conn: sqlite3.Connection, obra_id: int) -> dict:
    """Coste real de la obra frente a lo presupuestado, por partes, con el avance y los avisos de desvío."""
    o = _obra(conn, obra_id)
    pres = _presupuestado(conn, obra_id)
    horas, pedidos = _horas(conn, obra_id), _pedidos(conn, obra_id)
    real = dict.fromkeys(PARTES, 0)
    real["mano_obra"] = horas["coste_cent"]
    real["material"] = pedidos["coste_cent"]
    otros = 0
    for g in conn.execute("SELECT tipo, importe_cent FROM obra_gasto WHERE obra_id = ? AND anulado_por IS NULL",
                          (obra_id,)):
        parte = PARTE_DE_GASTO[g["tipo"]]
        if parte:
            real[parte] += g["importe_cent"]
        else:
            otros += g["importe_cent"]
    total_real = sum(real.values()) + otros
    total_pres = pres["total_cent"]
    avance = _avance(conn, o, total_pres)
    gastado = (total_real * 10000) // total_pres if total_pres else (10000 if total_real else 0)
    puntos = desvio_puntos(conn)
    avisos = []
    if total_pres and total_real > total_pres:
        avisos.append({"tipo": "pasado", "texto": f"El coste real ({po._eur(total_real)}) ya pasa de lo "
                       f"presupuestado ({po._eur(total_pres)}) en {po._eur(total_real - total_pres)}."})
    desglose_completo = bool(total_pres) and pres["sin_desglose_cent"] == 0
    if desglose_completo:
        for k, t in PARTES.items():
            if real[k] > pres["partes"][k]:
                avisos.append({"tipo": "parte", "parte": k, "texto": (
                    f"{t}: {po._eur(real[k])} de coste real y {po._eur(pres['partes'][k])} presupuestados"
                    + (" (no estaba en el presupuesto)." if not pres["partes"][k] else
                       f" ({po._eur(real[k] - pres['partes'][k])} de más)."))})
    if total_pres and gastado - avance > puntos * 100:
        avisos.append({"tipo": "avance", "texto": (
            f"Llevas gastado el {gastado // 100} % de lo presupuestado y la obra va por el "
            f"{avance // 100} % (lo certificado a origen): más de {puntos} puntos por delante.")})
    # R11 (F8 de la auditoría R10): cuánto dinero pesa el desvío, para ordenar las obras desviadas de más a menos
    # (un desvío de 23 € no va delante de uno de 770 €). Lo mayor de: lo que pasa el total, lo que pasan las partes y
    # lo que va el gasto por delante del avance más allá de los puntos permitidos. Un umbral para no avisar de desvíos
    # pequeños queda para los dueños (RP5): no se inventa.
    de_mas = 0
    if total_pres:
        de_mas = max(0, total_real - total_pres)
        if desglose_completo:
            de_mas = max(de_mas, sum(max(0, real[k] - pres["partes"][k]) for k in PARTES))
        if gastado - avance > puntos * 100:
            de_mas = max(de_mas, (gastado - avance - puntos * 100) * total_pres // 10000)
    faltan = []
    if horas["sin_coste_dec"]:
        faltan.append(f"{horas['sin_coste_dec'] / 10:g} h sin coste por hora apuntado (Gestión › Coste por hora)"
                      .replace(".", ","))
    if pedidos["sin_factura"]:
        faltan.append(f"{pedidos['sin_factura']} pedido(s) recibidos sin la factura del proveedor")
    if total_pres and not desglose_completo:
        faltan.append(f"{po._eur(pres['sin_desglose_cent'])} de lo presupuestado sin descompuesto: las partes no se "
                      "comparan")
    return {
        "obra": {"id": o["id"], "numero": o["numero"], "nombre": o["nombre"], "estado": o["estado"],
                 "estado_texto": obras.ESTADOS[o["estado"]]},
        "presupuesto": pres["numero"], "presupuestado_cent": total_pres,
        "partes": [{"clave": k, "texto": t, "presupuestado_cent": pres["partes"][k] if desglose_completo else None,
                    "real_cent": real[k]} for k, t in PARTES.items()],
        "otros_cent": otros, "real_cent": total_real,
        "margen_cent": total_pres - total_real if total_pres else None,
        "gastado_bp": gastado, "avance_bp": avance, "desvio_puntos": puntos,
        "horas_dec": horas["horas_dec"], "avisos": avisos, "incompleto": faltan, "de_mas_cent": de_mas,
        "desglose_completo": desglose_completo,
    }


def ver(conn: sqlite3.Connection, obra_id: int) -> dict:
    """Para el dueño y la oficina: el coste de la obra, sus gastos y lo que hace falta para apuntar otro."""
    r = calcular(conn, obra_id)
    o = _obra(conn, obra_id)
    r["gastos"] = gastos(conn, obra_id)
    r["tipos_gasto"] = TIPOS_GASTO
    r["puede_apuntar"] = o["estado"] in ESTADOS_CON_COSTE
    r["partidas"] = lineas_aceptadas(conn, obra_id)
    r["proveedores"] = [dict(f) for f in conn.execute(
        "SELECT id, nombre FROM proveedor WHERE activo = 1 ORDER BY nombre")]
    r["subcontratas"] = [dict(f) for f in conn.execute(  # R7: a qué subcontrata va la factura
        "SELECT id, nombre, objeto FROM obra_subcontrata WHERE obra_id = ? AND anulado_por IS NULL ORDER BY inicio, id",
        (obra_id,))]
    return r


def con_desvio(conn: sqlite3.Connection) -> list[dict]:
    """Obras abiertas con presupuesto aceptado y algún aviso de desvío (para la lista de obras y «Hoy»), de la que más
    dinero se desvía a la que menos (R11, F8)."""
    salida = []
    for o in conn.execute("SELECT id FROM obra WHERE estado IN ('aceptada', 'en_obra', 'parada', 'terminada')"
                          " ORDER BY id"):
        r = calcular(conn, o["id"])
        if r["avisos"]:
            salida.append({"obra_id": o["id"], "numero": r["obra"]["numero"], "nombre": r["obra"]["nombre"],
                           "avisos": [a["texto"] for a in r["avisos"]], "real_cent": r["real_cent"],
                           "presupuestado_cent": r["presupuestado_cent"], "de_mas_cent": r["de_mas_cent"]})
    salida.sort(key=lambda x: (-x["de_mas_cent"], x["obra_id"]))
    return salida
