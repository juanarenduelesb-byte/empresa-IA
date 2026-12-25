"""Gestión para autónomos: los gastos (GT2; GE8 de `servicios/empresas-y-autonomos/TERMINADO.md`; D-062, propuesta).

- **Lo que pide el libro de gastos** (Orden HAC/773/2019, art. 3.1): número, fechas, proveedor con su NIF, base, tipo y
  cuota de cada IVA y la retención. Más el número de recepción (RD 1624/1992, art. 64.1), que pone el programa.
- **Se copia del papel.** Se escribe la base de cada tipo y sale la cuota; si la factura redondea de otra manera, se
  corrige hasta cinco céntimos por tipo. Más diferencia es un error al copiar y no se admite.
- **La misma factura dos veces avisa:** mismo proveedor y número, o mismo proveedor, día y total si no hay número. Se
  puede apuntar diciendo que es otra. También avisa si el archivo ya es el justificante de otro gasto.
- **Un gasto no cambia.** Corregir apunta otro con el mismo número de recepción y anula el primero; anular pide motivo.
- **Proveedores**, los de `proveedor` (migración 0039). El NIF se apunta una vez; otro distinto avisa.
- **No dice qué es deducible.** Avisa de lo que le falta al justificante, y lo demás es de la gestoría.
Copia literal de la norma: `servicios/empresas-y-autonomos/gestion/normativa.md`. Borrador sin asesor fiscal.
"""

from __future__ import annotations

import re
import sqlite3
from collections import namedtuple
from datetime import date, datetime
from pathlib import Path

from . import archivos, limite_efectivo
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .gastos import _guardar_adjunto
from .presupuesto_obra import _dia, _eur, _redondea, _texto

CATEGORIAS = {
    "material": "Material y piezas", "subcontratas": "Otros profesionales y subcontratas", "herramienta": "Herramienta",
    "vehiculo": "Vehículo y combustible", "alquiler": "Alquiler", "suministros": "Luz, agua, teléfono e internet",
    "personal": "Nóminas y Seguridad Social", "autonomos": "Cuota de autónomos", "gestoria": "Gestoría y asesoría",
    "seguros": "Seguros", "publicidad": "Publicidad y web", "banco": "Comisiones del banco", "tributos": "Tasas e"
        " impuestos",
    "formacion": "Formación", "otros": "Otros",
}
TIPOS_IVA = {2100: "21 %", 1000: "10 %", 400: "4 %", 0: "Sin IVA"}
_Pago = namedtuple("_Pago", "forma")
MARGEN_CENT = 5  # lo que puede variar la cuota de cada tipo por cómo redondea el proveedor


def _fecha(texto: str | None, nombre: str) -> date:
    try:
        return date.fromisoformat(texto or "")
    except ValueError:
        raise DatoNoValido(f"{nombre} no es una fecha válida.") from None


def _nif(valor: str | None) -> str | None:
    nif = re.sub(r"[\s.\-]", "", valor or "").upper()
    if nif and not re.fullmatch(r"[A-Z0-9]{5,20}", nif):
        raise DatoNoValido("El NIF del proveedor lleva solo letras y números.")
    return nif or None


# --- Proveedores ---------------------------------------------------------------------------------------------------

def _proveedor(conn: sqlite3.Connection, nombre: str, nif: str | None, persona_id: int, ahora: str) -> sqlite3.Row:
    """El proveedor de ese nombre (sin distinguir mayúsculas); si no está, se da de alta."""
    f = next((x for x in conn.execute("SELECT * FROM proveedor") if x["nombre"].casefold() == nombre.casefold()), None)
    if f is None:
        pid = conn.execute("INSERT INTO proveedor (nombre, nif, persona_id, creado) VALUES (?, ?, ?, ?)",
                           (nombre, nif, persona_id, ahora)).lastrowid
    else:
        pid = f["id"]
        if nif and not f["nif"]:
            conn.execute("UPDATE proveedor SET nif = ? WHERE id = ?", (nif, pid))
        elif nif and _nif(f["nif"]) != nif:
            raise DatoNoValido(f"«{f['nombre']}» tiene apuntado el NIF {f['nif']}. Si es otra empresa, ponle otro"
                               " nombre; si estaba mal, corrígelo en Proveedores.")
    return conn.execute("SELECT * FROM proveedor WHERE id = ?", (pid,)).fetchone()


