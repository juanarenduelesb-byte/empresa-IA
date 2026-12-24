"""Gestión para autónomos: la factura que sale del presupuesto aceptado (GT1; GE1, GE6, GE7 y GE10 de
`servicios/empresas-y-autonomos/TERMINADO.md`; D-062, propuesta).

- **No se teclea nada dos veces.** Las líneas, los precios, los descuentos y las opciones son los del presupuesto que
  aceptó el cliente. Solo se pregunta cuándo se terminó el trabajo (RD 1619/2012, art. 6.1.i), cuándo vence y la
  retención. Si las cuentas no dan, al céntimo, lo aceptado, no se factura.
- **Es la factura común** (`factura`, serie de completas, numeración y registro de siempre) con su desglose por tipo de
  IVA (`factura_iva`, art. 6.2.c). `gestion_factura` guarda lo demás, el texto exacto y su huella.
- **Siempre completa:** sin NIF y domicilio de los dos no se hace (art. 6.1.d y e).
- **Una vez.** Un presupuesto tiene como mucho una factura vigente. La rectificativa (serie R, importes en negativo,
  art. 15.4) lo deja libre para facturarlo otra vez. Lo facturado no se anula sin rectificar antes. Lo asegura la base.
- **Retención** (RD 439/2007, arts. 76.1, 95.1 y 95.6): 15, 7 o 1 %. Solo si paga una empresa, un profesional o una
  entidad: un particular no retiene. Va sobre la base y no cambia el total. El programa no decide cuál toca.
- **Vencimiento** (Ley 3/2004, art. 4): entre empresas propone 30 días desde el trabajo y no admite más de 60.
- **Sin IVA, solo exento por el art. 20 de la Ley del IVA** y con el artículo escrito (art. 6.1.j). La inversión del
  sujeto pasivo y lo no sujeto se paran hasta que lo conteste el asesor.
- **VERI*FACTU está apagado:** hoy esto es una demostración, no sirve para facturar de verdad.
Copia literal de la norma: `servicios/empresas-y-autonomos/gestion/normativa.md`. Borrador sin asesor fiscal.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import date, datetime, timedelta

from . import facturacion, pdf_sencillo, verifactu
from . import presupuestos as pr
from . import presupuestos_firma as pf
from .consentimientos import huella
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .presupuesto_obra import _dia, _eur, num

RETENCIONES = {0: "Sin retención", 1500: "15 % (profesional)", 700: "7 % (profesional, los primeros años)",
               100: "1 % (en módulos)"}
PLAZO_EMPRESAS, PLAZO_MAXIMO = 30, 60  # días desde el trabajo: Ley 3/2004, art. 4.1 y 4.3
ANIOS_ATRAS = 6  # como en los gastos: antes es un error al escribir la fecha
PLANTILLA = 1  # redacción de `componer`: si cambia, sube y conserva la 1 (lo guardado se recompone con la suya)
DEMO = "Demostración: el programa no está adaptado todavía a VERI*FACTU y no sirve para facturar de verdad."
# Letras con las que empieza el NIF de quien no es una persona física (sociedades, comunidades, asociaciones…).
_ENTIDAD = set("ABCDEFGHJNPQRSUVW")
# Solo la exención del art. 20 de la Ley 37/1992, que es la única que el programa sabe decir en VERI*FACTU (clave E1).
_EXENTO = re.compile(r"\bart(?:s?\.|[ií]culos?)?\s*20\b", re.IGNORECASE)
_NO_EXENTO = re.compile(r"inversi[oó]n del sujeto|sujeto pasivo|\bISP\b|no sujet|\b84\b", re.IGNORECASE)


def _fecha(texto: str | None, nombre: str) -> date:
    try:
        return date.fromisoformat(texto or "")
    except ValueError:
        raise DatoNoValido(f"{nombre} no es una fecha válida.") from None


def _lineas(conn: sqlite3.Connection, version_id: int) -> list[dict]:
    """Lo que aceptó el cliente: las líneas fijas y las opcionales que eligió."""
    return [{**ln, "opcional": False} for ln in pr.lineas_version(conn, version_id)
            if not ln["opcional"] or ln["elegida"]]


def puede_retener(contrato: str | None, nif: str | None) -> bool:
    """Obligados a retener (RD 439/2007, art. 76.1): empresas y profesionales, entidades y comunidades de
    propietarios."""
    return contrato == "empresa" or (nif or " ").strip().upper()[:1] in _ENTIDAD


def vigente(conn: sqlite3.Connection, version_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT f.* FROM gestion_factura g JOIN factura f ON f.id = g.factura_id WHERE g.version_id = ?"
                        " AND f.rectifica_id IS NULL AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id ="
                        " f.id)",
                        (version_id,)).fetchone()


def _falta(conn: sqlite3.Connection, v: sqlite3.Row, d: dict, lineas: list[dict], cliente: dict) -> list[str]:
    faltan = []
    try:
        pr._emisor(conn)
    except DatoNoValido as e:
        faltan.append(str(e))
    sin = [t for k, t in (("nif", "el NIF"), ("direccion", "la dirección")) if not cliente[k]]
    if sin:
        faltan.append(f"Falta {' y '.join(sin)} del cliente: una factura completa los lleva (RD 1619/2012, art. 6.1)."
                      " Quedan guardados en su ficha.")
    if any(ln["iva_bp"] == 0 for ln in lineas):
        motivo = d["sin_iva_motivo"] or ""
        if _NO_EXENTO.search(motivo):
            faltan.append("Va sin IVA por inversión del sujeto pasivo o por no estar sujeto: el programa no lo factura"
                          " todavía. Pregunta a tu asesor fiscal.")
        elif not _EXENTO.search(motivo):
            faltan.append(f"Va sin IVA y el motivo («{motivo}») no dice el artículo de la exención: la factura lo"
                          " tiene que llevar (RD 1619/2012, art. 6.1.j). El programa solo admite las del art. 20 de la"
                          " Ley del IVA. Haz otro presupuesto con el artículo escrito, o pregunta a tu asesor fiscal.")
    if v["aceptado_total_cent"] <= 0:
        faltan.append("El presupuesto aceptado suma cero: no hay nada que facturar.")
    return faltan


def propuesta(conn: sqlite3.Connection, version_id: int, hoy: date) -> dict:
    """Lo que se va a facturar y lo que hay que decidir, antes de hacerlo."""
    v = pr.version(conn, version_id)
    if v["estado"] != "aceptado" or pr.anulacion(conn, version_id):
        raise DatoNoValido("Solo se factura un presupuesto aceptado y sin anular.")
    if (f := vigente(conn, version_id)) is not None:
        raise DatoNoValido(f"El presupuesto {v['numero']} ya está facturado ({f['codigo']}). Para corregirla,"
                           " rectifícala primero.")
    if not pf.verificar(conn, version_id):
        raise DatoNoValido("Este presupuesto no coincide con lo que se aceptó: no se factura.")
    d, lineas = json.loads(v["datos"]), _lineas(conn, version_id)
    cliente_id = pr.cliente_de(conn, v["pres_id"])
    cliente = pr._destinatario(conn, cliente_id)
    retiene = puede_retener(d["contrato"], cliente["nif"])
    empresa = d["contrato"] == "empresa"
    t = pr.totales(lineas, d["descuento_bp"], 0)
    if t["total_cent"] != v["aceptado_total_cent"]:
        raise DatoNoValido("Las cuentas no dan lo que aceptó el cliente: no se factura.")
    return {"version_id": version_id, "numero": v["numero"], "titulo": d["titulo"], "cliente": cliente, "totales": t,
            "cliente_id": cliente_id, "falta_cliente": not (cliente["nif"] and cliente["direccion"]),
            "lineas": lineas, "falta": _falta(conn, v, d, lineas, cliente), "entre_empresas": empresa,
            "aceptado_el": v["decidido_en"][:10], "hoy": hoy.isoformat(),
            "vencimiento": (hoy + timedelta(days=PLAZO_EMPRESAS if empresa else 0)).isoformat(),
            "retencion_bp": d["retencion_bp"] if retiene else 0,
            "retenciones": {str(k): x for k, x in RETENCIONES.items()} if retiene else {"0": RETENCIONES[0]},
            "retencion_no": None if retiene or not d["retencion_bp"] else
            "El presupuesto preveía retención, pero un particular no retiene (RD 439/2007, art. 76.1): va sin ella."}


def _fechas(operacion: str, vence: str | None, hoy: date, empresa: bool) -> tuple[date, date]:
    trabajo = _fecha(operacion, "El día en que terminaste el trabajo")
    if trabajo > hoy:
        raise DatoNoValido("El trabajo no puede terminar después de hoy: la factura se hace cuando está hecho. Si es"
                           " una señal, pide su propia factura, que el programa todavía no hace.")
    if trabajo.year < hoy.year - ANIOS_ATRAS:
        raise DatoNoValido("Ese trabajo terminó hace más de seis años: revisa la fecha.")
    propuesto = trabajo + timedelta(days=PLAZO_EMPRESAS) if empresa else hoy
    fin = _fecha(vence, "El vencimiento") if vence else max(propuesto, hoy)
    if fin < hoy:
        raise DatoNoValido("El vencimiento no puede ser anterior a la factura.")
    if empresa and fin > max(trabajo + timedelta(days=PLAZO_MAXIMO), hoy):
        raise DatoNoValido("Entre empresas no se puede pactar cobrar a más de 60 días del trabajo (Ley 3/2004, art."
                           " 4.3).")
    if fin > hoy + timedelta(days=365):
        raise DatoNoValido("El vencimiento no puede pasar de un año.")
    return trabajo, fin


def componer(d: dict, lineas: list[dict]) -> str:
    """El texto exacto de la factura o de la rectificativa. Cambiar una coma cambia la huella."""
    e, c, t, signo = d["emisor"], d["cliente"], d["totales"], -1 if d["rectifica"] else 1
    texto = [f"{e['nombre']} · NIF {e['nif']} · {e['direccion']} · {e['telefono']}"
             + (f" · {e['correo']}" if e["correo"] else ""),
             f"{'FACTURA RECTIFICATIVA' if d['rectifica'] else 'FACTURA'} {d['codigo']}",
             f"Fecha: {_dia(d['fecha'])} · Trabajo terminado el {_dia(d['fecha_operacion'])}"]
    if d["rectifica"]:
        texto.append(f"Rectifica la factura {d['rectifica']['codigo']} del {_dia(d['rectifica']['fecha'])}:"
                     f" {d['rectifica']['motivo']}")
    texto += ["", f"Cliente: {c['nombre']} · NIF {c['nif']} · {c['direccion']}",
              f"Trabajo: {d['titulo']}" + (f" · {d['lugar']}" if d["lugar"] else "") + f" (presupuesto"
                  f" {d['presupuesto']})",
              "", "Precios por unidad sin IVA:"]
    for n, ln in enumerate(lineas, 1):
        dto = f" − {pr._pct(ln['descuento_bp'])}" if ln["descuento_bp"] else ""
        texto.append(f"{n}. {ln['descripcion']}: {num(ln['cantidad_mil'])} {ln['unidad']} ×"
                     f" {_eur(ln['precio_cent'])}{dto}"
                     f" = {_eur(ln['importe_cent'])} ({pr.TIPOS_IVA[ln['iva_bp']]}"
                     + (" de IVA)" if ln["iva_bp"] else ", exento)"))
    if d["rectifica"]:
        texto.append("Todo lo anterior se descuenta: los importes que siguen van en negativo.")
    texto.append("")
    if t["descuento_cent"]:
        texto += [f"Suma: {_eur(signo * t['suma_cent'])}",
                  f"Descuento del {pr._pct(d['descuento_bp'])}: {_eur(-signo * t['descuento_cent'])}"]
    for x in t["por_tipo"]:
        texto.append(f"Base al {pr.TIPOS_IVA[x['iva_bp']]}: {_eur(signo * x['base_cent'])} · IVA"
                     f" {_eur(signo * x['cuota_cent'])}" if x["iva_bp"]
                     else f"Exento de IVA: {_eur(signo * x['base_cent'])}")
    texto.append(f"TOTAL: {_eur(signo * t['total_cent'])}")
    if d["exencion"]:
        texto.append(f"Exento de IVA: {d['exencion']}")
    if d["retencion_bp"]:
        texto.append(f"Retención de IRPF del {pr._pct(d['retencion_bp'])}: {_eur(-signo * t['retencion_cent'])}. A"
                     f" pagar: {_eur(signo * t['a_cobrar_cent'])}")
    if d["vencimiento"]:
        texto.append(f"Vence el {_dia(d['vencimiento'])}.")
    return "\n".join(texto)


def _guardar(conn: sqlite3.Connection, v: sqlite3.Row, d: dict, lineas: list[dict], persona_id: int, cliente_id: int,
             momento: datetime, tipo: str, serie: str | None) -> int:
    """Numera, guarda la factura común con su desglose y el documento propio. Todo dentro de la transacción de quien
    llama."""
    t, signo = d["totales"], -1 if d["rectifica"] else 1
    codigo_serie = facturacion._serie(conn, serie, tipo)
    anio, numero, d["codigo"] = facturacion._numerar(conn, codigo_serie, d["fecha"])
    con_iva = [x for x in t["por_tipo"] if x["iva_bp"] and x["base_cent"]]
    exento = sum(x["base_cent"] for x in t["por_tipo"] if not x["iva_bp"])
    cab = {
        "serie": codigo_serie, "anio": anio, "numero": numero, "codigo": d["codigo"], "tipo": tipo, "fecha": d["fecha"],
        "rectifica_id": d["rectifica"]["id"] if d["rectifica"] else None,
        "motivo": (f"Rectifica la factura {d['rectifica']['codigo']} del {_dia(d['rectifica']['fecha'])}:"
                   f" {d['rectifica']['motivo']}") if d["rectifica"] else None,
        "emisor_nombre": d["emisor"]["nombre"], "emisor_nif": d["emisor"]["nif"],
        "emisor_direccion": d["emisor"]["direccion"], "cliente_id": cliente_id,
        "destinatario_nombre": d["cliente"]["nombre"], "destinatario_nif": d["cliente"]["nif"],
        "destinatario_direccion": d["cliente"]["direccion"], "emitida_por": persona_id,
        "emitida_en": momento.isoformat(timespec="seconds"),
        "tipo_iva_bp": con_iva[0]["iva_bp"] if len(con_iva) == 1 else 0,
        "base_cent": signo * sum(x["base_cent"] for x in con_iva), "cuota_cent": signo * t["cuota_cent"],
        "exento_cent": signo * exento, "total_cent": signo * t["total_cent"],
    }
    fid = conn.execute(f"INSERT INTO factura ({', '.join(cab)}) VALUES ({', '.join('?' * len(cab))})",  # noqa: S608
                       tuple(cab.values())).lastrowid
    # Las líneas de la factura común llevan cantidades enteras: van con su importe sin IVA y la cantidad en el texto. El
    # descuento general es una línea por tipo, para que sumen la base.
    comunes = [(f"{ln['descripcion']} ({num(ln['cantidad_mil'])} {ln['unidad']})", ln["importe_cent"], ln["iva_bp"])
               for ln in lineas]
    comunes += [(f"Descuento del {pr._pct(d['descuento_bp'])}", x["base_cent"] - x["bruta_cent"], x["iva_bp"])
                for x in t["por_tipo"] if x["base_cent"] != x["bruta_cent"]]
    conn.executemany(
        "INSERT INTO linea_factura (factura_id, descripcion, cantidad, precio_unit_cent, total_cent, exento_iva)"
        " VALUES (?, ?, ?, ?, ?, ?)", [(fid, texto, signo, x, signo * x, int(iva == 0)) for texto, x, iva in comunes])
    if len(con_iva) > 1:
        conn.executemany("INSERT INTO factura_iva (factura_id, tipo_bp, base_cent, cuota_cent) VALUES (?, ?, ?, ?)",
                         [(fid, x["iva_bp"], signo * x["base_cent"], signo * x["cuota_cent"]) for x in con_iva])
    documento = componer(d, lineas)
    conn.execute(
        "INSERT INTO gestion_factura (factura_id, version_id, retencion_bp, retencion_cent, fecha_operacion,"
        " vencimiento, datos, documento, documento_sha256) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (fid, v["id"], d["retencion_bp"], signo * t["retencion_cent"], d["fecha_operacion"], d["vencimiento"],
         json.dumps(d, ensure_ascii=False, sort_keys=True), documento, huella(documento.encode("utf-8"))))
    verifactu.registrar(conn, fid, "alta")
    return fid


def facturar(conn: sqlite3.Connection, version_id: int, persona_id: int, fecha_operacion: str,
             vencimiento: str | None = None, retencion_bp: int = 0, momento: datetime | None = None,
             serie: str | None = None) -> int:
    """La factura completa de un presupuesto aceptado, con fecha de hoy. Devuelve su id. Todo o nada."""
    momento = momento or datetime.now()
    hoy = momento.date()
    with transaccion(conn):
        p = propuesta(conn, version_id, hoy)
        if p["falta"]:
            raise DatoNoValido(" ".join(p["falta"]))
        if isinstance(retencion_bp, bool) or retencion_bp not in RETENCIONES:
            raise DatoNoValido("La retención de IRPF es del 15, del 7 o del 1 %, o ninguna.")
        if str(retencion_bp) not in p["retenciones"]:
            raise DatoNoValido("Este cliente es un particular: no retiene IRPF (RD 439/2007, art. 76.1).")
        trabajo, fin = _fechas(fecha_operacion, vencimiento, hoy, p["entre_empresas"])
        v = pr.version(conn, version_id)
        o = json.loads(v["datos"])
        t = pr.totales(p["lineas"], o["descuento_bp"], retencion_bp)
        d = {"rectifica": None, "fecha": hoy.isoformat(), "fecha_operacion": trabajo.isoformat(),
             "vencimiento": fin.isoformat(), "emisor": pr._emisor(conn), "cliente": p["cliente"], "titulo": o["titulo"],
             "lugar": o["lugar"], "presupuesto": v["numero"], "descuento_bp": o["descuento_bp"],
             "retencion_bp": retencion_bp, "totales": t, "plantilla": PLANTILLA,
             "exencion": o["sin_iva_motivo"] if any(ln["iva_bp"] == 0 for ln in p["lineas"]) else None}
        return _guardar(conn, v, d, p["lineas"], persona_id, pr.cliente_de(conn, v["pres_id"]), momento,
                        "completa", serie)


def de_factura_id(conn: sqlite3.Connection, factura_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM gestion_factura WHERE factura_id = ?", (factura_id,)).fetchone()


def rectificar(conn: sqlite3.Connection, factura_id: int, motivo: str, persona_id: int, fecha: str | None = None,
               serie: str | None = None, momento: datetime | None = None) -> int:
    """Rectificativa total (RD 1619/2012, art. 15.4): los mismos importes en negativo. El presupuesto queda por
    facturar."""
    if momento and fecha and _fecha(fecha, "La fecha de la rectificativa") > momento.date():
        raise DatoNoValido("La fecha de la rectificativa no puede ser futura.")
    momento = momento or datetime.now()
    motivo = facturacion._limpio(motivo)
    if not 5 <= len(motivo) <= 300:
        raise DatoNoValido("La rectificativa lleva el motivo (de 5 a 300 caracteres).")
    with transaccion(conn):
        g = de_factura_id(conn, factura_id)
        if g is None:
            raise NoEncontrado(f"No existe la factura {factura_id}.")
        f = conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone()
        if f["rectifica_id"]:
            raise DatoNoValido("Una rectificativa no se rectifica: se emite otra factura.")
        if conn.execute("SELECT 1 FROM factura WHERE rectifica_id = ?", (factura_id,)).fetchone():
            raise DatoNoValido(f"La factura {f['codigo']} ya está rectificada.")
        dia = _fecha(fecha, "La fecha de la rectificativa") if fecha else momento.date()
        if dia < date.fromisoformat(f["fecha"]):
            raise DatoNoValido("La rectificativa no puede tener fecha anterior a la factura que rectifica.")
        # Los datos son los de la factura que se corrige, no los de hoy; el emisor, el de hoy, como en las demás.
        d = {**json.loads(g["datos"]), "fecha": dia.isoformat(), "vencimiento": None, "emisor": pr._emisor(conn),
             "plantilla": PLANTILLA, "rectifica": {"id": f["id"], "codigo": f["codigo"], "fecha": f["fecha"],
                                                   "motivo": motivo}}
        v = pr.version(conn, g["version_id"])
        return _guardar(conn, v, d, _lineas(conn, v["id"]), persona_id, f["cliente_id"], momento,
                        "rectificativa", serie)


def verificar(conn: sqlite3.Connection, factura_id: int) -> bool:
    """Rehace las cuentas y el texto, y los compara con la factura común, el documento y su huella."""
    g = de_factura_id(conn, factura_id)
    if g is None:
        raise NoEncontrado(f"No existe la factura {factura_id}.")
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone()
    d, lineas, signo = json.loads(g["datos"]), _lineas(conn, g["version_id"]), -1 if f["rectifica_id"] else 1
    t = pr.totales(lineas, d["descuento_bp"], g["retencion_bp"])
    iva = {(x["iva_bp"], signo * x["base_cent"], signo * x["cuota_cent"]) for x in t["por_tipo"]
           if x["iva_bp"] and x["base_cent"]}
    guardado = {x for x in facturacion.tipos_iva(conn, f) if x[1]}
    return (t == d["totales"] and iva == guardado and f["total_cent"] == signo * t["total_cent"]
            and f["codigo"] == d["codigo"] and f["fecha"] == d["fecha"] and componer(d, lineas) == g["documento"]
            and huella(g["documento"].encode("utf-8")) == g["documento_sha256"])


def aviso_plazo(empresa: bool, trabajo: str, fecha: str) -> str | None:
    """RD 1619/2012, art. 11.1: a un consumidor, el día del trabajo; a una empresa, antes del 16 del mes siguiente."""
    a, b = date.fromisoformat(trabajo), date.fromisoformat(fecha)
    if not empresa:
        return ("La factura a un particular se hace el día en que termina el trabajo (RD 1619/2012, art. 11.1): esta"
                " sale más tarde. Pregunta a tu asesor si cambia de trimestre." if b > a else None)
    limite = date(a.year + a.month // 12, a.month % 12 + 1, 16)
    return ("La factura a una empresa se hace antes del día 16 del mes siguiente al trabajo (RD 1619/2012, art."
            " 11.1): esta sale más tarde. Pregunta a tu asesor." if b >= limite else None)


def ver(conn: sqlite3.Connection, factura_id: int) -> dict:
    g = de_factura_id(conn, factura_id)
    if g is None:
        raise NoEncontrado(f"No existe la factura {factura_id}.")
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone()
    v = pr.version(conn, g["version_id"])
    r = conn.execute("SELECT id, codigo FROM factura WHERE rectifica_id = ?", (factura_id,)).fetchone()
    d = json.loads(g["datos"])
    empresa = json.loads(v["datos"])["contrato"] == "empresa"
    return {**{k: f[k] for k in ("id", "codigo", "tipo", "fecha", "base_cent", "cuota_cent", "exento_cent",
                                 "total_cent", "rectifica_id", "cliente_id")},
            "retencion_cent": g["retencion_cent"], "vencimiento": g["vencimiento"], "version_id": g["version_id"],
            "pres_id": v["pres_id"], "datos": d, "lineas": _lineas(conn, g["version_id"]), "documento": g["documento"],
            "documento_sha256": g["documento_sha256"], "logo": pf.logo(conn), "demo": DEMO,
            "rectificada_por": dict(r) if r else None, "integro": verificar(conn, factura_id),
            "aviso_plazo": None if f["rectifica_id"] else aviso_plazo(empresa, g["fecha_operacion"], f["fecha"])}


def lista(conn: sqlite3.Connection, pres_id: int | None = None, limite: int = 500) -> list[dict]:
    """Las facturas de Gestión, la última primero."""
    donde, params = ("WHERE v.pres_id = ?", [pres_id]) if pres_id is not None else ("", [])
    return [dict(x) for x in conn.execute(
        "SELECT f.id, f.codigo, f.tipo, f.fecha, f.total_cent, f.cliente_id, f.destinatario_nombre AS cliente,"
        " g.retencion_cent, f.total_cent - g.retencion_cent AS a_cobrar_cent, g.vencimiento, g.version_id, v.pres_id,"
        " v.numero AS presupuesto, o.codigo AS rectifica, r.codigo AS rectificada_por FROM gestion_factura g"
        " JOIN factura f ON f.id = g.factura_id JOIN pres_version v ON v.id = g.version_id"
        " LEFT JOIN factura o ON o.id = f.rectifica_id LEFT JOIN factura r ON r.rectifica_id = f.id"
        f" {donde} ORDER BY f.fecha DESC, f.id DESC LIMIT ?", (*params, limite))]  # noqa: S608


def por_facturar(conn: sqlite3.Connection) -> list[dict]:
    """Presupuestos aceptados, sin anular y sin factura vigente: lo que está hecho o por hacer y no se ha facturado."""
    return [dict(x) for x in conn.execute(
        "SELECT v.id AS version_id, v.pres_id, v.numero, p.titulo, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, ''))"
        " AS cliente, v.aceptado_total_cent AS total_cent, substr(v.decidido_en, 1, 10) AS aceptado_el"
        " FROM pres_version v JOIN pres p ON p.id = v.pres_id JOIN cliente c ON c.id = p.cliente_id"
        " WHERE v.estado = 'aceptado' AND v.id NOT IN (SELECT version_id FROM pres_anulacion)"
        " AND NOT EXISTS (SELECT 1 FROM gestion_factura g JOIN factura f ON f.id = g.factura_id WHERE g.version_id ="
        " v.id AND f.rectifica_id IS NULL AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id))"
        " ORDER BY v.decidido_en, v.id")]


# --- PDF -----------------------------------------------------------------------------------------------------------

def hacer_pdf(conn: sqlite3.Connection, factura_id: int) -> tuple[str, bytes]:
    """El PDF de la factura, con el logo: lo mismo que dice el documento guardado."""
    if not verificar(conn, factura_id):
        raise DatoNoValido("Esta factura no coincide con lo que se guardó: no se hace el PDF.")
    g = de_factura_id(conn, factura_id)
    d, lineas = json.loads(g["datos"]), _lineas(conn, g["version_id"])
    rect, signo = d["rectifica"], -1 if d["rectifica"] else 1
    titulo = "Factura rectificativa" if rect else "Factura"
    p = pdf_sencillo.Pdf(f"{titulo} {d['codigo']} · {d['emisor']['nombre']}")
    p.pagina()
    datos = [f"Fecha {_dia(d['fecha'])}", f"Trabajo terminado el {_dia(d['fecha_operacion'])}"]
    if d["vencimiento"]:
        datos.append(f"Vence el {_dia(d['vencimiento'])}")
    y = pf._cabecera(conn, p, {**d, "numero": d["codigo"], "version": 1}, titulo, datos)
    for trozo in pdf_sencillo.partir(f"Rectifica la factura {rect['codigo']} del {_dia(rect['fecha'])}:"
                                     f" {rect['motivo']}",
                                     9.5, pf.DER - pf.IZQ, True) if rect else []:
        p.texto(pf.IZQ, y, trozo, 9.5, negrita=True)
        y += 14
    y = pf._tabla(p, y + (8 if rect else 0), [{**ln, "importe_cent": signo * ln["importe_cent"],
                                               "cantidad_mil": signo * ln["cantidad_mil"]} for ln in lineas])
    t = d["totales"]
    con_signo = {**{k: signo * t[k] for k in ("suma_cent", "descuento_cent", "total_cent", "retencion_cent",
                                             "a_cobrar_cent")},
                 "por_tipo": [{**x, "base_cent": signo * x["base_cent"], "cuota_cent": signo * x["cuota_cent"]}
                              for x in t["por_tipo"]]}
    y = pf._totales(p, y, d, con_signo, "Retención de IRPF", "Exento de IVA")
    pie = ([f"Exento de IVA: {d['exencion']}"] if d["exencion"] else []) + [f"Presupuesto {d['presupuesto']}.", DEMO]
    for texto in pie:
        for trozo in pdf_sencillo.partir(texto, 9, pf.DER - pf.IZQ):
            if y > pf.ABAJO:
                p.pagina()
                y = 60
            p.texto(pf.IZQ, y, trozo, 9, gris=0.3)
            y += 12
        y += 4
    total = len(p.paginas)
    for i in range(total):
        p.texto(pf.IZQ, 815, f"{d['codigo']} · {d['emisor']['nombre']}", 7.5, gris=0.45, pagina=i)
        p.texto(pf.DER, 815, f"Página {i + 1} de {total}", 7.5, gris=0.45, derecha=True, pagina=i)
    return f"factura-{d['codigo']}.pdf", p.bytes()
