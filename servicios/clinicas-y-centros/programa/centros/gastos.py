"""Gastos del centro y resumen trimestral orientativo de IVA e ingresos y gastos (C3, N15).

Gastos:
- Cada gasto es una factura o recibo de un proveedor: fecha, categoría, proveedor, concepto, total con IVA y tipo
  de IVA. Base y cuota se calculan del total (lo que pone el papel), redondeando al céntimo. Si una factura lleva
  dos tipos de IVA, se apunta en dos líneas.
- El documento (foto o PDF) se guarda por su huella en la carpeta de archivos, igual que las fotos de las fichas
  (`archivos.py`): no se puede escribir fuera de la carpeta, se comprueba al leerlo y entra en las copias.
- Un gasto no se cambia: «corregir» apunta otro y deja el primero borrado con el motivo; «borrar» lo deja fuera de
  las cuentas con su motivo. Nada se pierde (lo impide la base, migración 0016).

Resumen trimestral (orientativo, para llevarlo a la gestoría, no para presentarlo):
- IVA repercutido: de lo cobrado en caja (tickets no anulados) en el trimestre, con el tipo del centro sobre lo
  no exento, como en la factura (`facturacion.py`). Un ticket anulado después deja de contar en su trimestre.
- IVA soportado: la cuota de los gastos del trimestre. Si el centro solo tiene ventas exentas (dental, fisio), ese
  IVA no se deduce y cuenta como gasto; si mezcla exentas y con IVA, hace falta la prorrata (Ley 37/1992, arts.
  102 a 106), que decide la gestoría: el resumen lo dice y no la calcula.
- Ingresos y gastos sin IVA, y su diferencia, del trimestre y acumulado del año. No calcula el pago fraccionado
  (modelo 130) ni el Impuesto sobre Sociedades: depende de cómo tribute el centro.
- Reformas (R11, F2 de la auditoría R10): las ventas suman también las facturas de las certificaciones de obra por
  su fecha de expedición (y restan sus rectificativas), cada una con su tipo y su cuota tal como salieron (10 % o 21 %,
  Ley 37/1992, arts. 90.Uno y 91.Uno.2.10.º). Las de inversión del sujeto pasivo (art. 84.Uno.2.º f) van aparte: sin
  cuota repercutida, solo su base en los ingresos. En qué casilla del modelo 303 va cada una lo dice la gestoría
  (las instrucciones del 303 no se han leído para esto): el resumen no lo pone.
Fuente de los plazos: instrucciones del modelo 303 de la AEAT
(https://sede.agenciatributaria.gob.es/Sede/todas-gestiones/impuestos-tasas/iva/modelo-303-iva-autoliquidacion_/instrucciones-2026.html).
"""

from __future__ import annotations

import base64
import binascii
import csv
import hashlib
import io
import sqlite3
from datetime import date, datetime
from pathlib import Path

from . import alojamientos_factura, archivos, facturacion, informes, venta_coches
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .exportar import _texto as texto_csv

# Categorías fijas (código, nombre, tipo de IVA habitual en puntos básicos). El tipo es solo la sugerencia del
# formulario: manda lo que diga la factura del proveedor.
CATEGORIAS = [
    ("alquiler", "Alquiler del local", 2100),
    ("suministros", "Luz, agua, teléfono e internet", 2100),
    ("producto", "Producto y material", 2100),
    ("equipos", "Equipos y mobiliario", 2100),
    ("personal", "Nóminas y Seguridad Social", 0),
    ("gestoria", "Gestoría y asesoría", 2100),
    ("publicidad", "Publicidad y web", 2100),
    ("seguros", "Seguros", 0),
    ("mantenimiento", "Reparaciones, limpieza y mantenimiento", 2100),
    ("banco", "Comisiones del banco y del datáfono", 0),
    ("tributos", "Impuestos y tasas", 0),
    ("formacion", "Formación", 2100),
    ("otros", "Otros gastos", 2100),
]
NOMBRE_CATEGORIA = {c: n for c, n, _ in CATEGORIAS}
TIPOS_IVA = (0, 400, 1000, 2100)
FORMAS_PAGO = ("efectivo", "tarjeta", "transferencia", "domiciliacion", "bizum")
MAX_ADJUNTO = archivos.MAX_BYTES


