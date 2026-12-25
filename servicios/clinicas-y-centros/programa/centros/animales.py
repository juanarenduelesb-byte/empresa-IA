"""Veterinaria (V1): los animales de cada cliente (VE1) y su cartilla de vacunas y desparasitaciones (VE2).

**Animales.** El cliente es el dueño; cada animal tiene especie, raza, sexo (y si está esterilizado), fecha de
nacimiento (exacta o aproximada), chip, color, alergias y notas. No se borran: se dan de baja (fallecido, ha
cambiado de dueño o ya no viene) y su historia se queda. El chip es el número de 15 cifras de la norma ISO
11784/11785 (https://www.iso.org/standard/25881.html), el que se lee con el lector; no se repite entre animales. Si
uno cambia de dueño, se da de baja con ese motivo y se da de alta con el nuevo, con su mismo chip (24/12).

**Peso.** Como las mediciones de nutrición: cada pesada es una fila que no se cambia ni se borra; una mal
apuntada se corrige con otra y la gráfica usa la corrección.

**Cartilla.** Cada clínica tiene sus pautas: qué vacuna o desparasitación es, a qué especies se pone y cada
cuántos días toca la siguiente. Al apuntar una dosis, la próxima fecha sale de esa pauta (el veterinario la puede
cambiar, o dejarla sin próxima si era la última). Los intervalos del perfil son **ejemplos** para la demo y lo
dicen en pantalla: cada clínica pone los suyos según la ficha técnica de cada producto, su criterio y la norma de
su comunidad autónoma (la vacuna de la rabia del perro es obligatoria en casi toda España y su periodicidad la fija
cada comunidad). Orientación general: guías de vacunación de la WSAVA (https://wsava.org/global-guidelines/
vaccination-guidelines/) y de desparasitación de ESCCAP (https://www.esccap.org/guidelines/).

**Aviso al dueño.** Lo que toca este mes (y lo vencido de los últimos 180 días) sale en «Hoy» con un enlace de
WhatsApp que abre el mensaje ya escrito: lo manda la persona, nada se envía solo. Al pulsarlo queda apuntado
quién avisó y cuándo, para no avisar dos veces.
"""

from __future__ import annotations

import calendar
import json
import re
import sqlite3
from datetime import date, datetime, timedelta

from . import visto
from .errores import DatoNoValido, NoEncontrado

ESPECIES = {"perro": "Perro", "gato": "Gato", "conejo": "Conejo", "huron": "Hurón", "ave": "Ave",
            "roedor": "Roedor", "reptil": "Reptil", "otra": "Otra"}
TIPOS_DOSIS = {"vacuna": "Vacuna", "desparasitacion_interna": "Desparasitación interna",
               "desparasitacion_externa": "Desparasitación externa"}
BAJAS = {"fallecido": "Fallecido", "otro_dueno": "Ha cambiado de dueño", "no_viene": "Ya no viene"}
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre")
VENCIDAS_HASTA_DIAS = 180  # lo vencido hace más tiempo ya no sale en «Hoy» (sigue en la cartilla)
CAMPOS_TEXTO = {"nombre": ("el nombre", 60), "raza": ("la raza", 60), "color": ("el color o la capa", 60),
                "alergias": ("las alergias", 300), "notas": ("las notas", 1000)}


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


def _peso(valor) -> float:
    try:
        n = round(float(str(valor).replace(",", ".")), 2)
    except (TypeError, ValueError):
        raise DatoNoValido("Peso: escribe un número en kilos (por ejemplo, 4,35).") from None
    if not 0.01 <= n <= 150:
        raise DatoNoValido("Peso: entre 0,01 y 150 kg. Revisa que esté en kilos y bien escrito.")
    return n


def limpiar_chip(valor: str | None) -> str | None:
    """Número de chip: 15 cifras (ISO 11784/11785). Admite espacios o guiones al escribirlo."""
    if valor is None or not str(valor).strip():
        return None
    chip = re.sub(r"[\s.-]", "", str(valor))
    if not re.fullmatch(r"\d{15}", chip):
        raise DatoNoValido("El chip tiene 15 cifras (las que da el lector). Revisa que esté completo.")
    return chip


def fecha_larga(d: date | str) -> str:
    d = date.fromisoformat(d) if isinstance(d, str) else d
    return f"{d.day} de {MESES[d.month - 1]}"


