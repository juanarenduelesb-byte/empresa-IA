"""Taller (T11, TA12): la factura de la orden, desglosada como pide el RD 1457/1986, y la conformidad escrita para
montar piezas que no son nuevas.

**La norma** (texto consolidado del BOE, leído el 13/12/2026; copia literal en `servicios/oficios/taller/normativa.md`):
- **Art. 15.1**: «Todos los talleres están obligados a entregar al cliente factura escrita, firmada y sellada,
  debidamente desglosada y en la que se especifiquen cualquier tipo de cargos devengados, las operaciones realizadas,
  piezas o elementos utilizados y horas de trabajo empleadas, señalando para cada concepto su importe».
- **Art. 9.5**: «El taller que efectúe la reparación está obligado a presentar al cliente, y a entregarle al término de
  la misma, salvo manifestación expresa de éste, las piezas, elementos o conjuntos que hayan sido sustituidos.»
- **Art. 9.1**: las piezas tienen que ser «nuevas y adecuadas al modelo»; las reacondicionadas (9.1.a), las usadas
  reconstruidas por talleres especialistas (9.1.b) y las usadas o no específicas (9.1.c), solo «previa conformidad
  escrita del cliente»; en la b y la c, además, el taller «se responsabilice por escrito»; en la a, el taller da
  «información de la procedencia [...] y de la garantía»; en la c, solo por urgencia justificada, por ser de modelos
  que se han dejado de fabricar o por «cualquier otra razón aceptada por el usuario; siempre y cuando no afecte a
  elementos activos o conjuntos de los sistemas de frenado, suspensión y dirección del vehículo».
- **Art. 16.6**: lo que el cliente no acepta de las averías ocultas tiene que constar «en la factura, así como la
  necesidad de su reparación» (`ocultas_taller.para_factura`).

**Cómo lo hace el programa.**
- La factura es la de la caja: misma serie y numeración correlativa sin huecos (N13, `facturacion.py`), libro para la
  gestoría, rectificativa y VERI*FACTU (desactivado, como en centros). Sale de la orden, no de un ticket.
- **Cobro (T13):** `cobrar` apunta lo que se cobra de una factura vigente (en una o varias veces, nunca más de lo que
  falta; la base lo impide, migración 0044), y el dinero entra en la caja de ese día (`caja.resumen_dia`). Una caja
  cerrada no admite más cobros. Lo que falta por cobrar (`pendiente`, `sin_cobrar`) lo usan los avisos (TA4).
- Líneas: solo lo **aceptado** (el presupuesto firmado, la renuncia o la avería oculta con conformidad; 14.5 y 14.6),
  así que no se puede cobrar más de lo aceptado (16.7). Cada operación de mano de obra con sus **horas** (las del
  presupuesto; si no tenía, las del reloj del mecánico, T7; sin ninguna, no se factura); cada pieza con su cantidad y
  precio, y si no es nueva, qué es (9.1); lo hecho en garantía, a 0 € (16.4); y los **otros cargos** que decida quien
  factura (la estancia, solo la que propone el programa, 15.2). Cada concepto con su importe y el subtotal de cada
  grupo (15.1).
- **Firmada** por quien la emite con el dedo (15.1); el sello lo pone el taller en el papel (la impresión deja el
  hueco). **Piezas sustituidas** (9.5): entregadas al cliente o «no las quiere», con quién lo dijo; si hay piezas en la
  factura, una de las dos.
- Los textos del 16.6 y del 9.1 van en la factura y en el documento con su huella; nada de eso cambia ni se borra (la
  base, migración 0042).

**Siniestros (T12, TA3):** si la orden tiene siniestro (`siniestro_taller.py`), no se factura sin la valoración del
perito ni mientras el ajuste esté «sin decidir»; con «una al cliente», la factura es la de siempre y su documento dice
lo que paga la aseguradora; con «dos facturas», una completa a la aseguradora (el desglose con la franquicia y lo no
cubierto restados) y otra al cliente (franquicia, lo no cubierto y los otros cargos), con el desglose entero en su
documento (15.1). Entre las dos, lo aceptado (16.7).

Borrador sin revisión legal: si la simplificada vale para un taller y cómo va el IVA lo dice el asesor fiscal; el art.
12 del RD, al que remite el 15.1, no se ha leído.
"""

from __future__ import annotations

import base64
import json
import sqlite3
from datetime import datetime

from . import (
    caja,
    facturacion,
    garantia_taller,
    limite_efectivo,
    mecanico_taller,
    ocultas_taller,
    siniestro_taller,
)
from . import presupuesto_taller as pt
from .consentimientos import AVISO_BORRADOR, huella, leer_firma
from .db import transaccion
from .errores import CajaCerrada, DatoNoValido, NoEncontrado

NORMA = "RD 1457/1986, arts. 9.1, 9.5, 15.1 y 16.6"
ESTADOS_FACTURABLES = ("listo", "entregado")

# Art. 9.1: lo que no es una pieza nueva y adecuada al modelo.
PROCEDENCIAS = {
    "reacondicionada": ("Reacondicionada o reconstruida por su fabricante, un servicio autorizado por él o una "
                        "industria especializada autorizada", "9.1.a"),
    "reconstruida": ("Usada, reconstruida por un taller especialista autorizado, para sus propias reparaciones",
                     "9.1.b"),
    "usada": ("Usada", "9.1.c"),
    "no_especifica": ("No específica del modelo", "9.1.c"),
}
MOTIVOS = {  # art. 9.1.c, los tres casos
    "urgencia": "por razón de urgencia justificada",
    "descatalogada": "por ser de un modelo que se ha dejado de fabricar y no está en las existencias normales de los "
                     "almacenes de repuestos",
    "otra": "por otra razón aceptada por el cliente (no afecta a elementos activos o conjuntos de frenado, suspensión "
            "ni dirección)",
}
PIEZAS_SUSTITUIDAS = {
    "entregadas": "Las piezas sustituidas se han presentado y entregado al cliente (RD 1457/1986, art. 9.5).",
    "no_las_quiere": "Las piezas sustituidas se han presentado al cliente y no las quiere: lo dice {quien} "
                     "(manifestación expresa, RD 1457/1986, art. 9.5).",
    "no_hay": "No se ha sustituido ninguna pieza.",
}
GRUPOS = {"mano_obra": "Operaciones y horas de trabajo", "pieza": "Piezas y elementos utilizados",
          "cargo": "Otros cargos"}
PREFIJO = {"mano_obra": "Mano de obra", "pieza": "Pieza", "cargo": "Otro cargo"}  # en cada línea de la factura
MAX_CARGOS = 10


def _cuando(momento: datetime | None) -> datetime:
    return (momento or datetime.now()).replace(microsecond=0)