def desglosar(total_cent: int, tipo_iva_bp: int) -> tuple[int, int]:
    """(base, cuota) de un total con IVA incluido, redondeando la base al céntimo (la mitad hacia arriba)."""
    base = (total_cent * 10000 * 2 + (10000 + tipo_iva_bp)) // (2 * (10000 + tipo_iva_bp))
    return base, total_cent - base


def _texto(v: str | None, campo: str, maximo: int, obligatorio: bool = False) -> str | None:
    v = (v or "").strip()
    if not v:
        if obligatorio:
            raise DatoNoValido(f"Falta {campo}.")
        return None
    if len(v) > maximo:
        raise DatoNoValido(f"{campo[0].upper()}{campo[1:]} tiene como mucho {maximo} caracteres.")
    return v


def _guardar_adjunto(carpeta: Path | None, contenido_base64: str) -> tuple[str, str, int]:
    if carpeta is None:
        raise DatoNoValido("Este programa no tiene carpeta de archivos configurada: no se puede adjuntar.")
    try:
        datos = base64.b64decode(contenido_base64, validate=True)
    except (binascii.Error, ValueError):
        raise DatoNoValido("El documento no llega bien (base64 no válido).") from None
    if not datos:
        raise DatoNoValido("El documento está vacío.")
    if len(datos) > MAX_ADJUNTO:
        raise DatoNoValido(f"El documento pasa de {MAX_ADJUNTO // (1024 * 1024)} MB.")
    mime = archivos.tipo_mime(datos)
    if mime is None:
        raise DatoNoValido("Adjunta la factura como PDF o como foto (JPEG, PNG o WebP).")
    return archivos.escribir(Path(carpeta), datos), mime, len(datos)


def apuntar(conn: sqlite3.Connection, persona_id: int, fecha: str, categoria: str, proveedor: str,
            total_cent: int, tipo_iva_bp: int, concepto: str | None = None, numero_factura: str | None = None,
            forma_pago: str | None = None, adjunto_base64: str | None = None, carpeta: Path | None = None,
            corrige_id: int | None = None, momento: datetime | None = None) -> int:
    """Apunta un gasto y devuelve su id."""
    try:
        dia = date.fromisoformat(fecha)
    except (TypeError, ValueError):
        raise DatoNoValido("La fecha del gasto va en formato AAAA-MM-DD.") from None
    hoy = (momento or datetime.now()).date()
    if dia > hoy:
        raise DatoNoValido("La fecha del gasto no puede ser posterior a hoy.")
    if dia.year < hoy.year - 6:
        raise DatoNoValido("Ese gasto tiene más de seis años: revisa la fecha.")
    if categoria not in NOMBRE_CATEGORIA:
        raise DatoNoValido(f"Categoría desconocida: «{categoria}».")
    if tipo_iva_bp not in TIPOS_IVA:
        raise DatoNoValido("El IVA del gasto es del 0, 4, 10 o 21 %.")
    if not isinstance(total_cent, int) or total_cent <= 0:
        raise DatoNoValido("El total del gasto tiene que ser mayor que cero.")
    if total_cent > 100_000_000:
        raise DatoNoValido("Ese importe pasa de un millón de euros: revisa el total.")
    if forma_pago is not None and forma_pago not in FORMAS_PAGO:
        raise DatoNoValido(f"Forma de pago desconocida: «{forma_pago}».")
    proveedor = _texto(proveedor, "el proveedor", 120, obligatorio=True)
    concepto = _texto(concepto, "el concepto", 200)
    numero_factura = _texto(numero_factura, "el número de factura", 40)
    base, cuota = desglosar(total_cent, tipo_iva_bp)
    adjunto = _guardar_adjunto(carpeta, adjunto_base64) if adjunto_base64 else (None, None, None)
    with transaccion(conn):
        if corrige_id is not None:
            viejo = conn.execute("SELECT adjunto_sha256, adjunto_mime, adjunto_tamano, borrado_en FROM gasto"
                                 " WHERE id = ?", (corrige_id,)).fetchone()
            if viejo is None:
                raise NoEncontrado(f"No existe el gasto {corrige_id}.")
            if viejo["borrado_en"]:
                raise DatoNoValido("Ese gasto ya está borrado o corregido.")
            if adjunto[0] is None and viejo["adjunto_sha256"]:  # la corrección conserva el documento
                adjunto = (viejo["adjunto_sha256"], viejo["adjunto_mime"], viejo["adjunto_tamano"])
        ahora = (momento or datetime.now()).isoformat(timespec="seconds")
        gid = conn.execute(
            "INSERT INTO gasto (fecha, categoria, proveedor, concepto, numero_factura, base_cent, tipo_iva_bp,"
            " cuota_cent, total_cent, forma_pago, adjunto_sha256, adjunto_mime, adjunto_tamano, apuntado_por,"
            " apuntado_en, corrige_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (dia.isoformat(), categoria, proveedor, concepto, numero_factura, base, tipo_iva_bp, cuota, total_cent,
             forma_pago, *adjunto, persona_id, ahora, corrige_id)).lastrowid
        if corrige_id is not None:
            conn.execute("UPDATE gasto SET borrado_en = ?, borrado_por = ?, motivo_borrado = ? WHERE id = ?",
                         (ahora, persona_id, f"Corregido por el gasto {gid}", corrige_id))
    return gid


