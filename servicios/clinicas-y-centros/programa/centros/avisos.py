"""Avisos con interruptor: recordatorio la víspera, cumpleaños, clientes sin venir y petición de reseña.

**Solo se preparan; el programa no envía nada.** Cada aviso queda en la lista del día con el texto, el canal
(teléfono o correo) y el destino, y recepción lo manda a mano o lo descarta. Los textos son plantillas fijas
(sin IA) que el centro puede cambiar desde Gestión. Todos los tipos empiezan apagados.

Reglas:
- Recordatorio: citas pendientes de mañana. Es parte del servicio y no pide aceptar comunicaciones
  comerciales (hipótesis: que lo confirme el abogado antes de vender).
- Recordatorio de una sesión online (PS2): lleva el enlace de videollamada de quien atiende, con el hueco
  {videollamada} o, si el texto del centro no lo pone, al final.
- Cumpleaños, sin venir y reseña son comerciales: solo a quien tiene `acepta_comunicaciones`.
- Cumpleaños: el día del cumpleaños; quien nació un 29 de febrero, el 28 en los años no bisiestos.
- Sin venir: la última cita hecha fue hace `dias` o más (60 por defecto) y no tiene ninguna cita pendiente
  de hoy en adelante.
  Uno por cada «última cita»: si vuelve y deja de venir otra vez, se prepara otro.
- Reseña: el día después de una cita hecha, como mucho una vez cada `dias` (180 por defecto) por cliente.
- Visitas sin cobrar (B3): citas de días anteriores en las que se marcó la llegada y no hay ticket vigente,
  de los últimos 90 días. Es parte del servicio (no pide aceptar comunicaciones). Se prepara el día después y,
  si sigue sin cobrar, otra vez cada `dias` (7 por defecto). Si ese día no se abre el programa, sale el primer
  día que se abra (uno por tanda de `dias`).
- Reseña con enlace (B3): el texto lleva `{enlace}`, el de la ficha del centro en Google; sin enlace no se
  enciende.
- Revisión (D4, NU4): `dias` antes (3 por defecto) de la próxima revisión apuntada en la ficha, a quien no tiene
  ninguna cita después de apuntarla (`revisiones.py`). Parte del servicio, como el recordatorio. Uno por
  revisión apuntada.
- Por correo (B3): cada tipo puede mandarse también por correo a quien tiene correo. Hoy solo existe el modo
  de prueba (`correo.py`): el correo se compone entero y se guarda en la bandeja del programa, sin salir.
- Generar dos veces el mismo día no duplica nada (cada aviso tiene una clave única).
"""

from __future__ import annotations

import calendar
import re
import sqlite3
from datetime import date, datetime, timedelta

from . import revisiones
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

TIPOS = ("recordatorio", "cumpleanos", "sin_venir", "resena", "sin_cobrar", "revision")
ESTADOS = ("preparado", "hecho_a_mano", "descartado", "enviado")
DIAS_SIN_COBRAR = 90  # más atrás no se reclama desde aquí

# Textos del programa. El centro puede poner los suyos (B2) con los mismos huecos entre llaves.
TEXTOS = {
    "recordatorio": "Hola, {nombre}. Te recordamos tu cita de {servicio} mañana a las {hora} en {centro}. "
                    "Si no puedes venir, avísanos, por favor.",
    "cumpleanos": "¡Feliz cumpleaños, {nombre}! Todo el equipo de {centro} te desea un gran día.",
    "sin_venir": "Hola, {nombre}. Hace tiempo que no te vemos por {centro}. Si te apetece, te buscamos un hueco.",
    "resena": "Gracias por venir ayer, {nombre}. Si quieres contarnos qué tal, tu opinión ayuda mucho a {centro}: "
              "{enlace}",
    "sin_cobrar": "Hola, {nombre}. En {centro} nos consta pendiente de pago tu visita del {dia} "
                  "({servicio}, {importe}). Puedes pagarlo en tu próxima visita o escribirnos y te decimos cómo.",
    "revision": "Hola, {nombre}. Hacia el {dia} te toca la revisión en {centro}. Escríbenos o llámanos y te "
                "damos hora.",
}
HUECOS = {
    "recordatorio": ("nombre", "centro", "servicio", "hora", "dia", "videollamada"),
    "cumpleanos": ("nombre", "centro"),
    "sin_venir": ("nombre", "centro"),
    "resena": ("nombre", "centro", "enlace"),
    "sin_cobrar": ("nombre", "centro", "dia", "servicio", "importe"),
    "revision": ("nombre", "centro", "dia", "profesional"),
}
CON_DIAS = ("sin_venir", "resena", "sin_cobrar", "revision")
_HUECO = re.compile(r"\{([^{}]*)\}")


