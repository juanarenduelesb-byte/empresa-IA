"""Taller (T2, TA10): la ficha del vehículo, la búsqueda por matrícula y sus kilómetros.

**Vehículo.** Cada vehículo es de un cliente (su dueño) y lleva matrícula o bastidor (o los dos), marca, modelo y,
si se sabe, versión, combustible, año y color. Matrícula y bastidor se guardan en mayúsculas, sin espacios, guiones
ni puntos, y no se repiten entre vehículos. **Su formato no se comprueba**: no se ha leído la norma de
matriculación ni la del número de bastidor, así que el programa no dice si una matrícula «es válida»; solo que la
misma no esté dos veces. Tampoco se consulta nada por matrícula fuera del programa.

**Dueño.** Puede cambiar sin perder la historia del coche: cada dueño queda apuntado con la fecha desde la que lo
es (no se cambia ni se borra; lo protege la base, migración 0032) y las órdenes del dueño anterior siguen en la
ficha del coche.

**Kilómetros.** Cada lectura es una fila que no se cambia ni se borra; una mal apuntada se corrige con otra. Si
una lectura es menor que la anterior, el programa pide una nota que lo explique (cuadro cambiado, error al
apuntar la anterior…) en vez de rechazarla.

**ITV y revisión.** Las fechas de la próxima ITV y la próxima revisión se apuntan **a mano**: el programa no las
calcula porque no se ha leído la norma de la ITV. Solo avisa en la ficha si ya han pasado o si caen en los
próximos 30 días (un plazo de aviso de la pantalla, no de ninguna norma).

**Baja.** Los vehículos no se borran: se dan de baja (vendido, desguace o ya no viene) y su historia se queda. No
se puede dar de baja uno con una orden abierta.
"""

from __future__ import annotations

import re
import sqlite3
from datetime import date, datetime

from . import visto
from .errores import DatoNoValido, NoEncontrado

COMBUSTIBLES = {"gasolina": "Gasolina", "diesel": "Diésel", "hibrido": "Híbrido", "electrico": "Eléctrico",
                "glp": "GLP", "otro": "Otro"}
BAJAS = {"vendido": "Vendido", "desguace": "Desguace", "no_viene": "Ya no viene"}
ESTADOS_ORDEN = {"recepcion": "En recepción", "esperando_aceptacion": "Esperando aceptación",
                 "en_taller": "En el taller", "esperando_piezas": "Esperando piezas", "listo": "Listo",
                 "entregado": "Entregado", "anulada": "Anulada"}
ORDEN_CERRADA = ("entregado", "anulada")
ORIGEN_KM = {"a_mano": "Apuntado en la ficha", "importado": "Importado", "orden": "Recepción de la orden"}
AVISO_DIAS = 30  # cuánto antes avisa la ficha de la ITV o la revisión (de la pantalla, no de ninguna norma)
CAMPOS_TEXTO = {"marca": ("la marca", 40), "modelo": ("el modelo", 60), "version": ("la versión", 60),
                "color": ("el color", 40), "notas": ("las notas", 1000)}


def _texto(valor, nombre: str, maximo: int, obligatorio: bool = False) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    valor = " ".join((valor or "").split()) if nombre != "las notas" else (valor or "").strip()
    if not valor:
        if obligatorio:
            raise DatoNoValido(f"Escribe {nombre}.")
        return None
    if len(valor) > maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} tiene como mucho {maximo} caracteres.")
    return valor


def _fecha(valor: str | None, nombre: str) -> date | None:
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
    except (TypeError, ValueError):
        raise DatoNoValido(f"La fecha {nombre} no es válida.") from None


def limpiar(valor, nombre: str = "La matrícula", maximo: int = 12) -> str | None:
    """«1234-abc», «1234 ABC» o «1234.abc» → «1234ABC». Solo letras sin tilde y cifras; el formato no se comprueba
    (no se ha leído la norma de matriculación)."""
    if valor is None or not str(valor).strip():
        return None
    t = re.sub(r"[\s.\-_/]", "", str(valor)).upper()
    if not re.fullmatch(r"[A-Z0-9]+", t):
        raise DatoNoValido(f"{nombre} solo lleva letras (sin tildes ni Ñ) y cifras.")
    if len(t) > maximo:
        raise DatoNoValido(f"{nombre} tiene como mucho {maximo} letras y cifras. Revisa que esté bien escrita.")
    return t


def limpiar_bastidor(valor) -> str | None:
    return limpiar(valor, "El bastidor", 20)