def borrar(conn: sqlite3.Connection, gasto_id: int, persona_id: int, motivo: str,
           momento: datetime | None = None) -> None:
    motivo = _texto(motivo, "el motivo", 200, obligatorio=True)
    with transaccion(conn):
        g = conn.execute("SELECT borrado_en FROM gasto WHERE id = ?", (gasto_id,)).fetchone()
        if g is None:
            raise NoEncontrado(f"No existe el gasto {gasto_id}.")
        if g["borrado_en"]:
            raise DatoNoValido("Ese gasto ya está borrado.")
        conn.execute("UPDATE gasto SET borrado_en = ?, borrado_por = ?, motivo_borrado = ? WHERE id = ?",
                     ((momento or datetime.now()).isoformat(timespec="seconds"), persona_id, motivo, gasto_id))


def _fechas(desde: str, hasta: str) -> tuple[str, str]:
    try:
        d, h = date.fromisoformat(desde), date.fromisoformat(hasta)
    except (TypeError, ValueError):
        raise DatoNoValido("Las fechas van en formato AAAA-MM-DD.") from None
    if h < d:
        raise DatoNoValido("La fecha final es anterior a la inicial.")
    return d.isoformat(), h.isoformat()


def lista(conn: sqlite3.Connection, desde: str, hasta: str, borrados: bool = False) -> dict:
    """Gastos del periodo (lo más nuevo primero) con totales y reparto por categoría."""
    d, h = _fechas(desde, hasta)
    filas = [dict(f) for f in conn.execute(
        "SELECT g.id, g.fecha, g.categoria, g.proveedor, g.concepto, g.numero_factura, g.base_cent, g.tipo_iva_bp,"
        " g.cuota_cent, g.total_cent, g.forma_pago, g.adjunto_mime, g.adjunto_tamano, g.apuntado_en,"
        " g.corrige_id, g.borrado_en, g.motivo_borrado, p.nombre AS apuntado_por"
        " FROM gasto g JOIN persona p ON p.id = g.apuntado_por WHERE g.fecha BETWEEN ? AND ?"
        + ("" if borrados else " AND g.borrado_en IS NULL") + " ORDER BY g.fecha DESC, g.id DESC", (d, h))]
    for f in filas:
        f["categoria_nombre"] = NOMBRE_CATEGORIA.get(f["categoria"], f["categoria"])
        f["tiene_adjunto"] = f.pop("adjunto_mime") is not None
    vigentes = [f for f in filas if not f["borrado_en"]]
    por_cat: dict[str, dict] = {}
    for f in vigentes:
        c = por_cat.setdefault(f["categoria"], {"categoria": f["categoria"], "nombre": f["categoria_nombre"],
                                               "numero": 0, "base_cent": 0, "cuota_cent": 0, "total_cent": 0})
        c["numero"] += 1
        for k in ("base_cent", "cuota_cent", "total_cent"):
            c[k] += f[k]
    totales = {k: sum(f[k] for f in vigentes) for k in ("base_cent", "cuota_cent", "total_cent")}
    return {"desde": d, "hasta": h, "gastos": filas, "por_categoria": sorted(por_cat.values(),
            key=lambda c: -c["total_cent"]), "totales": {**totales, "numero": len(vigentes)},
            "sin_documento": sum(1 for f in vigentes if not f["tiene_adjunto"])}