def componer(plantilla: str, valores: dict[str, str]) -> str:
    """Rellena los huecos {nombre}, {centro}… Solo sustituye los conocidos (nada de `format`)."""
    return _HUECO.sub(lambda m: valores.get(m.group(1), m.group(0)), plantilla)


def con_videollamada(texto: str, plantilla: str | None, enlace: str | None) -> str:
    """Sesión online (PS2): si el texto del centro no pone el enlace con {videollamada}, se añade al final."""
    if not enlace or "{videollamada}" in (plantilla or TEXTOS["recordatorio"]):
        return texto
    return f"{texto} Es por videollamada: entra desde aquí unos minutos antes, {enlace}"


def validar_texto(tipo: str, texto: str) -> str:
    texto = re.sub(r"[ \t]+", " ", (texto or "").strip())
    if not texto:
        raise DatoNoValido("El texto del aviso no puede quedar vacío (para volver al del programa, restablécelo).")
    if len(texto) > 500:
        raise DatoNoValido("El texto del aviso tiene como mucho 500 caracteres.")
    if texto.count("{") != texto.count("}"):
        raise DatoNoValido("Hay una llave sin cerrar: los huecos van así, {nombre}.")
    desconocidos = [h for h in _HUECO.findall(texto) if h not in HUECOS[tipo]]
    if desconocidos:
        validos = ", ".join("{" + h + "}" for h in HUECOS[tipo])
        raise DatoNoValido(f"Este aviso no tiene el hueco {{{desconocidos[0][:20]}}}. Puedes usar: {validos}.")
    return texto


def config(conn: sqlite3.Connection) -> list[dict]:
    return [{**dict(f), "activo": bool(f["activo"]), "por_correo": bool(f["por_correo"]),
             "texto_programa": TEXTOS[f["tipo"]],
             "texto_actual": f["texto"] or TEXTOS[f["tipo"]], "huecos": list(HUECOS[f["tipo"]])}
            for f in conn.execute("SELECT * FROM aviso_config ORDER BY tipo")]


def cambiar_texto(conn: sqlite3.Connection, tipo: str, texto: str | None) -> None:
    """Pone el texto propio del centro para un tipo de aviso; `None` vuelve al del programa."""
    if tipo not in TIPOS:
        raise NoEncontrado(f"No hay avisos de tipo «{tipo}».")
    limpio = None if texto is None else validar_texto(tipo, texto)
    if limpio == TEXTOS[tipo]:
        limpio = None
    with transaccion(conn):
        conn.execute("UPDATE aviso_config SET texto = ? WHERE tipo = ?", (limpio, tipo))
        if tipo == "resena" and _necesita_enlace(conn) and conn.execute(
                "SELECT activo FROM aviso_config WHERE tipo = 'resena'").fetchone()["activo"]:
            raise DatoNoValido("Ese texto usa {enlace} y todavía no hay enlace de reseña: ponlo antes.")


def _texto(activos: dict, tipo: str, valores: dict[str, str]) -> str:
    return componer(activos[tipo]["texto"] or TEXTOS[tipo], valores)


def validar_enlace(enlace: str | None) -> str | None:
    """Enlace de la ficha del centro en Google para dejar la reseña: una dirección https, sin espacios."""
    enlace = (enlace or "").strip()
    if not enlace:
        return None
    if not re.fullmatch(r"https://[^\s<>\"'{}]{4,292}", enlace) or "." not in enlace[8:].split("/")[0]:
        raise DatoNoValido("El enlace de la reseña es una dirección que empieza por https:// (cópiala de tu ficha "
                           "de Google: «Pedir reseñas»).")
    return enlace


def _necesita_enlace(conn: sqlite3.Connection) -> bool:
    f = conn.execute("SELECT texto, enlace FROM aviso_config WHERE tipo = 'resena'").fetchone()
    return "{enlace}" in (f["texto"] or TEXTOS["resena"]) and not f["enlace"]