def edad(nacimiento: str | None, hoy: date, aprox: bool = False) -> str | None:
    """Edad en palabras: semanas el primer par de meses, meses el primer año y años después."""
    if not nacimiento:
        return None
    n = date.fromisoformat(nacimiento)
    if n > hoy:
        return None
    meses = (hoy.year - n.year) * 12 + hoy.month - n.month - (hoy.day < n.day)
    if meses < 2:
        semanas = (hoy - n).days // 7
        texto = "menos de una semana" if semanas < 1 else "1 semana" if semanas == 1 else f"{semanas} semanas"
    elif meses < 12:
        texto = f"{meses} meses"
    else:
        anos = meses // 12
        texto = "1 año" if anos == 1 else f"{anos} años"
    return f"unos {texto}" if aprox and not texto.startswith("menos") else texto


def sexo_texto(a: dict) -> str | None:
    if not a.get("sexo"):
        return None
    if a["sexo"] == "macho":
        return "Macho castrado" if a["esterilizado"] else "Macho"
    return "Hembra esterilizada" if a["esterilizado"] else "Hembra"


def _cliente(conn: sqlite3.Connection, cliente_id: int) -> None:
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")


def _fila(conn: sqlite3.Connection, animal_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM animal WHERE id = ?", (animal_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el animal {animal_id}.")
    return f


def _limpiar(conn: sqlite3.Connection, datos: dict, hoy: date, animal_id: int | None = None) -> dict:
    """Valida los datos del animal que vienen en `datos` (solo esas claves)."""
    salida: dict = {}
    for clave, (nombre, maximo) in CAMPOS_TEXTO.items():
        if clave in datos:
            salida[clave] = _texto(datos[clave], nombre, maximo, obligatorio=clave == "nombre")
    if "especie" in datos:
        if datos["especie"] not in ESPECIES:
            raise DatoNoValido("Elige la especie: " + ", ".join(v.lower() for v in ESPECIES.values()) + ".")
        salida["especie"] = datos["especie"]
    if "sexo" in datos:
        if datos["sexo"] not in (None, "", "macho", "hembra"):
            raise DatoNoValido("El sexo es macho o hembra (o vacío si no se sabe).")
        salida["sexo"] = datos["sexo"] or None
    for clave in ("esterilizado", "nacimiento_aprox"):
        if clave in datos:
            salida[clave] = int(bool(datos[clave]))
    if "fecha_nacimiento" in datos:
        n = _fecha(datos["fecha_nacimiento"], "de nacimiento")
        if n and n > hoy:
            raise DatoNoValido("La fecha de nacimiento no puede ser posterior a hoy.")
        if n and n.year < hoy.year - 60:
            raise DatoNoValido("Revisa el año de nacimiento.")
        salida["fecha_nacimiento"] = n.isoformat() if n else None
    if "chip" in datos:
        salida["chip"] = limpiar_chip(datos["chip"])
    return salida


def _chip_libre(conn: sqlite3.Connection, chip: str | None, animal_id: int | None = None) -> None:
    """El chip no es de otro animal de la clínica. El de una baja por cambio de dueño no cuenta: es el mismo animal,
    que ahora viene con otra persona."""
    otro = conn.execute("SELECT a.nombre, c.nombre AS dueno FROM animal a JOIN cliente c ON c.id = a.cliente_id"
                        " WHERE a.chip = ? AND a.id IS NOT ? AND IFNULL(a.baja, '') <> 'otro_dueno'",
                        (chip, animal_id)).fetchone() if chip else None
    if otro:
        raise DatoNoValido(f"Ese chip ya es de {otro['nombre']} (de {otro['dueno']}). Revisa el número; si es el mismo"
                           f" animal y ha cambiado de dueño, dalo antes de baja en la ficha de {otro['dueno']}.")


def crear(conn: sqlite3.Connection, cliente_id: int, datos: dict, persona_id: int | None = None,
          momento: datetime | None = None) -> int:
    """Da de alta un animal del cliente. Si `datos` trae `peso_kg`, apunta también esa primera pesada."""
    momento = momento or datetime.now()
    _cliente(conn, cliente_id)
    valores = _limpiar(conn, {"sexo": None, **datos}, momento.date())
    if "nombre" not in valores:
        raise DatoNoValido("Escribe el nombre.")
    if "especie" not in valores:
        raise DatoNoValido("Elige la especie.")
    _chip_libre(conn, valores.get("chip"))
    peso = datos.get("peso_kg")
    if peso not in (None, "") and persona_id is None:
        raise DatoNoValido("Para apuntar el peso hace falta saber quién lo pesa.")
    columnas = ["cliente_id", "creado", *valores]
    animal_id = conn.execute(
        f"INSERT INTO animal ({', '.join(columnas)}) VALUES ({', '.join('?' * len(columnas))})",
        (cliente_id, momento.isoformat(timespec="seconds"), *valores.values())).lastrowid
    if peso not in (None, ""):
        pesar(conn, animal_id, persona_id, peso, momento=momento)
    return animal_id