def cambiar_nif(conn: sqlite3.Connection, proveedor_id: int, nif: str) -> None:
    """Corrige el NIF del proveedor. Los gastos ya apuntados conservan el que tenían: se corrigen uno a uno."""
    limpio = _nif(nif)
    if not limpio:
        raise DatoNoValido("Escribe el NIF del proveedor.")
    if not conn.execute("UPDATE proveedor SET nif = ? WHERE id = ?", (limpio, proveedor_id)).rowcount:
        raise NoEncontrado(f"No existe el proveedor {proveedor_id}.")


def proveedores(conn: sqlite3.Connection) -> list[dict]:
    return [dict(x) for x in conn.execute(
        "SELECT p.id, p.nombre, p.nif, COUNT(g.id) AS gastos, IFNULL(SUM(g.total_cent), 0) AS total_cent,"
        " MAX(g.fecha) AS ultimo, (SELECT categoria FROM gestion_gasto u WHERE u.proveedor_id = p.id AND u.anulado_en"
        " IS NULL ORDER BY u.fecha DESC, u.id DESC LIMIT 1) AS categoria FROM proveedor p LEFT JOIN gestion_gasto g"
        " ON g.proveedor_id = p.id AND g.anulado_en IS NULL WHERE p.activo = 1 GROUP BY p.id ORDER BY p.nombre")]


# --- Apuntar, corregir y anular ------------------------------------------------------------------------------------

def _desglose(lineas: list[dict]) -> list[tuple[int, int, int]]:
    """Tipo, base y cuota de cada IVA, comprobados. Sin `cuota_cent`, la calcula."""
    salida: dict[int, tuple[int, int]] = {}
    for ln in lineas:
        tipo, base, cuota = ln.get("tipo_bp"), ln.get("base_cent"), ln.get("cuota_cent")
        if tipo not in TIPOS_IVA or isinstance(tipo, bool):
            raise DatoNoValido("El IVA del gasto es del 21, del 10 o del 4 %, o sin IVA.")
        if tipo in salida:
            raise DatoNoValido(f"El IVA «{TIPOS_IVA[tipo]}» está dos veces: suma sus bases en una línea.")
        if isinstance(base, bool) or not isinstance(base, int) or not 0 < base <= 100_000_000:
            raise DatoNoValido("La base tiene que ser mayor que cero y menor de un millón de euros.")
        exacta = _redondea(base * tipo, 10000)
        if cuota is None:
            cuota = exacta
        if isinstance(cuota, bool) or not isinstance(cuota, int) or cuota < 0 or abs(cuota - exacta) > (
                MARGEN_CENT if tipo else 0):
            raise DatoNoValido(f"La cuota al {TIPOS_IVA[tipo]} de {_eur(base)} sería {_eur(exacta)}: revisa lo que has"
                               " copiado. Solo puede variar unos céntimos, por el redondeo." if tipo else
                               "Lo que va sin IVA no lleva cuota.")
        salida[tipo] = (base, cuota)
    if not salida:
        raise DatoNoValido("Escribe la base de la factura.")
    return [(t, *salida[t]) for t in sorted(salida, reverse=True)]


def parecido(conn: sqlite3.Connection, proveedor: sqlite3.Row, numero: str | None, fecha: str, total_cent: int,
             salvo: int | None = None) -> sqlite3.Row | None:
    """Un gasto vigente que parece la misma factura. Mira también el NIF: el nombre se escribe de muchas maneras."""
    for g in conn.execute("SELECT * FROM gestion_gasto WHERE (proveedor_id = ? OR proveedor_nif = ?) AND anulado_en IS"
                          " NULL AND id IS NOT ? ORDER BY id DESC", (proveedor["id"], proveedor["nif"], salvo)):
        if numero and g["numero"]:
            if re.sub(r"[\W_]", "", numero).casefold() == re.sub(r"[\W_]", "", g["numero"]).casefold():
                return g
        elif g["fecha"] == fecha and g["total_cent"] == total_cent:
            return g
    return None


