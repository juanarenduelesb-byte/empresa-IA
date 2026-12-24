"""Gestión para autónomos: qué me deben, qué debo y los libros (GT3; GE4, GE5 y GE9 de
`servicios/empresas-y-autonomos/TERMINADO.md`; D-062, propuesta).

- **Pendiente** = total − retención − lo cobrado (o pagado). Nunca es negativo: si un cliente ha pagado de más, porque
  su factura se rectificó, sale aparte como dinero **por devolver**.
- **Los cobros cuelgan del presupuesto** y los pagos del número de recepción: rectificar o corregir no los pierde.
- **Efectivo:** desde 1.000 € no se cobra ni se paga nada en efectivo, tampoco una parte (Ley 7/2012, art. 7.Uno; ver
  `limite_efectivo.py`). La operación es el presupuesto aceptado entero o la factura del proveedor.
- **Aviso de cobro:** el programa lo escribe y una persona lo manda. No calcula intereses ni los 40 € de la Ley 3/2004,
  arts. 7 y 8: lo decide quien cobra.
- **Libros en CSV** con las columnas de la Orden HAC/773/2019, arts. 2 y 3. Una fila por tipo de IVA (la orden admite
  «varios asientos correlativos»). El concepto según el modelo del IRPF y el importe que es gasto van **vacíos**: los
  pone la gestoría. No hay modelos 303, 130 ni 111. Tampoco el libro de bienes de inversión.
Copia literal de la norma: `servicios/empresas-y-autonomos/gestion/normativa.md`. Borrador sin asesor fiscal.
"""

from __future__ import annotations

import csv
import io
import json
import sqlite3
from datetime import date, datetime, timedelta

from . import facturacion, gestion_factura, gestion_gasto, limite_efectivo
from . import presupuestos as pr
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .exportar import _texto as texto_csv
from .gestion_gasto import _Pago
from .presupuesto_obra import _dia, _eur, _texto

FORMAS = {"transferencia": "Transferencia", "tarjeta": "Tarjeta", "bizum": "Bizum", "efectivo": "Efectivo",
          "domiciliacion": "Domiciliación", "otra": "Otra"}
PROXIMOS_DIAS = 7
_TABLAS = {"cobros": "gestion_cobro", "pagos": "gestion_pago"}


def _fecha(texto: str, hoy: date) -> str:
    try:
        dia = date.fromisoformat(texto or "")
    except ValueError:
        raise DatoNoValido("La fecha no es válida.") from None
    if dia > hoy:
        raise DatoNoValido("La fecha no puede ser posterior a hoy.")
    if dia.year < hoy.year - gestion_factura.ANIOS_ATRAS:
        raise DatoNoValido("Esa fecha es de hace más de seis años: revísala.")
    return dia.isoformat()


def _comunes(importe_cent: int, forma: str, nota: str | None) -> str | None:
    if isinstance(importe_cent, bool) or not isinstance(importe_cent, int) or importe_cent <= 0:
        raise DatoNoValido("Escribe un importe mayor que cero.")
    if forma not in FORMAS:
        raise DatoNoValido("Elige cómo se ha pagado.")
    return _texto(nota, "la nota", 200)


# --- Lo que me deben -----------------------------------------------------------------------------------------------

def cobrado(conn: sqlite3.Connection, version_id: int) -> int:
    return conn.execute("SELECT IFNULL(SUM(CASE tipo WHEN 'cobro' THEN importe_cent ELSE -importe_cent END), 0)"
                        " FROM gestion_cobro WHERE version_id = ? AND anulado_en IS NULL", (version_id,)).fetchone()[0]


def cuenta(conn: sqlite3.Connection, version_id: int) -> dict:
    """Lo que hay que cobrar de un presupuesto facturado, lo cobrado, lo que falta y lo que sobra."""
    f = gestion_factura.vigente(conn, version_id)
    a_cobrar = f["total_cent"] - gestion_factura.de_factura_id(conn, f["id"])["retencion_cent"] if f else 0
    ya = cobrado(conn, version_id)
    return {"a_cobrar_cent": a_cobrar, "cobrado_cent": ya, "pendiente_cent": max(a_cobrar - ya, 0),
            "por_devolver_cent": max(ya - a_cobrar, 0)}


