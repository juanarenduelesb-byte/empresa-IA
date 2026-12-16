"""Reformas (R7, RE14): subcontratas por obra, con su presupuesto aceptado, sus facturas y su peso en el coste real.

**Qué es** (RE14 de servicios/oficios/TERMINADO.md; Menfis y Midex lo tienen, ver allí): a quién encarga la empresa una
parte de la obra, qué partidas de lo aceptado hace, cuánto se le aceptó (su presupuesto, sin IVA) y cuándo empieza.
Sus facturas son las de «Coste real» (R5, `coste_obra.apuntar_gasto`) apuntadas a la subcontrata: cuentan en el coste
real como antes. De cada subcontrata se ve lo aceptado, lo facturado y lo que falta por facturar, lo que se cobra al
cliente por sus partidas (el margen) y su peso en el coste real de la obra. Con lo que falta por facturar se ve el
**coste comprometido** (el real más lo que ya está aceptado y no ha llegado), que avisa antes de pasarse.

**Lo que pide la ley** (Ley 32/2006, reguladora de la subcontratación en el sector de la construcción, y su reglamento,
RD 1109/2007; leídos en el BOE el 16/12/2026 y copiados en servicios/oficios/reformas/normativa.md). La ley vale para
la subcontratación de trabajos en obras de construcción, también la rehabilitación, la reparación, el mantenimiento y
la pintura (art. 2). Aquí el programa **avisa y no decide**; si una reforma pequeña en una vivienda lleva Libro y REA
lo confirma el abogado (pregunta 21 de docs/21):
- **Nivel** (art. 3.i y 5.2): si la empresa es la contratista (trabaja para el promotor o el particular), su
  subcontrata es de primer nivel. Si es subcontratista de otra constructora (R6, `obra_isp.relacion`): del
  contratista principal, la suya es de segundo; de otro subcontratista, la empresa dice cuál. El tercer subcontratista
  no puede subcontratar (5.2.d): el cuarto nivel solo con la aprobación previa de la dirección facultativa y su causa
  (5.3), que se apunta. Un autónomo no puede subcontratar (5.2.e); un subcontratista que solo pone mano de obra
  tampoco (5.2.f): el programa no lo sabe, lo recuerda.
- **REA** (art. 4.2.b y 7.1): la empresa subcontratista tiene que estar inscrita en el Registro de Empresas
  Acreditadas y quien la contrata, vigilarlo. Con la certificación de inscripción pedida en el mes anterior al inicio,
  quien contrata queda exonerado de la responsabilidad solidaria del art. 7.2 para esa obra (RD 1109/2007, art. 6.3 y
  6.4). Un autónomo sin trabajadores no es «empresa» (art. 3.g): no se le pide; si tiene trabajadores en la obra, se
  apunta como empresa.
- **Libro de Subcontratación** (art. 8.1; RD 1109/2007, arts. 13, 15.2 y 16.2): el contratista anota cada
  subcontratación antes de que empiece, en el Libro habilitado en papel (el programa no lo sustituye: apunta cuándo se
  anotó) y la comunica al coordinador de seguridad y salud y a los representantes de los trabajadores. Si la empresa
  es subcontratista, traslada la información al contratista a través de su comitente (art. 7.1, párrafo segundo).

Solo el dueño y la oficina ven importes; el jefe de obra ve quién hace qué, quién lo dirige y si falta el REA o el
Libro (los necesita en la obra), sin importes, como en R4 y R5. Todo lo apuntado no cambia ni se borra: se anula.
"""

from __future__ import annotations

import calendar
import sqlite3
from datetime import date, datetime

from . import coste_obra, obras
from . import presupuesto_obra as po
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .partes_obra import lineas_aceptadas

FORMAS = {"empresa": "Empresa subcontratista", "autonomo": "Trabajador autónomo (sin trabajadores en la obra)"}
NIVELES = {1: "Primer nivel (su comitente es el contratista)", 2: "Segundo nivel", 3: "Tercer nivel",
           4: "Cuarto nivel, excepcional (Ley 32/2006, art. 5.3)"}
ESTADOS_SUBCONTRATA = ("aceptada", "en_obra", "parada", "terminada")