def mismo_papel(conn: sqlite3.Connection, sha: str, salvo: int | None = None) -> sqlite3.Row | None:
    """Un gasto vigente que ya lleva ese mismo archivo: avisa aunque el número se copie mal la segunda vez."""
    return conn.execute("SELECT * FROM gestion_gasto WHERE adjunto_sha256 = ? AND anulado_en IS NULL AND id IS NOT ?"
                        " ORDER BY id DESC LIMIT 1", (sha, salvo)).fetchone()


def _recepcion(conn: sqlite3.Connection, anio: int) -> str:
    ultimo = conn.execute("SELECT MAX(CAST(substr(recepcion, 7) AS INTEGER)) FROM gestion_gasto WHERE recepcion GLOB ?",
                          (f"G{anio}-*",)).fetchone()[0] or 0
    return f"G{anio}-{ultimo + 1:04d}"


def apuntar(conn: sqlite3.Connection, persona_id: int, proveedor: str, fecha: str, categoria: str, lineas: list[dict],
            nif: str | None = None, numero: str | None = None, fecha_operacion: str | None = None,
            concepto: str | None = None, retencion_bp: int = 0, vencimiento: str | None = None,
            adjunto_base64: str | None = None, carpeta: Path | None = None, es_otra: bool = False,
            corrige_id: int | None = None, momento: datetime | None = None,
            adjunto_guardado: tuple[str, str] | None = None) -> int:
    """Apunta un gasto (o la corrección de otro) y devuelve su id. Todo o nada. `adjunto_guardado` (huella y tipo): el
    documento de la bandeja de facturas, que ya está en la carpeta."""
    momento = momento or datetime.now()
    hoy, ahora = momento.date(), momento.isoformat(timespec="seconds")
    nombre = _texto(proveedor, "el proveedor", 120, 2)
    if not nombre:
        raise DatoNoValido("Escribe el nombre del proveedor.")
    dia = _fecha(fecha, "La fecha de la factura")
    if dia > hoy:
        raise DatoNoValido("La fecha de la factura no puede ser posterior a hoy.")
    if dia.year < hoy.year - 6:
        raise DatoNoValido("Esa factura tiene más de seis años: revisa la fecha.")
    operacion = _fecha(fecha_operacion, "El día del servicio o la compra") if fecha_operacion else None
    if operacion and not (operacion <= hoy and operacion.year >= hoy.year - 6):
        raise DatoNoValido("El día del servicio o la compra no puede ser posterior a hoy ni de hace más de seis años.")
    if operacion == dia:
        operacion = None  # solo se guarda si es distinta (Orden HAC/773/2019, art. 3.1.b)
    vence = _fecha(vencimiento, "El vencimiento") if vencimiento else dia
    if vence < dia:
        raise DatoNoValido("El vencimiento no puede ser anterior a la factura.")
    if (vence - dia).days > 366:
        raise DatoNoValido("El vencimiento está a más de un año de la factura: revísalo.")
    if categoria not in CATEGORIAS:
        raise DatoNoValido("Elige la categoría del gasto.")
    if isinstance(retencion_bp, bool) or not isinstance(retencion_bp, int) or not 0 <= retencion_bp <= 5000:
        raise DatoNoValido("La retención es un porcentaje de 0 a 50: pon la que diga la factura.")
    numero, concepto, nif = _texto(numero, "el número de factura", 40), _texto(concepto, "el concepto", 200), _nif(nif)
    iva = _desglose(lineas)
    base, cuota = sum(x[1] for x in iva), sum(x[2] for x in iva)
    with transaccion(conn):
        viejo = None
        if corrige_id is not None:
            viejo = _vigente(conn, corrige_id)
            ya = pagado(conn, viejo["recepcion"])
            if ya > base + cuota - _redondea(base * retencion_bp, 10000):
                raise DatoNoValido(f"De este gasto ya has pagado {_eur(ya)}, más de lo que dirías que cuesta: anula"
                                   " antes el pago.")
            en_efectivo = conn.execute("SELECT forma FROM gestion_pago WHERE recepcion = ? AND anulado_en IS NULL",
                                       (viejo["recepcion"],)).fetchall()
            limite_efectivo.comprobar([_Pago(x["forma"]) for x in en_efectivo], base + cuota, "Con ese importe, la"
                " compra")
        p = _proveedor(conn, nombre, nif, persona_id, ahora)
        adjunto = _guardar_adjunto(carpeta, adjunto_base64)[:2] if adjunto_base64 else (
            adjunto_guardado or (None, None))
        repetido = parecido(conn, p, numero, dia.isoformat(), base + cuota, corrige_id) or (
            mismo_papel(conn, adjunto[0], corrige_id) if adjunto[0] else None)
        if repetido and not es_otra:
            raise DatoNoValido(f"Ya tienes un gasto que parece el mismo: {repetido['recepcion']},"
                               f" {repetido['proveedor_nombre']}"
                               + (f", factura {repetido['numero']}" if repetido["numero"] else "")
                               + f", del {_dia(repetido['fecha'])}, {_eur(repetido['total_cent'])}. Si es otra factura,"
                               " marca «Es otra factura».")
        if viejo is not None:
            if adjunto[0] is None:  # la corrección conserva el justificante
                adjunto = (viejo["adjunto_sha256"], viejo["adjunto_mime"])
            conn.execute("UPDATE gestion_gasto SET anulado_en = ?, anulado_por = ?, motivo = 'Corregido' WHERE id = ?",
                         (ahora, persona_id, corrige_id))
        gid = conn.execute(
            "INSERT INTO gestion_gasto (recepcion, proveedor_id, proveedor_nombre, proveedor_nif, numero, fecha,"
            " fecha_operacion, categoria, concepto, base_cent, cuota_cent, total_cent, retencion_bp, retencion_cent,"
            " vencimiento, adjunto_sha256, adjunto_mime, persona_id, momento, corrige_id)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (viejo["recepcion"] if viejo else _recepcion(conn, hoy.year), p["id"], p["nombre"], p["nif"], numero,
             dia.isoformat(), operacion.isoformat() if operacion else None, categoria, concepto, base, cuota,
             base + cuota, retencion_bp, _redondea(base * retencion_bp, 10000), vence.isoformat(), *adjunto, persona_id,
             ahora, corrige_id)).lastrowid
        conn.executemany("INSERT INTO gestion_gasto_iva (gasto_id, tipo_bp, base_cent, cuota_cent) VALUES (?, ?, ?, ?)",
                         [(gid, *x) for x in iva])
    return gid