def huella(a: sqlite3.Row) -> str:
    return visto.huella([a[c] for c in ("nombre", "especie", "raza", "sexo", "esterilizado", "fecha_nacimiento",
                                        "nacimiento_aprox", "chip", "color", "alergias", "notas", "baja")])


def cambiar(conn: sqlite3.Connection, animal_id: int, datos: dict, hoy: date | None = None) -> None:
    """Cambia los datos del animal. `baja` (motivo o vacío) lo da de baja o lo vuelve a dar de alta."""
    hoy = hoy or date.today()
    antes = _fila(conn, animal_id)
    visto.comprobar(datos.pop("huella_vista", None), huella(antes), "la ficha de este animal")
    if "cliente_id" in datos:
        raise DatoNoValido("Un animal no cambia de dueño en su ficha: dalo de baja y dalo de alta con el nuevo.")
    cambios = _limpiar(conn, datos, hoy, animal_id)
    if "nombre" in datos and not cambios.get("nombre"):
        raise DatoNoValido("Escribe el nombre.")
    if "baja" in datos:
        if datos["baja"] not in (None, "", *BAJAS):
            raise DatoNoValido("El motivo de la baja no es válido.")
        if (datos["baja"] or None) != antes["baja"]:  # la ficha la manda siempre: guardar otra cosa no la mueve a hoy
            cambios["baja"] = datos["baja"] or None
            cambios["baja_fecha"] = hoy.isoformat() if cambios["baja"] else None
    if cambios.get("baja", antes["baja"]) != "otro_dueno" and {"chip", "baja"} & set(cambios):
        _chip_libre(conn, cambios.get("chip", antes["chip"]), animal_id)
    if cambios:
        conn.execute("UPDATE animal SET " + ", ".join(f"{k} = ?" for k in cambios) + " WHERE id = ?",
                     (*cambios.values(), animal_id))


def para_cita(conn: sqlite3.Connection, cliente_id: int, animal_id: int | None) -> int:
    """El animal de una cita (o de un apunte de la lista de espera, o de una cita importada): del cliente y de
    alta. Sin decirlo, vale el único animal de alta del cliente; con varios (o ninguno), hay que elegir.
    Repaso del 07/12: la lista de espera y la importación daban citas sin animal en veterinaria."""
    if animal_id is None:
        vivos = [f["id"] for f in conn.execute(
            "SELECT id FROM animal WHERE cliente_id = ? AND baja IS NULL ORDER BY id", (cliente_id,))]
        if len(vivos) == 1:
            return vivos[0]
        if not vivos:
            raise DatoNoValido("Ese cliente no tiene ningún animal de alta: dalo de alta en su ficha para darle cita.")
        raise DatoNoValido(f"Ese cliente tiene {len(vivos)} animales de alta: elige el animal de la cita.")
    a = conn.execute("SELECT cliente_id, nombre, baja FROM animal WHERE id = ?", (animal_id,)).fetchone()
    if not a or a["cliente_id"] != cliente_id:
        raise DatoNoValido("Ese animal no es de este cliente.")
    if a["baja"]:
        raise DatoNoValido(f"{a['nombre']} está de baja: vuelve a darlo de alta en su ficha para darle cita.")
    return animal_id


def _presenta(a: dict, hoy: date) -> dict:
    a["esterilizado"] = bool(a["esterilizado"])
    a["nacimiento_aprox"] = bool(a["nacimiento_aprox"])
    a["especie_texto"] = ESPECIES[a["especie"]]
    a["sexo_texto"] = sexo_texto(a)
    a["edad"] = edad(a["fecha_nacimiento"], hoy, a["nacimiento_aprox"])
    a["baja_texto"] = BAJAS.get(a["baja"]) if a["baja"] else None
    if a["baja"] == "fallecido" and a["sexo"] == "hembra":
        a["baja_texto"] = "Fallecida"  # «Pipa · Fallecido» chirría (D6)
    return a


def de_cliente(conn: sqlite3.Connection, cliente_id: int, hoy: date) -> list[dict]:
    """Animales del cliente (los de alta primero) con su último peso y lo que les toca de la cartilla."""
    _cliente(conn, cliente_id)
    salida = []
    for f in conn.execute("SELECT * FROM animal WHERE cliente_id = ? ORDER BY baja IS NOT NULL, nombre, id",
                          (cliente_id,)):
        a = _presenta(dict(f), hoy)
        serie = pesos(conn, a["id"])
        a["peso"] = serie[-1] if serie else None
        a["proximas"] = [p for p in proximas(conn, a["id"], hoy) if p["estado"] != "sin_proxima"]
        salida.append(a)
    return salida