def _texto(valor, nombre: str, maximo: int, minimo: int = 2) -> str:
    return coste_obra._texto(valor, nombre, maximo, minimo)


def _opcional(valor, nombre: str, maximo: int, minimo: int) -> str | None:
    t = " ".join(str(valor or "").split())
    return _texto(t, nombre, maximo, minimo) if t else None


def _fecha(valor, nombre: str) -> str:
    return coste_obra._fecha(valor, nombre)


def _mes_antes(dia: str) -> str:
    """El mismo día del mes anterior (o su último día si no lo tiene): desde ahí cuenta «el mes anterior»."""
    d = date.fromisoformat(dia)
    año, mes = (d.year, d.month - 1) if d.month > 1 else (d.year - 1, 12)
    return date(año, mes, min(d.day, calendar.monthrange(año, mes)[1])).isoformat()


def _sub(conn: sqlite3.Connection, sub_id: int) -> sqlite3.Row:
    s = conn.execute("SELECT * FROM obra_subcontrata WHERE id = ?", (sub_id,)).fetchone()
    if not s:
        raise NoEncontrado(f"No existe la subcontrata {sub_id}.")
    return s


def obra_de(conn: sqlite3.Connection, sub_id: int) -> int:
    return _sub(conn, sub_id)["obra_id"]


def posicion(conn: sqlite3.Connection, obra_id: int) -> dict:
    """Qué es la empresa en esta obra (Ley 32/2006, art. 3.e y 3.f) y qué nivel tendría su subcontrata (art. 3.i).
    `nivel` None: la empresa es subcontratista de otro subcontratista y dice ella el nivel (3 o 4)."""
    o = coste_obra._obra(conn, obra_id)
    if o["tipo"] != "otra_constructora":
        return {"contratista": True, "nivel": 1,
                "texto": "En esta obra tu empresa es la contratista: sus subcontratas son de primer nivel."}
    f = conn.execute("SELECT relacion FROM obra_isp WHERE obra_id = ? AND aplica = 1 ORDER BY id DESC LIMIT 1",
                     (obra_id,)).fetchone()
    relacion = f["relacion"] if f else None
    if relacion == "promotor":
        return {"contratista": True, "nivel": 1, "texto": "Trabajas para el promotor: eres la contratista y tus "
                "subcontratas son de primer nivel."}
    if relacion == "contratista_principal":
        return {"contratista": False, "nivel": 2, "texto": "Trabajas para el contratista principal: eres primer "
                "subcontratista y tus subcontratas son de segundo nivel (Ley 32/2006, art. 3.f)."}
    return {"contratista": False, "nivel": None, "texto": (
        "Trabajas para otra constructora" + (" como subcontratista de otro subcontratista" if relacion else "")
        + ": di el nivel de tu subcontrata (si tu comitente es el contratista, segundo; si es el primer "
        "subcontratista, tercero). Un tercer subcontratista no puede subcontratar salvo lo excepcional del art. 5.3.")}


