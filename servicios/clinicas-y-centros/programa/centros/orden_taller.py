"""Taller (T5, TA1 primera versión): la orden de reparación con sus estados y la entrega del coche.

Estados y pasos permitidos (cada paso queda en `orden_estado` con quién, cuándo y por qué; la base no deja cambiar
el estado sin apuntarlo, migración 0032):

    recepcion → esperando_aceptacion → en_taller ⇄ esperando_piezas
                                       en_taller → listo → entregado
    listo → en_taller (falta algo) · esperando_aceptacion → entregado sin reparar (no acepta, art. 14.4)
    anulada desde recepción o esperando aceptación (todavía no se ha trabajado)

- A «esperando aceptación» se pasa al presentar el presupuesto y a «en el taller» al aceptarlo (aunque sea en parte)
  o con la renuncia firmada: son los pasos de `presupuesto_taller.py` (RD 1457/1986, art. 14.5). Aquí no se pueden
  forzar.
- **Entrega** (RD 1457/1986, art. 14.7.2 y 14.7.3, texto en `servicios/oficios/taller/normativa.md`): para retirar el
  coche hace falta enseñar el resguardo de depósito (o el presupuesto firmado por los dos, que hace de resguardo,
  14.7); si se ha perdido, quien lo recoge se identifica «a plena satisfacción del taller» y se apunta cómo. Sin
  resguardo emitido no se entrega (`presupuesto_taller.puede_entregar`). Quien lo recoge firma la entrega con el
  dedo; la firma de la entrega no la pide el RD: es para que conste quién se lo llevó.
- **Sin reparar** (14.4): si el cliente no acepta el presupuesto, el coche se le devuelve como entró; la entrega lo
  dice y remite a la recepción firmada.

Desde T8, la orden pasa sola de «esperando piezas» a «en el taller» cuando llega la última pieza pedida
(`recambios_taller.py`).

No hecho y dicho: el desistimiento con el coche ya en el taller (14.9: pagar lo hecho hasta retirarlo) y el cobro: la
entrega no comprueba que esté pagado. La estancia (art. 15.2) está en `garantia_taller.py` (T9 y T10) y la factura
(art. 15.1) en `factura_taller.py` (T11). Al pasar a «listo», el aviso «coche listo» se prepara si está encendido
(T13, `avisos.py`). El
tablero con todos los coches por estado está en `tablero_taller.py` (T6). Borrador sin revisión legal.
"""

from __future__ import annotations

import base64
import sqlite3
from datetime import datetime

from . import presupuesto_taller as pt
from . import tablero_taller, vehiculos
from .consentimientos import AVISO_BORRADOR, huella, leer_firma
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

# Pasos que se dan a mano desde la orden: (desde, hasta) → si la nota es obligatoria.
PASOS_A_MANO = {
    ("en_taller", "esperando_piezas"): True,   # qué pieza se espera
    ("esperando_piezas", "en_taller"): False,
    ("en_taller", "listo"): False,
    ("listo", "en_taller"): True,              # qué falta
    ("recepcion", "anulada"): True,
    ("esperando_aceptacion", "anulada"): True,
}
NOTA_DE = {"esperando_piezas": "qué pieza se espera", "en_taller": "qué falta", "anulada": "por qué se anula"}
ACREDITA = {"documento": "Enseña el resguardo de depósito", "identificacion": "Lo ha perdido y se identifica"}


def _cuando(momento: datetime | None) -> datetime:
    return momento or datetime.now()