def cobrar(conn: sqlite3.Connection, version_id: int, persona_id: int, fecha: str, importe_cent: int, forma: str,
           nota: str | None = None, tipo: str = "cobro", momento: datetime | None = None) -> int:
    """Apunta un cobro, entero o a medias, o una devolución."""
    momento = momento or datetime.now()
    nota, dia = _comunes(importe_cent, forma, nota), _fecha(fecha, momento.date())
    with transaccion(conn):
        v = pr.version(conn, version_id)
        c = cuenta(conn, version_id)
        if tipo == "cobro":
            if gestion_factura.vigente(conn, version_id) is None:
                raise DatoNoValido(f"El presupuesto {v['numero']} no tiene factura: hazla antes de apuntar el cobro.")
            if importe_cent > c["pendiente_cent"]:
                raise DatoNoValido(f"Quedan {_eur(c['pendiente_cent'])} por cobrar: no se puede apuntar más.")
        elif tipo == "devolucion":
            if importe_cent > c["cobrado_cent"]:
                raise DatoNoValido(f"Has cobrado {_eur(c['cobrado_cent'])}: no se puede devolver más.")
        else:
            raise DatoNoValido("Es un cobro o una devolución.")
        limite_efectivo.comprobar([_Pago(forma)], v["aceptado_total_cent"], "Este trabajo")  # la devolución, también
        return conn.execute("INSERT INTO gestion_cobro (version_id, tipo, fecha, importe_cent, forma, nota, persona_id,"
                            " momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                            (version_id, tipo, dia, importe_cent, forma, nota, persona_id,
                             momento.isoformat(timespec="seconds"))).lastrowid


def movimientos(conn: sqlite3.Connection, tabla: str, clave) -> list[dict]:
    """Los cobros de un presupuesto o los pagos de un gasto, también los anulados."""
    campo = "version_id" if tabla == "cobros" else "recepcion"
    return [{**dict(x), "forma_texto": FORMAS[x["forma"]]} for x in conn.execute(
        f"SELECT m.*, p.nombre AS persona FROM {_TABLAS[tabla]} m JOIN persona p ON p.id = m.persona_id"  # noqa: S608
        f" WHERE m.{campo} = ? ORDER BY m.fecha, m.id", (clave,))]


def anular_movimiento(conn: sqlite3.Connection, tabla: str, mov_id: int, persona_id: int, motivo: str,
                      momento: datetime | None = None) -> sqlite3.Row:
    motivo = _texto(motivo, "el motivo", 200, 3)
    if not motivo:
        raise DatoNoValido("Di por qué lo anulas.")
    with transaccion(conn):
        m = conn.execute(f"SELECT * FROM {_TABLAS[tabla]} WHERE id = ?", (mov_id,)).fetchone()  # noqa: S608
        if m is None:
            raise NoEncontrado("No existe ese apunte.")
        if m["anulado_en"]:
            raise DatoNoValido("Ese apunte ya está anulado.")
        if tabla == "cobros" and m["tipo"] == "cobro" and cobrado(conn, m["version_id"]) < m["importe_cent"]:
            raise DatoNoValido("De ese cobro ya se ha devuelto dinero: anula antes la devolución.")
        conn.execute(f"UPDATE {_TABLAS[tabla]} SET anulado_en = ?, anulado_por = ?, motivo = ? WHERE id = ?",  # noqa: S608
                     ((momento or datetime.now()).isoformat(timespec="seconds"), persona_id, motivo, mov_id))
    return m


def por_cobrar(conn: sqlite3.Connection, hoy: date) -> list[dict]:
    """Facturas vigentes con algo pendiente: primero las que más tiempo llevan vencidas."""
    salida = []
    for f in gestion_factura.lista(conn, limite=-1):
        if f["rectifica"] or f["rectificada_por"]:
            continue
        c = cuenta(conn, f["version_id"])
        if c["pendiente_cent"]:
            salida.append({**{k: f[k] for k in ("id", "codigo", "fecha", "cliente", "cliente_id", "vencimiento",
                                                "version_id", "pres_id")}, **c, **_vence(f["vencimiento"], hoy)})
    return sorted(salida, key=lambda x: (x["vencimiento"], x["id"]))