def apuntar(conn: sqlite3.Connection, obra_id: int, persona_id: int, datos: dict, hoy: date,
            momento: datetime | None = None) -> int:
    """Apunta una subcontrata de la obra con su presupuesto aceptado y las partidas que hace. No cambia: se anula."""
    momento = momento or datetime.now()
    forma = datos.get("forma")
    if forma not in FORMAS:
        raise DatoNoValido("Di si es una empresa o un trabajador autónomo sin trabajadores en la obra (Ley 32/2006,"
                           " art. 3.f y 3.g).")
    objeto = _texto(datos.get("objeto"), "qué hace en la obra", 200)
    responsable = _texto(datos.get("responsable"), "quién dirige su trabajo en la obra (Ley 32/2006, art. 8.1)", 120)
    nif = _opcional(datos.get("nif"), "el NIF", 20, 5)
    numero = _texto(datos.get("presupuesto_numero"), "el número de su presupuesto", 60, minimo=1)
    pres_fecha = _fecha(datos.get("presupuesto_fecha"), "la fecha de su presupuesto")
    aceptado = _fecha(datos.get("aceptado_el"), "el día en que se le aceptó")
    inicio = _fecha(datos.get("inicio"), "el día en que empieza")
    if aceptado > hoy.isoformat():
        raise DatoNoValido("El día en que se le aceptó no puede ser futuro: se apunta cuando está aceptado.")
    if pres_fecha > aceptado:
        raise DatoNoValido("Su presupuesto no puede ser de después del día en que se aceptó.")
    importe = coste_obra._cent(datos.get("importe_cent"), "el importe aceptado sin IVA", 1, 10000000000)
    lineas = datos.get("lineas") or []
    if not isinstance(lineas, list) or any(isinstance(x, bool) or not isinstance(x, int) for x in lineas):
        raise DatoNoValido("Las partidas no son válidas.")
    nivel = datos.get("nivel")
    nota_exc = _opcional(datos.get("excepcional_nota"), "la causa y la aprobación de la dirección facultativa", 300,
                         10)
    with transaccion(conn):
        o = coste_obra._obra(conn, obra_id)
        if o["estado"] not in ESTADOS_SUBCONTRATA:
            raise DatoNoValido(f"La obra {o['numero']} está {obras.ESTADOS[o['estado']].lower()}: las subcontratas se "
                               "apuntan con la obra aceptada y sin cerrar.")
        pos = posicion(conn, obra_id)
        if pos["nivel"] is not None:
            if nivel not in (None, pos["nivel"]):
                raise DatoNoValido(pos["texto"])
            nivel = pos["nivel"]
        elif nivel not in (2, 3, 4):
            raise DatoNoValido(pos["texto"])
        exc_fecha = None
        if nivel == 4:
            # Ley 32/2006, art. 5.2.d y 5.3: el tercer subcontratista no subcontrata salvo que la dirección
            # facultativa lo apruebe antes y conste la causa en el Libro.
            if not nota_exc:
                raise DatoNoValido("Eres tercer subcontratista: no puedes subcontratar (Ley 32/2006, art. 5.2.d) salvo"
                                   " con la aprobación previa de la dirección facultativa y su causa (art. 5.3). "
                                   "Escríbela.")
            exc_fecha = _fecha(datos.get("excepcional_fecha"), "el día de la aprobación de la dirección facultativa")
            if exc_fecha > inicio:
                raise DatoNoValido("La aprobación de la dirección facultativa tiene que ser previa (Ley 32/2006,"
                                   " art. 5.3).")
        elif nota_exc:
            raise DatoNoValido("La aprobación excepcional de la dirección facultativa solo es para el cuarto nivel"
                               " (Ley 32/2006, art. 5.3).")
        proveedor_id = datos.get("proveedor_id")
        if proveedor_id is not None:
            p = conn.execute("SELECT nombre FROM proveedor WHERE id = ?", (proveedor_id,)).fetchone()
            if not p:
                raise NoEncontrado(f"No existe el proveedor {proveedor_id}.")
            nombre = p["nombre"]
        else:
            nombre = _texto(datos.get("nombre"), "a quién se subcontrata", 120)
        aceptadas = {x["id"] for x in lineas_aceptadas(conn, obra_id)}
        if any(x not in aceptadas for x in lineas):
            raise DatoNoValido("Alguna partida no está en lo aceptado de esta obra.")
        if conn.execute("SELECT 1 FROM obra_subcontrata WHERE obra_id = ? AND nombre = ? AND presupuesto_numero = ?"
                        " AND anulado_por IS NULL", (obra_id, nombre, numero)).fetchone():
            raise DatoNoValido(f"El presupuesto {numero} de {nombre} ya está apuntado en esta obra.")
        sid = conn.execute(
            "INSERT INTO obra_subcontrata (obra_id, proveedor_id, nombre, nif, forma, objeto, responsable, nivel,"
            " excepcional_nota, excepcional_fecha, presupuesto_numero, presupuesto_fecha, importe_cent, aceptado_el,"
            " inicio, persona_id, momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (obra_id, proveedor_id, nombre, nif, forma, objeto, responsable, nivel, nota_exc, exc_fecha, numero,
             pres_fecha, importe, aceptado, inicio, persona_id, momento.isoformat(timespec="seconds"))).lastrowid
        for linea in sorted(set(lineas)):
            conn.execute("INSERT INTO obra_subcontrata_partida (subcontrata_id, linea_id) VALUES (?, ?)", (sid, linea))
        return sid