def cambiar_config(conn: sqlite3.Connection, tipo: str, activo: bool | None = None, dias: int | None = None,
                   enlace: str | None = None, por_correo: bool | None = None) -> None:
    """Cambia un tipo de aviso. `enlace=""` lo quita; `None` lo deja como está."""
    with transaccion(conn):  # si algo no vale, no queda nada a medias
        if tipo not in TIPOS:
            raise NoEncontrado(f"No hay avisos de tipo «{tipo}».")
        if enlace is not None:
            if tipo != "resena":
                raise DatoNoValido("Solo la petición de reseña lleva enlace.")
            conn.execute("UPDATE aviso_config SET enlace = ? WHERE tipo = 'resena'", (validar_enlace(enlace),))
        if por_correo is not None:
            conn.execute("UPDATE aviso_config SET por_correo = ? WHERE tipo = ?", (int(bool(por_correo)), tipo))
        if dias is not None:
            if tipo not in CON_DIAS:
                raise DatoNoValido("Solo «sin venir», «reseña», «sin cobrar» y «revisión» tienen días.")
            if isinstance(dias, bool) or not 1 <= dias <= 730:
                raise DatoNoValido("Los días van de 1 a 730.")
            conn.execute("UPDATE aviso_config SET dias = ? WHERE tipo = ?", (dias, tipo))
        if activo is not None:
            conn.execute("UPDATE aviso_config SET activo = ? WHERE tipo = ?", (int(bool(activo)), tipo))
        if tipo == "resena" and _necesita_enlace(conn) and conn.execute(
                "SELECT activo FROM aviso_config WHERE tipo = 'resena'").fetchone()["activo"]:
            raise DatoNoValido("Para pedir reseñas, pon antes el enlace de tu ficha de Google "
                               "(o quita {enlace} del texto).")


def _contacto(cliente: sqlite3.Row) -> tuple[str, str] | None:
    if cliente["telefono"]:
        return "telefono", cliente["telefono"]
    if cliente["email"]:
        return "email", cliente["email"]
    return None


def _cumple_hoy(nacimiento: str | None, hoy: date) -> bool:
    try:
        n = date.fromisoformat(nacimiento or "")
    except ValueError:
        return False
    if (n.month, n.day) == (hoy.month, hoy.day):
        return True
    return (n.month, n.day) == (2, 29) and not calendar.isleap(hoy.year) and (hoy.month, hoy.day) == (2, 28)


def _preparar(conn, tipo, clave, cliente, para_dia, texto, cita_id=None) -> int | None:
    contacto = _contacto(cliente)
    if contacto is None:
        return None
    cur = conn.execute(
        "INSERT OR IGNORE INTO aviso (tipo, clave, cliente_id, cita_id, para_dia, canal, destino, texto, generado_en)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (tipo, clave, cliente["id"], cita_id, para_dia, contacto[0], contacto[1], texto,
         datetime.now().isoformat(timespec="seconds")),
    )
    return cur.lastrowid if cur.rowcount == 1 else None