def adjunto(conn: sqlite3.Connection, carpeta: Path | None, gasto_id: int) -> tuple[str, bytes]:
    g = conn.execute("SELECT adjunto_sha256, adjunto_mime FROM gasto WHERE id = ?", (gasto_id,)).fetchone()
    if g is None:
        raise NoEncontrado(f"No existe el gasto {gasto_id}.")
    if not g["adjunto_sha256"] or carpeta is None:
        raise NoEncontrado("Ese gasto no tiene documento adjunto.")
    ruta = archivos._ruta(Path(carpeta), g["adjunto_sha256"])
    if not ruta.is_file():
        raise NoEncontrado("El documento no está en la carpeta del centro (¿se ha movido o borrado?).")
    datos = ruta.read_bytes()
    if hashlib.sha256(datos).hexdigest() != g["adjunto_sha256"]:
        raise DatoNoValido("El documento del disco no coincide con el que se guardó: se ha modificado.")
    return g["adjunto_mime"], datos


def _euros(cent: int) -> str:
    signo = "-" if cent < 0 else ""
    return f"{signo}{abs(cent) // 100},{abs(cent) % 100:02d}"


def lista_csv(conn: sqlite3.Connection, desde: str, hasta: str) -> str:
    """Libro de gastos para la gestoría (separado por «;», importes con coma decimal)."""
    r = lista(conn, desde, hasta)
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    w.writerow(["Fecha", "Proveedor", "Número de factura", "Categoría", "Concepto", "Base", "% IVA", "Cuota IVA",
                "Total", "Forma de pago", "Documento"])
    for g in sorted(r["gastos"], key=lambda g: (g["fecha"], g["id"])):
        w.writerow([f"{g['fecha'][8:10]}/{g['fecha'][5:7]}/{g['fecha'][:4]}", texto_csv(g["proveedor"]),
                    texto_csv(g["numero_factura"]), g["categoria_nombre"], texto_csv(g["concepto"]),
                    _euros(g["base_cent"]), f"{g['tipo_iva_bp'] // 100}", _euros(g["cuota_cent"]),
                    _euros(g["total_cent"]), g["forma_pago"] or "", "sí" if g["tiene_adjunto"] else "no"])
    return salida.getvalue()


# --- Resumen trimestral orientativo ---

def _trimestre(anio: int, t: int) -> tuple[str, str]:
    if t not in (1, 2, 3, 4) or not 2000 <= anio <= 2100:
        raise DatoNoValido("Elige un trimestre del 1 al 4 y un año válido.")
    ini = date(anio, 3 * t - 2, 1)
    fin = date(anio + (t == 4), 1 if t == 4 else 3 * t + 1, 1)
    return ini.isoformat(), date.fromordinal(fin.toordinal() - 1).isoformat()


def plazo(anio: int, t: int) -> str:
    """Plazo habitual de presentación del modelo 303 trimestral (instrucciones de la AEAT)."""
    return f"del 1 al 30 de enero de {anio + 1}" if t == 4 else \
        f"del 1 al 20 de {['abril', 'julio', 'octubre'][t - 1]} de {anio}"


CON_FACTURA = "EXISTS (SELECT 1 FROM factura x WHERE x.ticket_id = t.id)"