def _gasto(conn: sqlite3.Connection, gasto_id: int) -> sqlite3.Row:
    g = conn.execute("SELECT * FROM gestion_gasto WHERE id = ?", (gasto_id,)).fetchone()
    if g is None:
        raise NoEncontrado(f"No existe el gasto {gasto_id}.")
    return g


def _vigente(conn: sqlite3.Connection, gasto_id: int) -> sqlite3.Row:
    g = _gasto(conn, gasto_id)
    if g["anulado_en"]:
        raise DatoNoValido(f"El gasto {g['recepcion']} ya está anulado o corregido.")
    return g


def anular(conn: sqlite3.Connection, gasto_id: int, persona_id: int, motivo: str,
           momento: datetime | None = None) -> None:
    motivo = _texto(motivo, "el motivo", 200, 3)
    if not motivo:
        raise DatoNoValido("Di por qué lo anulas.")
    with transaccion(conn):
        g = _vigente(conn, gasto_id)
        if pagado(conn, g["recepcion"]):
            raise DatoNoValido("Este gasto tiene pagos apuntados: anúlalos antes.")
        conn.execute("UPDATE gestion_gasto SET anulado_en = ?, anulado_por = ?, motivo = ? WHERE id = ?",
                     ((momento or datetime.now()).isoformat(timespec="seconds"), persona_id, motivo, gasto_id))


def pagado(conn: sqlite3.Connection, recepcion: str) -> int:
    """Lo pagado de ese gasto (GT3). Va por el número de recepción, que se conserva al corregirlo."""
    return conn.execute("SELECT IFNULL(SUM(importe_cent), 0) FROM gestion_pago WHERE recepcion = ? AND anulado_en IS"
                        " NULL", (recepcion,)).fetchone()[0]


# --- Ver -----------------------------------------------------------------------------------------------------------