def _km(valor) -> int:
    if isinstance(valor, bool):
        raise DatoNoValido("Kilómetros: escribe un número.")
    try:
        n = int(str(valor).replace(".", "").replace(" ", "")) if isinstance(valor, str) else int(valor)
    except (TypeError, ValueError):
        raise DatoNoValido("Kilómetros: escribe un número entero (por ejemplo, 125.400).") from None
    if not 0 <= n <= 3_000_000:
        raise DatoNoValido("Kilómetros: entre 0 y 3.000.000. Revisa que esté bien escrito.")
    return n


def _cliente(conn: sqlite3.Connection, cliente_id: int) -> None:
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")


def _fila(conn: sqlite3.Connection, vehiculo_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM vehiculo WHERE id = ?", (vehiculo_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el vehículo {vehiculo_id}.")
    return f


def _quien(conn: sqlite3.Connection, cliente_id: int) -> str:
    f = conn.execute("SELECT TRIM(nombre || ' ' || IFNULL(apellidos, '')) AS n FROM cliente WHERE id = ?",
                     (cliente_id,)).fetchone()
    return f["n"] if f else "otro cliente"


def describe(v) -> str:
    """«0000AAA · Marca Modelo» (o el bastidor si no tiene matrícula)."""
    return f"{v['matricula'] or 'Bastidor ' + v['bastidor']} · {v['marca']} {v['modelo']}"


def _limpiar(conn: sqlite3.Connection, datos: dict, hoy: date, vehiculo_id: int | None = None) -> dict:
    """Valida los datos del vehículo que vienen en `datos` (solo esas claves)."""
    salida: dict = {}
    for clave, (nombre, maximo) in CAMPOS_TEXTO.items():
        if clave in datos:
            salida[clave] = _texto(datos[clave], nombre, maximo, obligatorio=clave in ("marca", "modelo"))
    for clave, limpia in (("matricula", limpiar), ("bastidor", limpiar_bastidor)):
        if clave not in datos:
            continue
        salida[clave] = limpia(datos[clave])
        if salida[clave]:
            otro = conn.execute(f"SELECT * FROM vehiculo WHERE {clave} = ?", (salida[clave],)).fetchone()  # noqa: S608
            if otro and otro["id"] != vehiculo_id:
                que = "Esa matrícula" if clave == "matricula" else "Ese bastidor"
                raise DatoNoValido(f"{que} ya es de otro vehículo: {describe(otro)}, de "
                                   f"{_quien(conn, otro['cliente_id'])}. Búscalo antes de darlo de alta otra vez.")
    if "combustible" in datos:
        if datos["combustible"] not in (None, "", *COMBUSTIBLES):
            raise DatoNoValido("Elige el combustible: " + ", ".join(v.lower() for v in COMBUSTIBLES.values()) + ".")
        salida["combustible"] = datos["combustible"] or None
    if "anio" in datos:
        a = datos["anio"]
        if a in (None, ""):
            salida["anio"] = None
        else:
            try:
                a = int(a)
            except (TypeError, ValueError):
                raise DatoNoValido("El año es un número de cuatro cifras.") from None
            if not 1900 <= a <= hoy.year + 1:
                raise DatoNoValido(f"El año va de 1900 a {hoy.year + 1}.")
            salida["anio"] = a
    if "industrial" in datos:  # T10: RD 1457/1986, art. 16.2 (garantía de quince días o 2.000 km en industriales)
        if datos["industrial"] not in (None, True, False, 0, 1):
            raise DatoNoValido("Di si es un vehículo industrial (sí o no).")
        salida["industrial"] = int(bool(datos["industrial"]))
    for clave, nombre in (("proxima_itv", "de la próxima ITV"), ("proxima_revision", "de la próxima revisión")):
        if clave in datos:
            d = _fecha(datos[clave], nombre)
            salida[clave] = d.isoformat() if d else None
    return salida


def crear(conn: sqlite3.Connection, cliente_id: int, datos: dict, persona_id: int,
          momento: datetime | None = None, origen_km: str = "a_mano") -> int:
    """Da de alta un vehículo del cliente y apunta al cliente como su primer dueño. Si `datos` trae `km`, apunta
    también esa primera lectura."""
    momento = momento or datetime.now()
    _cliente(conn, cliente_id)
    valores = _limpiar(conn, {k: v for k, v in datos.items() if k not in ("km", "baja", "cliente_id")}, momento.date())
    if not valores.get("matricula") and not valores.get("bastidor"):
        raise DatoNoValido("Escribe la matrícula o el bastidor (uno de los dos, como mínimo).")
    for clave, nombre in (("marca", "la marca"), ("modelo", "el modelo")):
        if not valores.get(clave):
            raise DatoNoValido(f"Escribe {nombre}.")
    columnas = ["cliente_id", "creado", *valores]
    cuando = momento.isoformat(timespec="seconds")
    vid = conn.execute(
        f"INSERT INTO vehiculo ({', '.join(columnas)}) VALUES ({', '.join('?' * len(columnas))})",
        (cliente_id, cuando, *valores.values())).lastrowid
    conn.execute("INSERT INTO vehiculo_dueno (vehiculo_id, cliente_id, desde, persona_id, momento)"
                 " VALUES (?, ?, ?, ?, ?)", (vid, cliente_id, momento.date().isoformat(), persona_id, cuando))
    if datos.get("km") not in (None, ""):
        apuntar_km(conn, vid, persona_id, datos["km"], origen=origen_km, momento=momento)
    return vid