def _dia(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def _texto(valor, nombre: str, maximo: int, minimo: int = 1) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    valor = " ".join((valor or "").split())
    if not valor:
        return None
    if not minimo <= len(valor) <= maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va de {minimo} a {maximo} caracteres.")
    return valor


def _horas(decimas: int) -> str:
    return f"{decimas / 10:.1f}".replace(".", ",") + " h"


def _cliente(conn: sqlite3.Connection, cliente_id: int) -> sqlite3.Row:
    return conn.execute("SELECT nombre, apellidos, fiscal_nombre, fiscal_nif, fiscal_direccion FROM cliente"
                        " WHERE id = ?", (cliente_id,)).fetchone()


def _nombre(c: sqlite3.Row) -> str:
    return " ".join(x for x in (c["nombre"], c["apellidos"]) if x)


# --- Piezas que no son nuevas (art. 9.1) ------------------------------------------------------------------------------

def _pieza_de_orden(conn: sqlite3.Connection, trabajo_id: int) -> sqlite3.Row:
    t = conn.execute("SELECT * FROM orden_trabajo WHERE id = ?", (trabajo_id,)).fetchone()
    if not t:
        raise NoEncontrado(f"No existe el trabajo {trabajo_id}.")
    if t["tipo"] != "pieza":
        raise DatoNoValido("La procedencia se apunta en una pieza, no en la mano de obra.")
    if t["estado"] == "rechazado":
        raise DatoNoValido("Esa pieza está rechazada: no se monta.")
    return t


def componer_procedencia(taller: dict, o: dict, coche: dict, cliente: str, t: dict, procedencia: str,
                         motivo: str | None, afecta: bool, origen: str, garantia: str | None,
                         registro: str | None, firmante: str, cuando: str, quien: str) -> str:
    que, art = PROCEDENCIAS[procedencia]
    texto = [
        f"{taller['nombre']} · NIF {taller['nif']} · {taller['direccion']}",
        f"CONFORMIDAD ESCRITA PARA MONTAR UNA PIEZA QUE NO ES NUEVA · Orden {o['numero']}",
        AVISO_BORRADOR,
        "",
        f"Cliente: {cliente}",
        f"Vehículo: {coche['marca']} {coche['modelo']} · Matrícula {coche['matricula'] or 'sin matrícula'}",
        f"Pieza: {t['descripcion']} · {t['cantidad']} ud.",
        f"Qué es: {que} (RD 1457/1986, art. {art}).",
        f"Procedencia: {origen}.",
    ]
    if garantia:
        texto.append(f"Garantía de la pieza: {garantia}.")
    if registro:
        texto.append(f"Número de Registro Especial de Fabricantes de Partes, Piezas y Equipos: {registro} "
                     "(art. 9.1.a).")
    if procedencia == "reconstruida":
        texto.append("El taller se responsabiliza por escrito de que la pieza está en buen estado y ofrece suficiente "
                     "garantía (art. 9.1.b).")
    if procedencia == "usada":
        texto.append("El taller se responsabiliza por escrito de que la pieza usada se encuentra en buen estado "
                     "(art. 9.1.c).")
    if procedencia == "no_especifica":
        texto.append("El taller se responsabiliza por escrito de que la pieza permite una adaptación con garantía "
                     "suficiente en este modelo (art. 9.1.c).")
    if motivo:
        texto.append(f"Se monta {MOTIVOS[motivo]} (art. 9.1.c).")
    texto.append("Afecta a frenado, suspensión o dirección: " + ("sí" if afecta else "no") + ".")
    texto += ["", f"El cliente da su conformidad por escrito (art. 9.1): firma {firmante}, el {_dia(cuando)} a las "
                  f"{cuando[11:16]}.", f"Por el taller: {quien}."]
    return "\n".join(texto)


def apuntar_procedencia(conn: sqlite3.Connection, trabajo_id: int, persona_id: int, procedencia: str, origen: str,
                        firmante_nombre: str, firma_base64: str, motivo: str | None = None,
                        afecta_seguridad: bool = False, garantia: str | None = None,
                        registro_especial: str | None = None, momento: datetime | None = None) -> None:
    """La conformidad escrita del cliente para montar una pieza que no es nueva (art. 9.1), con la responsabilidad por
    escrito del taller (9.1.b y 9.1.c). Firma el cliente con el dedo. Antes de facturar y de entregar."""
    momento = _cuando(momento)
    cuando = momento.isoformat(timespec="seconds")
    with transaccion(conn):
        t = _pieza_de_orden(conn, trabajo_id)
        o = pt._orden(conn, t["orden_id"])
        if o["estado"] in ("entregado", "anulada"):
            raise DatoNoValido("La orden está cerrada: la conformidad se apunta antes de montar la pieza.")
        if vigente(conn, o["id"]):
            raise DatoNoValido("La orden ya está facturada: la conformidad tenía que ir antes.")
        if conn.execute("SELECT 1 FROM pieza_procedencia WHERE trabajo_id = ?", (trabajo_id,)).fetchone():
            raise DatoNoValido("Esta pieza ya tiene su conformidad apuntada: no cambia.")
        if procedencia not in PROCEDENCIAS:
            raise DatoNoValido("Di qué es: reacondicionada, usada reconstruida, usada o no específica (art. 9.1).")
        afecta = bool(afecta_seguridad)
        if procedencia in ("usada", "no_especifica"):
            if motivo not in MOTIVOS:
                raise DatoNoValido("Una pieza usada o no específica solo se monta por urgencia justificada, por ser de "
                                   "un modelo que ya no se fabrica o por otra razón que acepte el cliente "
                                   "(RD 1457/1986, art. 9.1.c).")
            if motivo == "otra" and afecta:
                raise DatoNoValido("Por «otra razón» no se monta una pieza usada o no específica en frenado, "
                                   "suspensión o dirección (RD 1457/1986, art. 9.1.c).")
        else:
            motivo = None
        origen = _texto(origen, "la procedencia", 300, minimo=3)
        if not origen:
            raise DatoNoValido("Escribe de dónde viene la pieza (fabricante, servicio autorizado, desguace…).")
        garantia = _texto(garantia, "la garantía de la pieza", 300, minimo=3)
        if procedencia == "reacondicionada" and not garantia:
            raise DatoNoValido("De una pieza reacondicionada hay que informar de su garantía (RD 1457/1986, "
                               "art. 9.1.a).")
        registro = _texto(registro_especial, "el número de Registro Especial", 60)
        firmante = _texto(firmante_nombre, "el nombre de quien firma", 120, minimo=2)
        if not firmante:
            raise DatoNoValido("Escribe quién da la conformidad: tiene que ser por escrito (art. 9.1).")
        firma = leer_firma(firma_base64 or "")
        c = _cliente(conn, o["cliente_id"])
        coche = dict(conn.execute("SELECT marca, modelo, matricula FROM vehiculo WHERE id = ?",
                                  (o["vehiculo_id"],)).fetchone())
        doc = componer_procedencia(pt._taller(conn), dict(o), coche, _nombre(c), dict(t), procedencia, motivo, afecta,
                                   origen, garantia, registro, firmante, cuando, pt._persona(conn, persona_id))
        conn.execute(
            "INSERT INTO pieza_procedencia (trabajo_id, procedencia, motivo, afecta_seguridad, origen, garantia,"
            " registro_especial, firmante_nombre, documento, documento_sha256, firma_png, firma_sha256, persona_id,"
            " creado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (trabajo_id, procedencia, motivo, int(afecta), origen, garantia, registro, firmante, doc,
             huella(doc.encode("utf-8")), firma, huella(firma), persona_id, cuando))


