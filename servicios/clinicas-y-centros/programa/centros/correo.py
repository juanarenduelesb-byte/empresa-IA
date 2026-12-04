"""Correo de los avisos, en modo de prueba: se compone entero y se guarda; no sale del ordenador.

El programa arma el mensaje como saldría (remitente del centro, destinatario, asunto, fecha, texto plano en
UTF-8) con la librería estándar `email` y lo guarda en la tabla `correo`, que hace de bandeja de salida y no se
cambia ni se borra. El aviso queda «enviado». **Nada se manda por internet**: el envío de verdad necesita la
cuenta de correo del centro y una decisión de los socios (ver el README del programa).

Reglas:
- Solo avisos «preparados» y solo a clientes con correo (el de la ficha en ese momento).
- Sin correo del centro (remitente) no se compone nada.
- Las cabeceras no admiten saltos de línea: un nombre de centro raro no puede colar otra cabecera.
- `enviar_automaticos` manda por correo los avisos preparados del día de los tipos que lo tienen encendido
  (`por_correo`), a quien tiene correo. Lo llama la pantalla «Hoy» al prepararlos, así que el recordatorio
  sale la víspera sin que nadie toque nada.
"""

from __future__ import annotations

import re
import sqlite3
from datetime import datetime
from email.message import EmailMessage
from email.utils import format_datetime, formataddr, make_msgid

from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

ASUNTOS = {
    "recordatorio": "Tu cita de mañana en {centro}",
    "cumpleanos": "¡Feliz cumpleaños de parte de {centro}!",
    "sin_venir": "Te echamos de menos en {centro}",
    "resena": "¿Qué tal tu visita a {centro}?",
    "sin_cobrar": "Visita pendiente de pago en {centro}",
}
_CORREO = re.compile(r"^[^@\s<>()\[\],;:\"]{1,64}@[A-Za-z0-9.-]{1,180}\.[A-Za-z]{2,24}$")


def validar_correo(direccion: str | None) -> str | None:
    direccion = (direccion or "").strip()
    if not direccion:
        return None
    if not _CORREO.match(direccion):
        raise DatoNoValido("Ese correo no parece válido (tiene que ser como nombre@dominio.es).")
    return direccion


def _linea(texto: str) -> str:
    """Sin saltos de línea ni caracteres de control en una cabecera."""
    return re.sub(r"[\x00-\x1f\x7f]+", " ", texto).strip()


def config(conn: sqlite3.Connection) -> dict:
    f = conn.execute("SELECT remitente, modo FROM correo_config WHERE id = 1").fetchone()
    return {"remitente": f["remitente"], "modo": f["modo"],
            "explicacion": "Modo de prueba: los correos se componen y se guardan aquí; no salen del ordenador."}


def cambiar_remitente(conn: sqlite3.Connection, remitente: str | None) -> None:
    conn.execute("UPDATE correo_config SET remitente = ? WHERE id = 1", (validar_correo(remitente),))


def componer(nombre_centro: str, remitente: str, para: str, nombre_cliente: str, tipo: str, texto: str,
             momento: datetime) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = formataddr((_linea(nombre_centro), remitente))
    msg["To"] = formataddr((_linea(nombre_cliente), para))
    msg["Subject"] = _linea(ASUNTOS.get(tipo, "Aviso de {centro}").replace("{centro}", nombre_centro))
    msg["Date"] = format_datetime(momento.astimezone())
    msg["Message-ID"] = make_msgid(domain=remitente.split("@", 1)[1])
    msg["Auto-Submitted"] = "auto-generated"
    msg.set_content(f"{texto}\n\n--\n{_linea(nombre_centro)}\n", charset="utf-8")
    return msg


def enviar_aviso(conn: sqlite3.Connection, aviso_id: int, persona_id: int | None,
                 momento: datetime | None = None) -> int:
    """Compone el correo de un aviso preparado, lo guarda en la bandeja y marca el aviso como enviado."""
    momento = momento or datetime.now()
    a = conn.execute(
        "SELECT a.id, a.tipo, a.texto, a.estado, a.cliente_id, c.email,"
        " TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente FROM aviso a"
        " JOIN cliente c ON c.id = a.cliente_id WHERE a.id = ?", (aviso_id,)).fetchone()
    if a is None:
        raise NoEncontrado(f"No existe el aviso {aviso_id}.")
    if a["estado"] != "preparado":
        raise DatoNoValido("Ese aviso ya estaba resuelto.")
    if not a["email"]:
        raise DatoNoValido(f"{a['cliente']} no tiene correo en su ficha: mándalo por WhatsApp o apúntalo como hecho.")
    remitente = conn.execute("SELECT remitente FROM correo_config WHERE id = 1").fetchone()["remitente"]
    if not remitente:
        raise DatoNoValido("Falta el correo del centro: ponlo en Gestión, Avisos.")
    centro = conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]
    msg = componer(centro, remitente, a["email"], a["cliente"], a["tipo"], a["texto"], momento)
    with transaccion(conn):
        correo_id = conn.execute(
            "INSERT INTO correo (aviso_id, cliente_id, para, asunto, cuerpo, mensaje, modo, persona_id, enviado_en)"
            " VALUES (?, ?, ?, ?, ?, ?, 'prueba', ?, ?)",
            (a["id"], a["cliente_id"], a["email"], msg["Subject"], a["texto"], msg.as_string(), persona_id,
             momento.isoformat(timespec="seconds"))).lastrowid
        cur = conn.execute("UPDATE aviso SET estado = 'enviado', resuelto_en = ? WHERE id = ? AND estado = 'preparado'",
                           (momento.isoformat(timespec="seconds"), a["id"]))
        if cur.rowcount != 1:
            raise DatoNoValido("Ese aviso ya estaba resuelto.")
    return correo_id


def enviar_automaticos(conn: sqlite3.Connection, dia: str, momento: datetime | None = None) -> list[int]:
    """Manda por correo (modo de prueba) los avisos preparados de `dia` de los tipos con `por_correo`."""
    if not conn.execute("SELECT remitente FROM correo_config WHERE id = 1").fetchone()["remitente"]:
        return []
    ids = [f["id"] for f in conn.execute(
        "SELECT a.id FROM aviso a JOIN aviso_config k ON k.tipo = a.tipo JOIN cliente c ON c.id = a.cliente_id"
        " WHERE a.para_dia = ? AND a.estado = 'preparado' AND k.activo = 1 AND k.por_correo = 1"
        " AND c.email IS NOT NULL AND c.email != '' ORDER BY a.id", (dia,))]
    return [enviar_aviso(conn, i, None, momento) for i in ids]


def bandeja(conn: sqlite3.Connection, limite: int = 50) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT co.id, co.aviso_id, co.cliente_id, co.para, co.asunto, co.cuerpo, co.modo, co.enviado_en,"
        " a.tipo, p.nombre AS persona FROM correo co LEFT JOIN aviso a ON a.id = co.aviso_id"
        " LEFT JOIN persona p ON p.id = co.persona_id ORDER BY co.id DESC LIMIT ?", (limite,))]


def mensaje(conn: sqlite3.Connection, correo_id: int) -> str:
    f = conn.execute("SELECT mensaje FROM correo WHERE id = ?", (correo_id,)).fetchone()
    if f is None:
        raise NoEncontrado(f"No existe el correo {correo_id}.")
    return f["mensaje"]
