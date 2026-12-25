"""Correo de los avisos: en modo de prueba (por defecto) o enviado de verdad con el servidor del propio centro.

El programa arma el mensaje como saldría (remitente del centro, destinatario, asunto, fecha, texto plano en
UTF-8) con la librería estándar `email` y lo guarda en la tabla `correo`, que hace de bandeja de salida y no se
cambia ni se borra.

- **Modo de prueba** (como viene): el correo se compone y se guarda; no sale del ordenador. El aviso queda
  «enviado».
- **Envío real** (C4, N7): el centro pone en Gestión su servidor de salida (SMTP: servidor, puerto, seguridad,
  usuario y contraseña), manda un correo de prueba a su propia dirección y, si sale bien, enciende el envío.
  Se usa `smtplib` de la librería estándar, con TLS verificado (`ssl.create_default_context`). Sin cifrar
  («ninguna») solo se admite contra el propio ordenador (`localhost`), que es como se prueba con un servidor
  simulado: una contraseña nunca viaja sin cifrar por la red. Cualquier cambio del servidor vuelve al modo de
  prueba hasta que se pruebe otra vez. Si un correo no sale, queda en la bandeja como «No salió» con el motivo
  en español, el aviso sigue preparado (para mandarlo por WhatsApp o reintentar) y los automáticos no lo
  reintentan solos. Si falla la conexión, la tanda automática se para ahí: no insiste con cada aviso.
- La contraseña del servidor se guarda **cifrada** con la clave del centro (D0, D-042; ver `cifrado.py`): en la
  base y en sus copias no está en claro, y solo se descifra en memoria para entregarla al servidor.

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
import smtplib
import socket
import sqlite3
import ssl
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from email.utils import format_datetime, formataddr, make_msgid

from . import avisos, cifrado
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

ASUNTOS = {
    "recordatorio": "Tu cita de mañana en {centro}",
    "cumpleanos": "¡Feliz cumpleaños de parte de {centro}!",
    "sin_venir": "Te echamos de menos en {centro}",
    "resena": "¿Qué tal tu visita a {centro}?",
    "sin_cobrar": "Visita pendiente de pago en {centro}",
    "revision": "Te toca la revisión en {centro}",
    "itv": "Tu ITV se acerca · {centro}",
    "revision_coche": "Le toca la revisión a tu coche · {centro}",
    "coche_listo": "Tu coche ya está listo en {centro}",
    "factura_sin_cobrar": "Factura pendiente de pago en {centro}",
    "obra_sin_cobrar": "Certificación de obra pendiente de pago · {centro}",
}
_ETIQUETA = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,62}[A-Za-z0-9])?"
_SERVIDOR = re.compile(rf"^(?=.{{1,253}}$){_ETIQUETA}(?:\.{_ETIQUETA})*$")
LOCALES = {"localhost", "127.0.0.1"}
ESPERA_SEGUNDOS = 10  # lo más que se espera al servidor de correo en cada paso
SEGURIDAD = {"ssl": "SSL/TLS (normalmente el puerto 465)", "starttls": "STARTTLS (normalmente el puerto 587)",
             "ninguna": "Sin cifrar (solo para probar en este ordenador)"}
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
    """Lo que ve la pantalla. La contraseña nunca sale: solo si hay una puesta."""
    f = conn.execute("SELECT * FROM correo_config WHERE id = 1").fetchone()
    real = f["modo"] == "real"
    return {
        "remitente": f["remitente"], "modo": f["modo"], "servidor": f["servidor"], "puerto": f["puerto"],
        "seguridad": f["seguridad"], "usuario": f["usuario"], "tiene_contrasena": bool(f["contrasena"]),
        "probado_en": f["probado_en"], "seguridades": SEGURIDAD,
        "explicacion": ("Envío real: los correos salen con el servidor de correo del centro." if real else
                        "Modo de prueba: los correos se componen y se guardan aquí; no salen del ordenador."),
    }


def cambiar_remitente(conn: sqlite3.Connection, remitente: str | None) -> None:
    """Cambiar el remitente vuelve al modo de prueba: hay que probar otra vez que el servidor lo acepta."""
    remitente = validar_correo(remitente)
    actual = conn.execute("SELECT remitente FROM correo_config WHERE id = 1").fetchone()["remitente"]
    if remitente != actual:
        conn.execute("UPDATE correo_config SET remitente = ?, modo = 'prueba', probado_en = NULL WHERE id = 1",
                     (remitente,))


def cambiar_servidor(conn: sqlite3.Connection, servidor: str | None, puerto: int | None, seguridad: str,
                     usuario: str | None, contrasena: str | None) -> None:
    """Guarda el servidor de salida. `contrasena=None` deja la que hay; "" la quita.

    Siempre vuelve al modo de prueba: el envío real se enciende solo tras un correo de prueba que sale bien.
    """
    servidor = (servidor or "").strip().lower() or None
    usuario = (usuario or "").strip() or None
    if seguridad not in SEGURIDAD:
        raise DatoNoValido("La seguridad es «ssl», «starttls» o «ninguna».")
    if servidor is None:
        conn.execute("UPDATE correo_config SET servidor = NULL, puerto = NULL, usuario = NULL, contrasena = NULL,"
                     " seguridad = 'starttls', modo = 'prueba', probado_en = NULL WHERE id = 1")
        return
    if not _SERVIDOR.match(servidor):
        raise DatoNoValido("El servidor tiene que ser un nombre como smtp.tuproveedor.es, sin «https://» ni espacios.")
    if puerto is None or not 1 <= int(puerto) <= 65535:
        raise DatoNoValido("El puerto es un número entre 1 y 65535 (lo habitual: 465 con SSL o 587 con STARTTLS).")
    if seguridad == "ninguna" and servidor not in LOCALES:
        raise DatoNoValido("Sin cifrar solo se puede con un servidor en este mismo ordenador: la contraseña "
                           "viajaría a la vista. Elige SSL o STARTTLS.")
    if usuario and len(usuario) > 200:
        raise DatoNoValido("El usuario es demasiado largo.")
    if contrasena is not None and len(contrasena) > 200:
        raise DatoNoValido("La contraseña es demasiado larga.")
    if contrasena is None:
        contrasena = conn.execute("SELECT contrasena FROM correo_config WHERE id = 1").fetchone()["contrasena"]
    elif contrasena:
        contrasena = cifrado.cifrar_texto(contrasena, cifrado.clave_de(conn))  # D0: nunca en claro en la base
    conn.execute("UPDATE correo_config SET servidor = ?, puerto = ?, seguridad = ?, usuario = ?, contrasena = ?,"
                 " modo = 'prueba', probado_en = NULL WHERE id = 1",
                 (servidor, int(puerto), seguridad, usuario, contrasena or None))


def contrasena(conn: sqlite3.Connection) -> str | None:
    """La contraseña del correo, descifrada con la clave del centro solo para entregarla al servidor."""
    guardada = conn.execute("SELECT contrasena FROM correo_config WHERE id = 1").fetchone()["contrasena"]
    try:
        return cifrado.descifrar_texto(guardada, cifrado.clave_de(conn))
    except DatoNoValido:
        raise NoSalio("No se puede leer la contraseña del correo con la clave de este ordenador (¿se restauró una "
                      "copia de otro?). Vuelve a escribirla en Gestión, Avisos.", True) from None


def cifrar_contrasena_guardada(conn: sqlite3.Connection, clave_anterior: bytes | None = None) -> str:
    """Al arrancar y tras restaurar: deja la contraseña cifrada con la clave de este ordenador.

    Las de antes de D0 (en claro) se cifran; las cifradas con otra clave (`clave_anterior`, la de la copia
    restaurada) se pasan a la de este ordenador. Si no se puede leer, se borra y el correo vuelve a prueba.
    Devuelve «nada», «cifrada», «igual» o «borrada».
    """
    fila = conn.execute("SELECT contrasena FROM correo_config WHERE id = 1").fetchone()
    guardada = fila["contrasena"] if fila else None
    if not guardada:
        return "nada"
    clave = cifrado.clave_de(conn)
    if not guardada.startswith(cifrado.PREFIJO_TEXTO):
        texto = guardada
    else:
        texto = None
        for k in (clave, clave_anterior):
            try:
                texto = cifrado.descifrar_texto(guardada, k) if k else None
            except DatoNoValido:
                continue
            if texto is not None:
                if k == clave:
                    return "igual"
                break
    if texto is None:
        conn.execute("UPDATE correo_config SET contrasena = NULL, modo = 'prueba', probado_en = NULL WHERE id = 1")
        return "borrada"
    conn.execute("UPDATE correo_config SET contrasena = ? WHERE id = 1", (cifrado.cifrar_texto(texto, clave),))
    return "cifrada"


def cambiar_modo(conn: sqlite3.Connection, modo: str) -> None:
    """Enciende o apaga el envío real. Encenderlo pide un correo de prueba que haya salido bien."""
    if modo not in ("prueba", "real"):
        raise DatoNoValido("El modo es «prueba» o «real».")
    f = conn.execute("SELECT remitente, servidor, probado_en FROM correo_config WHERE id = 1").fetchone()
    if modo == "real" and not (f["remitente"] and f["servidor"] and f["probado_en"]):
        raise DatoNoValido("Antes de encender el envío real, pon el correo y el servidor del centro y manda un "
                           "correo de prueba que llegue.")
    conn.execute("UPDATE correo_config SET modo = ? WHERE id = 1", (modo,))


def componer(nombre_centro: str, remitente: str, para: str, nombre_cliente: str, tipo: str, texto: str,
             momento: datetime, asunto: str | None = None) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = formataddr((_linea(nombre_centro), remitente))
    msg["To"] = formataddr((_linea(nombre_cliente), para))
    msg["Subject"] = _linea(asunto or ASUNTOS.get(tipo, "Aviso de {centro}").replace("{centro}", nombre_centro))
    msg["Date"] = format_datetime(momento.astimezone())
    msg["Message-ID"] = make_msgid(domain=remitente.split("@", 1)[1])
    msg["Auto-Submitted"] = "auto-generated"
    msg.set_content(f"{texto}\n\n--\n{_linea(nombre_centro)}\n", charset="utf-8")
    return msg


class NoSalio(DatoNoValido):
    """El servidor de correo no aceptó el mensaje. `conexion` dice si ni siquiera se pudo hablar con él."""

    def __init__(self, motivo: str, conexion: bool):
        super().__init__(motivo)
        self.motivo = motivo
        self.conexion = conexion


def _entregar(cfg: sqlite3.Row, msg: EmailMessage, clave_correo: str | None = None) -> None:
    """Entrega el mensaje al servidor del centro. Traduce cada fallo a una frase en español (`NoSalio`)."""
    servidor, puerto, seguridad = cfg["servidor"], cfg["puerto"], cfg["seguridad"]
    if seguridad == "ninguna" and servidor not in LOCALES:  # la base no debería tenerlo; por si acaso
        raise NoSalio("Sin cifrar solo se manda a un servidor de este ordenador.", True)
    contexto = ssl.create_default_context()
    hablando = False
    try:
        if seguridad == "ssl":
            smtp = smtplib.SMTP_SSL(servidor, puerto, timeout=ESPERA_SEGUNDOS, context=contexto)
        else:
            smtp = smtplib.SMTP(servidor, puerto, timeout=ESPERA_SEGUNDOS)
        with smtp:
            if seguridad == "starttls":
                smtp.starttls(context=contexto)
            hablando = True
            if cfg["usuario"]:
                smtp.login(cfg["usuario"], clave_correo or "")
            smtp.send_message(msg)
    except smtplib.SMTPAuthenticationError as e:
        raise NoSalio("El servidor no acepta el usuario o la contraseña. Si tu proveedor lo pide, usa una "
                      "contraseña de aplicación.", True) from e
    except smtplib.SMTPNotSupportedError as e:
        raise NoSalio("El servidor no admite esa seguridad o pide usuario y contraseña: revisa la seguridad "
                      "(SSL o STARTTLS) y el usuario.", True) from e
    except smtplib.SMTPRecipientsRefused as e:
        raise NoSalio(f"El servidor no acepta la dirección {msg['To'].addresses[0].addr_spec}: revisa el correo "
                      "de la ficha.", False) from e
    except smtplib.SMTPSenderRefused as e:
        raise NoSalio("El servidor no deja mandar con ese remitente: tiene que ser una dirección de tu cuenta.",
                      True) from e
    except smtplib.SMTPResponseException as e:
        texto = e.smtp_error.decode("utf-8", "replace") if isinstance(e.smtp_error, bytes) else str(e.smtp_error)
        raise NoSalio(f"El servidor de correo ha respondido {e.smtp_code}: {_linea(texto)[:200]}", not hablando) from e
    except ssl.SSLCertVerificationError as e:
        raise NoSalio(f"El certificado de {servidor} no es válido: no se manda nada a un servidor que no se "
                      "puede comprobar.", True) from e
    except ssl.SSLError as e:
        raise NoSalio("No se ha podido cifrar la conexión: revisa la seguridad y el puerto (SSL suele ir con 465 "
                      "y STARTTLS con 587).", True) from e
    except socket.gaierror as e:
        raise NoSalio(f"No se encuentra el servidor {servidor}: revisa el nombre y que haya internet.", True) from e
    except TimeoutError as e:
        raise NoSalio(f"{servidor} no contesta (más de {ESPERA_SEGUNDOS} segundos): revisa el puerto y que haya "
                      "internet.", True) from e
    except smtplib.SMTPServerDisconnected as e:
        raise NoSalio(f"{servidor} ha cortado la conexión: revisa la seguridad y el puerto.", True) from e
    except smtplib.SMTPException as e:
        raise NoSalio(f"El servidor de correo no ha aceptado el mensaje ({type(e).__name__}).", not hablando) from e
    except OSError as e:
        raise NoSalio(f"No se ha podido conectar con {servidor}, puerto {puerto}: revisa el servidor, el puerto "
                      "y que haya internet.", True) from e


def _guardar(conn, msg: EmailMessage, aviso_id, cliente_id, para, cuerpo, modo, resultado, error, persona_id,
             momento: datetime) -> int:
    return conn.execute(
        "INSERT INTO correo (aviso_id, cliente_id, para, asunto, cuerpo, mensaje, modo, resultado, error, persona_id,"
        " enviado_en) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (aviso_id, cliente_id, para, msg["Subject"], cuerpo, msg.as_string(), modo, resultado, error, persona_id,
         momento.isoformat(timespec="seconds"))).lastrowid


def probar(conn: sqlite3.Connection, persona_id: int | None, momento: datetime | None = None) -> int:
    """Manda un correo de prueba a la dirección del propio centro. Si sale, apunta la hora (permite encender)."""
    momento = momento or datetime.now()
    cfg = conn.execute("SELECT * FROM correo_config WHERE id = 1").fetchone()
    if not cfg["remitente"]:
        raise DatoNoValido("Falta el correo del centro: ponlo arriba.")
    if not cfg["servidor"]:
        raise DatoNoValido("Falta el servidor de salida del centro.")
    centro = conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]
    texto = (f"Este es el correo de prueba del programa de {centro}. Si lo estás leyendo, el envío de avisos por "
             f"correo funciona: ya puedes encenderlo en Gestión, Avisos.")
    msg = componer(centro, cfg["remitente"], cfg["remitente"], centro, "prueba", texto, momento,
                   asunto="Correo de prueba del programa")
    try:
        _entregar(cfg, msg, contrasena(conn))
    except NoSalio as e:
        with transaccion(conn):
            _guardar(conn, msg, None, None, cfg["remitente"], texto, "real", "fallido", e.motivo, persona_id, momento)
        raise
    with transaccion(conn):
        correo_id = _guardar(conn, msg, None, None, cfg["remitente"], texto, "real", "enviado", None, persona_id,
                             momento)
        conn.execute("UPDATE correo_config SET probado_en = ? WHERE id = 1", (momento.isoformat(timespec="seconds"),))
    return correo_id


def _asunto_recordatorio(conn: sqlite3.Connection, a: sqlite3.Row, centro: str) -> str | None:
    """«Tu cita del lunes 18/01…» cuando el recordatorio sale antes de la víspera porque mañana está cerrado."""
    if a["tipo"] != "recordatorio":
        return None
    dia = date.fromisoformat(conn.execute("SELECT inicio FROM cita WHERE id = ?", (a["cita_id"],)).fetchone()[0][:10])
    if dia == date.fromisoformat(a["para_dia"]) + timedelta(days=1):
        return None
    return f"Tu cita del {avisos.dia_en_palabras(dia)} en {centro}"


def enviar_aviso(conn: sqlite3.Connection, aviso_id: int, persona_id: int | None,
                 momento: datetime | None = None) -> int:
    """Compone el correo de un aviso preparado y lo guarda (prueba) o lo manda (real).

    Si sale (o se guarda), el aviso queda enviado. Si el servidor no lo acepta, queda apuntado como «fallido»
    con el motivo y se lanza `NoSalio`: el aviso sigue preparado.
    """
    momento = momento or datetime.now()
    a = conn.execute(
        "SELECT a.id, a.tipo, a.texto, a.estado, a.cliente_id, a.clave, a.cita_id, a.orden_id, a.factura_id,"
        " a.para_dia, c.email,"
        " TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente FROM aviso a"
        " JOIN cliente c ON c.id = a.cliente_id WHERE a.id = ?", (aviso_id,)).fetchone()
    if a is None:
        raise NoEncontrado(f"No existe el aviso {aviso_id}.")
    if a["estado"] != "preparado":
        raise DatoNoValido("Ese aviso ya estaba resuelto.")
    if not avisos.vigente(conn, a):
        raise DatoNoValido("Ese aviso ya no vale: la cita, el cobro o el permiso del cliente han cambiado desde que se"
                           " preparó.")
    if not a["email"]:
        raise DatoNoValido(f"{a['cliente']} no tiene correo en su ficha: mándalo por WhatsApp o apúntalo como hecho.")
    cfg = conn.execute("SELECT * FROM correo_config WHERE id = 1").fetchone()
    if not cfg["remitente"]:
        raise DatoNoValido("Falta el correo del centro: ponlo en Gestión, Avisos.")
    centro = conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]
    real = cfg["modo"] == "real"
    try:
        msg = componer(centro, cfg["remitente"], a["email"], a["cliente"], a["tipo"], a["texto"], momento,
                       asunto=_asunto_recordatorio(conn, a, centro))
    except ValueError:  # una dirección con «ñ» o sin arroba, de antes de comprobarlas al guardar la ficha
        raise NoSalio(f"El correo de {a['cliente']} («{a['email']}») no es válido: corrígelo en su ficha.",
                      False) from None
    if real:
        try:
            _entregar(cfg, msg, contrasena(conn))
        except NoSalio as e:
            with transaccion(conn):
                _guardar(conn, msg, a["id"], a["cliente_id"], a["email"], a["texto"], "real", "fallido", e.motivo,
                         persona_id, momento)
            raise
    with transaccion(conn):
        correo_id = _guardar(conn, msg, a["id"], a["cliente_id"], a["email"], a["texto"],
                             "real" if real else "prueba", "enviado" if real else "guardado", None, persona_id,
                             momento)
        cur = conn.execute("UPDATE aviso SET estado = 'enviado', resuelto_en = ? WHERE id = ? AND estado = 'preparado'",
                           (momento.isoformat(timespec="seconds"), a["id"]))
        if cur.rowcount != 1:
            raise DatoNoValido("Ese aviso ya estaba resuelto.")
    return correo_id


def enviar_automaticos(conn: sqlite3.Connection, dia: str, momento: datetime | None = None) -> list[int]:
    """Manda por correo los avisos preparados de `dia` de los tipos con `por_correo`, a quien tiene correo.

    En envío real, un aviso cuyo correo ya falló no se reintenta solo (se reintenta desde la bandeja) y, si no
    se puede ni conectar con el servidor, se para la tanda. Devuelve los ids de los correos que salieron.
    """
    if not conn.execute("SELECT remitente FROM correo_config WHERE id = 1").fetchone()["remitente"]:
        return []
    ids = [f["id"] for f in conn.execute(
        "SELECT a.id FROM aviso a JOIN aviso_config k ON k.tipo = a.tipo JOIN cliente c ON c.id = a.cliente_id"
        " WHERE a.para_dia = ? AND a.estado = 'preparado' AND k.activo = 1 AND k.por_correo = 1"
        " AND c.email IS NOT NULL AND c.email != ''"
        " AND NOT EXISTS (SELECT 1 FROM correo co WHERE co.aviso_id = a.id AND co.resultado = 'fallido')"
        " ORDER BY a.id", (dia,))]
    hechos = []
    for i in ids:
        if not avisos.vigente(conn, conn.execute("SELECT * FROM aviso WHERE id = ?", (i,)).fetchone()):
            continue
        try:
            hechos.append(enviar_aviso(conn, i, None, momento))
        except NoSalio as e:
            if e.conexion:
                break
    return hechos


def bandeja(conn: sqlite3.Connection, limite: int = 50) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT co.id, co.aviso_id, co.cliente_id, co.para, co.asunto, co.cuerpo, co.modo, co.resultado, co.error,"
        " co.enviado_en, a.tipo, a.estado AS estado_aviso, p.nombre AS persona"
        " FROM correo co LEFT JOIN aviso a ON a.id = co.aviso_id"
        " LEFT JOIN persona p ON p.id = co.persona_id ORDER BY co.id DESC LIMIT ?", (limite,))]


def mensaje(conn: sqlite3.Connection, correo_id: int) -> str:
    f = conn.execute("SELECT mensaje FROM correo WHERE id = ?", (correo_id,)).fetchone()
    if f is None:
        raise NoEncontrado(f"No existe el correo {correo_id}.")
    return f["mensaje"]