def procedencias(conn: sqlite3.Connection, orden_id: int) -> dict[int, dict]:
    """Las piezas de la orden que no son nuevas, con su conformidad (sin la imagen de la firma)."""
    return {f["trabajo_id"]: {
        "trabajo_id": f["trabajo_id"], "descripcion": f["descripcion"], "procedencia": f["procedencia"],
        "procedencia_texto": PROCEDENCIAS[f["procedencia"]][0], "articulo": PROCEDENCIAS[f["procedencia"]][1],
        "motivo": f["motivo"], "motivo_texto": MOTIVOS.get(f["motivo"]),
        "afecta_seguridad": bool(f["afecta_seguridad"]),
        "origen": f["origen"], "garantia": f["garantia"], "registro_especial": f["registro_especial"],
        "firmante_nombre": f["firmante_nombre"], "creado": f["creado"],
        "integra": huella(f["documento"].encode("utf-8")) == f["documento_sha256"]
        and huella(f["firma_png"]) == f["firma_sha256"],
        "texto": (f"{f['descripcion']}: {PROCEDENCIAS[f['procedencia']][0].lower()}; procedencia: {f['origen']}"
                  + (f"; garantía: {f['garantia']}" if f["garantia"] else "")
                  + f". Con la conformidad escrita del cliente ({f['firmante_nombre']}, {_dia(f['creado'])}; "
                    f"RD 1457/1986, art. {PROCEDENCIAS[f['procedencia']][1]})."),
    } for f in conn.execute(
        "SELECT p.*, t.descripcion FROM pieza_procedencia p JOIN orden_trabajo t ON t.id = p.trabajo_id"
        " WHERE t.orden_id = ? ORDER BY t.id", (orden_id,))}


def documento_procedencia(conn: sqlite3.Connection, trabajo_id: int) -> dict:
    f = conn.execute("SELECT p.*, o.numero FROM pieza_procedencia p JOIN orden_trabajo t ON t.id = p.trabajo_id"
                     " JOIN orden o ON o.id = t.orden_id WHERE p.trabajo_id = ?", (trabajo_id,)).fetchone()
    if not f:
        raise NoEncontrado("Esta pieza no tiene conformidad apuntada: es nueva.")
    return {"tipo": "procedencia", "orden": f["numero"], "numero": f["numero"], "documento": f["documento"],
            "documento_sha256": f["documento_sha256"],
            "firma_cliente": "data:image/png;base64," + base64.b64encode(f["firma_png"]).decode(),
            "firmado_en": f["creado"],
            "integro": huella(f["documento"].encode("utf-8")) == f["documento_sha256"]
            and huella(f["firma_png"]) == f["firma_sha256"]}


# --- La factura (art. 15.1) -------------------------------------------------------------------------------------------