def _ventas(conn: sqlite3.Connection, d: str, h: str) -> dict:
    tipo = conn.execute("SELECT tipo_iva_bp FROM facturacion_config").fetchone()["tipo_iva_bp"]
    f = conn.execute(
        # Repaso del 26/12/2026: un ticket con factura que se anula en otro trimestre se resta en el de su
        # rectificativa, como en el libro. Antes desaparecía del trimestre en que se cobró, que ya estaba presentado.
        "WITH venta AS (SELECT id, substr(fecha, 1, 10) AS dia, 1 AS signo FROM ticket t"
        f" WHERE anulado = 0 OR {CON_FACTURA}"
        " UNION ALL SELECT id, (SELECT MAX(x.fecha) FROM factura x WHERE x.ticket_id = t.id AND x.tipo ="
        f" 'rectificativa'), -1 FROM ticket t WHERE anulado = 1 AND {CON_FACTURA})"
        " SELECT COALESCE(SUM(CASE WHEN l.exento_iva = 0 THEN v.signo * l.total_cent END), 0) AS gravado,"
        " COALESCE(SUM(CASE WHEN l.exento_iva = 1 THEN v.signo * l.total_cent END), 0) AS exento"
        " FROM linea_ticket l JOIN venta v ON v.id = l.ticket_id"
        " WHERE substr(v.dia, 1, 10) BETWEEN ? AND ?", (d, h)).fetchone()
    base, cuota = facturacion.base_y_cuota(f["gravado"], tipo) if f["gravado"] else (0, 0)
    por_tipo = {tipo: [base, cuota]} if f["gravado"] else {}
    # R11 (F2): las facturas de las certificaciones de obra (Reformas), con su tipo y su cuota tal como salieron.
    isp = 0
    for x in conn.execute(
            "SELECT f.tipo_iva_bp, f.inversion_sp, SUM(f.base_cent) AS base, SUM(f.cuota_cent) AS cuota"
            f" FROM factura f WHERE {informes.FACTURAS_OBRA} AND substr(f.fecha, 1, 10) BETWEEN ? AND ?"  # noqa: S608
            " GROUP BY f.tipo_iva_bp, f.inversion_sp", (d, h)):
        if x["inversion_sp"]:
            isp += x["base"]  # art. 84.Uno.2.º f: sin cuota repercutida
            continue
        t = por_tipo.setdefault(x["tipo_iva_bp"], [0, 0])
        t[0] += x["base"]
        t[1] += x["cuota"]
    # A7: las facturas de las estancias de Alojamientos (y sus rectificativas), con su tipo y su cuota tal como
    # salieron; las exentas (Ley 37/1992, art. 20.Uno.23.º) van con las ventas exentas.
    exento = f["exento"]
    for x in conn.execute(
            "SELECT f.tipo_iva_bp, SUM(f.base_cent) AS base, SUM(f.cuota_cent) AS cuota, SUM(f.exento_cent) AS exento"
            f" FROM factura f WHERE {alojamientos_factura.FACTURAS_ESTANCIA}"  # noqa: S608
            " AND substr(f.fecha, 1, 10) BETWEEN ? AND ? GROUP BY f.tipo_iva_bp", (d, h)):
        exento += x["exento"]
        if x["base"] or x["cuota"]:
            t = por_tipo.setdefault(x["tipo_iva_bp"], [0, 0])
            t[0] += x["base"]
            t[1] += x["cuota"]
    # Repaso del 24/12/2026: las de las órdenes del Taller y las de las cuotas de Fit, que no salen de un ticket.
    for x in conn.execute(
            f"SELECT f.* FROM factura f WHERE ({informes.FACTURAS_ORDEN} OR {informes.FACTURAS_CUOTA})"  # noqa: S608
            " AND substr(f.fecha, 1, 10) BETWEEN ? AND ?", (d, h)):
        exento += x["exento_cent"]
        for bp, base_x, cuota_x in facturacion.tipos_iva(conn, x):
            if base_x or cuota_x:
                t = por_tipo.setdefault(bp, [0, 0])
                t[0] += base_x
                t[1] += cuota_x
    # GT1: las facturas de Gestión (y sus rectificativas), que pueden llevar varios tipos de IVA.
    for x in conn.execute("SELECT f.* FROM factura f JOIN gestion_factura g ON g.factura_id = f.id"
                          " WHERE f.fecha BETWEEN ? AND ?", (d, h)):
        exento += x["exento_cent"]
        for bp, base_x, cuota_x in facturacion.tipos_iva(conn, x):
            if base_x or cuota_x:
                t = por_tipo.setdefault(bp, [0, 0])
                t[0] += base_x
                t[1] += cuota_x
    # K3: las ventas de coches (Concesionario). En REBU, la base y la cuota son las del margen (Ley 37/1992, art.
    # 137.Uno), que no salen en la factura.
    coches = venta_coches.impuestos(conn, d, h)
    if coches["base_cent"] or coches["cuota_cent"]:
        t = por_tipo.setdefault(2100, [0, 0])
        t[0] += coches["base_cent"]
        t[1] += coches["cuota_cent"]
    base_total = sum(v[0] for v in por_tipo.values())
    cuota_total = sum(v[1] for v in por_tipo.values())
    return {"tipo_iva_bp": tipo, "con_iva_cent": base_total + cuota_total, "base_cent": base_total,
            "cuota_cent": cuota_total, "exento_cent": exento, "inversion_sp_cent": isp,
            "coches": coches if any(coches.values()) else None,
            "por_tipo": [{"tipo_iva_bp": k, "base_cent": v[0], "cuota_cent": v[1]}
                         for k, v in sorted(por_tipo.items())]}


