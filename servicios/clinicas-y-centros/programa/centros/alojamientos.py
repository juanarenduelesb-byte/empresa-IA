"""Alojamientos I (A1, 14/12/2026; AL7 y AL8): datos del alojamiento, unidades y reservas a mano sin solapes.

Lo que pide la norma, leído en el BOE el 14/12/2026 (RD 933/2021, https://www.boe.es/buscar/act.php?id=BOE-A-2021-17461,
sin modificaciones; copiado en `servicios/oficios/alojamientos/normativa.md`):

- **Profesional o no (art. 5.4 y anexo I A o B).** Quien hospeda de manera no profesional no lleva el registro ni
  lo conserva (art. 5.4) y comunica otros datos: anexo I B en vez de A. El alojamiento lo dice al darse de alta.
- **Datos del que alquila (anexo I, incisos 1 y 2; se comunican antes de empezar, art. 6.1).** Profesional: A.1
  (empresa arrendadora: nombre o razón social, CIF o NIF, municipio, provincia, teléfono, correo, web, URL del
  anuncio) y A.2 (establecimiento: tipo, denominación, dirección completa, código postal, localidad y provincia).
  No profesional: B.1 (titular del inmueble: nombre, apellidos, sexo, número y tipo de documento, nacionalidad,
  fecha de nacimiento, teléfono y correo). El número de documento va **cifrado** con la clave del centro (D-042).
- **Datos del inmueble (A.4.c y B.2).** Cada unidad lleva su dirección completa (y código postal, B.2.a), localidad
  y país (B.2.b y c), número de habitaciones y si tiene conexión a Internet.
- **Datos del contrato (A.4.a y b).** Cada reserva lleva su número de referencia y su fecha, y la fecha y hora de
  entrada y de salida.

Lo que no es de ninguna norma y es de la pantalla: las plazas de cada unidad (para no apuntar más viajeros de los
que caben), la hora de entrada y salida propuesta por unidad y el origen de la reserva (directa, Airbnb, Booking,
Vrbo u otra; patrón de los calendarios de Lodgify y Net2rent, AL8).

**Sin solapes.** Dos reservas confirmadas de la misma unidad no pueden compartir una noche. La salida **no es
inclusiva**, como `DTEND` en RFC 5545, §3.6.1 («specifies the non-inclusive end of the event»): una reserva del 3 al
6 deja libre la noche del 6, así que otra puede llegar el 6. Ese día, además, la salida tiene que ser a la hora de
la llegada o antes. Lo comprueba el código con un mensaje claro y, por si acaso, la base (migración 0046).

**Nada se borra.** Las reservas se anulan con su motivo y cada alta, cambio y anulación queda en su historia (quién,
cuándo, qué había antes y qué hay después). Las unidades se dan de baja; no se puede con reservas por llegar.

Viajeros y parte (AL9), los dos plazos de 24 horas del art. 6.3 (AL10) y el pago (AL13) están en
`alojamientos_parte.py` (A2); los calendarios de Airbnb, Booking y Vrbo (AL14), en `alojamientos_calendario.py`
(A3). El precio es el total de la estancia que apunta el dueño, con IVA; el IVA de cada reserva (AL16) lo propone
`alojamientos_factura.py` (A7) y lo confirma el dueño. La tasa turística no se calcula (no leída).
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import date, datetime

from . import cifrado, visto
from .errores import DatoNoValido, NoEncontrado

TIPOS_UNIDAD = {"apartamento": "Apartamento", "habitacion": "Habitación", "casa": "Casa"}
ORIGENES = {"directa": "Directa", "airbnb": "Airbnb", "booking": "Booking.com", "vrbo": "Vrbo", "otra": "Otra"}
# Anexo I B.1.f: «Tipo de documento (DNI, pasaporte, TIE)». Son los nombres de la norma, no los códigos de
# SES.Hospedajes (no leídos: solo se descargan desde dentro de la plataforma).
TIPOS_DOCUMENTO = {"dni": "DNI", "pasaporte": "Pasaporte", "tie": "TIE"}
SEXOS = {"mujer": "Mujer", "hombre": "Hombre"}
MAX_NOCHES = 365  # de la pantalla: una reserva de más de un año es casi seguro un error al apuntar la fecha
_HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Anexo I, incisos 1 y 2, campo por campo: (columna, qué es, inciso). Lo que «falta» se calcula de aquí.
CAMPOS_A1 = [("titular", "Nombre o razón social del titular", "A.1.a"), ("nif", "CIF o NIF", "A.1.b"),
             ("municipio", "Municipio", "A.1.c"), ("provincia", "Provincia", "A.1.d"),
             ("telefono", "Teléfono fijo o móvil", "A.1.e"), ("correo", "Correo electrónico", "A.1.f"),
             ("web", "Web de la empresa", "A.1.g"), ("url_anuncio", "URL para identificar el anuncio", "A.1.h")]
CAMPOS_A2 = [("tipo_establecimiento", "Tipo de establecimiento", "A.2.a"), ("denominacion", "Denominación", "A.2.b"),
             ("direccion", "Dirección completa", "A.2.c"), ("codigo_postal", "Código postal", "A.2.d"),
             ("localidad", "Localidad", "A.2.e"), ("provincia_establecimiento", "Provincia", "A.2.e")]
CAMPOS_B1 = [("nombre", "Nombre", "B.1.a"), ("apellido1", "Primer apellido", "B.1.b"),
             ("apellido2", "Segundo apellido", "B.1.c"), ("sexo", "Sexo", "B.1.d"),
             ("documento", "Número de documento de identidad", "B.1.e"),
             ("tipo_documento", "Tipo de documento (DNI, pasaporte, TIE)", "B.1.f"),
             ("nacionalidad", "Nacionalidad", "B.1.g"), ("fecha_nacimiento", "Fecha de nacimiento", "B.1.h"),
             ("telefono", "Teléfono fijo o móvil", "B.1.i"), ("correo", "Correo electrónico", "B.1.j")]
# Datos del inmueble de cada unidad: A.4.c (profesional) y B.2 (no profesional).
CAMPOS_INMUEBLE_A = [("direccion", "Dirección completa", "A.4.c"), ("habitaciones", "Número de habitaciones", "A.4.c"),
                     ("internet", "Conexión a Internet (sí o no)", "A.4.c")]
CAMPOS_INMUEBLE_B = [("direccion", "Dirección completa", "B.2.a"), ("codigo_postal", "Código postal", "B.2.a"),
                     ("localidad", "Localidad", "B.2.b"), ("pais", "País", "B.2.c"),
                     ("habitaciones", "Número de habitaciones", "B.2.d"),
                     ("internet", "Conexión a Internet (sí o no)", "B.2.e")]
# Textos del alojamiento: (columna, cómo se dice, máximo).
_TEXTOS_ALOJAMIENTO = {"titular": ("el nombre o razón social", 120), "municipio": ("el municipio", 80),
                       "provincia": ("la provincia", 60), "telefono": ("el teléfono", 30),
                       "correo": ("el correo", 120), "web": ("la web", 200), "url_anuncio": ("la URL del anuncio", 300),
                       "tipo_establecimiento": ("el tipo de establecimiento", 60),
                       "denominacion": ("la denominación", 120), "direccion": ("la dirección", 200),
                       "localidad": ("la localidad", 80), "provincia_establecimiento": ("la provincia", 60),
                       "nombre": ("el nombre", 60), "apellido1": ("el primer apellido", 60),
                       "apellido2": ("el segundo apellido", 60), "nacionalidad": ("la nacionalidad", 60)}
_TEXTOS_UNIDAD = {"direccion": ("la dirección", 200), "localidad": ("la localidad", 80),
                  "provincia": ("la provincia", 60), "pais": ("el país", 60), "notas": ("las notas", 1000)}


def _texto(valor, nombre: str, maximo: int, obligatorio: bool = False) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    valor = (valor or "").strip() if nombre == "las notas" else " ".join((valor or "").split())
    if not valor:
        if obligatorio:
            raise DatoNoValido(f"Escribe {nombre}.")
        return None
    if len(valor) > maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} tiene como mucho {maximo} caracteres.")
    return valor


def _fecha(valor, nombre: str) -> date:
    if not isinstance(valor, str) or not _FECHA.match(valor):
        raise DatoNoValido(f"{nombre} no es una fecha (AAAA-MM-DD).")
    try:
        return date.fromisoformat(valor)
    except ValueError:
        raise DatoNoValido(f"{nombre} no es una fecha que exista.") from None


def _hora(valor, nombre: str) -> str:
    if not isinstance(valor, str) or not _HORA.match(valor):
        raise DatoNoValido(f"{nombre} no es una hora (HH:MM).")
    return valor


def _codigo_postal(valor) -> str | None:
    v = _texto(valor, "el código postal", 10)
    if v is None:
        return None
    v = v.upper()
    if not re.fullmatch(r"[A-Z0-9 -]+", v):
        raise DatoNoValido("El código postal lleva solo cifras y letras.")
    return v


def _momento(momento: datetime | None) -> str:
    return (momento or datetime.now()).isoformat(timespec="seconds")


def fecha_larga(d: date) -> str:
    meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
             "noviembre", "diciembre"]
    return f"{d.day} de {meses[d.month - 1]} de {d.year}"


def noches(llegada: str, salida: str) -> int:
    """Noches de una estancia: la salida no cuenta (RFC 5545, §3.6.1, DTEND no inclusivo)."""
    return (date.fromisoformat(salida) - date.fromisoformat(llegada)).days


# --- Alojamiento (anexo I, incisos 1 y 2) -------------------------------------------------------------------


def _fila_alojamiento(conn: sqlite3.Connection) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM alojamiento WHERE id = 1").fetchone()


def faltan_alojamiento(d: dict | None) -> list[dict]:
    """Qué dato de los incisos 1 y 2 del anexo I falta, con su inciso. Sin datos, primero decir si es profesional."""
    if d is None:
        return [{"campo": "profesional", "texto": "Si el alojamiento es profesional o no", "inciso": "art. 5.4"}]
    campos = CAMPOS_A1 + CAMPOS_A2 if d["profesional"] else CAMPOS_B1
    return [{"campo": c, "texto": t, "inciso": i} for c, t, i in campos if d.get(c) in (None, "")]


def datos(conn: sqlite3.Connection) -> dict | None:
    """Los datos del alojamiento, con el número de documento del titular ya descifrado (solo los ve dirección)."""
    f = _fila_alojamiento(conn)
    if f is None:
        return None
    d = dict(f)
    guardado = d.pop("documento_cifrado")
    d["documento"] = cifrado.descifrar_texto(guardado, cifrado.clave_de(conn)) if guardado else None
    d["profesional"] = bool(d["profesional"])
    return d


def presenta(conn: sqlite3.Connection) -> dict:
    d = datos(conn)
    return {"alojamiento": d, "faltan": faltan_alojamiento(d)}


def guardar_alojamiento(conn: sqlite3.Connection, cambios: dict, persona_id: int,
                        momento: datetime | None = None) -> None:
    """Da de alta o cambia los datos del alojamiento. Solo se cambia lo que llega en `cambios`."""
    actual = datos(conn) or {}
    nuevo = {**actual, **cambios}
    if "profesional" not in nuevo or not isinstance(nuevo["profesional"], bool):
        raise DatoNoValido("Di si el alojamiento es profesional o no (RD 933/2021, art. 5.4): cambia qué datos pide"
                           " el anexo I.")
    limpio: dict = {"profesional": int(nuevo["profesional"])}
    for campo, (nombre, maximo) in _TEXTOS_ALOJAMIENTO.items():
        limpio[campo] = _texto(nuevo.get(campo), nombre, maximo)
    nif = _texto(nuevo.get("nif"), "el CIF o NIF", 20)
    limpio["nif"] = re.sub(r"[\s.-]", "", nif).upper() if nif else None
    if limpio["nif"] and not re.fullmatch(r"[A-Z0-9]{1,15}", limpio["nif"]):
        raise DatoNoValido("El CIF o NIF lleva solo letras y cifras (sin espacios, puntos ni guiones).")
    limpio["codigo_postal"] = _codigo_postal(nuevo.get("codigo_postal"))
    if limpio["correo"] and "@" not in limpio["correo"]:
        raise DatoNoValido("El correo no lleva @.")
    sexo = nuevo.get("sexo") or None
    if sexo is not None and sexo not in SEXOS:
        raise DatoNoValido(f"El sexo es uno de: {', '.join(SEXOS.values())} (o déjalo vacío si no consta).")
    limpio["sexo"] = sexo
    tipo = nuevo.get("tipo_documento") or None
    if tipo is not None and tipo not in TIPOS_DOCUMENTO:
        raise DatoNoValido(f"El tipo de documento es uno de: {', '.join(TIPOS_DOCUMENTO.values())} (anexo I B.1.f).")
    limpio["tipo_documento"] = tipo
    nacimiento = nuevo.get("fecha_nacimiento") or None
    if nacimiento is not None:
        d = _fecha(nacimiento, "La fecha de nacimiento")
        if d >= (momento or datetime.now()).date():
            raise DatoNoValido("La fecha de nacimiento tiene que ser anterior a hoy.")
    limpio["fecha_nacimiento"] = nacimiento
    documento = _texto(nuevo.get("documento"), "el número de documento", 30)
    documento = re.sub(r"[\s.-]", "", documento).upper() if documento else None
    limpio["documento_cifrado"] = cifrado.cifrar_texto(documento, cifrado.clave_de(conn)) if documento else None
    limpio["persona_id"] = persona_id
    limpio["actualizado"] = _momento(momento)
    columnas = ", ".join(limpio)
    marcas = ", ".join("?" for _ in limpio)
    poner = ", ".join(f"{c} = excluded.{c}" for c in limpio)
    conn.execute(f"INSERT INTO alojamiento (id, {columnas}) VALUES (1, {marcas})"  # noqa: S608 (columnas fijas)
                 f" ON CONFLICT (id) DO UPDATE SET {poner}", tuple(limpio.values()))


def es_profesional(conn: sqlite3.Connection) -> bool | None:
    f = conn.execute("SELECT profesional FROM alojamiento WHERE id = 1").fetchone()
    return None if f is None else bool(f[0])


# --- Unidades (anexo I A.4.c y B.2) ------------------------------------------------------------------------


def _fila_unidad(conn: sqlite3.Connection, unidad_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM unidad WHERE id = ?", (unidad_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la unidad {unidad_id}.")
    return f


def _limpiar_unidad(conn: sqlite3.Connection, d: dict, unidad_id: int | None = None) -> dict:
    limpio: dict = {}
    nombre = _texto(d.get("nombre"), "el nombre de la unidad", 60, obligatorio=True)
    # Sin distinguir mayúsculas ni tildes en mayúscula (COLLATE NOCASE de SQLite solo sabe de la A a la Z).
    otra = any(f["nombre"].casefold() == nombre.casefold()
               for f in conn.execute("SELECT nombre FROM unidad WHERE id IS NOT ?", (unidad_id,)))
    if otra:
        raise DatoNoValido(f"Ya hay una unidad que se llama «{nombre}».")
    limpio["nombre"] = nombre
    if d.get("tipo") not in TIPOS_UNIDAD:
        raise DatoNoValido(f"El tipo de unidad es uno de: {', '.join(TIPOS_UNIDAD.values())}.")
    limpio["tipo"] = d["tipo"]
    for campo, (texto, maximo) in _TEXTOS_UNIDAD.items():
        limpio[campo] = _texto(d.get(campo), texto, maximo)
    limpio["pais"] = limpio["pais"] or "España"
    limpio["codigo_postal"] = _codigo_postal(d.get("codigo_postal"))
    habitaciones = d.get("habitaciones")
    if habitaciones is not None and (isinstance(habitaciones, bool) or not isinstance(habitaciones, int)
                                     or not 1 <= habitaciones <= 50):
        raise DatoNoValido("El número de habitaciones va de 1 a 50.")
    limpio["habitaciones"] = habitaciones
    internet = d.get("internet")
    if internet is not None and not isinstance(internet, bool):
        raise DatoNoValido("La conexión a Internet es sí o no.")
    limpio["internet"] = None if internet is None else int(internet)
    plazas = d.get("plazas")
    if isinstance(plazas, bool) or not isinstance(plazas, int) or not 1 <= plazas <= 50:
        raise DatoNoValido("Las plazas (cuántas personas caben) van de 1 a 50.")
    limpio["plazas"] = plazas
    limpio["hora_llegada"] = _hora(d.get("hora_llegada", "16:00"), "La hora de llegada")
    limpio["hora_salida"] = _hora(d.get("hora_salida", "11:00"), "La hora de salida")
    return limpio


def faltan_unidad(u: dict, profesional: bool | None) -> list[dict]:
    """Los datos del inmueble que pide el anexo I (A.4.c si es profesional, B.2 si no) y faltan en la unidad."""
    if profesional is None:
        return []
    campos = CAMPOS_INMUEBLE_A if profesional else CAMPOS_INMUEBLE_B
    return [{"campo": c, "texto": t, "inciso": i} for c, t, i in campos if u.get(c) in (None, "")]


def _presenta_unidad(u: dict, profesional: bool | None) -> dict:
    u = dict(u)
    u["internet"] = None if u["internet"] is None else bool(u["internet"])
    return {**u, "tipo_texto": TIPOS_UNIDAD[u["tipo"]], "faltan": faltan_unidad(u, profesional)}


def unidades(conn: sqlite3.Connection, con_bajas: bool = False) -> list[dict]:
    pro = es_profesional(conn)
    sql = "SELECT * FROM unidad" + ("" if con_bajas else " WHERE baja_fecha IS NULL") + " ORDER BY nombre"
    return [_presenta_unidad(dict(f), pro) for f in conn.execute(sql)]


def unidad(conn: sqlite3.Connection, unidad_id: int) -> dict:
    return _presenta_unidad(dict(_fila_unidad(conn, unidad_id)), es_profesional(conn))


def crear_unidad(conn: sqlite3.Connection, d: dict, momento: datetime | None = None) -> int:
    limpio = _limpiar_unidad(conn, d)
    limpio["creado"] = _momento(momento)
    columnas = ", ".join(limpio)
    return conn.execute(f"INSERT INTO unidad ({columnas}) VALUES ({', '.join('?' for _ in limpio)})",  # noqa: S608
                        tuple(limpio.values())).lastrowid


def cambiar_unidad(conn: sqlite3.Connection, unidad_id: int, cambios: dict, hoy: date) -> None:
    actual = dict(_fila_unidad(conn, unidad_id))
    if actual["baja_fecha"]:
        raise DatoNoValido("Esa unidad está de baja: no se cambia.")
    actual["internet"] = None if actual["internet"] is None else bool(actual["internet"])
    limpio = _limpiar_unidad(conn, {**actual, **cambios}, unidad_id)
    if limpio["plazas"] < actual["plazas"]:
        mas = conn.execute("SELECT numero, viajeros FROM reserva WHERE unidad_id = ? AND estado = 'confirmada'"
                           " AND salida > ? AND viajeros > ? ORDER BY llegada LIMIT 1",
                           (unidad_id, hoy.isoformat(), limpio["plazas"])).fetchone()
        if mas:
            raise DatoNoValido(f"La reserva {mas['numero']} lleva {mas['viajeros']} viajeros: no bajes las plazas a"
                               f" {limpio['plazas']} sin cambiarla antes.")
    poner = ", ".join(f"{c} = ?" for c in limpio)
    conn.execute(f"UPDATE unidad SET {poner} WHERE id = ?", (*limpio.values(), unidad_id))  # noqa: S608


def baja_unidad(conn: sqlite3.Connection, unidad_id: int, motivo: str, hoy: date) -> None:
    u = _fila_unidad(conn, unidad_id)
    if u["baja_fecha"]:
        raise DatoNoValido("Esa unidad ya está de baja.")
    motivo = _texto(motivo, "el motivo de la baja", 300, obligatorio=True)
    pendiente = conn.execute("SELECT numero, llegada FROM reserva WHERE unidad_id = ? AND estado = 'confirmada'"
                             " AND salida > ? ORDER BY llegada LIMIT 1", (unidad_id, hoy.isoformat())).fetchone()
    if pendiente:
        raise DatoNoValido(f"La unidad tiene la reserva {pendiente['numero']} (llega el"
                           f" {fecha_larga(date.fromisoformat(pendiente['llegada']))}): anúlala o cámbiala de unidad"
                           " antes de darla de baja.")
    conn.execute("UPDATE unidad SET baja_fecha = ?, baja_motivo = ? WHERE id = ?", (hoy.isoformat(), motivo, unidad_id))


# --- Reservas (anexo I A.4.a y b; sin solapes con la salida no inclusiva, RFC 5545 §3.6.1) ----------------

_CAMPOS_RESERVA = ("unidad_id", "llegada", "hora_llegada", "salida", "hora_salida", "viajeros", "precio_cent",
                   "origen", "referencia_origen", "fecha_contrato", "notas")


def _fila_reserva(conn: sqlite3.Connection, reserva_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM reserva WHERE id = ?", (reserva_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la reserva {reserva_id}.")
    return f


def _quien(conn: sqlite3.Connection, cliente_id: int) -> str:
    f = conn.execute("SELECT nombre, apellidos FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
    return " ".join(x for x in (f["nombre"], f["apellidos"]) if x) if f else "?"


def _limpiar_reserva(conn: sqlite3.Connection, d: dict, hoy: date, reserva_id: int | None = None,
                     baja_vale: bool = False) -> dict:
    """`baja_vale`: la reserva ya era de esa unidad y no cambia de fechas (una estancia pasada de una unidad que se dio
    de baja después se puede corregir, por ejemplo el precio antes de facturarla)."""
    limpio: dict = {}
    uid = d.get("unidad_id")
    if isinstance(uid, bool) or not isinstance(uid, int):
        raise DatoNoValido("Elige la unidad.")
    u = _fila_unidad(conn, uid)
    if u["baja_fecha"] and not baja_vale:
        raise DatoNoValido(f"La unidad «{u['nombre']}» está de baja: elige otra.")
    limpio["unidad_id"] = uid
    llegada = _fecha(d.get("llegada"), "La llegada")
    salida = _fecha(d.get("salida"), "La salida")
    if salida <= llegada:
        raise DatoNoValido("La salida tiene que ser al menos un día después de la llegada (la noche de la salida no"
                           " cuenta).")
    if (salida - llegada).days > MAX_NOCHES:
        raise DatoNoValido(f"Una reserva tiene como mucho {MAX_NOCHES} noches: revisa las fechas.")
    limpio["llegada"], limpio["salida"] = llegada.isoformat(), salida.isoformat()
    limpio["hora_llegada"] = _hora(d.get("hora_llegada") or u["hora_llegada"], "La hora de llegada")
    limpio["hora_salida"] = _hora(d.get("hora_salida") or u["hora_salida"], "La hora de salida")
    viajeros = d.get("viajeros")
    if isinstance(viajeros, bool) or not isinstance(viajeros, int) or viajeros < 1:
        raise DatoNoValido("Di cuántos viajeros vienen (al menos uno).")
    if viajeros > u["plazas"]:
        raise DatoNoValido(f"En «{u['nombre']}» caben {u['plazas']} personas y la reserva dice {viajeros}.")
    limpio["viajeros"] = viajeros
    precio = d.get("precio_cent")
    if isinstance(precio, bool) or not isinstance(precio, int) or not 0 <= precio <= 100_000_000:
        raise DatoNoValido("El precio de la estancia va en euros, de 0 a 1.000.000.")
    limpio["precio_cent"] = precio
    origen = d.get("origen")
    if origen not in ORIGENES:
        raise DatoNoValido(f"El origen es uno de: {', '.join(ORIGENES.values())}.")
    limpio["origen"] = origen
    ref = _texto(d.get("referencia_origen"), "el número de reserva de la plataforma", 40)
    if origen == "directa" and ref:
        raise DatoNoValido("Una reserva directa no lleva número de otra plataforma.")
    limpio["referencia_origen"] = ref
    if ref:
        repetida = conn.execute("SELECT numero FROM reserva WHERE origen = ? AND referencia_origen = ?"
                                " AND estado = 'confirmada' AND id IS NOT ?", (origen, ref, reserva_id)).fetchone()
        if repetida:
            raise DatoNoValido(f"La reserva {ORIGENES[origen]} {ref} ya está apuntada ({repetida['numero']}).")
    contrato = _fecha(d.get("fecha_contrato") or hoy.isoformat(), "La fecha de la reserva")
    if contrato > hoy:
        raise DatoNoValido("La fecha en que se hizo la reserva no puede ser posterior a hoy.")
    limpio["fecha_contrato"] = contrato.isoformat()
    limpio["notas"] = _texto(d.get("notas"), "las notas", 1000)
    _sin_solape(conn, limpio, u["nombre"], reserva_id)
    return limpio


def _sin_solape(conn: sqlite3.Connection, r: dict, nombre_unidad: str, reserva_id: int | None) -> None:
    """Ninguna noche compartida con otra reserva confirmada de la misma unidad (salida no inclusiva). El día en
    que una sale y otra llega, la salida es a la hora de la llegada o antes."""
    otra = conn.execute(
        "SELECT * FROM reserva WHERE unidad_id = ? AND estado = 'confirmada' AND id IS NOT ?"
        " AND llegada < ? AND ? < salida ORDER BY llegada LIMIT 1",
        (r["unidad_id"], reserva_id, r["salida"], r["llegada"])).fetchone()
    if otra:
        raise DatoNoValido(
            f"«{nombre_unidad}» ya está reservada del {fecha_larga(date.fromisoformat(otra['llegada']))} al"
            f" {fecha_larga(date.fromisoformat(otra['salida']))}"
            f" ({otra['numero']}, {_quien(conn, otra['cliente_id'])})."
            " La salida no cuenta como noche: se puede llegar el mismo día que sale la otra.")
    antes = conn.execute("SELECT numero, hora_salida FROM reserva WHERE unidad_id = ? AND estado = 'confirmada'"
                         " AND id IS NOT ? AND salida = ?", (r["unidad_id"], reserva_id, r["llegada"])).fetchone()
    if antes and antes["hora_salida"] > r["hora_llegada"]:
        raise DatoNoValido(f"Ese día sale la reserva {antes['numero']} a las {antes['hora_salida']}: la llegada tiene"
                           f" que ser a esa hora o después (pone {r['hora_llegada']}).")
    despues = conn.execute("SELECT numero, hora_llegada FROM reserva WHERE unidad_id = ? AND estado = 'confirmada'"
                           " AND id IS NOT ? AND llegada = ?", (r["unidad_id"], reserva_id, r["salida"])).fetchone()
    if despues and r["hora_salida"] > despues["hora_llegada"]:
        raise DatoNoValido(f"Ese día llega la reserva {despues['numero']} a las {despues['hora_llegada']}: la salida"
                           f" tiene que ser a esa hora o antes (pone {r['hora_salida']}).")


def _foto(fila: sqlite3.Row | dict) -> str:
    return json.dumps({c: fila[c] for c in (*_CAMPOS_RESERVA, "estado")}, ensure_ascii=False, sort_keys=True)


def _numero(conn: sqlite3.Connection, anio: int) -> str:
    f = conn.execute("SELECT COUNT(*) FROM reserva WHERE numero GLOB ?", (f"RS-{anio}-*",)).fetchone()
    return f"RS-{anio}-{f[0] + 1}"


def crear_reserva(conn: sqlite3.Connection, cliente_id: int, d: dict, persona_id: int,
                  momento: datetime | None = None) -> int:
    momento = momento or datetime.now()
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    limpio = _limpiar_reserva(conn, d, momento.date())
    texto = _momento(momento)
    numero = _numero(conn, momento.year)
    rid = conn.execute(
        f"INSERT INTO reserva (numero, cliente_id, persona_id, creado, {', '.join(_CAMPOS_RESERVA)})"  # noqa: S608
        f" VALUES (?, ?, ?, ?, {', '.join('?' for _ in _CAMPOS_RESERVA)})",
        (numero, cliente_id, persona_id, texto, *(limpio[c] for c in _CAMPOS_RESERVA))).lastrowid
    conn.execute("INSERT INTO reserva_cambio (reserva_id, version, tipo, despues, persona_id, momento)"
                 " VALUES (?, 1, 'alta', ?, ?, ?)", (rid, _foto({**limpio, "estado": "confirmada"}), persona_id, texto))
    return rid


def cambiar_reserva(conn: sqlite3.Connection, reserva_id: int, cambios: dict, persona_id: int,
                    motivo: str | None = None, momento: datetime | None = None,
                    version_vista: int | None = None) -> None:
    """Cambia fechas, unidad, viajeros, precio u origen. Lo que había queda en la historia."""
    momento = momento or datetime.now()
    actual = _fila_reserva(conn, reserva_id)
    if actual["estado"] == "anulada":
        raise DatoNoValido("Esa reserva está anulada: no se cambia. Haz otra.")
    if version_vista is not None:
        visto.comprobar(str(version_vista), str(actual["version"]), "esta reserva")
    base = {c: actual[c] for c in _CAMPOS_RESERVA}
    nuevo = {**base, **cambios}
    limpio = _limpiar_reserva(conn, nuevo, momento.date(), reserva_id,
                              baja_vale=all(nuevo[c] == actual[c] for c in ("unidad_id", "llegada", "salida")))
    llegaron = llegada_apuntada(conn, reserva_id)
    if llegaron and not limpio["llegada"] <= llegaron[:10] <= limpio["salida"]:
        raise DatoNoValido(f"Ya han llegado (el {fecha_larga(date.fromisoformat(llegaron[:10]))}): la estancia tiene"
                           " que incluir ese día. Si es otra estancia, apunta otra reserva.")
    if all(limpio[c] == actual[c] for c in _CAMPOS_RESERVA):
        return
    motivo = _texto(motivo, "el motivo del cambio", 300)
    version = actual["version"] + 1
    conn.execute("INSERT INTO reserva_cambio (reserva_id, version, tipo, antes, despues, motivo, persona_id, momento)"
                 " VALUES (?, ?, 'cambio', ?, ?, ?, ?, ?)",
                 (reserva_id, version, _foto(actual), _foto({**limpio, "estado": "confirmada"}), motivo, persona_id,
                  _momento(momento)))
    poner = ", ".join(f"{c} = ?" for c in _CAMPOS_RESERVA)
    conn.execute(f"UPDATE reserva SET {poner}, version = ? WHERE id = ?",  # noqa: S608
                 (*(limpio[c] for c in _CAMPOS_RESERVA), version, reserva_id))


def llegada_apuntada(conn: sqlite3.Connection, reserva_id: int) -> str | None:
    """Cuándo empezó la estancia, si ya se ha apuntado que han llegado."""
    f = conn.execute("SELECT momento FROM reserva_llegada WHERE reserva_id = ?", (reserva_id,)).fetchone()
    return f[0] if f else None


def anular_reserva(conn: sqlite3.Connection, reserva_id: int, motivo: str, persona_id: int,
                   momento: datetime | None = None, llegada_por_error: bool = False) -> None:
    """Anula la reserva. Con la llegada apuntada no se anula: la estancia ha empezado y su comunicación (RD 933/2021,
    art. 6.3 b) desaparecería de lo pendiente. Salvo que la llegada se apuntara por error (`llegada_por_error`, que
    solo dice el dueño): entonces queda escrito en el motivo."""
    actual = _fila_reserva(conn, reserva_id)
    if actual["estado"] == "anulada":
        raise DatoNoValido("Esa reserva ya está anulada.")
    motivo = _texto(motivo, "el motivo de la anulación", 300, obligatorio=True)
    if llegada_apuntada(conn, reserva_id):
        if not llegada_por_error:
            raise DatoNoValido("Ya han llegado: la estancia no se anula, porque su llegada hay que comunicarla (RD"
                               " 933/2021, art. 6.3 b). Si se van antes, cambia el día de salida. Si la llegada se"
                               " apuntó por error, la anula el dueño.")
        motivo = f"Llegada apuntada por error. {motivo}"[:300]
    version = actual["version"] + 1
    conn.execute("INSERT INTO reserva_cambio (reserva_id, version, tipo, antes, despues, motivo, persona_id, momento)"
                 " VALUES (?, ?, 'anulacion', ?, ?, ?, ?, ?)",
                 (reserva_id, version, _foto(actual), _foto({**dict(actual), "estado": "anulada"}), motivo,
                  persona_id, _momento(momento)))
    conn.execute("UPDATE reserva SET estado = 'anulada', version = ? WHERE id = ?", (version, reserva_id))


def _presenta_reserva(conn: sqlite3.Connection, f: sqlite3.Row | dict) -> dict:
    r = dict(f)
    u = conn.execute("SELECT nombre FROM unidad WHERE id = ?", (r["unidad_id"],)).fetchone()
    return {**r, "unidad": u["nombre"], "titular": _quien(conn, r["cliente_id"]),
            "origen_texto": ORIGENES[r["origen"]], "noches": noches(r["llegada"], r["salida"])}


def reserva(conn: sqlite3.Connection, reserva_id: int) -> dict:
    r = _presenta_reserva(conn, _fila_reserva(conn, reserva_id))
    historia = []
    for h in conn.execute("SELECT c.*, p.nombre AS quien FROM reserva_cambio c JOIN persona p ON p.id = c.persona_id"
                          " WHERE c.reserva_id = ? ORDER BY c.version", (reserva_id,)):
        antes = json.loads(h["antes"]) if h["antes"] else {}
        despues = json.loads(h["despues"])
        historia.append({"version": h["version"], "tipo": h["tipo"], "quien": h["quien"], "momento": h["momento"],
                         "motivo": h["motivo"],
                         "cambia": sorted(c for c in despues if antes and antes.get(c) != despues.get(c))})
    return {**r, "historia": historia}


def de_cliente(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    return [_presenta_reserva(conn, f) for f in conn.execute(
        "SELECT * FROM reserva WHERE cliente_id = ? ORDER BY llegada DESC, id DESC", (cliente_id,))]


def calendario(conn: sqlite3.Connection, desde: date, dias: int) -> dict:
    """Las unidades de alta y las reservas confirmadas que tocan alguna noche de `desde` a `desde + dias` (sin
    incluir ese último día), para pintar el calendario por unidad."""
    if not 1 <= dias <= 62:
        raise DatoNoValido("El calendario enseña de 1 a 62 días.")
    hasta = date.fromordinal(desde.toordinal() + dias)
    reservas = [_presenta_reserva(conn, f) for f in conn.execute(
        "SELECT * FROM reserva WHERE estado = 'confirmada' AND llegada < ? AND salida > ? ORDER BY llegada",
        (hasta.isoformat(), desde.isoformat()))]
    ocupadas = sum(min(date.fromisoformat(r["salida"]), hasta).toordinal()
                   - max(date.fromisoformat(r["llegada"]), desde).toordinal() for r in reservas)
    lista = unidades(conn)
    return {"desde": desde.isoformat(), "hasta": hasta.isoformat(), "dias": dias, "unidades": lista,
            "reservas": reservas, "noches_ocupadas": ocupadas, "noches_posibles": dias * len(lista)}