def vigente(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row | None:
    """La factura del taller de la orden que no está rectificada, si hay."""
    return conn.execute(
        "SELECT f.* FROM orden_factura x JOIN factura f ON f.id = x.factura_id WHERE x.orden_id = ?"
        " AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id) ORDER BY f.id DESC LIMIT 1",
        (orden_id,)).fetchone()


def _horas_de(conn: sqlite3.Connection, t: sqlite3.Row, reloj: dict[int, dict]) -> tuple[int | None, str | None]:
    """Las horas de una operación: las del presupuesto; si no tenía, las del reloj del mecánico (T7)."""
    if t["mano_obra_decimas"]:
        return t["mano_obra_decimas"], "presupuesto"
    minutos = (reloj.get(t["id"]) or {}).get("reales_min") or 0
    if minutos > 0:
        return max(1, (minutos + 3) // 6), "reloj"
    return None, None


def lineas(conn: sqlite3.Connection, orden_id: int, ahora: datetime | None = None) -> tuple[list[dict], list[str]]:
    """Las líneas de la factura (lo aceptado) y lo que falta para poder emitirla."""
    ahora = _cuando(ahora)
    reloj = {x["id"]: x for x in mecanico_taller.trabajos_de_orden(conn, orden_id, ahora)}
    garantia = garantia_taller.trabajos_en_garantia(conn, orden_id)
    proc = procedencias(conn, orden_id)
    ocultas = {f["trabajo_id"] for f in conn.execute(
        "SELECT trabajo_id FROM averia_oculta WHERE orden_id = ? AND trabajo_id IS NOT NULL", (orden_id,))}
    salida, faltan = [], []
    # Lo aceptado al firmar el presupuesto (14.5) o la avería oculta (14.6); con la renuncia firmada y sin presupuesto
    # aceptado, lo apuntado que no se ha rechazado (es lo que se ha trabajado con esa renuncia, 14.5).
    estados = ("aceptado",) if pt._aceptado(conn, orden_id) or not pt._renuncia(conn, orden_id) \
        else ("aceptado", "propuesto")
    huecos = ", ".join("?" * len(estados))
    for t in conn.execute(f"SELECT * FROM orden_trabajo WHERE orden_id = ? AND estado IN ({huecos}) ORDER BY id",
                          (orden_id, *estados)):
        extra = []
        if t["id"] in ocultas:
            extra.append("avería oculta aceptada por el cliente, art. 14.6")
        if t["id"] in garantia:
            extra.append(f"en garantía de {garantia[t['id']]['de_orden']}, art. 16.4")
        if t["tipo"] == "mano_obra":
            decimas, de = _horas_de(conn, t, reloj)
            if decimas is None:
                faltan.append(f"Faltan las horas de «{t['descripcion']}»: la factura lleva las horas de trabajo "
                              "(RD 1457/1986, art. 15.1). Pásalo por el reloj del mecánico o apúntalo de nuevo con "
                              "sus horas.")
            if de == "reloj":
                extra.append("horas del reloj del mecánico")
            desc = f"{t['descripcion']} · {_horas(decimas) if decimas else 'sin horas'}"
            salida.append({"grupo": "mano_obra", "trabajo_id": t["id"], "descripcion": desc, "cantidad": 1,
                           "precio_unit_cent": t["precio_cent"], "total_cent": t["precio_cent"],
                           "horas_decimas": decimas, "horas_de": de, "notas": extra})
        else:
            unidad = t["precio_unit_cent"] if t["precio_unit_cent"] is not None else t["precio_cent"] // t["cantidad"]
            if t["id"] in proc:
                p = proc[t["id"]]
                extra.append(f"{p['procedencia_texto'].lower()}, con conformidad escrita, art. {p['articulo']}")
            salida.append({"grupo": "pieza", "trabajo_id": t["id"], "descripcion": t["descripcion"],
                           "cantidad": t["cantidad"], "precio_unit_cent": unidad, "total_cent": t["precio_cent"],
                           "horas_decimas": None, "horas_de": None, "notas": extra})
    for x in salida:
        x["texto"] = f"{x['descripcion']}" + (f" ({'; '.join(x['notas'])})" if x["notas"] else "")
    orden = {"mano_obra": 0, "pieza": 1}
    salida.sort(key=lambda x: (orden[x["grupo"]], x["trabajo_id"]))
    return salida, faltan


def _cargos(conn: sqlite3.Connection, orden_id: int, cargos: list[dict] | None, dia) -> list[dict]:
    """Otros cargos (art. 15.1: «cualquier tipo de cargos devengados»). La estancia, solo la que propone el programa
    (art. 15.2); el resto, con su concepto e importe, lo decide quien factura."""
    salida = []
    cargos = cargos or []
    if not isinstance(cargos, list) or len(cargos) > MAX_CARGOS:
        raise DatoNoValido(f"Como mucho {MAX_CARGOS} cargos más.")
    for c in cargos:
        tipo = c.get("tipo", "otro")
        importe = c.get("importe_cent")
        if tipo == "estancia":
            if any(x["tipo"] == "estancia" for x in salida):
                raise DatoNoValido("La estancia va una vez.")
            e = garantia_taller.estancia(conn, orden_id, dia)
            if not e["propuesta_cent"]:
                raise DatoNoValido("No hay estancia que cobrar: solo pasados tres días hábiles desde el aviso, con el "
                                   "coche bajo custodia del taller y con el precio por día apuntado (RD 1457/1986, "
                                   "art. 15.2).")
            if importe is not None and importe != e["propuesta_cent"]:
                raise DatoNoValido("La estancia es la que propone el programa con los días que pasan del plazo "
                                   "(art. 15.2): no se cambia a mano.")
            salida.append({"tipo": "estancia", "importe_cent": e["propuesta_cent"],
                           "descripcion": f"Estancia: {e['dias']} {'día' if e['dias'] == 1 else 'días'} pasado el "
                                          "plazo, con el coche bajo custodia del taller (RD 1457/1986, art. 15.2)"})
        elif tipo == "otro":
            desc = _texto(c.get("descripcion"), "el concepto del cargo", 200, minimo=3)
            if not desc:
                raise DatoNoValido("Escribe el concepto de cada cargo (art. 15.1: cada concepto con su importe).")
            if isinstance(importe, bool) or not isinstance(importe, int) or not 1 <= importe <= 10**8:
                raise DatoNoValido(f"El importe de «{desc}» va de 0,01 a 1.000.000 € (IVA incluido).")
            salida.append({"tipo": "otro", "importe_cent": importe, "descripcion": desc})
        else:
            raise DatoNoValido("Un cargo es la estancia u otro cargo con su concepto.")
    return [{"grupo": "cargo", "trabajo_id": None, "descripcion": c["descripcion"], "cantidad": 1,
             "precio_unit_cent": c["importe_cent"], "total_cent": c["importe_cent"], "horas_decimas": None,
             "horas_de": None, "notas": [], "texto": c["descripcion"], "tipo_cargo": c["tipo"]} for c in salida]


def _subtotales(ls: list[dict]) -> list[dict]:
    salida = []
    for g, titulo in GRUPOS.items():
        de = [x for x in ls if x["grupo"] == g]
        if de:
            horas = sum(x["horas_decimas"] or 0 for x in de) if g == "mano_obra" else None
            salida.append({"grupo": g, "titulo": titulo, "total_cent": sum(x["total_cent"] for x in de),
                           "horas_decimas": horas, "lineas": len(de)})
    return salida


def puede_facturar(conn: sqlite3.Connection, orden_id: int, ahora: datetime | None = None) -> tuple[bool, str]:
    o = pt._orden(conn, orden_id)
    if (v := vigente(conn, orden_id)) is not None:
        return False, f"Ya está facturada: {v['codigo']}. Para cambiarla, rectifícala primero."
    if o["estado"] not in ESTADOS_FACTURABLES:
        return False, "Se factura con el coche listo o entregado."
    e = conn.execute("SELECT sin_reparar FROM orden_entrega WHERE orden_id = ?", (orden_id,)).fetchone()
    if e and e["sin_reparar"]:
        return False, "Se devolvió sin reparar: no hay trabajos que facturar."
    if ocultas_taller.sin_responder(conn, orden_id):
        return False, "Hay una avería oculta sin respuesta del cliente (art. 14.6)."
    ls, faltan = lineas(conn, orden_id, ahora)
    if not ls:
        return False, "No hay trabajos aceptados que facturar."
    if faltan:
        return False, faltan[0]
    # T12 (TA3): con siniestro, hace falta la valoración del perito y que el asesor fiscal haya dicho cómo se factura.
    sin = siniestro_taller.para_factura(conn, orden_id, sum(x["total_cent"] for x in ls))
    if sin and not sin["puede"]:
        return False, sin["motivo"]
    return True, "Lista para facturar."


def borrador(conn: sqlite3.Connection, orden_id: int, ahora: datetime | None = None) -> dict:
    """Lo que irá en la factura, para verlo antes de emitirla: líneas, subtotales, textos del 16.6 y del 9.1, la
    estancia que se propone y los datos fiscales del cliente que tenga apuntados."""
    ahora = _cuando(ahora)
    o = pt._orden(conn, orden_id)
    ls, faltan = lineas(conn, orden_id, ahora)
    ok, motivo = puede_facturar(conn, orden_id, ahora)
    c = _cliente(conn, o["cliente_id"])
    e = garantia_taller.estancia(conn, orden_id, ahora.date())
    return {
        "puede": ok, "motivo": motivo, "faltan": faltan, "lineas": ls, "subtotales": _subtotales(ls),
        "total_cent": sum(x["total_cent"] for x in ls),
        "hay_piezas": any(x["grupo"] == "pieza" for x in ls),
        "ocultas_no_aceptadas": ocultas_taller.para_factura(conn, orden_id),
        "procedencias": list(procedencias(conn, orden_id).values()),
        "estancia_propuesta_cent": e["propuesta_cent"] or None, "estancia_dias": e["dias"],
        "destinatario": {"nombre": c["fiscal_nombre"] or _nombre(c), "nif": c["fiscal_nif"] or "",
                         "direccion": c["fiscal_direccion"] or ""},
        "siniestro": siniestro_taller.para_factura(conn, orden_id, sum(x["total_cent"] for x in ls)),
        "norma": NORMA,
    }


def componer(taller: dict, f: dict, o: dict, coche: dict, cliente: str, ls: list[dict], ocultas: list[dict],
             procs: list[dict], piezas: str, piezas_quien: str | None, quien: str, conformidad: str,
             siniestro: list[str] | None = None, esta_factura: list[tuple[str, int]] | None = None) -> str:
    """El documento de la factura. Con siniestro (T12), `siniestro` son los textos del reparto y, si la factura no
    lleva la reparación entera (dos facturas), `esta_factura` son sus líneas: el desglose entero va igual (15.1)."""
    texto = [
        f"{taller['nombre']} · NIF {taller['nif']} · {taller['direccion']}",
        f"FACTURA {f['codigo']} · {_dia(f['fecha'])} · Orden de reparación {o['numero']}",
        AVISO_BORRADOR,
        "",
        f"Cliente: {cliente}" + (f" · NIF {f['destinatario_nif']}" if f.get("destinatario_nif") else ""),
        f"Vehículo: {coche['marca']} {coche['modelo']} · Matrícula {coche['matricula'] or 'sin matrícula'}"
        + (f" · {coche['km']:,} km a la entrada".replace(",", ".") if coche.get("km") is not None else ""),
        "",
    ]
    if esta_factura is not None:
        texto.append("Detalle de la reparación (RD 1457/1986, art. 15.1):")
    for s in _subtotales(ls):
        texto.append(f"{s['titulo']}:")
        for x in (y for y in ls if y["grupo"] == s["grupo"]):
            cuenta = f"{x['cantidad']} × {pt._eur(x['precio_unit_cent'])} = " if x["grupo"] == "pieza" else ""
            texto.append(f"- {x['texto']} · {cuenta}{pt._eur(x['total_cent'])}")
        horas = f" ({_horas(s['horas_decimas'])})" if s["horas_decimas"] else ""
        texto.append(f"  Subtotal{horas}: {pt._eur(s['total_cent'])}")
    if siniestro:
        texto += [""] + siniestro
    if esta_factura is not None:
        texto += ["", "Esta factura:"] + [f"- {d} · {pt._eur(c)}" for d, c in esta_factura]
    texto += ["", f"Total: {pt._eur(f['total_cent'])} (IVA incluido; base {pt._eur(f['base_cent'])}, IVA "
                  f"{pt._eur(f['cuota_cent'])})", ""]
    texto.append(f"Conformidad del cliente: {conformidad} (RD 1457/1986, art. 14.5).")
    texto.append(PIEZAS_SUSTITUIDAS[piezas].format(quien=piezas_quien))
    for p in procs:
        texto.append(f"Pieza que no es nueva: {p['texto']}")
    for a in ocultas:
        texto.append(a["texto"])
    texto += ["", f"Firmada por el taller: {quien}. Sello del taller: en el original impreso (RD 1457/1986, "
                  "art. 15.1)."]
    return "\n".join(texto)


def emitir(conn: sqlite3.Connection, orden_id: int, persona_id: int, firma_taller_base64: str, piezas_sustituidas: str,
           piezas_quien: str | None = None, tipo: str = "simplificada",
           destinatario: facturacion.Destinatario | None = None, cargos: list[dict] | None = None,
           serie: str | None = None, momento: datetime | None = None) -> int:
    """Emite la factura del taller de la orden (serie y numeración de N13) con lo que pide el RD: desglose (15.1),
    firma del taller (15.1), piezas sustituidas (9.5), piezas que no son nuevas (9.1) y averías ocultas no aceptadas
    (16.6). Devuelve el id de la factura."""
    momento = _cuando(momento)
    if tipo not in facturacion.TIPOS:
        raise DatoNoValido("La factura es simplificada o completa (con los datos del cliente).")
    with transaccion(conn):
        o = pt._orden(conn, orden_id)
        ok, motivo = puede_facturar(conn, orden_id, momento)
        if not ok:
            raise DatoNoValido(motivo)
        if not conn.execute("SELECT 1 FROM persona WHERE id = ? AND activa = 1", (persona_id,)).fetchone():
            raise NoEncontrado("La persona que emite no existe o está dada de baja.")
        ls, _ = lineas(conn, orden_id, momento)
        hay_piezas = any(x["grupo"] == "pieza" for x in ls)
        if piezas_sustituidas not in PIEZAS_SUSTITUIDAS:
            raise DatoNoValido("Di qué se ha hecho con las piezas sustituidas: entregadas o el cliente no las quiere "
                               "(RD 1457/1986, art. 9.5).")
        if hay_piezas and piezas_sustituidas == "no_hay":
            raise DatoNoValido("La factura lleva piezas: di si las sustituidas se entregan al cliente o si no las "
                               "quiere (RD 1457/1986, art. 9.5).")
        quien_piezas = None
        if piezas_sustituidas == "no_las_quiere":
            quien_piezas = _texto(piezas_quien, "quién dice que no las quiere", 120, minimo=2)
            if not quien_piezas:
                raise DatoNoValido("Apunta quién dice que no quiere las piezas: tiene que decirlo expresamente "
                                   "(RD 1457/1986, art. 9.5).")
        firma = leer_firma(firma_taller_base64 or "")  # art. 15.1: «firmada»
        ls_rep = ls  # la reparación aceptada, sin otros cargos (para el reparto de un siniestro, T12)
        ls = ls + _cargos(conn, orden_id, cargos, momento.date())
        dest = {"destinatario_nombre": None, "destinatario_nif": None, "destinatario_direccion": None}
        if tipo == "completa":
            if destinatario is None:
                raise DatoNoValido("La factura completa lleva nombre, NIF y dirección del cliente.")
            d = facturacion.Destinatario(facturacion._limpio(destinatario.nombre),
                                         facturacion._limpio(destinatario.nif).upper(),
                                         facturacion._limpio(destinatario.direccion))
            if not (d.nombre and d.nif and d.direccion):
                raise DatoNoValido("La factura completa lleva nombre, NIF y dirección del cliente.")
            dest = {"destinatario_nombre": d.nombre, "destinatario_nif": d.nif, "destinatario_direccion": d.direccion}
        comun = {"o": o, "persona_id": persona_id, "firma": firma, "piezas": piezas_sustituidas,
                 "quien_piezas": quien_piezas, "momento": momento}
        en_lineas = [(f"{PREFIJO[x['grupo']]}: {x['texto']}", x["cantidad"], x["precio_unit_cent"], x["total_cent"], 0)
                     for x in ls]
        sin = siniestro_taller.para_factura(conn, orden_id, sum(x["total_cent"] for x in ls_rep))
        if not sin:
            return _una(conn, comun, tipo, dest, serie, en_lineas, ls)
        # T12 (TA3): siniestro, con la forma que ha dicho el asesor fiscal (puede_facturar ya ha comprobado que la hay).
        r, s = sin["reparto"], sin["siniestro"]
        v = sin["valoracion"]
        if sin["forma"] == "una_al_cliente" or not r["aseguradora_cent"]:
            fid = _una(conn, comun, tipo, dest, serie, en_lineas, ls, siniestro=sin["textos"])
            _de_siniestro(conn, fid, orden_id, "cliente", sin["forma"], v["id"], r)
            return fid
        # Dos facturas: a la aseguradora su parte (con el desglose de la reparación y lo que no le toca restado) y al
        # cliente la franquicia, lo que no cubre la valoración y los otros cargos. Entre las dos, lo aceptado (16.7).
        de_siniestro = f"siniestro {s['numero']}"
        menos = [(f"Menos: franquicia a cargo del asegurado ({de_siniestro})", r["franquicia_cent"]),
                 (f"Menos: parte que no cubre la valoración del perito ({de_siniestro})", r["no_cubierto_cent"])]
        a_lineas = [x for x in en_lineas if not x[0].startswith(PREFIJO["cargo"])] + [
            (d, 1, -c, -c, 0) for d, c in menos if c]
        a_dest = {"destinatario_nombre": s["aseguradora"], "destinatario_nif": s["aseguradora_nif"],
                  "destinatario_direccion": s["aseguradora_direccion"]}
        a_esta = [("Reparación aceptada", r["reparacion_cent"])] + [(d, -c) for d, c in menos if c]
        fa = _una(conn, comun, "completa", a_dest, None, a_lineas, ls_rep, siniestro=sin["textos"], esta=a_esta)
        _de_siniestro(conn, fa, orden_id, "aseguradora", "dos_facturas", v["id"], r)
        c_esta = [(d, c) for d, c in (
            (f"Franquicia del {de_siniestro} de {s['aseguradora']}"
             + (f", póliza {s['poliza']}" if s["poliza"] else ""), r["franquicia_cent"]),
            (f"Parte de la reparación que no cubre la valoración del perito ({de_siniestro})", r["no_cubierto_cent"]))
            if c] + [(f"{PREFIJO['cargo']}: {x['texto']}", x["total_cent"]) for x in ls if x["grupo"] == "cargo"]
        if not c_esta:  # sin franquicia, todo cubierto y sin otros cargos: el cliente no paga nada
            return fa
        c_lineas = [(d, 1, c, c, 0) for d, c in c_esta]
        fc = _una(conn, comun, tipo, dest, serie, c_lineas, ls, siniestro=sin["textos"]
                  + [f"La parte de la aseguradora va en su factura {_codigo(conn, fa)}."], esta=c_esta)
        _de_siniestro(conn, fc, orden_id, "cliente", "dos_facturas", v["id"], r)
        return fc


def _codigo(conn: sqlite3.Connection, factura_id: int) -> str:
    return conn.execute("SELECT codigo FROM factura WHERE id = ?", (factura_id,)).fetchone()["codigo"]


def _de_siniestro(conn: sqlite3.Connection, factura_id: int, orden_id: int, para: str, forma: str, valoracion_id: int,
                  r: dict) -> None:
    conn.execute("INSERT INTO siniestro_factura (factura_id, orden_id, para, forma, valoracion_id, reparacion_cent,"
                 " aseguradora_cent, cliente_cent) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 (factura_id, orden_id, para, forma, valoracion_id, r["reparacion_cent"], r["aseguradora_cent"],
                  r["cliente_cent"]))


def _una(conn: sqlite3.Connection, comun: dict, tipo: str, dest: dict, serie: str | None, en_lineas: list[tuple],
         detalle: list[dict], siniestro: list[str] | None = None, esta: list[tuple[str, int]] | None = None) -> int:
    """Emite una factura del taller (numeración de N13) con su documento firmado. `detalle` es el desglose del 15.1 que
    va en el documento; `en_lineas`, las líneas de la factura (las mismas salvo en un siniestro con dos facturas)."""
    o, persona_id, momento = comun["o"], comun["persona_id"], comun["momento"]
    emisor = facturacion._emisor(conn)
    fecha = momento.date().isoformat()
    codigo_serie = facturacion._serie(conn, serie, tipo)
    anio, numero, codigo = facturacion._numerar(conn, codigo_serie, fecha)
    factura_id = facturacion._insertar(conn, {
        "serie": codigo_serie, "anio": anio, "numero": numero, "codigo": codigo, "tipo": tipo, "fecha": fecha,
        "ticket_id": None, "rectifica_id": None, "motivo": None, "emisor_nombre": emisor["nombre"],
        "emisor_nif": emisor["nif"], "emisor_direccion": emisor["direccion"], "cliente_id": o["cliente_id"],
        **dest, "emitida_por": persona_id,
    }, en_lineas)
    f = dict(conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone())
    c = _cliente(conn, o["cliente_id"])
    coche = dict(conn.execute("SELECT marca, modelo, matricula FROM vehiculo WHERE id = ?",
                              (o["vehiculo_id"],)).fetchone())
    coche["km"] = o["km_entrada"]
    ocultas = ocultas_taller.para_factura(conn, o["id"])
    procs = list(procedencias(conn, o["id"]).values())
    conformidad = pt.puede_trabajar(conn, o["id"])[1].rstrip(".")
    piezas, quien_piezas = comun["piezas"], comun["quien_piezas"]
    doc = componer(emisor, f, dict(o), coche, dest["destinatario_nombre"] or _nombre(c), detalle, ocultas, procs,
                   piezas, quien_piezas, pt._persona(conn, persona_id), conformidad, siniestro, esta)
    notas = {"ocultas_no_aceptadas": [a["texto"] for a in ocultas], "procedencias": [p["texto"] for p in procs],
             "piezas_sustituidas": PIEZAS_SUSTITUIDAS[piezas].format(quien=quien_piezas),
             "conformidad": f"Conformidad del cliente: {conformidad} (RD 1457/1986, art. 14.5).",
             "subtotales": _subtotales(detalle), "siniestro": siniestro or []}
    conn.execute(
        "INSERT INTO orden_factura (factura_id, orden_id, piezas_sustituidas, piezas_quien, notas, documento,"
        " documento_sha256, firma_taller_png, firma_taller_sha256, persona_id, creado)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (factura_id, o["id"], piezas, quien_piezas, json.dumps(notas, ensure_ascii=False), doc,
         huella(doc.encode("utf-8")), comun["firma"], huella(comun["firma"]), persona_id,
         momento.isoformat(timespec="seconds")))
    return factura_id


