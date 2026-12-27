"""Avisos con interruptor: recordatorio la víspera, cumpleaños, clientes sin venir y petición de reseña.

**Solo se preparan; el programa no envía nada.** Cada aviso queda en la lista del día con el texto, el canal
(teléfono o correo) y el destino, y recepción lo manda a mano o lo descarta. Los textos son plantillas fijas
(sin IA) que el centro puede cambiar desde Gestión. Todos los tipos empiezan apagados.

Reglas:
- Recordatorio: citas pendientes de mañana. Es parte del servicio y no pide aceptar comunicaciones
  comerciales (hipótesis: que lo confirme el abogado antes de vender).
- Recordatorio, y mañana no se abre (repaso del 24/12): el sábado se preparan también los del lunes si el domingo está
  cerrado, y lo mismo antes de un festivo, porque ese día no habrá nadie para mandarlos. Hasta `DIAS_CERRADO` días. El
  texto dice el día («el lunes 18/01») donde diría «mañana».
- **Lo que ya no vale no se manda** (repaso del 24/12): entre que se prepara y se manda, la cita se puede anular o
  mover, la visita cobrar o el cliente retirar su permiso. Ese aviso deja de salir y tampoco va por correo (`vigente`).
- Veterinaria: nada de recordar la cita de un animal de baja, ni «hace tiempo que no te vemos» a quien ya no tiene
  ningún animal de alta (puede haber muerto).
- Recordatorio de una sesión online (PS2): lleva el enlace de videollamada de quien atiende, con el hueco
  {videollamada} o, si el texto del centro no lo pone, al final.
- Cumpleaños, sin venir y reseña son comerciales: solo a quien tiene `acepta_comunicaciones`.
- Cumpleaños: el día del cumpleaños; quien nació un 29 de febrero, el 28 en los años no bisiestos.
- Sin venir: la última cita hecha fue hace `dias` o más (60 por defecto) y no tiene ninguna cita pendiente
  de hoy en adelante. Como mucho `SIN_VENIR_AL_DIA` cada día, primero quien vino hace menos: si no, el primer día de un
  centro con años de clientes salían más de mil, y con «también por correo» salían todos de golpe.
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

Taller (T13, TA4). Cuatro tipos más, solo con datos del taller (en los demás centros no hay coches ni órdenes y no
sale nada). **Nada sale solo**: se preparan igual y recepción los manda con un toque; no pueden ir «también por
correo» automático (lo impide la base, migración 0044). Van al dueño actual del coche (el cliente de la ficha) o al
cliente de la orden o de la factura.
- ITV (`itv`) y revisión (`revision_coche`): desde `dias` antes (30, el mismo plazo con el que avisa la ficha,
  `vehiculos.AVISO_DIAS`) hasta el mismo día de la fecha apuntada a mano en la ficha del coche. Uno por fecha: si se
  apunta otra, otro aviso. Ni a coches de baja ni a los que están ahora en el taller (orden abierta). Son
  comerciales: solo a quien tiene `acepta_comunicaciones` (hipótesis para el abogado; la ITV no la hace el taller).
- Coche listo (`coche_listo`): al pasar la orden a «listo» (`orden_taller.cambiar_estado`) y, si se enciende con
  coches ya listos, el primer día que se generen. Uno por cada vez que pasa a «listo». Pide que traiga el resguardo
  de depósito, que hace falta para retirar el coche (RD 1457/1986, art. 14.7.2). Parte del servicio. Avisar al
  cliente de que está reparado es lo que hace correr los tres días hábiles de la estancia (art. 15.2): eso se apunta
  en la orden («Avisos al cliente», `garantia_taller.avisar`), no aquí, porque solo recepción sabe si se lo dijo.
- Factura sin cobrar (`factura_sin_cobrar`): la factura del taller vigente al cliente con algo pendiente
  (`factura_taller.pendiente`), a los `dias` (7) de su fecha y otra vez cada `dias`. La de la aseguradora en un
  siniestro con dos facturas no se le reclama al cliente. Parte del servicio.

Reformas (R5, RE5). Un tipo más, solo con datos de obras, y como los del taller **nada sale solo** (lo impide la base,
migración 0053): se prepara y la oficina lo manda a mano.
- Certificación sin cobrar (`obra_sin_cobrar`): la factura de una certificación vigente con algo pendiente
  (`certificacion_obra.sin_cobrar`), al cliente de la obra, a los `dias` (15) de su fecha y otra vez cada `dias`. Los
  15 días son una hipótesis nuestra (ninguna de las páginas leídas en R0 ni en R5 describe avisos de cobro): cada
  empresa pone los suyos. El texto pide pagar por transferencia o con tarjeta, que son formas que el 10 % del art.
  91.Uno.2.10.º a) de la Ley 37/1992 admite. Parte del servicio.
"""

