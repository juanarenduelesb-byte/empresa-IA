"""Nutrición (D3): mediciones con IMC y objetivo (NU1) y planes de dieta con menú semanal (NU2).

**Mediciones.** Cada consulta apunta lo que se mide (peso, talla, grasa, músculo y perímetros). No se cambian ni
se borran: una medición mal apuntada se corrige con otra que la sustituye, y la gráfica usa la corrección. La
talla, si no se mide, se toma de la última medición que la tenga.

**IMC y tramo.** IMC = peso (kg) / talla (m)². El tramo sigue la clasificación de la OMS para personas adultas
(https://www.who.int/news-room/fact-sheets/detail/obesity-and-overweight): por debajo de 18,5 bajo peso, de 18,5
a 24,9 normal, de 25 a 29,9 sobrepeso y desde 30 obesidad, que se separa en grado I (30–34,9), II (35–39,9) y
III (40 o más). En menores de 18 años el IMC se valora con tablas por edad y sexo, que el programa no trae: se da
la cifra, pero no el tramo. Es un cálculo orientativo; la valoración la hace el profesional.

**Planes de dieta.** Las plantillas las escribe cada centro con sus palabras: menú de lunes a domingo con cinco
comidas e indicaciones. Se cambian y se retiran, pero no se borran. Un plan entregado guarda una copia exacta del
menú tal como se dio, se imprime en A4 o se manda por WhatsApp (lo abre la persona: nada se envía solo) y no se
modifica: si cambia, se entrega otro y el último es el vigente.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime

from .errores import DatoNoValido, NoEncontrado

DIAS = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
COMIDAS = ("Desayuno", "Media mañana", "Comida", "Merienda", "Cena")
MAX_PLATO = 200

# (clave, etiqueta, unidad, mínimo, máximo) de lo que se mide. Los límites son los de la base: descartan errores
# al teclear (un 7 en lugar de 70), no dicen nada de si un valor es sano.
MEDIDAS = (
    ("peso_kg", "Peso", "kg", 2, 400),
    ("grasa_pct", "Grasa", "%", 2, 75),
    ("musculo_kg", "Músculo", "kg", 1, 150),
    ("cintura_cm", "Cintura", "cm", 20, 250),
    ("cadera_cm", "Cadera", "cm", 20, 250),
    ("brazo_cm", "Brazo", "cm", 5, 100),
    ("muslo_cm", "Muslo", "cm", 10, 150),
)
TALLA = ("talla_cm", "Talla", "cm", 40, 250)

# Tramos de la OMS para adultos: (desde, nombre, nivel). El nivel solo elige el color de la pastilla: «atencion»
# en ámbar; nunca rojo, porque no es un peligro inmediato sino algo que valora el profesional.
TRAMOS_IMC = (
    (0.0, "Bajo peso", "atencion"),
    (18.5, "Normal", "normal"),
    (25.0, "Sobrepeso", "atencion"),
    (30.0, "Obesidad de grado I", "atencion"),
    (35.0, "Obesidad de grado II", "atencion"),
    (40.0, "Obesidad de grado III", "atencion"),
)


def _texto(valor: str | None, nombre: str, maximo: int, obligatorio: bool = False) -> str | None:
    valor = (valor or "").strip()
    if not valor:
        if obligatorio:
            raise DatoNoValido(f"Escribe {nombre}.")
        return None
    if len(valor) > maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} tiene como mucho {maximo} caracteres.")
    return valor


def _numero(valor, etiqueta: str, unidad: str, minimo: float, maximo: float) -> float | None:
    if valor is None or valor == "":
        return None
    try:
        n = float(str(valor).replace(",", "."))
    except ValueError:
        raise DatoNoValido(f"{etiqueta}: escribe un número.") from None
    n = round(n, 1)
    if not minimo <= n <= maximo:
        raise DatoNoValido(f"{etiqueta}: entre {_es(minimo)} y {_es(maximo)} {unidad}. Revisa que esté bien escrito.")
    return n


def _es(n: float) -> str:
    """Número en formato español, con una cifra decimal si la tiene (72,5; 18)."""
    return (f"{n:.1f}" if n != int(n) else str(int(n))).replace(".", ",")


def _fecha(valor: str | None, hoy: date, nombre: str, futuro: bool) -> str | None:
    if not valor:
        return None
    try:
        d = date.fromisoformat(valor)
    except ValueError:
        raise DatoNoValido(f"La fecha {nombre} no es válida.") from None
    if not futuro and d > hoy:
        raise DatoNoValido("Una medición no puede ser de un día que todavía no ha llegado.")
    if futuro and d <= hoy:
        raise DatoNoValido("La fecha del objetivo tiene que ser posterior a hoy.")
    return d.isoformat()


def _cliente(conn: sqlite3.Connection, cliente_id: int) -> sqlite3.Row:
    c = conn.execute("SELECT id, fecha_nacimiento FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
    if not c:
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    return c


def edad(nacimiento: str | None, el_dia: date) -> int | None:
    if not nacimiento:
        return None
    try:
        n = date.fromisoformat(nacimiento)
    except ValueError:
        return None
    return el_dia.year - n.year - ((el_dia.month, el_dia.day) < (n.month, n.day))


def imc(peso_kg: float | None, talla_cm: float | None, exacto: bool = False) -> float | None:
    """Con un decimal, como se enseña. `exacto`, para decidir el tramo: 24,98 es peso normal, no 25,0."""
    if not peso_kg or not talla_cm:
        return None
    valor = peso_kg / (talla_cm / 100) ** 2
    return valor if exacto else round(valor, 1)


def tramo_imc(valor: float | None, edad_anos: int | None) -> dict | None:
    """Tramo de la OMS para adultos. En menores no hay tramo (se usan tablas por edad que el programa no trae)."""
    if valor is None:
        return None
    if edad_anos is not None and edad_anos < 18:
        return {"nombre": "Menor de 18: valorar con tablas por edad", "nivel": "sin_tramo"}
    nombre, nivel = next((n, v) for desde, n, v in reversed(TRAMOS_IMC) if valor >= desde)
    return {"nombre": nombre, "nivel": nivel}


# --- Mediciones -------------------------------------------------------------------------------------------------

def medir(conn: sqlite3.Connection, cliente_id: int, persona_id: int, datos: dict, fecha: str | None = None,
          cita_id: int | None = None, nota: str | None = None, corrige_id: int | None = None,
          momento: datetime | None = None) -> int:
    """Apunta una medición. `datos` lleva las claves de `MEDIDAS` y `talla_cm` que se hayan medido."""
    momento = momento or datetime.now()
    nacido = _cliente(conn, cliente_id)["fecha_nacimiento"]
    if fecha and nacido and fecha < nacido:
        raise DatoNoValido("Esa medición es de antes de que naciera, según su ficha: revisa la fecha.")
    valores = {c: _numero(datos.get(c), e, u, mn, mx) for c, e, u, mn, mx in (*MEDIDAS, TALLA)}
    if all(valores[c] is None for c, *_ in MEDIDAS):
        raise DatoNoValido("Apunta al menos una medida: peso, grasa, músculo o algún perímetro.")
    if cita_id is not None:
        cita = conn.execute("SELECT cliente_id FROM cita WHERE id = ?", (cita_id,)).fetchone()
        if not cita or cita["cliente_id"] != cliente_id:
            raise DatoNoValido("Esa cita no es de este cliente.")
    if corrige_id is not None:
        vieja = conn.execute("SELECT cliente_id FROM medicion WHERE id = ?", (corrige_id,)).fetchone()
        if not vieja or vieja["cliente_id"] != cliente_id:
            raise NoEncontrado("La medición que quieres corregir no es de este cliente.")
        if conn.execute("SELECT 1 FROM medicion WHERE corrige_id = ?", (corrige_id,)).fetchone():
            raise DatoNoValido("Esa medición ya está corregida: corrige la corrección.")
    dia = _fecha(fecha, momento.date(), "de la medición", futuro=False) or momento.date().isoformat()
    return conn.execute(
        "INSERT INTO medicion (cliente_id, persona_id, cita_id, fecha, momento, talla_cm, peso_kg, grasa_pct,"
        " musculo_kg, cintura_cm, cadera_cm, brazo_cm, muslo_cm, nota, corrige_id)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (cliente_id, persona_id, cita_id, dia, momento.isoformat(timespec="seconds"), valores["talla_cm"],
         *[valores[c] for c, *_ in MEDIDAS], _texto(nota, "la nota", 300), corrige_id)).lastrowid


def mediciones(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    """Mediciones vigentes (sin las corregidas), de la más antigua a la más reciente, con IMC y tramo. La talla
    que falta se toma de la última anterior que la tenga."""
    cliente = _cliente(conn, cliente_id)
    filas = [dict(f) for f in conn.execute(
        "SELECT m.*, p.nombre AS persona FROM medicion m JOIN persona p ON p.id = m.persona_id"
        " WHERE m.cliente_id = ? ORDER BY m.fecha, m.momento, m.id", (cliente_id,))]
    corregidas = {f["corrige_id"] for f in filas if f["corrige_id"]}
    salida, talla = [], None
    for f in filas:
        if f["id"] in corregidas:
            continue
        f["talla_medida"] = f["talla_cm"] is not None
        talla = f["talla_cm"] or talla
        f["talla_cm"] = talla
        f["imc"] = imc(f["peso_kg"], talla)
        f["edad"] = edad(cliente["fecha_nacimiento"], date.fromisoformat(f["fecha"]))
        f["tramo"] = tramo_imc(imc(f["peso_kg"], talla, exacto=True), f["edad"])
        salida.append(f)
    return salida


def poner_objetivo(conn: sqlite3.Connection, cliente_id: int, persona_id: int, peso_kg=None, grasa_pct=None,
                   cintura_cm=None, para_fecha: str | None = None, texto: str | None = None,
                   momento: datetime | None = None) -> int:
    momento = momento or datetime.now()
    _cliente(conn, cliente_id)
    valores = {c: _numero(v, e, u, mn, mx) for (c, e, u, mn, mx), v in zip(
        (MEDIDAS[0], MEDIDAS[1], MEDIDAS[3]), (peso_kg, grasa_pct, cintura_cm), strict=True)}
    texto = _texto(texto, "el objetivo", 300)
    if not any(valores.values()) and not texto:
        raise DatoNoValido("Pon un peso, una grasa o una cintura de objetivo, o escríbelo con tus palabras.")
    return conn.execute(
        "INSERT INTO objetivo_nutricion (cliente_id, persona_id, momento, peso_kg, grasa_pct, cintura_cm,"
        " para_fecha, texto) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (cliente_id, persona_id, momento.isoformat(timespec="seconds"), valores["peso_kg"], valores["grasa_pct"],
         valores["cintura_cm"], _fecha(para_fecha, momento.date(), "del objetivo", futuro=True), texto)).lastrowid


def objetivo(conn: sqlite3.Connection, cliente_id: int) -> dict | None:
    f = conn.execute(
        "SELECT o.*, p.nombre AS persona FROM objetivo_nutricion o JOIN persona p ON p.id = o.persona_id"
        " WHERE o.cliente_id = ? ORDER BY o.momento DESC, o.id DESC LIMIT 1", (cliente_id,)).fetchone()
    return dict(f) if f else None


def evolucion(conn: sqlite3.Connection, cliente_id: int) -> dict:
    """Todo lo que pinta el bloque de mediciones: la serie, el objetivo y un resumen en palabras."""
    serie = mediciones(conn, cliente_id)
    obj = objetivo(conn, cliente_id)
    resumen: dict = {}
    for clave, etiqueta, unidad, *_ in MEDIDAS:
        puntos = [m for m in serie if m[clave] is not None]
        if not puntos:
            continue
        primero, ultimo = puntos[0], puntos[-1]
        r = {"etiqueta": etiqueta, "unidad": unidad, "ultimo": ultimo[clave], "fecha": ultimo["fecha"],
             "medidas": len(puntos), "cambio": round(ultimo[clave] - primero[clave], 1) if len(puntos) > 1 else None,
             "desde": primero["fecha"]}
        if obj and obj.get(clave) is not None:
            r["objetivo"] = obj[clave]
            r["falta"] = round(obj[clave] - ultimo[clave], 1)
        resumen[clave] = r
    return {"mediciones": list(reversed(serie)), "objetivo": obj, "resumen": resumen,
            "medidas": [{"clave": c, "etiqueta": e, "unidad": u, "minimo": mn, "maximo": mx}
                        for c, e, u, mn, mx in (*MEDIDAS, TALLA)]}


# --- Planes de dieta ----------------------------------------------------------------------------------------------

def limpiar_menu(menu: dict | None) -> dict:
    """Menú de lunes a domingo con las cinco comidas; quita lo vacío y comprueba días, comidas y largos."""
    if not isinstance(menu, dict):
        raise DatoNoValido("El menú no es válido.")
    limpio: dict = {}
    for dia, comidas in menu.items():
        if dia not in DIAS:
            raise DatoNoValido(f"«{dia}» no es un día de la semana.")
        if not isinstance(comidas, dict):
            raise DatoNoValido(f"El menú del {dia.lower()} no es válido.")
        for comida, plato in comidas.items():
            if comida not in COMIDAS:
                raise DatoNoValido(f"«{comida}» no es una de las comidas del menú ({', '.join(COMIDAS)}).")
            plato = _texto(plato if isinstance(plato, str) else None, f"el {comida.lower()} del {dia.lower()}",
                           MAX_PLATO)
            if plato:
                limpio.setdefault(dia, {})[comida] = plato
    if not limpio:
        raise DatoNoValido("Escribe al menos una comida del menú.")
    return {d: {c: limpio[d][c] for c in COMIDAS if c in limpio[d]} for d in DIAS if d in limpio}


def _titulo_libre(conn: sqlite3.Connection, titulo: str, salvo: int | None = None) -> None:
    for f in conn.execute("SELECT id, titulo FROM dieta_plantilla"):
        if f["id"] != salvo and f["titulo"].casefold() == titulo.casefold():
            raise DatoNoValido(f"Ya hay una plantilla de dieta que se llama «{f['titulo']}».")


def crear_plantilla(conn: sqlite3.Connection, titulo: str, menu: dict, indicaciones: str | None = None,
                    persona_id: int | None = None, momento: datetime | None = None) -> int:
    titulo = _texto(titulo, "el título", 80, obligatorio=True)
    _titulo_libre(conn, titulo)
    return conn.execute(
        "INSERT INTO dieta_plantilla (titulo, indicaciones, menu, creada_por, creada_en) VALUES (?, ?, ?, ?, ?)",
        (titulo, _texto(indicaciones, "las indicaciones", 1500), json.dumps(limpiar_menu(menu), ensure_ascii=False),
         persona_id, (momento or datetime.now()).isoformat(timespec="seconds"))).lastrowid


def cambiar_plantilla(conn: sqlite3.Connection, plantilla_id: int, titulo: str | None = None,
                      menu: dict | None = None, indicaciones: str | None = None, activa: bool | None = None) -> None:
    if not conn.execute("SELECT 1 FROM dieta_plantilla WHERE id = ?", (plantilla_id,)).fetchone():
        raise NoEncontrado(f"No existe la plantilla de dieta {plantilla_id}.")
    cambios: dict = {}
    if titulo is not None:
        cambios["titulo"] = _texto(titulo, "el título", 80, obligatorio=True)
        _titulo_libre(conn, cambios["titulo"], plantilla_id)
    if menu is not None:
        cambios["menu"] = json.dumps(limpiar_menu(menu), ensure_ascii=False)
    if indicaciones is not None:  # "" la deja sin indicaciones
        cambios["indicaciones"] = _texto(indicaciones, "las indicaciones", 1500)
    if activa is not None:
        cambios["activa"] = int(bool(activa))
    if cambios:
        conn.execute("UPDATE dieta_plantilla SET " + ", ".join(f"{k} = ?" for k in cambios) + " WHERE id = ?",
                     (*cambios.values(), plantilla_id))


def plantillas(conn: sqlite3.Connection, todas: bool = False) -> list[dict]:
    """Plantillas por título, las activas primero, con cuántas veces se han entregado."""
    return [{**dict(f), "menu": json.loads(f["menu"]), "activa": bool(f["activa"])} for f in conn.execute(
        "SELECT d.id, d.titulo, d.indicaciones, d.menu, d.activa,"
        " (SELECT COUNT(*) FROM plan_dieta p WHERE p.plantilla_id = d.id) AS usos"
        " FROM dieta_plantilla d WHERE ? OR d.activa = 1 ORDER BY d.activa DESC, d.titulo", (int(todas),))]


def entregar(conn: sqlite3.Connection, cliente_id: int, persona_id: int, titulo: str, menu: dict,
             indicaciones: str | None = None, plantilla_id: int | None = None,
             momento: datetime | None = None) -> int:
    """Entrega un plan con su menú. Con `plantilla_id` se apunta de qué plantilla salió; el menú que se guarda es
    el que se manda (adaptado o no a este paciente)."""
    _cliente(conn, cliente_id)
    if plantilla_id is not None:
        p = conn.execute("SELECT titulo, activa FROM dieta_plantilla WHERE id = ?", (plantilla_id,)).fetchone()
        if not p:
            raise NoEncontrado(f"No existe la plantilla de dieta {plantilla_id}.")
        if not p["activa"]:
            raise DatoNoValido(f"La plantilla «{p['titulo']}» está retirada.")
    return conn.execute(
        "INSERT INTO plan_dieta (cliente_id, persona_id, plantilla_id, momento, titulo, indicaciones, menu)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (cliente_id, persona_id, plantilla_id, (momento or datetime.now()).isoformat(timespec="seconds"),
         _texto(titulo, "el título", 80, obligatorio=True), _texto(indicaciones, "las indicaciones", 1500),
         json.dumps(limpiar_menu(menu), ensure_ascii=False))).lastrowid


def plan(conn: sqlite3.Connection, plan_id: int) -> dict:
    f = conn.execute(
        "SELECT d.*, p.nombre AS persona, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente,"
        " c.nombre AS nombre_pila, c.telefono FROM plan_dieta d JOIN persona p ON p.id = d.persona_id"
        " JOIN cliente c ON c.id = d.cliente_id WHERE d.id = ?", (plan_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el plan de dieta {plan_id}.")
    return {**dict(f), "menu": json.loads(f["menu"])}


def de_cliente(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    """Planes del cliente, el más reciente primero; el primero es el vigente."""
    planes = [plan(conn, f["id"]) for f in conn.execute(
        "SELECT id FROM plan_dieta WHERE cliente_id = ? ORDER BY momento DESC, id DESC", (cliente_id,))]
    for k, p in enumerate(planes):
        p["vigente"] = k == 0
    return planes


def texto_whatsapp(datos: dict, centro: str) -> str:
    """Mensaje para mandar el menú por WhatsApp (lo abre la persona; nada se envía solo). Los días con el mismo
    menú que el anterior no se repiten."""
    lineas = [f"Hola, {datos['nombre_pila']}. Te dejo tu menú de la semana ({datos['titulo']}):"]
    anterior = None
    for dia in DIAS:
        comidas = datos["menu"].get(dia)
        if not comidas:
            continue
        if comidas == anterior:
            lineas += ["", f"*{dia}*: igual que el día anterior."]
            continue
        lineas += ["", f"*{dia}*"] + [f"{c}: {comidas[c]}" for c in COMIDAS if c in comidas]
        anterior = comidas
    if datos.get("indicaciones"):
        lineas += ["", datos["indicaciones"]]
    lineas += ["", "Es una guía: si un día no puedes seguirla, no pasa nada; lo vemos en la próxima revisión.",
               f"{centro} · {datos['persona']}"]
    return "\n".join(lineas)