def verificar(conn: sqlite3.Connection, factura_id: int) -> bool:
    x = conn.execute("SELECT * FROM orden_factura WHERE factura_id = ?", (factura_id,)).fetchone()
    return bool(x) and huella(x["documento"].encode("utf-8")) == x["documento_sha256"] \
        and huella(x["firma_taller_png"]) == x["firma_taller_sha256"]


def de_factura(conn: sqlite3.Connection, factura_id: int) -> dict | None:
    """Lo del taller que va con una factura (para `facturacion.factura_completa`); None si no es del taller. Una
    rectificativa de una factura del taller dice de qué orden es."""
    f = conn.execute("SELECT id, rectifica_id FROM factura WHERE id = ?", (factura_id,)).fetchone()
    if not f:
        return None
    x = conn.execute("SELECT * FROM orden_factura WHERE factura_id = ?", (f["rectifica_id"] or f["id"],)).fetchone()
    if not x:
        return None
    o = conn.execute("SELECT o.numero, o.km_entrada, v.matricula, v.marca, v.modelo FROM orden o JOIN vehiculo v"
                     " ON v.id = o.vehiculo_id WHERE o.id = ?", (x["orden_id"],)).fetchone()
    base = {"orden_id": x["orden_id"], "orden": o["numero"], "matricula": o["matricula"],
            "vehiculo": f"{o['marca']} {o['modelo']}", "km_entrada": o["km_entrada"]}
    if f["rectifica_id"]:
        return {**base, "es_rectificativa": True}
    notas = json.loads(x["notas"])
    sx = conn.execute("SELECT para, forma FROM siniestro_factura WHERE factura_id = ?", (factura_id,)).fetchone()
    notas.setdefault("siniestro", [])
    return {**base, "es_rectificativa": False, **notas, "piezas": x["piezas_sustituidas"],
            "siniestro_para": sx["para"] if sx else None,
            "firmada_por": pt._persona(conn, x["persona_id"]), "firmada_en": x["creado"],
            "firma_taller": "data:image/png;base64," + base64.b64encode(x["firma_taller_png"]).decode(),
            "documento": x["documento"], "documento_sha256": x["documento_sha256"],
            "integra": verificar(conn, factura_id), "norma": NORMA}