def huella(v: sqlite3.Row) -> str:
    return visto.huella([v[c] for c in ("matricula", "bastidor", "marca", "modelo", "version", "combustible", "anio",
                                        "color", "proxima_itv", "proxima_revision", "notas", "industrial", "baja")])


def cambiar(conn: sqlite3.Connection, vehiculo_id: int, datos: dict, hoy: date | None = None) -> None:
    """Cambia los datos del vehículo. `baja` (motivo o vacío) lo da de baja o lo vuelve a dar de alta."""
    hoy = hoy or date.today()
    actual = _fila(conn, vehiculo_id)
    visto.comprobar(datos.pop("huella_vista", None), huella(actual), "los datos de este vehículo")
    if "cliente_id" in datos:
        raise DatoNoValido("El dueño se cambia con «Cambiar de dueño»: así queda la historia del coche.")
    if "km" in datos:
        raise DatoNoValido("Los kilómetros se apuntan con «Apuntar kilómetros»: así queda cada lectura.")
    cambios = _limpiar(conn, datos, hoy, vehiculo_id)
    for clave, nombre in (("marca", "la marca"), ("modelo", "el modelo")):
        if clave in datos and not cambios.get(clave):
            raise DatoNoValido(f"Escribe {nombre}.")
    matricula = cambios.get("matricula", actual["matricula"])
    bastidor = cambios.get("bastidor", actual["bastidor"])
    if not matricula and not bastidor:
        raise DatoNoValido("El vehículo tiene que quedarse con matrícula o bastidor (uno de los dos, como mínimo).")
    if "baja" in datos:
        if datos["baja"] not in (None, "", *BAJAS):
            raise DatoNoValido("El motivo de la baja no es válido.")
        nueva = datos["baja"] or None
        if nueva and not actual["baja"]:
            abierta = conn.execute("SELECT numero FROM orden WHERE vehiculo_id = ? AND estado NOT IN (?, ?)"
                                   " ORDER BY id LIMIT 1", (vehiculo_id, *ORDEN_CERRADA)).fetchone()
            if abierta:
                raise DatoNoValido(f"Tiene abierta la orden {abierta['numero']}: entrégala o anúlala antes de darlo"
                                   " de baja.")
        if nueva != actual["baja"]:
            cambios["baja"] = nueva
            cambios["baja_fecha"] = hoy.isoformat() if nueva else None
    if cambios:
        conn.execute("UPDATE vehiculo SET " + ", ".join(f"{k} = ?" for k in cambios) + " WHERE id = ?",
                     (*cambios.values(), vehiculo_id))


def cambiar_dueno(conn: sqlite3.Connection, vehiculo_id: int, cliente_id: int, persona_id: int,
                  desde: str | None = None, momento: datetime | None = None) -> int:
    """Pasa el vehículo a otro cliente desde una fecha. El dueño anterior y sus órdenes se quedan en la historia."""
    momento = momento or datetime.now()
    v = _fila(conn, vehiculo_id)
    _cliente(conn, cliente_id)
    if cliente_id == v["cliente_id"]:
        raise DatoNoValido("Ese cliente ya es el dueño.")
    dia = _fecha(desde, "del cambio de dueño") or momento.date()
    if dia > momento.date():
        raise DatoNoValido("El cambio de dueño no puede ser de un día que todavía no ha llegado.")
    ultimo = conn.execute("SELECT desde FROM vehiculo_dueno WHERE vehiculo_id = ? ORDER BY id DESC LIMIT 1",
                          (vehiculo_id,)).fetchone()
    if ultimo and dia.isoformat() < ultimo["desde"]:
        raise DatoNoValido(f"El dueño actual lo es desde el {date.fromisoformat(ultimo['desde']).strftime('%d/%m/%Y')}:"
                           " el nuevo no puede serlo desde antes.")
    did = conn.execute("INSERT INTO vehiculo_dueno (vehiculo_id, cliente_id, desde, persona_id, momento)"
                       " VALUES (?, ?, ?, ?, ?)", (vehiculo_id, cliente_id, dia.isoformat(), persona_id,
                                                   momento.isoformat(timespec="seconds"))).lastrowid
    conn.execute("UPDATE vehiculo SET cliente_id = ? WHERE id = ?", (cliente_id, vehiculo_id))
    return did


