"""Alojamientos II (A2, 14/12/2026; AL1 ◐, AL2, AL9, AL10 y AL13): parte de viajeros, pago y los dos plazos.

Norma releída en el BOE el 14/12/2026 (RD 933/2021, https://www.boe.es/buscar/act.php?id=BOE-A-2021-17461, sin
modificaciones; copia literal en `servicios/oficios/alojamientos/normativa.md`):

- **Art. 4.2.** «Los partes de entrada […] deberán ser firmados por toda persona mayor de catorce años […]. En el
  caso de las personas menores de catorce años, sus datos serán proporcionados por la persona mayor de edad de la
  que vayan acompañados.» Un parte por viajero; el menor de 14 lleva al adulto que lo acompaña. La firma en la
  tablet (AL11) llega con la pantalla: aquí se dice quién tiene que firmar.
- **Art. 4.3.** El establecimiento responde de que los datos «coincidan con los documentos […] que habrán de ser
  exhibidos». Recepción marca «documento visto»; sin esa marca el parte no está completo.
- **Art. 5.1 y anexo I A.3 o B.3.** Los datos de cada viajero: A.3 si el alojamiento es profesional (con el número
  de soporte, A.3.f) y B.3 si no (sin él). «Falta» se calcula de ahí, campo por campo con su inciso. El parentesco
  (A.3.o, B.3.n) solo «en el caso de que alguno sea menor de edad». Número de documento y de soporte, **cifrados**
  con la clave del centro (D-042).
- **Anexo I A.4.d y B.4.c (pago).** Tipo, identificación del medio, titular, caducidad de la tarjeta y fecha. El
  programa **no guarda el número de la tarjeta** (pregunta 20.a de docs/21): rechaza cualquier serie de más de cuatro
  cifras en un pago con tarjeta y, desde A6 (18/12/2026), un número de tarjeta entero (de 13 a 19 cifras que pasan el
  dígito de control de Luhn, ISO/IEC 7812-1) en **cualquier** tipo de pago y en el titular: con «otro» o «plataforma»
  también se podía escribir. El IBAN (A.4.d: «IBAN cuenta bancaria») lleva más de 19 cifras y se admite. La
  identificación del medio y la caducidad van cifradas.
- **Art. 5.3 (conservación, AL12).** Pasados tres años desde la salida, el programa propone bloquear los datos de los
  viajeros y del pago y el dueño lo confirma (`alojamientos_conservacion.py`); un parte bloqueado ya no se rellena.
- **Art. 6.3.** Comunicación «de manera inmediata, y en todo caso en un plazo no superior a 24 horas,
  respectivamente, a partir de»: a) «la reserva […] o, en su caso, su anulación» y b) «el inicio de los servicios
  contratados». Cada momento tiene su plazo de 24 horas y se apunta cuándo se comunicó. El de la reserva cuenta
  desde el día del contrato (`fecha_contrato`, a las 00:00 porque no se sabe la hora) si es anterior al día en que se
  apuntó: el 6.3 a) dice «al realizar la reserva», no al apuntarla (repaso del 15/12/2026). Comunicar también los
  **cambios** de la reserva es una propuesta (el artículo nombra la reserva y la anulación): lo confirma el abogado.
- **Art. 8.3 b).** Comunicar fuera de plazo es infracción leve; no comunicar, grave (8.2 b). Se dice en el aviso, sin
  cifras de multa (dependen de la LO 4/2015, no leída).

**SES.Hospedajes (AL1 ◐).** El formato del servicio web de Interior **no se ha leído** (solo se descarga desde dentro
de la plataforma, A0). El programa prepara un **resumen para copiar a mano** con los datos del anexo I y su inciso;
no es el fichero oficial, no lleva códigos de Interior (no se inventan) y **nada se envía**: `enviar` está apagado.

Lo que el RD no dice y no se inventa: qué hacer si el viajero no tiene segundo apellido, teléfono o correo. Recepción
lo marca «no consta» y el parte lo dice así.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import date, datetime, timedelta

from . import alojamientos as al
from . import cifrado, limite_efectivo, visto
from .errores import DatoNoValido, NoEncontrado

PLAZO = timedelta(hours=24)  # art. 6.3: «en todo caso en un plazo no superior a 24 horas»
CAMPO_FIRMA = "firma"  # línea de «Falta» por la firma del art. 4.2 (A12): cuenta, pero no frena
EDAD_FIRMA = 14  # art. 4.2: firman los mayores de catorce; los menores, con el adulto que los acompaña
MAYORIA = 18  # anexo I A.3.o y B.3.n: parentesco «en el caso de que alguno sea menor de edad»

# Anexo I A.3 (profesional) y B.3 (no profesional), campo por campo: (campo, qué es, inciso A, inciso B).
# El inciso B es None si B.3 no lo pide (solo el número de soporte).
CAMPOS_VIAJERO = [
    ("nombre", "Nombre", "A.3.a", "B.3.a"), ("apellido1", "Primer apellido", "A.3.b", "B.3.b"),
    ("apellido2", "Segundo apellido", "A.3.c", "B.3.c"), ("sexo", "Sexo", "A.3.d", "B.3.d"),
    ("documento", "Número de documento de identidad", "A.3.e", "B.3.e"),
    ("soporte", "Número de soporte del documento", "A.3.f", None),
    ("tipo_documento", "Tipo de documento (DNI, pasaporte, TIE)", "A.3.g", "B.3.f"),
    ("nacionalidad", "Nacionalidad", "A.3.h", "B.3.g"), ("fecha_nacimiento", "Fecha de nacimiento", "A.3.i", "B.3.h"),
    ("residencia_direccion", "Residencia habitual: dirección completa", "A.3.j", "B.3.i"),
    ("residencia_localidad", "Residencia habitual: localidad", "A.3.j", "B.3.i"),
    ("residencia_pais", "Residencia habitual: país", "A.3.j", "B.3.i"),
    ("telefono_fijo", "Teléfono fijo", "A.3.k", "B.3.j"), ("telefono_movil", "Teléfono móvil", "A.3.l", "B.3.k"),
    ("correo", "Correo electrónico", "A.3.m", "B.3.l"),
]
# Lo que recepción puede marcar como «no consta» porque el viajero no lo tiene. El número de documento, no.
PUEDE_NO_CONSTAR = {"apellido2", "sexo", "telefono_fijo", "telefono_movil", "correo"}
_TEXTOS = {"nombre": ("el nombre", 60), "apellido1": ("el primer apellido", 60),
           "apellido2": ("el segundo apellido", 60), "nacionalidad": ("la nacionalidad", 60),
           "residencia_direccion": ("la dirección de residencia", 200),
           "residencia_localidad": ("la localidad de residencia", 80), "residencia_pais": ("el país de residencia", 60),
           "telefono_fijo": ("el teléfono fijo", 30), "telefono_movil": ("el teléfono móvil", 30),
           "correo": ("el correo", 120), "parentesco": ("el parentesco", 40)}
_CIFRADOS = ("documento", "soporte")
# Art. 4.3: lo que recepción coteja con el documento exhibido. Si cambia después, hay que volver a verlo.
_DEL_DOCUMENTO = ("nombre", "apellido1", "apellido2", "sexo", "documento", "soporte", "tipo_documento", "nacionalidad",
                  "fecha_nacimiento")
# Lo de la reserva que va en el anexo I (A.3.n, A.4.a a c; B.3.m, B.4.a y b): un cambio de otra cosa (las notas, el
# precio, de qué plataforma viene) no cambia nada de lo comunicado, así que no abre otro plazo.
_CAMBIOS_QUE_SE_COMUNICAN = {"unidad_id", "llegada", "hora_llegada", "salida", "hora_salida", "viajeros",
                             "fecha_contrato"}

# Anexo I A.4.d y B.4.c: «Tipo (efectivo, tarjeta de crédito, plataforma de pago, transferencia...)».
TIPOS_PAGO = {"efectivo": "Efectivo", "tarjeta": "Tarjeta", "plataforma": "Plataforma de pago",
              "transferencia": "Transferencia", "otro": "Otro"}
_CIFRAS_SEGUIDAS = re.compile(r"\d[\d \-.]*\d|\d")
_CADUCIDAD = re.compile(r"^(0[1-9]|1[0-2])/\d{4}$")


def _edad(nacimiento: str, el_dia: date) -> int:
    n = date.fromisoformat(nacimiento)
    return el_dia.year - n.year - ((el_dia.month, el_dia.day) < (n.month, n.day))


def bloqueado(conn: sqlite3.Connection, reserva_id: int) -> str | None:
    """Cuándo se bloqueó el parte de la reserva (AL12, LO 3/2018, art. 32), o None."""
    f = conn.execute("SELECT bloqueado FROM parte_bloqueo WHERE reserva_id = ?", (reserva_id,)).fetchone()
    return f[0] if f else None


def _reserva_abierta(conn: sqlite3.Connection, reserva_id: int) -> sqlite3.Row:
    r = al._fila_reserva(conn, reserva_id)
    if r["estado"] == "anulada":
        raise DatoNoValido(f"La reserva {r['numero']} está anulada: no lleva parte.")
    if bloqueado(conn, reserva_id):
        raise DatoNoValido(f"El parte de {r['numero']} está bloqueado (pasó su plazo de conservación, RD 933/2021, art."
                           " 5.3): ya no se rellena.")
    return r


def _fila_viajero(conn: sqlite3.Connection, viajero_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM viajero WHERE id = ?", (viajero_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el viajero {viajero_id}.")
    return f


# --- Viajeros (anexo I A.3 o B.3; arts. 4.2 y 4.3) ---------------------------------------------------------


def _abre(conn: sqlite3.Connection, f: sqlite3.Row) -> dict:
    v = dict(f)
    clave = cifrado.clave_de(conn)
    for c in _CIFRADOS:
        guardado = v.pop(f"{c}_cifrado")
        v[c] = cifrado.descifrar_texto(guardado, clave) if guardado else None
    v["no_consta"] = json.loads(v["no_consta"])
    return v


def _limpiar_viajero(conn: sqlite3.Connection, r: sqlite3.Row, d: dict, profesional: bool,
                     viajero_id: int | None) -> dict:
    limpio: dict = {}
    for campo, (nombre, maximo) in _TEXTOS.items():
        limpio[campo] = al._texto(d.get(campo), nombre, maximo)
    if limpio["correo"] and "@" not in limpio["correo"]:
        raise DatoNoValido("El correo no lleva @.")
    sexo = d.get("sexo") or None
    if sexo is not None and sexo not in al.SEXOS:
        raise DatoNoValido(f"El sexo es uno de: {', '.join(al.SEXOS.values())} (o márcalo «no consta»).")
    limpio["sexo"] = sexo
    tipo = d.get("tipo_documento") or None
    if tipo is not None and tipo not in al.TIPOS_DOCUMENTO:
        raise DatoNoValido(f"El tipo de documento es uno de: {', '.join(al.TIPOS_DOCUMENTO.values())}"
                           " (anexo I A.3.g y B.3.f).")
    limpio["tipo_documento"] = tipo
    nacimiento = d.get("fecha_nacimiento") or None
    if nacimiento is not None:
        if al._fecha(nacimiento, "La fecha de nacimiento") > date.fromisoformat(r["llegada"]):
            raise DatoNoValido("La fecha de nacimiento es posterior a la llegada: revísala.")
    limpio["fecha_nacimiento"] = nacimiento
    for c in _CIFRADOS:
        valor = al._texto(d.get(c), "el número de documento" if c == "documento" else "el número de soporte", 30)
        valor = re.sub(r"[\s.-]", "", valor).upper() if valor else None
        if valor and not re.fullmatch(r"[A-Z0-9]+", valor):
            raise DatoNoValido("El número de documento o de soporte lleva solo letras y cifras.")
        limpio[c] = valor
    if limpio["soporte"] and not profesional:
        raise DatoNoValido("El número de soporte solo lo pide el anexo I A.3.f (alojamiento profesional); el B.3 no.")
    no_consta = d.get("no_consta") or []
    if not isinstance(no_consta, list) or any(c not in PUEDE_NO_CONSTAR for c in no_consta):
        raise DatoNoValido("«No consta» vale para el segundo apellido, el sexo, los teléfonos y el correo; el"
                           " documento, no.")
    for c in no_consta:
        if limpio[c]:
            raise DatoNoValido(f"{dict((x[0], x[1]) for x in CAMPOS_VIAJERO)[c]} está escrito y marcado «no consta»:"
                               " una de las dos.")
    limpio["no_consta"] = json.dumps(sorted(set(no_consta)))
    acompanante = d.get("acompanante_id")
    if acompanante is not None:
        if isinstance(acompanante, bool) or not isinstance(acompanante, int) or acompanante == viajero_id:
            raise DatoNoValido("Elige al adulto que acompaña de entre los viajeros de la reserva.")
        a = conn.execute("SELECT reserva_id, fecha_nacimiento FROM viajero WHERE id = ?", (acompanante,)).fetchone()
        if not a or a["reserva_id"] != r["id"]:
            raise DatoNoValido("El adulto que acompaña tiene que ser de la misma reserva.")
        if a["fecha_nacimiento"] and _edad(a["fecha_nacimiento"], date.fromisoformat(r["llegada"])) < MAYORIA:
            raise DatoNoValido("Quien acompaña a un menor tiene que ser mayor de edad (art. 4.2).")
    limpio["acompanante_id"] = acompanante
    return limpio


def huella(v: dict) -> str:
    """Lo que enseña el formulario de un viajero (`_abre`). Si se ha visto el documento o ha firmado, no cuenta."""
    return visto.huella([v[c] for c in (*_TEXTOS, "sexo", "tipo_documento", "fecha_nacimiento", *_CIFRADOS,
                                        "acompanante_id")], sorted(v["no_consta"]))


def guardar_viajero(conn: sqlite3.Connection, reserva_id: int, d: dict, persona_id: int,
                    viajero_id: int | None = None, momento: datetime | None = None,
                    huella_vista: str | None = None) -> int:
    """Da de alta o cambia el parte de un viajero. Se puede guardar a medias: lo que falta lo dice `faltan`."""
    r = _reserva_abierta(conn, reserva_id)
    profesional = al.es_profesional(conn)
    if profesional is None:
        raise DatoNoValido("Antes, di si el alojamiento es profesional o no (RD 933/2021, art. 5.4): cambia qué datos"
                           " pide el anexo I.")
    if viajero_id is not None:
        actual = _fila_viajero(conn, viajero_id)
        if actual["reserva_id"] != reserva_id:
            raise DatoNoValido("Ese viajero es de otra reserva.")
        antes = _abre(conn, actual)
        visto.comprobar(huella_vista, huella(antes), "el parte de este viajero")
        if not profesional:
            antes["soporte"] = None  # se escribió siendo profesional; el B.3 no lo pide y no se guarda de más
        d = {**antes, **d}
    limpio = _limpiar_viajero(conn, r, d, profesional, viajero_id)
    if viajero_id is not None:
        antes = {**_abre(conn, actual), "no_consta": actual["no_consta"]}
        if all(limpio[c] == antes[c] for c in limpio):
            return viajero_id  # nada cambia: ni la fecha del parte ni lo visto
        if any(limpio[c] != antes[c] for c in _DEL_DOCUMENTO):
            limpio["documento_visto"] = limpio["documento_visto_por"] = None  # art. 4.3: hay que volver a verlo
    clave = cifrado.clave_de(conn)
    for c in _CIFRADOS:
        valor = limpio.pop(c)
        limpio[f"{c}_cifrado"] = cifrado.cifrar_texto(valor, clave) if valor else None
    limpio["persona_id"] = persona_id
    limpio["actualizado"] = al._momento(momento)
    if viajero_id is not None:
        poner = ", ".join(f"{c} = ?" for c in limpio)
        conn.execute(f"UPDATE viajero SET {poner} WHERE id = ?", (*limpio.values(), viajero_id))  # noqa: S608
        return viajero_id
    hay = conn.execute("SELECT COUNT(*), COALESCE(MAX(orden), 0) FROM viajero WHERE reserva_id = ?",
                       (reserva_id,)).fetchone()
    if hay[0] >= r["viajeros"]:
        raise DatoNoValido(f"La reserva {r['numero']} es de {r['viajeros']} viajeros y ya están todos. Si viene"
                           " alguien más, cambia antes la reserva (anexo I A.3.n: número de viajeros).")
    limpio["reserva_id"], limpio["orden"] = reserva_id, hay[1] + 1
    columnas = ", ".join(limpio)
    return conn.execute(f"INSERT INTO viajero ({columnas}) VALUES ({', '.join('?' for _ in limpio)})",  # noqa: S608
                        tuple(limpio.values())).lastrowid


def documento_visto(conn: sqlite3.Connection, viajero_id: int, persona_id: int,
                    momento: datetime | None = None, huella_vista: str | None = None) -> None:
    """Art. 4.3: recepción ha visto el documento y los datos coinciden. Se apunta quién y cuándo."""
    v = _fila_viajero(conn, viajero_id)
    _reserva_abierta(conn, v["reserva_id"])
    if not v["documento_cifrado"] or not v["tipo_documento"]:
        raise DatoNoValido("Escribe antes el tipo y el número del documento que has visto.")
    visto.comprobar(huella_vista, huella(_abre(conn, v)), "el parte de este viajero", "darlo por visto")
    conn.execute("UPDATE viajero SET documento_visto = ?, documento_visto_por = ? WHERE id = ?",
                 (al._momento(momento), persona_id, viajero_id))


def faltan_viajero(v: dict, profesional: bool, llegada: date, menores: bool) -> list[dict]:
    """Lo que falta en el parte de un viajero, con su inciso. `menores`: si en la reserva hay algún menor de edad."""
    faltan = []
    for campo, texto, inciso_a, inciso_b in CAMPOS_VIAJERO:
        inciso = inciso_a if profesional else inciso_b
        if inciso is None or campo in v["no_consta"] or v.get(campo) not in (None, ""):
            continue
        faltan.append({"campo": campo, "texto": texto, "inciso": inciso})
    edad = _edad(v["fecha_nacimiento"], llegada) if v.get("fecha_nacimiento") else None
    if edad is not None and edad < EDAD_FIRMA and not v.get("acompanante_id"):
        faltan.append({"campo": "acompanante_id", "texto": "Adulto que acompaña al menor de 14", "inciso": "art. 4.2"})
    if menores and edad is not None and edad < MAYORIA and not v.get("parentesco"):
        faltan.append({"campo": "parentesco", "texto": "Relación de parentesco con quien lo acompaña",
                       "inciso": "A.3.o" if profesional else "B.3.n"})
    if not v.get("documento_visto"):
        faltan.append({"campo": "documento_visto", "texto": "Documento visto por recepción", "inciso": "art. 4.3"})
    return faltan


def viajeros(conn: sqlite3.Connection, reserva_id: int) -> list[dict]:
    """Los partes de la reserva, con el documento descifrado, lo que falta y si tiene que firmar (art. 4.2)."""
    r = al._fila_reserva(conn, reserva_id)
    profesional = bool(al.es_profesional(conn))
    llegada = date.fromisoformat(r["llegada"])
    lista = [_abre(conn, f) for f in conn.execute("SELECT * FROM viajero WHERE reserva_id = ? ORDER BY orden",
                                                  (reserva_id,))]
    menores = any(v["fecha_nacimiento"] and _edad(v["fecha_nacimiento"], llegada) < MAYORIA for v in lista)
    for v in lista:
        v["huella"] = huella(v)
        v["edad"] = _edad(v["fecha_nacimiento"], llegada) if v["fecha_nacimiento"] else None
        # Art. 4.2: firman los «mayores de catorce años». Sin fecha de nacimiento no se sabe: se pide la firma.
        v["firma"] = v["edad"] is None or v["edad"] >= EDAD_FIRMA
        v["faltan"] = faltan_viajero(v, profesional, llegada, menores)
    edades = {v["id"]: v["edad"] for v in lista}
    for v in lista:  # la fecha del que acompaña se pudo escribir o corregir después de elegirlo
        edad = edades.get(v["acompanante_id"])
        if edad is not None and edad < MAYORIA:
            v["faltan"].append({"campo": "acompanante_id", "inciso": "art. 4.2",
                                "texto": f"Quien lo acompaña tiene {edad} años: elige a un mayor de edad"})
    return lista


# --- Pago (anexo I A.4.d y B.4.c), sin el número de la tarjeta --------------------------------------------


def _luhn(cifras: str) -> bool:
    """Dígito de control de los números de tarjeta (ISO/IEC 7812-1, algoritmo de Luhn)."""
    total = 0
    for i, c in enumerate(reversed(cifras)):
        n = int(c) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def parece_tarjeta(texto: str | None) -> bool:
    """Un número de tarjeta entero: de 13 a 19 cifras seguidas (con espacios, guiones o puntos) que pasan Luhn."""
    for m in _CIFRAS_SEGUIDAS.findall(texto or ""):
        cifras = re.sub(r"\D", "", m)
        if 13 <= len(cifras) <= 19 and _luhn(cifras):
            return True
    return False


def _sin_numero_de_tarjeta(texto: str | None, tipo: str) -> None:
    if not texto:
        return
    largo = tipo == "tarjeta" and any(len(re.sub(r"\D", "", m)) > 4 for m in _CIFRAS_SEGUIDAS.findall(texto))
    if largo or parece_tarjeta(texto):
        raise DatoNoValido("El número de la tarjeta no se guarda (pregunta 20.a de docs/21, para el abogado): escribe"
                           " solo el tipo de tarjeta y, si acaso, las cuatro últimas cifras.")


def guardar_pago(conn: sqlite3.Connection, reserva_id: int, d: dict, persona_id: int,
                 momento: datetime | None = None) -> None:
    _reserva_abierta(conn, reserva_id)
    tipo = d.get("tipo")
    if tipo not in TIPOS_PAGO:
        raise DatoNoValido(f"El tipo de pago es uno de: {', '.join(TIPOS_PAGO.values())} (anexo I A.4.d).")
    medio = al._texto(d.get("medio"), "la identificación del medio de pago", 80)
    titular = al._texto(d.get("titular"), "el titular del medio de pago", 120)
    for texto in (medio, titular):
        _sin_numero_de_tarjeta(texto, tipo)
    caducidad = al._texto(d.get("caducidad"), "la caducidad de la tarjeta", 7)
    if caducidad and tipo != "tarjeta":
        raise DatoNoValido("La caducidad solo va con un pago con tarjeta.")
    if caducidad and not _CADUCIDAD.match(caducidad):
        raise DatoNoValido("La caducidad de la tarjeta va como MM/AAAA.")
    fecha = d.get("fecha") or None
    if fecha is not None:
        al._fecha(fecha, "La fecha del pago")
    secreto = {"medio": medio, "caducidad": caducidad}
    guardado = (cifrado.cifrar_texto(json.dumps(secreto, ensure_ascii=False), cifrado.clave_de(conn))
                if medio or caducidad else None)
    conn.execute("INSERT INTO reserva_pago (reserva_id, tipo, medio_cifrado, titular, fecha, persona_id, actualizado)"
                 " VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (reserva_id) DO UPDATE SET tipo = excluded.tipo,"
                 " medio_cifrado = excluded.medio_cifrado, titular = excluded.titular, fecha = excluded.fecha,"
                 " persona_id = excluded.persona_id, actualizado = excluded.actualizado",
                 (reserva_id, tipo, guardado, titular, fecha, persona_id, al._momento(momento)))


def pago(conn: sqlite3.Connection, reserva_id: int) -> dict | None:
    f = conn.execute("SELECT * FROM reserva_pago WHERE reserva_id = ?", (reserva_id,)).fetchone()
    if not f:
        return None
    p = dict(f)
    guardado = p.pop("medio_cifrado")
    p.update(json.loads(cifrado.descifrar_texto(guardado, cifrado.clave_de(conn))) if guardado
             else {"medio": None, "caducidad": None})
    p["tipo_texto"] = TIPOS_PAGO[p["tipo"]]
    return p


def aviso_efectivo(conn: sqlite3.Connection, reserva_id: int, p: dict | None) -> str | None:
    """Una estancia de 1.000 € o más pagada en efectivo se avisa y no se impide: el parte comunica a Interior cómo se
    pagó de verdad (anexo I A.4.d) y no puede obligar a escribir otra cosa. Ley 7/2012, art. 7.Uno (leído el
    22/12/2026; copia en `servicios/oficios/concesionario/normativa.md`)."""
    if not p or p["tipo"] != "efectivo" or not limite_efectivo.pasa(al._fila_reserva(conn, reserva_id)["precio_cent"]):
        return None
    return ("La estancia es de 1.000 € o más: si alquilas como empresario o profesional no se puede pagar en efectivo,"
            f" ni una parte ({limite_efectivo.NORMA}). La excepción es una persona física que justifique que no"
            " tiene su domicilio fiscal en España, por debajo de 10.000 €. Si de verdad se pagó así, déjalo escrito"
            " como fue y habla con tu asesor.")


def faltan_pago(p: dict | None, profesional: bool) -> list[dict]:
    inciso = "A.4.d" if profesional else "B.4.c"
    if p is None:
        return [{"campo": "pago", "texto": "Datos del pago", "inciso": inciso}]
    campos = [("medio", "Identificación del medio de pago"), ("titular", "Titular del medio de pago"),
              ("fecha", "Fecha del pago")]
    if p["tipo"] == "tarjeta":
        campos.append(("caducidad", "Fecha de caducidad de la tarjeta"))
    return [{"campo": c, "texto": t, "inciso": inciso} for c, t in campos if not p.get(c)]


# --- Los dos plazos de 24 horas (art. 6.3) -----------------------------------------------------------------


def registrar_llegada(conn: sqlite3.Connection, reserva_id: int, persona_id: int,
                      momento: datetime | None = None, cuando: datetime | None = None) -> None:
    """Han llegado: empieza el plazo de 24 horas del art. 6.3 b) («al inicio de los servicios contratados»).

    `momento` es ahora. `cuando`, la hora a la que llegaron si se apunta después: las 24 horas cuentan desde ahí, no
    desde que alguien se acuerda de apuntarlo. Se puede llegar de madrugada, también en una estancia de una noche: vale
    hasta la hora de salida. Una estancia ya terminada se apunta diciendo cuándo llegaron; si no, su llegada no se
    podría comunicar nunca."""
    momento = momento or datetime.now()
    cuando = cuando or momento
    r = _reserva_abierta(conn, reserva_id)
    if cuando > momento:
        raise DatoNoValido("Esa hora todavía no ha llegado: la llegada se apunta cuando están aquí.")
    fin = datetime.fromisoformat(f"{r['salida']}T{r['hora_salida']}")
    if cuando.date() < date.fromisoformat(r["llegada"]) or cuando > fin:
        raise DatoNoValido(f"La reserva {r['numero']} es del {al.fecha_larga(date.fromisoformat(r['llegada']))} al"
                           f" {al.fecha_larga(date.fromisoformat(r['salida']))}: la llegada se apunta en esos días. Si"
                           " ya se han ido, di cuándo llegaron.")
    if conn.execute("SELECT 1 FROM reserva_llegada WHERE reserva_id = ?", (reserva_id,)).fetchone():
        raise DatoNoValido("La llegada de esa reserva ya está apuntada.")
    conn.execute("INSERT INTO reserva_llegada (reserva_id, momento, persona_id, apuntada) VALUES (?, ?, ?, ?)",
                 (reserva_id, al._momento(cuando), persona_id, al._momento(momento)))


_MOMENTOS = {"alta": ("Reserva", "art. 6.3 a)"), "cambio": ("Cambio de la reserva", "art. 6.3 a), propuesta"),
             "anulacion": ("Anulación", "art. 6.3 a)"), "llegada": ("Llegada", "art. 6.3 b)")}


def _parte_cambiado(conn: sqlite3.Connection, reserva_id: int, desde: str) -> str | None:
    """Cuándo cambió por última vez un viajero o el pago, si fue después de `desde`."""
    return conn.execute("SELECT MAX(actualizado) FROM (SELECT actualizado FROM viajero WHERE reserva_id = ?1"
                        " UNION ALL SELECT actualizado FROM reserva_pago WHERE reserva_id = ?1) WHERE actualizado > ?2",
                        (reserva_id, desde)).fetchone()[0]


def plazos(conn: sqlite3.Connection, reserva_id: int, ahora: datetime) -> list[dict]:
    """Cada momento que hay que comunicar, desde cuándo cuenta, cuándo vence (24 horas) y si ya se comunicó.
    La llegada sin apuntar sale como «prevista», contando desde la hora de llegada de la reserva."""
    r = al._fila_reserva(conn, reserva_id)
    hechos = {f["version"]: dict(f) for f in conn.execute("SELECT * FROM parte_comunicado WHERE reserva_id = ?",
                                                          (reserva_id,))}
    lista = []
    for h in conn.execute("SELECT version, tipo, momento, antes, despues FROM reserva_cambio WHERE reserva_id = ?"
                          " ORDER BY version", (reserva_id,)):
        if h["tipo"] == "cambio" and h["version"] not in hechos:
            antes, despues = json.loads(h["antes"]), json.loads(h["despues"])
            if not any(antes.get(c) != despues.get(c) for c in _CAMBIOS_QUE_SE_COMUNICAN):
                continue
        desde = datetime.fromisoformat(h["momento"])
        # Art. 6.3 a): «Al realizar la reserva o la formalización del contrato» (releído en el BOE el 15/12/2026), no
        # cuando se apunta aquí. Una reserva de Booking de hace tres días apuntada hoy ya va con retraso. Del contrato
        # solo se sabe el día: se cuenta desde las 00:00 de ese día, para ir sobre seguro.
        contrato = datetime.combine(date.fromisoformat(r["fecha_contrato"]), datetime.min.time())
        del_contrato = h["tipo"] == "alta" and contrato.date() < desde.date()
        lista.append({"version": h["version"], "tipo": h["tipo"], "desde": contrato if del_contrato else desde,
                      "previsto": False, "desde_contrato": del_contrato})
    if r["estado"] == "confirmada":
        lleg = conn.execute("SELECT momento FROM reserva_llegada WHERE reserva_id = ?", (reserva_id,)).fetchone()
        desde = (datetime.fromisoformat(lleg["momento"]) if lleg
                 else datetime.fromisoformat(f"{r['llegada']}T{r['hora_llegada']}"))
        lista.append({"version": 0, "tipo": "llegada", "desde": desde, "previsto": lleg is None,
                      "desde_contrato": False})
    for p in lista:
        p["texto"], p["articulo"] = _MOMENTOS[p["tipo"]]
        p["vence"] = p["desde"] + PLAZO
        hecho = hechos.get(p["version"])
        p["comunicado"] = hecho["momento"] if hecho else None
        p["justificante"] = hecho["justificante"] if hecho else None
        if hecho:
            p["estado"] = "a tiempo" if datetime.fromisoformat(hecho["momento"]) <= p["vence"] else "fuera de plazo"
        elif p["previsto"] and ahora < p["desde"]:
            p["estado"] = "todavía no"
        else:
            p["estado"] = "pendiente" if ahora <= p["vence"] else "vencido"
        p["aviso"] = {"fuera de plazo": "Comunicado fuera de plazo: infracción leve (art. 8.3 b).",
                      "vencido": "Han pasado las 24 horas: comunícalo ya. No comunicar es infracción grave"
                                 " (art. 8.2 b); hacerlo tarde, leve (art. 8.3 b)."}.get(p["estado"])
        if hecho and p["tipo"] == "llegada" and (cambio := _parte_cambiado(conn, reserva_id, hecho["momento"])):
            nota = (f"El parte ha cambiado después de comunicarlo (el {cambio[8:10]}/{cambio[5:7]}/{cambio[:4]}): mira"
                    " si hay que corregirlo también en SES.Hospedajes.")
            p["aviso"] = f"{p['aviso']} {nota}" if p["aviso"] else nota
        if p["desde_contrato"] and p["estado"] in ("pendiente", "vencido"):
            nota = ("Las 24 horas cuentan desde el día de la reserva, no desde que se apuntó aquí (art. 6.3 a).")
            p["aviso"] = f"{p['aviso']} {nota}" if p["aviso"] else nota
        for c in ("desde", "vence"):
            p[c] = p[c].isoformat(timespec="minutes")
    return lista


def apuntar_comunicado(conn: sqlite3.Connection, reserva_id: int, version: int, persona_id: int,
                       justificante: str | None = None, momento: datetime | None = None) -> None:
    """Apunta que un momento ya se comunicó en SES.Hospedajes (a mano), con el justificante que dé la plataforma.
    La llegada solo se apunta con la llegada registrada y el parte completo."""
    momento = momento or datetime.now()
    al._fila_reserva(conn, reserva_id)
    p = next((x for x in plazos(conn, reserva_id, momento) if x["version"] == version), None)
    if p is None:
        raise NoEncontrado("Ese momento no existe en la reserva.")
    if p["comunicado"]:
        raise DatoNoValido(f"{p['texto']} ya está apuntada como comunicada.")
    if p["tipo"] == "llegada":
        if p["previsto"]:
            raise DatoNoValido("Apunta antes la llegada (art. 6.3 b: el plazo cuenta desde que empieza la estancia).")
        falta = [f for f in faltan(conn, reserva_id) if f["campo"] != CAMPO_FIRMA]  # la firma no frena (A12)
        if falta:
            raise DatoNoValido(f"Al parte le faltan {len(falta)} datos (el primero: {falta[0]['texto']},"
                               f" {falta[0]['inciso']}). Complétalo antes de comunicar la llegada.")
    justificante = al._texto(justificante, "el justificante", 120)
    conn.execute("INSERT INTO parte_comunicado (reserva_id, version, momento, justificante, persona_id)"
                 " VALUES (?, ?, ?, ?, ?)", (reserva_id, version, al._momento(momento), justificante, persona_id))


def pendientes(conn: sqlite3.Connection, ahora: datetime) -> list[dict]:
    """Para «Hoy»: lo que hay que comunicar (pendiente o vencido), lo que vence antes primero."""
    lista = []
    for r in conn.execute("SELECT id, numero, unidad_id FROM reserva"):
        for p in plazos(conn, r["id"], ahora):
            if p["estado"] in ("pendiente", "vencido"):
                lista.append({**p, "reserva_id": r["id"], "numero": r["numero"]})
    return sorted(lista, key=lambda p: p["vence"])


# --- Lo que falta antes de la entrada (AL2) y el resumen para copiar (AL1 ◐) --------------------------------


def faltan(conn: sqlite3.Connection, reserva_id: int) -> list[dict]:
    """Todo lo que le falta al parte de la reserva para comunicar la llegada: viajeros que no están, los datos de
    cada uno y los del pago. Cada línea lleva su inciso. Un parte bloqueado (AL12) ya no pide nada."""
    r = al._fila_reserva(conn, reserva_id)
    if bloqueado(conn, reserva_id):
        return []
    profesional = bool(al.es_profesional(conn))
    lista = viajeros(conn, reserva_id)
    falta = []
    if len(lista) < r["viajeros"]:
        falta.append({"viajero": None, "campo": "viajeros", "inciso": "A.3.n" if profesional else "B.3.m",
                      "texto": f"Faltan {r['viajeros'] - len(lista)} de {r['viajeros']} viajeros"})
    from . import alojamientos_firma  # importa este módulo, así que va aquí dentro
    firma = {e["viajero_id"]: e["estado"] for e in alojamientos_firma.estados(conn, reserva_id)}
    for v in lista:
        quien = " ".join(x for x in (v["nombre"], v["apellido1"]) if x) or f"Viajero {v['orden']}"
        falta += [{**f, "viajero": quien} for f in v["faltan"]]
        # A12 (aprobado por Juan el 19/12): la firma del art. 4.2 cuenta en «Falta», pero no frena apuntar la llegada
        # como comunicada (`apuntar_comunicado`): el plazo de 24 horas del art. 6.3 b) corre igual.
        if firma.get(v["id"]) in ("pendiente", "volver a firmar"):
            texto = "Firma del parte" if firma[v["id"]] == "pendiente" else "Volver a firmar el parte (cambió)"
            falta.append({"campo": CAMPO_FIRMA, "texto": texto, "inciso": "art. 4.2", "viajero": quien})
    falta += [{**f, "viajero": None} for f in faltan_pago(pago(conn, reserva_id), profesional)]
    return falta


def avisos_llegada(conn: sqlite3.Connection, hoy: date, dias: int = 2) -> list[dict]:
    """Reservas que llegan de hoy a `dias` días con el parte incompleto (AL2: aviso antes de la entrada)."""
    hasta = hoy + timedelta(days=dias)
    lista = []
    for r in conn.execute("SELECT id, numero, llegada FROM reserva WHERE estado = 'confirmada' AND llegada >= ?"
                          " AND llegada < ? ORDER BY llegada", (hoy.isoformat(), hasta.isoformat())):
        # La firma se recoge en recepción al llegar: antes de la entrada no se avisa de ella (A12).
        falta = [f for f in faltan(conn, r["id"]) if f["campo"] != CAMPO_FIRMA]
        if falta:
            lista.append({"reserva_id": r["id"], "numero": r["numero"], "llegada": r["llegada"], "faltan": falta})
    return lista


def _valor(v: dict, campo: str) -> str:
    if campo in v.get("no_consta", []):
        return "no consta"
    valor = v.get(campo)
    if valor in (None, ""):
        return "FALTA"
    if campo == "sexo":
        return al.SEXOS[valor]
    if campo == "tipo_documento":
        return al.TIPOS_DOCUMENTO[valor]
    return str(valor)


def parte(conn: sqlite3.Connection, reserva_id: int) -> dict:
    """El parte de la reserva con los incisos 3 y 4 del anexo I (los que comunica el art. 6.3) y un resumen en texto
    para copiar a mano en SES.Hospedajes. No es el fichero oficial: su formato no se ha leído (AL1 ◐)."""
    r = al.reserva(conn, reserva_id)
    profesional = bool(al.es_profesional(conn))
    letra = "A" if profesional else "B"
    lista = viajeros(conn, reserva_id)
    p = pago(conn, reserva_id)
    u = al.unidad(conn, r["unidad_id"])
    cuando = bloqueado(conn, reserva_id)
    if cuando:
        return {"reserva": r["numero"], "profesional": profesional, "viajeros": [], "pago": None, "faltan": [],
                "resumen": f"Parte bloqueado el {cuando[:10]}: pasó su plazo de conservación (RD 933/2021, art. 5.3) y"
                           " sus datos ya no se ven (LO 3/2018, art. 32).", "formato_oficial": False,
                "bloqueado": cuando, "firmas": [], "aviso_efectivo": None, "sobran": 0}
    lineas = ["RESUMEN PARA COPIAR A MANO EN SES.HOSPEDAJES",
              "No es el fichero oficial: el formato del servicio web de Interior no se ha leído. Nada se ha enviado.",
              f"RD 933/2021, anexo I {letra} ({'ejercicio profesional' if profesional else 'no profesional'}).", "",
              f"{letra}.3 Datos de los viajeros ({letra}.3.{'n' if profesional else 'm'}, número de viajeros:"
              f" {r['viajeros']})"]
    if len(lista) > r["viajeros"]:
        lineas.append(f"  OJO: hay {len(lista)} partes de viajeros y la reserva dice {r['viajeros']}. Revisa cuántos"
                      " han venido antes de copiarlo.")
    for v in lista:
        lineas.append(f"  Viajero {v['orden']}")
        for campo, texto, inciso_a, inciso_b in CAMPOS_VIAJERO:
            inciso = inciso_a if profesional else inciso_b
            if inciso:
                lineas.append(f"    {inciso} {texto}: {_valor(v, campo)}")
        if v["parentesco"]:
            acompana = next((x for x in lista if x["id"] == v["acompanante_id"]), None)
            con = f" de {acompana['nombre']} {acompana['apellido1'] or ''}".rstrip() if acompana else ""
            lineas.append(f"    {letra}.3.{'o' if profesional else 'n'} Parentesco: {v['parentesco']}{con}")
    from . import alojamientos_firma  # AL11 (A8): importa este módulo, así que va aquí dentro

    firmas = alojamientos_firma.linea_resumen(conn, reserva_id)
    lineas += ["", f"{letra}.4 Datos de la transacción",
               f"  {letra}.4.a Número de referencia: {r['numero']}",
               f"  {letra}.4.a Fecha: {r['fecha_contrato']}",
               f"  {letra}.4.a Firmas: {firmas}",
               f"  {letra}.4.b Fecha y hora de entrada: {r['llegada']} {r['hora_llegada']}",
               f"  {letra}.4.b Fecha y hora de salida: {r['salida']} {r['hora_salida']}"]
    if profesional:
        internet = {True: "sí", False: "no", None: "FALTA"}[u["internet"]]
        lineas += [f"  A.4.c Dirección completa: {u['direccion'] or 'FALTA'}",
                   f"  A.4.c Número de habitaciones: {u['habitaciones'] or 'FALTA'}",
                   f"  A.4.c Conexión a Internet: {internet}"]
    inciso_pago = "A.4.d" if profesional else "B.4.c"
    if p:
        lineas += [f"  {inciso_pago} Tipo: {p['tipo_texto']}",
                   f"  {inciso_pago} Identificación del medio de pago: {p['medio'] or 'FALTA'}"
                   + (" (el número de la tarjeta no se guarda)" if p["tipo"] == "tarjeta" else ""),
                   f"  {inciso_pago} Titular del medio de pago: {p['titular'] or 'FALTA'}"]
        if p["tipo"] == "tarjeta":
            lineas.append(f"  {inciso_pago} Fecha de caducidad de la tarjeta: {p['caducidad'] or 'FALTA'}")
        lineas.append(f"  {inciso_pago} Fecha del pago: {p['fecha'] or 'FALTA'}")
    else:
        lineas.append(f"  {inciso_pago} Datos del pago: FALTA")
    return {"reserva": r["numero"], "profesional": profesional, "viajeros": lista, "pago": p,
            "faltan": faltan(conn, reserva_id), "resumen": "\n".join(lineas), "formato_oficial": False,
            "bloqueado": None, "firmas": alojamientos_firma.estados(conn, reserva_id),
            "aviso_efectivo": aviso_efectivo(conn, reserva_id, p), "sobran": max(0, len(lista) - r["viajeros"])}


def enviar(conn: sqlite3.Connection, reserva_id: int) -> None:
    """Apagado. El formato del servicio web de SES.Hospedajes no se ha leído y nada sale del programa solo."""
    raise DatoNoValido("El envío a SES.Hospedajes está apagado: el formato del servicio web de Interior no se ha"
                       " leído. Copia el resumen en la plataforma y apunta aquí cuándo lo has comunicado.")