def de_orden(conn: sqlite3.Connection, orden_id: int, ahora: datetime | None = None) -> dict:
    """Para la orden: la factura vigente, las anteriores (rectificadas) y el borrador de la siguiente."""
    v = vigente(conn, orden_id)
    todas = [dict(f) for f in conn.execute(
        "SELECT f.id, f.codigo, f.fecha, f.tipo, f.total_cent,"
        " (SELECT r.codigo FROM factura r WHERE r.rectifica_id = f.id) AS rectificada_por"
        " FROM orden_factura x JOIN factura f ON f.id = x.factura_id WHERE x.orden_id = ? ORDER BY f.id",
        (orden_id,))]
    for f in todas:  # T12: en un siniestro con dos facturas, para quién es cada una
        x = conn.execute("SELECT para FROM siniestro_factura WHERE factura_id = ?", (f["id"],)).fetchone()
        f["para"] = x["para"] if x else None
        f["cobros"] = cobros(conn, f["id"])  # T13
        f["cobrado_cent"] = sum(c["importe_cent"] for c in f["cobros"] if not c["anulado"])
        falta = 0 if f["rectificada_por"] else f["total_cent"] - f["cobrado_cent"]
        f["pendiente_cent"], f["a_devolver_cent"] = max(0, falta), max(0, -falta)
    return {"vigente": next((f for f in todas if v and f["id"] == v["id"]), None), "facturas": todas,
            "vigentes": [f for f in todas if not f["rectificada_por"]],
            "borrador": None if v else borrador(conn, orden_id, ahora)}