from __future__ import annotations

import calendar
import re
import sqlite3
from datetime import date, datetime, timedelta

from . import agenda, revisiones
from .caja import SQL_CITA_COBRADA
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

TIPOS = ("recordatorio", "cumpleanos", "sin_venir", "resena", "sin_cobrar", "revision",
         "itv", "revision_coche", "coche_listo", "factura_sin_cobrar", "obra_sin_cobrar")
TIPOS_TALLER = ("itv", "revision_coche", "coche_listo", "factura_sin_cobrar")  # T13: solo a mano, nunca solos
TIPOS_OBRA = ("obra_sin_cobrar",)  # R5: solo a mano, nunca solos
SOLO_A_MANO = TIPOS_TALLER + TIPOS_OBRA
ESTADOS = ("preparado", "hecho_a_mano", "descartado", "enviado")
DIAS_SIN_COBRAR = 90  # más atrás no se reclama desde aquí
DIAS_CERRADO = 7  # hasta cuántos días por delante se busca el próximo día abierto para el recordatorio
SIN_VENIR_AL_DIA = 20  # lo que se puede mandar a mano en un rato; el resto, los días siguientes
COMERCIALES = ("cumpleanos", "sin_venir", "resena", "itv", "revision_coche")  # solo a quien acepta comunicaciones
DIAS_SEMANA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
# «mañana» como día, no «por la mañana» ni «esta mañana».
_MANANA = re.compile(r"(?<!\bla )(?<!\besta )\bmañana\b", re.IGNORECASE)
# Clientes de veterinaria a los que ya no les queda ningún animal de alta.
SIN_ANIMALES = ("EXISTS (SELECT 1 FROM animal an WHERE an.cliente_id = {c}.id) AND NOT EXISTS"
                " (SELECT 1 FROM animal an WHERE an.cliente_id = {c}.id AND an.baja IS NULL)")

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
    "itv": "Hola, {nombre}. La ITV de tu {coche} ({matricula}) caduca el {dia}. Si quieres, en {centro} lo "
           "revisamos antes: escríbenos o llámanos y te damos hora.",
    "revision_coche": "Hola, {nombre}. Hacia el {dia} le toca la revisión a tu {coche} ({matricula}). Escríbenos o "
                      "llámanos y te damos hora en {centro}.",
    "coche_listo": "Hola, {nombre}. Tu {coche} ({matricula}) ya está listo en {centro}. Cuando vengas a recogerlo, "
                   "trae el resguardo de depósito, por favor.",
    "factura_sin_cobrar": "Hola, {nombre}. En {centro} nos consta pendiente de pago {importe} de la factura "
                          "{factura} del {dia} ({coche}, {matricula}). Puedes pagarla en el taller o escribirnos y "
                          "te decimos cómo.",
    "obra_sin_cobrar": "Hola, {nombre}. En {centro} nos consta pendiente de pago {importe} de la factura {factura} "
                       "del {dia}, de la certificación {certificacion} de la obra {obra}. Puedes pagarla por "
                       "transferencia o con tarjeta; si tienes cualquier duda, escríbenos.",
}
HUECOS = {
    "recordatorio": ("nombre", "centro", "servicio", "hora", "dia", "videollamada"),
    "cumpleanos": ("nombre", "centro"),
    "sin_venir": ("nombre", "centro"),
    "resena": ("nombre", "centro", "enlace"),
    "sin_cobrar": ("nombre", "centro", "dia", "servicio", "importe"),
    "revision": ("nombre", "centro", "dia", "profesional"),
    "itv": ("nombre", "centro", "dia", "coche", "matricula"),
    "revision_coche": ("nombre", "centro", "dia", "coche", "matricula"),
    "coche_listo": ("nombre", "centro", "coche", "matricula", "orden"),
    "factura_sin_cobrar": ("nombre", "centro", "dia", "coche", "matricula", "factura", "importe"),
    "obra_sin_cobrar": ("nombre", "centro", "dia", "obra", "certificacion", "factura", "importe"),
}
CON_DIAS = ("sin_venir", "resena", "sin_cobrar", "revision", "itv", "revision_coche", "factura_sin_cobrar",
            "obra_sin_cobrar")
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


