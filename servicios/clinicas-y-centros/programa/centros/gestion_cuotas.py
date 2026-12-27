"""Gestión para autónomos: lo que se cobra cada cierto tiempo (E2; GE2 de
`servicios/empresas-y-autonomos/TERMINADO.md`; D-062, propuesta).

- **Sale de un presupuesto aceptado** que dice cada cuánto se cobra: lo que firmó el cliente. No se teclea un precio
  aparte ni se factura algo que no aceptó. Si cambia el precio, se termina y se hace otro presupuesto.
- **El programa prepara; una persona aprueba.** Cuando llega el día, la cuota aparece preparada en «Facturas» y en
  «Hoy». Hasta que alguien pulsa no hay factura, ni número, ni nada mandado. Emitir es un acto fiscal.
- **Un periodo, una factura.** Lo asegura la base. Si se rectifica, el periodo queda otra vez preparado. Uno que no toca
  (vacaciones, una avería) se salta con su motivo.
- **Al empezar o al acabar** cada periodo: lo elige el autónomo al ponerla en marcha. La factura dice de qué días es y
  lleva como fecha de la operación ese día (RD 1619/2012, art. 6.1.i).
- Cada cuota es la factura común de siempre (`gestion_factura`), con su cobro aparte.
Borrador sin asesor fiscal: ver las preguntas de `servicios/empresas-y-autonomos/gestion/normativa.md`.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta

from . import gestion_factura as gf
from . import presupuestos as pr
from . import presupuestos_firma as pf
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .garantia_taller import sumar_meses
from .presupuesto_obra import _dia, _texto

COBRA = {"antes": "Al empezar cada periodo", "despues": "Al acabar cada periodo"}
MAX_PERIODOS = 600


def _cuota(conn: sqlite3.Connection, version_id: int) -> sqlite3.Row:
    q = conn.execute("SELECT * FROM gestion_cuota WHERE version_id = ?", (version_id,)).fetchone()
    if q is None:
        raise NoEncontrado("Ese presupuesto no tiene cuotas en marcha.")
    return q


def por_empezar(conn: sqlite3.Connection) -> list[dict]:
    """Aceptados que se cobran cada cierto tiempo y todavía no tienen día de la primera factura."""
    return [dict(x) for x in conn.execute(
        "SELECT v.id AS version_id, v.pres_id, v.numero, p.titulo, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, ''))"
        " AS cliente, v.aceptado_total_cent AS total_cent, json_extract(v.datos, '$.cada') AS cada,"
        " substr(v.decidido_en, 1, 10) AS aceptado_el FROM pres_version v JOIN pres p ON p.id = v.pres_id"
        " JOIN cliente c ON c.id = p.cliente_id WHERE v.estado = 'aceptado' AND json_extract(v.datos, '$.cada') IS NOT"
        " NULL AND v.id NOT IN (SELECT version_id FROM pres_anulacion)"
        " AND v.id NOT IN (SELECT version_id FROM gestion_cuota) ORDER BY v.decidido_en, v.id")]


def propuesta(conn: sqlite3.Connection, version_id: int, hoy: date) -> dict:
    """Lo que hay que decidir para ponerla en marcha."""
    x = next((x for x in por_empezar(conn) if x["version_id"] == version_id), None)
    if x is None:
        raise DatoNoValido("Solo se pone en marcha un presupuesto aceptado que diga cada cuánto se cobra.")
    d = json.loads(pr.version(conn, version_id)["datos"])
    cliente = pr._destinatario(conn, pr.cliente_de(conn, x["pres_id"]))
    retiene, empresa = gf.puede_retener(d["contrato"], cliente["nif"]), d["contrato"] == "empresa"
    return {**x, "cada_texto": pr.CADA[x["cada"]], "cliente_id": pr.cliente_de(conn, x["pres_id"]),
            "entre_empresas": empresa, "plazo_dias": gf.PLAZO_EMPRESAS if empresa else 0, "cobra": COBRA,
            "hoy": hoy.isoformat(), "retencion_bp": d["retencion_bp"] if retiene else 0,
            "retenciones": {str(k): t for k, t in gf.RETENCIONES.items()} if retiene else {"0": gf.RETENCIONES[0]}}


def empezar(conn: sqlite3.Connection, version_id: int, persona_id: int, desde: str, cobra: str = "antes",
            plazo_dias: int = 0, retencion_bp: int = 0, momento: datetime | None = None) -> None:
    momento = momento or datetime.now()
    hoy = momento.date()
    with transaccion(conn):
        p = propuesta(conn, version_id, hoy)
        dia = gf._fecha(desde, "El día en que empieza")
        if not date.fromisoformat(p["aceptado_el"]) - timedelta(days=31) <= dia <= hoy + timedelta(days=366):
            raise DatoNoValido("El primer día no puede ser más de un mes antes de que aceptara el presupuesto, ni pasar"
                               " de un año: revisa la fecha.")
        if cobra not in COBRA:
            raise DatoNoValido("Se cobra al empezar cada periodo o al acabarlo.")
        if isinstance(plazo_dias, bool) or not isinstance(plazo_dias, int) or not 0 <= plazo_dias <= gf.PLAZO_MAXIMO:
            raise DatoNoValido("El plazo para pagar va de 0 a 60 días (entre empresas, Ley 3/2004, art. 4.3).")
        if isinstance(retencion_bp, bool) or str(retencion_bp) not in p["retenciones"]:
            raise DatoNoValido("Esa retención no vale para este cliente (RD 439/2007, arts. 76.1 y 95).")
        conn.execute("INSERT INTO gestion_cuota (version_id, cada, desde, cobra, plazo_dias, retencion_bp, persona_id,"
                     " momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                     (version_id, p["cada"], dia.isoformat(), cobra, plazo_dias, retencion_bp, persona_id,
                      momento.isoformat(timespec="seconds")))


def _periodos(q: sqlite3.Row):
    """(primer día, último día, día en que se factura) de cada periodo, uno detrás de otro."""
    desde, meses = date.fromisoformat(q["desde"]), pr.MESES[q["cada"]]
    for k in range(MAX_PERIODOS):
        # Siempre desde el primer día: si no, el 31 se quedaría en 28 después de febrero.
        ini, fin = sumar_meses(desde, meses * k), sumar_meses(desde, meses * (k + 1)) - timedelta(days=1)
        if q["hasta"] and ini.isoformat() > q["hasta"]:
            return
        yield ini, fin, ini if q["cobra"] == "antes" else fin


def situacion(conn: sqlite3.Connection, version_id: int, hoy: date) -> dict:
    """Las cuotas que ya tocan y no se han hecho, y cuándo toca la siguiente."""
    q = _cuota(conn, version_id)
    if pr.anulacion(conn, version_id):  # terminada y anulada: ya no se factura nada
        return {"preparadas": [], "siguiente": None}
    hechos = {x[0] for x in conn.execute(
        "SELECT c.periodo FROM gestion_cuota_factura c JOIN gestion_vigente v ON v.factura_id = c.factura_id"
        " WHERE c.version_id = ? UNION SELECT periodo FROM gestion_cuota_salto WHERE version_id = ?"
        " AND anulado_en IS NULL",
        (version_id, version_id)).fetchall()}
    preparadas, siguiente = [], None
    for ini, fin, toca in _periodos(q):
        if toca > hoy:
            siguiente = toca.isoformat()
            break
        if ini.isoformat() not in hechos:
            preparadas.append({"version_id": version_id, "periodo": ini.isoformat(), "hasta": fin.isoformat(),
                               "toca": toca.isoformat()})
    return {"preparadas": preparadas, "siguiente": siguiente}


def lista(conn: sqlite3.Connection, hoy: date) -> dict:
    """Todo lo de las cuotas para la pantalla de facturas."""
    cuotas, preparadas = [], []
    for q in conn.execute(
            "SELECT q.*, v.pres_id, v.numero, v.datos, v.aceptado_total_cent AS total_cent, p.titulo,"
            " TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente, (SELECT COUNT(*) FROM gestion_vigente g"
            " WHERE g.version_id = q.version_id) AS hechas FROM gestion_cuota q JOIN pres_version v ON v.id ="
            " q.version_id JOIN pres p ON p.id = v.pres_id JOIN cliente c ON c.id = p.cliente_id"
            " WHERE q.version_id NOT IN (SELECT version_id FROM pres_anulacion)"
            " ORDER BY q.hasta IS NOT NULL, p.titulo, q.version_id").fetchall():
        s = situacion(conn, q["version_id"], hoy)
        x = {k: q[k] for k in ("version_id", "pres_id", "numero", "titulo", "cliente", "total_cent", "cada", "desde",
                               "cobra", "hasta", "fin_motivo", "hechas")}
        cuotas.append({**x, "cada_texto": pr.CADA[q["cada"]], "siguiente": s["siguiente"],
                       "preparadas": len(s["preparadas"]), "saltadas": [dict(y) for y in conn.execute(
                           "SELECT periodo, motivo FROM gestion_cuota_salto WHERE version_id = ? AND anulado_en IS NULL"
                           " ORDER BY periodo", (q["version_id"],))]})
        preparadas += [{**{k: x[k] for k in ("pres_id", "numero", "titulo", "cliente", "total_cent")}, **y}
                       for y in s["preparadas"]]
    return {"por_empezar": [{**x, "cada_texto": pr.CADA[x["cada"]]} for x in por_empezar(conn)], "cuotas": cuotas,
            "preparadas": sorted(preparadas, key=lambda x: (x["toca"], x["version_id"]))}


def _preparada(conn: sqlite3.Connection, version_id: int, periodo: str, hoy: date) -> dict:
    x = next((x for x in situacion(conn, version_id, hoy)["preparadas"] if x["periodo"] == periodo), None)
    if x is None:
        raise DatoNoValido("Esa cuota ya está hecha, se saltó o todavía no toca: mira la lista otra vez.")
    return x


def facturar(conn: sqlite3.Connection, cuales: list[tuple[int, str]], persona_id: int,
             momento: datetime | None = None) -> list[int]:
    """Hace las facturas de las cuotas que ha aprobado una persona: (presupuesto, primer día). Todas o ninguna."""
    momento = momento or datetime.now()
    hoy = momento.date()
    if not cuales:
        raise DatoNoValido("Elige al menos una cuota.")
    with transaccion(conn):
        return [_una(conn, version_id, _preparada(conn, version_id, periodo, hoy), persona_id, momento)
                for version_id, periodo in cuales]


def _una(conn: sqlite3.Connection, version_id: int, x: dict, persona_id: int, momento: datetime) -> int:
    hoy, q, v = momento.date(), _cuota(conn, version_id), pr.version(conn, version_id)
    if pr.anulacion(conn, version_id) or not pf.verificar(conn, version_id):
        raise DatoNoValido(f"El presupuesto {v['numero']} está anulado o no coincide con lo que se aceptó.")
    o, lineas = json.loads(v["datos"]), gf._lineas(conn, version_id)
    cliente_id = pr.cliente_de(conn, v["pres_id"])
    cliente = pr._destinatario(conn, cliente_id)
    if falta := gf._falta(conn, v, o, lineas, cliente, []):
        raise DatoNoValido(f"{v['numero']}, {o['titulo']}: {' '.join(falta)}")
    if q["retencion_bp"] and not gf.puede_retener(o["contrato"], cliente["nif"]):
        raise DatoNoValido(f"{v['numero']}: lleva retención y este cliente ya no retiene (RD 439/2007, art. 76.1)."
                           " Termina la cuota y haz otro presupuesto.")
    t = pr.totales(lineas, o["descuento_bp"], q["retencion_bp"])
    if t["total_cent"] != v["aceptado_total_cent"]:
        raise DatoNoValido("Las cuentas no dan lo que aceptó el cliente: no se factura.")
    vence = max(date.fromisoformat(x["toca"]) + timedelta(days=q["plazo_dias"]), hoy)
    d = {"rectifica": None, "fecha": hoy.isoformat(), "fecha_operacion": x["toca"], "vencimiento": vence.isoformat(),
         "emisor": pr._emisor(conn), "cliente": cliente, "titulo": o["titulo"], "lugar": o["lugar"],
         "presupuesto": v["numero"], "descuento_bp": o["descuento_bp"], "retencion_bp": q["retencion_bp"],
         "totales": t, "plantilla": gf.PLANTILLA_CUOTA, "periodo": {"desde": x["periodo"], "hasta": x["hasta"]},
         "exencion": o["sin_iva_motivo"] if any(ln["iva_bp"] == 0 for ln in lineas) else None}
    fid = gf._guardar(conn, v, d, lineas, persona_id, cliente_id, momento, "completa", None)
    # Si sustituye a una rectificada, lo que se cobró de aquella es de esta: es el mismo periodo.
    conn.execute("INSERT INTO gestion_cobro_factura (cobro_id, factura_id) SELECT DISTINCT x.cobro_id, ? FROM"
                 " gestion_cobro_factura x JOIN gestion_cuota_factura c ON c.factura_id = x.factura_id"
                 " JOIN gestion_cobro m ON m.id = x.cobro_id WHERE c.version_id = ? AND c.periodo = ?"
                 " AND m.anulado_en IS NULL", (fid, version_id, x["periodo"]))
    return fid


def saltar(conn: sqlite3.Connection, version_id: int, periodo: str, persona_id: int, motivo: str,
           momento: datetime | None = None) -> None:
    """Este periodo no se factura. Se conserva con el motivo y ya no vuelve a salir."""
    momento = momento or datetime.now()
    motivo = _texto(motivo, "el motivo", 200, 3)
    if not motivo:
        raise DatoNoValido("Di por qué no se factura.")
    with transaccion(conn):
        _preparada(conn, version_id, periodo, momento.date())
        conn.execute("INSERT INTO gestion_cuota_salto (version_id, periodo, motivo, persona_id, momento)"
                     " VALUES (?, ?, ?, ?, ?)",
                     (version_id, periodo, motivo, persona_id, momento.isoformat(timespec="seconds")))


def recuperar(conn: sqlite3.Connection, version_id: int, periodo: str, persona_id: int,
              momento: datetime | None = None) -> None:
    """Se saltó por error: vuelve a salir preparada. Queda apuntado quién lo hizo."""
    if not conn.execute("UPDATE gestion_cuota_salto SET anulado_en = ?, anulado_por = ? WHERE version_id = ? AND"
                        " periodo = ? AND anulado_en IS NULL",
                        ((momento or datetime.now()).isoformat(timespec="seconds"), persona_id, version_id,
                         periodo)).rowcount:
        raise DatoNoValido("Esa cuota no está saltada.")


def reanudar(conn: sqlite3.Connection, version_id: int) -> None:
    """Quita el último día, si se puso mal: después se puede volver a terminar."""
    if _cuota(conn, version_id)["hasta"] is None:
        raise DatoNoValido("Esa cuota no tiene último día.")
    if pr.anulacion(conn, version_id):
        raise DatoNoValido("Ese presupuesto está anulado.")
    conn.execute("UPDATE gestion_cuota SET hasta = NULL, fin_motivo = NULL, fin_por = NULL, fin_momento = NULL"
                 " WHERE version_id = ?", (version_id,))


def terminar(conn: sqlite3.Connection, version_id: int, persona_id: int, hasta: str, motivo: str,
             momento: datetime | None = None) -> None:
    """Último día del servicio: no se prepara ningún periodo que empiece después. El último va entero: el programa no
    reparte días sueltos."""
    momento = momento or datetime.now()
    motivo = _texto(motivo, "el motivo", 200, 3)
    if not motivo:
        raise DatoNoValido("Di por qué se termina.")
    with transaccion(conn):
        q = _cuota(conn, version_id)
        if q["hasta"]:
            raise DatoNoValido(f"Esa cuota ya termina el {_dia(q['hasta'])}.")
        fin = gf._fecha(hasta, "El último día")
        if fin < date.fromisoformat(q["desde"]) - timedelta(days=1):
            raise DatoNoValido("El último día no puede ser anterior al primero.")
        ultima = conn.execute("SELECT MAX(c.periodo) FROM gestion_cuota_factura c JOIN gestion_vigente v"
                              " ON v.factura_id = c.factura_id WHERE c.version_id = ?", (version_id,)).fetchone()[0]
        if ultima and ultima > fin.isoformat():
            raise DatoNoValido(f"Ya está facturado el periodo que empieza el {_dia(ultima)}: rectifica antes esa"
                               " factura, o pon un día posterior.")
        conn.execute("UPDATE gestion_cuota SET hasta = ?, fin_motivo = ?, fin_por = ?, fin_momento = ?"
                     " WHERE version_id = ?", (fin.isoformat(), motivo, persona_id,
                                               momento.isoformat(timespec="seconds"), version_id))