# --- Kilómetros ----------------------------------------------------------------------------------------------------

def kms(conn: sqlite3.Connection, vehiculo_id: int) -> list[dict]:
    """Lecturas vigentes (sin las corregidas), de la más antigua a la más reciente."""
    return [dict(f) for f in conn.execute(
        "SELECT k.id, k.km, k.fecha, k.origen, k.orden_id, k.nota, k.corrige_id, k.momento, p.nombre AS persona,"
        " o.numero AS orden FROM vehiculo_km k JOIN persona p ON p.id = k.persona_id"
        " LEFT JOIN orden o ON o.id = k.orden_id"
        " WHERE k.vehiculo_id = ? AND NOT EXISTS (SELECT 1 FROM vehiculo_km c WHERE c.corrige_id = k.id)"
        " ORDER BY k.fecha, k.id", (vehiculo_id,))]


def apuntar_km(conn: sqlite3.Connection, vehiculo_id: int, persona_id: int, km, fecha: str | None = None,
               nota: str | None = None, corrige_id: int | None = None, origen: str = "a_mano",
               orden_id: int | None = None, momento: datetime | None = None) -> int:
    momento = momento or datetime.now()
    _fila(conn, vehiculo_id)
    if origen not in ORIGEN_KM:
        raise DatoNoValido("Origen de los kilómetros no válido.")
    n = _km(km)
    dia = _fecha(fecha, "de los kilómetros")
    if dia is None and corrige_id is not None:  # la corrección es del mismo día que la lectura que corrige
        f = conn.execute("SELECT fecha FROM vehiculo_km WHERE id = ?", (corrige_id,)).fetchone()
        dia = date.fromisoformat(f["fecha"]) if f else None
    dia = dia or momento.date()
    if dia > momento.date():
        raise DatoNoValido("Una lectura no puede ser de un día que todavía no ha llegado.")
    nota = _texto(nota, "la nota", 300)
    if corrige_id is not None:
        viejo = conn.execute("SELECT vehiculo_id FROM vehiculo_km WHERE id = ?", (corrige_id,)).fetchone()
        if not viejo or viejo["vehiculo_id"] != vehiculo_id:
            raise NoEncontrado("La lectura que quieres corregir no es de este vehículo.")
        if conn.execute("SELECT 1 FROM vehiculo_km WHERE corrige_id = ?", (corrige_id,)).fetchone():
            raise DatoNoValido("Esa lectura ya está corregida: corrige la corrección.")
    else:
        antes = [k for k in kms(conn, vehiculo_id) if k["fecha"] <= dia.isoformat()]
        if antes and n < antes[-1]["km"] and not nota:
            raise DatoNoValido(f"Son menos kilómetros que la lectura anterior ({antes[-1]['km']:,} km el "
                               f"{date.fromisoformat(antes[-1]['fecha']).strftime('%d/%m/%Y')}). Si es así (cuadro "
                               "cambiado, lectura anterior mal apuntada…), escríbelo en la nota; si la anterior está "
                               "mal, corrígela.".replace(",", "."))
    return conn.execute(
        "INSERT INTO vehiculo_km (vehiculo_id, km, fecha, origen, orden_id, persona_id, nota, corrige_id, momento)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (vehiculo_id, n, dia.isoformat(), origen, orden_id, persona_id, nota, corrige_id,
         momento.isoformat(timespec="seconds"))).lastrowid


# --- Consultas -----------------------------------------------------------------------------------------------------

def _aviso_fecha(valor: str | None, hoy: date) -> str | None:
    if not valor:
        return None
    dias = (date.fromisoformat(valor) - hoy).days
    return "pasada" if dias < 0 else "pronto" if dias <= AVISO_DIAS else "al_dia"


def _presenta(conn: sqlite3.Connection, v: dict, hoy: date) -> dict:
    v["combustible_texto"] = COMBUSTIBLES.get(v["combustible"]) if v["combustible"] else None
    v["baja_texto"] = BAJAS.get(v["baja"]) if v["baja"] else None
    v["itv_aviso"] = _aviso_fecha(v["proxima_itv"], hoy)
    v["revision_aviso"] = _aviso_fecha(v["proxima_revision"], hoy)
    ultima = conn.execute(
        "SELECT km, fecha FROM vehiculo_km k WHERE vehiculo_id = ? AND NOT EXISTS"
        " (SELECT 1 FROM vehiculo_km c WHERE c.corrige_id = k.id) ORDER BY fecha DESC, id DESC LIMIT 1",
        (v["id"],)).fetchone()
    v["km"] = dict(ultima) if ultima else None
    v["descripcion"] = describe(v)
    return v