def ficha(conn: sqlite3.Connection, animal_id: int, hoy: date) -> dict:
    f = _fila(conn, animal_id)
    a = {**_presenta(dict(f), hoy), "huella": huella(f)}
    dueno = conn.execute("SELECT id, TRIM(nombre || ' ' || IFNULL(apellidos, '')) AS nombre, telefono FROM cliente"
                         " WHERE id = ?", (a["cliente_id"],)).fetchone()
    a["dueno"] = dict(dueno)
    return a


# --- Peso ----------------------------------------------------------------------------------------------------------

def pesar(conn: sqlite3.Connection, animal_id: int, persona_id: int, peso_kg, fecha: str | None = None,
          nota: str | None = None, cita_id: int | None = None, corrige_id: int | None = None,
          momento: datetime | None = None) -> int:
    momento = momento or datetime.now()
    _fila(conn, animal_id)
    kg = _peso(peso_kg)
    dia = _fecha(fecha, "del peso") or momento.date()
    if dia > momento.date():
        raise DatoNoValido("Un peso no puede ser de un día que todavía no ha llegado.")
    if cita_id is not None:
        c = conn.execute("SELECT animal_id FROM cita WHERE id = ?", (cita_id,)).fetchone()
        if not c or c["animal_id"] != animal_id:
            raise DatoNoValido("Esa cita no es de este animal.")
    if corrige_id is not None:
        viejo = conn.execute("SELECT animal_id FROM peso_animal WHERE id = ?", (corrige_id,)).fetchone()
        if not viejo or viejo["animal_id"] != animal_id:
            raise NoEncontrado("El peso que quieres corregir no es de este animal.")
        if conn.execute("SELECT 1 FROM peso_animal WHERE corrige_id = ?", (corrige_id,)).fetchone():
            raise DatoNoValido("Ese peso ya está corregido: corrige la corrección.")
    return conn.execute(
        "INSERT INTO peso_animal (animal_id, persona_id, cita_id, fecha, momento, peso_kg, nota, corrige_id)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (animal_id, persona_id, cita_id, dia.isoformat(), momento.isoformat(timespec="seconds"), kg,
         _texto(nota, "la nota", 300), corrige_id)).lastrowid


def pesos(conn: sqlite3.Connection, animal_id: int) -> list[dict]:
    """Pesos vigentes (sin los corregidos), del más antiguo al más reciente."""
    filas = [dict(f) for f in conn.execute(
        "SELECT w.*, p.nombre AS persona FROM peso_animal w JOIN persona p ON p.id = w.persona_id"
        " WHERE w.animal_id = ? ORDER BY w.fecha, w.momento, w.id", (animal_id,))]
    corregidos = {f["corrige_id"] for f in filas if f["corrige_id"]}
    return [f for f in filas if f["id"] not in corregidos]


# --- Pautas de la cartilla -----------------------------------------------------------------------------------------

def sembrar_pautas(conn: sqlite3.Connection, pautas: list) -> None:
    """Pautas de ejemplo del perfil, la primera vez (luego las cambia cada clínica)."""
    if conn.execute("SELECT 1 FROM pauta_dosis").fetchone():
        return
    for p in pautas:
        conn.execute("INSERT INTO pauta_dosis (nombre, tipo, especies, intervalo_dias, intervalo_ejemplo)"
                     " VALUES (?, ?, ?, ?, 1)", (p.nombre, p.tipo, json.dumps(p.especies), p.intervalo_dias))


def _pauta(f: sqlite3.Row) -> dict:
    p = dict(f)
    p["especies"] = json.loads(p["especies"])
    p["activa"], p["intervalo_ejemplo"] = bool(p["activa"]), bool(p["intervalo_ejemplo"])
    p["tipo_texto"] = TIPOS_DOSIS[p["tipo"]]
    return p


def pautas(conn: sqlite3.Connection, especie: str | None = None, todas: bool = False) -> list[dict]:
    """Pautas por tipo y nombre; con `especie`, solo las que se ponen a esa especie (lista vacía = a todas)."""
    lista = [_pauta(f) for f in conn.execute(
        "SELECT * FROM pauta_dosis WHERE ? OR activa = 1 ORDER BY activa DESC,"
        " CASE tipo WHEN 'vacuna' THEN 0 WHEN 'desparasitacion_interna' THEN 1 ELSE 2 END, nombre", (int(todas),))]
    return [p for p in lista if especie is None or not p["especies"] or especie in p["especies"]]