def config(conn: sqlite3.Connection, taller: bool | None = None, obras: bool | None = None) -> list[dict]:
    """Los tipos de aviso con su estado. `taller=False` quita los del taller y `obras=False` los de obras (None:
    todos)."""
    return [{**dict(f), "activo": bool(f["activo"]), "por_correo": bool(f["por_correo"]),
             "texto_programa": TEXTOS[f["tipo"]], "solo_a_mano": f["tipo"] in SOLO_A_MANO,
             "texto_actual": f["texto"] or TEXTOS[f["tipo"]], "huecos": list(HUECOS[f["tipo"]])}
            for f in conn.execute("SELECT * FROM aviso_config ORDER BY tipo")
            if (taller is not False or f["tipo"] not in TIPOS_TALLER)
            and (obras is not False or f["tipo"] not in TIPOS_OBRA)]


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
        if por_correo and tipo in SOLO_A_MANO:
            raise DatoNoValido("Los avisos del taller no salen solos: se preparan y recepción los manda con un toque "
                               "(por WhatsApp o, uno a uno, por correo).")
        if por_correo is not None:
            conn.execute("UPDATE aviso_config SET por_correo = ? WHERE tipo = ?", (int(bool(por_correo)), tipo))
        if dias is not None:
            if tipo not in CON_DIAS:
                raise DatoNoValido("Solo «sin venir», «reseña», «sin cobrar», las revisiones, la ITV y las "
                                   "facturas sin cobrar tienen días.")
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


def _preparar(conn, tipo, clave, cliente, para_dia, texto, cita_id=None, orden_id=None, vehiculo_id=None,
              factura_id=None) -> int | None:
    contacto = _contacto(cliente)
    if contacto is None:
        return None
    cur = conn.execute(
        "INSERT OR IGNORE INTO aviso (tipo, clave, cliente_id, cita_id, para_dia, canal, destino, texto, generado_en,"
        " orden_id, vehiculo_id, factura_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (tipo, clave, cliente["id"], cita_id, para_dia, contacto[0], contacto[1], texto,
         datetime.now().isoformat(timespec="seconds"), orden_id, vehiculo_id, factura_id),
    )
    return cur.lastrowid if cur.rowcount == 1 else None


def descartar_caducados(conn: sqlite3.Connection) -> int:
    """Descarta los avisos preparados que ya no son verdad: el recordatorio de una cita anulada o movida, la revisión
    que ya tiene cita (o se quitó) y lo comercial de quien ya no lo acepta. Devuelve cuántos."""
    fuera = [f["id"] for f in conn.execute(
        "SELECT a.id FROM aviso a JOIN cliente cl ON cl.id = a.cliente_id LEFT JOIN cita ci ON ci.id = a.cita_id"
        " WHERE a.estado = 'preparado' AND ("
        " (a.tipo = 'recordatorio' AND a.cita_id IS NOT NULL AND (ci.estado != 'pendiente'"
        "  OR a.clave != 'recordatorio:' || ci.id || ':' || ci.inicio))"
        " OR (a.tipo IN ('cumpleanos', 'sin_venir', 'resena') AND cl.acepta_comunicaciones = 0))")]
    fuera += [f["id"] for f in conn.execute(
        "SELECT * FROM aviso WHERE tipo = 'revision' AND estado = 'preparado'").fetchall() if not vigente(conn, f)]
    ahora = datetime.now().isoformat(timespec="seconds")
    conn.executemany("UPDATE aviso SET estado = 'descartado', resuelto_en = ? WHERE id = ?",
                     [(ahora, i) for i in fuera])
    return len(fuera)