def _dia(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def _orden(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM orden WHERE id = ?", (orden_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la orden {orden_id}.")
    return f


def _texto(valor, nombre: str, maximo: int, minimo: int = 1) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    valor = " ".join((valor or "").split())
    if not valor:
        return None
    if not minimo <= len(valor) <= maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va de {minimo} a {maximo} caracteres.")
    return valor


def _apunta(conn: sqlite3.Connection, orden_id: int, desde: str, hasta: str, persona_id: int, cuando: str,
            nota: str | None) -> None:
    conn.execute("INSERT INTO orden_estado (orden_id, desde, hasta, persona_id, momento, nota) VALUES (?, ?, ?, ?, ?,"
                 " ?)", (orden_id, desde, hasta, persona_id, cuando, nota))
    conn.execute("UPDATE orden SET estado = ? WHERE id = ?", (hasta, orden_id))


def _con_algo_aceptado(conn: sqlite3.Connection, orden_id: int) -> bool:
    return bool(pt._renuncia(conn, orden_id)) or bool(conn.execute(
        "SELECT 1 FROM orden_trabajo WHERE orden_id = ? AND estado = 'aceptado'", (orden_id,)).fetchone())


def pasos(conn: sqlite3.Connection, orden_id: int) -> list[dict]:
    """Los pasos que se pueden dar ahora desde la orden, con su texto para el botón."""
    o = _orden(conn, orden_id)
    textos = {"esperando_piezas": "Esperando piezas", "en_taller": "Vuelve al taller", "listo": "Está listo",
              "anulada": "Anular la orden"}
    salida = [{"hasta": h, "texto": textos[h], "nota_obligatoria": nota, "nota_de": NOTA_DE.get(h)}
              for (d, h), nota in PASOS_A_MANO.items() if d == o["estado"]]
    if o["estado"] == "esperando_piezas":
        salida[0]["texto"] = "Han llegado las piezas"
    return salida


def cambiar_estado(conn: sqlite3.Connection, orden_id: int, hasta: str, persona_id: int, nota: str | None = None,
                   momento: datetime | None = None) -> None:
    """Un paso a mano de la orden (los de la tabla `PASOS_A_MANO`). Los de la aceptación y la entrega tienen su
    función: no se fuerzan desde aquí."""
    with transaccion(conn):
        o = _orden(conn, orden_id)
        desde = o["estado"]
        if desde in vehiculos.ORDEN_CERRADA:
            raise DatoNoValido(f"La orden {o['numero']} está {vehiculos.ESTADOS_ORDEN[desde].lower()}: ya no cambia.")
        if (desde, hasta) not in PASOS_A_MANO:
            if hasta == "en_taller":
                raise DatoNoValido("Al taller se pasa con el presupuesto aceptado o la renuncia firmada (RD 1457/1986, "
                                   "art. 14.5): en «Presupuesto y depósito».")
            if hasta == "entregado":
                raise DatoNoValido("El coche se entrega en «Entregar el coche», con el resguardo (RD 1457/1986, "
                                   "art. 14.7.2).")
            if hasta == "anulada":
                raise DatoNoValido("Con el trabajo ya empezado la orden no se anula: se entrega el coche (el "
                                   "desistimiento del art. 14.9 todavía no está).")
            raise DatoNoValido(f"De «{vehiculos.ESTADOS_ORDEN[desde]}» no se pasa a "
                               f"«{vehiculos.ESTADOS_ORDEN.get(hasta, hasta)}».")
        nota = _texto(nota, "la nota", 300, minimo=3 if PASOS_A_MANO[(desde, hasta)] else 1)
        if PASOS_A_MANO[(desde, hasta)] and not nota:
            raise DatoNoValido(f"Escribe {NOTA_DE[hasta]}.")
        if hasta == "listo" and not _con_algo_aceptado(conn, orden_id):
            raise DatoNoValido("No hay ningún trabajo aceptado: no hay nada que dar por terminado.")
        if hasta == "listo":  # T9: una avería oculta sin respuesta del cliente deja la reparación sin decidir
            from . import ocultas_taller
            if ocultas_taller.sin_responder(conn, orden_id):
                raise DatoNoValido("Hay una avería oculta sin la respuesta del cliente: avísale con su importe y "
                                   "apunta si da su conformidad (RD 1457/1986, art. 14.6) antes de darlo por "
                                   "terminado.")
        _apunta(conn, orden_id, desde, hasta, persona_id, _cuando(momento).isoformat(timespec="seconds"), nota)
        if desde == "en_taller":  # T7: fuera del taller no corre ningún reloj de esa orden
            from . import mecanico_taller
            mecanico_taller.parar_orden(conn, orden_id, persona_id, hasta, momento=_cuando(momento))
        if hasta == "listo":  # T13 (TA4): el aviso «coche listo», si está encendido, queda preparado (no sale solo)
            from . import avisos, recambios_taller
            recambios_taller.sacar_del_almacen(conn, orden_id, persona_id, _cuando(momento))
            avisos.coche_listo(conn, orden_id, _cuando(momento).date())


# --- Entrega del coche (art. 14.7.2 y 14.7.3) ---------------------------------------------------------------------

def _sin_reparar(conn: sqlite3.Connection, o: sqlite3.Row, dia) -> bool:
    """El cliente no aceptó (14.4): sin conformidad y sin un presupuesto vigente pendiente de decidir."""
    if o["estado"] not in ("recepcion", "esperando_aceptacion") or pt.puede_trabajar(conn, o["id"])[0]:
        return False
    p = pt._presentado(conn, o["id"])
    return not p or pt.caducado(p, dia)


def puede_entregarse(conn: sqlite3.Connection, orden_id: int, dia=None) -> tuple[bool, str, bool]:
    """(se puede, por qué, sin reparar)."""
    o = _orden(conn, orden_id)
    dia = dia or datetime.now().date()
    if o["estado"] in vehiculos.ORDEN_CERRADA:
        return False, f"La orden está {vehiculos.ESTADOS_ORDEN[o['estado']].lower()}.", False
    sin = _sin_reparar(conn, o, dia)
    if o["estado"] != "listo" and not sin:
        if pt._presentado(conn, orden_id) and not pt.puede_trabajar(conn, orden_id)[0]:
            return False, "El presupuesto está por decidir: que lo acepte o apunta que no lo acepta.", False
        return False, "El coche se entrega cuando está listo.", False
    hay, motivo = pt.puede_entregar(conn, orden_id)  # art. 14.7
    if not hay:
        return False, motivo, sin
    return True, ("Sin reparar: no aceptó el presupuesto (art. 14.4). " if sin else "") + motivo, sin


def componer_entrega(o: dict, coche: dict, cliente: str, deposito: dict, acredita: str, identificacion: str | None,
                     recoge: str, autorizado: bool, sin_reparar: bool, trabajos: list[dict], entregado_en: str,
                     quien: str, taller: dict, recepcion_firmada: bool = True) -> str:
    tipo = "presupuesto firmado" if deposito["tipo"] == "presupuesto" else "resguardo de depósito"
    texto = [
        f"{taller['nombre']}" + (f" · NIF {taller['nif']}" if taller.get("nif") else ""),
        f"ENTREGA DEL VEHÍCULO · Orden {o['numero']}",
        AVISO_BORRADOR,
        "",
        f"Cliente: {cliente}",
        f"Vehículo: {coche['marca']} {coche['modelo']} · Matrícula {coche['matricula'] or 'sin matrícula'}",
        f"Depósito acreditado con el {tipo} {deposito['numero']} (RD 1457/1986, art. 14.7).",
    ]
    if acredita == "documento":
        texto.append(f"Quien lo recoge enseña el {tipo} {deposito['numero']} (art. 14.7.2).")
    else:
        texto.append(f"Quien lo recoge no tiene el resguardo y se identifica así: {identificacion} (art. 14.7.3).")
    texto.append("")
    if sin_reparar:
        texto.append("Se devuelve sin reparar: el cliente no aceptó el presupuesto. Sale como entró"
                     + (", según la recepción firmada (art. 14.4)." if recepcion_firmada
                        else " (art. 14.4). La recepción no se firmó."))
    else:
        hechos = [pt._linea_texto(t) for t in trabajos] or ["- Según la renuncia firmada."]
        texto += ["Trabajos hechos (los aceptados):", *hechos]
    quien_recoge = f"{recoge}, en nombre de {cliente} (persona autorizada)" if autorizado else recoge
    texto += ["", f"Recoge el vehículo: {quien_recoge}, el {_dia(entregado_en)} a las {entregado_en[11:16]}.",
              f"Entrega por el taller: {quien}."]
    return "\n".join(texto)


def entregar(conn: sqlite3.Connection, orden_id: int, persona_id: int, recoge_nombre: str, firma_base64: str,
             acredita: str = "documento", identificacion: str | None = None, autorizado: bool = False,
             momento: datetime | None = None) -> None:
    """Entrega el coche: con el resguardo a la vista (14.7.2) o, si se ha perdido, con la identificación apuntada
    (14.7.3). Quien lo recoge firma. La orden pasa a «entregado» y ya no cambia."""
    momento = _cuando(momento)
    with transaccion(conn):
        o = _orden(conn, orden_id)
        ok, motivo, sin = puede_entregarse(conn, orden_id, momento.date())
        if not ok:
            raise DatoNoValido(motivo)
        if acredita not in ACREDITA:
            raise DatoNoValido("Quien recoge el coche enseña el resguardo o, si lo ha perdido, se identifica.")
        identificacion = _texto(identificacion, "cómo se identifica", 300, minimo=5)
        if acredita == "identificacion" and not identificacion:
            raise DatoNoValido("Sin resguardo, apunta cómo se identifica quien lo recoge (RD 1457/1986, art. 14.7.3).")
        if acredita == "documento":
            identificacion = None
        recoge = _texto(recoge_nombre, "el nombre de quien lo recoge", 120, minimo=2)
        if not recoge:
            raise DatoNoValido("Escribe quién recoge el coche.")
        firma = leer_firma(firma_base64 or "")
        dep = pt.deposito(conn, orden_id)
        c = conn.execute("SELECT nombre, apellidos FROM cliente WHERE id = ?", (o["cliente_id"],)).fetchone()
        cliente = " ".join(x for x in (c["nombre"], c["apellidos"]) if x)
        coche = dict(conn.execute("SELECT marca, modelo, matricula FROM vehiculo WHERE id = ?",
                                  (o["vehiculo_id"],)).fetchone())
        trabajos = [dict(f) for f in conn.execute(
            "SELECT tipo, descripcion, cantidad, mano_obra_decimas, precio_unit_cent, precio_cent FROM orden_trabajo"
            " WHERE orden_id = ? AND estado = 'aceptado' ORDER BY id", (orden_id,))]
        taller = dict(conn.execute("SELECT nombre, nif FROM centro").fetchone())
        cuando = momento.isoformat(timespec="seconds")
        doc = componer_entrega(dict(o), coche, cliente, dep, acredita, identificacion, recoge, bool(autorizado), sin,
                               trabajos, cuando, pt._persona(conn, persona_id), taller, conn.execute(
                                   "SELECT 1 FROM recepcion WHERE orden_id = ? AND firmado_en IS NOT NULL",
                                   (orden_id,)).fetchone() is not None)
        conn.execute(
            "INSERT INTO orden_entrega (orden_id, sin_reparar, acredita, deposito_numero, identificacion,"
            " recoge_nombre, recoge_autorizado, documento, documento_sha256, firma_png, firma_sha256, entregado_en,"
            " persona_id)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (orden_id, int(sin), acredita, dep["numero"] if acredita == "documento" else None, identificacion, recoge,
             int(bool(autorizado)), doc, huella(doc.encode("utf-8")), firma, huella(firma), cuando, persona_id))
        _apunta(conn, orden_id, o["estado"], "entregado", persona_id, cuando,
                "Entregado sin reparar" if sin else f"Recoge {recoge}")
        if not sin:  # T9 (TA13): la garantía de la reparación, con el plazo que tenga apuntado el taller
            from . import garantia_taller
            garantia_taller.fijar(conn, orden_id, cuando)