def _datos_pauta(nombre, tipo, especies, intervalo_dias) -> dict:
    datos: dict = {}
    if nombre is not None:
        datos["nombre"] = _texto(nombre, "el nombre", 80, obligatorio=True)
    if tipo is not None:
        if tipo not in TIPOS_DOSIS:
            raise DatoNoValido("El tipo es vacuna, desparasitación interna o desparasitación externa.")
        datos["tipo"] = tipo
    if especies is not None:
        if not isinstance(especies, list) or any(e not in ESPECIES for e in especies):
            raise DatoNoValido("Alguna especie no es válida.")
        datos["especies"] = json.dumps(sorted(set(especies), key=list(ESPECIES).index))
    if intervalo_dias is not None:
        if not isinstance(intervalo_dias, int) or not 7 <= intervalo_dias <= 1825:
            raise DatoNoValido("Cada cuánto: entre 7 días y 5 años.")
        datos["intervalo_dias"] = intervalo_dias
        datos["intervalo_ejemplo"] = 0  # lo ha puesto la clínica: ya no es el ejemplo del perfil
    return datos


def crear_pauta(conn: sqlite3.Connection, nombre: str, tipo: str, especies: list[str], intervalo_dias: int) -> int:
    datos = _datos_pauta(nombre, tipo, especies, intervalo_dias)
    if conn.execute("SELECT 1 FROM pauta_dosis WHERE lower(nombre) = lower(?)", (datos["nombre"],)).fetchone():
        raise DatoNoValido(f"Ya hay una pauta que se llama «{datos['nombre']}».")
    return conn.execute(f"INSERT INTO pauta_dosis ({', '.join(datos)}) VALUES ({', '.join('?' * len(datos))})",
                        tuple(datos.values())).lastrowid


def cambiar_pauta(conn: sqlite3.Connection, pauta_id: int, nombre=None, tipo=None, especies=None,
                  intervalo_dias=None, activa: bool | None = None) -> None:
    if not conn.execute("SELECT 1 FROM pauta_dosis WHERE id = ?", (pauta_id,)).fetchone():
        raise NoEncontrado(f"No existe la pauta {pauta_id}.")
    datos = _datos_pauta(nombre, tipo, especies, intervalo_dias)
    antes = conn.execute("SELECT nombre, tipo FROM pauta_dosis WHERE id = ?", (pauta_id,)).fetchone()
    if any(k in datos and datos[k] != antes[k] for k in ("nombre", "tipo")) \
            and conn.execute("SELECT 1 FROM dosis WHERE pauta_id = ?", (pauta_id,)).fetchone():
        raise DatoNoValido("Ya se han puesto dosis de esta pauta: si cambia de nombre o de tipo, cambiaría lo que"
                           " dice la cartilla de esos animales. Retírala y crea otra.")
    if "nombre" in datos and conn.execute("SELECT 1 FROM pauta_dosis WHERE lower(nombre) = lower(?) AND id != ?",
                                          (datos["nombre"], pauta_id)).fetchone():
        raise DatoNoValido(f"Ya hay una pauta que se llama «{datos['nombre']}».")
    if activa is not None:
        datos["activa"] = int(bool(activa))
    if datos:
        conn.execute("UPDATE pauta_dosis SET " + ", ".join(f"{k} = ?" for k in datos) + " WHERE id = ?",
                     (*datos.values(), pauta_id))


# --- Dosis ---------------------------------------------------------------------------------------------------------