# --- Cobro de la factura del taller (T13) ---------------------------------------------------------------------------

def _las_que_sustituye(conn: sqlite3.Connection, factura_id: int) -> list[int]:
    """La factura y las rectificadas de la misma orden y para el mismo (cliente o aseguradora) a las que sustituye: lo
    que ya se cobró con ellas está pagado. Una rectificada se queda sola: su dinero cuenta en la nueva."""
    f = conn.execute("SELECT x.orden_id, IFNULL(s.para, 'cliente') AS para, EXISTS (SELECT 1 FROM factura r WHERE"
                     " r.rectifica_id = x.factura_id) AS rect FROM orden_factura x LEFT JOIN siniestro_factura s"
                     " ON s.factura_id = x.factura_id WHERE x.factura_id = ?", (factura_id,)).fetchone()
    if f is None or f["rect"]:
        return [factura_id]
    return [factura_id] + [x[0] for x in conn.execute(
        "SELECT x.factura_id FROM orden_factura x LEFT JOIN siniestro_factura s ON s.factura_id = x.factura_id"
        " WHERE x.orden_id = ? AND IFNULL(s.para, 'cliente') = ? AND x.factura_id < ?"
        " AND EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = x.factura_id)",
        (f["orden_id"], f["para"], factura_id))]


def cobros(conn: sqlite3.Connection, factura_id: int) -> list[dict]:
    """Los cobros de la factura, también los que se hicieron con las que sustituye (`de_factura`) y los anulados (con
    quién, cuándo y por qué; no cuentan en lo cobrado)."""
    ids = _las_que_sustituye(conn, factura_id)
    salida = []
    for f in conn.execute(
        "SELECT c.id, c.forma, c.importe_cent, c.momento, c.nota, p.nombre AS persona, c.factura_id, f.codigo,"
        " a.momento AS anulado_en, a.motivo AS anulado_motivo, q.nombre AS anulado_por FROM factura_cobro c"
        " JOIN persona p ON p.id = c.persona_id JOIN factura f ON f.id = c.factura_id"
        " LEFT JOIN factura_cobro_anulado a ON a.cobro_id = c.id LEFT JOIN persona q ON q.id = a.persona_id"
        f" WHERE c.factura_id IN ({', '.join('?' * len(ids))}) ORDER BY c.id", ids):  # noqa: S608
        d = dict(f)
        codigo, de = d.pop("codigo"), d.pop("factura_id")
        d["de_factura"] = None if de == factura_id else codigo
        d["anulado"] = d["anulado_en"] is not None
        salida.append(d)
    return salida


def cobrado(conn: sqlite3.Connection, factura_id: int) -> int:
    return sum(c["importe_cent"] for c in cobros(conn, factura_id) if not c["anulado"])


def pendiente(conn: sqlite3.Connection, factura_id: int) -> int:
    """Lo que falta por cobrar de una factura del taller vigente (0 si está rectificada). Lo cobrado con la que
    sustituye cuenta: el cliente no paga dos veces la misma reparación. En negativo, lo que hay que devolverle (RD
    1457/1986, art. 16.7: «las cantidades percibidas en exceso»)."""
    f = conn.execute("SELECT f.total_cent, EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id) AS rect"
                     " FROM orden_factura x JOIN factura f ON f.id = x.factura_id WHERE x.factura_id = ?",
                     (factura_id,)).fetchone()
    if f is None:
        raise NoEncontrado("Esa factura no es de una orden del taller.")
    return 0 if f["rect"] else f["total_cent"] - cobrado(conn, factura_id)