def dias_a_recordar(conn: sqlite3.Connection, hoy: date) -> list[date]:
    """Los días cuyas citas se recuerdan hoy: mañana y, si mañana no se abre, hasta el próximo día abierto incluido."""
    dias = [hoy + timedelta(days=n) for n in range(1, DIAS_CERRADO + 1)]
    for i, d in enumerate(dias):
        if agenda.tramos_del_dia(conn, d):
            return dias[:i + 1]
    return dias[:1]


def dia_en_palabras(d: date) -> str:
    return f"{DIAS_SEMANA[d.weekday()]} {d.day:02d}/{d.month:02d}"


def _plantilla_para(plantilla: str, d: date, hoy: date) -> str:
    """El texto del recordatorio con el día en vez de «mañana» cuando la cita no es mañana."""
    if d == hoy + timedelta(days=1):
        return plantilla
    nueva, cambios = _MANANA.subn(f"el {dia_en_palabras(d)}", plantilla)
    if not cambios and "{dia}" not in plantilla:  # el texto del centro no dice qué día: se añade
        nueva += f" Es el {dia_en_palabras(d)}."
    return nueva


def vigente(conn: sqlite3.Connection, aviso: sqlite3.Row | dict) -> bool:
    """¿Sigue teniendo sentido mandar este aviso preparado? (repaso del 24/12)."""
    tipo = aviso["tipo"]
    if tipo in COMERCIALES and not conn.execute("SELECT acepta_comunicaciones FROM cliente WHERE id = ?",
                                                (aviso["cliente_id"],)).fetchone()[0]:
        return False
    if tipo == "recordatorio":
        return conn.execute(
            "SELECT 1 FROM cita ci LEFT JOIN animal an ON an.id = ci.animal_id WHERE ci.id = ? AND ci.estado ="
            " 'pendiente' AND ? = 'recordatorio:' || ci.id || ':' || ci.inicio AND an.baja IS NULL",
            (aviso["cita_id"], aviso["clave"])).fetchone() is not None
    if tipo == "sin_cobrar":
        return conn.execute(
            "SELECT 1 FROM cita ci WHERE ci.id = ? AND ci.estado IN ('pendiente', 'hecha') AND ci.llego_en IS NOT NULL"
            " AND NOT " + SQL_CITA_COBRADA, (aviso["cita_id"],)).fetchone() is not None
    if tipo == "sin_venir":
        return conn.execute(
            "SELECT 1 FROM cliente cl WHERE cl.id = ? AND NOT (" + SIN_ANIMALES.format(c="cl") + ")"
            " AND NOT EXISTS (SELECT 1 FROM cita p WHERE p.cliente_id = cl.id AND p.estado = 'pendiente'"
            "                 AND substr(p.inicio, 1, 10) >= ?)",
            (aviso["cliente_id"], aviso["para_dia"])).fetchone() is not None
    if tipo == "revision":
        r = revisiones.actual(conn, aviso["cliente_id"])
        return r is not None and r["cita"] is None and aviso["clave"] == f"revision:{r['id']}"
    if tipo == "coche_listo":
        return conn.execute("SELECT 1 FROM orden WHERE id = ? AND estado = 'listo'",
                            (aviso["orden_id"],)).fetchone() is not None
    if tipo == "factura_sin_cobrar":
        from . import factura_taller  # aquí, para no hacer un ciclo
        return factura_taller.pendiente(conn, aviso["factura_id"]) > 0
    if tipo == "obra_sin_cobrar":
        from . import certificacion_obra  # aquí, para no hacer un ciclo
        return certificacion_obra.pendiente(conn, aviso["factura_id"]) > 0
    return True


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
        descartar_caducados(conn)
        if "recordatorio" in activos:
            dias = dias_a_recordar(conn, hoy)
            plantilla = activos["recordatorio"]["texto"] or TEXTOS["recordatorio"]
            for c in conn.execute(
                "SELECT ci.id AS cita_id, ci.inicio, se.nombre AS servicio,"
                " CASE WHEN se.online = 1 THEN pe.enlace_video END AS videollamada, cl.* FROM cita ci"
                " JOIN cliente cl ON cl.id = ci.cliente_id JOIN servicio se ON se.id = ci.servicio_id"
                " JOIN persona pe ON pe.id = ci.persona_id"
                " LEFT JOIN animal an ON an.id = ci.animal_id"
                " WHERE ci.estado = 'pendiente' AND substr(ci.inicio, 1, 10) BETWEEN ? AND ? AND an.baja IS NULL"
                " ORDER BY ci.inicio", (dias[0].isoformat(), dias[-1].isoformat())
            ).fetchall():
                el_dia = date.fromisoformat(c["inicio"][:10])
                texto = componer(_plantilla_para(plantilla, el_dia, hoy), {
                    "nombre": c["nombre"], "centro": nombre_centro, "servicio": c["servicio"],
                    "hora": c["inicio"][11:16], "dia": _es(c["inicio"]),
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
            quedan = SIN_VENIR_AL_DIA - conn.execute(
                "SELECT COUNT(*) FROM aviso WHERE tipo = 'sin_venir' AND para_dia = ?", (dia,)).fetchone()[0]
            for c in conn.execute(
                "SELECT * FROM (SELECT cl.*, (SELECT u.id FROM cita u WHERE u.cliente_id = cl.id AND u.estado = 'hecha'"
                "  ORDER BY u.inicio DESC, u.id DESC LIMIT 1) AS ultima_cita FROM cliente cl"
                "  WHERE cl.acepta_comunicaciones = 1) x"
                " WHERE x.ultima_cita IS NOT NULL"
                " AND (SELECT substr(inicio, 1, 10) FROM cita WHERE id = x.ultima_cita) <= ?"
                " AND NOT EXISTS (SELECT 1 FROM cita p WHERE p.cliente_id = x.id AND p.estado = 'pendiente'"
                "                 AND substr(p.inicio, 1, 10) >= ?)"
                " AND NOT (" + SIN_ANIMALES.format(c="x") + ")"
                " AND NOT EXISTS (SELECT 1 FROM aviso a WHERE a.clave = 'sin_venir:' || x.id || ':' || x.ultima_cita)"
                " ORDER BY (SELECT inicio FROM cita WHERE id = x.ultima_cita) DESC, x.id",
                (limite, dia),
            ).fetchall():
                if quedan <= 0:
                    break
                texto = _texto(activos, "sin_venir", {"nombre": c["nombre"], "centro": nombre_centro})
                aviso = _preparar(conn, "sin_venir", f"sin_venir:{c['id']}:{c['ultima_cita']}", c, dia, texto)
                nuevos.append(aviso)
                quedan -= aviso is not None  # a quien no tiene ni teléfono ni correo no se le prepara nada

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

        nuevos += _generar_taller(conn, activos, nombre_centro, hoy)
        nuevos += _generar_obras(conn, activos, nombre_centro, hoy)
    return [n for n in nuevos if n is not None]


# --- Taller (T13, TA4) ---------------------------------------------------------------------------------------------

def _es(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def _coche(v) -> dict[str, str]:
    return {"coche": " ".join(x for x in (v["marca"], v["modelo"]) if x) or "coche",
            "matricula": v["matricula"] or v["bastidor"] or "sin matrícula"}


def _generar_taller(conn: sqlite3.Connection, activos: dict, nombre_centro: str, hoy: date) -> list[int | None]:
    """ITV y revisión por coche, coche listo y facturas del taller sin cobrar (dentro de la transacción de
    `generar`)."""
    dia = hoy.isoformat()
    nuevos: list[int | None] = []
    for tipo, campo in (("itv", "proxima_itv"), ("revision_coche", "proxima_revision")):
        if tipo not in activos:
            continue
        hasta = (hoy + timedelta(days=activos[tipo]["dias"] or 30)).isoformat()
        for c in conn.execute(
            f"SELECT v.id AS vehiculo_id, v.{campo} AS fecha, v.marca, v.modelo, v.matricula, v.bastidor, cl.*"
            " FROM vehiculo v JOIN cliente cl ON cl.id = v.cliente_id"
            f" WHERE v.baja IS NULL AND v.{campo} IS NOT NULL AND v.{campo} >= ? AND v.{campo} <= ?"
            " AND cl.acepta_comunicaciones = 1"
            " AND NOT EXISTS (SELECT 1 FROM orden o WHERE o.vehiculo_id = v.id"
            "                 AND o.estado NOT IN ('entregado', 'anulada'))"
            " ORDER BY v.id", (dia, hasta)
        ).fetchall():
            texto = _texto(activos, tipo, {"nombre": c["nombre"], "centro": nombre_centro, "dia": _es(c["fecha"]),
                                           **_coche(c)})
            nuevos.append(_preparar(conn, tipo, f"{tipo}:{c['vehiculo_id']}:{c['fecha']}", c, dia, texto,
                                    vehiculo_id=c["vehiculo_id"]))
    if "coche_listo" in activos:
        for o in conn.execute("SELECT id FROM orden WHERE estado = 'listo' ORDER BY id").fetchall():
            nuevos.append(_coche_listo(conn, activos, nombre_centro, o["id"], dia))
    if "factura_sin_cobrar" in activos:
        from . import factura_taller  # factura_taller → facturacion → …; aquí, para no hacer un ciclo
        cada = activos["factura_sin_cobrar"]["dias"] or 7
        for f in factura_taller.sin_cobrar(conn):
            if f["para"] == "aseguradora":
                continue
            pasados = (hoy - date.fromisoformat(f["fecha"])).days
            if pasados < cada:
                continue
            tanda = pasados // cada  # a los `cada` días, y otra vez cada `cada` (o el primer día que se abra)
            c = conn.execute("SELECT * FROM cliente WHERE id = ?", (f["cliente_id"],)).fetchone()
            texto = _texto(activos, "factura_sin_cobrar", {
                "nombre": c["nombre"], "centro": nombre_centro, "dia": _es(f["fecha"]), "factura": f["codigo"],
                "importe": euros(f["pendiente_cent"]), "coche": f["coche"], "matricula": f["matricula"]})
            nuevos.append(_preparar(conn, "factura_sin_cobrar", f"factura_sin_cobrar:{f['factura_id']}:{tanda}", c, dia,
                                    texto, orden_id=f["orden_id"], vehiculo_id=f["vehiculo_id"],
                                    factura_id=f["factura_id"]))
    return nuevos


def _generar_obras(conn: sqlite3.Connection, activos: dict, nombre_centro: str, hoy: date) -> list[int | None]:
    """R5 (RE5): facturas de certificaciones sin cobrar del todo (dentro de la transacción de `generar`)."""
    if "obra_sin_cobrar" not in activos:
        return []
    from . import certificacion_obra  # certificacion_obra → caja → …; aquí, para no hacer un ciclo
    dia = hoy.isoformat()
    cada = activos["obra_sin_cobrar"]["dias"] or 15
    nuevos: list[int | None] = []
    for f in certificacion_obra.sin_cobrar(conn):
        pasados = (hoy - date.fromisoformat(f["fecha"])).days
        if pasados < cada:
            continue
        tanda = pasados // cada  # a los `cada` días, y otra vez cada `cada` (o el primer día que se abra)
        c = conn.execute("SELECT cl.* FROM obra o JOIN cliente cl ON cl.id = o.cliente_id WHERE o.id = ?",
                         (f["obra_id"],)).fetchone()
        texto = _texto(activos, "obra_sin_cobrar", {
            "nombre": c["nombre"], "centro": nombre_centro, "dia": _es(f["fecha"]), "factura": f["factura"],
            "importe": euros(f["pendiente_cent"]), "obra": f"{f['obra']} ({f['obra_nombre']})",
            "certificacion": f"n.º {f['numero']}"})
        nuevos.append(_preparar(conn, "obra_sin_cobrar", f"obra_sin_cobrar:{f['factura_id']}:{tanda}", c, dia, texto,
                                factura_id=f["factura_id"]))
    return nuevos


def _coche_listo(conn: sqlite3.Connection, activos: dict, nombre_centro: str, orden_id: int, dia: str) -> int | None:
    o = conn.execute(
        "SELECT o.id AS orden_id, o.numero, o.vehiculo_id, v.marca, v.modelo, v.matricula, v.bastidor,"
        " (SELECT MAX(e.id) FROM orden_estado e WHERE e.orden_id = o.id AND e.hasta = 'listo') AS paso, cl.*"
        " FROM orden o JOIN vehiculo v ON v.id = o.vehiculo_id JOIN cliente cl ON cl.id = o.cliente_id"
        " WHERE o.id = ? AND o.estado = 'listo'", (orden_id,)).fetchone()
    if o is None or o["paso"] is None:
        return None
    texto = _texto(activos, "coche_listo", {"nombre": o["nombre"], "centro": nombre_centro, "orden": o["numero"],
                                            **_coche(o)})
    return _preparar(conn, "coche_listo", f"coche_listo:{o['orden_id']}:{o['paso']}", o, dia, texto,
                     orden_id=o["orden_id"], vehiculo_id=o["vehiculo_id"])


def coche_listo(conn: sqlite3.Connection, orden_id: int, hoy: date) -> int | None:
    """T13: la orden acaba de pasar a «listo». Si el aviso está encendido, lo prepara ya (no espera a la tanda del
    reloj). Lo llama `orden_taller.cambiar_estado` dentro de su transacción. Devuelve el id del aviso o None."""
    activos = {f["tipo"]: f for f in conn.execute(
        "SELECT * FROM aviso_config WHERE activo = 1 AND tipo = 'coche_listo'")}
    if not activos:
        return None
    centro = conn.execute("SELECT nombre FROM centro").fetchone()
    return _coche_listo(conn, activos, centro["nombre"], orden_id, hoy.isoformat())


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
        " AND NOT " + SQL_CITA_COBRADA +
        " ORDER BY ci.inicio", (hoy.isoformat(), desde))]


def del_dia(conn: sqlite3.Connection, dia: str, estado: str | None = None) -> list[dict]:
    """Los avisos de un día. De los preparados, solo los que siguen teniendo sentido (`vigente`)."""
    filtro, args = "", [dia]
    if estado is not None:
        if estado not in ESTADOS:
            raise DatoNoValido(f"Estado desconocido: «{estado}».")
        filtro, args = " AND a.estado = ?", [dia, estado]
    filas = [dict(f) for f in conn.execute(
        "SELECT a.id, a.tipo, a.clave, a.para_dia, a.cliente_id,"
        " TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente, a.cita_id,"
        " a.canal, a.destino, a.texto, a.estado, a.resuelto_en, c.telefono, c.email, a.orden_id, a.vehiculo_id,"
        " a.factura_id FROM aviso a"
        " JOIN cliente c ON c.id = a.cliente_id"
        " WHERE a.para_dia = ?" + filtro + " ORDER BY a.tipo, a.id", args)]
    salida = [f for f in filas if f["estado"] != "preparado" or vigente(conn, f)]
    for f in salida:
        del f["clave"], f["para_dia"]
    return salida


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