def aplicar(conn: sqlite3.Connection, animal_id: int, pauta_id: int, persona_id: int, fecha: str | None = None,
            producto: str | None = None, lote: str | None = None, proxima: str | None = None,
            sin_proxima: bool = False, nota: str | None = None, cita_id: int | None = None,
            corrige_id: int | None = None, momento: datetime | None = None) -> int:
    """Apunta una dosis puesta. La próxima sale de la pauta salvo que se dé otra fecha o `sin_proxima`."""
    momento = momento or datetime.now()
    a = _fila(conn, animal_id)
    f = conn.execute("SELECT * FROM pauta_dosis WHERE id = ?", (pauta_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la pauta {pauta_id}.")
    pauta = _pauta(f)
    if not pauta["activa"]:
        raise DatoNoValido(f"La pauta «{pauta['nombre']}» está retirada.")
    if pauta["especies"] and a["especie"] not in pauta["especies"]:
        raise DatoNoValido(f"«{pauta['nombre']}» no es para un {ESPECIES[a['especie']].lower()}.")
    dia = _fecha(fecha, "de la dosis") or momento.date()
    if dia > momento.date():
        raise DatoNoValido("Una dosis no puede ser de un día que todavía no ha llegado.")
    if a["fecha_nacimiento"] and not a["nacimiento_aprox"] and dia.isoformat() < a["fecha_nacimiento"]:
        raise DatoNoValido("Esa fecha es de antes de que naciera: revísala.")
    if a["baja_fecha"] and dia.isoformat() > a["baja_fecha"][:10]:
        raise DatoNoValido("El animal está dado de baja desde antes de ese día.")
    if sin_proxima:
        siguiente = None
    else:
        siguiente = _fecha(proxima, "de la próxima dosis") or dia + timedelta(days=pauta["intervalo_dias"])
        if siguiente <= dia:
            raise DatoNoValido("La próxima dosis tiene que ser después de esta.")
        if siguiente > dia + timedelta(days=1825):
            raise DatoNoValido("La próxima dosis está a más de cinco años: revisa la fecha.")
    if cita_id is not None:
        c = conn.execute("SELECT animal_id FROM cita WHERE id = ?", (cita_id,)).fetchone()
        if not c or c["animal_id"] != animal_id:
            raise DatoNoValido("Esa cita no es de este animal.")
    if corrige_id is not None:
        vieja = conn.execute("SELECT animal_id FROM dosis WHERE id = ?", (corrige_id,)).fetchone()
        if not vieja or vieja["animal_id"] != animal_id:
            raise NoEncontrado("La dosis que quieres corregir no es de este animal.")
        if conn.execute("SELECT 1 FROM dosis WHERE corrige_id = ?", (corrige_id,)).fetchone():
            raise DatoNoValido("Esa dosis ya está corregida: corrige la corrección.")
    if conn.execute("SELECT 1 FROM dosis d WHERE d.animal_id = ? AND d.pauta_id = ? AND d.fecha = ? AND d.id IS NOT ?"
                    " AND NOT EXISTS (SELECT 1 FROM dosis c WHERE c.corrige_id = d.id)",
                    (animal_id, pauta_id, dia.isoformat(), corrige_id)).fetchone():
        raise DatoNoValido(f"«{pauta['nombre']}» ya está apuntada ese día. Si algo estaba mal, corrígela.")
    return conn.execute(
        "INSERT INTO dosis (animal_id, pauta_id, persona_id, cita_id, fecha, momento, producto, lote, proxima, nota,"
        " corrige_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (animal_id, pauta_id, persona_id, cita_id, dia.isoformat(), momento.isoformat(timespec="seconds"),
         _texto(producto, "el producto", 80), _texto(lote, "el lote", 40),
         siguiente.isoformat() if siguiente else None, _texto(nota, "la nota", 300), corrige_id)).lastrowid


_SQL_DOSIS = (
    "SELECT d.*, pa.nombre AS pauta, pa.tipo, pe.nombre AS persona,"
    " (SELECT a.momento FROM aviso_dosis a WHERE a.dosis_id = d.id ORDER BY a.momento DESC LIMIT 1) AS avisado_en,"
    " (SELECT p2.nombre FROM aviso_dosis a JOIN persona p2 ON p2.id = a.persona_id WHERE a.dosis_id = d.id"
    "  ORDER BY a.momento DESC LIMIT 1) AS avisado_por"
    " FROM dosis d JOIN pauta_dosis pa ON pa.id = d.pauta_id JOIN persona pe ON pe.id = d.persona_id")


def _vigentes(filas: list[dict]) -> list[dict]:
    corregidas = {f["corrige_id"] for f in filas if f["corrige_id"]}
    return [f for f in filas if f["id"] not in corregidas]


def dosis(conn: sqlite3.Connection, animal_id: int) -> list[dict]:
    """Dosis vigentes del animal, la más reciente primero."""
    filas = [dict(f) for f in conn.execute(_SQL_DOSIS + " WHERE d.animal_id = ? ORDER BY d.fecha DESC, d.id DESC",
                                           (animal_id,))]
    for f in filas:
        f["tipo_texto"] = TIPOS_DOSIS[f["tipo"]]
    return _vigentes(filas)


def estado_proxima(proxima: str | None, hoy: date) -> tuple[str, int | None]:
    """«vencida», «este_mes» (o en los próximos 30 días), «al_dia» o «sin_proxima», y los días que faltan."""
    if not proxima:
        return "sin_proxima", None
    dias = (date.fromisoformat(proxima) - hoy).days
    fin_mes = hoy.replace(day=calendar.monthrange(hoy.year, hoy.month)[1])
    if dias < 0:
        return "vencida", dias
    if proxima <= fin_mes.isoformat() or dias <= 30:
        return "este_mes", dias
    return "al_dia", dias


def proximas(conn: sqlite3.Connection, animal_id: int, hoy: date) -> list[dict]:
    """Lo último de cada pauta que se le ha puesto al animal y cuándo toca la siguiente, lo más urgente primero."""
    ultimas: dict[int, dict] = {}
    for d in dosis(conn, animal_id):  # ya van de la más reciente a la más antigua
        ultimas.setdefault(d["pauta_id"], d)
    salida = []
    for d in ultimas.values():
        estado, dias = estado_proxima(d["proxima"], hoy)
        salida.append({"dosis_id": d["id"], "pauta_id": d["pauta_id"], "pauta": d["pauta"], "tipo": d["tipo"],
                       "tipo_texto": TIPOS_DOSIS[d["tipo"]], "ultima": d["fecha"], "proxima": d["proxima"],
                       "estado": estado, "dias": dias, "avisado_en": d["avisado_en"],
                       "avisado_por": d["avisado_por"]})
    orden = {"vencida": 0, "este_mes": 1, "al_dia": 2, "sin_proxima": 3}
    return sorted(salida, key=lambda p: (orden[p["estado"]], p["proxima"] or "9999", p["pauta"]))


def cartilla(conn: sqlite3.Connection, animal_id: int, hoy: date) -> dict:
    a = _fila(conn, animal_id)
    return {"dosis": dosis(conn, animal_id), "proximas": proximas(conn, animal_id, hoy),
            "pautas": pautas(conn, a["especie"]), "tipos": TIPOS_DOSIS}


def del_mes(conn: sqlite3.Connection, hoy: date) -> list[dict]:
    """Lo que toca a los animales de alta hasta el final del mes (o en 30 días) y lo vencido de los últimos
    180 días, con el dueño, si ya tiene cita y si ya se le avisó. Lo más urgente primero."""
    fin = max(hoy.replace(day=calendar.monthrange(hoy.year, hoy.month)[1]), hoy + timedelta(days=30))
    desde = hoy - timedelta(days=VENCIDAS_HASTA_DIAS)
    filas = [dict(f) for f in conn.execute(
        _SQL_DOSIS.replace("SELECT d.*,", "SELECT d.*, an.nombre AS animal, an.especie, an.cliente_id,"
                           " TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente, c.nombre AS nombre_pila,"
                           " c.telefono,")
        + " JOIN animal an ON an.id = d.animal_id JOIN cliente c ON c.id = an.cliente_id"
        " WHERE an.baja IS NULL AND d.animal_id IN (SELECT animal_id FROM dosis WHERE proxima BETWEEN ? AND ?)"
        " ORDER BY d.fecha DESC, d.id DESC", (desde.isoformat(), fin.isoformat()))]
    ultimas: dict[tuple[int, int], dict] = {}
    for d in _vigentes(filas):
        ultimas.setdefault((d["animal_id"], d["pauta_id"]), d)
    salida = []
    for d in ultimas.values():
        if not d["proxima"] or not desde.isoformat() <= d["proxima"] <= fin.isoformat():
            continue
        estado, dias = estado_proxima(d["proxima"], hoy)
        cita = conn.execute(
            "SELECT inicio FROM cita WHERE animal_id = ? AND estado = 'pendiente' AND substr(inicio, 1, 10) >= ?"
            " ORDER BY inicio LIMIT 1", (d["animal_id"], hoy.isoformat())).fetchone()
        item = {"dosis_id": d["id"], "animal_id": d["animal_id"], "animal": d["animal"],
                "especie": d["especie"], "especie_texto": ESPECIES[d["especie"]], "cliente_id": d["cliente_id"],
                "cliente": d["cliente"],
                "nombre_pila": d["nombre_pila"], "telefono": d["telefono"], "pauta": d["pauta"], "tipo": d["tipo"],
                "tipo_texto": TIPOS_DOSIS[d["tipo"]], "proxima": d["proxima"], "estado": estado, "dias": dias,
                "avisado_en": d["avisado_en"], "avisado_por": d["avisado_por"],
                "cita": cita["inicio"] if cita else None}
        salida.append(item)
    return sorted(salida, key=lambda x: (x["proxima"], x["animal"], x["pauta"]))


def _que(item: dict) -> str:
    que = {"vacuna": f"la vacuna ({item['pauta']})", "desparasitacion_interna": "la desparasitación interna",
           "desparasitacion_externa": "la desparasitación externa"}[item["tipo"]]
    if item["tipo"] != "vacuna" and item["pauta"] != TIPOS_DOSIS[item["tipo"]]:
        que += f" ({item['pauta']})"
    return que


def texto_whatsapp(items: dict | list[dict], centro: str, hoy: date) -> str:
    """Mensaje para el dueño con todo lo que le toca a un animal (lo abre la persona en WhatsApp; nada se envía
    solo)."""
    items = [items] if isinstance(items, dict) else items
    partes = []
    for k, item in enumerate(sorted(items, key=lambda x: x["proxima"])):
        cuando = date.fromisoformat(item["proxima"])
        verbo = "" if k else ("le tocaba " if cuando < hoy else "le toca ")
        partes.append(f"{verbo}{_que(item)} " + (f"el {fecha_larga(cuando)}" if cuando != hoy else "hoy"))
    if len(partes) == 1:
        lista = partes[0]
    else:
        lista = ", ".join(partes[:-1]) + " y " + partes[-1]
    primero = items[0]
    return (f"Hola, {primero['nombre_pila']}. Te escribimos de {centro}: a {primero['animal']} {lista}. ¿Te damos"
            " cita? Contesta a este mensaje o llámanos y te buscamos un hueco.")


def por_animal(items: list[dict], centro: str, hoy: date) -> list[dict]:
    """Lo de `del_mes` agrupado por animal: un solo aviso al dueño con todo lo que le toca. Primero lo que hay que
    hacer (sin cita y sin avisar), después lo más urgente."""
    grupos: dict[int, dict] = {}
    for it in items:
        g = grupos.setdefault(it["animal_id"], {k: it[k] for k in (
            "animal_id", "animal", "especie", "especie_texto", "cliente_id", "cliente", "telefono", "cita")}
            | {"dosis": []})
        g["dosis"].append({k: it[k] for k in ("dosis_id", "pauta", "tipo", "tipo_texto", "proxima", "estado", "dias",
                                              "avisado_en", "avisado_por")})
    orden = {"vencida": 0, "este_mes": 1}
    salida = []
    for g in grupos.values():
        g["dosis"].sort(key=lambda d: d["proxima"])
        g["proxima"] = g["dosis"][0]["proxima"]
        g["estado"] = min((d["estado"] for d in g["dosis"]), key=lambda e: orden.get(e, 9))
        g["dias"] = g["dosis"][0]["dias"]
        avisos = [d["avisado_en"] for d in g["dosis"]]
        g["avisado_en"] = max(avisos) if all(avisos) else None
        g["avisado_por"] = next((d["avisado_por"] for d in g["dosis"] if d["avisado_en"] == g["avisado_en"]), None)
        g["pendiente"] = not g["cita"] and not g["avisado_en"]
        primero = next(i for i in items if i["animal_id"] == g["animal_id"])
        g["whatsapp"] = texto_whatsapp([{**primero, **d} for d in g["dosis"]], centro, hoy)
        salida.append(g)
    return sorted(salida, key=lambda g: (not g["pendiente"], g["proxima"], g["animal"]))


def marcar_avisado(conn: sqlite3.Connection, dosis_id: int, persona_id: int, momento: datetime | None = None) -> None:
    if not conn.execute("SELECT 1 FROM dosis WHERE id = ?", (dosis_id,)).fetchone():
        raise NoEncontrado(f"No existe la dosis {dosis_id}.")
    conn.execute("INSERT INTO aviso_dosis (dosis_id, persona_id, momento) VALUES (?, ?, ?)",
                 (dosis_id, persona_id, (momento or datetime.now()).isoformat(timespec="seconds")))


def alertas(conn: sqlite3.Connection, animal_ids: list[int]) -> dict[int, list[str]]:
    """Avisos de cada animal para la cita: sus alergias y lo que diga la última versión de su historia."""
    from .clientes import _sin_nada
    from .historia import AVISAN_EN_CITA, CAMPOS

    if not animal_ids:
        return {}
    marcas = ",".join("?" * len(animal_ids))
    salida: dict[int, list[str]] = {}
    for f in conn.execute(f"SELECT id, alergias FROM animal WHERE id IN ({marcas})", list(animal_ids)):
        if f["alergias"] and not _sin_nada(f["alergias"]):
            salida.setdefault(f["id"], []).append(f"Alergias: {f['alergias']}")
    for f in conn.execute(
            "SELECT h.animal_id, h.alergias, h.medicacion FROM historia_animal h WHERE h.animal_id IN (" + marcas
            + ") AND h.version = (SELECT MAX(version) FROM historia_animal WHERE animal_id = h.animal_id)",
            list(animal_ids)):
        for c, e, _ in CAMPOS:
            texto = f"{e}: {f[c]}" if c in AVISAN_EN_CITA and f[c] and not _sin_nada(f[c]) else None
            if texto and texto not in salida.get(f["animal_id"], []):
                salida.setdefault(f["animal_id"], []).append(texto)
    return salida