def apuntar_rea(conn: sqlite3.Connection, sub_id: int, rea_numero, solicitada, hoy: date) -> None:
    """La certificación de inscripción en el REA (Ley 32/2006, art. 4.2.b y 7.1; RD 1109/2007, art. 6.3): una vez."""
    numero = _texto(rea_numero, "el número de inscripción en el REA", 40, minimo=3)
    dia = _fecha(solicitada, "el día en que se pidió la certificación del REA")
    if dia > hoy.isoformat():
        raise DatoNoValido("El día en que se pidió la certificación no puede ser futuro.")
    with transaccion(conn):
        s = _sub(conn, sub_id)
        if s["anulado_por"]:
            raise DatoNoValido("Esa subcontrata está anulada.")
        if s["forma"] == "autonomo":
            raise DatoNoValido("Es un trabajador autónomo sin trabajadores: no es empresa a efectos del REA (Ley "
                               "32/2006, art. 3.g). Si tiene trabajadores en la obra, anúlala y apúntala como empresa.")
        if s["rea_numero"]:
            raise DatoNoValido("La certificación del REA ya está apuntada: no cambia.")
        conn.execute("UPDATE obra_subcontrata SET rea_numero = ?, rea_solicitada = ? WHERE id = ?",
                     (numero, dia, sub_id))


def apuntar_libro(conn: sqlite3.Connection, sub_id: int, fecha, hoy: date) -> None:
    """Cuándo se anotó en el Libro de Subcontratación (RD 1109/2007, art. 15.2) o se comunicó al contratista (Ley
    32/2006, art. 7.1): una vez."""
    dia = _fecha(fecha, "el día de la anotación o la comunicación")
    if dia > hoy.isoformat():
        raise DatoNoValido("El día de la anotación no puede ser futuro.")
    with transaccion(conn):
        s = _sub(conn, sub_id)
        if s["anulado_por"]:
            raise DatoNoValido("Esa subcontrata está anulada.")
        if s["libro_el"]:
            raise DatoNoValido("Ya está apuntado: no cambia.")
        conn.execute("UPDATE obra_subcontrata SET libro_el = ? WHERE id = ?", (dia, sub_id))


def anular(conn: sqlite3.Connection, sub_id: int, persona_id: int, nota: str, momento: datetime | None = None) -> None:
    nota = _texto(nota, "por qué se anula", 300, minimo=3)
    with transaccion(conn):
        s = _sub(conn, sub_id)
        if s["anulado_por"]:
            raise DatoNoValido("Esa subcontrata ya está anulada.")
        if conn.execute("SELECT 1 FROM obra_gasto WHERE subcontrata_id = ? AND anulado_por IS NULL",
                        (sub_id,)).fetchone():
            raise DatoNoValido("La subcontrata tiene facturas vigentes: anúlalas antes en «Coste real».")
        conn.execute("UPDATE obra_subcontrata SET anulado_por = ?, anulado_en = ?, nota_anulacion = ? WHERE id = ?",
                     (persona_id, (momento or datetime.now()).isoformat(timespec="seconds"), nota, sub_id))


# --- Lo que se ve ---------------------------------------------------------------------------------------------------