def verificar_entrega(conn: sqlite3.Connection, orden_id: int) -> bool:
    e = conn.execute("SELECT * FROM orden_entrega WHERE orden_id = ?", (orden_id,)).fetchone()
    return bool(e) and huella(e["documento"].encode("utf-8")) == e["documento_sha256"] \
        and huella(e["firma_png"]) == e["firma_sha256"]


def documento_entrega(conn: sqlite3.Connection, orden_id: int) -> dict:
    e = conn.execute("SELECT * FROM orden_entrega WHERE orden_id = ?", (orden_id,)).fetchone()
    if not e:
        raise NoEncontrado("Este coche todavía no se ha entregado.")
    return {"tipo": "entrega", "numero": _orden(conn, orden_id)["numero"], "orden": _orden(conn, orden_id)["numero"],
            "documento": e["documento"], "documento_sha256": e["documento_sha256"],
            "firma_cliente": "data:image/png;base64," + base64.b64encode(e["firma_png"]).decode(),
            "firmado_en": e["entregado_en"], "integro": verificar_entrega(conn, orden_id)}


# --- La orden entera para la tablet ---------------------------------------------------------------------------------

def ver(conn: sqlite3.Connection, orden_id: int, dia=None, con_costes: bool = False) -> dict:
    """La orden: coche, cliente, estado con su historia, trabajos por estado, documentos, pasos y la entrega. Con
    `con_costes` (el jefe de taller), los recambios llevan su factura, su coste y su margen (T8)."""
    from . import factura_taller, garantia_taller, ocultas_taller, recambios_taller, siniestro_taller
    ahora = dia if isinstance(dia, datetime) else None
    dia = dia.date() if isinstance(dia, datetime) else (dia or datetime.now().date())
    ahora = ahora or (datetime.now() if dia == datetime.now().date() else datetime.combine(dia, datetime.min.time()))
    o = dict(_orden(conn, orden_id))
    o["estado_texto"] = vehiculos.ESTADOS_ORDEN[o["estado"]]
    v = dict(conn.execute("SELECT id, matricula, bastidor, marca, modelo, combustible FROM vehiculo WHERE id = ?",
                          (o["vehiculo_id"],)).fetchone())
    v["descripcion"] = vehiculos.describe(v)
    cl = dict(conn.execute("SELECT id, nombre, apellidos, telefono FROM cliente WHERE id = ?",
                           (o["cliente_id"],)).fetchone())
    historia = [dict(f) for f in conn.execute(
        "SELECT e.desde, e.hasta, e.momento, e.nota, p.nombre AS quien FROM orden_estado e JOIN persona p"
        " ON p.id = e.persona_id WHERE e.orden_id = ? ORDER BY e.id", (orden_id,))]
    for x in historia:
        x["desde_texto"] = vehiculos.ESTADOS_ORDEN.get(x["desde"], x["desde"])
        x["hasta_texto"] = vehiculos.ESTADOS_ORDEN[x["hasta"]]
    trabajos = [dict(f) for f in conn.execute(
        "SELECT id, tipo, descripcion, cantidad, mano_obra_decimas, precio_unit_cent, precio_cent, estado, rechazo,"
        " terminado_en FROM orden_trabajo WHERE orden_id = ? ORDER BY id", (orden_id,))]
    entregable, motivo_entrega, sin_reparar = puede_entregarse(conn, orden_id, dia)
    trabajar, motivo_trabajar = pt.puede_trabajar(conn, orden_id)
    e = conn.execute("SELECT sin_reparar, acredita, deposito_numero, identificacion, recoge_nombre, recoge_autorizado,"
                     " entregado_en FROM orden_entrega WHERE orden_id = ?", (orden_id,)).fetchone()
    r = conn.execute("SELECT firmado_en FROM recepcion WHERE orden_id = ?", (orden_id,)).fetchone()
    return {
        "orden": o, "vehiculo": v, "cliente": cl, "historia": historia, "trabajos": trabajos,
        "aceptado_cent": sum(t["precio_cent"] for t in trabajos if t["estado"] == "aceptado"),
        # T16 (F6 de la auditoría): la mano de obra aceptada que nadie ha dado por terminada. «Está listo» la avisa y
        # pide confirmación (no bloquea: el jefe de taller puede haberla hecho sin el reloj).
        "sin_terminar": [t["descripcion"] for t in trabajos if t["estado"] == "aceptado" and t["tipo"] == "mano_obra"
                         and not t["terminado_en"]],
        "recepcion_firmada": bool(r and r["firmado_en"]), "con_recepcion": bool(r),
        "puede_trabajar": trabajar, "motivo_trabajar": motivo_trabajar,
        "deposito": pt.deposito(conn, orden_id),
        "puede_entregarse": entregable, "motivo_entrega": motivo_entrega, "sin_reparar": sin_reparar,
        "pasos": [] if o["estado"] in vehiculos.ORDEN_CERRADA else pasos(conn, orden_id),
        "entrega": dict(e) if e else None, "acredita": ACREDITA,
        "rechazados_antes": len(pt.rechazados_antes(conn, orden_id)),
        # T6: quién lo lleva, con quién puede llevarlo y su historia, y las fotos (las del trabajo se añaden aquí)
        "responsable": _responsable(conn, o["responsable_id"]),
        "pueden_llevarlo": tablero_taller.quien_puede_llevar(conn),
        "historia_responsable": tablero_taller.historia_responsable(conn, orden_id),
        "fotos": tablero_taller.fotos(conn, orden_id),
        "fotos_trabajo_ahora": o["estado"] in tablero_taller.CON_FOTOS_TRABAJO,
        # T8: cada pieza con su pedido, de dónde sale y (para el jefe de taller) su margen
        "recambios": recambios_taller.de_orden(conn, orden_id, con_costes, dia),
        # T9: averías ocultas (art. 14.6), garantía de esta reparación y de las anteriores, y días de estancia
        "ocultas": ocultas_taller.de_orden(conn, orden_id, ahora),
        "garantia": garantia_taller.garantia(conn, orden_id),
        "en_garantia": garantia_taller.de_orden(conn, orden_id),
        "trabajos_garantia": {str(k): v for k, v in garantia_taller.trabajos_en_garantia(conn, orden_id).items()},
        "estancia": garantia_taller.estancia(conn, orden_id, dia),
        # T10: lo que tiene que constar en la factura (art. 16.6), piezas con más garantía (16.2) y el origen de cada
        # repuesto (9.6)
        "ocultas_para_factura": ocultas_taller.para_factura(conn, orden_id),
        "piezas_garantia": {str(k): v for k, v in garantia_taller.piezas_con_plazo(conn, orden_id).items()},
        "plazo_garantia": dict(zip(("de", "meses", "dias", "km"), garantia_taller.plazo_que_aplica(
            conn, bool(conn.execute("SELECT industrial FROM vehiculo WHERE id = ?",
                                    (o["vehiculo_id"],)).fetchone()[0])), strict=True)),
        "justificacion_recambios": recambios_taller.justificacion(conn, orden_id, con_costes),
        # T11: la factura del taller (art. 15.1) y las piezas que no son nuevas con su conformidad (9.1)
        "factura": factura_taller.de_orden(conn, orden_id, ahora),
        "procedencias": {str(k): v for k, v in factura_taller.procedencias(conn, orden_id).items()},
        # T12: el siniestro (aseguradora, perito, valoración y reparto con la franquicia), si lo es
        "siniestro": siniestro_taller.de_orden(conn, orden_id, ahora),
    }


def _responsable(conn: sqlite3.Connection, persona_id: int | None) -> dict | None:
    if persona_id is None:
        return None
    return dict(conn.execute("SELECT id, nombre FROM persona WHERE id = ?", (persona_id,)).fetchone())
