"""Alojamientos, calendarios de Airbnb, Booking.com y Vrbo (A3, 15/12/2026; AL3 y AL14).

Estándar releído el 15/12/2026 en la fuente oficial (RFC 5545, https://www.rfc-editor.org/rfc/rfc5545.txt, septiembre
de 2009; resumen en `servicios/oficios/alojamientos/normativa.md`, apartado 3). Lo que se usa, con su apartado:

- **§3.1** Líneas de 75 octetos como mucho, plegadas con CRLF y un espacio («Long content lines SHOULD be split»); al
  leer se despliega («Any sequence of CRLF followed immediately by a single linear white-space character is
  ignored»). **§3.1.4** el texto va en UTF-8 («The default charset for an iCalendar stream is UTF-8»).
- **§3.6** un calendario «MUST include the "PRODID" and "VERSION" calendar properties»; **§3.7.4** VERSION es «2.0».
- **§3.6.1** cada VEVENT: DTSTART es el comienzo «inclusive», DTEND el final «non-inclusive»; con fechas sin hora
  (DATE), DTEND va también en DATE y, sin DTEND ni DURATION, dura un día; con hora y sin DTEND, acaba cuando empieza.
  DURATION en días o semanas (**§3.3.6**, dur-day y dur-week).
- **§3.8.4.7** UID, que «MUST be a globally unique identifier» (con un dominio a la derecha de la @, recomendado):
  por él se reconoce cada bloqueo al reimportar, sin duplicar.
- **§3.8.7.2** DTSTAMP obligatorio y en UTC; **§3.8.1.11** STATUS:CANCELLED es un evento anulado; **§3.8.2.7**
  TRANSP:TRANSPARENT es un evento que no ocupa («invisible to free/busy time searches»); **§3.3.11** el texto escapa
  `\\`, `\\;`, `\\,` y el salto de línea `\\n`.

Lo que dicen las plataformas (sus ayudas, leídas el 14/12/2026, normativa.md apartado 4): las tres dan un **enlace
.ics** y solo Vrbo dice que el archivo se puede descargar; ninguna dice que traiga el nombre del huésped, y ninguna
es al instante (Airbnb cada 3 horas, Vrbo cada 30 minutos; Booking: «sync is not in real time and double bookings can
happen»). Por eso:

- Lo que entra es un **bloqueo de fechas**, no una reserva. El dueño lo **completa** (crea la reserva con su titular
  y viajeros para el parte), lo **enlaza** con una reserva que ya tenía o lo marca como **no es un problema** con su
  motivo. Un bloqueo nunca crea una reserva solo.
- El **solape se avisa**, no se impide: el calendario de la plataforma es una copia con retraso y puede devolver lo
  que le mandamos (eco). Se avisa al importar (vista previa y resultado), por unidad y en cada reserva.
- El programa **no se conecta solo a internet**. El enlace se guarda, pero leerlo está apagado mientras los socios
  no escriban D-044 (conexiones; pregunta 20.c de `docs/21`): se importa el archivo descargado.
- Al exportar, el resumen de cada noche ocupada es «Ocupado»: **ningún nombre ni dato del huésped sale** del
  programa (minimización, RGPD art. 5.1.c). Para pegar en una plataforma se puede quitar lo que vino de esa misma
  plataforma (`para=`), para no devolverle sus propias reservas: es una decisión nuestra, no de ninguna ayuda leída.

Solo se guarda el SUMMARY de cada evento (como mucho 200 caracteres), no la DESCRIPTION: no se ha leído qué datos
pone ahí cada plataforma. Lo pasado (salida hoy o antes) no se importa ni se retira.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
import unicodedata
from datetime import UTC, date, datetime, timedelta

from . import alojamientos as al
from .errores import DatoNoValido, NoEncontrado

ORIGENES = {k: v for k, v in al.ORIGENES.items() if k != "directa"}
ENLACE_ENCENDIDO = False  # D-044 sin escribir: el programa no lee enlaces (pregunta 20.c de docs/21)
MAX_BYTES = 2_000_000
MAX_EVENTOS = 5000
PRODID = "-//Esclusa//Programa de centros//ES"
_FECHA_ICS = re.compile(r"^(\d{4})(\d{2})(\d{2})$")
_FECHA_HORA_ICS = re.compile(r"^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})(Z?)$")
_DURACION = re.compile(r"^\+?P(?:(\d+)W|(?:(\d+)D)?(?:T(?:\d+H)?(?:\d+M)?(?:\d+S)?)?)$")


# --- Lector de RFC 5545 (biblioteca estándar) -----------------------------------------------------------------


def _desplegar(texto: str) -> list[str]:
    """§3.1: quita cada salto de línea seguido de un espacio o tabulador. Acepta también LF solo (archivos
    guardados en otros sistemas), que no es lo del estándar pero no cambia lo que dice."""
    lineas: list[str] = []
    for bruta in re.split(r"\r\n|\n|\r", texto):
        if bruta[:1] in (" ", "\t") and lineas:
            lineas[-1] += bruta[1:]
        elif bruta.strip():
            lineas.append(bruta)
    return lineas


def _partir(linea: str) -> tuple[str, dict[str, str], str]:
    """Una línea de contenido (§3.1): nombre *(";" parámetro) ":" valor. Los dos puntos y el punto y coma entre
    comillas son parte del parámetro."""
    entre_comillas = False
    trozos: list[str] = []
    actual = ""
    for i, c in enumerate(linea):
        if c == '"':
            entre_comillas = not entre_comillas
        if not entre_comillas and c in ";:":
            trozos.append(actual)
            actual = ""
            if c == ":":
                valor = linea[i + 1:]
                break
            continue
        actual += c
    else:
        raise ValueError("sin dos puntos")
    nombre, *parametros = trozos
    params = {}
    for p in parametros:
        clave, _, v = p.partition("=")
        params[clave.strip().upper()] = v.strip().strip('"')
    return nombre.strip().upper(), params, valor


def _sin_escape(valor: str) -> str:
    """§3.3.11: `\\n` o `\\N` es un salto de línea; `\\\\`, `\\;` y `\\,` son el carácter."""
    return re.sub(r"\\([\\;,nN])", lambda m: "\n" if m.group(1) in "nN" else m.group(1), valor)


def _dia(valor: str, params: dict[str, str]) -> tuple[date, bool]:
    """El día de un DTSTART o DTEND y si llevaba hora. Con hora se toma el día tal como viene escrito (en la zona que
    diga TZID o en UTC si acaba en Z): para bloquear noches basta el día."""
    valor = valor.strip()
    m = _FECHA_ICS.match(valor)
    if m and params.get("VALUE", "DATE") == "DATE":
        return date(int(m[1]), int(m[2]), int(m[3])), False
    m = _FECHA_HORA_ICS.match(valor)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3])), True
    raise ValueError(f"fecha que no se entiende: {valor}")


def _dias_duracion(valor: str) -> int:
    """§3.3.6: dur-week («P2W») o dur-day («P3D»); las horas de un dur-time no suman noches."""
    m = _DURACION.match(valor.strip())
    if not m:
        raise ValueError(f"duración que no se entiende: {valor}")
    return int(m[1]) * 7 if m[1] else int(m[2] or 0)


def leer_ics(contenido: bytes) -> dict:
    """Lee un archivo .ics y devuelve sus eventos como fechas. No toca la base.

    Resultado: `eventos` (uid, llegada, salida, resumen, anulado), `descartados` (uid y por qué, con su apartado del
    RFC) y `avisos` (lo que falta en el calendario pero no impide leerlo). Si no es un calendario, DatoNoValido."""
    if not isinstance(contenido, bytes | bytearray):
        raise DatoNoValido("El calendario llega como archivo.")
    if len(contenido) > MAX_BYTES:
        raise DatoNoValido(f"El archivo tiene más de {MAX_BYTES // 1_000_000} MB: no parece un calendario de"
                           " una unidad.")
    try:
        texto = bytes(contenido).decode("utf-8-sig")
    except UnicodeDecodeError:
        raise DatoNoValido("El archivo no está en UTF-8, como pide RFC 5545 (§3.1.4): descárgalo otra vez de la"
                           " plataforma.") from None
    lineas = _desplegar(texto)
    if not lineas or lineas[0].strip().upper() != "BEGIN:VCALENDAR":
        raise DatoNoValido("Eso no es un calendario .ics: tiene que empezar por BEGIN:VCALENDAR (RFC 5545, §3.4).")
    pila: list[str] = []
    calendario: dict[str, str] = {}
    eventos_brutos: list[dict] = []
    otros: dict[str, int] = {}
    actual: dict | None = None
    for n, linea in enumerate(lineas, 1):
        try:
            nombre, params, valor = _partir(linea)
        except ValueError:
            raise DatoNoValido(f"La línea {n} del calendario no se entiende (RFC 5545, §3.1).") from None
        if nombre == "BEGIN":
            componente = valor.strip().upper()
            pila.append(componente)
            if pila == ["VCALENDAR", "VEVENT"]:
                actual = {}
            elif len(pila) == 2 and componente != "VTIMEZONE":
                otros[componente] = otros.get(componente, 0) + 1
            continue
        if nombre == "END":
            componente = valor.strip().upper()
            if not pila or pila[-1] != componente:
                raise DatoNoValido(f"La línea {n} cierra {componente} sin haberlo abierto (RFC 5545, §3.4).")
            if pila == ["VCALENDAR", "VEVENT"] and actual is not None:
                eventos_brutos.append(actual)
                if len(eventos_brutos) > MAX_EVENTOS:
                    raise DatoNoValido(f"El calendario tiene más de {MAX_EVENTOS} eventos: no parece de una unidad.")
                actual = None
            pila.pop()
            continue
        if pila == ["VCALENDAR"]:
            calendario.setdefault(nombre, valor.strip())
        elif pila == ["VCALENDAR", "VEVENT"] and actual is not None:
            actual.setdefault(nombre, (params, valor))  # lo de un VALARM dentro del VEVENT no cuenta
    if pila:
        raise DatoNoValido("El calendario está cortado: le falta END:VCALENDAR (RFC 5545, §3.4).")
    avisos = []
    if "VERSION" not in calendario:
        avisos.append("Al calendario le falta VERSION (RFC 5545, §3.6 y §3.7.4); se lee igual.")
    elif calendario["VERSION"] != "2.0":
        avisos.append(f"El calendario dice VERSION:{calendario['VERSION']} y este programa lee la 2.0 (RFC 5545,"
                      " §3.7.4); se lee igual.")
    if "PRODID" not in calendario:
        avisos.append("Al calendario le falta PRODID (RFC 5545, §3.6); se lee igual.")
    for componente, cuantos in sorted(otros.items()):
        avisos.append(f"Hay {cuantos} {componente} que no son eventos: no bloquean noches y no se leen.")
    eventos, descartados, vistos = [], [], set()
    for bruto in eventos_brutos:
        evento, motivo = _evento(bruto)
        uid = evento.get("uid") if evento else (bruto.get("UID", ({}, ""))[1].strip() or None)
        if motivo is None and uid in vistos:
            motivo = "UID repetido en el mismo archivo (RFC 5545, §3.8.4.7: único); se queda el primero"
        if motivo:
            descartados.append({"uid": uid, "motivo": motivo})
            continue
        vistos.add(uid)
        eventos.append(evento)
    return {"eventos": eventos, "descartados": descartados, "avisos": avisos, "prodid": calendario.get("PRODID")}


def _evento(bruto: dict) -> tuple[dict | None, str | None]:
    uid = bruto.get("UID", ({}, ""))[1].strip()
    if not uid:
        return None, "sin UID (RFC 5545, §3.8.4.7: obligatorio)"
    if len(uid) > 255:
        return None, "UID de más de 255 caracteres"
    if "RRULE" in bruto or "RDATE" in bruto:
        return None, "se repite (RRULE o RDATE): un bloqueo de fechas no se repite y no se lee"
    if "RECURRENCE-ID" in bruto:
        return None, "es un cambio de un evento que se repite (RECURRENCE-ID): no se lee"
    if bruto.get("TRANSP", ({}, ""))[1].strip().upper() == "TRANSPARENT":
        return None, "no ocupa (TRANSP:TRANSPARENT, RFC 5545, §3.8.2.7)"
    if "DTSTART" not in bruto:
        return None, "sin DTSTART (RFC 5545, §3.6.1)"
    try:
        llegada, con_hora = _dia(bruto["DTSTART"][1], bruto["DTSTART"][0])
        if "DTEND" in bruto and "DURATION" in bruto:
            return None, "lleva DTEND y DURATION a la vez (RFC 5545, §3.6.1: solo uno)"
        if "DTEND" in bruto:
            salida, _ = _dia(bruto["DTEND"][1], bruto["DTEND"][0])
        elif "DURATION" in bruto:
            salida = llegada + timedelta(days=_dias_duracion(bruto["DURATION"][1]))
        elif not con_hora:
            salida = llegada + timedelta(days=1)  # §3.6.1: DATE sin DTEND ni DURATION dura un día
        else:
            return None, "con hora y sin final: acaba cuando empieza (RFC 5545, §3.6.1) y no ocupa ninguna noche"
    except ValueError as e:
        return None, f"{e} (RFC 5545, §3.3.4, §3.3.5 y §3.3.6)"
    if salida <= llegada:
        return None, "no ocupa ninguna noche (el final, no inclusivo, no es posterior al comienzo; RFC 5545, §3.6.1)"
    if (salida - llegada).days > al.MAX_NOCHES:
        return None, f"más de {al.MAX_NOCHES} noches"
    resumen = " ".join(_sin_escape(bruto.get("SUMMARY", ({}, ""))[1]).split())[:200] or None
    anulado = bruto.get("STATUS", ({}, ""))[1].strip().upper() == "CANCELLED"  # §3.8.1.11
    return {"uid": uid, "llegada": llegada.isoformat(), "salida": salida.isoformat(), "resumen": resumen,
            "anulado": anulado}, None


# --- Escritor de RFC 5545 --------------------------------------------------------------------------------------


def _escapar(texto: str) -> str:
    """§3.3.11: barra, punto y coma, coma y salto de línea van escapados."""
    return texto.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _plegar(linea: str) -> str:
    """§3.1: como mucho 75 octetos por línea (sin contar el salto); la siguiente empieza por un espacio. No parte un
    carácter de UTF-8 por la mitad."""
    trozos, actual, octetos, limite = [], "", 0, 75
    for c in linea:
        n = len(c.encode("utf-8"))
        if octetos + n > limite:
            trozos.append(actual)
            actual, octetos, limite = " ", 1, 75
        actual += c
        octetos += n
    trozos.append(actual)
    return "\r\n".join(trozos)


def _marca(conn: sqlite3.Connection) -> str:
    f = conn.execute("SELECT marca FROM calendario_propio WHERE id = 1").fetchone()
    if f:
        return f[0]
    marca = secrets.token_hex(8)
    conn.execute("INSERT INTO calendario_propio (id, marca) VALUES (1, ?)", (marca,))
    return marca


def _dominio(marca: str) -> str:
    # §3.8.4.7 recomienda un dominio a la derecha de la @. El programa no tiene dominio propio: `.invalid` es un nombre
    # reservado que no existe en internet (RFC 2606), y la marca al azar del centro lo hace único.
    return f"{marca}.centros.invalid"


def exportar_ics(conn: sqlite3.Connection, unidad_id: int, para: str | None = None,
                 momento: datetime | None = None) -> str:
    """El calendario de una unidad en .ics, para pegar o subir en Airbnb, Booking.com o Vrbo: las reservas
    confirmadas y los bloqueos activos de otros calendarios (también los marcados «no es un problema»; no los que
    repiten una reserva con sus mismas noches) que salen después de hoy.

    Cada noche ocupada dice «Ocupado» y nada más: ningún nombre ni dato del huésped. Con `para` (airbnb, booking,
    vrbo u otra) se quita lo que vino de esa plataforma, para no devolverle sus propias reservas."""
    u = al.unidad(conn, unidad_id)
    if para is not None and para not in ORIGENES:
        raise DatoNoValido(f"La plataforma es una de: {', '.join(ORIGENES.values())}.")
    momento = momento or datetime.now(UTC)
    if momento.tzinfo is None:
        raise DatoNoValido("La hora de la exportación lleva zona horaria (DTSTAMP va en UTC, RFC 5545, §3.8.7.2).")
    hoy = momento.astimezone().date()
    sello = momento.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    dominio = _dominio(_marca(conn))
    noches: list[tuple[str, str, str]] = []
    for r in conn.execute("SELECT id, llegada, salida, origen FROM reserva WHERE unidad_id = ?"
                          " AND estado = 'confirmada' AND salida > ? ORDER BY llegada", (unidad_id, hoy.isoformat())):
        if para is None or r["origen"] != para:
            noches.append((f"reserva-{r['id']}@{dominio}", r["llegada"], r["salida"]))
    # Todo bloqueo activo de otra plataforma ocupa esas noches allí, así que sale «Ocupado» también aquí: los marcados
    # «no es un problema» (el dueño las cerró en la plataforma: siguen cerradas) y los enlazados con una reserva anulada
    # o con otras fechas (la plataforma sigue con las suyas). Solo se omite el que repite una reserva confirmada con sus
    # mismas noches, que ya sale arriba.
    for b in conn.execute("SELECT b.id, b.llegada, b.salida, c.origen FROM bloqueo_externo b"
                          " JOIN calendario_externo c ON c.id = b.calendario_id"
                          " LEFT JOIN reserva r ON r.id = b.reserva_id WHERE c.unidad_id = ?"
                          " AND b.estado = 'activo' AND b.salida > ?"
                          " AND NOT (r.id IS NOT NULL AND r.estado = 'confirmada' AND r.unidad_id = c.unidad_id"
                          " AND r.llegada = b.llegada AND r.salida = b.salida)"
                          " ORDER BY b.llegada", (unidad_id, hoy.isoformat())):
        if para is None or b["origen"] != para:
            noches.append((f"bloqueo-{b['id']}@{dominio}", b["llegada"], b["salida"]))
    lineas = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:{PRODID}", "CALSCALE:GREGORIAN",
              f"X-WR-CALNAME:{_escapar(u['nombre'])}"]
    for uid, llegada, salida in sorted(noches, key=lambda x: (x[1], x[0])):
        lineas += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{sello}",
                   f"DTSTART;VALUE=DATE:{llegada.replace('-', '')}", f"DTEND;VALUE=DATE:{salida.replace('-', '')}",
                   "SUMMARY:Ocupado", "TRANSP:OPAQUE", "END:VEVENT"]
    lineas.append("END:VCALENDAR")
    return "".join(_plegar(linea) + "\r\n" for linea in lineas)


def nombre_archivo(conn: sqlite3.Connection, unidad_id: int) -> str:
    """Nombre del .ics exportado (RFC 5545, §8.1: la extensión es «ics»), con letras, cifras y guiones."""
    u = al.unidad(conn, unidad_id)
    sin_tildes = unicodedata.normalize("NFKD", u["nombre"]).encode("ascii", "ignore").decode()
    limpio = re.sub(r"[^A-Za-z0-9]+", "-", sin_tildes).strip("-").lower()
    return f"{limpio or 'unidad'}-{unidad_id}.ics"


# --- Calendarios de cada unidad --------------------------------------------------------------------------------


def _enlace(valor) -> str | None:
    if valor is None or valor == "":
        return None
    if not isinstance(valor, str):
        raise DatoNoValido("El enlace no es un texto.")
    valor = valor.strip()
    # Ayuda de Vrbo (importar): si el enlace empieza por «webcal», se cambia por «https».
    if valor.lower().startswith("webcal://"):
        valor = "https://" + valor[len("webcal://"):]
    if not valor.lower().startswith("https://") or len(valor) > 500 or any(c.isspace() for c in valor):
        raise DatoNoValido("El enlace de exportación empieza por https:// (o webcal://) y no lleva espacios.")
    return "https://" + valor[len("https://"):]


def crear_calendario(conn: sqlite3.Connection, unidad_id: int, origen: str, persona_id: int,
                     nombre: str | None = None, enlace: str | None = None, momento: datetime | None = None) -> int:
    u = al.unidad(conn, unidad_id)
    if u["baja_fecha"]:
        raise DatoNoValido(f"La unidad «{u['nombre']}» está de baja.")
    if origen not in ORIGENES:
        raise DatoNoValido(f"La plataforma es una de: {', '.join(ORIGENES.values())}.")
    nombre = al._texto(nombre, "el nombre del calendario", 60) or ORIGENES[origen]
    if conn.execute("SELECT 1 FROM calendario_externo WHERE unidad_id = ? AND origen = ? AND nombre = ?",
                    (unidad_id, origen, nombre)).fetchone():
        raise DatoNoValido(f"«{u['nombre']}» ya tiene un calendario de {ORIGENES[origen]} que se llama «{nombre}».")
    return conn.execute("INSERT INTO calendario_externo (unidad_id, origen, nombre, enlace, persona_id, creado)"
                        " VALUES (?, ?, ?, ?, ?, ?)",
                        (unidad_id, origen, nombre, _enlace(enlace), persona_id, al._momento(momento))).lastrowid


def _fila_calendario(conn: sqlite3.Connection, calendario_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM calendario_externo WHERE id = ?", (calendario_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el calendario {calendario_id}.")
    return f


def calendarios(conn: sqlite3.Connection, unidad_id: int) -> list[dict]:
    salida = []
    for f in conn.execute("SELECT * FROM calendario_externo WHERE unidad_id = ? ORDER BY origen, nombre",
                          (unidad_id,)):
        ultima = conn.execute("SELECT momento, archivo FROM importacion_calendario WHERE calendario_id = ?"
                              " ORDER BY id DESC LIMIT 1", (f["id"],)).fetchone()
        salida.append({**dict(f), "origen_texto": ORIGENES[f["origen"]], "enlace_encendido": ENLACE_ENCENDIDO,
                       "ultima_importacion": dict(ultima) if ultima else None})
    return salida


def actualizar_desde_enlace(conn: sqlite3.Connection, calendario_id: int, persona_id: int) -> dict:
    """Leer el enlace de la plataforma es salir a internet. Está apagado hasta que exista D-044: no hay rodeo."""
    _fila_calendario(conn, calendario_id)
    if not ENLACE_ENCENDIDO:
        raise DatoNoValido("Leer el enlace está apagado: el programa no se conecta solo a internet hasta que los"
                           " socios lo decidan (D-044). Descarga el archivo .ics de la plataforma e impórtalo.")
    raise NotImplementedError  # pragma: no cover — se hace cuando D-044 lo permita


# --- Importar: vista previa y aplicar -------------------------------------------------------------------------


def _plan(conn: sqlite3.Connection, calendario_id: int, leido: dict, hoy: date, marca: str | None) -> dict:
    """Qué cambiaría en la base con lo leído, sin tocarla."""
    existentes = {f["uid"]: dict(f) for f in conn.execute(
        "SELECT * FROM bloqueo_externo WHERE calendario_id = ?", (calendario_id,))}
    nuevos, cambiados, iguales, pasados, ecos, anulados = [], [], 0, 0, 0, 0
    presentes: set[str] = set()
    descartados = list(leido["descartados"])
    for e in leido["eventos"]:
        if marca and e["uid"].endswith(f"@{_dominio(marca)}"):
            ecos += 1  # nuestro propio calendario, devuelto por la plataforma
            descartados.append({"uid": e["uid"], "motivo": "es nuestro propio calendario devuelto (eco)"})
            continue
        if e["salida"] <= hoy.isoformat():
            pasados += 1
            presentes.add(e["uid"])  # lo pasado no se retira ni se cambia
            continue
        if e["anulado"]:
            anulados += 1  # §3.8.1.11: si estaba, se retira abajo
            continue
        presentes.add(e["uid"])
        b = existentes.get(e["uid"])
        if b is None:
            nuevos.append(e)
        elif (b["llegada"], b["salida"], b["estado"]) != (e["llegada"], e["salida"], "activo"):
            cambiados.append({**e, "id": b["id"], "antes": {"llegada": b["llegada"], "salida": b["salida"],
                                                            "estado": b["estado"]},
                              "reserva_id": b["reserva_id"]})
        else:
            iguales += 1
    retirados = [b for uid, b in existentes.items()
                 if uid not in presentes and b["estado"] == "activo" and b["salida"] > hoy.isoformat()]
    return {"nuevos": nuevos, "cambiados": cambiados, "retirados": retirados, "iguales": iguales,
            "pasados": pasados, "ecos": ecos, "anulados": anulados, "descartados": descartados}


def _resumen(conn: sqlite3.Connection, cal: sqlite3.Row, leido: dict, plan: dict, hoy: date,
             activos_propios: list[dict] | None) -> dict:
    avisos = list(leido["avisos"])
    for c in plan["cambiados"]:
        if c["reserva_id"]:
            r = conn.execute("SELECT numero FROM reserva WHERE id = ?", (c["reserva_id"],)).fetchone()
            avisos.append(f"{ORIGENES[cal['origen']]} cambia las fechas de la reserva {r['numero']}"
                          f" ({c['antes']['llegada']} a {c['antes']['salida']} → {c['llegada']} a {c['salida']}):"
                          " cámbiala tú en la reserva; el programa no la toca.")
    for b in plan["retirados"]:
        if b["reserva_id"]:
            r = conn.execute("SELECT numero FROM reserva WHERE id = ?", (b["reserva_id"],)).fetchone()
            avisos.append(f"{ORIGENES[cal['origen']]} ya no tiene las noches de la reserva {r['numero']}: mira si se"
                          " ha anulado allí; el programa no la anula.")
    return {"calendario_id": cal["id"], "unidad_id": cal["unidad_id"], "origen": cal["origen"],
            "eventos": len(leido["eventos"]), "nuevos": len(plan["nuevos"]), "cambiados": len(plan["cambiados"]),
            "retirados": len(plan["retirados"]), "iguales": plan["iguales"], "pasados": plan["pasados"],
            "anulados": plan["anulados"], "ecos": plan["ecos"], "descartados": plan["descartados"],
            "avisos": avisos, "solapes": _solapes(conn, cal["unidad_id"], hoy, cal["id"], activos_propios)}


def _activos_tras(plan: dict, conn: sqlite3.Connection, calendario_id: int, hoy: date) -> list[dict]:
    """Los bloqueos activos que tendría este calendario después de importar (para la vista previa)."""
    quitar = {b["id"] for b in plan["retirados"]} | {c["id"] for c in plan["cambiados"]}
    lista = [dict(f) for f in conn.execute(
        "SELECT * FROM bloqueo_externo WHERE calendario_id = ? AND estado = 'activo' AND salida > ?",
        (calendario_id, hoy.isoformat())) if f["id"] not in quitar]
    for c in plan["cambiados"]:
        f = dict(conn.execute("SELECT * FROM bloqueo_externo WHERE id = ?", (c["id"],)).fetchone())
        lista.append({**f, "llegada": c["llegada"], "salida": c["salida"], "estado": "activo", "ignorado_motivo": None})
    lista += [{**e, "id": None, "calendario_id": calendario_id, "reserva_id": None, "ignorado_motivo": None}
              for e in plan["nuevos"]]
    return lista


def vista_previa(conn: sqlite3.Connection, calendario_id: int, contenido: bytes, hoy: date) -> dict:
    """Lo que haría importar este archivo, sin cambiar nada: nuevos, cambiados, retirados, descartados con su
    motivo y los solapes que quedarían."""
    cal = _fila_calendario(conn, calendario_id)
    leido = leer_ics(contenido)
    f = conn.execute("SELECT marca FROM calendario_propio WHERE id = 1").fetchone()
    plan = _plan(conn, calendario_id, leido, hoy, f[0] if f else None)
    return _resumen(conn, cal, leido, plan, hoy, _activos_tras(plan, conn, calendario_id, hoy))


def importar(conn: sqlite3.Connection, calendario_id: int, contenido: bytes, persona_id: int,
             archivo: str | None = None, momento: datetime | None = None) -> dict:
    """Aplica el archivo: da de alta los bloqueos nuevos, cambia las fechas de los que cambian (si cambian, la
    decisión del dueño se olvida, salvo el enlace con su reserva, que se avisa) y retira los que ya no están. Por UID
    (§3.8.4.7): importar dos veces el mismo archivo no duplica nada."""
    momento = momento or datetime.now()
    hoy = momento.date()
    cal = _fila_calendario(conn, calendario_id)
    leido = leer_ics(contenido)
    f = conn.execute("SELECT marca FROM calendario_propio WHERE id = 1").fetchone()
    plan = _plan(conn, calendario_id, leido, hoy, f[0] if f else None)
    texto = al._momento(momento)
    for e in plan["nuevos"]:
        conn.execute("INSERT INTO bloqueo_externo (calendario_id, uid, llegada, salida, resumen, visto_primero,"
                     " visto_ultimo) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (calendario_id, e["uid"], e["llegada"], e["salida"], e["resumen"], texto, texto))
    for c in plan["cambiados"]:
        conn.execute("UPDATE bloqueo_externo SET llegada = ?, salida = ?, resumen = ?, estado = 'activo',"
                     " ignorado_motivo = NULL, decidido_por = CASE WHEN reserva_id IS NULL THEN NULL"
                     " ELSE decidido_por END, decidido = CASE WHEN reserva_id IS NULL THEN NULL ELSE decidido END,"
                     " visto_ultimo = ? WHERE id = ?", (c["llegada"], c["salida"], c["resumen"], texto, c["id"]))
    for b in plan["retirados"]:
        conn.execute("UPDATE bloqueo_externo SET estado = 'retirado', visto_ultimo = ? WHERE id = ?", (texto, b["id"]))
    presentes = [e["uid"] for e in leido["eventos"] if not e["anulado"]]
    for uid in presentes:
        conn.execute("UPDATE bloqueo_externo SET visto_ultimo = ? WHERE calendario_id = ? AND uid = ?",
                     (texto, calendario_id, uid))
    resultado = _resumen(conn, cal, leido, plan, hoy, None)
    detalle = {"nuevos": [{k: e[k] for k in ("uid", "llegada", "salida")} for e in plan["nuevos"]],
               "cambiados": [{"uid": c["uid"], "antes": c["antes"], "despues": {"llegada": c["llegada"],
                                                                              "salida": c["salida"]}}
                             for c in plan["cambiados"]],
               "retirados": [b["uid"] for b in plan["retirados"]], "descartados": plan["descartados"],
               "avisos": resultado["avisos"]}
    iid = conn.execute(
        "INSERT INTO importacion_calendario (calendario_id, archivo, huella, eventos, nuevos, cambiados, retirados,"
        " descartados, detalle, persona_id, momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (calendario_id, al._texto(archivo, "el nombre del archivo", 200), hashlib.sha256(bytes(contenido)).hexdigest(),
         len(leido["eventos"]), len(plan["nuevos"]), len(plan["cambiados"]), len(plan["retirados"]),
         len(plan["descartados"]), json.dumps(detalle, ensure_ascii=False), persona_id, texto)).lastrowid
    return {**resultado, "importacion_id": iid}


# --- Solapes (se avisan, no se impiden) ------------------------------------------------------------------------


def _solapes(conn: sqlite3.Connection, unidad_id: int, hoy: date, calendario_id: int | None = None,
             en_lugar: list[dict] | None = None) -> list[dict]:
    """Noches de una unidad que un bloqueo comparte con una reserva confirmada (que no es la suya) o con un bloqueo de
    otro calendario. Salida no inclusiva (RFC 5545, §3.6.1): llegar el día que otro sale no es solape. Los bloqueos
    que el dueño marcó como «no es un problema» no cuentan. Con `calendario_id` y `en_lugar`, los bloqueos de ese
    calendario se sustituyen por los de `en_lugar` (vista previa)."""
    bloqueos = [dict(f) for f in conn.execute(
        "SELECT b.*, c.origen, c.nombre AS calendario FROM bloqueo_externo b JOIN calendario_externo c"
        " ON c.id = b.calendario_id WHERE c.unidad_id = ? AND b.estado = 'activo' AND b.salida > ?",
        (unidad_id, hoy.isoformat()))]
    if calendario_id is not None and en_lugar is not None:
        cal = _fila_calendario(conn, calendario_id)
        bloqueos = [b for b in bloqueos if b["calendario_id"] != calendario_id]
        bloqueos += [{**b, "origen": cal["origen"], "calendario": cal["nombre"]} for b in en_lugar]
    bloqueos = [b for b in bloqueos if not b.get("ignorado_motivo")]
    reservas = [dict(f) for f in conn.execute(
        "SELECT id, numero, llegada, salida, origen FROM reserva WHERE unidad_id = ? AND estado = 'confirmada'"
        " AND salida > ?", (unidad_id, hoy.isoformat()))]
    salida = []
    for b in sorted(bloqueos, key=lambda x: (x["llegada"], x["uid"])):
        for r in reservas:
            if r["id"] != b.get("reserva_id") and r["llegada"] < b["salida"] and b["llegada"] < r["salida"]:
                salida.append({"bloqueo_id": b.get("id"), "uid": b["uid"], "origen": b["origen"],
                               "llegada": b["llegada"], "salida": b["salida"], "con": "reserva",
                               "reserva": r["numero"], "desde": max(b["llegada"], r["llegada"]),
                               "hasta": min(b["salida"], r["salida"]),
                               "texto": f"{ORIGENES[b['origen']]} tiene ocupadas noches de la reserva {r['numero']}"
                                        f" ({max(b['llegada'], r['llegada'])} a {min(b['salida'], r['salida'])})."
                                        " Si es la misma, enlázala; si no, es una doble reserva."})
    for i, a in enumerate(bloqueos):
        for b in bloqueos[i + 1:]:
            if a["calendario_id"] != b["calendario_id"] and a["llegada"] < b["salida"] and b["llegada"] < a["salida"]:
                if a.get("reserva_id") and a.get("reserva_id") == b.get("reserva_id"):
                    continue
                salida.append({"bloqueo_id": a.get("id"), "uid": a["uid"], "origen": a["origen"],
                               "llegada": a["llegada"], "salida": a["salida"], "con": "bloqueo",
                               "otro_origen": b["origen"], "desde": max(a["llegada"], b["llegada"]),
                               "hasta": min(a["salida"], b["salida"]),
                               "texto": f"{ORIGENES[a['origen']]} y {ORIGENES[b['origen']]} tienen ocupadas las"
                                        f" mismas noches ({max(a['llegada'], b['llegada'])} a"
                                        f" {min(a['salida'], b['salida'])}): posible doble reserva."})
    return salida


def solapes(conn: sqlite3.Connection, unidad_id: int, hoy: date) -> list[dict]:
    al.unidad(conn, unidad_id)
    return _solapes(conn, unidad_id, hoy)


def solapes_de_reserva(conn: sqlite3.Connection, reserva_id: int, hoy: date) -> list[dict]:
    """Los avisos de solape que tocan una reserva, para enseñarlos en su ficha."""
    r = al._fila_reserva(conn, reserva_id)
    return [s for s in _solapes(conn, r["unidad_id"], hoy) if s.get("reserva") == r["numero"]]


# --- Lo que decide el dueño con cada bloqueo -------------------------------------------------------------------


def _fila_bloqueo(conn: sqlite3.Connection, bloqueo_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT b.*, c.unidad_id, c.origen, r.estado AS reserva_estado FROM bloqueo_externo b"
                     " JOIN calendario_externo c ON c.id = b.calendario_id LEFT JOIN reserva r ON r.id = b.reserva_id"
                     " WHERE b.id = ?", (bloqueo_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el bloqueo {bloqueo_id}.")
    return f


def _abierto(b: sqlite3.Row) -> None:
    if b["estado"] != "activo":
        raise DatoNoValido("Ese bloqueo ya no está en el calendario de la plataforma.")
    # Si la reserva que se hizo con él está anulada (se apuntó con otro titular, por ejemplo) y la plataforma sigue con
    # esas noches, se decide otra vez: si no, el huésped que viene se quedaría sin reserva, sin parte y sin limpieza.
    if b["reserva_id"] and b["reserva_estado"] != "anulada":
        raise DatoNoValido("Ese bloqueo ya es una reserva.")


def bloqueos(conn: sqlite3.Connection, unidad_id: int, hoy: date, con_retirados: bool = False) -> list[dict]:
    """Los bloqueos de una unidad que salen después de hoy, con su estado y lo que falta: completarlos (quién viene,
    para el parte), enlazarlos o marcarlos."""
    al.unidad(conn, unidad_id)
    sql = ("SELECT b.*, c.origen, c.nombre AS calendario, r.numero AS reserva, r.llegada AS reserva_llegada,"
           " r.salida AS reserva_salida, r.estado AS reserva_estado FROM bloqueo_externo b"
           " JOIN calendario_externo c ON c.id = b.calendario_id LEFT JOIN reserva r ON r.id = b.reserva_id"
           " WHERE c.unidad_id = ? AND b.salida > ?" + ("" if con_retirados else " AND b.estado = 'activo'")
           + " ORDER BY b.llegada, b.id")
    lista = []
    for f in conn.execute(sql, (unidad_id, hoy.isoformat())):
        d = dict(f)
        anulada = d["reserva_estado"] == "anulada"
        d["por_decidir"] = d["estado"] == "activo" and (not d["reserva_id"] or anulada)
        if anulada and d["estado"] == "activo":
            d["aviso"] = (f"La reserva {d['reserva']} está anulada y {ORIGENES[d['origen']]} sigue con esas noches: si"
                          " viene alguien, complétalo otra vez.")
        elif d["reserva_id"] and not anulada and (d["reserva_llegada"], d["reserva_salida"]) != (d["llegada"],
                                                                                                 d["salida"]):
            d["aviso"] = (f"La reserva {d['reserva']} tiene otras fechas que {ORIGENES[d['origen']]}"
                          f" ({d['reserva_llegada']} a {d['reserva_salida']}): revísala.")
        elif d["estado"] == "retirado" and d["reserva_id"] and not anulada:
            d["aviso"] = f"{ORIGENES[d['origen']]} ya no tiene estas noches: mira si la reserva {d['reserva']} sigue."
        elif d["estado"] == "activo" and not d["reserva_id"] and not d["ignorado_motivo"]:
            d["aviso"] = "Sin completar: di quién viene para el parte de viajeros (RD 933/2021, anexo I)."
        else:
            d["aviso"] = None
        lista.append({**d, "origen_texto": ORIGENES[d["origen"]], "noches": al.noches(d["llegada"], d["salida"])})
    return lista


def completar(conn: sqlite3.Connection, bloqueo_id: int, cliente_id: int, d: dict, persona_id: int,
              momento: datetime | None = None) -> int:
    """Crea la reserva de un bloqueo: la unidad, las fechas y el origen salen del bloqueo; el titular, los viajeros, el
    precio y el número de la plataforma los pone el dueño. Si choca con otra reserva, no se crea (A1, sin solapes)."""
    momento = momento or datetime.now()
    b = _fila_bloqueo(conn, bloqueo_id)
    _abierto(b)
    datos = {**d, "unidad_id": b["unidad_id"], "llegada": b["llegada"], "salida": b["salida"], "origen": b["origen"]}
    # Sin la fecha de la reserva, la del día en que se vio el bloqueo por primera vez: la reserva ya existía entonces,
    # y el plazo de 24 horas del RD 933/2021, art. 6.3 a), cuenta «al realizar la reserva», no al completarla.
    datos["fecha_contrato"] = d.get("fecha_contrato") or b["visto_primero"][:10]
    rid = al.crear_reserva(conn, cliente_id, datos, persona_id, momento)
    conn.execute("UPDATE bloqueo_externo SET reserva_id = ?, ignorado_motivo = NULL, decidido_por = ?, decidido = ?"
                 " WHERE id = ?", (rid, persona_id, al._momento(momento), bloqueo_id))
    return rid


def enlazar(conn: sqlite3.Connection, bloqueo_id: int, reserva_id: int, persona_id: int,
            momento: datetime | None = None) -> None:
    """El bloqueo es una reserva que ya está apuntada (a mano, o la nuestra devuelta por la plataforma)."""
    b = _fila_bloqueo(conn, bloqueo_id)
    _abierto(b)
    r = al._fila_reserva(conn, reserva_id)
    if r["estado"] != "confirmada":
        raise DatoNoValido(f"La reserva {r['numero']} está anulada.")
    if r["unidad_id"] != b["unidad_id"]:
        raise DatoNoValido(f"La reserva {r['numero']} es de otra unidad.")
    if not (r["llegada"] < b["salida"] and b["llegada"] < r["salida"]):
        raise DatoNoValido(f"La reserva {r['numero']} no comparte ninguna noche con ese bloqueo.")
    otro = conn.execute("SELECT id FROM bloqueo_externo WHERE reserva_id = ?", (reserva_id,)).fetchone()
    if otro:
        raise DatoNoValido(f"La reserva {r['numero']} ya está enlazada con otro bloqueo.")
    conn.execute("UPDATE bloqueo_externo SET reserva_id = ?, ignorado_motivo = NULL, decidido_por = ?, decidido = ?"
                 " WHERE id = ?", (reserva_id, persona_id, al._momento(momento), bloqueo_id))


def no_es_problema(conn: sqlite3.Connection, bloqueo_id: int, motivo: str, persona_id: int,
                   momento: datetime | None = None) -> None:
    """El dueño dice que ese bloqueo no es una reserva que falte ni un solape (lo cerró él en la plataforma, por
    ejemplo). Deja de avisar hasta que la plataforma cambie sus fechas."""
    b = _fila_bloqueo(conn, bloqueo_id)
    _abierto(b)
    motivo = al._texto(motivo, "el motivo", 300, obligatorio=True)
    conn.execute("UPDATE bloqueo_externo SET reserva_id = NULL, ignorado_motivo = ?, decidido_por = ?, decidido = ?"
                 " WHERE id = ?",
                 (motivo, persona_id, al._momento(momento), bloqueo_id))
