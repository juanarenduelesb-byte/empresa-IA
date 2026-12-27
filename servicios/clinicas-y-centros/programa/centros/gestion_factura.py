"""Gestión para autónomos: la factura que sale del presupuesto aceptado (GT1; GE1, GE6, GE7 y GE10 de
`servicios/empresas-y-autonomos/TERMINADO.md`; D-062, propuesta).

- **No se teclea nada dos veces.** Las líneas, los precios, los descuentos y las opciones son los del presupuesto que
  aceptó el cliente. Solo se pregunta cuándo se terminó el trabajo (RD 1619/2012, art. 6.1.i), cuándo vence y la
  retención. Si las cuentas no dan, al céntimo, lo aceptado, no se factura.
- **Es la factura común** (`factura`, serie de completas, numeración y registro de siempre) con su desglose por tipo de
  IVA (`factura_iva`, art. 6.2.c). `gestion_factura` guarda lo demás, el texto exacto y su huella.
- **Siempre completa:** sin NIF y domicilio de los dos no se hace (art. 6.1.d y e).
- **Una vez.** Un presupuesto se factura entero, o por partes (E1: señal, partes y final; `gestion_parte.py`), y entre
  todas nunca pasan de lo aceptado. La rectificativa (serie R, importes en negativo, art. 15.4) deja libre lo suyo para
  facturarlo otra vez. Lo facturado no se anula sin rectificar antes. Lo asegura la base.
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

from . import facturacion, gestion_parte, pdf_sencillo, verifactu
from . import presupuestos as pr
from . import presupuestos_firma as pf
from .consentimientos import huella
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .presupuesto_obra import _dia, _eur, _texto, num

RETENCIONES = {0: "Sin retención", 1500: "15 % (profesional)", 700: "7 % (profesional, los primeros años)",
               100: "1 % (en módulos)"}
PLAZO_EMPRESAS, PLAZO_MAXIMO = 30, 60  # días desde el trabajo: Ley 3/2004, art. 4.1 y 4.3
ANIOS_ATRAS = 6  # como en los gastos: antes es un error al escribir la fecha
PLANTILLA_CUOTA = 3  # la de una cuota (E2): como la 1, con los días a los que corresponde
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


def vigentes(conn: sqlite3.Connection, version_id: int) -> list[dict]:
    """Las facturas que valen de un presupuesto (ni rectifican ni están rectificadas), en orden, con lo que llevan de
    cada tipo de IVA. Una sola si se facturó entero; varias si fue por partes."""
    salida = []
    for f in conn.execute("SELECT f.*, v.clase, v.a_cobrar_cent, q.periodo FROM gestion_vigente v JOIN factura f ON"
                          " f.id = v.factura_id LEFT JOIN gestion_cuota_factura q ON q.factura_id = f.id"
                          " WHERE v.version_id = ? ORDER BY f.id", (version_id,)).fetchall():
        por_tipo = [{"iva_bp": bp, "base_cent": base, "cuota_cent": cuota}
                    for bp, base, cuota in facturacion.tipos_iva(conn, f) if bp]
        if f["exento_cent"]:
            por_tipo.append({"iva_bp": 0, "base_cent": f["exento_cent"], "cuota_cent": 0})
        salida.append({**dict(f), "por_tipo": por_tipo})
    return salida


def _nif(texto: str) -> str:
    return re.sub(r"[\s.-]", "", texto).upper()


def _codigos(facturas: list[dict]) -> str:
    return ", ".join(f["codigo"] for f in facturas)


def _falta(conn: sqlite3.Connection, v: sqlite3.Row, d: dict, lineas: list[dict], cliente: dict,
           antes: list[dict]) -> list[str]:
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
    # Las partes de un mismo trabajo van al mismo cliente y del mismo emisor: la final descuenta las anteriores.
    emisor = conn.execute("SELECT nif FROM centro").fetchone()
    for quien, clave, nif in (("del cliente", "destinatario_nif", cliente["nif"]),
                              ("tuyo", "emisor_nif", emisor["nif"] if emisor else None)):
        otras = [f for f in antes if nif and _nif(f[clave]) != _nif(nif)]
        if otras:
            faltan.append(f"El NIF {quien} ha cambiado desde {_codigos(otras)}: antes, {otras[0][clave]}; ahora, {nif}."
                          " Rectifica antes lo que esté mal, o corrige el NIF.")
    if v["aceptado_total_cent"] <= 0:
        faltan.append("El presupuesto aceptado suma cero: no hay nada que facturar.")
    return faltan


def propuesta(conn: sqlite3.Connection, version_id: int, hoy: date) -> dict:
    """Lo que se va a facturar y lo que hay que decidir, antes de hacerlo."""
    v = pr.version(conn, version_id)
    if v["estado"] != "aceptado" or pr.anulacion(conn, version_id):
        raise DatoNoValido("Solo se factura un presupuesto aceptado y sin anular.")
    if (cada := json.loads(v["datos"]).get("cada")):
        raise DatoNoValido(f"El presupuesto {v['numero']} se cobra {pr.CADA[cada]}: sus facturas salen preparadas en"
                           " «Se repiten».")
    antes = vigentes(conn, version_id)
    facturado = sum(f["total_cent"] for f in antes)
    if antes and facturado >= v["aceptado_total_cent"]:
        raise DatoNoValido(f"El presupuesto {v['numero']} ya está facturado ({_codigos(antes)}). Para corregirla,"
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
    queda = gestion_parte.resto(t, antes)
    if sum(x["base_cent"] + x["cuota_cent"] for x in queda) != t["total_cent"] - facturado:
        raise DatoNoValido("Lo ya facturado no cuadra con lo que aceptó el cliente: no se factura más.")
    if antes:  # la última que se hizo dice cuál toca; se puede cambiar
        d["retencion_bp"] = de_factura_id(conn, antes[-1]["id"])["retencion_bp"]
    return {"version_id": version_id, "numero": v["numero"], "titulo": d["titulo"], "cliente": cliente, "totales": t,
            "cliente_id": cliente_id, "falta_cliente": not (cliente["nif"] and cliente["direccion"]),
            "anteriores": [{k: f[k] for k in ("id", "codigo", "fecha", "clase", "total_cent", "por_tipo")}
                           for f in antes],
            "facturado_cent": facturado, "queda": gestion_parte.cuentas(queda, 0),
            "lineas": lineas, "falta": _falta(conn, v, d, lineas, cliente, antes), "entre_empresas": empresa,
            "aceptado_el": v["decidido_en"][:10], "hoy": hoy.isoformat(),
            "vencimiento": (hoy + timedelta(days=PLAZO_EMPRESAS if empresa else 0)).isoformat(),
            "retencion_bp": d["retencion_bp"] if retiene else 0,
            "retenciones": {str(k): x for k, x in RETENCIONES.items()} if retiene else {"0": RETENCIONES[0]},
            "retencion_no": None if retiene or not d["retencion_bp"] else
            "El presupuesto preveía retención, pero un particular no retiene (RD 439/2007, art. 76.1): va sin ella."}


def _fechas(operacion: str, vence: str | None, hoy: date, empresa: bool) -> tuple[date, date]:
    trabajo = _fecha(operacion, "El día en que terminaste el trabajo")
    if trabajo > hoy:
        raise DatoNoValido("El trabajo no puede terminar después de hoy: la factura se hace cuando está hecho. Si te"
                           " han pagado una señal, haz la factura de la señal.")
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


def _dia_senal(recibida: str, hoy: date, aceptado: date) -> date:
    """La señal se factura cuando ha llegado el dinero (Ley 37/1992, art. 75.Dos), no cuando se pide."""
    dia = _fecha(recibida, "El día en que te pagaron la señal")
    if dia > hoy:
        raise DatoNoValido("La señal se factura cuando ya te la han pagado (Ley 37/1992, art. 75.Dos): ese día todavía"
                           " no ha llegado.")
    if dia < aceptado - timedelta(days=365):
        raise DatoNoValido("Esa señal es de más de un año antes de que aceptara el presupuesto: revisa la fecha.")
    return dia


def _cuando(d: dict) -> str:
    if d.get("clase"):
        return gestion_parte.cuando(d)
    if d.get("periodo"):
        return f"Servicio del {_dia(d['periodo']['desde'])} al {_dia(d['periodo']['hasta'])}"
    return f"Trabajo terminado el {_dia(d['fecha_operacion'])}"


def componer(d: dict, lineas: list[dict]) -> str:
    """El texto exacto de la factura o de la rectificativa. Cambiar una coma cambia la huella."""
    if d.get("clase"):
        return gestion_parte.componer(d, lineas)
    e, c, t, signo = d["emisor"], d["cliente"], d["totales"], -1 if d["rectifica"] else 1
    texto = [f"{e['nombre']} · NIF {e['nif']} · {e['direccion']} · {e['telefono']}"
             + (f" · {e['correo']}" if e["correo"] else ""),
             f"{'FACTURA RECTIFICATIVA' if d['rectifica'] else 'FACTURA'} {d['codigo']}",
             f"Fecha: {_dia(d['fecha'])} · {_cuando(d)}"]
    if d["rectifica"]:
        texto.append(f"Rectifica la factura {d['rectifica']['codigo']} del {_dia(d['rectifica']['fecha'])}:"
                     f" {d['rectifica']['motivo']}")
    texto += ["", f"Cliente: {c['nombre']} · NIF {c['nif']} · {c['direccion']}",
              f"Trabajo: {d['titulo']}" + (f" · {d['lugar']}" if d["lugar"] else "") + f" (presupuesto"
                  f" {d['presupuesto']})",
              "", "Precios por unidad sin IVA:"]
    for n, ln in enumerate(lineas, 1):
        texto.append(gestion_parte.linea_texto(n, ln))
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
                for x in d.get("completo", t)["por_tipo"] if x["base_cent"] != x["bruta_cent"]]
    comunes += [(f"Ya facturado en {a['codigo']}", -x["base_cent"], x["iva_bp"])
                for a in d.get("deducido", ()) for x in a["por_tipo"]]
    conn.executemany(
        "INSERT INTO linea_factura (factura_id, descripcion, cantidad, precio_unit_cent, total_cent, exento_iva)"
        " VALUES (?, ?, ?, ?, ?, ?)", [(fid, texto, signo, x, signo * x, int(iva == 0)) for texto, x, iva in comunes])
    if len(con_iva) > 1:
        conn.executemany("INSERT INTO factura_iva (factura_id, tipo_bp, base_cent, cuota_cent) VALUES (?, ?, ?, ?)",
                         [(fid, x["iva_bp"], signo * x["base_cent"], signo * x["cuota_cent"]) for x in con_iva])
    documento = componer(d, lineas)
    if d.get("periodo"):  # también antes: la base mira que ese periodo no esté ya facturado
        conn.execute("INSERT INTO gestion_cuota_factura (factura_id, version_id, periodo) VALUES (?, ?, ?)",
                     (fid, v["id"], d["periodo"]["desde"]))
    if d.get("clase"):  # antes que `gestion_factura`: la base mira aquí si entre todas pasan de lo aceptado
        conn.execute("INSERT INTO gestion_parcial (factura_id, clase) VALUES (?, ?)", (fid, d["clase"]))
    conn.execute(
        "INSERT INTO gestion_factura (factura_id, version_id, retencion_bp, retencion_cent, fecha_operacion,"
        " vencimiento, datos, documento, documento_sha256) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (fid, v["id"], d["retencion_bp"], signo * t["retencion_cent"], d["fecha_operacion"], d["vencimiento"],
         json.dumps(d, ensure_ascii=False, sort_keys=True), documento, huella(documento.encode("utf-8"))))
    verifactu.registrar(conn, fid, "alta")
    return fid


def probar(conn: sqlite3.Connection, version_id: int, clase: str, importe_cent: int, hoy: date) -> dict:
    """Las cuentas de una señal o de una parte, para verlas antes de hacerla."""
    if clase not in ("senal", "parte"):
        raise DatoNoValido("El importe solo se escribe en una señal o en una parte.")
    p = _parcial(propuesta(conn, version_id, hoy), clase, importe_cent, "Sin decir todavía")
    return gestion_parte.cuentas(p["por_tipo"], 0)


def _parcial(p: dict, clase: str, importe_cent: int | None, concepto: str | None) -> dict:
    """Lo que cambia en el documento cuando no se factura el presupuesto entero de una vez."""
    queda = p["queda"]["total_cent"]
    comun = {"clase": clase, "plantilla": gestion_parte.PLANTILLA}
    if clase == "final":
        if not p["anteriores"]:
            raise DatoNoValido("No hay ninguna señal ni parte facturada: haz la factura del trabajo entero.")
        return {**comun, "completo": p["totales"], "por_tipo": p["queda"]["por_tipo"],
                "deducido": [{k: a[k] for k in ("id", "codigo", "fecha", "clase", "por_tipo")}
                             for a in p["anteriores"]]}
    if isinstance(importe_cent, bool) or not isinstance(importe_cent, int) or importe_cent < gestion_parte.MINIMO:
        raise DatoNoValido("Escribe cuánto facturas, con el IVA incluido: al menos 1 €.")
    if importe_cent > queda:
        raise DatoNoValido(f"Quedan {_eur(queda)} por facturar: no se puede facturar más.")
    if clase == "parte" and importe_cent == queda:
        raise DatoNoValido("Eso es todo lo que queda: haz la factura "
                           + ("final." if p["anteriores"] else "del trabajo entero."))
    if 0 < queda - importe_cent < gestion_parte.MINIMO:
        raise DatoNoValido("Dejarías menos de 1 € para la factura final: revisa el importe.")
    if clase == "parte":
        concepto = _texto(concepto, "qué parte está hecha", 200, 5)
        if not concepto:
            raise DatoNoValido("Di qué parte del trabajo está hecha: sale en la factura (RD 1619/2012, art. 6.1.f).")
    else:
        concepto = f"Señal a cuenta de «{p['titulo']}»"
    por_tipo = gestion_parte.repartir(p["queda"]["por_tipo"], importe_cent)
    return {**comun, "por_tipo": por_tipo, "lineas": gestion_parte.lineas(concepto, por_tipo),
            "aceptado_cent": p["totales"]["total_cent"], "facturado_antes_cent": p["facturado_cent"]}


def facturar(conn: sqlite3.Connection, version_id: int, persona_id: int, fecha_operacion: str,
             vencimiento: str | None = None, retencion_bp: int = 0, momento: datetime | None = None,
             serie: str | None = None, clase: str = "total", importe_cent: int | None = None,
             concepto: str | None = None, forma: str | None = None,
             cobro_ids: list[int] | None = None, cobro_nuevo: bool = False, facturado_cent: int | None = None) -> int:
    """La factura completa de un presupuesto aceptado, con fecha de hoy. Devuelve su id. Todo o nada.

    `clase`: `total` (el trabajo entero), `senal` (lo que ya ha pagado el cliente antes de hacerlo), `parte` (algo ya
    hecho) o `final` (el resto). `importe_cent`, con impuestos, y solo en la señal y la parte. En la señal,
    `fecha_operacion` es el día en que llegó el dinero y `forma`, cómo: el cobro queda apuntado con la factura
    (`cobro_ids` y `cobro_nuevo`: ver `gestion_cuentas.cobrar_senal`). `facturado_cent` es lo que ya había
    facturado cuando la persona abrió la pantalla: si ha cambiado, es un envío repetido o lo ha hecho otro, y no se
    factura."""
    momento = momento or datetime.now()
    hoy = momento.date()
    with transaccion(conn):
        p = propuesta(conn, version_id, hoy)
        if facturado_cent is not None and facturado_cent != p["facturado_cent"]:
            raise DatoNoValido(f"Mientras lo mirabas ha cambiado lo facturado de este presupuesto: ya van"
                               f" {_eur(p['facturado_cent'])}. Mira sus facturas antes de hacer otra.")
        if p["falta"]:
            raise DatoNoValido(" ".join(p["falta"]))
        if isinstance(retencion_bp, bool) or retencion_bp not in RETENCIONES:
            raise DatoNoValido("La retención de IRPF es del 15, del 7 o del 1 %, o ninguna.")
        if str(retencion_bp) not in p["retenciones"]:
            raise DatoNoValido("Este cliente es un particular: no retiene IRPF (RD 439/2007, art. 76.1).")
        if clase != "total" and clase not in gestion_parte.CLASES:
            raise DatoNoValido("Se factura el trabajo entero, una señal, una parte o la final.")
        if clase == "total" and p["anteriores"]:
            raise DatoNoValido(f"Ya hay algo facturado de este presupuesto ({_codigos(p['anteriores'])}): haz la"
                               " factura final, que lo descuenta.")
        if clase not in ("senal", "parte") and importe_cent is not None:
            raise DatoNoValido("El importe solo se escribe en una señal o en una parte: el resto lo calcula el"
                               " programa.")
        if clase == "senal":
            # Ya está pagada: no hay plazo que contar.
            trabajo, fin = _dia_senal(fecha_operacion, hoy, date.fromisoformat(p["aceptado_el"])), hoy
        else:
            trabajo, fin = _fechas(fecha_operacion, vencimiento, hoy, p["entre_empresas"])
        if clase == "final":
            for a in p["anteriores"]:
                cobrada = de_factura_id(conn, a["id"])["fecha_operacion"]
                if a["clase"] == "senal" and cobrada > trabajo.isoformat():
                    raise DatoNoValido(f"La señal {a['codigo']} se cobró el {_dia(cobrada)}, después del día en que"
                                       " dices que terminaste. Una señal es un pago anticipado: revisa la fecha.")
        v = pr.version(conn, version_id)
        o = json.loads(v["datos"])
        parcial = _parcial(p, clase, importe_cent, concepto) if clase != "total" else {}
        lineas = parcial.get("lineas", p["lineas"])
        t = (gestion_parte.cuentas(parcial.pop("por_tipo"), retencion_bp) if parcial
             else pr.totales(lineas, o["descuento_bp"], retencion_bp))
        d = {"rectifica": None, "fecha": hoy.isoformat(), "fecha_operacion": trabajo.isoformat(),
             "vencimiento": fin.isoformat(), "emisor": pr._emisor(conn), "cliente": p["cliente"], "titulo": o["titulo"],
             "lugar": o["lugar"], "presupuesto": v["numero"], "descuento_bp": o["descuento_bp"],
             "retencion_bp": retencion_bp, "totales": t, "plantilla": PLANTILLA,
             "exencion": o["sin_iva_motivo"] if any(ln["iva_bp"] == 0 for ln in lineas) else None, **parcial}
        fid = _guardar(conn, v, d, lineas, persona_id, pr.cliente_de(conn, v["pres_id"]), momento, "completa", serie)
        if clase == "senal":
            from . import gestion_cuentas  # usa este módulo: se importa aquí para no hacer un ciclo
            gestion_cuentas.cobrar_senal(conn, version_id, fid, persona_id, trabajo.isoformat(), forma, momento,
                                         cobro_ids, cobro_nuevo)
        return fid


def de_factura_id(conn: sqlite3.Connection, factura_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM gestion_factura WHERE factura_id = ?", (factura_id,)).fetchone()


def _lineas_de(conn: sqlite3.Connection, version_id: int, d: dict) -> list[dict]:
    """Las líneas que lleva el documento: las del presupuesto, o la suya si es una señal o una parte."""
    return d["lineas"] if "lineas" in d else _lineas(conn, version_id)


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
        final = next((x for x in vigentes(conn, g["version_id"]) if x["clase"] == "final"), None)
        if final and final["id"] != factura_id:
            raise DatoNoValido(f"La factura final {final['codigo']} descuenta esta: rectifica primero la final.")
        dia = _fecha(fecha, "La fecha de la rectificativa") if fecha else momento.date()
        if dia < date.fromisoformat(f["fecha"]):
            raise DatoNoValido("La rectificativa no puede tener fecha anterior a la factura que rectifica.")
        # Los datos son los de la factura que se corrige, no los de hoy; el emisor, el de hoy, como en las demás.
        d = {**json.loads(g["datos"]), "fecha": dia.isoformat(), "vencimiento": None, "emisor": pr._emisor(conn),
             "rectifica": {"id": f["id"], "codigo": f["codigo"], "fecha": f["fecha"],
                           "motivo": motivo}}
        v = pr.version(conn, g["version_id"])
        return _guardar(conn, v, d, _lineas_de(conn, v["id"], d), persona_id, f["cliente_id"], momento,
                        "rectificativa", serie)


def _deducido_igual(conn: sqlite3.Connection, deducido: list[dict]) -> bool:
    for a in deducido:
        f = conn.execute("SELECT * FROM factura WHERE id = ?", (a["id"],)).fetchone()
        tipos = {x for x in facturacion.tipos_iva(conn, f) if x[1]} if f else set()
        if f is None or f["codigo"] != a["codigo"] or f["fecha"] != a["fecha"] or {
                (x["iva_bp"], x["base_cent"], x["cuota_cent"]) for x in a["por_tipo"] if x["iva_bp"]} != tipos or sum(
                x["base_cent"] for x in a["por_tipo"] if not x["iva_bp"]) != f["exento_cent"]:
            return False
    return True


def verificar(conn: sqlite3.Connection, factura_id: int) -> bool:
    """Rehace las cuentas y el texto, y los compara con la factura común, el documento y su huella."""
    g = de_factura_id(conn, factura_id)
    if g is None:
        raise NoEncontrado(f"No existe la factura {factura_id}.")
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone()
    d, signo = json.loads(g["datos"]), -1 if f["rectifica_id"] else 1
    lineas = _lineas_de(conn, g["version_id"], d)
    t = pr.totales(lineas, d["descuento_bp"], g["retencion_bp"])
    if d.get("clase") == "final":  # lo aceptado menos lo que dicen, hoy, las facturas que descuenta
        if t["por_tipo"] != d["completo"]["por_tipo"] or not _deducido_igual(conn, d["deducido"]):
            return False
        t = gestion_parte.cuentas(gestion_parte.resto(t, d["deducido"]), g["retencion_bp"])
    elif d.get("clase"):
        t = gestion_parte.cuentas(d["totales"]["por_tipo"], g["retencion_bp"])
        if gestion_parte.lineas(lineas[0]["descripcion"], t["por_tipo"]) != lineas:
            return False
    iva = {(x["iva_bp"], signo * x["base_cent"], signo * x["cuota_cent"]) for x in t["por_tipo"]
           if x["iva_bp"] and x["base_cent"]}
    guardado = {x for x in facturacion.tipos_iva(conn, f) if x[1]}
    return (t == d["totales"] and iva == guardado and f["total_cent"] == signo * t["total_cent"]
            and f["codigo"] == d["codigo"] and f["fecha"] == d["fecha"] and componer(d, lineas) == g["documento"]
            and huella(g["documento"].encode("utf-8")) == g["documento_sha256"])


def aviso_plazo(empresa: bool, trabajo: str, fecha: str, senal: bool = False) -> str | None:
    """RD 1619/2012, art. 11.1: a un consumidor, el día del trabajo; a una empresa, antes del 16 del mes siguiente."""
    a, b = date.fromisoformat(trabajo), date.fromisoformat(fecha)
    if not empresa:
        if senal:  # la operación de una señal es su cobro (Ley 37/1992, art. 75.Dos)
            return ("La factura de una señal se hace el día en que la cobras (Ley 37/1992, art. 75.Dos; RD 1619/2012,"
                    " art. 11.1): esta sale más tarde. Pregunta a tu asesor si cambia de trimestre." if b > a else None)
        return ("La factura a un particular se hace el día en que termina el trabajo (RD 1619/2012, art. 11.1): esta"
                " sale más tarde. Pregunta a tu asesor si cambia de trimestre." if b > a else None)
    limite = date(a.year + a.month // 12, a.month % 12 + 1, 16)
    que = "a cobrar la señal" if senal else "al trabajo"
    return (f"La factura a una empresa se hace antes del día 16 del mes siguiente {que} (RD 1619/2012, art."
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
            "pres_id": v["pres_id"], "datos": d, "clase": "cuota" if d.get("periodo") else d.get("clase"),
            "lineas": _lineas_de(conn, g["version_id"], d), "documento": g["documento"],
            "documento_sha256": g["documento_sha256"], "logo": pf.logo(conn), "demo": DEMO,
            "rectificada_por": dict(r) if r else None, "integro": verificar(conn, factura_id),
            "aviso_plazo": None if f["rectifica_id"] else aviso_plazo(empresa, g["fecha_operacion"], f["fecha"],
                                                                         d.get("clase") == "senal")}


def lista(conn: sqlite3.Connection, pres_id: int | None = None, limite: int = 500) -> list[dict]:
    """Las facturas de Gestión, la última primero."""
    donde, params = ("WHERE v.pres_id = ?", [pres_id]) if pres_id is not None else ("", [])
    return [dict(x) for x in conn.execute(
        "SELECT f.id, f.codigo, f.tipo, f.fecha, f.total_cent, f.cliente_id, f.destinatario_nombre AS cliente,"
        " g.retencion_cent, f.total_cent - g.retencion_cent AS a_cobrar_cent, g.vencimiento, g.version_id, v.pres_id,"
        " v.numero AS presupuesto, o.codigo AS rectifica, r.codigo AS rectificada_por, q.periodo,"
        " CASE WHEN q.periodo IS NULL THEN x.clase ELSE 'cuota' END AS clase"
        " FROM gestion_factura g"
        " JOIN factura f ON f.id = g.factura_id JOIN pres_version v ON v.id = g.version_id"
        " LEFT JOIN factura o ON o.id = f.rectifica_id LEFT JOIN factura r ON r.rectifica_id = f.id"
        " LEFT JOIN gestion_parcial x ON x.factura_id = f.id"
        " LEFT JOIN gestion_cuota_factura q ON q.factura_id = f.id"
        f" {donde} ORDER BY f.fecha DESC, f.id DESC LIMIT ?", (*params, limite))]  # noqa: S608


def por_facturar(conn: sqlite3.Connection) -> list[dict]:
    """Presupuestos aceptados y sin anular a los que les queda algo por facturar: todo, o el resto tras una señal."""
    return [{**dict(x), "queda_cent": x["total_cent"] - x["facturado_cent"]} for x in conn.execute(
        "SELECT v.id AS version_id, v.pres_id, v.numero, p.titulo, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, ''))"
        " AS cliente, v.aceptado_total_cent AS total_cent, substr(v.decidido_en, 1, 10) AS aceptado_el,"
        " IFNULL(f.suma, 0) AS facturado_cent"
        " FROM pres_version v JOIN pres p ON p.id = v.pres_id JOIN cliente c ON c.id = p.cliente_id"
        " LEFT JOIN (SELECT version_id, SUM(total_cent) AS suma FROM gestion_vigente GROUP BY version_id) f"
        " ON f.version_id = v.id"
        " WHERE v.estado = 'aceptado' AND v.id NOT IN (SELECT version_id FROM pres_anulacion)"
        " AND json_extract(v.datos, '$.cada') IS NULL"  # lo que se repite va por cuotas (`gestion_cuotas.py`)
        " AND (f.suma IS NULL OR f.suma < v.aceptado_total_cent)"
        " ORDER BY v.decidido_en, v.id")]


# --- PDF -----------------------------------------------------------------------------------------------------------

def _filas(p: pdf_sencillo.Pdf, y: float, filas: list[tuple[str, str]]) -> float:
    """Del trabajo entero a lo que queda, antes de los totales de una factura final."""
    y += 6
    for nombre, cifra in filas:
        if y + 20 > pf.ABAJO:
            p.pagina()
            y = 60
        p.texto(440, y, nombre, 9.5, gris=0.3, derecha=True)
        p.texto(pf.DER, y, cifra, 9.5, derecha=True)
        y += 14
    p.linea(330, y - 5, pf.DER, y - 5, 0.8, 0.3)
    return y + 6


def hacer_pdf(conn: sqlite3.Connection, factura_id: int) -> tuple[str, bytes]:
    """El PDF de la factura, con el logo: lo mismo que dice el documento guardado."""
    if not verificar(conn, factura_id):
        raise DatoNoValido("Esta factura no coincide con lo que se guardó: no se hace el PDF.")
    g = de_factura_id(conn, factura_id)
    d = json.loads(g["datos"])
    lineas, clase = _lineas_de(conn, g["version_id"], d), d.get("clase")
    rect, signo = d["rectifica"], -1 if d["rectifica"] else 1
    titulo = "Factura rectificativa" if rect else "Factura"
    p = pdf_sencillo.Pdf(f"{titulo} {d['codigo']} · {d['emisor']['nombre']}")
    p.pagina()
    datos = [gestion_parte.CLASES[clase]] if clase else []
    datos += [f"Fecha {_dia(d['fecha'])}", _cuando(d)]
    if d["vencimiento"] and clase != "senal":
        datos.append(f"Vence el {_dia(d['vencimiento'])}")
    y = pf._cabecera(conn, p, {**d, "numero": d["codigo"], "version": 1}, titulo, datos)
    for trozo in pdf_sencillo.partir(f"Rectifica la factura {rect['codigo']} del {_dia(rect['fecha'])}:"
                                     f" {rect['motivo']}",
                                     9.5, pf.DER - pf.IZQ, True) if rect else []:
        p.texto(pf.IZQ, y, trozo, 9.5, negrita=True)
        y += 14
    y = pf._tabla(p, y + (8 if rect else 0), [{**ln, "importe_cent": signo * ln["importe_cent"],
                                               "cantidad_mil": signo * ln["cantidad_mil"]} for ln in lineas])
    if clase == "final":
        y = _filas(p, y, gestion_parte.filas_final(d, signo))
    t = d["totales"]
    con_signo = {**{k: signo * t[k] for k in ("suma_cent", "descuento_cent", "total_cent", "retencion_cent",
                                             "a_cobrar_cent")},
                 "por_tipo": [{**x, "base_cent": signo * x["base_cent"], "cuota_cent": signo * x["cuota_cent"]}
                              for x in t["por_tipo"]]}
    y = pf._totales(p, y, d, con_signo, "Retención de IRPF", "Exento de IVA")
    pie = [f"Exento de IVA: {d['exencion']}"] if d["exencion"] else []
    pie += [gestion_parte.como_va(d)] if clase in ("senal", "parte") and not rect else []
    pie += [f"Presupuesto {d['presupuesto']}.", DEMO]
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