def falta(g: dict | sqlite3.Row) -> list[str]:
    """Lo que la gestoría va a echar de menos en el justificante. No dice si el gasto es deducible."""
    if g["categoria"] in ("personal", "autonomos", "banco", "tributos"):  # no traen factura
        return [] if g["adjunto_sha256"] else ["el justificante"]
    return [t for t, k in (("el número", "numero"), ("el NIF", "proveedor_nif"), ("el justificante", "adjunto_sha256"))
            if not g[k]]


def _vista(conn: sqlite3.Connection, g: sqlite3.Row) -> dict:
    d = dict(g)
    d["categoria_nombre"] = CATEGORIAS.get(g["categoria"], g["categoria"])
    d["falta"] = falta(g)
    d["a_pagar_cent"] = g["total_cent"] - g["retencion_cent"]
    d["pagado_cent"] = pagado(conn, g["recepcion"]) if not g["anulado_en"] else 0
    d["pendiente_cent"] = d["a_pagar_cent"] - d["pagado_cent"] if not g["anulado_en"] else 0
    d["iva"] = [dict(x) for x in conn.execute("SELECT tipo_bp, base_cent, cuota_cent FROM gestion_gasto_iva"
                                              " WHERE gasto_id = ? ORDER BY tipo_bp DESC", (g["id"],))]
    d["persona"] = conn.execute("SELECT nombre FROM persona WHERE id = ?", (g["persona_id"],)).fetchone()[0]
    d["tiene_justificante"] = d.pop("adjunto_sha256") is not None
    return d


def ver(conn: sqlite3.Connection, gasto_id: int) -> dict:
    return _vista(conn, _gasto(conn, gasto_id))


def lista(conn: sqlite3.Connection, desde: str, hasta: str, q: str = "", categoria: str = "", anulados: bool = False,
          sin_completar: bool = False) -> dict:
    """Gastos por la fecha de su factura, el último primero, con sus sumas y el reparto por categoría."""
    a, b = _fecha(desde, "La fecha de inicio"), _fecha(hasta, "La fecha final")
    if b < a:
        raise DatoNoValido("La fecha final es anterior a la inicial.")
    q = " ".join((q or "").split()).casefold()[:60]
    filas = [_vista(conn, g) for g in conn.execute(
        "SELECT * FROM gestion_gasto WHERE fecha BETWEEN ? AND ? ORDER BY fecha DESC, id DESC",
        (a.isoformat(), b.isoformat())).fetchall()]
    vigentes = [g for g in filas if not g["anulado_en"]]
    por_categoria: dict[str, dict] = {}
    for g in vigentes:
        c = por_categoria.setdefault(g["categoria"], {"categoria": g["categoria"], "nombre": g["categoria_nombre"],
                                                      "numero": 0, "base_cent": 0})
        c["numero"] += 1
        c["base_cent"] += g["base_cent"]
    ve = [g for g in (filas if anulados else vigentes)
          if (not categoria or g["categoria"] == categoria) and (not sin_completar or g["falta"])
          and (not q or q in f"{g['recepcion']} {g['proveedor_nombre']} {g['numero'] or ''}"
                             f" {g['concepto'] or ''}".casefold())]
    return {"gastos": ve, "por_categoria": sorted(por_categoria.values(), key=lambda c: -c["base_cent"]),
            "totales": {**{k: sum(g[k] for g in vigentes) for k in ("base_cent", "cuota_cent", "total_cent",
                                                                    "retencion_cent")},
                        "numero": len(vigentes), "sin_completar": sum(1 for g in vigentes if g["falta"])},
            "categorias": CATEGORIAS, "tipos_iva": {str(k): v for k, v in TIPOS_IVA.items()},
            "proveedores": proveedores(conn)}


def justificante(conn: sqlite3.Connection, carpeta: Path | None, gasto_id: int) -> tuple[str, str, bytes]:
    g = _gasto(conn, gasto_id)
    if not g["adjunto_sha256"] or carpeta is None:
        raise NoEncontrado("Ese gasto no tiene justificante.")
    ext = {"application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp",
           "application/xml": "xml"}[g["adjunto_mime"]]
    return f"{g['recepcion']}.{ext}", g["adjunto_mime"], archivos.leer_huella(carpeta, g["adjunto_sha256"])