def de_cliente(conn: sqlite3.Connection, cliente_id: int, hoy: date) -> list[dict]:
    """Vehículos del cliente (los de alta primero) con su último kilometraje y los avisos de ITV y revisión."""
    _cliente(conn, cliente_id)
    salida = []
    for f in conn.execute("SELECT * FROM vehiculo WHERE cliente_id = ? ORDER BY baja IS NOT NULL, id",
                          (cliente_id,)):
        v = _presenta(conn, dict(f), hoy)
        v["ordenes"] = conn.execute("SELECT COUNT(*) FROM orden WHERE vehiculo_id = ?", (v["id"],)).fetchone()[0]
        salida.append(v)
    return salida


def ficha(conn: sqlite3.Connection, vehiculo_id: int, hoy: date) -> dict:
    """Todo el vehículo: datos, dueño actual, historia de dueños, kilómetros y todas sus órdenes."""
    f = _fila(conn, vehiculo_id)
    v = {**_presenta(conn, dict(f), hoy), "huella": huella(f)}
    dueno = conn.execute("SELECT id, TRIM(nombre || ' ' || IFNULL(apellidos, '')) AS nombre, telefono FROM cliente"
                         " WHERE id = ?", (v["cliente_id"],)).fetchone()
    v["dueno"] = dict(dueno)
    duenos = [dict(f) for f in conn.execute(
        "SELECT d.cliente_id, d.desde, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS nombre,"
        " p.nombre AS apuntado_por FROM vehiculo_dueno d JOIN cliente c ON c.id = d.cliente_id"
        " LEFT JOIN persona p ON p.id = d.persona_id WHERE d.vehiculo_id = ? ORDER BY d.id", (vehiculo_id,))]
    for i, d in enumerate(duenos):
        d["hasta"] = duenos[i + 1]["desde"] if i + 1 < len(duenos) else None
    ordenes = [dict(f) for f in conn.execute(
        "SELECT o.id, o.numero, o.estado, o.entrada, o.km_entrada, o.motivo, o.cliente_id,"
        " TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente,"
        " EXISTS (SELECT 1 FROM recepcion r WHERE r.orden_id = o.id) AS con_recepcion,"
        " (SELECT r.firmado_en FROM recepcion r WHERE r.orden_id = o.id) AS recepcion_firmada FROM orden o"
        " JOIN cliente c ON c.id = o.cliente_id WHERE o.vehiculo_id = ? ORDER BY o.entrada DESC, o.id DESC",
        (vehiculo_id,))]
    for o in ordenes:
        o["estado_texto"] = ESTADOS_ORDEN[o["estado"]]
        o["de_otro_dueno"] = o["cliente_id"] != v["cliente_id"]
    return {"vehiculo": v, "duenos": duenos, "kms": kms(conn, vehiculo_id), "ordenes": ordenes}


def buscar(conn: sqlite3.Connection, texto: str, limite: int = 10) -> list[dict]:
    """Vehículos cuya matrícula o bastidor contiene lo escrito («1234 abc», «1234-ABC» y «1234abc» valen igual).
    Hacen falta al menos dos letras o cifras. Los de alta, primero; los que empiezan así, antes que los que lo
    llevan en medio."""
    t = re.sub(r"[^A-Z0-9]", "", str(texto or "").upper())
    if len(t) < 2:
        return []
    limite = max(1, min(limite, 50))
    filas = conn.execute(
        "SELECT v.id, v.matricula, v.bastidor, v.marca, v.modelo, v.baja, v.cliente_id,"
        " TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS dueno, c.telefono FROM vehiculo v"
        " JOIN cliente c ON c.id = v.cliente_id"
        " WHERE instr(IFNULL(v.matricula, ''), :t) > 0 OR instr(IFNULL(v.bastidor, ''), :t) > 0"
        " ORDER BY v.baja IS NOT NULL, instr(IFNULL(v.matricula, ''), :t) != 1, v.matricula, v.id LIMIT :n",
        {"t": t, "n": limite})
    salida = []
    for f in filas:
        v = dict(f)
        v["descripcion"] = describe(v)
        v["baja_texto"] = BAJAS.get(v["baja"]) if v["baja"] else None
        salida.append(v)
    return salida