def anular_cobro(conn: sqlite3.Connection, cobro_id: int, persona_id: int, motivo: str,
                 momento: datetime | None = None) -> int:
    """Anula un cobro apuntado por error, como en Reformas y como un ticket: no se borra, queda con quién, cuándo y el
    motivo, y deja de contar. No con la caja de ese día cerrada. Devuelve el id de la orden."""
    momento = _cuando(momento)
    motivo = _texto(motivo, "el motivo", 300, minimo=5)
    if not motivo:
        raise DatoNoValido("Escribe por qué se anula el cobro (al menos 5 letras).")
    with transaccion(conn):
        c = conn.execute("SELECT c.*, x.orden_id FROM factura_cobro c JOIN orden_factura x ON x.factura_id ="
                         " c.factura_id WHERE c.id = ?", (cobro_id,)).fetchone()
        if not c:
            raise NoEncontrado(f"No existe el cobro {cobro_id}.")
        if conn.execute("SELECT 1 FROM factura_cobro_anulado WHERE cobro_id = ?", (cobro_id,)).fetchone():
            raise DatoNoValido("Ese cobro ya está anulado.")
        if caja.caja_cerrada(conn, c["momento"][:10]):
            raise CajaCerrada(f"La caja del {_dia(c['momento'])} ya está cerrada: ese cobro no se puede anular.")
        if not conn.execute("SELECT 1 FROM persona WHERE id = ? AND activa = 1", (persona_id,)).fetchone():
            raise NoEncontrado("La persona no existe o está dada de baja.")
        conn.execute("INSERT INTO factura_cobro_anulado (cobro_id, persona_id, momento, motivo) VALUES (?, ?, ?, ?)",
                     (cobro_id, persona_id, momento.isoformat(timespec="seconds"), motivo))
        return c["orden_id"]


def cobrar(conn: sqlite3.Connection, factura_id: int, persona_id: int, pagos: list[caja.Pago],
           nota: str | None = None, momento: datetime | None = None) -> list[int]:
    """Apunta el cobro de una factura del taller, en una o varias formas de pago. Nunca más de lo que falta; con la
    caja del día cerrada, no. Devuelve los ids de los cobros."""
    momento = _cuando(momento)
    dia = momento.date().isoformat()
    nota = _texto(nota, "la nota", 200)
    if not pagos:
        raise DatoNoValido("Di cuánto se cobra y cómo.")
    for p in pagos:
        if p.forma not in caja.FORMAS:
            raise DatoNoValido(f"Forma de pago desconocida: «{p.forma}».")
        if isinstance(p.importe_cent, bool) or not isinstance(p.importe_cent, int) or p.importe_cent <= 0:
            raise DatoNoValido("Cada pago es un importe mayor que cero.")
    with transaccion(conn):
        falta = pendiente(conn, factura_id)
        codigo = _codigo(conn, factura_id)
        if conn.execute("SELECT 1 FROM factura WHERE rectifica_id = ?", (factura_id,)).fetchone():
            raise DatoNoValido(f"La factura {codigo} está rectificada: se cobra la que la sustituye.")
        if caja.caja_cerrada(conn, dia):
            raise CajaCerrada(f"La caja del {_dia(dia)} ya está cerrada: no admite más cobros.")
        if not conn.execute("SELECT 1 FROM persona WHERE id = ? AND activa = 1", (persona_id,)).fetchone():
            raise NoEncontrado("La persona que cobra no existe o está dada de baja.")
        total = sum(p.importe_cent for p in pagos)
        if falta <= 0:
            raise DatoNoValido(f"La factura {codigo} ya está cobrada.")
        if total > falta:
            raise DatoNoValido(f"De la factura {codigo} faltan {_euros(falta)}: no se cobra más.")
        # Lo facturado al mismo destinatario por la orden es una sola operación, aunque vaya en dos facturas.
        operacion = conn.execute(
            "SELECT IFNULL(SUM(f.total_cent), 0) FROM factura f JOIN orden_factura x ON x.factura_id = f.id"
            " JOIN orden_factura y ON y.orden_id = x.orden_id JOIN factura g ON g.id = y.factura_id"
            " WHERE g.id = ? AND f.cliente_id IS g.cliente_id AND f.destinatario_nif IS g.destinatario_nif"
            " AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id)", (factura_id,)).fetchone()[0]
        limite_efectivo.comprobar(pagos, operacion, "Lo facturado de esta orden")
        return [conn.execute("INSERT INTO factura_cobro (factura_id, forma, importe_cent, persona_id, momento, nota)"
                             " VALUES (?, ?, ?, ?, ?, ?)", (factura_id, p.forma, p.importe_cent, persona_id,
                                                           momento.isoformat(timespec="seconds"), nota)).lastrowid
                for p in pagos]


def _euros(cent: int) -> str:
    e, c = divmod(cent, 100)
    return f"{e:,}".replace(",", ".") + f",{c:02d} €"


def sin_cobrar(conn: sqlite3.Connection) -> list[dict]:
    """Facturas del taller vigentes con algo por cobrar, las más antiguas primero (avisos de TA4 y «Hoy» de TP1)."""
    salida = []
    for f in conn.execute(
        "SELECT f.id AS factura_id, f.codigo, f.fecha, f.total_cent, f.cliente_id, x.orden_id, o.numero AS orden,"
        " o.vehiculo_id, v.marca, v.modelo, v.matricula, v.bastidor, s.para,"
        " TRIM(cl.nombre || ' ' || IFNULL(cl.apellidos, '')) AS cliente, f.destinatario_nombre"
        " FROM orden_factura x JOIN factura f ON f.id = x.factura_id JOIN orden o ON o.id = x.orden_id"
        " JOIN vehiculo v ON v.id = o.vehiculo_id JOIN cliente cl ON cl.id = f.cliente_id"
        " LEFT JOIN siniestro_factura s ON s.factura_id = f.id"
        " WHERE NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id)"
        " ORDER BY f.fecha, f.id"):
        falta = pendiente(conn, f["factura_id"])
        if falta <= 0:
            continue
        d = {**dict(f), "pendiente_cent": falta}
        d["coche"] = " ".join(x for x in (f["marca"], f["modelo"]) if x) or "coche"
        d["matricula"] = f["matricula"] or f["bastidor"] or "sin matrícula"
        d["para"] = f["para"] or "cliente"
        d["a_nombre_de"] = f["destinatario_nombre"] or d["cliente"]
        salida.append(d)
    return salida