def generar(conn: sqlite3.Connection, hoy: date) -> list[int]:
    """Prepara los avisos de `hoy` de los tipos encendidos. Devuelve los ids de los nuevos."""
    activos = {f["tipo"]: f for f in conn.execute("SELECT * FROM aviso_config WHERE activo = 1")}
    centro = conn.execute("SELECT nombre FROM centro").fetchone()
    if centro is None:
        raise DatoNoValido("El centro todavía no está dado de alta.")
    nombre_centro = centro["nombre"]
    dia = hoy.isoformat()
    nuevos: list[int | None] = []
    with transaccion(conn):
        if "recordatorio" in activos:
            manana = (hoy + timedelta(days=1)).isoformat()
            for c in conn.execute(
                "SELECT ci.id AS cita_id, ci.inicio, se.nombre AS servicio,"
                " CASE WHEN se.online = 1 THEN pe.enlace_video END AS videollamada, cl.* FROM cita ci"
                " JOIN cliente cl ON cl.id = ci.cliente_id JOIN servicio se ON se.id = ci.servicio_id"
                " JOIN persona pe ON pe.id = ci.persona_id"
                " WHERE ci.estado = 'pendiente' AND substr(ci.inicio, 1, 10) = ? ORDER BY ci.inicio", (manana,)
            ).fetchall():
                texto = _texto(activos, "recordatorio", {
                    "nombre": c["nombre"], "centro": nombre_centro, "servicio": c["servicio"],
                    "hora": c["inicio"][11:16], "dia": f"{manana[8:10]}/{manana[5:7]}/{manana[:4]}",
                    "videollamada": c["videollamada"] or ""})
                texto = con_videollamada(texto, activos["recordatorio"]["texto"], c["videollamada"])
                nuevos.append(_preparar(conn, "recordatorio", f"recordatorio:{c['cita_id']}:{c['inicio']}", c, dia,
                                        texto, c["cita_id"]))

        if "cumpleanos" in activos:
            for c in conn.execute("SELECT * FROM cliente WHERE acepta_comunicaciones = 1"
                                  " AND fecha_nacimiento IS NOT NULL").fetchall():
                if _cumple_hoy(c["fecha_nacimiento"], hoy):
                    texto = _texto(activos, "cumpleanos", {"nombre": c["nombre"], "centro": nombre_centro})
                    nuevos.append(_preparar(conn, "cumpleanos", f"cumpleanos:{c['id']}:{hoy.year}", c, dia, texto))

        if "sin_venir" in activos:
            limite = (hoy - timedelta(days=activos["sin_venir"]["dias"] or 60)).isoformat()
            for c in conn.execute(
                "SELECT * FROM (SELECT cl.*, (SELECT u.id FROM cita u WHERE u.cliente_id = cl.id AND u.estado = 'hecha'"
                "  ORDER BY u.inicio DESC, u.id DESC LIMIT 1) AS ultima_cita FROM cliente cl"
                "  WHERE cl.acepta_comunicaciones = 1) x"
                " WHERE x.ultima_cita IS NOT NULL"
                " AND (SELECT substr(inicio, 1, 10) FROM cita WHERE id = x.ultima_cita) <= ?"
                " AND NOT EXISTS (SELECT 1 FROM cita p WHERE p.cliente_id = x.id AND p.estado = 'pendiente'"
                "                 AND substr(p.inicio, 1, 10) >= ?)",
                (limite, dia),
            ).fetchall():
                texto = _texto(activos, "sin_venir", {"nombre": c["nombre"], "centro": nombre_centro})
                nuevos.append(_preparar(conn, "sin_venir", f"sin_venir:{c['id']}:{c['ultima_cita']}", c, dia, texto))

        if "resena" in activos:
            ayer = (hoy - timedelta(days=1)).isoformat()
            desde = (hoy - timedelta(days=activos["resena"]["dias"] or 180)).isoformat()
            for c in conn.execute(
                "SELECT DISTINCT cl.* FROM cita ci JOIN cliente cl ON cl.id = ci.cliente_id"
                " WHERE ci.estado = 'hecha' AND substr(ci.inicio, 1, 10) = ? AND cl.acepta_comunicaciones = 1"
                " AND NOT EXISTS (SELECT 1 FROM aviso a WHERE a.tipo = 'resena' AND a.cliente_id = cl.id"
                "                 AND a.para_dia > ?)", (ayer, desde)
            ).fetchall():
                texto = _texto(activos, "resena", {"nombre": c["nombre"], "centro": nombre_centro,
                                                   "enlace": activos["resena"]["enlace"] or ""})
                nuevos.append(_preparar(conn, "resena", f"resena:{c['id']}:{dia}", c, dia, texto))

        if "sin_cobrar" in activos:
            cada = activos["sin_cobrar"]["dias"] or 7
            for c in visitas_sin_cobrar(conn, hoy):
                pasados = (hoy - date.fromisoformat(c["dia"])).days
                tanda = (pasados - 1) // cada  # el día después (o el primero que se abra) y luego cada `cada` días
                texto = _texto(activos, "sin_cobrar", {
                    "nombre": c["nombre"], "centro": nombre_centro, "servicio": c["servicio"],
                    "dia": f"{c['dia'][8:10]}/{c['dia'][5:7]}/{c['dia'][:4]}", "importe": euros(c["precio_cent"])})
                nuevos.append(_preparar(conn, "sin_cobrar", f"sin_cobrar:{c['cita_id']}:{tanda}", c, dia, texto,
                                        c["cita_id"]))

        if "revision" in activos:
            for c in revisiones.por_avisar(conn, hoy, activos["revision"]["dias"] or 3):
                d = c["para_dia"]
                texto = _texto(activos, "revision", {
                    "nombre": c["nombre"], "centro": nombre_centro, "dia": f"{d[8:10]}/{d[5:7]}/{d[:4]}",
                    "profesional": c["con_persona"] or ""})
                nuevos.append(_preparar(conn, "revision", f"revision:{c['revision_id']}", c, dia, texto))
    return [n for n in nuevos if n is not None]