def _gastos(conn: sqlite3.Connection, d: str, h: str) -> dict:
    f = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(base_cent), 0) AS base, COALESCE(SUM(cuota_cent), 0)"
                     " AS cuota, COALESCE(SUM(total_cent), 0) AS total FROM gasto"
                     " WHERE borrado_en IS NULL AND fecha BETWEEN ? AND ?", (d, h)).fetchone()
    return {"numero": f["n"], "base_cent": f["base"], "cuota_cent": f["cuota"], "total_cent": f["total"]}


def _cuentas(ventas: dict, gastos: dict) -> dict:
    """Situación de IVA y diferencia de ingresos y gastos (sin IVA) de un periodo."""
    if ventas["con_iva_cent"] == 0 and ventas["exento_cent"] > 0:
        situacion = "exenta"
    elif ventas["con_iva_cent"] > 0 and ventas["exento_cent"] > 0:
        situacion = "mixta"
    else:
        situacion = "con_iva"
    # K3: el IVA de las compras de coches con factura y de sus gastos no está en Gastos: se suma al soportado.
    coches = ventas.get("coches") or {"soportado_cent": 0, "ingresos_cent": 0, "base_cent": 0, "coste_cent": 0}
    soportado = gastos["cuota_cent"] + coches["soportado_cent"]
    deducible = soportado if situacion == "con_iva" else 0
    # Sin derecho a deducir (exenta) el IVA soportado es más coste; en la mixta, la parte no deducible la decide
    # la prorrata: se cuenta todo como deducible solo en el resultado de IVA «sin prorrata», y se avisa.
    gastos_sin_iva = gastos["base_cent"] + (gastos["cuota_cent"] if situacion == "exenta" else 0)
    ingresos = ventas["base_cent"] + ventas["exento_cent"] + ventas.get("inversion_sp_cent", 0)
    # K3: de un coche en REBU se ingresa el precio menos la cuota (no solo la base, que es el margen), y lo que costó el
    # coche vendido (compra y gastos) cuenta cuando se vende, no cuando se compró.
    ingresos += coches["ingresos_cent"] - coches["base_cent"]
    gastos_sin_iva += coches["coste_cent"]
    return {
        "situacion_iva": situacion,
        "iva_repercutido_cent": ventas["cuota_cent"],
        "iva_soportado_cent": soportado,
        "iva_deducible_cent": deducible if situacion != "mixta" else soportado,
        "resultado_iva_cent": ventas["cuota_cent"] - (deducible if situacion != "mixta" else soportado),
        "ingresos_cent": ingresos,
        "gastos_cent": gastos_sin_iva,
        "diferencia_cent": ingresos - gastos_sin_iva,
    }


AVISOS = {
    "exenta": "Lo que vendes está exento de IVA: normalmente no presentas el IVA trimestral y el IVA de tus gastos "
              "no se recupera, así que aquí cuenta como gasto. Confírmalo con tu gestoría.",
    "mixta": "Vendes servicios exentos y cosas con IVA: solo se deduce una parte del IVA de los gastos (prorrata). "
             "El resultado de IVA de abajo lo deduce todo y es solo una referencia: la cifra la calcula tu gestoría.",
    "con_iva": "Resultado orientativo: positivo, a ingresar; negativo, a compensar o devolver. "
               "Lo presenta tu gestoría.",
}


