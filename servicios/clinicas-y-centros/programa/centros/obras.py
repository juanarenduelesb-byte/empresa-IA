"""Reformas (R1, RE10): las obras de cada cliente, con su dirección, tipo, estado y fechas.

**Obra.** Cada obra es de un cliente y lleva un número (OB-año-número, correlativo por año), un nombre corto
(«Reforma de baño»), la dirección donde se hace, el **tipo** y, si es una vivienda, cuándo terminó su construcción o
su última rehabilitación. Las obras no se borran: se anulan.

**Tipo.** Sale de lo que pide la Ley 37/1992 del IVA, art. 91.Uno.2.10.º a) (redacción del Real Decreto-ley
29/2026, con efectos desde el 1/12/2026, leída en el BOE en R0; copia literal en
`servicios/oficios/reformas/normativa.md`): una vivienda de una persona física que no actúa como empresario y la usa
para su uso particular; una comunidad de propietarios; una vivienda destinada a su arrendamiento como vivienda
habitual, «cualquiera que sea la condición del arrendador». Además, un local (no es vivienda: el 10 % del
91.Uno.2.10.º no le alcanza) y una obra para otra constructora (subcontrata: la inversión del sujeto pasivo del
art. 84.Uno.2.º f) se apunta en la obra desde R6). **Aquí no se decide el IVA**: lo hace R3 con los cuatro
requisitos; la ficha solo dice lo que ya se puede saber con estos datos y lo que falta.

**Vivienda terminada.** El 91.Uno.2.10.º b) pide que la construcción o rehabilitación de la vivienda «haya concluido
al menos dos años antes del inicio de estas últimas» (las obras). Se guarda como año («2004») si es lo que sabe el
cliente, o como fecha si se sabe. Con el año solo, hay casos en que no se puede saber (ver `dos_anios`).

**Estados.** presupuesto → aceptada → en obra ⇄ parada → terminada → cerrada; anulada desde cualquiera antes de
terminada. Una terminada puede volver a «en obra» (repasos). Cada cambio queda apuntado con quién, cuándo y una nota
(lo protege la base, migración 0045). El jefe de obra mueve la obra en el día a día (empezar, parar, seguir,
terminar); aceptar, cerrar, anular y volver atrás lo hacen el dueño y la oficina.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime

from . import visto
from .errores import DatoNoValido, NoEncontrado

TIPOS = {
    "vivienda_particular": "Vivienda de un particular, para su uso",
    "comunidad": "Comunidad de propietarios",
    "vivienda_alquilada": "Vivienda alquilada como vivienda habitual",
    "local": "Local, oficina o nave (no es vivienda)",
    "otra_constructora": "Obra para otra constructora (subcontrata)",
}
VIVIENDAS = ("vivienda_particular", "comunidad", "vivienda_alquilada")
ESTADOS = {"presupuesto": "En presupuesto", "aceptada": "Aceptada", "en_obra": "En obra", "parada": "Parada",
           "terminada": "Terminada", "cerrada": "Cerrada", "anulada": "Anulada"}
ABIERTAS = ("presupuesto", "aceptada", "en_obra", "parada", "terminada")
# Pasos permitidos y quién los da: «todos» (también el jefe de obra) o «gestion» (dueño y oficina).
PASOS: dict[str, dict[str, str]] = {
    "presupuesto": {"aceptada": "gestion", "anulada": "gestion"},
    "aceptada": {"en_obra": "todos", "presupuesto": "gestion", "anulada": "gestion"},
    "en_obra": {"parada": "todos", "terminada": "todos", "anulada": "gestion"},
    "parada": {"en_obra": "todos", "anulada": "gestion"},
    "terminada": {"cerrada": "gestion", "en_obra": "gestion"},
    "cerrada": {},
    "anulada": {},
}
ROLES_GESTION = ("admin", "recepcion")
CAMPOS_TEXTO = {"nombre": ("el nombre de la obra", 120), "direccion": ("la dirección", 200),
                "municipio": ("el municipio", 80), "notas": ("las notas", 1000)}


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


def _fecha(valor, nombre: str) -> str | None:
    if valor in (None, ""):
        return None
    try:
        return date.fromisoformat(str(valor)).isoformat()
    except ValueError:
        raise DatoNoValido(f"La fecha {nombre} no es válida.") from None


def limpiar_terminada(valor, hoy: date) -> str | None:
    """«2004» o «2004-06-30» (también «30/06/2004»). Ni antes de 1800 ni en el futuro."""
    if valor in (None, ""):
        return None
    t = str(valor).strip()
    if "/" in t:
        partes = t.split("/")
        if len(partes) == 3:
            t = f"{partes[2]}-{partes[1].zfill(2)}-{partes[0].zfill(2)}"
    if t.isdecimal() and len(t) == 4:
        anio = int(t)
        if not 1800 <= anio <= hoy.year:
            raise DatoNoValido(f"El año en que terminó la vivienda tiene que estar entre 1800 y {hoy.year}.")
        return t
    try:
        d = date.fromisoformat(t)
    except ValueError:
        raise DatoNoValido("Cuándo terminó la vivienda: escribe el año (2004) o la fecha (30/06/2004).") from None
    if d.year < 1800 or d > hoy:
        raise DatoNoValido("La fecha en que terminó la vivienda no puede ser futura.")
    return d.isoformat()


def _mas_dos_anios(d: date) -> date:
    """Mismo día dos años después. Del 29 de febrero se pasa al 1 de marzo (lo más prudente: el plazo acaba más
    tarde). Cómo se cuenta «de fecha a fecha» en la ley no se ha leído (Código Civil, art. 5): lo confirma el asesor."""
    try:
        return d.replace(year=d.year + 2)
    except ValueError:
        return date(d.year + 2, 3, 1)


def dos_anios(terminada: str | None, inicio: str | None, tipo: str) -> dict:
    """Requisito b) del art. 91.Uno.2.10.º de la Ley 37/1992: que la construcción o rehabilitación de la vivienda
    «haya concluido al menos dos años antes del inicio» de las obras.

    Devuelve {"estado": "cumple" | "no_cumple" | "falta" | "no_aplica", "texto": …}. Con solo el año, la vivienda
    pudo terminar cualquier día de ese año: si con el 1 de enero no llega a dos años y con el 31 de diciembre sí,
    no se puede saber y se pide la fecha.
    """
    if tipo not in VIVIENDAS:
        return {"estado": "no_aplica", "texto": "No es una vivienda: el 10 % del art. 91.Uno.2.10.º no le alcanza."}
    if not terminada:
        return {"estado": "falta", "texto": "Falta cuándo terminó la construcción o la última rehabilitación de la"
                                           " vivienda (art. 91.Uno.2.10.º b)."}
    if not inicio:
        return {"estado": "falta", "texto": "Falta la fecha de inicio de la obra: los dos años se cuentan hasta"
                                           " ese día (art. 91.Uno.2.10.º b)."}
    ini = date.fromisoformat(inicio)
    if len(terminada) == 4:
        primero, ultimo = date(int(terminada), 1, 1), date(int(terminada), 12, 31)
    else:
        primero = ultimo = date.fromisoformat(terminada)
    if _mas_dos_anios(ultimo) <= ini:
        return {"estado": "cumple", "texto": "La vivienda terminó al menos dos años antes del inicio de la obra"
                                            " (art. 91.Uno.2.10.º b)."}
    if _mas_dos_anios(primero) > ini:
        return {"estado": "no_cumple", "texto": "La vivienda terminó hace menos de dos años al empezar la obra: no"
                                               " cumple el art. 91.Uno.2.10.º b). Va al 21 % (art. 90.Uno)."}
    return {"estado": "falta", "texto": f"Con el año ({terminada}) no se sabe si pasaron dos años antes del inicio"
                                       " de la obra: pon la fecha exacta (art. 91.Uno.2.10.º b)."}


def _cliente(conn: sqlite3.Connection, cliente_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    return f


def _fila(conn: sqlite3.Connection, obra_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM obra WHERE id = ?", (obra_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la obra {obra_id}.")
    return f


def _jefe(conn: sqlite3.Connection, persona_id) -> int | None:
    if persona_id in (None, ""):
        return None
    f = conn.execute("SELECT id FROM persona WHERE id = ? AND activa = 1", (persona_id,)).fetchone()
    if not f:
        raise DatoNoValido("El jefe de obra elegido no está en el equipo.")
    return f["id"]


def _limpiar(conn: sqlite3.Connection, datos: dict, hoy: date, actual: sqlite3.Row | None = None) -> dict:
    limpio: dict = {}
    for campo, (nombre, maximo) in CAMPOS_TEXTO.items():
        if campo in datos:
            limpio[campo] = _texto(datos[campo], nombre, maximo, obligatorio=campo in ("nombre", "direccion"))
    if "codigo_postal" in datos:
        cp = "".join(str(datos["codigo_postal"] or "").split())
        if cp and (len(cp) != 5 or not (cp.isascii() and cp.isdigit())):
            raise DatoNoValido("El código postal tiene cinco cifras.")
        limpio["codigo_postal"] = cp or None
    if "tipo" in datos:
        if datos["tipo"] not in TIPOS:
            raise DatoNoValido("Elige el tipo de obra: " + ", ".join(t.lower() for t in TIPOS.values()) + ".")
        limpio["tipo"] = datos["tipo"]
    if "vivienda_terminada" in datos:
        limpio["vivienda_terminada"] = limpiar_terminada(datos["vivienda_terminada"], hoy)
    for campo, nombre in (("inicio", "de inicio"), ("fin_previsto", "de fin prevista"), ("fin_real", "de fin real")):
        if campo in datos:
            limpio[campo] = _fecha(datos[campo], nombre)
    if "jefe_id" in datos:
        limpio["jefe_id"] = _jefe(conn, datos["jefe_id"])
    # Lo que queda tras el cambio, para comprobar que cuadra.
    final = {**(dict(actual) if actual is not None else {}), **limpio}
    tipo = final.get("tipo")
    if tipo not in VIVIENDAS and final.get("vivienda_terminada"):
        if "tipo" in limpio and "vivienda_terminada" not in limpio:
            limpio["vivienda_terminada"] = None  # pasa a local u obra para otra constructora: ya no hace falta
        else:
            raise DatoNoValido("Cuándo terminó la vivienda solo se apunta en las obras en una vivienda.")
    if final.get("fin_previsto") and final.get("inicio") and final["fin_previsto"] < final["inicio"]:
        raise DatoNoValido("El fin previsto no puede ser antes del inicio.")
    if final.get("fin_real") and (not final.get("inicio") or final["fin_real"] < final["inicio"]):
        raise DatoNoValido("El fin real no puede ser antes del inicio (ni sin inicio).")
    return limpio


def _numero(conn: sqlite3.Connection, anio: int) -> str:
    f = conn.execute("SELECT MAX(CAST(substr(numero, 9) AS INTEGER)) AS n FROM obra WHERE numero LIKE ?",
                     (f"OB-{anio}-%",)).fetchone()
    return f"OB-{anio}-{(f['n'] or 0) + 1:04d}"


def crear(conn: sqlite3.Connection, cliente_id: int, datos: dict, persona_id: int, hoy: date | None = None,
          momento: datetime | None = None) -> int:
    """Da de alta una obra «en presupuesto». Sin dirección, la de los datos fiscales del cliente si la tiene."""
    hoy = hoy or date.today()
    momento = momento or datetime.now()
    cliente = _cliente(conn, cliente_id)
    datos = dict(datos)
    if not (datos.get("direccion") or "").strip() and cliente["fiscal_direccion"]:
        datos["direccion"] = cliente["fiscal_direccion"]
    for campo in ("nombre", "direccion", "tipo"):
        datos.setdefault(campo, None)
    if datos["tipo"] is None:
        raise DatoNoValido("Elige el tipo de obra: hace falta para saber el IVA (art. 91.Uno.2.10.º a).")
    limpio = _limpiar(conn, datos, hoy)
    limpio.pop("fin_real", None)  # el fin real se apunta al terminarla
    columnas = ["numero", "cliente_id", "persona_id", "creado", *limpio]
    valores = [_numero(conn, momento.year), cliente_id, persona_id, momento.isoformat(timespec="seconds"),
               *limpio.values()]
    return conn.execute(f"INSERT INTO obra ({', '.join(columnas)}) VALUES ({', '.join('?' * len(valores))})",  # noqa: S608
                        valores).lastrowid


def huella(o: sqlite3.Row | dict) -> str:
    """Los datos de la obra que se cambian en su formulario; el estado va por su sitio."""
    return visto.huella([o[k] for k in ("nombre", "direccion", "codigo_postal", "municipio", "tipo",
                                        "vivienda_terminada", "inicio", "fin_previsto", "jefe_id", "notas")])


def cambiar(conn: sqlite3.Connection, obra_id: int, datos: dict, hoy: date | None = None,
            huella_vista: str | None = None) -> None:
    actual = _fila(conn, obra_id)
    visto.comprobar(huella_vista, huella(actual), "los datos de esta obra")
    if actual["estado"] in ("cerrada", "anulada"):
        raise DatoNoValido(f"La obra está {ESTADOS[actual['estado']].lower()}: ya no se cambia.")
    datos = {k: v for k, v in datos.items() if k not in ("estado", "numero", "cliente_id")}
    if "fin_real" in datos and actual["estado"] != "terminada":
        raise DatoNoValido("El fin real se apunta al terminar la obra.")
    hoy = hoy or date.today()
    limpio = _limpiar(conn, datos, hoy, actual)
    if not limpio:
        return
    if "inicio" in limpio and limpio["inicio"] != actual["inicio"]:
        _comprobar_inicio(conn, actual, limpio["inicio"], hoy)
    conn.execute(f"UPDATE obra SET {', '.join(f'{k} = ?' for k in limpio)} WHERE id = ?",  # noqa: S608
                 (*limpio.values(), obra_id))


def _comprobar_inicio(conn: sqlite3.Connection, o: sqlite3.Row, inicio: str | None, hoy: date) -> None:
    """El inicio decide los dos años del 10 % (art. 91.Uno.2.10.º b) y desde cuándo se certifica: con la obra empezada
    no se borra, no es futuro y no puede quedar después de lo que ya está hecho y apuntado."""
    if o["estado"] not in ("en_obra", "parada", "terminada"):
        return
    if not inicio or inicio > hoy.isoformat():
        raise DatoNoValido("La obra ya ha empezado: su inicio no puede quedar vacío ni ser futuro.")
    primero = conn.execute(
        "SELECT MIN(dia) FROM (SELECT MIN(fecha) AS dia FROM obra_parte WHERE obra_id = ? AND estado != 'anulado'"
        " UNION ALL SELECT MIN(c.periodo_hasta) FROM obra_certificacion c WHERE c.obra_id = ? AND NOT EXISTS"
        " (SELECT 1 FROM factura r WHERE r.rectifica_id = c.factura_id))", (o["id"], o["id"])).fetchone()[0]
    if primero and inicio > primero:
        raise DatoNoValido(f"La obra tiene un parte o una certificación del {primero[8:10]}/{primero[5:7]}/"
                           f"{primero[:4]}: no pudo empezar después.")


def pasos(estado: str, rol: str) -> list[str]:
    """Estados a los que puede pasar una obra desde `estado` con este rol."""
    return [h for h, quien in PASOS.get(estado, {}).items() if quien == "todos" or rol in ROLES_GESTION]


def cambiar_estado(conn: sqlite3.Connection, obra_id: int, hasta: str, persona_id: int,
                   nota: str | None = None, fecha: str | None = None, hoy: date | None = None,
                   momento: datetime | None = None) -> None:
    """Mueve la obra y lo apunta. Al empezar, el inicio es hoy (o `fecha`) si no estaba; al terminar, el fin real.

    Quién puede dar cada paso (`pasos`) lo comprueba la API antes de llamar aquí."""
    hoy = hoy or date.today()
    momento = momento or datetime.now()
    o = _fila(conn, obra_id)
    if hasta not in ESTADOS:
        raise DatoNoValido("Ese estado no existe.")
    if hasta not in PASOS[o["estado"]]:
        raise DatoNoValido(f"Una obra «{ESTADOS[o['estado']].lower()}» no puede pasar a «{ESTADOS[hasta].lower()}».")
    nota = _texto(nota, "la nota", 300)
    if hasta == "presupuesto" and conn.execute("SELECT 1 FROM obra_presupuesto WHERE obra_id = ? AND estado ="
                                               " 'aceptado'", (obra_id,)).fetchone():
        raise DatoNoValido("La obra tiene su presupuesto aceptado y firmado: no vuelve a presupuesto (R2).")
    if hasta in ("parada", "anulada") and not nota:
        raise DatoNoValido("Escribe por qué (se queda en la historia de la obra).")
    dia = _fecha(fecha, "del cambio") or hoy.isoformat()
    if dia > hoy.isoformat():
        raise DatoNoValido("La fecha del cambio no puede ser futura.")
    if hasta == "en_obra" and o["estado"] == "aceptada" and not nota:
        from .presupuesto_obra import esperar_hasta  # usa este módulo: se importa aquí para no hacer un ciclo
        fin = esperar_hasta(conn, obra_id)
        if fin and dia <= fin:
            raise DatoNoValido(f"El cliente puede desistir hasta el {fin[8:10]}/{fin[5:7]}/{fin[:4]} y al firmar no"
                               " pidió que la obra empezara antes: si desiste, no paga lo hecho (RDLeg 1/2007, arts."
                               " 99.3 y 108.5.a). Espera a ese día o escribe en la nota cómo lo ha pedido por escrito.")
    cambios: dict = {}
    if hasta == "en_obra" and not o["inicio"]:
        cambios["inicio"] = dia
    if hasta == "terminada":
        inicio = cambios.get("inicio") or o["inicio"]
        if inicio and dia < inicio:
            raise DatoNoValido("La obra no puede terminar antes de empezar.")
        cambios["fin_real"] = dia
    if o["estado"] == "terminada" and hasta == "en_obra":
        cambios["fin_real"] = None  # vuelve para repasos: ya no está terminada
    conn.execute("INSERT INTO obra_estado (obra_id, desde, hasta, persona_id, momento, nota) VALUES (?, ?, ?, ?, ?, ?)",
                 (obra_id, o["estado"], hasta, persona_id, momento.isoformat(timespec="seconds"), nota))
    sets = ["estado = ?", *(f"{k} = ?" for k in cambios)]
    conn.execute(f"UPDATE obra SET {', '.join(sets)} WHERE id = ?", (hasta, *cambios.values(), obra_id))  # noqa: S608


def _salida(f: sqlite3.Row, hoy: date) -> dict:
    d = dict(f)
    d["huella"] = huella(f)
    d["tipo_texto"] = TIPOS[d["tipo"]]
    d["estado_texto"] = ESTADOS[d["estado"]]
    d["es_vivienda"] = d["tipo"] in VIVIENDAS
    d["dos_anios"] = dos_anios(d["vivienda_terminada"], d["inicio"], d["tipo"])
    d["retrasada"] = bool(d["estado"] in ("aceptada", "en_obra", "parada") and d["fin_previsto"]
                          and d["fin_previsto"] < hoy.isoformat())
    return d


_SELECT = ("SELECT o.*, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente, c.telefono,"
           " j.nombre AS jefe FROM obra o JOIN cliente c ON c.id = o.cliente_id"
           " LEFT JOIN persona j ON j.id = o.jefe_id")


def de_cliente(conn: sqlite3.Connection, cliente_id: int, hoy: date | None = None) -> list[dict]:
    _cliente(conn, cliente_id)
    hoy = hoy or date.today()
    return [_salida(f, hoy) for f in conn.execute(f"{_SELECT} WHERE o.cliente_id = ? ORDER BY o.id DESC",  # noqa: S608
                                                  (cliente_id,))]


def lista(conn: sqlite3.Connection, estado: str | None = None, q: str = "", hoy: date | None = None,
          jefe_id: int | None = None) -> list[dict]:
    """Obras por estado («abiertas» = todas menos cerradas y anuladas) y por texto (número, nombre, cliente,
    dirección o municipio)."""
    hoy = hoy or date.today()
    donde, params = [], []
    if estado == "abiertas":
        donde.append(f"o.estado IN ({', '.join('?' * len(ABIERTAS))})")
        params += ABIERTAS
    elif estado:
        if estado not in ESTADOS:
            raise DatoNoValido("Ese estado no existe.")
        donde.append("o.estado = ?")
        params.append(estado)
    if jefe_id is not None:
        donde.append("o.jefe_id = ?")
        params.append(jefe_id)
    q = " ".join((q or "").split())[:60]
    if q:
        donde.append("(o.numero LIKE ? OR o.nombre LIKE ? OR o.direccion LIKE ? OR IFNULL(o.municipio, '') LIKE ?"
                     " OR TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) LIKE ?)")
        params += [f"%{q}%"] * 5
    sql = f"{_SELECT}{' WHERE ' + ' AND '.join(donde) if donde else ''} ORDER BY o.id DESC LIMIT 300"
    return [_salida(f, hoy) for f in conn.execute(sql, params)]


def ficha(conn: sqlite3.Connection, obra_id: int, rol: str, hoy: date | None = None) -> dict:
    hoy = hoy or date.today()
    _fila(conn, obra_id)
    f = conn.execute(f"{_SELECT} WHERE o.id = ?", (obra_id,)).fetchone()  # noqa: S608
    d = _salida(f, hoy)
    d["historia"] = [dict(x) for x in conn.execute(
        "SELECT e.desde, e.hasta, e.momento, e.nota, p.nombre AS persona FROM obra_estado e"
        " JOIN persona p ON p.id = e.persona_id WHERE e.obra_id = ? ORDER BY e.id", (obra_id,))]
    for h in d["historia"]:
        h["desde_texto"], h["hasta_texto"] = ESTADOS[h["desde"]], ESTADOS[h["hasta"]]
    from .presupuesto_obra import esperar_hasta  # usa este módulo: se importa aquí para no hacer un ciclo
    espera = esperar_hasta(conn, obra_id) if d["estado"] == "aceptada" else None
    d["esperar_hasta"] = espera if espera and espera >= hoy.isoformat() else None
    d["pasos"] = [{"estado": p, "texto": ESTADOS[p]} for p in pasos(d["estado"], rol)]
    return d


def cliente_de(conn: sqlite3.Connection, obra_id: int) -> int:
    return _fila(conn, obra_id)["cliente_id"]