def euros(cent: int) -> str:
    """1234,50 € con punto de millar, como en la pantalla."""
    signo = "-" if cent < 0 else ""
    e, c = divmod(abs(cent), 100)
    return f"{signo}{e:,}".replace(",", ".") + f",{c:02d} €"


def visitas_sin_cobrar(conn: sqlite3.Connection, hoy: date) -> list[dict]:
    """Citas de días anteriores (hasta 90) en las que el cliente vino y no hay ticket vigente que las cobre."""
    desde = (hoy - timedelta(days=DIAS_SIN_COBRAR)).isoformat()
    return [dict(f) for f in conn.execute(
        "SELECT ci.id AS cita_id, substr(ci.inicio, 1, 10) AS dia, ci.inicio, ci.servicio_id, se.nombre AS servicio,"
        " se.precio_cent, pe.nombre AS persona, TRIM(cl.nombre || ' ' || IFNULL(cl.apellidos, '')) AS cliente, cl.*"
        " FROM cita ci JOIN cliente cl ON cl.id = ci.cliente_id JOIN servicio se ON se.id = ci.servicio_id"
        " JOIN persona pe ON pe.id = ci.persona_id"
        " WHERE ci.estado IN ('pendiente', 'hecha') AND ci.llego_en IS NOT NULL"
        " AND substr(ci.inicio, 1, 10) < ? AND substr(ci.inicio, 1, 10) >= ?"
        " AND NOT EXISTS (SELECT 1 FROM linea_ticket l JOIN ticket t ON t.id = l.ticket_id"
        "                 WHERE l.cita_id = ci.id AND t.anulado = 0)"
        " ORDER BY ci.inicio", (hoy.isoformat(), desde))]


def del_dia(conn: sqlite3.Connection, dia: str, estado: str | None = None) -> list[dict]:
    filtro, args = "", [dia]
    if estado is not None:
        if estado not in ESTADOS:
            raise DatoNoValido(f"Estado desconocido: «{estado}».")
        filtro, args = " AND a.estado = ?", [dia, estado]
    return [dict(f) for f in conn.execute(
        "SELECT a.id, a.tipo, a.cliente_id, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente, a.cita_id,"
        " a.canal, a.destino, a.texto, a.estado, a.resuelto_en, c.telefono, c.email FROM aviso a"
        " JOIN cliente c ON c.id = a.cliente_id"
        " WHERE a.para_dia = ?" + filtro + " ORDER BY a.tipo, a.id", args)]


def marcar(conn: sqlite3.Connection, aviso_id: int, estado: str) -> None:
    """Recepción lo ha mandado a mano o lo descarta. Un aviso ya resuelto no cambia."""
    if estado not in ("hecho_a_mano", "descartado"):
        raise DatoNoValido("Un aviso se marca como «hecho_a_mano» o «descartado».")
    cur = conn.execute("UPDATE aviso SET estado = ?, resuelto_en = ? WHERE id = ? AND estado = 'preparado'",
                       (estado, datetime.now().isoformat(timespec="seconds"), aviso_id))
    if cur.rowcount != 1:
        if not conn.execute("SELECT 1 FROM aviso WHERE id = ?", (aviso_id,)).fetchone():
            raise NoEncontrado(f"No existe el aviso {aviso_id}.")
        raise DatoNoValido("Ese aviso ya estaba resuelto.")


def deshacer(conn: sqlite3.Connection, aviso_id: int) -> None:
    """Vuelve a «preparado» un aviso marcado a mano o descartado (el «Deshacer» de la pantalla).

    Uno enviado por correo no vuelve: el correo ya salió (o se guardó) y queda en la bandeja.
    """
    cur = conn.execute("UPDATE aviso SET estado = 'preparado', resuelto_en = NULL"
                       " WHERE id = ? AND estado IN ('hecho_a_mano', 'descartado')", (aviso_id,))
    if cur.rowcount != 1:
        if not conn.execute("SELECT 1 FROM aviso WHERE id = ?", (aviso_id,)).fetchone():
            raise NoEncontrado(f"No existe el aviso {aviso_id}.")
        raise DatoNoValido("Ese aviso no se puede deshacer: o sigue preparado o ya salió por correo.")