def facturas(conn: sqlite3.Connection, hoy: date, pres_id: int | None = None) -> list[dict]:
    """Las facturas de Gestión, cada una con cómo va su cobro (para la lista)."""
    salida = []
    for f in gestion_factura.lista(conn, pres_id):
        estado = "rectifica" if f["rectifica"] else "rectificada" if f["rectificada_por"] else None
        if estado is None:
            c = cuenta(conn, f["version_id"])
            f["pendiente_cent"] = c["pendiente_cent"]
            estado = ("cobrada" if not c["pendiente_cent"] else "vencida" if f["vencimiento"] < hoy.isoformat()
                      else "a_medias" if c["cobrado_cent"] else "pendiente")
        salida.append({**f, "estado": estado})
    return salida


def _vence(vencimiento: str, hoy: date) -> dict:
    dias = (hoy - date.fromisoformat(vencimiento)).days
    return {"vencida": dias > 0, "dias": dias}


def por_devolver(conn: sqlite3.Connection) -> list[dict]:
    """Clientes que han pagado más de lo que dice su factura vigente (se rectificó y no se ha hecho otra, o es
    menor)."""
    salida = []
    for x in conn.execute("SELECT DISTINCT c.version_id, v.pres_id, v.numero, p.titulo, p.cliente_id,"
                          " TRIM(k.nombre || ' ' || IFNULL(k.apellidos, '')) AS cliente FROM gestion_cobro c"
                          " JOIN pres_version v ON v.id = c.version_id JOIN pres p ON p.id = v.pres_id"
                          " JOIN cliente k ON k.id = p.cliente_id ORDER BY c.version_id").fetchall():
        sobra = cuenta(conn, x["version_id"])["por_devolver_cent"]
        if sobra:
            salida.append({**dict(x), "por_devolver_cent": sobra})
    return salida


def aviso(conn: sqlite3.Connection, factura_id: int, hoy: date) -> dict:
    """El mensaje de cobro, preparado para que lo mande una persona. Sale de lo guardado; no lo escribe ninguna IA."""
    f = next((x for x in por_cobrar(conn, hoy) if x["id"] == factura_id), None)
    if f is None:
        raise DatoNoValido("Esa factura no tiene nada pendiente.")
    c = conn.execute("SELECT nombre, telefono, email FROM cliente WHERE id = ?", (f["cliente_id"],)).fetchone()
    d = json.loads(gestion_factura.de_factura_id(conn, factura_id)["datos"])
    vence = _dia(f["vencimiento"])
    # A una empresa o a una comunidad no se le habla por su «nombre de pila».
    empresa = gestion_factura.puede_retener(None, d["cliente"]["nif"])
    hola = "Hola:" if empresa else f"Hola, {c['nombre'].split()[0]}:"
    cuando = f"venció el {vence}" if f["vencida"] else ("vence hoy" if f["dias"] == 0 else f"vence el {vence}")
    parte = "" if not f["cobrado_cent"] else f" De los {_eur(f['a_cobrar_cent'])} me han llegado"\
        f" {_eur(f['cobrado_cent'])}."
    return {"codigo": f["codigo"], "telefono": c["telefono"], "email": c["email"],
            "asunto": f"Factura {f['codigo']}: {d['titulo']}",
            "texto": f"{hola}\nTe escribo por la factura {f['codigo']} de «{d['titulo']}», que {cuando}.{parte} Quedan"
                     f" {_eur(f['pendiente_cent'])}. Si ya la has pagado, no hagas caso de este mensaje y me dices la"
                     f" fecha. Si hay algún problema con ella, me llamas y lo vemos.\n{d['emisor']['nombre']}"}


# --- Lo que debo ---------------------------------------------------------------------------------------------------

