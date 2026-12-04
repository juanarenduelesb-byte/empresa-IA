"""Avisos con interruptor: recordatorio la víspera, cumpleaños, clientes sin venir y petición de reseña.

**Solo se preparan; el programa no envía nada.** Cada aviso queda en la lista del día con el texto, el canal
(teléfono o correo) y el destino, y recepción lo manda a mano o lo descarta. Los textos son plantillas fijas
(sin IA) que el centro puede cambiar desde Gestión. Todos los tipos empiezan apagados.

Reglas:
- Recordatorio: citas pendientes de mañana. Es parte del servicio y no pide aceptar comunicaciones
  comerciales (hipótesis: que lo confirme el abogado antes de vender).
- Cumpleaños, sin venir y reseña son comerciales: solo a quien tiene `acepta_comunicaciones`.
- Cumpleaños: el día del cumpleaños; quien nació un 29 de febrero, el 28 en los años no bisiestos.
- Sin venir: la última cita hecha fue hace `dias` o más (60 por defecto) y no tiene ninguna cita pendiente
  de hoy en adelante.
  Uno por cada «última cita»: si vuelve y deja de venir otra vez, se prepara otro.
- Reseña: el día después de una cita hecha, como mucho una vez cada `dias` (180 por defecto) por cliente.
- Generar dos veces el mismo día no duplica nada (cada aviso tiene una clave única).
"""

from __future__ import annotations

import calendar
import re
import sqlite3
from datetime import date, datetime, timedelta

from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

TIPOS = ("recordatorio", "cumpleanos", "sin_venir", "resena")
ESTADOS = ("preparado", "hecho_a_mano", "descartado")

# Textos del programa. El centro puede poner los suyos (B2) con los mismos huecos entre llaves.
TEXTOS = {
    "recordatorio": "Hola, {nombre}. Te recordamos tu cita de {servicio} mañana a las {hora} en {centro}. "
                    "Si no puedes venir, avísanos, por favor.",
    "cumpleanos": "¡Feliz cumpleaños, {nombre}! Todo el equipo de {centro} te desea un gran día.",
    "sin_venir": "Hola, {nombre}. Hace tiempo que no te vemos por {centro}. Si te apetece, te buscamos un hueco.",
    "resena": "Gracias por venir ayer, {nombre}. Si quieres contarnos qué tal, tu opinión ayuda mucho a {centro}.",
}
HUECOS = {
    "recordatorio": ("nombre", "centro", "servicio", "hora", "dia"),
    "cumpleanos": ("nombre", "centro"),
    "sin_venir": ("nombre", "centro"),
    "resena": ("nombre", "centro"),
}
_HUECO = re.compile(r"\{([^{}]*)\}")


def componer(plantilla: str, valores: dict[str, str]) -> str:
    """Rellena los huecos {nombre}, {centro}… Solo sustituye los conocidos (nada de `format`)."""
    return _HUECO.sub(lambda m: valores.get(m.group(1), m.group(0)), plantilla)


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
    return [{**dict(f), "activo": bool(f["activo"]), "texto_programa": TEXTOS[f["tipo"]],
             "texto_actual": f["texto"] or TEXTOS[f["tipo"]], "huecos": list(HUECOS[f["tipo"]])}
            for f in conn.execute("SELECT * FROM aviso_config ORDER BY tipo")]


def cambiar_texto(conn: sqlite3.Connection, tipo: str, texto: str | None) -> None:
    """Pone el texto propio del centro para un tipo de aviso; `None` vuelve al del programa."""
    if tipo not in TIPOS:
        raise NoEncontrado(f"No hay avisos de tipo «{tipo}».")
    limpio = None if texto is None else validar_texto(tipo, texto)
    if limpio == TEXTOS[tipo]:
        limpio = None
    conn.execute("UPDATE aviso_config SET texto = ? WHERE tipo = ?", (limpio, tipo))


def _texto(activos: dict, tipo: str, valores: dict[str, str]) -> str:
    return componer(activos[tipo]["texto"] or TEXTOS[tipo], valores)


def cambiar_config(conn: sqlite3.Connection, tipo: str, activo: bool | None = None, dias: int | None = None) -> None:
    if tipo not in TIPOS:
        raise NoEncontrado(f"No hay avisos de tipo «{tipo}».")
    if dias is not None:
        if tipo not in ("sin_venir", "resena"):
            raise DatoNoValido("Solo «sin venir» y «reseña» tienen días.")
        if isinstance(dias, bool) or not 1 <= dias <= 730:
            raise DatoNoValido("Los días van de 1 a 730.")
        conn.execute("UPDATE aviso_config SET dias = ? WHERE tipo = ?", (dias, tipo))
    if activo is not None:
        conn.execute("UPDATE aviso_config SET activo = ? WHERE tipo = ?", (int(bool(activo)), tipo))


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
                "SELECT ci.id AS cita_id, ci.inicio, se.nombre AS servicio, cl.* FROM cita ci"
                " JOIN cliente cl ON cl.id = ci.cliente_id JOIN servicio se ON se.id = ci.servicio_id"
                " WHERE ci.estado = 'pendiente' AND substr(ci.inicio, 1, 10) = ? ORDER BY ci.inicio", (manana,)
            ).fetchall():
                texto = _texto(activos, "recordatorio", {
                    "nombre": c["nombre"], "centro": nombre_centro, "servicio": c["servicio"],
                    "hora": c["inicio"][11:16], "dia": f"{manana[8:10]}/{manana[5:7]}/{manana[:4]}"})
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
                texto = _texto(activos, "resena", {"nombre": c["nombre"], "centro": nombre_centro})
                nuevos.append(_preparar(conn, "resena", f"resena:{c['id']}:{dia}", c, dia, texto))
    return [n for n in nuevos if n is not None]


def del_dia(conn: sqlite3.Connection, dia: str, estado: str | None = None) -> list[dict]:
    filtro, args = "", [dia]
    if estado is not None:
        if estado not in ESTADOS:
            raise DatoNoValido(f"Estado desconocido: «{estado}».")
        filtro, args = " AND a.estado = ?", [dia, estado]
    return [dict(f) for f in conn.execute(
        "SELECT a.id, a.tipo, a.cliente_id, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente, a.cita_id,"
        " a.canal, a.destino, a.texto, a.estado FROM aviso a JOIN cliente c ON c.id = a.cliente_id"
        " WHERE a.para_dia = ?" + filtro + " ORDER BY a.tipo, a.id", args)]


def marcar(conn: sqlite3.Connection, aviso_id: int, estado: str) -> None:
    """Recepción lo ha mandado a mano o lo descarta. Un aviso ya resuelto no cambia."""
    if estado not in ("hecho_a_mano", "descartado"):
        raise DatoNoValido("Un aviso se marca como «hecho_a_mano» o «descartado».")
    cur = conn.execute("UPDATE aviso SET estado = ? WHERE id = ? AND estado = 'preparado'", (estado, aviso_id))
    if cur.rowcount != 1:
        if not conn.execute("SELECT 1 FROM aviso WHERE id = ?", (aviso_id,)).fetchone():
            raise NoEncontrado(f"No existe el aviso {aviso_id}.")
        raise DatoNoValido("Ese aviso ya estaba resuelto.")