def _avisos(s: sqlite3.Row, contratista: bool, facturado: int, venta: int | None, hoy: date) -> list[dict]:
    """Avisos de una subcontrata vigente. Los de la ley no bloquean: el abogado confirma si aplican (pregunta 21)."""
    avisos = []
    if s["forma"] == "empresa":
        if not s["rea_numero"]:
            avisos.append({"tipo": "rea", "ley": True, "texto": (
                "Falta la certificación de su inscripción en el REA (Ley 32/2006, art. 4.2.b y 7.1). Pedida en el mes "
                "antes de que empiece, te libra de la responsabilidad solidaria del art. 7.2 en esta obra (RD "
                "1109/2007, art. 6.3 y 6.4).")})
        elif not _mes_antes(s["inicio"]) <= s["rea_solicitada"] <= s["inicio"]:
            avisos.append({"tipo": "rea_plazo", "ley": True, "texto": (
                f"La certificación del REA se pidió el {po._dia(s['rea_solicitada'])}: para librarte de la "
                f"responsabilidad del art. 7.2 tiene que pedirse dentro del mes anterior al inicio "
                f"({po._dia(s['inicio'])}) (RD 1109/2007, art. 6.4).")})
    if not s["libro_el"]:
        if contratista:
            texto = ("Sin anotar en el Libro de Subcontratación: se anota antes de que empiece (RD 1109/2007, art. "
                     "15.2) y se comunica al coordinador de seguridad y salud y a los representantes de los "
                     "trabajadores (art. 16.2).")
        else:
            texto = ("Sin comunicar al contratista: como subcontratista, le trasladas la información a través de tu "
                     "comitente para su Libro de Subcontratación (Ley 32/2006, art. 7.1, párrafo segundo).")
        avisos.append({"tipo": "libro", "ley": True, "texto": texto})
    elif contratista and s["libro_el"] > s["inicio"]:
        avisos.append({"tipo": "libro_tarde", "ley": True, "texto": (
            f"Anotada en el Libro el {po._dia(s['libro_el'])}, después del inicio ({po._dia(s['inicio'])}): el RD "
            "1109/2007, art. 15.2, pide anotarla antes.")})
    if facturado > s["importe_cent"]:
        avisos.append({"tipo": "facturado", "ley": False, "texto": (
            f"Ha facturado {po._eur(facturado)} y se le aceptaron {po._eur(s['importe_cent'])}: "
            f"{po._eur(facturado - s['importe_cent'])} de más.")})
    if venta is not None and s["importe_cent"] > venta:
        avisos.append({"tipo": "margen", "ley": False, "texto": (
            f"Se le aceptaron {po._eur(s['importe_cent'])} por partidas que cobras al cliente por "
            f"{po._eur(venta)}: pierdes {po._eur(s['importe_cent'] - venta)}.")})
    return avisos


