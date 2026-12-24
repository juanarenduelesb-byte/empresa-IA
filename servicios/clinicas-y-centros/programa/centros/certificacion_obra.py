"""Reformas (R3, RE2, RE11 y RE12): certificaciones a origen de la obra, cada una con su factura y su IVA, y sus cobros.

**Certificación a origen.** Como en Presto, Menfis o Midex (leídos en R0): para cada partida del presupuesto aceptado
(solo de los capítulos aceptados: lo que no se aceptó no se hace) se escribe lo **ejecutado hasta un día** («a
origen»). Lo de esta certificación es lo de a origen menos lo ya certificado en la anterior. Los importes también se
calculan a origen (cantidad a origen × precio, al céntimo) y se restan, así que la suma de todas las certificaciones
da justo el presupuesto aceptado cuando la obra está entera. A origen no pasa de lo presupuestado (un exceso de
medición pide un presupuesto nuevo, que el programa todavía no hace) ni va hacia atrás (para corregir, se anula la
última certificación rectificando su factura). Se certifica con la obra en obra, parada o terminada.

**La factura** (RD 1619/2012, leído en el BOE en R0; copia en `servicios/oficios/reformas/normativa.md`). Siempre
**completa**, nunca ticket (art. 4.1: una certificación casi nunca baja de 400 €), en la serie de facturas completas
de la caja y con su numeración correlativa sin huecos (`facturacion.py`, N13), con lo que pide el art. 6.1:
número y serie (a), fecha de expedición (b), nombre, NIF y domicilio de la empresa y del cliente (c, d y e), cada
partida con su **precio unitario sin IVA** (f), el **tipo** (g), la **cuota aparte** (h) y el **periodo certificado**
como fecha de las operaciones (i). Un tipo por factura, así que no hace falta separar la base por tipos (6.2.c).

**El IVA** (Ley 37/1992, arts. 90.Uno y 91.Uno.2.10.º en la redacción del RDL 29/2026, desde el 1/12/2026). Cada
factura lleva el tipo que elige la empresa con la **propuesta** a la vista, calculada como en el presupuesto
(`presupuesto_obra.iva_propuesto`): 10 % solo si se cumplen a) el tipo de obra, b) la vivienda terminó al menos dos
años antes del inicio de la obra y c) los materiales no pasan del 40 % de la base; si no, 21 %. **El c) se mide sobre
lo ejecutado a origen** (la obra hasta hoy), no sobre una certificación suelta: una certificación de solo azulejo no
cambia lo que es la obra (hipótesis; cómo se mide lo dice el asesor, pregunta 19.d de docs/21). Si la empresa elige
otro tipo, escribe por qué y queda en la factura.

**El cobro** (RE11). Desde el 1/12/2026 el 10 % pide que la obra se pague con tarjeta, transferencia, cheque
nominativo o ingreso en cuenta (91.Uno.2.10.º a, párrafo tercero). Cobrar en **efectivo** una factura al 10 % no se
deja sin avisar: solo con el aviso aceptado, y el cobro queda marcado. **Bizum** no lo nombra el artículo: se trata
igual que el efectivo hasta que lo diga el asesor (pregunta 19.e). Qué hacer con una factura al 10 % cobrada en
efectivo (¿rectificar al 21 %?) lo dice el asesor (19.a): el programa no lo decide solo. El dinero cobrado entra en la
caja del día (`caja.resumen_dia`), como los cobros de las facturas del taller. Un cobro apuntado por error no se
borra: se **anula** con el motivo, como un ticket (repaso del 15/12, migración 0054), y deja de contar en la factura y
en la caja de su día; con la caja de ese día cerrada, no.

**Inversión del sujeto pasivo** (R6, RE13; leídos en el BOE el 15/12/2026, copia en `normativa.md`). Cuando la
empresa trabaja para un promotor (Ley 37/1992, art. 84.Uno.2.º f, párrafo primero) o para el contratista principal u
otro subcontratista (párrafo segundo) en una obra de **urbanización de terrenos o construcción o rehabilitación de
edificaciones**, el sujeto pasivo es el destinatario, si es empresario o profesional: la factura va **sin cuota**, con
el **NIF del destinatario** (RD 1619/2012, art. 6.1.d 2.º) y la mención **«inversión del sujeto pasivo»** (6.1.m). El
programa no lo adivina: lo **apunta la empresa** en la obra (`apuntar_isp`) con lo que le **comunica el destinatario**
«expresa y fehacientemente» (Reglamento del IVA, art. 24 quater.3 y 4), «con carácter previo o simultáneo» (24
quater.6), por ejemplo con su **declaración escrita firmada** (24 quater.7). En una obra de otra constructora no se
certifica hasta decir si va o no va con inversión. Con inversión, la factura no lleva tipo ni cuota: el tipo lo aplica
el destinatario al autorrepercutirse (hipótesis: el 6.1.g pide el tipo «en su caso», y aquí no se aplica ninguno;
pregunta 19.g de docs/21). Qué es «rehabilitación» lo define el art. 20.Uno.22.º B) (más del 50 % del proyecto en
estructura, fachadas o cubiertas y coste por encima del 25 % del valor de la edificación): lo confirma la empresa con el
destinatario, el programa no lo calcula.

No hecho y dicho: retenciones de garantía (sin fuente), excesos de medición y precios contradictorios, una misma
factura con partidas con y sin inversión (6.2.b: aquí una factura es de una obra y va entera con o sin ella),
VERI*FACTU (RE7, desactivado como en centros). Borrador sin revisión fiscal.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta

from . import caja, facturacion, limite_efectivo, obras, verifactu
from . import presupuesto_obra as po
from .consentimientos import AVISO_BORRADOR, huella
from .db import transaccion
from .errores import CajaCerrada, DatoNoValido, NoEncontrado

NORMA_IVA = "Ley 37/1992, arts. 90.Uno y 91.Uno.2.10.º"
NORMA_FACTURA = "RD 1619/2012, arts. 4.1 y 6.1"
NORMA_ISP = "Ley 37/1992, art. 84.Uno.2.º f); RD 1624/1992, art. 24 quater; RD 1619/2012, art. 6.1.d) 2.º y m)"
INVERSION = 0  # tipo de la factura con inversión del sujeto pasivo: sin cuota (la repercute el destinatario)
NOMBRES_IVA = {INVERSION: "Inversión del sujeto pasivo (sin cuota)", 1000: "10 %", 2100: "21 %"}
# RD 1619/2012, art. 6.1.m): «la mención "inversión del sujeto pasivo"», literal.
MENCION_ISP = "inversión del sujeto pasivo"
# Ley 37/1992, art. 84.Uno.2.º f): párrafo primero (contrato directo con el promotor) y segundo (el destinatario es el
# contratista principal u otro subcontratista).
RELACIONES = {"promotor": "El promotor de la obra (contrato directo con él)",
              "contratista_principal": "El contratista principal (la empresa es subcontratista)",
              "subcontratista": "Otro subcontratista (la empresa subcontrata con él)"}
OBJETOS = {"urbanizacion": "Urbanización de terrenos", "construccion": "Construcción de edificaciones",
           "rehabilitacion": "Rehabilitación de edificaciones (Ley 37/1992, art. 20.Uno.22.º B)"}
FORMAS_ISP = {"declaracion_firmada": "Declaración escrita firmada por el destinatario (RIVA art. 24 quater.7)",
              "otra": "Otra comunicación expresa y fehaciente (RIVA art. 24 quater.3 y 4): se dice cuál"}
TIPOS_ISP = ("otra_constructora", "local")  # obras.TIPOS que pueden ser de un promotor o de otra constructora
ESTADOS_CERTIFICABLES = ("en_obra", "parada", "terminada")
FORMAS = {"transferencia": "Transferencia o ingreso en cuenta", "tarjeta": "Tarjeta", "cheque": "Cheque nominativo",
          "efectivo": "Efectivo", "bizum": "Bizum"}
# Art. 91.Uno.2.10.º a), párrafo tercero: «tarjeta de crédito o débito, transferencia bancaria, cheque nominativo o
# ingreso en cuentas en entidades de crédito». Bizum no está nombrado: se trata como el efectivo (pregunta 19.e).
FORMAS_DEL_10 = ("tarjeta", "transferencia", "cheque")
AVISO_EFECTIVO = ("Esta factura lleva el IVA del 10 % (Ley 37/1992, art. 91.Uno.2.10.º) y desde el 1/12/2026 ese tipo"
                  " exige cobrar con tarjeta, transferencia, cheque nominativo o ingreso en cuenta. {forma} no está en"
                  " esa lista{bizum}. Si lo cobras así, queda apuntado y marcado; qué hacer con la factura (por"
                  " ejemplo, rectificarla al 21 %) lo dice tu asesor fiscal.")


def _dia(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def _fecha(valor, nombre: str) -> date:
    try:
        return date.fromisoformat(str(valor)[:10])
    except ValueError:
        raise DatoNoValido(f"La fecha {nombre} no es válida.") from None


def _persona(conn: sqlite3.Connection, persona_id: int) -> str:
    f = conn.execute("SELECT nombre FROM persona WHERE id = ? AND activa = 1", (persona_id,)).fetchone()
    if not f:
        raise NoEncontrado("La persona no existe o está dada de baja.")
    return f["nombre"]


# --- Lo certificado hasta ahora ------------------------------------------------------------------------------------

def _vigentes(conn: sqlite3.Connection, obra_id: int) -> list[sqlite3.Row]:
    """Las certificaciones de la obra cuya factura no está rectificada, por número."""
    return conn.execute(
        "SELECT c.* FROM obra_certificacion c WHERE c.obra_id = ?"
        " AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = c.factura_id) ORDER BY c.numero",
        (obra_id,)).fetchall()


def _certificacion(conn: sqlite3.Connection, certificacion_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM obra_certificacion WHERE id = ?", (certificacion_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la certificación {certificacion_id}.")
    return f


def obra_de(conn: sqlite3.Connection, certificacion_id: int) -> int:
    return _certificacion(conn, certificacion_id)["obra_id"]


def _partidas(conn: sqlite3.Connection, presupuesto_id: int) -> list[dict]:
    """Las partidas de los capítulos aceptados, con su número «01.02» y su capítulo."""
    salida = []
    for c in po.capitulos_de(conn, presupuesto_id):
        if not c["aceptado"]:
            continue
        for ln in c["lineas"]:
            salida.append({"linea_id": ln["id"], "numero": f"{c['numero']:02d}.{ln['numero']:02d}",
                           "capitulo": c["nombre"], "codigo": ln["codigo"], "descripcion": ln["descripcion"],
                           "unidad": ln["unidad"], "precio_cent": ln["precio_cent"],
                           "material_cent": ln["material_cent"], "presupuestado_mil": ln["cantidad_mil"],
                           "presupuestado_cent": ln["importe_cent"]})
    return salida


def _anteriores(conn: sqlite3.Connection, obra_id: int) -> dict[int, sqlite3.Row]:
    """Lo certificado a origen en la última certificación vigente, por partida (cada certificación guarda todas)."""
    v = _vigentes(conn, obra_id)
    if not v:
        return {}
    return {f["linea_id"]: f for f in conn.execute(
        "SELECT * FROM obra_certificacion_linea WHERE certificacion_id = ?", (v[-1]["id"],))}


def puede_certificar(conn: sqlite3.Connection, obra_id: int) -> tuple[bool, str | None]:
    o = po._obra(conn, obra_id)
    isp = isp_vigente(conn, obra_id)
    if o["tipo"] == "otra_constructora" and isp is None:
        return False, ("Obra para otra constructora: antes de certificar, apunta si va con inversión del sujeto pasivo"
                       " (Ley 37/1992, art. 84.Uno.2.º f; RD 1619/2012, art. 6.1.m). Va con ella si es una"
                       " urbanización, construcción o rehabilitación y el destinatario, empresario, te lo ha comunicado"
                       " (Reglamento del IVA, art. 24 quater).")
    if isp and isp["aplica"] and o["tipo"] not in TIPOS_ISP:
        return False, (f"La obra es ahora «{obras.TIPOS[o['tipo']].lower()}» y tiene apuntada la inversión del sujeto"
                       " pasivo: apunta que ya no aplica o vuelve a cambiar el tipo de obra.")
    if not po.aceptado(conn, obra_id):
        return False, "La obra no tiene un presupuesto aceptado y firmado: se certifica sobre él."
    if o["estado"] not in ESTADOS_CERTIFICABLES:
        return False, (f"La obra está {obras.ESTADOS[o['estado']].lower()}: se certifica con la obra en obra, parada"
                       " o terminada.")
    return True, None


# --- Inversión del sujeto pasivo (R6, RE13) ------------------------------------------------------------------------

def isp_vigente(conn: sqlite3.Connection, obra_id: int) -> sqlite3.Row | None:
    """Lo último que la empresa ha apuntado de la inversión del sujeto pasivo de la obra (o nada)."""
    return conn.execute("SELECT * FROM obra_isp WHERE obra_id = ? ORDER BY id DESC LIMIT 1", (obra_id,)).fetchone()


def _isp_aplica(conn: sqlite3.Connection, obra_id: int) -> bool:
    v = isp_vigente(conn, obra_id)
    return bool(v and v["aplica"])


def isp_historia(conn: sqlite3.Connection, obra_id: int) -> list[dict]:
    """Todo lo apuntado de la inversión del sujeto pasivo de la obra, lo último primero, con quién."""
    return [dict(f) for f in conn.execute(
        "SELECT i.*, p.nombre AS persona FROM obra_isp i JOIN persona p ON p.id = i.persona_id WHERE i.obra_id = ?"
        " ORDER BY i.id DESC", (obra_id,))]


def apuntar_isp(conn: sqlite3.Connection, obra_id: int, persona_id: int, aplica: bool, relacion: str | None = None,
                objeto: str | None = None, comunicado_el: str | None = None, forma: str | None = None,
                nota: str | None = None, momento: datetime | None = None) -> dict:
    """Apunta si la obra va con inversión del sujeto pasivo (Ley 37/1992, art. 84.Uno.2.º f) y lo que comunicó el
    destinatario (RIVA art. 24 quater.3, 4, 6 y 7). No cambia lo ya emitido: vale para las certificaciones
    siguientes. Devuelve lo apuntado y los avisos."""
    momento = momento or datetime.now()
    nota = po._texto(nota, "la nota", 300, minimo=5)
    avisos = []
    with transaccion(conn):
        o = po._obra(conn, obra_id)
        _persona(conn, persona_id)
        if not isinstance(aplica, bool):
            raise DatoNoValido("Di si la obra va o no va con inversión del sujeto pasivo.")
        if aplica:
            if o["tipo"] not in TIPOS_ISP:
                raise DatoNoValido(f"La obra es «{obras.TIPOS[o['tipo']].lower()}»: la inversión del sujeto pasivo"
                                   " (art. 84.Uno.2.º f) es para obras de un promotor o de otra constructora. Si es"
                                   " así, cambia antes el tipo de obra.")
            if relacion not in RELACIONES:
                raise DatoNoValido("Di para quién trabajas en esta obra: el promotor, el contratista principal u otro"
                                   " subcontratista (art. 84.Uno.2.º f).")
            if objeto not in OBJETOS:
                raise DatoNoValido("Di qué es la obra: urbanización de terrenos, construcción o rehabilitación de"
                                   " edificaciones (art. 84.Uno.2.º f). Una reforma que no es nada de eso no va con"
                                   " inversión del sujeto pasivo.")
            if forma not in FORMAS_ISP:
                raise DatoNoValido("Di cómo te lo ha comunicado el destinatario: con su declaración escrita firmada"
                                   " u otra comunicación expresa y fehaciente (RIVA art. 24 quater).")
            if forma == "otra" and not nota:
                raise DatoNoValido("Di qué comunicación es (por ejemplo, la cláusula del contrato): RIVA art. 24"
                                   " quater pide que sea expresa y fehaciente.")
            dia = _fecha(comunicado_el, "de la comunicación del destinatario")
            if dia > momento.date():
                raise DatoNoValido("La fecha de la comunicación no puede ser futura.")
            c = conn.execute("SELECT fiscal_nombre, fiscal_nif FROM cliente WHERE id = ?",
                             (o["cliente_id"],)).fetchone()
            if not facturacion._limpio(c["fiscal_nif"]):
                raise DatoNoValido("Falta el NIF del cliente (su ficha, datos fiscales): con inversión del sujeto"
                                   " pasivo la factura lleva el NIF del destinatario (RD 1619/2012, art. 6.1.d 2.º).")
            v = _vigentes(conn, obra_id)
            if any(x["inversion_sp"] == 0 for x in v):
                avisos.append("Esta obra ya tiene certificaciones emitidas con IVA. No cambian: si debían ir con"
                              " inversión del sujeto pasivo, qué hacer (rectificarlas) lo dice tu asesor fiscal.")
            comunicado = dia.isoformat()
        else:
            if not nota:
                raise DatoNoValido("Escribe por qué la obra no va con inversión del sujeto pasivo (al menos 5 letras):"
                                   " por ejemplo, «reforma de un local para su uso, no es construcción ni"
                                   " rehabilitación».")
            relacion = objeto = forma = comunicado = None
            if any(x["inversion_sp"] for x in _vigentes(conn, obra_id)):
                avisos.append("Esta obra ya tiene certificaciones emitidas con inversión del sujeto pasivo. No"
                              " cambian: si debían llevar IVA, qué hacer lo dice tu asesor fiscal.")
        iid = conn.execute(
            "INSERT INTO obra_isp (obra_id, aplica, relacion, objeto, comunicado_el, forma, nota, persona_id, creado)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (obra_id, int(aplica), relacion, objeto, comunicado, forma, nota, persona_id,
             momento.isoformat(timespec="seconds"))).lastrowid
        return {"id": iid, "avisos": avisos}


def _min(texto: str) -> str:
    """La primera letra en minúscula (no toda la frase: «Ley», «RIVA»)."""
    return texto[:1].lower() + texto[1:]


def _requisitos_isp(conn: sqlite3.Connection, o: sqlite3.Row, isp: sqlite3.Row, desde: date) -> list[dict]:
    """Lo que se sabe del art. 84.Uno.2.º f) y del RIVA art. 24 quater en esta certificación."""
    req = [
        {"letra": "isp", "estado": "cumple", "texto": f"Destinatario: {_min(RELACIONES[isp['relacion']])}"
         f" (art. 84.Uno.2.º f, párrafo {'primero' if isp['relacion'] == 'promotor' else 'segundo'})."},
        {"letra": "isp", "estado": "cumple", "texto": f"Obra: {_min(OBJETOS[isp['objeto']])} (art. 84.Uno.2.º f)."
         " Que lo sea lo confirma la empresa con el destinatario."},
        {"letra": "isp", "estado": "cumple", "texto": f"Comunicado por el destinatario el {_dia(isp['comunicado_el'])}:"
         f" {_min(FORMAS_ISP[isp['forma']])}{' (' + isp['nota'] + ')' if isp['nota'] else ''}."},
    ]
    if isp["comunicado_el"] > desde.isoformat():
        req.append({"letra": "isp", "estado": "falta", "texto": f"La comunicación ({_dia(isp['comunicado_el'])}) es"
                    f" posterior al inicio del periodo ({_dia(desde.isoformat())}): el RIVA (art. 24 quater.6) la pide"
                    " «con carácter previo o simultáneo». Lo confirma tu asesor fiscal."})
    req.append({"letra": "isp", "estado": "cumple", "texto": "La factura va sin cuota, con el NIF del destinatario"
                " (RD 1619/2012, art. 6.1.d 2.º) y la mención «inversión del sujeto pasivo» (6.1.m)."})
    return req


# --- Calcular una certificación ------------------------------------------------------------------------------------

def calcular(conn: sqlite3.Connection, obra_id: int, hasta: str | date | None = None,
             origen: dict | None = None, hoy: date | None = None) -> dict:
    """La certificación que saldría con lo ejecutado a origen de cada partida (`origen`: {id de la línea del
    presupuesto: milésimas}; lo que no venga se queda como en la anterior). No guarda nada."""
    hoy = hoy or date.today()
    o = po._obra(conn, obra_id)
    a = po.aceptado(conn, obra_id)
    if not a:
        raise DatoNoValido("La obra no tiene un presupuesto aceptado y firmado: se certifica sobre él.")
    partidas = _partidas(conn, a["id"])
    ids = {p["linea_id"] for p in partidas}
    origen = dict(origen or {})
    try:
        origen = {int(k): v for k, v in origen.items()}
    except (TypeError, ValueError):
        raise DatoNoValido("Lo ejecutado va por partida del presupuesto aceptado.") from None
    if set(origen) - ids:
        raise DatoNoValido("Solo se certifican partidas de los capítulos aceptados del presupuesto.")
    ant = _anteriores(conn, obra_id)
    lineas, errores = [], []
    for p in partidas:
        prev = ant.get(p["linea_id"])
        antes_mil = prev["origen_mil"] if prev else 0
        antes_cent = prev["origen_cent"] if prev else 0
        valor = origen.get(p["linea_id"], antes_mil)
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
            raise DatoNoValido(f"{p['numero']} {p['descripcion']}: lo ejecutado no es una cantidad válida.")
        if valor > p["presupuestado_mil"]:
            errores.append(f"{p['numero']} {p['descripcion']}: a origen {po.num(valor)} {p['unidad']} pasa de lo"
                           f" presupuestado ({po.num(p['presupuestado_mil'])}). Un exceso pide un presupuesto nuevo.")
        if valor < antes_mil:
            errores.append(f"{p['numero']} {p['descripcion']}: a origen {po.num(valor)} es menos de lo ya certificado"
                           f" ({po.num(antes_mil)}). Para corregirlo, anula la última certificación.")
        # A origen, en importe: la cantidad a origen por el precio, al céntimo (con todo hecho, lo presupuestado).
        en_cent = po.importe(valor, p["precio_cent"])
        lineas.append({**p, "origen_mil": valor, "anterior_mil": antes_mil, "esta_mil": valor - antes_mil,
                       "origen_cent": en_cent, "anterior_cent": antes_cent, "importe_cent": en_cent - antes_cent,
                       "pct": (valor * 100 // p["presupuestado_mil"]) if p["presupuestado_mil"] else 0})
    origen_cent = sum(ln["origen_cent"] for ln in lineas)
    anterior_cent = sum(ln["anterior_cent"] for ln in lineas)
    base = origen_cent - anterior_cent
    v = _vigentes(conn, obra_id)
    if v:
        desde = date.fromisoformat(v[-1]["periodo_hasta"]) + timedelta(days=1)
    else:
        desde = date.fromisoformat(o["inicio"]) if o["inicio"] else date.fromisoformat(a["decidido_en"][:10])
    # Una obra terminada se factura hasta que terminó: el documento dice cuándo se hicieron las obras (RD 1619/2012,
    # art. 6.1.i). Si la anterior ya pasó de ese día (el fin se apuntó después), ese tope no puede aplicarse.
    fin = date.fromisoformat(o["fin_real"]) if o["fin_real"] and o["fin_real"] >= desde.isoformat() else None
    hasta = _fecha(hasta or min(hoy, fin or hoy), "hasta la que se certifica")
    if fin and hasta > fin:
        errores.append(f"La obra terminó el {_dia(fin.isoformat())}: se certifica hasta ese día. Si siguió después,"
                       " cambia antes el fin real en la obra.")
    if hasta < desde:
        errores.append(f"El periodo empieza el {_dia(desde.isoformat())}"
                       + (f" (la certificación anterior llega al {_dia(v[-1]['periodo_hasta'])})" if v else "")
                       + ": la fecha hasta la que se certifica no puede ser anterior.")
    if hasta > hoy:
        errores.append("No se certifica lo que todavía no se ha hecho: la fecha no puede ser futura.")
    if base <= 0:
        errores.append("No hay nada nuevo que certificar: escribe lo ejecutado a origen de alguna partida.")
    # c) sobre lo ejecutado a origen (ver la cabecera del módulo).
    para_iva = [{"importe_cent": ln["origen_cent"], "cantidad_calculada_mil": ln["origen_mil"],
                 "material_cent": ln["material_cent"]} for ln in lineas if ln["origen_mil"]]
    isp = isp_vigente(conn, obra_id)
    if isp and isp["aplica"]:
        # Art. 84.Uno.2.º f): con inversión no se mira el 91.Uno.2.10.º; la cuota la declara el destinatario.
        material = sum(po.importe(x["cantidad_calculada_mil"], x["material_cent"]) for x in para_iva
                       if x["material_cent"] is not None)
        iva = {"propuesto_bp": INVERSION, "inversion_sp": True, "requisitos": _requisitos_isp(conn, o, isp, desde),
               "material_cent": material, "material_bp": None}
    else:
        iva = {**po.iva_propuesto(o, para_iva, hoy), "inversion_sp": False}
        for r in iva["requisitos"]:
            if r["letra"] == "c":
                r["texto"] += " Medido sobre lo ejecutado a origen."
            if r["letra"] == "a" and isp is not None and not isp["aplica"]:
                r["texto"] += f" Apuntado que no va con inversión del sujeto pasivo: {isp['nota']}"
    puede, motivo = puede_certificar(conn, obra_id)
    return {"obra_id": obra_id, "presupuesto_id": a["id"], "presupuesto_numero": a["numero"],
            "tipo_presupuesto_bp": a["tipo_iva_bp"], "numero": (conn.execute(
                "SELECT MAX(numero) FROM obra_certificacion WHERE obra_id = ?", (obra_id,)).fetchone()[0] or 0) + 1,
            "periodo_desde": desde.isoformat(), "periodo_hasta": hasta.isoformat(), "lineas": lineas,
            "origen_cent": origen_cent, "anterior_cent": anterior_cent, "base_cent": base,
            "presupuestado_cent": sum(ln["presupuestado_cent"] for ln in lineas), "iva": iva,
            "cuotas": ({str(INVERSION): 0} if iva["inversion_sp"] else {str(bp): po.cuota(base, bp)
                                                                         for bp in po.TIPOS_IVA}) if base > 0 else {},
            "errores": errores if puede else [motivo, *errores], "puede": puede and not errores}


# --- Emitir --------------------------------------------------------------------------------------------------------

def _destinatario(conn: sqlite3.Connection, cliente_id: int) -> dict:
    c = conn.execute("SELECT nombre, apellidos, fiscal_nombre, fiscal_nif, fiscal_direccion FROM cliente WHERE id = ?",
                     (cliente_id,)).fetchone()
    nombre = facturacion._limpio(c["fiscal_nombre"]) or " ".join(x for x in (c["nombre"], c["apellidos"]) if x)
    nif = facturacion._limpio(c["fiscal_nif"]).upper()
    domicilio = facturacion._limpio(c["fiscal_direccion"])
    if not nif or not domicilio:
        raise DatoNoValido("Faltan el NIF o el domicilio del cliente (su ficha, datos fiscales): la factura de la"
                           " certificación es completa y los lleva (RD 1619/2012, arts. 4.1 y 6.1.c, d y e).")
    return {"destinatario_nombre": nombre, "destinatario_nif": nif, "destinatario_direccion": domicilio}


def componer(f: dict, c: dict, lineas: list[dict], iva: dict, obra: dict, emitida_por: str) -> str:
    """El texto exacto de la factura de la certificación. Cambiar una coma cambia la huella."""
    isp = bool(c.get("inversion_sp"))
    texto = [
        f"{f['emisor_nombre']} · NIF {f['emisor_nif']} · {f['emisor_direccion']}",
        f"FACTURA {f['codigo']} · Fecha de expedición: {_dia(f['fecha'])}",
        AVISO_BORRADOR,
        "",
        f"Cliente: {f['destinatario_nombre']} · NIF {f['destinatario_nif']} · {f['destinatario_direccion']}",
        f"Obra {obra['numero']}: {obra['nombre']} · {obra['lugar']}",
        f"Certificación n.º {c['numero']} del presupuesto {c['presupuesto_numero']}, a origen.",
        f"Periodo de las obras que se facturan: del {_dia(c['periodo_desde'])} al {_dia(c['periodo_hasta'])}.",
        "",
        "Partidas ejecutadas (precio por unidad sin IVA). Cantidades a origen, anteriores y de esta certificación:",
    ]
    for ln in lineas:
        if not ln["origen_mil"]:
            continue
        codigo = f"{ln['codigo']} · " if ln["codigo"] else ""
        texto += [
            f"{ln['numero']} {codigo}{ln['descripcion']}",
            f"      Precio: {po._eur(ln['precio_cent'])}/{ln['unidad']} · a origen {po.num(ln['origen_mil'])}"
            f" · anterior {po.num(ln['anterior_mil'])} · esta {po.num(ln['esta_mil'])} {ln['unidad']}"
            f" = {po._eur(ln['importe_cent'])}",
        ]
    texto += [
        "",
        f"Total ejecutado a origen: {po._eur(c['origen_cent'])}",
        f"Menos lo certificado antes: {po._eur(c['anterior_cent'])}",
        f"Base imponible de esta certificación (sin IVA): {po._eur(c['base_cent'])}",
        *([f"Sin cuota de IVA: {MENCION_ISP}. El impuesto lo declara el destinatario (Ley 37/1992, art. 84.Uno.2.º f;"
           " RD 1619/2012, art. 6.1.m)."] if isp else [f"IVA del {po.TIPOS_IVA[c['tipo_iva_bp']]}:"
                                                          f" {po._eur(c['cuota_cent'])}"]),
        f"Total de la factura: {po._eur(c['total_cent'])}",
    ]
    if c["iva_motivo"]:
        texto.append(f"Tipo de IVA elegido por la empresa: {c['iva_motivo']}")
    if c["tipo_iva_bp"] == po.REDUCIDO:
        texto.append("IVA del 10 % por obra de renovación y reparación de vivienda (Ley 37/1992, art. 91.Uno.2.10.º):"
                     " el pago tiene que hacerse con tarjeta, transferencia, cheque nominativo o ingreso en cuenta.")
    texto += ["", f"Emitida por {emitida_por}, en nombre de {f['emisor_nombre']}."]
    return "\n".join(texto)


def emitir(conn: sqlite3.Connection, obra_id: int, persona_id: int, tipo_iva_bp: int, hasta: str | None = None,
           origen: dict | None = None, motivo_iva: str | None = None, serie: str | None = None,
           momento: datetime | None = None) -> int:
    """Emite la certificación y su factura en la misma operación: o las dos cosas o ninguna. Devuelve su id."""
    momento = momento or datetime.now()
    with transaccion(conn):
        ok, motivo = puede_certificar(conn, obra_id)
        if not ok:
            raise DatoNoValido(motivo)
        isp = _isp_aplica(conn, obra_id)
        if isp and tipo_iva_bp != INVERSION:
            raise DatoNoValido("Esta obra va con inversión del sujeto pasivo (apuntado en la obra): la factura va sin"
                               f" cuota ({NORMA_ISP}). Si no va, apúntalo antes en la obra.")
        if not isp and tipo_iva_bp not in po.TIPOS_IVA:
            raise DatoNoValido(f"El IVA de la factura es del 10 % o del 21 % ({NORMA_IVA}). Sin cuota solo va con"
                               " inversión del sujeto pasivo apuntada en la obra (Ley 37/1992, art. 84.Uno.2.º f).")
        quien = _persona(conn, persona_id)
        c = calcular(conn, obra_id, hasta, origen, momento.date())
        if c["errores"]:
            raise DatoNoValido(c["errores"][0])
        propuesto = c["iva"]["propuesto_bp"]
        motivo = po._texto(motivo_iva, "el motivo del tipo de IVA", 300, minimo=5)
        if isp:
            motivo = None  # la inversión no se elige con un motivo: va o no va (lo apuntado en la obra)
        elif tipo_iva_bp != propuesto and not motivo:
            raise DatoNoValido(f"La propuesta es el {po.TIPOS_IVA[propuesto]}: si eliges el"
                               f" {po.TIPOS_IVA[tipo_iva_bp]}, escribe por qué (queda en la factura).")
        if tipo_iva_bp == propuesto:
            motivo = None
        o = po._obra(conn, obra_id)
        emisor = facturacion._emisor(conn)
        dest = _destinatario(conn, o["cliente_id"])
        fecha = momento.date().isoformat()
        codigo_serie = facturacion._serie(conn, serie, "completa")  # art. 4.1: completa, nunca ticket
        anio, numero, codigo = facturacion._numerar(conn, codigo_serie, fecha)
        base = c["base_cent"]
        iva = po.cuota(base, tipo_iva_bp)
        cab = {"serie": codigo_serie, "anio": anio, "numero": numero, "codigo": codigo, "tipo": "completa",
               "fecha": fecha, "ticket_id": None, "rectifica_id": None, "motivo": None,
               "emisor_nombre": emisor["nombre"], "emisor_nif": emisor["nif"], "emisor_direccion": emisor["direccion"],
               "cliente_id": o["cliente_id"], **dest, "emitida_por": persona_id, "inversion_sp": int(isp)}
        # En `linea_factura` cada partida va con su importe sin IVA (cantidad 1): el precio unitario y las
        # cantidades del art. 6.1.f van en la certificación y en su documento.
        en_lineas = [(f"{ln['numero']} {ln['descripcion']} · {po.num(ln['esta_mil'])} {ln['unidad']} ×"
                      f" {po._eur(ln['precio_cent'])}", 1, ln["importe_cent"], ln["importe_cent"], 0)
                     for ln in c["lineas"] if ln["importe_cent"]]
        factura_id = _insertar(conn, cab, en_lineas, base, iva, tipo_iva_bp, momento)
        f = dict(conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone())
        cert = {"numero": c["numero"], "presupuesto_numero": c["presupuesto_numero"],
                "periodo_desde": c["periodo_desde"], "periodo_hasta": c["periodo_hasta"],
                "origen_cent": c["origen_cent"], "anterior_cent": c["anterior_cent"], "base_cent": base,
                "tipo_iva_bp": tipo_iva_bp, "cuota_cent": iva, "total_cent": base + iva, "iva_motivo": motivo,
                "inversion_sp": isp}
        obra = {"numero": o["numero"], "nombre": o["nombre"], "lugar": po._lugar(o)}
        doc = componer(f, cert, c["lineas"], c["iva"], obra, quien)
        cid = conn.execute(
            "INSERT INTO obra_certificacion (obra_id, presupuesto_id, numero, factura_id, periodo_desde, periodo_hasta,"
            " origen_cent, anterior_cent, base_cent, tipo_iva_bp, cuota_cent, total_cent, iva_propuesto_bp,"
            " iva_motivo, requisitos, material_cent, documento, documento_sha256, persona_id, creado, inversion_sp)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (obra_id, c["presupuesto_id"], c["numero"], factura_id, c["periodo_desde"], c["periodo_hasta"],
             c["origen_cent"], c["anterior_cent"], base, tipo_iva_bp, iva, base + iva, propuesto, motivo,
             json.dumps(c["iva"]["requisitos"], ensure_ascii=False), c["iva"]["material_cent"], doc,
             huella(doc.encode("utf-8")), persona_id, momento.isoformat(timespec="seconds"), int(isp))).lastrowid
        conn.executemany(
            "INSERT INTO obra_certificacion_linea (certificacion_id, linea_id, numero, codigo, descripcion, unidad,"
            " precio_cent, material_cent, presupuestado_mil, origen_mil, anterior_mil, origen_cent, anterior_cent,"
            " importe_cent) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(cid, ln["linea_id"], ln["numero"], ln["codigo"], ln["descripcion"], ln["unidad"], ln["precio_cent"],
              ln["material_cent"], ln["presupuestado_mil"], ln["origen_mil"], ln["anterior_mil"], ln["origen_cent"],
              ln["anterior_cent"], ln["importe_cent"]) for ln in c["lineas"]])
        return cid


def _insertar(conn: sqlite3.Connection, cab: dict, en_lineas: list[tuple], base: int, cuota: int, tipo_bp: int,
              momento: datetime) -> int:
    """Como `facturacion._insertar`, pero con base sin IVA y el tipo de la factura, no el del centro."""
    cab = {**cab, "tipo_iva_bp": tipo_bp, "base_cent": base, "cuota_cent": cuota, "exento_cent": 0,
           "total_cent": base + cuota, "emitida_en": momento.isoformat(timespec="seconds")}
    factura_id = conn.execute(f"INSERT INTO factura ({', '.join(cab)}) VALUES ({', '.join('?' * len(cab))})",  # noqa: S608
                              tuple(cab.values())).lastrowid
    conn.executemany(
        "INSERT INTO linea_factura (factura_id, descripcion, cantidad, precio_unit_cent, total_cent, exento_iva)"
        " VALUES (?, ?, ?, ?, ?, ?)", [(factura_id, *ln) for ln in en_lineas])
    verifactu.registrar(conn, factura_id, "alta")
    return factura_id


# --- Anular la última (rectificativa) ------------------------------------------------------------------------------

def de_factura_id(conn: sqlite3.Connection, factura_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM obra_certificacion WHERE factura_id = ?", (factura_id,)).fetchone()


def rectificar(conn: sqlite3.Connection, certificacion_id: int, motivo: str, persona_id: int,
               fecha: str | None = None, serie: str | None = None, momento: datetime | None = None) -> int:
    """Anula la última certificación vigente de la obra con una rectificativa total de su factura (las mismas líneas
    y cuota en negativo, mismo tipo). Sus cantidades vuelven a estar por certificar. Devuelve el id de la
    rectificativa."""
    if momento and fecha and _fecha(fecha, "de la rectificativa") > momento.date():
        # La numeración va por fecha: una rectificativa de mañana dejaría la serie parada hasta entonces.
        raise DatoNoValido("La fecha de la rectificativa no puede ser futura.")
    momento = momento or datetime.now()
    motivo = facturacion._limpio(motivo)
    if len(motivo) < 5:
        raise DatoNoValido("La rectificativa lleva el motivo.")
    with transaccion(conn):
        c = _certificacion(conn, certificacion_id)
        v = _vigentes(conn, c["obra_id"])
        if not any(x["id"] == c["id"] for x in v):
            raise DatoNoValido(f"La certificación n.º {c['numero']} ya está anulada.")
        if v[-1]["id"] != c["id"]:
            raise DatoNoValido(f"Solo se anula la última certificación de la obra (la n.º {v[-1]['numero']}): las"
                               " siguientes cuentan con lo que esta certificó.")
        if cobrado(conn, c["factura_id"]):
            raise DatoNoValido("La factura tiene cobros apuntados: qué hacer lo dice tu asesor fiscal (por ejemplo,"
                               " si se cobró en efectivo al 10 %, pregunta 19.a). El programa no la anula solo.")
        _persona(conn, persona_id)
        original = conn.execute("SELECT * FROM factura WHERE id = ?", (c["factura_id"],)).fetchone()
        fecha = _fecha(fecha or momento.date().isoformat(), "de la rectificativa").isoformat()
        if fecha < original["fecha"]:
            raise DatoNoValido("La rectificativa no puede tener fecha anterior a la factura que rectifica.")
        emisor = facturacion._emisor(conn)
        codigo_serie = facturacion._serie(conn, serie, "rectificativa")
        anio, numero, codigo = facturacion._numerar(conn, codigo_serie, fecha)
        en_lineas = [(x["descripcion"], -x["cantidad"], x["precio_unit_cent"], -x["total_cent"], x["exento_iva"])
                     for x in conn.execute("SELECT * FROM linea_factura WHERE factura_id = ? ORDER BY id",
                                           (original["id"],))]
        return _insertar(conn, {
            "serie": codigo_serie, "anio": anio, "numero": numero, "codigo": codigo, "tipo": "rectificativa",
            "fecha": fecha, "ticket_id": None, "rectifica_id": original["id"],
            "motivo": f"Rectifica la factura {original['codigo']} del {_dia(original['fecha'])} (certificación n.º"
                      f" {c['numero']} de la obra): {motivo}",
            "emisor_nombre": emisor["nombre"], "emisor_nif": emisor["nif"], "emisor_direccion": emisor["direccion"],
            "cliente_id": original["cliente_id"], "destinatario_nombre": original["destinatario_nombre"],
            "destinatario_nif": original["destinatario_nif"],
            "destinatario_direccion": original["destinatario_direccion"], "emitida_por": persona_id,
            "inversion_sp": original["inversion_sp"],  # la rectificativa lleva también la mención (6.1.m)
        }, en_lineas, -original["base_cent"], -original["cuota_cent"], original["tipo_iva_bp"], momento)


# --- Cobros (RE11) -------------------------------------------------------------------------------------------------

def cobros(conn: sqlite3.Connection, factura_id: int) -> list[dict]:
    """Los cobros de la factura, también los anulados (con quién, cuándo y por qué; no cuentan en lo cobrado)."""
    salida = []
    for f in conn.execute(
        "SELECT c.id, c.forma, c.importe_cent, c.fuera_de_condicion, c.momento, c.nota, p.nombre AS persona,"
        " a.momento AS anulado_en, a.motivo AS anulado_motivo, q.nombre AS anulado_por"
        " FROM obra_cobro c JOIN persona p ON p.id = c.persona_id LEFT JOIN obra_cobro_anulado a ON a.cobro_id = c.id"
        " LEFT JOIN persona q ON q.id = a.persona_id WHERE c.factura_id = ? ORDER BY c.id", (factura_id,)):
        d = dict(f)
        d["anulado"] = d["anulado_en"] is not None
        salida.append(d)
    return salida


def cobrado(conn: sqlite3.Connection, factura_id: int) -> int:
    """Lo cobrado de la factura, sin los cobros anulados."""
    return conn.execute("SELECT IFNULL(SUM(importe_cent), 0) FROM obra_cobro WHERE factura_id = ?"
                        " AND id NOT IN (SELECT cobro_id FROM obra_cobro_anulado)", (factura_id,)).fetchone()[0]


def anular_cobro(conn: sqlite3.Connection, cobro_id: int, persona_id: int, motivo: str,
                 momento: datetime | None = None) -> int:
    """Repaso (15/12): anula un cobro apuntado por error, como un ticket de la caja (`caja.anular`). No se borra:
    queda con quién, cuándo y el motivo, y deja de contar en la factura y en la caja de su día. No con la caja de ese
    día cerrada (el cierre ya lo contó). Devuelve el id de la certificación."""
    momento = momento or datetime.now()
    motivo = facturacion._limpio(motivo)
    if len(motivo) < 5:
        raise DatoNoValido("Escribe por qué se anula el cobro (al menos 5 letras).")
    if len(motivo) > 300:
        raise DatoNoValido("El motivo tiene como mucho 300 caracteres.")
    with transaccion(conn):
        c = conn.execute("SELECT * FROM obra_cobro WHERE id = ?", (cobro_id,)).fetchone()
        if not c:
            raise NoEncontrado(f"No existe el cobro {cobro_id}.")
        if conn.execute("SELECT 1 FROM obra_cobro_anulado WHERE cobro_id = ?", (cobro_id,)).fetchone():
            raise DatoNoValido("Ese cobro ya está anulado.")
        dia = c["momento"][:10]
        if caja.caja_cerrada(conn, dia):
            raise CajaCerrada(f"La caja del {_dia(dia)} ya está cerrada: ese cobro no se puede anular.")
        _persona(conn, persona_id)
        conn.execute("INSERT INTO obra_cobro_anulado (cobro_id, persona_id, momento, motivo) VALUES (?, ?, ?, ?)",
                     (cobro_id, persona_id, momento.isoformat(timespec="seconds"), motivo))
        return conn.execute("SELECT id FROM obra_certificacion WHERE factura_id = ?", (c["factura_id"],)).fetchone()[0]


def pendiente(conn: sqlite3.Connection, factura_id: int) -> int:
    f = conn.execute("SELECT f.total_cent, EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id) AS rect"
                     " FROM obra_certificacion c JOIN factura f ON f.id = c.factura_id WHERE c.factura_id = ?",
                     (factura_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Esa factura no es de una certificación de obra.")
    return 0 if f["rect"] else f["total_cent"] - cobrado(conn, factura_id)


def operacion(conn: sqlite3.Connection, c: sqlite3.Row) -> int:
    """Lo que vale la obra para el límite del efectivo (Ley 7/2012, art. 7.Uno.2: los pagos fraccionados se suman): lo
    aceptado con el IVA de esta factura o, si ya es más, la suma de las facturas vigentes."""
    a = po.aceptado(conn, c["obra_id"])
    base = a["aceptado_base_cent"] if a else 0
    return max(base + po.cuota(base, c["tipo_iva_bp"]), sum(x["total_cent"] for x in _vigentes(conn, c["obra_id"])))


def aviso_cobro(tipo_iva_bp: int, forma: str) -> str | None:
    """El aviso del art. 91.Uno.2.10.º a) si la factura va al 10 % y la forma no es de las que nombra."""
    if tipo_iva_bp != po.REDUCIDO or forma in FORMAS_DEL_10:
        return None
    return AVISO_EFECTIVO.format(forma=FORMAS[forma], bizum=" (el artículo no nombra Bizum: lo confirma tu asesor)"
                                 if forma == "bizum" else "")


def cobrar(conn: sqlite3.Connection, certificacion_id: int, persona_id: int, pagos: list[caja.Pago],
           aviso_aceptado: bool = False, nota: str | None = None, momento: datetime | None = None) -> list[int]:
    """Apunta el cobro de la factura de una certificación, en una o varias formas. Nunca más de lo que falta; con la
    caja del día cerrada, no. Al 10 %, el efectivo o Bizum solo con el aviso aceptado (queda marcado)."""
    momento = momento or datetime.now()
    dia = momento.date().isoformat()
    nota = po._texto(nota, "la nota", 200)
    if not pagos:
        raise DatoNoValido("Di cuánto se cobra y cómo.")
    for p in pagos:
        if p.forma not in FORMAS:
            raise DatoNoValido(f"Forma de pago desconocida: «{p.forma}».")
        if isinstance(p.importe_cent, bool) or not isinstance(p.importe_cent, int) or p.importe_cent <= 0:
            raise DatoNoValido("Cada pago es un importe mayor que cero.")
    with transaccion(conn):
        c = _certificacion(conn, certificacion_id)
        f = conn.execute("SELECT * FROM factura WHERE id = ?", (c["factura_id"],)).fetchone()
        if conn.execute("SELECT 1 FROM factura WHERE rectifica_id = ?", (f["id"],)).fetchone():
            raise DatoNoValido(f"La factura {f['codigo']} está rectificada: no se cobra.")
        if caja.caja_cerrada(conn, dia):
            raise CajaCerrada(f"La caja del {_dia(dia)} ya está cerrada: no admite más cobros.")
        _persona(conn, persona_id)
        falta = pendiente(conn, f["id"])
        if falta <= 0:
            raise DatoNoValido(f"La factura {f['codigo']} ya está cobrada.")
        if sum(p.importe_cent for p in pagos) > falta:
            raise DatoNoValido(f"De la factura {f['codigo']} faltan {po._eur(falta)}: no se cobra más.")
        limite_efectivo.comprobar(pagos, operacion(conn, c), "La obra entera")
        fuera = [p for p in pagos if aviso_cobro(f["tipo_iva_bp"], p.forma)]
        if fuera and not aviso_aceptado:
            raise DatoNoValido(aviso_cobro(f["tipo_iva_bp"], fuera[0].forma))
        return [conn.execute(
            "INSERT INTO obra_cobro (factura_id, forma, importe_cent, fuera_de_condicion, persona_id, momento, nota)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (f["id"], p.forma, p.importe_cent, int(p in fuera), persona_id, momento.isoformat(timespec="seconds"),
             nota)).lastrowid for p in pagos]


# --- Vistas --------------------------------------------------------------------------------------------------------

def _resumen(conn: sqlite3.Connection, c: sqlite3.Row) -> dict:
    f = conn.execute("SELECT codigo, fecha, (SELECT r.codigo FROM factura r WHERE r.rectifica_id = factura.id)"
                     " AS rectificada_por FROM factura WHERE id = ?", (c["factura_id"],)).fetchone()
    cs = cobros(conn, c["factura_id"])
    hecho = sum(x["importe_cent"] for x in cs if not x["anulado"])
    return {"id": c["id"], "numero": c["numero"], "factura_id": c["factura_id"], "factura": f["codigo"],
            "fecha": f["fecha"], "periodo_desde": c["periodo_desde"], "periodo_hasta": c["periodo_hasta"],
            "base_cent": c["base_cent"], "tipo_iva_bp": c["tipo_iva_bp"], "cuota_cent": c["cuota_cent"],
            "total_cent": c["total_cent"], "origen_cent": c["origen_cent"], "anulada": bool(f["rectificada_por"]),
            "rectificada_por": f["rectificada_por"], "cobros": cs, "cobrado_cent": hecho,
            "pendiente_cent": 0 if f["rectificada_por"] else c["total_cent"] - hecho,
            "fuera_de_condicion": any(x["fuera_de_condicion"] and not x["anulado"] for x in cs),
            "inversion_sp": bool(c["inversion_sp"]), "iva_texto": NOMBRES_IVA[c["tipo_iva_bp"]]}


def ver(conn: sqlite3.Connection, obra_id: int, hoy: date | None = None) -> dict:
    """Para el dueño y la oficina: las certificaciones de la obra y la siguiente, calculada con lo de la anterior."""
    hoy = hoy or date.today()
    o = po._obra(conn, obra_id)
    todas = [_resumen(conn, c) for c in conn.execute(
        "SELECT * FROM obra_certificacion WHERE obra_id = ? ORDER BY numero DESC", (obra_id,))]
    puede, motivo = puede_certificar(conn, obra_id)
    siguiente = calcular(conn, obra_id, None, None, hoy) if po.aceptado(conn, obra_id) else None
    vig = [c for c in todas if not c["anulada"]]
    isp = _isp_aplica(conn, obra_id)
    return {"obra": {"id": o["id"], "numero": o["numero"], "nombre": o["nombre"], "estado": o["estado"],
                     "estado_texto": obras.ESTADOS[o["estado"]], "tipo": o["tipo"]},
            "isp": {"puede": o["tipo"] in TIPOS_ISP, "aplica": isp, "historia": isp_historia(conn, obra_id),
                    "relaciones": RELACIONES, "objetos": OBJETOS, "formas": FORMAS_ISP, "norma": NORMA_ISP},
            "certificaciones": todas, "siguiente": siguiente, "puede": puede, "motivo": motivo,
            "certificado_cent": sum(c["base_cent"] for c in vig),
            "pendiente_cent": sum(c["pendiente_cent"] for c in vig),
            "ultima_id": vig[0]["id"] if vig else None, "formas": FORMAS, "formas_del_10": list(FORMAS_DEL_10),
            # Los tipos que se pueden elegir en la siguiente factura: sin cuota solo con la inversión apuntada.
            "tipos_iva": ({str(INVERSION): NOMBRES_IVA[INVERSION]} if isp
                          else {str(k): v for k, v in po.TIPOS_IVA.items()}),
            "nombres_iva": {str(k): v for k, v in NOMBRES_IVA.items()}}


def verificar(conn: sqlite3.Connection, certificacion_id: int) -> bool:
    """Las cuentas cuadran (a origen menos anterior, línea a línea y en total; base, cuota y total con la factura) y
    el documento no ha cambiado desde que se emitió."""
    c = _certificacion(conn, certificacion_id)
    ls = conn.execute("SELECT * FROM obra_certificacion_linea WHERE certificacion_id = ?", (c["id"],)).fetchall()
    for ln in ls:
        if ln["origen_cent"] != po.importe(ln["origen_mil"], ln["precio_cent"]) \
                or ln["importe_cent"] != ln["origen_cent"] - ln["anterior_cent"]:
            return False
    if c["origen_cent"] != sum(x["origen_cent"] for x in ls) or c["base_cent"] != sum(x["importe_cent"] for x in ls):
        return False
    if c["cuota_cent"] != po.cuota(c["base_cent"], c["tipo_iva_bp"]):
        return False
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (c["factura_id"],)).fetchone()
    if (f["base_cent"], f["cuota_cent"], f["tipo_iva_bp"], f["inversion_sp"]) \
            != (c["base_cent"], c["cuota_cent"], c["tipo_iva_bp"], c["inversion_sp"]):
        return False
    return huella(c["documento"].encode("utf-8")) == c["documento_sha256"]


def documento(conn: sqlite3.Connection, certificacion_id: int) -> dict:
    """La factura de la certificación para imprimir: lo guardado, el texto exacto, los cobros y la comprobación."""
    c = _certificacion(conn, certificacion_id)
    f = dict(conn.execute("SELECT * FROM factura WHERE id = ?", (c["factura_id"],)).fetchone())
    o = po._obra(conn, c["obra_id"])
    p = po._presupuesto(conn, c["presupuesto_id"])
    lineas = [dict(x) for x in conn.execute(
        "SELECT * FROM obra_certificacion_linea WHERE certificacion_id = ? ORDER BY numero", (c["id"],))]
    for ln in lineas:
        ln["esta_mil"] = ln["origen_mil"] - ln["anterior_mil"]
    return {**_resumen(conn, c), "obra_id": c["obra_id"], "obra_numero": o["numero"], "obra_nombre": o["nombre"],
            "obra_lugar": po._lugar(o), "presupuesto_numero": p["numero"], "anterior_cent": c["anterior_cent"],
            "iva_propuesto_bp": c["iva_propuesto_bp"], "iva_motivo": c["iva_motivo"],
            "requisitos": json.loads(c["requisitos"]), "material_cent": c["material_cent"],
            "emisor_nombre": f["emisor_nombre"], "emisor_nif": f["emisor_nif"],
            "emisor_direccion": f["emisor_direccion"], "destinatario_nombre": f["destinatario_nombre"],
            "destinatario_nif": f["destinatario_nif"], "destinatario_direccion": f["destinatario_direccion"],
            "emitida_por": _nombre(conn, c["persona_id"]), "lineas": [ln for ln in lineas if ln["origen_mil"]],
            "documento": c["documento"], "documento_sha256": c["documento_sha256"],
            "integra": verificar(conn, c["id"]), "norma_iva": NORMA_IVA, "norma_factura": NORMA_FACTURA,
            "es_ultima": bool((v := _vigentes(conn, c["obra_id"])) and v[-1]["id"] == c["id"]),
            # Ley 7/2012, art. 7.Uno: si la obra llega a 1.000 €, el efectivo ni se ofrece.
            "formas": {k: t for k, t in FORMAS.items()
                       if k != "efectivo" or not limite_efectivo.pasa(operacion(conn, c))},
            "nombres_formas": FORMAS, "formas_del_10": list(FORMAS_DEL_10), "mencion_isp": MENCION_ISP,
            "norma_isp": NORMA_ISP}


def _nombre(conn: sqlite3.Connection, persona_id: int) -> str:
    return conn.execute("SELECT nombre FROM persona WHERE id = ?", (persona_id,)).fetchone()[0]


def de_factura(conn: sqlite3.Connection, factura_id: int) -> dict | None:
    """Para `facturacion.factura_completa`: lo de la obra si la factura es de una certificación (o la rectifica)."""
    f = conn.execute("SELECT id, rectifica_id FROM factura WHERE id = ?", (factura_id,)).fetchone()
    if not f:
        return None
    c = de_factura_id(conn, f["rectifica_id"] or f["id"])
    if not c:
        return None
    o = po._obra(conn, c["obra_id"])
    return {"certificacion_id": c["id"], "certificacion": c["numero"], "obra_id": c["obra_id"],
            "obra": o["numero"], "obra_nombre": o["nombre"], "es_rectificativa": bool(f["rectifica_id"]),
            "periodo_desde": c["periodo_desde"], "periodo_hasta": c["periodo_hasta"],
            "documento": c["documento"] if not f["rectifica_id"] else None,
            "inversion_sp": bool(c["inversion_sp"]), "mencion_isp": MENCION_ISP if c["inversion_sp"] else None}


def sin_cobrar(conn: sqlite3.Connection) -> list[dict]:
    """Facturas de certificaciones vigentes con algo por cobrar, las más antiguas primero (para R5 y «Hoy»)."""
    salida = []
    for c in conn.execute(
        "SELECT c.* FROM obra_certificacion c JOIN factura f ON f.id = c.factura_id"
        " WHERE NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id) ORDER BY f.fecha, f.id"):
        r = _resumen(conn, c)
        if r["pendiente_cent"] > 0:
            o = po._obra(conn, c["obra_id"])
            salida.append({**r, "obra_id": c["obra_id"], "obra": o["numero"], "obra_nombre": o["nombre"]})
    return salida
