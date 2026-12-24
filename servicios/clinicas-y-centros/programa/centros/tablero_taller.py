"""Taller (T6, TA1 completo): el tablero con todos los coches por estado, quién lleva cada uno y las fotos del trabajo.

**Columnas** (las de la orden, `vehiculos.ESTADOS_ORDEN`): en recepción, esperando aceptación, en el taller,
esperando piezas, listo y entregado. Las anuladas no salen. Los entregados, solo los de los últimos días (por
defecto 7): el tablero es lo que hay hoy en el taller, no el archivo. Dentro de cada columna, primero los que van
con retraso y después el que más lleva en ese estado.

**Cada coche** lleva: matrícula, marca y modelo, cliente, quién lo lleva, desde cuándo está en ese estado, la última
foto (del trabajo si la hay; si no, de la recepción) y sus avisos:
- **Con retraso:** la fecha prevista de entrega ya ha pasado y el coche no está listo. La fecha es la de la orden,
  que al aceptar el presupuesto es la que el presupuesto dice (RD 1457/1986, art. 14.2.f: «La fecha prevista de
  entrega del vehículo ya reparado, a partir de la aceptación del presupuesto»); si no hay presupuesto aceptado, la
  del resguardo de depósito para la reparación (art. 14.7.1.e: «Fecha prevista de entrega, bien del presupuesto
  solicitado, bien del vehículo reparado»), que es la que tiene el cliente por escrito; y si tampoco lo hay, la
  apuntada en la recepción. Sin fecha, no hay retraso que avisar.
- **Presupuesto que vence:** esperando aceptación, hasta qué día vale el presupuesto presentado (art. 14.1: «validez
  mínima de doce días hábiles»; la fecha la calcula `presupuesto_taller.py`) y si ya ha caducado.
- **Sin resguardo:** el coche se queda en el taller y todavía no tiene resguardo de depósito ni presupuesto firmado
  por los dos (art. 14.7: «el taller entregará al usuario un resguardo acreditativo del depósito del vehículo»).
- **Qué pieza espera:** la nota con la que pasó a «esperando piezas».
- **Sin quien lo lleve:** lo llevaba alguien que ya no está en el equipo. Sigue saliendo en el filtro con su nombre.

**Filtros:** quién lo lleva (una persona o «sin nadie»), un texto (matrícula, número de orden, coche o cliente) y
«solo con retraso».

**Quién lo lleva** (`asignar`): un mecánico o el jefe de taller, activo. Recepción y el jefe de taller asignan a
cualquiera; un mecánico solo se queda uno que no lleva nadie o suelta uno suyo (eso lo comprueba `app.py`). Cada
cambio queda en su historia (migración 0037).

**Fotos del trabajo** (`foto_trabajo`): el mecánico fotografía lo que encuentra o lo que cambia mientras el coche
está en el taller, esperando piezas o listo. Se guardan por su huella como las de la recepción y no se quitan.

**Pantalla grande** (`tablero(..., pantalla=True)`): la tele del taller. Sin nombre del cliente, sin importes y sin
fotos: solo matrícula, coche, estado, quién lo lleva, tiempo y avisos. La matrícula sale porque es como el mecánico
reconoce el coche; si la pantalla se ve desde donde esperan los clientes, mejor ponerla en otro sitio. La sesión de
la pantalla solo puede leer esto (`app.py`).

El tablero no guarda nada: se calcula de las órdenes. Borrador sin revisión legal.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path

from . import presupuesto_taller as pt
from . import recepcion, vehiculos
from .clientes import _plano
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

COLUMNAS = ("recepcion", "esperando_aceptacion", "en_taller", "esperando_piezas", "listo", "entregado")
SIN_TERMINAR = ("recepcion", "esperando_aceptacion", "en_taller", "esperando_piezas")  # pueden ir con retraso
CON_FOTOS_TRABAJO = ("en_taller", "esperando_piezas", "listo")
ROLES_RESPONSABLE = ("profesional", "admin")  # mecánico o jefe de taller
DIAS_ENTREGADOS = 7


def _cuando(momento: datetime | None) -> datetime:
    return momento or datetime.now()


def _orden(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM orden WHERE id = ?", (orden_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la orden {orden_id}.")
    return f


def quien_puede_llevar(conn: sqlite3.Connection) -> list[dict]:
    """Mecánicos y jefe de taller activos, para elegir quién lleva el coche."""
    return [dict(f) for f in conn.execute(
        f"SELECT id, nombre, rol FROM persona WHERE activa = 1 AND rol IN ({','.join('?' * len(ROLES_RESPONSABLE))})"
        " ORDER BY rol = 'admin', nombre", ROLES_RESPONSABLE)]


def asignar(conn: sqlite3.Connection, orden_id: int, persona_id: int | None, por_id: int,
            momento: datetime | None = None) -> None:
    """Quién lleva el coche (o nadie, con `None`). Queda en la historia con quién lo cambió y cuándo."""
    with transaccion(conn):
        o = _orden(conn, orden_id)
        if o["estado"] in vehiculos.ORDEN_CERRADA:
            raise DatoNoValido(f"La orden {o['numero']} está {vehiculos.ESTADOS_ORDEN[o['estado']].lower()}: ya no"
                               " cambia quién la lleva.")
        if persona_id is not None:
            p = conn.execute("SELECT nombre, rol, activa FROM persona WHERE id = ?", (persona_id,)).fetchone()
            if not p:
                raise NoEncontrado(f"No existe la persona {persona_id}.")
            if not p["activa"]:
                raise DatoNoValido(f"{p['nombre']} ya no está en el equipo.")
            if p["rol"] not in ROLES_RESPONSABLE:
                raise DatoNoValido("Un coche lo lleva un mecánico o el jefe de taller.")
        if persona_id == o["responsable_id"]:
            raise DatoNoValido("Ya lo lleva esa persona." if persona_id else "Ya no lo lleva nadie.")
        conn.execute("INSERT INTO orden_responsable (orden_id, persona_id, por_id, momento) VALUES (?, ?, ?, ?)",
                     (orden_id, persona_id, por_id, _cuando(momento).isoformat(timespec="seconds")))
        conn.execute("UPDATE orden SET responsable_id = ? WHERE id = ?", (persona_id, orden_id))


def historia_responsable(conn: sqlite3.Connection, orden_id: int) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT r.momento, p.nombre AS persona, q.nombre AS por FROM orden_responsable r"
        " LEFT JOIN persona p ON p.id = r.persona_id JOIN persona q ON q.id = r.por_id WHERE r.orden_id = ?"
        " ORDER BY r.id", (orden_id,))]


def foto_trabajo(conn: sqlite3.Connection, carpeta: Path, orden_id: int, contenido_base64: str, persona_id: int,
                 nota: str | None = None, momento: datetime | None = None) -> int:
    """Foto del trabajo en el taller (lo que se encuentra, lo que se cambia). No se quita después."""
    with transaccion(conn):
        o = _orden(conn, orden_id)
        if o["estado"] not in CON_FOTOS_TRABAJO:
            raise DatoNoValido("Las fotos del trabajo se hacen con el coche en el taller, esperando piezas o listo."
                               + (" Las de cómo entra van en la recepción." if o["estado"] == "recepcion" else ""))
        return recepcion.guardar_foto(conn, carpeta, orden_id, contenido_base64, persona_id, "taller", nota=nota,
                                      momento=momento)


def fotos(conn: sqlite3.Connection, orden_id: int) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT f.id, f.fase, f.zona, f.nota, f.momento, p.nombre AS persona FROM orden_foto f"
        " JOIN persona p ON p.id = f.persona_id WHERE f.orden_id = ? ORDER BY f.id", (orden_id,))]


# --- El tablero -----------------------------------------------------------------------------------------------------

def _limpio(texto: str | None) -> str:
    """Sin tildes, espacios ni guiones: «begona» encuentra a «Begoña» y «0000-aei» a «0000AEI»."""
    return "".join(_plano(texto or "").split()).replace("-", "")


def _prevista(conn: sqlite3.Connection, o: sqlite3.Row) -> tuple[str | None, str | None]:
    """(fecha prevista de entrega, de dónde sale): la del presupuesto aceptado (art. 14.2.f), la del resguardo para la
    reparación (art. 14.7.1.e) o la apuntada en la recepción, en ese orden."""
    if o["entrega_prevista"] and pt._aceptado(conn, o["id"]):
        return o["entrega_prevista"][:10], "presupuesto aceptado (art. 14.2.f)"
    r = conn.execute("SELECT entrega_prevista FROM orden_resguardo WHERE orden_id = ? AND finalidad = 'reparacion'"
                     " ORDER BY id DESC LIMIT 1", (o["id"],)).fetchone()
    if r:
        return r["entrega_prevista"][:10], "resguardo de depósito (art. 14.7.1.e)"
    return (o["entrega_prevista"][:10], "apuntada en la recepción") if o["entrega_prevista"] else (None, None)


def _tarjeta(conn: sqlite3.Connection, o: sqlite3.Row, ahora: datetime, pantalla: bool) -> dict:
    hoy = ahora.date()
    ultimo = conn.execute("SELECT momento, nota FROM orden_estado WHERE orden_id = ? ORDER BY id DESC LIMIT 1",
                          (o["id"],)).fetchone()
    desde = ultimo["momento"] if ultimo else o["entrada"]
    horas = max(0, int((ahora - datetime.fromisoformat(desde)).total_seconds() // 3600))
    prevista, origen = _prevista(conn, o)
    avisos: list[dict] = []
    retraso = 0
    if o["estado"] in SIN_TERMINAR and prevista and prevista < hoy.isoformat():
        retraso = (hoy - date.fromisoformat(prevista)).days
        avisos.append({"clase": "mal", "texto": f"Con retraso: {retraso} {'día' if retraso == 1 else 'días'}",
                       "detalle": f"Entrega prevista el {prevista[8:10]}/{prevista[5:7]} ({origen})."})
    if o["estado"] == "esperando_aceptacion":
        p = pt._presentado(conn, o["id"])
        if p and pt.caducado(p, hoy):
            avisos.append({"clase": "mal", "texto": "Presupuesto caducado",
                           "detalle": f"{p['numero']} valía hasta el {p['valido_hasta'][8:10]}/"
                                      f"{p['valido_hasta'][5:7]} (art. 14.1): hay que hacer otro."})
        elif p:
            hasta = f"{p['valido_hasta'][8:10]}/{p['valido_hasta'][5:7]}"
            avisos.append({"clase": "aviso", "texto": f"Vale hasta el {hasta}",
                           "detalle": f"Presupuesto {p['numero']} (art. 14.1)."})
    if o["estado"] in SIN_TERMINAR + ("listo",) and pt.deposito(conn, o["id"]) is None:
        avisos.append({"clase": "aviso", "texto": "Sin resguardo",
                       "detalle": "El coche se queda en el taller sin resguardo de depósito (art. 14.7)."})
    if o["estado"] not in vehiculos.ORDEN_CERRADA and o["responsable_id"] and not o["responsable_activa"]:
        avisos.append({"clase": "mal", "texto": "Sin quien lo lleve",
                       "detalle": f"{o['responsable']} ya no está en el equipo: elige quién lo lleva."})
    # T9: averías ocultas sin avisar al cliente, con la cuenta atrás de las 48 horas (art. 14.6).
    from . import ocultas_taller
    for a in conn.execute("SELECT * FROM averia_oculta WHERE orden_id = ? AND estado = 'detectada' ORDER BY id",
                          (o["id"],)):
        p = ocultas_taller.plazo(a, ahora)
        m = p["minutos_quedan"]
        avisos.append({"clase": "mal" if m < 8 * 60 else "aviso",
                       "texto": "Oculta: 48 h pasadas" if m < 0 else f"Oculta: avisar en {m // 60} h",
                       "detalle": "Se avisa al cliente con su importe en 48 horas como mucho (art. 14.6)."})
    if conn.execute("SELECT 1 FROM averia_oculta WHERE orden_id = ? AND estado = 'avisada'", (o["id"],)).fetchone():
        avisos.append({"clase": "aviso", "texto": "Oculta: sin respuesta",
                       "detalle": "Solo se repara con la conformidad expresa del cliente (art. 14.6)."})
    espera = ultimo["nota"] if ultimo and o["estado"] == "esperando_piezas" else None
    t = {
        "id": o["id"], "numero": o["numero"], "estado": o["estado"], "matricula": o["matricula"],
        "coche": f"{o['marca']} {o['modelo']}".strip(), "responsable_id": o["responsable_id"],
        "responsable": o["responsable"], "desde": desde, "horas_en_estado": horas, "entrega_prevista": prevista,
        "retraso_dias": retraso, "espera": espera, "avisos": avisos,
    }
    if not pantalla:
        f = conn.execute("SELECT id, fase FROM orden_foto WHERE orden_id = ? ORDER BY fase = 'taller' DESC, id DESC"
                         " LIMIT 1", (o["id"],)).fetchone()
        t.update({
            "cliente": o["cliente"], "aceptado_cent": conn.execute(
                "SELECT IFNULL(SUM(precio_cent), 0) FROM orden_trabajo WHERE orden_id = ? AND estado = 'aceptado'",
                (o["id"],)).fetchone()[0],
            "fotos": conn.execute("SELECT COUNT(*) FROM orden_foto WHERE orden_id = ?", (o["id"],)).fetchone()[0],
            "foto": dict(f) if f else None, "motivo": o["motivo"],
        })
    return t


def tablero(conn: sqlite3.Connection, ahora: datetime | None = None, responsable: int | str | None = None,
            texto: str | None = None, solo_retraso: bool = False, dias_entregados: int = DIAS_ENTREGADOS,
            pantalla: bool = False, sin_cliente: bool = False) -> dict:
    """Todos los coches por columna. `responsable`: id de la persona, «sin» (nadie) o None (todos). `sin_cliente`: para
    el mecánico (T16 F2, repaso del 15/12), cada coche sin el nombre del cliente ni el importe aceptado, y sin buscar
    por el nombre del cliente."""
    ahora = _cuando(ahora)
    if texto is not None and len(texto) > 60:
        raise DatoNoValido("El texto a buscar tiene como mucho 60 caracteres.")
    if not 0 <= dias_entregados <= 60:
        raise DatoNoValido("Los entregados se enseñan de 0 a 60 días.")
    filas = conn.execute(
        "SELECT o.*, v.matricula, v.marca, v.modelo, p.nombre AS responsable, p.activa AS responsable_activa,"
        " TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente,"
        " (SELECT e.momento FROM orden_estado e WHERE e.orden_id = o.id AND e.hasta = 'entregado') AS entregado_en"
        " FROM orden o JOIN vehiculo v ON v.id = o.vehiculo_id JOIN cliente c ON c.id = o.cliente_id"
        " LEFT JOIN persona p ON p.id = o.responsable_id WHERE o.estado != 'anulada' ORDER BY o.id").fetchall()
    corte = (ahora.date().toordinal() - dias_entregados)
    buscado = _limpio(texto)
    por_persona: dict = {}
    columnas = {k: [] for k in COLUMNAS}
    for o in filas:
        if o["estado"] == "entregado" and date.fromisoformat(o["entregado_en"][:10]).toordinal() < corte:
            continue
        if o["estado"] != "entregado":  # cuántos coches lleva cada uno (sin los entregados)
            clave = o["responsable_id"] or "sin"
            por_persona[clave] = por_persona.get(clave, 0) + 1
        if responsable == "sin" and o["responsable_id"] is not None:
            continue
        if isinstance(responsable, int) and o["responsable_id"] != responsable:
            continue
        if buscado and not any(buscado in _limpio(x) for x in (o["matricula"], o["numero"], o["marca"], o["modelo"],
                                                                  None if pantalla or sin_cliente else o["cliente"])):
            continue
        t = _tarjeta(conn, o, ahora, pantalla)
        if sin_cliente:
            t.pop("cliente", None)
            t.pop("aceptado_cent", None)
        if solo_retraso and not t["retraso_dias"]:
            continue
        columnas[o["estado"]].append(t)
    for lista in columnas.values():
        lista.sort(key=lambda t: (-t["retraso_dias"], t["desde"]))
    personas = [{**p, "activa": True} for p in quien_puede_llevar(conn)]
    # Quien se ha ido y todavía tiene coches a su nombre: en el filtro, para repartirlos (no se le asigna ninguno más).
    conocidas = {p["id"] for p in personas}
    for pid in sorted(k for k in por_persona if k != "sin" and k not in conocidas):
        f = conn.execute("SELECT id, nombre, rol FROM persona WHERE id = ?", (pid,)).fetchone()
        personas.append({**dict(f), "activa": False})
    return {
        "columnas": [{"estado": k, "texto": vehiculos.ESTADOS_ORDEN[k], "coches": columnas[k]} for k in COLUMNAS],
        "total": sum(len(v) for k, v in columnas.items() if k != "entregado"),
        "con_retraso": sum(1 for v in columnas.values() for t in v if t["retraso_dias"]),
        "responsables": [{**p, "coches": por_persona.get(p["id"], 0)} for p in personas],
        "sin_responsable": por_persona.get("sin", 0),
        "dias_entregados": dias_entregados, "pantalla": pantalla, "ahora": ahora.isoformat(timespec="minutes"),
    }