def resumen_trimestre(conn: sqlite3.Connection, anio: int, t: int) -> dict:
    d, h = _trimestre(anio, t)
    ventas, gastos = _ventas(conn, d, h), _gastos(conn, d, h)
    ini_anio = f"{anio}-01-01"
    acumulado = _cuentas(_ventas(conn, ini_anio, h), _gastos(conn, ini_anio, h))
    cuentas = _cuentas(ventas, gastos)
    por_cat = lista(conn, d, h)["por_categoria"]
    return {
        "anio": anio, "trimestre": t, "desde": d, "hasta": h, "plazo_303": plazo(anio, t),
        "sin_factura": facturacion.sin_factura(conn, d, h),
        "ventas": ventas, "gastos": gastos, "gastos_por_categoria": por_cat, **cuentas,
        "aviso": AVISOS[cuentas["situacion_iva"]],
        "acumulado": {"desde": ini_anio, "hasta": h, "ingresos_cent": acumulado["ingresos_cent"],
                      "gastos_cent": acumulado["gastos_cent"], "diferencia_cent": acumulado["diferencia_cent"]},
        "nota": "Orientativo: revisar con la gestoría. Las ventas salen de la caja (tickets no anulados) y de las "
                "facturas de las certificaciones de obra, de las estancias, de las órdenes del taller y de las cuotas "
                "de los socios, si las hay, y los "
                "gastos de los apuntados aquí"
                + (" (y, de los coches, los de su ficha; lo que costó cada uno cuenta cuando se vende). Las ventas de"
                   " coches salen de sus facturas: en REBU, el IVA es solo el del margen (Ley 37/1992, art. 137.Uno)"
                   if ventas["coches"] else "") + ". No incluye el pago fraccionado (modelo 130) ni el Impuesto sobre "
                "Sociedades.",
    }


def resumen_csv(conn: sqlite3.Connection, anio: int, t: int) -> str:
    r = resumen_trimestre(conn, anio, t)
    sf = r["sin_factura"]
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    w.writerow([f"Resumen orientativo del {t}.º trimestre de {anio} (revisar con la gestoría)", ""])
    for etiqueta, v in (("Ventas con IVA (base)", r["ventas"]["base_cent"]),
                        ("IVA repercutido", r["iva_repercutido_cent"]),
                        ("Con inversión del sujeto pasivo (base, sin cuota)", r["ventas"]["inversion_sp_cent"]),
                        ("Ventas exentas", r["ventas"]["exento_cent"]),
                        *([(f"De esas ventas, {sf['tickets']} con ticket y sin factura (IVA incluido): no están en el"
                            " libro de facturas", sf["total_cent"])] if sf["tickets"] else []),
                        *([(f"De esas ventas, {sf['despues']} con factura de fecha posterior (IVA incluido): están en"
                            " el libro de después", sf["despues_cent"])] if sf["despues"] else []),
                        ("Gastos (base)", r["gastos"]["base_cent"]), ("IVA soportado", r["iva_soportado_cent"]),
                        ("IVA deducible (orientativo)", r["iva_deducible_cent"]),
                        ("Resultado de IVA (orientativo)", r["resultado_iva_cent"]),
                        ("Ingresos sin IVA", r["ingresos_cent"]), ("Gastos sin IVA deducible", r["gastos_cent"]),
                        ("Diferencia del trimestre", r["diferencia_cent"]),
                        ("Diferencia acumulada del año", r["acumulado"]["diferencia_cent"])):
        w.writerow([etiqueta, _euros(v)])
    w.writerow([])
    w.writerow(["Gastos por categoría", "Base", "IVA", "Total"])
    for c in r["gastos_por_categoria"]:
        w.writerow([c["nombre"], _euros(c["base_cent"]), _euros(c["cuota_cent"]), _euros(c["total_cent"])])
    w.writerow([])
    w.writerow([r["aviso"]])
    w.writerow([r["nota"]])
    return salida.getvalue()
