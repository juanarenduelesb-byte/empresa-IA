"""Plan de tratamiento por fases (dental) que pasa a presupuesto, aceptado, hecho y pendiente.

Ciclo del plan:
1. **borrador**: se añaden y quitan líneas (servicio, fase, pieza y cara opcionales, precio).
2. **presupuestado**: al presentarlo recibe número (P2027-00001), fecha de validez y total; desde ese momento
   las líneas no se cambian (también lo impide la base). Si hay que cambiar algo, se hace un plan nuevo.
3. **aceptado** (todo o solo algunas líneas) o **rechazado**. No se acepta un presupuesto caducado.
4. **terminado** cuando todas las líneas aceptadas están hechas.

Cada línea: propuesta → aceptada o no_aceptada → hecha. «Pendiente» es lo aceptado que aún no está hecho.
Marcar una línea como hecha puede apuntar también el resultado en el odontograma.
Los importes van en céntimos y cada línea lleva si el servicio estaba exento de IVA al presupuestar (C5 factura).
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

from . import odontograma, visto
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

VALIDEZ_DIAS = 30  # por defecto; cada centro puede presentar con otra validez
MAX_TITULO = 120
MAX_FASES = 20


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _plan(conn: sqlite3.Connection, plan_id: int) -> sqlite3.Row:
    fila = conn.execute("SELECT * FROM plan_tratamiento WHERE id = ?", (plan_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el plan {plan_id}.")
    return fila


def _linea(conn: sqlite3.Connection, linea_id: int) -> sqlite3.Row:
    fila = conn.execute("SELECT * FROM plan_linea WHERE id = ?", (linea_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe la línea {linea_id}.")
    return fila


def crear(conn: sqlite3.Connection, cliente_id: int, persona_id: int, titulo: str) -> int:
    if not isinstance(titulo, str) or not titulo.strip() or len(titulo) > MAX_TITULO:
        raise DatoNoValido(f"El plan necesita un título de hasta {MAX_TITULO} caracteres.")
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    return conn.execute(
        "INSERT INTO plan_tratamiento (cliente_id, titulo, creado_por, creado) VALUES (?, ?, ?, ?)",
        (cliente_id, titulo.strip(), persona_id, _ahora()),
    ).lastrowid


def anadir_linea(
    conn: sqlite3.Connection,
    plan_id: int,
    servicio_id: int,
    fase: int = 1,
    pieza: int | None = None,
    cara: str | None = None,
    precio_cent: int | None = None,
) -> int:
    plan = _plan(conn, plan_id)
    if plan["estado"] != "borrador":
        raise DatoNoValido("Este plan ya está presentado: no se cambia. Haz un plan nuevo.")
    if isinstance(fase, bool) or not isinstance(fase, int) or not 1 <= fase <= MAX_FASES:
        raise DatoNoValido(f"La fase va de 1 a {MAX_FASES}.")
    servicio = conn.execute("SELECT * FROM servicio WHERE id = ? AND activo = 1", (servicio_id,)).fetchone()
    if not servicio:
        raise NoEncontrado(f"No existe el servicio {servicio_id} o está dado de baja.")
    cara = (cara or "").upper()
    if pieza is not None:
        if not odontograma.es_pieza(pieza):
            raise DatoNoValido(f"«{pieza}» no es una pieza FDI.")
        if cara and cara not in odontograma.CARAS:
            raise DatoNoValido(f"Cara desconocida: «{cara}».")
    elif cara:
        raise DatoNoValido("Para indicar la cara hace falta la pieza.")
    if precio_cent is None:
        precio_cent = servicio["precio_cent"]
    if isinstance(precio_cent, bool) or not isinstance(precio_cent, int) or precio_cent < 0:
        raise DatoNoValido("El precio tiene que ser un número de céntimos positivo o cero.")
    descripcion = servicio["nombre"]
    if pieza is not None:
        descripcion += f" · pieza {pieza}" + (f" ({odontograma.nombre_cara(pieza, cara)})" if cara else "")
    return conn.execute(
        "INSERT INTO plan_linea (plan_id, fase, servicio_id, descripcion, pieza, cara, precio_cent, exento_iva)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (plan_id, fase, servicio_id, descripcion, pieza, cara, precio_cent, servicio["exento_iva"]),
    ).lastrowid


def quitar_linea(conn: sqlite3.Connection, linea_id: int) -> None:
    linea = _linea(conn, linea_id)
    if _plan(conn, linea["plan_id"])["estado"] != "borrador":
        raise DatoNoValido("Este plan ya está presentado: no se cambia. Haz un plan nuevo.")
    conn.execute("DELETE FROM plan_linea WHERE id = ?", (linea_id,))


def _siguiente_numero(conn: sqlite3.Connection, anio: int) -> str:
    fila = conn.execute(
        "SELECT MAX(CAST(substr(presupuesto_numero, 7) AS INTEGER)) AS n FROM plan_tratamiento"
        " WHERE presupuesto_numero LIKE ?", (f"P{anio}-%",)).fetchone()
    return f"P{anio}-{(fila['n'] or 0) + 1:05d}"


def presentar(
    conn: sqlite3.Connection, plan_id: int, persona_id: int, dia: str | None = None, validez_dias: int = VALIDEZ_DIAS,
    huella_vista: str | None = None,
) -> str:
    """Convierte el borrador en presupuesto con número, validez y total. Devuelve el número."""
    if isinstance(validez_dias, bool) or not isinstance(validez_dias, int) or not 1 <= validez_dias <= 365:
        raise DatoNoValido("La validez del presupuesto va de 1 a 365 días.")
    try:
        d = date.fromisoformat(dia) if dia else date.today()
    except ValueError:
        raise DatoNoValido("El día va en formato AAAA-MM-DD.") from None
    with transaccion(conn):
        plan = _plan(conn, plan_id)
        if plan["estado"] != "borrador":
            raise DatoNoValido("Este plan ya está presentado.")
        visto.comprobar(huella_vista, ver(conn, plan_id)["huella"], "este plan", "crear el presupuesto")
        total = conn.execute("SELECT COUNT(*) AS n, IFNULL(SUM(precio_cent), 0) AS t FROM plan_linea"
                             " WHERE plan_id = ?", (plan_id,)).fetchone()
        if total["n"] == 0:
            raise DatoNoValido("Un presupuesto necesita al menos una línea.")
        numero = _siguiente_numero(conn, d.year)
        conn.execute(
            "UPDATE plan_tratamiento SET estado = 'presupuestado', presupuesto_numero = ?, presupuestado_en = ?,"
            " valido_hasta = ?, total_cent = ?, decidido_por = NULL WHERE id = ?",
            (numero, d.isoformat(), (d + timedelta(days=validez_dias)).isoformat(), total["t"], plan_id),
        )
    return numero


def decidir(
    conn: sqlite3.Connection, plan_id: int, persona_id: int, aceptadas: list[int] | None = None,
    dia: str | None = None,
) -> str:
    """El cliente acepta todo (`aceptadas=None`), una parte (lista de líneas) o nada (`[]` = rechazado).

    Devuelve el estado final del plan. La aceptación la registra quien atiende; si hace falta la firma del
    cliente, va en un consentimiento aparte.
    """
    try:
        d = date.fromisoformat(dia) if dia else date.today()
    except ValueError:
        raise DatoNoValido("El día va en formato AAAA-MM-DD.") from None
    with transaccion(conn):
        plan = _plan(conn, plan_id)
        if plan["estado"] != "presupuestado":
            raise DatoNoValido("Solo se acepta o rechaza un presupuesto presentado y sin decidir.")
        if (aceptadas is None or aceptadas) and d.isoformat() > plan["valido_hasta"]:
            raise DatoNoValido(f"El presupuesto caducó el {plan['valido_hasta']}. Haz uno nuevo.")
        lineas = {f["id"] for f in conn.execute("SELECT id FROM plan_linea WHERE plan_id = ?", (plan_id,))}
        elegidas = lineas if aceptadas is None else set(aceptadas)
        ajenas = elegidas - lineas
        if ajenas:
            raise DatoNoValido(f"Esas líneas no son de este plan: {sorted(ajenas)}.")
        for linea_id in lineas:
            conn.execute("UPDATE plan_linea SET estado = ? WHERE id = ?",
                         ("aceptada" if linea_id in elegidas else "no_aceptada", linea_id))
        estado = "aceptado" if elegidas else "rechazado"
        conn.execute("UPDATE plan_tratamiento SET estado = ?, decidido_en = ?, decidido_por = ? WHERE id = ?",
                     (estado, d.isoformat(), persona_id, plan_id))
    return estado


def marcar_hecha(
    conn: sqlite3.Connection,
    linea_id: int,
    persona_id: int,
    cita_id: int | None = None,
    estado_odontograma: str | None = None,
    momento: str | None = None,
) -> str:
    """Marca hecha una línea aceptada. Si se indica, apunta el resultado en el odontograma de su pieza y cara.

    Devuelve el estado del plan (pasa a «terminado» cuando no queda nada pendiente).
    """
    momento = momento or _ahora()
    with transaccion(conn):
        linea = _linea(conn, linea_id)
        plan = _plan(conn, linea["plan_id"])
        if linea["estado"] == "hecha":
            raise DatoNoValido("Esa línea ya está hecha.")
        if linea["estado"] != "aceptada" or plan["estado"] != "aceptado":
            raise DatoNoValido("Solo se marca como hecho lo que el cliente ha aceptado.")
        if cita_id is not None:
            cita = conn.execute("SELECT cliente_id, estado FROM cita WHERE id = ?", (cita_id,)).fetchone()
            if not cita:
                raise NoEncontrado(f"No existe la cita {cita_id}.")
            if cita["cliente_id"] != plan["cliente_id"]:
                raise DatoNoValido("La cita es de otro cliente.")
            if cita["estado"] == "anulada":
                raise DatoNoValido("La cita está anulada.")
        else:  # la de hoy de ese mismo servicio, si la hay: así no se cobran la cita y el tratamiento por separado
            suya = conn.execute(
                "SELECT c.id FROM cita c WHERE c.cliente_id = ? AND c.servicio_id = ? AND substr(c.inicio, 1, 10) = ?"
                " AND c.estado NOT IN ('anulada', 'no_vino') AND NOT EXISTS (SELECT 1 FROM plan_linea p WHERE"
                " p.cita_id ="
                " c.id) ORDER BY c.inicio LIMIT 1",
                (plan["cliente_id"], linea["servicio_id"], momento[:10])).fetchone()
            cita_id = suya["id"] if suya else None
        if estado_odontograma is not None:
            if linea["pieza"] is None:
                raise DatoNoValido("Esta línea no tiene pieza: no se puede anotar en el odontograma.")
            caras = [linea["cara"]]
            if not linea["cara"] and estado_odontograma in odontograma.ESTADOS_CARA \
                    and estado_odontograma not in odontograma.ESTADOS_PIEZA:
                # Un empaste de varias caras es una sola línea sin cara: se anota en las que tenían caries.
                en_boca = odontograma.actual(conn, plan["cliente_id"]).get(linea["pieza"], {"caras": {}})
                caras = [c for c, e in en_boca["caras"].items() if e == "caries"]
                if not caras:
                    raise DatoNoValido("En esa pieza no hay ninguna cara con caries: anota el empaste en el"
                                       " odontograma, en su cara.")
            for cara in caras:
                odontograma.anotar(conn, plan["cliente_id"], persona_id, linea["pieza"], estado_odontograma,
                                   cara=cara, plan_linea_id=linea_id, momento=momento)
        conn.execute("UPDATE plan_linea SET estado = 'hecha', hecha_en = ?, hecha_por = ?, cita_id = ? WHERE id = ?",
                     (momento, persona_id, cita_id, linea_id))
        queda = conn.execute("SELECT 1 FROM plan_linea WHERE plan_id = ? AND estado = 'aceptada'",
                             (plan["id"],)).fetchone()
        estado = "aceptado" if queda else "terminado"
        conn.execute("UPDATE plan_tratamiento SET estado = ? WHERE id = ?", (estado, plan["id"]))
    return estado


def _firman_otros(conn: sqlite3.Connection, cliente_id: int) -> bool:
    """El paciente tiene menos de 16 años según su ficha: no firma él."""
    from . import consentimientos

    nacido = conn.execute("SELECT fecha_nacimiento FROM cliente WHERE id = ?", (cliente_id,)).fetchone()[0]
    anos = consentimientos.edad(nacido, date.today())
    return anos is not None and anos < consentimientos.EDAD_PROPIA


def ver(conn: sqlite3.Connection, plan_id: int) -> dict:
    """Plan con sus líneas por fase y las sumas: total, aceptado, hecho y pendiente (y exento o no de IVA)."""
    plan = dict(_plan(conn, plan_id))
    lineas = [dict(f) for f in conn.execute(
        "SELECT l.*, p.nombre AS hecha_por_nombre FROM plan_linea l LEFT JOIN persona p ON p.id = l.hecha_por"
        " WHERE l.plan_id = ? ORDER BY l.fase, l.id", (plan_id,))]
    sumas = {"total": 0, "aceptado": 0, "hecho": 0, "pendiente": 0, "exento_iva": 0, "con_iva": 0}
    for ln in lineas:
        ln["exento_iva"] = bool(ln["exento_iva"])
        sumas["total"] += ln["precio_cent"]
        sumas["exento_iva" if ln["exento_iva"] else "con_iva"] += ln["precio_cent"]
        if ln["estado"] in ("aceptada", "hecha"):
            sumas["aceptado"] += ln["precio_cent"]
        if ln["estado"] == "hecha":
            sumas["hecho"] += ln["precio_cent"]
        if ln["estado"] == "aceptada":
            sumas["pendiente"] += ln["precio_cent"]
    fases = sorted({ln["fase"] for ln in lineas})
    firmado = conn.execute("SELECT a.firmado_en, p.nombre AS persona FROM presupuesto_aceptacion a"
                           " JOIN persona p ON p.id = a.persona_id WHERE a.plan_id = ?", (plan_id,)).fetchone()
    return {**plan, "lineas": lineas, "fases": fases, "sumas_cent": sumas,
            "huella": visto.huella([[ln[k] for k in ("id", "fase", "servicio_id", "pieza", "cara", "descripcion",
                                               "precio_cent")] for ln in lineas]),
            "firmado": dict(firmado) if firmado else None, "firman_otros": _firman_otros(conn, plan["cliente_id"]),
            "aviso": "Presupuesto orientativo. No es factura."}


def de_cliente(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT pt.id, pt.titulo, pt.estado, pt.presupuesto_numero, pt.presupuestado_en, pt.valido_hasta,"
        " pt.total_cent, pt.creado,"
        " (SELECT IFNULL(SUM(precio_cent), 0) FROM plan_linea WHERE plan_id = pt.id AND estado = 'aceptada')"
        "   AS pendiente_cent,"
        " (SELECT IFNULL(SUM(precio_cent), 0) FROM plan_linea WHERE plan_id = pt.id AND estado = 'hecha')"
        "   AS hecho_cent,"
        " (SELECT COUNT(*) FROM plan_linea WHERE plan_id = pt.id) AS lineas,"
        " (SELECT firmado_en FROM presupuesto_aceptacion WHERE plan_id = pt.id) AS firmado_en"
        " FROM plan_tratamiento pt WHERE pt.cliente_id = ? ORDER BY pt.id DESC", (cliente_id,))]


# --- Del odontograma al plan, firma de aceptación y lo hecho y pendiente (B5) ---

def desde_odontograma(conn: sqlite3.Connection, plan_id: int, propuestas: dict) -> int:
    """Añade al borrador un tratamiento por cada hallazgo del odontograma que lo pide (caries → empaste).

    `propuestas`: {hallazgo: {"servicio": nombre, "fase": n}} (del perfil del sector). Una línea por pieza y
    servicio: varias caras con caries en la misma pieza son un solo empaste. No repite lo que ya está en este
    plan ni lo que el paciente tiene propuesto o pendiente en otro. Devuelve cuántas líneas ha añadido.
    """
    plan = _plan(conn, plan_id)
    if plan["estado"] != "borrador":
        raise DatoNoValido("Este plan ya está presentado: no se cambia. Haz un plan nuevo.")
    servicios = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM servicio WHERE activo = 1")}
    ya = {(f["servicio_id"], f["pieza"]) for f in conn.execute(
        "SELECT l.servicio_id, l.pieza FROM plan_linea l JOIN plan_tratamiento p ON p.id = l.plan_id"
        " WHERE p.cliente_id = ? AND (l.plan_id = ? OR l.estado IN ('propuesta', 'aceptada'))"
        " AND p.estado NOT IN ('rechazado', 'terminado')", (plan["cliente_id"], plan_id))}
    porpieza: dict[tuple[int, int], dict] = {}
    for pieza, datos in sorted(odontograma.actual(conn, plan["cliente_id"]).items()):
        hallazgos = [(datos["estado"], "")] if datos["estado"] else []
        if datos["estado"] != "extraer":  # la que se va a extraer no se empasta
            hallazgos += [(estado, cara) for cara, estado in datos["caras"].items()]
        for estado, cara in hallazgos:
            propuesta = propuestas.get(estado)
            if not propuesta:
                continue
            servicio_id = servicios.get(propuesta["servicio"])
            if servicio_id is None or (servicio_id, pieza) in ya:
                continue
            clave = (servicio_id, pieza)
            if clave in porpieza:
                porpieza[clave]["caras"].append(cara)
            else:
                porpieza[clave] = {"fase": propuesta.get("fase", 1), "caras": [cara]}
            if not propuesta.get("con_cara"):
                porpieza[clave]["caras"] = [""]
    with transaccion(conn):
        for (servicio_id, pieza), x in sorted(porpieza.items(), key=lambda kv: (kv[1]["fase"], kv[0][1])):
            caras = [c for c in x["caras"] if c]
            anadir_linea(conn, plan_id, servicio_id, fase=x["fase"], pieza=pieza,
                         cara=caras[0] if len(caras) == 1 else None)
    return len(porpieza)


def componer_aceptacion(centro: dict, cliente: dict, plan: dict, aceptadas: set[int], firmado_en: str) -> str:
    """El documento exacto que firma el paciente al aceptar. Cambiar una coma cambia la huella."""
    def eur(c: int) -> str:
        entero, cent = divmod(c, 100)
        return f"{entero:,}".replace(",", ".") + f",{cent:02d} €"

    lineas = [
        centro["nombre"] + (f" · NIF {centro['nif']}" if centro.get("nif") else ""),
        f"ACEPTACIÓN DEL PRESUPUESTO {plan['presupuesto_numero']} · {plan['titulo']}",
        f"Presentado el {_dia(plan['presupuestado_en'])}, válido hasta el {_dia(plan['valido_hasta'])}.",
        "",
        f"Paciente: {' '.join(x for x in (cliente['nombre'], cliente.get('apellidos')) if x)} (ficha {cliente['id']})",
        *([f"Paciente menor de edad. Firma en su nombre: {r['nombre']} ({r['relacion'].lower()})."]
          if (r := cliente.get("representante")) else []),
        "",
        "Acepta:",
    ]
    total = 0
    for ln in plan["lineas"]:
        if ln["id"] in aceptadas:
            lineas.append(f"  · Fase {ln['fase']}: {ln['descripcion']} — {eur(ln['precio_cent'])}")
            total += ln["precio_cent"]
    no = [ln for ln in plan["lineas"] if ln["id"] not in aceptadas]
    if no:
        lineas += ["", "No acepta por ahora:"]
        lineas += [f"  · Fase {ln['fase']}: {ln['descripcion']} — {eur(ln['precio_cent'])}" for ln in no]
    lineas += ["", f"Importe aceptado: {eur(total)} (de {eur(plan['total_cent'])} presupuestados).",
               "Presupuesto orientativo. No es factura. Cada tratamiento se factura al hacerlo.",
               "", f"Firmado en el centro el {_dia(firmado_en[:10])} a las {firmado_en[11:19]}."]
    return "\n".join(lineas)


def _dia(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def aceptar_firmado(
    conn: sqlite3.Connection, plan_id: int, persona_id: int, aceptadas: list[int] | None, firma_base64: str,
    momento: datetime | None = None, representante: dict | None = None,
) -> str:
    """El paciente acepta todo (`None`) o una parte y firma en la tablet. Todo o nada: decide el plan y guarda
    el documento firmado con sus huellas. Devuelve el estado del plan.

    `representante` ({nombre, relacion}): quien firma por un menor de 16 años; sin él, no se guarda (misma edad que
    en los consentimientos, propuesta para el abogado)."""
    from . import consentimientos

    firma = consentimientos.leer_firma(firma_base64)
    momento_txt = (momento or datetime.now()).isoformat(timespec="seconds")
    with transaccion(conn):
        if aceptadas is not None and not aceptadas:
            raise DatoNoValido("Para firmar la aceptación, el paciente acepta al menos un tratamiento.")
        estado = decidir(conn, plan_id, persona_id, aceptadas=aceptadas, dia=momento_txt[:10])
        plan = ver(conn, plan_id)
        elegidas = {ln["id"] for ln in plan["lineas"] if ln["estado"] == "aceptada"}
        centro = dict(conn.execute("SELECT nombre, nif FROM centro").fetchone())
        cliente = dict(conn.execute("SELECT id, nombre, apellidos, fecha_nacimiento FROM cliente WHERE id = ?",
                                    (plan["cliente_id"],)).fetchone())
        anos = consentimientos.edad(cliente["fecha_nacimiento"], date.fromisoformat(momento_txt[:10]))
        if representante is not None:
            representante = {c: " ".join(str(representante.get(c) or "").split()) for c in ("nombre", "relacion")}
            if len(representante["nombre"]) < 3 or not representante["relacion"]:
                raise DatoNoValido("Escribe el nombre y apellidos de quien firma y qué es del paciente.")
            if anos is None or anos >= 18:
                raise DatoNoValido("Según su ficha, el paciente no es menor: firma el paciente.")
        elif anos is not None and anos < consentimientos.EDAD_PROPIA:
            raise DatoNoValido(f"Según su ficha, {cliente['nombre']} tiene {anos} años: firma por él o ella su madre,"
                               " su padre o su tutor.")
        cliente["representante"] = representante
        documento = componer_aceptacion(centro, cliente, plan, elegidas, momento_txt)
        conn.execute(
            "INSERT INTO presupuesto_aceptacion (plan_id, documento, documento_sha256, firma_png, firma_sha256,"
            " firmado_en, persona_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (plan_id, documento, consentimientos.huella(documento.encode("utf-8")), firma,
             consentimientos.huella(firma), momento_txt, persona_id))
    return estado


def aceptacion(conn: sqlite3.Connection, plan_id: int) -> dict | None:
    """La aceptación firmada (con la firma como imagen y la comprobación de las huellas), o None."""
    import base64

    from . import consentimientos

    fila = conn.execute(
        "SELECT a.*, p.nombre AS persona FROM presupuesto_aceptacion a JOIN persona p ON p.id = a.persona_id"
        " WHERE a.plan_id = ?", (plan_id,)).fetchone()
    if not fila:
        return None
    datos = dict(fila)
    firma = datos.pop("firma_png")
    datos["firma"] = "data:image/png;base64," + base64.b64encode(firma).decode("ascii")
    datos["integro"] = (consentimientos.huella(datos["documento"].encode("utf-8")) == datos["documento_sha256"]
                        and consentimientos.huella(firma) == datos["firma_sha256"])
    return datos


def documento(conn: sqlite3.Connection, plan_id: int) -> dict:
    """Todo lo que lleva el presupuesto imprimible: centro, paciente, plan con sus líneas y la aceptación."""
    plan = ver(conn, plan_id)
    if plan["estado"] == "borrador":
        raise DatoNoValido("Un borrador todavía no es un presupuesto: preséntalo primero.")
    centro = dict(conn.execute("SELECT nombre, nif, direccion, telefono FROM centro").fetchone())
    cliente = dict(conn.execute(
        "SELECT id, nombre, apellidos, telefono, email FROM cliente WHERE id = ?", (plan["cliente_id"],)).fetchone())
    autor = conn.execute("SELECT nombre FROM persona WHERE id = ?", (plan["creado_por"],)).fetchone()
    return {**plan, "centro": centro, "cliente": cliente, "profesional": autor["nombre"] if autor else None,
            "aceptacion": aceptacion(conn, plan_id)}


def tratamientos(conn: sqlite3.Connection, cliente_id: int) -> dict:
    """Lo pendiente (aceptado sin hacer) y lo hecho del paciente, de todos sus planes, con las sumas."""
    filas = [dict(f) for f in conn.execute(
        "SELECT l.id, l.plan_id, l.fase, l.descripcion, l.pieza, l.cara, l.precio_cent, l.exento_iva, l.estado,"
        " l.hecha_en, l.cita_id, l.servicio_id, pe.nombre AS hecha_por, pt.titulo AS plan, pt.presupuesto_numero,"
        " (SELECT t.numero FROM linea_ticket lt JOIN ticket t ON t.id = lt.ticket_id"
        "   WHERE lt.plan_linea_id = l.id AND t.anulado = 0) AS cobrado_ticket,"
        " (SELECT t.id FROM linea_ticket lt JOIN ticket t ON t.id = lt.ticket_id"
        "   WHERE lt.plan_linea_id = l.id AND t.anulado = 0) AS cobrado_ticket_id,"
        " (SELECT lt.total_cent FROM linea_ticket lt JOIN ticket t ON t.id = lt.ticket_id"
        "   WHERE lt.plan_linea_id = l.id AND t.anulado = 0) AS cobrado_cent"
        " FROM plan_linea l JOIN plan_tratamiento pt ON pt.id = l.plan_id"
        " LEFT JOIN persona pe ON pe.id = l.hecha_por"
        " WHERE pt.cliente_id = ? AND l.estado IN ('aceptada', 'hecha')"
        " ORDER BY l.estado = 'hecha', l.hecha_en DESC, pt.id, l.fase, l.id", (cliente_id,))]
    for f in filas:
        f["exento_iva"] = bool(f["exento_iva"])
    pendientes = [f for f in filas if f["estado"] == "aceptada"]
    hechos = [f for f in filas if f["estado"] == "hecha"]
    sin_cobrar = [f for f in hechos if not f["cobrado_ticket"]]
    return {"pendientes": pendientes, "hechos": hechos,
            "pendiente_cent": sum(f["precio_cent"] for f in pendientes),
            "hecho_cent": sum(f["precio_cent"] for f in hechos),
            # Lo hecho que aún no ha pasado por caja (idea 4 del 04/12): se cobra desde la ficha con un toque.
            "hecho_sin_cobrar": [f["id"] for f in sin_cobrar],
            "hecho_sin_cobrar_cent": sum(f["precio_cent"] for f in sin_cobrar),
            "cobrado_cent": sum(f["cobrado_cent"] for f in filas if f["cobrado_ticket"])}