def pagar(conn: sqlite3.Connection, gasto_id: int, persona_id: int, fecha: str, importe_cent: int, forma: str,
          nota: str | None = None, momento: datetime | None = None) -> int:
    """Apunta un pago al proveedor, entero o a medias."""
    momento = momento or datetime.now()
    nota, dia = _comunes(importe_cent, forma, nota), _fecha(fecha, momento.date())
    with transaccion(conn):
        g = gestion_gasto._vigente(conn, gasto_id)
        falta = g["total_cent"] - g["retencion_cent"] - gestion_gasto.pagado(conn, g["recepcion"])
        if importe_cent > falta:
            raise DatoNoValido(f"Quedan {_eur(falta)} por pagar: no se puede apuntar más.")
        limite_efectivo.comprobar([_Pago(forma)], g["total_cent"], "Esta compra")
        return conn.execute("INSERT INTO gestion_pago (recepcion, fecha, importe_cent, forma, nota, persona_id,"
                            " momento) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (g["recepcion"], dia, importe_cent, forma, nota, persona_id,
                             momento.isoformat(timespec="seconds"))).lastrowid


def por_pagar(conn: sqlite3.Connection, hoy: date) -> list[dict]:
    salida = []
    for g in conn.execute("SELECT * FROM gestion_gasto WHERE anulado_en IS NULL ORDER BY vencimiento, id").fetchall():
        a_pagar, ya = g["total_cent"] - g["retencion_cent"], gestion_gasto.pagado(conn, g["recepcion"])
        if a_pagar > ya:
            salida.append({**{k: g[k] for k in ("id", "recepcion", "proveedor_nombre", "numero", "concepto", "fecha",
                                                "vencimiento")}, "a_pagar_cent": a_pagar, "pagado_cent": ya,
                           "pendiente_cent": a_pagar - ya, **_vence(g["vencimiento"], hoy)})
    return salida


# --- Las dos cosas juntas ------------------------------------------------------------------------------------------

def _suma(filas: list[dict], clave: str = "pendiente_cent") -> int:
    return sum(x[clave] for x in filas)


def vista(conn: sqlite3.Connection, hoy: date) -> dict:
    cobrar_, pagar_ = por_cobrar(conn, hoy), por_pagar(conn, hoy)
    return {"cobrar": cobrar_, "pagar": pagar_, "devolver": por_devolver(conn), "formas": FORMAS,
            "sumas": {"cobrar_cent": _suma(cobrar_), "vencido_cent": _suma([x for x in cobrar_ if x["vencida"]]),
                      "pagar_cent": _suma(pagar_), "pagar_vencido_cent": _suma([x for x in pagar_ if x["vencida"]])}}


def hoy(conn: sqlite3.Connection, dia: date) -> dict:
    """Para «Hoy» del titular y administración (GEP1)."""
    v = vista(conn, dia)
    fin = (dia + timedelta(days=PROXIMOS_DIAS)).isoformat()
    semana = [x for x in v["pagar"] if x["vencimiento"] <= fin]
    # Los de los últimos doce meses: lo que todavía puede pedir la gestoría sin buscar en cajas.
    gastos = gestion_gasto.lista(conn, (dia - timedelta(days=365)).isoformat(), dia.isoformat(), sin_completar=True)
    return {"por_facturar": gestion_factura.por_facturar(conn), "vencidas": [x for x in v["cobrar"] if x["vencida"]],
            "pagos_semana": semana, "devolver": v["devolver"], "sin_completar": len(gastos["gastos"]), **v["sumas"]}


# --- Libros --------------------------------------------------------------------------------------------------------

VACIO = "La pone la gestoría"
INGRESOS = ("Número", "Fecha de expedición", "Fecha de la operación", "NIF del cliente", "Nombre del cliente",
            f"Concepto del modelo ({VACIO.lower()})", "Descripción", "Base imponible", "Tipo de IVA %", "Cuota de IVA",
            "Exento", "Tipo de retención %", "Retención", "Total", "Rectifica")
GASTOS = ("Recepción", "Número de la factura", "Fecha de expedición", "Fecha de la operación", "NIF del proveedor",
          "Nombre del proveedor", f"Concepto del modelo ({VACIO.lower()})", "Descripción", "Base imponible",
          "Tipo de IVA %", "Cuota de IVA", f"Importe que es gasto en el IRPF ({VACIO.lower()})", "Tipo de retención %",
          "Retención", "Total", "Justificante")