def ver(conn: sqlite3.Connection, obra_id: int, hoy: date, con_importes: bool = True) -> dict:
    """Las subcontratas de la obra. `con_importes` False (jefe de obra): quién hace qué y lo de la ley, sin importes."""
    o = coste_obra._obra(conn, obra_id)
    pos = posicion(conn, obra_id)
    aceptadas = {x["id"]: x for x in lineas_aceptadas(conn, obra_id)}
    venta_linea = {f["id"]: f["importe_cent"] for f in conn.execute(
        "SELECT id, importe_cent FROM obra_presupuesto_linea WHERE id IN (SELECT linea_id FROM obra_subcontrata_partida"
        " p JOIN obra_subcontrata s ON s.id = p.subcontrata_id WHERE s.obra_id = ?)", (obra_id,))}
    facturas: dict[int, list[dict]] = {}
    for g in coste_obra.gastos(conn, obra_id):
        if g["subcontrata_id"]:
            facturas.setdefault(g["subcontrata_id"], []).append(g)
    coste = coste_obra.calcular(conn, obra_id) if con_importes else None
    lista, aceptado_total, facturado_total, pendiente_total = [], 0, 0, 0
    for s in conn.execute("SELECT s.*, p.nombre AS apuntado_por FROM obra_subcontrata s JOIN persona p"
                          " ON p.id = s.persona_id WHERE s.obra_id = ? ORDER BY s.inicio, s.id", (obra_id,)):
        ids = [f[0] for f in conn.execute("SELECT linea_id FROM obra_subcontrata_partida WHERE subcontrata_id = ?"
                                          " ORDER BY linea_id", (s["id"],))]
        partidas = [{"id": i, "numero": aceptadas[i]["numero"] if i in aceptadas else None,
                     "codigo": aceptadas[i]["codigo"] if i in aceptadas else None,
                     "descripcion": aceptadas[i]["descripcion"] if i in aceptadas else "(fuera de lo aceptado)"}
                    for i in ids]
        vigente = s["anulado_por"] is None
        fs = [g for g in facturas.get(s["id"], []) if not g["anulado"]]
        facturado = sum(g["importe_cent"] for g in fs)
        venta = sum(venta_linea.get(i, 0) for i in ids) if ids else None
        d = {"id": s["id"], "nombre": s["nombre"], "nif": s["nif"], "forma": s["forma"],
             "forma_texto": FORMAS[s["forma"]], "objeto": s["objeto"], "responsable": s["responsable"],
             "nivel": s["nivel"], "nivel_texto": NIVELES[s["nivel"]], "excepcional_nota": s["excepcional_nota"],
             "excepcional_fecha": s["excepcional_fecha"], "inicio": s["inicio"], "partidas": partidas,
             "rea_numero": s["rea_numero"], "rea_solicitada": s["rea_solicitada"], "libro_el": s["libro_el"],
             "anulado": not vigente, "nota_anulacion": s["nota_anulacion"], "apuntado_por": s["apuntado_por"],
             "momento": s["momento"]}
        avisos = _avisos(s, pos["contratista"], facturado, venta, hoy) if vigente else []
        if con_importes:
            pendiente = max(0, s["importe_cent"] - facturado) if vigente else 0
            d.update({"presupuesto_numero": s["presupuesto_numero"], "presupuesto_fecha": s["presupuesto_fecha"],
                      "aceptado_el": s["aceptado_el"], "importe_cent": s["importe_cent"], "facturado_cent": facturado,
                      "pendiente_cent": pendiente, "venta_cent": venta,
                      "margen_cent": venta - s["importe_cent"] if venta is not None else None,
                      "peso_bp": (facturado * 10000) // coste["real_cent"] if coste["real_cent"] else 0,
                      "facturas": facturas.get(s["id"], [])})
            if vigente:
                aceptado_total += s["importe_cent"]
                facturado_total += facturado
                pendiente_total += pendiente
        else:
            avisos = [a for a in avisos if a["ley"]]
        d["avisos"] = avisos
        lista.append(d)
    r = {"obra": {"id": o["id"], "numero": o["numero"], "nombre": o["nombre"], "estado": o["estado"]},
         "posicion": pos, "subcontratas": lista, "formas": FORMAS, "niveles": NIVELES,
         "puede_apuntar": o["estado"] in ESTADOS_SUBCONTRATA,
         "partidas": [{"id": x["id"], "numero": x["numero"], "codigo": x["codigo"], "descripcion": x["descripcion"]}
                      for x in aceptadas.values()],
         "notas": [] if pos["contratista"] else [
             "Si en esta obra tu empresa solo pone mano de obra (herramientas manuales, también las motorizadas "
             "portátiles), no puede subcontratar (Ley 32/2006, art. 5.2.f)."]}
    if not con_importes:
        return r
    sin_asignar = [g for g in coste_obra.gastos(conn, obra_id)
                   if g["tipo"] == "subcontrata" and not g["subcontrata_id"] and not g["anulado"]]
    parte = next(p for p in coste["partes"] if p["clave"] == "subcontrata")
    comprometido = coste["real_cent"] + pendiente_total
    avisos = []
    if parte["presupuestado_cent"] is not None and aceptado_total > parte["presupuestado_cent"]:
        avisos.append(f"Lo aceptado a subcontratas ({po._eur(aceptado_total)}) pasa de lo presupuestado como "
                      f"subcontrata en el descompuesto ({po._eur(parte['presupuestado_cent'])}).")
    if coste["presupuestado_cent"] and comprometido > coste["presupuestado_cent"]:
        avisos.append(f"Con lo que falta por facturar de las subcontratas, el coste comprometido "
                      f"({po._eur(comprometido)}) pasa de lo presupuestado ({po._eur(coste['presupuestado_cent'])}).")
    r.update({"aceptado_cent": aceptado_total, "facturado_cent": facturado_total, "pendiente_cent": pendiente_total,
              "sin_asignar_cent": sum(g["importe_cent"] for g in sin_asignar), "sin_asignar": sin_asignar,
              "real_cent": coste["real_cent"], "comprometido_cent": comprometido,
              "presupuestado_cent": coste["presupuestado_cent"],
              "presupuestado_subcontrata_cent": parte["presupuestado_cent"],
              "peso_bp": (facturado_total * 10000) // coste["real_cent"] if coste["real_cent"] else 0,
              "avisos": avisos,
              "proveedores": [dict(f) for f in conn.execute(
                  "SELECT id, nombre FROM proveedor WHERE activo = 1 ORDER BY nombre")]})
    return r