def _num(cent: int) -> str:
    return f"{'-' if cent < 0 else ''}{abs(cent) // 100},{abs(cent) % 100:02d}"


def _pct(bp: int) -> str:
    return f"{bp // 100},{bp % 100:02d}"


def _csv(titulos: tuple, filas: list[list]) -> str:
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    w.writerow(titulos)
    w.writerows([[texto_csv(x) if isinstance(x, str) else "" if x is None else x for x in f] for f in filas])
    return salida.getvalue()


def _periodo(desde: str, hasta: str) -> tuple[str, str]:
    try:
        a, b = date.fromisoformat(desde), date.fromisoformat(hasta)
    except ValueError:
        raise DatoNoValido("Las fechas del periodo no son válidas.") from None
    if b < a:
        raise DatoNoValido("La fecha final es anterior a la inicial.")
    return a.isoformat(), b.isoformat()


def libro_ingresos(conn: sqlite3.Connection, desde: str, hasta: str) -> str:
    """Orden HAC/773/2019, art. 2.2 y 2.3: una fila por tipo de IVA; las rectificativas, por separado y en negativo. Lo
    exento, la retención y el total van en la primera fila, para que cada columna sume lo que es."""
    filas = []
    for f in conn.execute(
            "SELECT f.*, g.fecha_operacion, g.retencion_bp, g.retencion_cent, g.datos, o.codigo AS rectifica"
            " FROM gestion_factura g JOIN factura f ON f.id = g.factura_id LEFT JOIN factura o ON o.id = f.rectifica_id"
            " WHERE f.fecha BETWEEN ? AND ? ORDER BY f.fecha, f.serie, f.numero", _periodo(desde, hasta)).fetchall():
        for i, (bp, base, cuota) in enumerate(facturacion.tipos_iva(conn, f)):
            filas.append([
                f["codigo"], _dia(f["fecha"]), _dia(f["fecha_operacion"]) if f["fecha_operacion"] != f["fecha"] else "",
                f["destinatario_nif"], f["destinatario_nombre"], "", json.loads(f["datos"])["titulo"], _num(base),
                _pct(bp), _num(cuota), _num(f["exento_cent"]) if i == 0 else "",
                _pct(f["retencion_bp"]) if i == 0 and f["retencion_bp"] else "",
                _num(f["retencion_cent"]) if i == 0 and f["retencion_bp"] else "",
                _num(f["total_cent"]) if i == 0 else "", f["rectifica"] or ""])
    return _csv(INGRESOS, filas)


def libro_gastos(conn: sqlite3.Connection, desde: str, hasta: str) -> str:
    """Orden HAC/773/2019, art. 3.1, con el número de recepción del RD 1624/1992, art. 64.1."""
    filas = []
    for g in conn.execute("SELECT * FROM gestion_gasto WHERE anulado_en IS NULL AND fecha BETWEEN ? AND ?"
                          " ORDER BY recepcion", _periodo(desde, hasta)).fetchall():
        for i, x in enumerate(conn.execute("SELECT * FROM gestion_gasto_iva WHERE gasto_id = ? ORDER BY tipo_bp DESC",
                                           (g["id"],)).fetchall()):
            nombre = gestion_gasto.CATEGORIAS.get(g["categoria"], g["categoria"])
            filas.append([
                g["recepcion"], g["numero"], _dia(g["fecha"]),
                _dia(g["fecha_operacion"]) if g["fecha_operacion"] else "",
                g["proveedor_nif"], g["proveedor_nombre"], "",
                f"{nombre}: {g['concepto']}" if g["concepto"] else nombre,
                _num(x["base_cent"]), _pct(x["tipo_bp"]), _num(x["cuota_cent"]), "",
                _pct(g["retencion_bp"]) if i == 0 and g["retencion_bp"] else "",
                _num(g["retencion_cent"]) if i == 0 and g["retencion_bp"] else "",
                _num(g["total_cent"]) if i == 0 else "", "sí" if g["adjunto_sha256"] else "no"])
    return _csv(GASTOS, filas)
