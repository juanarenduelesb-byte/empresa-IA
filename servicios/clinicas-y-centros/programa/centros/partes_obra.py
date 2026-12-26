"""Reformas (R4, RE3): parte de trabajo diario de cada obra, con las horas de cada operario, fotos y la firma del
cliente en la tablet.

**Qué lleva** (de lo que dicen las páginas leídas en R4, con su fuente en `servicios/oficios/TERMINADO.md`): lo que
se ha hecho ese día, las incidencias, las **horas de cada operario** y, si se sabe, en qué partida del presupuesto
aceptado (Cegid reparte «las horas de cada trabajador entre las distintas tareas» y los materiales «en cada partida
presupuestaria»; Procore registra «las horas y la actividad de la mano de obra» y «lo que se retrasó y por qué»),
**fotos** y la **firma del cliente** (STEL Order: «firma digital del cliente, fotos o documentos en cada parte de
trabajo»). Los materiales no van en el parte: van en los pedidos de la obra (`pedidos_obra.py`), con su albarán.

**Uno por obra y día.** Se hace con la obra en obra, parada o terminada, de un día entre su inicio y su fin real (o
hoy), nunca futuro. Lo hace cualquiera del equipo; el jefe de obra es quien suele hacerlo, y en el parte no hay
importes (las horas no llevan precio: el coste de cada hora es de RE4).

**Operarios.** Una persona del equipo o, si no tiene acceso al programa (un peón, un oficial de fuera), su nombre.
Hasta 24 horas por línea, en décimas (5 = media hora). Las horas del parte **no son el registro de jornada**: dicen
en qué obra se trabajó, no cuándo empieza y acaba la jornada de cada uno.

**Cerrar.** Al cerrar se compone el texto exacto del parte (obra, día, trabajo, incidencias, horas y la huella de cada
foto) con su huella SHA-256, y lo firma con el dedo el cliente o quien firme en su nombre; si no está, se cierra sin
firma con el motivo («el cliente no estaba»). Hace falta al menos una línea de horas. Cerrado no cambia (ni sus horas
ni sus fotos, lo protege la base, migración 0052): si hay un error, el dueño o la oficina lo anulan con el motivo y se
hace otro del mismo día. Que lo firmado no se toque es decisión nuestra: ninguna de las páginas leídas lo dice.

No hecho y dicho: el parte no lleva la meteorología ni la maquinaria (Procore y Cegid sí; se añaden si lo piden los
dueños, RP5), ni la firma de varios clientes. Borrador sin revisión legal.
"""

from __future__ import annotations

import base64
import binascii
import sqlite3
from datetime import date, datetime
from pathlib import Path

from . import archivos, obras, visto
from .consentimientos import AVISO_BORRADOR, huella, leer_firma
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

ESTADOS = {"abierto": "Abierto", "cerrado": "Cerrado", "anulado": "Anulado"}
ESTADOS_OBRA = ("en_obra", "parada", "terminada")
MAX_FOTOS = 12
MAX_HORAS = 30


def _texto(valor, nombre: str, maximo: int, minimo: int = 1, lineas: bool = False) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    valor = (valor or "").strip() if lineas else " ".join((valor or "").split())
    if not valor:
        return None
    if not minimo <= len(valor) <= maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va de {minimo} a {maximo} caracteres.")
    return valor


def _dia(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def horas_texto(dec: int) -> str:
    entero, resto = divmod(dec, 10)
    return f"{entero} h" if not resto else f"{entero},{resto} h"


def _obra(conn: sqlite3.Connection, obra_id: int) -> sqlite3.Row:
    o = conn.execute("SELECT * FROM obra WHERE id = ?", (obra_id,)).fetchone()
    if not o:
        raise NoEncontrado(f"No existe la obra {obra_id}.")
    return o


def _parte(conn: sqlite3.Connection, parte_id: int) -> sqlite3.Row:
    p = conn.execute("SELECT * FROM obra_parte WHERE id = ?", (parte_id,)).fetchone()
    if not p:
        raise NoEncontrado(f"No existe el parte {parte_id}.")
    return p


def _abierto(conn: sqlite3.Connection, parte_id: int) -> sqlite3.Row:
    p = _parte(conn, parte_id)
    if p["estado"] != "abierto":
        raise DatoNoValido(f"El parte del {_dia(p['fecha'])} está {ESTADOS[p['estado']].lower()}: ya no cambia.")
    return p


def obra_de(conn: sqlite3.Connection, parte_id: int) -> int:
    return _parte(conn, parte_id)["obra_id"]


def lineas_aceptadas(conn: sqlite3.Connection, obra_id: int) -> list[dict]:
    """Partidas del presupuesto aceptado de la obra (solo de los capítulos aceptados), para decir en qué se trabajó."""
    return [dict(f) for f in conn.execute(
        "SELECT l.id, c.numero || '.' || l.numero AS numero, l.codigo, l.descripcion, l.unidad, c.nombre AS capitulo"
        " FROM obra_presupuesto p JOIN obra_presupuesto_capitulo c ON c.presupuesto_id = p.id AND c.aceptado = 1"
        " JOIN obra_presupuesto_linea l ON l.capitulo_id = c.id WHERE p.obra_id = ? AND p.estado = 'aceptado'"
        " ORDER BY c.numero, l.numero", (obra_id,))]


def _linea(conn: sqlite3.Connection, obra_id: int, linea_id) -> int | None:
    if linea_id in (None, ""):
        return None
    if isinstance(linea_id, bool) or not isinstance(linea_id, int):
        raise DatoNoValido("La partida no es válida.")
    if linea_id not in {x["id"] for x in lineas_aceptadas(conn, obra_id)}:
        raise DatoNoValido("Esa partida no está en lo aceptado de esta obra.")
    return linea_id


def _fecha_valida(o: sqlite3.Row, valor, hoy: date) -> str:
    try:
        d = date.fromisoformat(str(valor or hoy.isoformat()))
    except ValueError:
        raise DatoNoValido("La fecha del parte no es válida.") from None
    if d > hoy:
        raise DatoNoValido("El parte no puede ser de un día que todavía no ha llegado.")
    if o["inicio"] and d.isoformat() < o["inicio"]:
        raise DatoNoValido(f"La obra empezó el {_dia(o['inicio'])}: el parte no puede ser de antes.")
    if o["fin_real"] and d.isoformat() > o["fin_real"]:
        raise DatoNoValido(f"La obra terminó el {_dia(o['fin_real'])}: el parte no puede ser de después.")
    return d.isoformat()


def crear(conn: sqlite3.Connection, obra_id: int, persona_id: int, trabajo: str, fecha=None,
          incidencias: str | None = None, hoy: date | None = None, momento: datetime | None = None) -> int:
    """Abre el parte del día. Uno por obra y día (sin contar los anulados)."""
    momento = momento or datetime.now()
    hoy = hoy or momento.date()
    with transaccion(conn):
        o = _obra(conn, obra_id)
        if o["estado"] not in ESTADOS_OBRA:
            raise DatoNoValido(f"La obra está {obras.ESTADOS[o['estado']].lower()}: los partes se hacen con la obra"
                               " en obra, parada o terminada.")
        dia = _fecha_valida(o, fecha, hoy)
        trabajo = _texto(trabajo, "lo que se ha hecho", 2000, minimo=3, lineas=True)
        if not trabajo:
            raise DatoNoValido("Escribe lo que se ha hecho.")
        ya = conn.execute("SELECT id FROM obra_parte WHERE obra_id = ? AND fecha = ? AND estado != 'anulado'",
                          (obra_id, dia)).fetchone()
        if ya:
            raise DatoNoValido(f"La obra ya tiene el parte del {_dia(dia)}: añade ahí las horas y las fotos.")
        return conn.execute(
            "INSERT INTO obra_parte (obra_id, fecha, trabajo, incidencias, creado_por, creado)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (obra_id, dia, trabajo, _texto(incidencias, "las incidencias", 1000, lineas=True), persona_id,
             momento.isoformat(timespec="seconds"))).lastrowid


def cambiar(conn: sqlite3.Connection, parte_id: int, trabajo: str | None = None,
            incidencias: str | None = None) -> None:
    """Cambia lo hecho o las incidencias de un parte abierto (`None` deja lo que había; "" quita las incidencias)."""
    with transaccion(conn):
        _abierto(conn, parte_id)
        if trabajo is not None:
            t = _texto(trabajo, "lo que se ha hecho", 2000, minimo=3, lineas=True)
            if not t:
                raise DatoNoValido("Escribe lo que se ha hecho.")
            conn.execute("UPDATE obra_parte SET trabajo = ? WHERE id = ?", (t, parte_id))
        if incidencias is not None:
            conn.execute("UPDATE obra_parte SET incidencias = ? WHERE id = ?",
                         (_texto(incidencias, "las incidencias", 1000, lineas=True), parte_id))


def anadir_horas(conn: sqlite3.Connection, parte_id: int, horas_dec: int, persona_id: int | None = None,
                 operario: str | None = None, linea_id: int | None = None, nota: str | None = None) -> int:
    """Horas de un operario: una persona del equipo (`persona_id`) o, si no tiene acceso, su nombre (`operario`)."""
    with transaccion(conn):
        p = _abierto(conn, parte_id)
        if isinstance(horas_dec, bool) or not isinstance(horas_dec, int) or not 1 <= horas_dec <= 240:
            raise DatoNoValido("Las horas van de 0,1 a 24 (en décimas: 5 es media hora).")
        if (persona_id is None) == (not (operario or "").strip()):
            raise DatoNoValido("Elige a alguien del equipo o escribe el nombre del operario (una de las dos).")
        if persona_id is not None:
            f = conn.execute("SELECT nombre FROM persona WHERE id = ? AND activa = 1", (persona_id,)).fetchone()
            if not f:
                raise DatoNoValido("Esa persona no está en el equipo.")
            nombre = f["nombre"]
        else:
            nombre = _texto(operario, "el nombre del operario", 120, minimo=2)
        n = conn.execute("SELECT COUNT(*) FROM obra_parte_horas WHERE parte_id = ?", (parte_id,)).fetchone()[0]
        if n >= MAX_HORAS:
            raise DatoNoValido(f"Un parte lleva como mucho {MAX_HORAS} líneas de horas.")
        # Repaso (15/12): un día no tiene más de 24 horas, sumando este parte y los de otras obras del mismo día (los
        # anulados no cuentan). Sin esto, la misma persona dos veces daba 48 h y R5 las cobraba como coste real.
        ya = _horas_del_dia(conn, p["fecha"], persona_id, nombre)
        if ya + horas_dec > 240:
            raise DatoNoValido(f"{nombre} ya tiene {_h(ya)} h el {_dia(p['fecha'])} (en este parte o en el de otra"
                               f" obra): con {_h(horas_dec)} h más pasaría de 24 h en un día.")
        return conn.execute(
            "INSERT INTO obra_parte_horas (parte_id, persona_id, operario, horas_dec, linea_id, nota)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (parte_id, persona_id, nombre, horas_dec, _linea(conn, p["obra_id"], linea_id),
             _texto(nota, "la nota", 300))).lastrowid


def _nombre_igual(texto: str | None) -> str:
    return " ".join((texto or "").split()).casefold()


def _h(dec: int) -> str:
    return f"{dec / 10:g}".replace(".", ",")


def _horas_del_dia(conn: sqlite3.Connection, fecha: str, persona_id: int | None, nombre: str) -> int:
    """Décimas de hora de esa persona (o de ese operario de fuera, por su nombre) en los partes no anulados del día."""
    if persona_id is not None:
        f = conn.execute("SELECT IFNULL(SUM(h.horas_dec), 0) FROM obra_parte_horas h JOIN obra_parte p"
                         " ON p.id = h.parte_id WHERE p.fecha = ? AND p.estado != 'anulado' AND h.persona_id = ?",
                         (fecha, persona_id)).fetchone()
        return f[0]
    return sum(h["horas_dec"] for h in conn.execute(
        "SELECT h.horas_dec, h.operario FROM obra_parte_horas h JOIN obra_parte p ON p.id = h.parte_id"
        " WHERE p.fecha = ? AND p.estado != 'anulado' AND h.persona_id IS NULL", (fecha,))
        if _nombre_igual(h["operario"]) == _nombre_igual(nombre))


def quitar_horas(conn: sqlite3.Connection, horas_id: int) -> None:
    with transaccion(conn):
        f = conn.execute("SELECT parte_id FROM obra_parte_horas WHERE id = ?", (horas_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existen esas horas ({horas_id}).")
        _abierto(conn, f["parte_id"])
        conn.execute("DELETE FROM obra_parte_horas WHERE id = ?", (horas_id,))


def anadir_foto(conn: sqlite3.Connection, carpeta: Path, parte_id: int, contenido_base64: str, persona_id: int,
                nota: str | None = None, momento: datetime | None = None) -> int:
    """Foto del parte (JPEG, PNG o WebP comprobado por sus primeros bytes), guardada por su huella junto a la base,
    como las fotos de la ficha (`archivos.py`)."""
    with transaccion(conn):
        _abierto(conn, parte_id)
        try:
            datos = base64.b64decode((contenido_base64 or "").split(",")[-1], validate=True)
        except (binascii.Error, ValueError):
            raise DatoNoValido("La foto no llega bien (base64 no válido).") from None
        if not datos:
            raise DatoNoValido("La foto está vacía.")
        if len(datos) > archivos.MAX_BYTES:
            raise DatoNoValido(f"La foto pasa de {archivos.MAX_BYTES // (1024 * 1024)} MB.")
        mime = archivos.tipo_mime(datos)
        if mime is None or not mime.startswith("image/"):
            raise DatoNoValido("Solo se guardan fotos JPEG, PNG o WebP.")
        n = conn.execute("SELECT COUNT(*) FROM obra_parte_foto WHERE parte_id = ?", (parte_id,)).fetchone()[0]
        if n >= MAX_FOTOS:
            raise DatoNoValido(f"Un parte lleva como mucho {MAX_FOTOS} fotos.")
        sha = archivos.escribir(carpeta, datos)
        return conn.execute(
            "INSERT INTO obra_parte_foto (parte_id, sha256, mime, tamano, nota, persona_id, momento)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (parte_id, sha, mime, len(datos), _texto(nota, "la nota de la foto", 300), persona_id,
             (momento or datetime.now()).isoformat(timespec="seconds"))).lastrowid


def quitar_foto(conn: sqlite3.Connection, foto_id: int) -> None:
    """Quita una foto de un parte abierto (el archivo se queda en la carpeta: puede ser de otro sitio)."""
    with transaccion(conn):
        f = conn.execute("SELECT parte_id FROM obra_parte_foto WHERE id = ?", (foto_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existe la foto {foto_id}.")
        _abierto(conn, f["parte_id"])
        conn.execute("DELETE FROM obra_parte_foto WHERE id = ?", (foto_id,))


def leer_foto(conn: sqlite3.Connection, carpeta: Path, foto_id: int) -> tuple[dict, bytes]:
    f = conn.execute("SELECT f.*, p.obra_id FROM obra_parte_foto f JOIN obra_parte p ON p.id = f.parte_id"
                     " WHERE f.id = ?", (foto_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la foto {foto_id}.")
    return dict(f), archivos.leer_huella(carpeta, f["sha256"])


def _horas(conn: sqlite3.Connection, parte_id: int) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT h.id, h.persona_id, h.operario, h.horas_dec, h.linea_id, h.nota,"
        " CASE WHEN l.id IS NULL THEN NULL ELSE c.numero || '.' || l.numero || ' ' || l.descripcion END AS partida"
        " FROM obra_parte_horas h LEFT JOIN obra_presupuesto_linea l ON l.id = h.linea_id"
        " LEFT JOIN obra_presupuesto_capitulo c ON c.id = l.capitulo_id WHERE h.parte_id = ? ORDER BY h.id",
        (parte_id,))]


def _fotos(conn: sqlite3.Connection, parte_id: int) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT f.id, f.sha256, f.mime, f.tamano, f.nota, f.momento, p.nombre AS persona FROM obra_parte_foto f"
        " JOIN persona p ON p.id = f.persona_id WHERE f.parte_id = ? ORDER BY f.id", (parte_id,))]


def componer(conn: sqlite3.Connection, p: sqlite3.Row | dict, cerrado_en: str, cerrado_por: str,
             firmante: str | None, autorizado: bool, sin_firma: str | None) -> str:
    """El texto exacto del parte que firma el cliente: con él y la huella de cada foto se comprueba que no cambia."""
    o = conn.execute("SELECT o.*, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente FROM obra o"
                     " JOIN cliente c ON c.id = o.cliente_id WHERE o.id = ?", (p["obra_id"],)).fetchone()
    empresa = conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]
    horas, fotos = _horas(conn, p["id"]), _fotos(conn, p["id"])
    lugar = o["direccion"] + "".join(f" · {x}" for x in (o["codigo_postal"], o["municipio"]) if x)
    texto = [
        empresa,
        f"PARTE DE TRABAJO DEL {_dia(p['fecha'])} · Obra {o['numero']}",
        AVISO_BORRADOR,
        "",
        f"Obra: {o['nombre']} · {lugar}",
        f"Cliente: {o['cliente']}",
        "",
        "Trabajo hecho:",
        p["trabajo"],
    ]
    if p["incidencias"]:
        texto += ["", "Incidencias:", p["incidencias"]]
    texto += ["", "Horas:"]
    texto += _lineas_horas(horas)
    texto.append(f"Total: {horas_texto(sum(h['horas_dec'] for h in horas))}")
    if fotos:
        texto += ["", f"Fotos ({len(fotos)}), con su huella SHA-256:", *[f"- {f['sha256']}" for f in fotos]]
    texto += ["", f"Cerrado por {cerrado_por} el {_dia(cerrado_en)} a las {cerrado_en[11:19]}."]
    if firmante:
        quien = f"{firmante}, en nombre de {o['cliente']} (persona autorizada)" if autorizado else firmante
        texto.append(f"Firma: {quien}. Con su firma, el cliente dice que este es el trabajo hecho ese día.")
    else:
        texto.append(f"Sin la firma del cliente: {sin_firma}")
    return "\n".join(texto)


def huella_vista_de(p: sqlite3.Row, horas: list[dict], fotos: list[dict]) -> str:
    """Lo que tiene delante quien firma el parte: lo hecho, las incidencias, las horas y las fotos."""
    return visto.huella(p["trabajo"], p["incidencias"], _lineas_horas(horas), [f["sha256"] for f in fotos])


def cerrar(conn: sqlite3.Connection, parte_id: int, persona_id: int, firma_base64: str | None = None,
           firmante_nombre: str | None = None, autorizado: bool = False, sin_firma_motivo: str | None = None,
           momento: datetime | None = None, huella_vista: str | None = None) -> None:
    """Cierra el parte con la firma del cliente (imagen y nombre) o, si no está, con el motivo."""
    momento = momento or datetime.now()
    with transaccion(conn):
        p = _abierto(conn, parte_id)
        visto.comprobar(huella_vista, huella_vista_de(p, _horas(conn, parte_id), _fotos(conn, parte_id)), "este parte",
                        "cerrarlo")
        if not conn.execute("SELECT 1 FROM obra_parte_horas WHERE parte_id = ?", (parte_id,)).fetchone():
            raise DatoNoValido("Apunta las horas de al menos un operario antes de cerrar el parte.")
        quien = conn.execute("SELECT nombre FROM persona WHERE id = ?", (persona_id,)).fetchone()
        if not quien:
            raise NoEncontrado(f"No existe la persona {persona_id}.")
        motivo = _texto(sin_firma_motivo, "el motivo de cerrarlo sin firma", 300, minimo=3)
        if firma_base64:
            if motivo:
                raise DatoNoValido("O firma el cliente o se cierra sin firma con el motivo, no las dos.")
            firmante = _texto(firmante_nombre, "el nombre de quien firma", 120, minimo=2)
            if not firmante:
                raise DatoNoValido("Escribe el nombre de quien firma el parte.")
            firma = leer_firma(firma_base64)
        else:
            if not motivo:
                raise DatoNoValido("Falta la firma del cliente. Si no está, escribe por qué se cierra sin firma.")
            firmante, firma, autorizado = None, None, False
        cuando = momento.isoformat(timespec="seconds")
        doc = componer(conn, p, cuando, quien["nombre"], firmante, bool(autorizado), motivo)
        conn.execute(
            "UPDATE obra_parte SET estado = 'cerrado', cerrado_por = ?, cerrado_en = ?, firmante_nombre = ?,"
            " firmante_autorizado = ?, firma_cliente_png = ?, firma_cliente_sha256 = ?, sin_firma_motivo = ?,"
            " documento = ?, documento_sha256 = ? WHERE id = ?",
            (persona_id, cuando, firmante, int(bool(autorizado)), firma, huella(firma) if firma else None, motivo,
             doc, huella(doc.encode("utf-8")), parte_id))


def anular(conn: sqlite3.Connection, parte_id: int, persona_id: int, nota: str,
           momento: datetime | None = None) -> None:
    """Anula un parte (abierto o cerrado) con el motivo; queda guardado y se puede hacer otro del mismo día."""
    with transaccion(conn):
        p = _parte(conn, parte_id)
        if p["estado"] == "anulado":
            raise DatoNoValido("El parte ya está anulado.")
        nota = _texto(nota, "el motivo", 300, minimo=3)
        if not nota:
            raise DatoNoValido("Escribe por qué se anula el parte.")
        conn.execute("UPDATE obra_parte SET estado = 'anulado', anulado_por = ?, anulado_en = ?, nota_anulacion = ?"
                     " WHERE id = ?",
                     (persona_id, (momento or datetime.now()).isoformat(timespec="seconds"), nota, parte_id))


def _lineas_horas(horas: list[dict]) -> list[str]:
    return [f"- {h['operario']}: {horas_texto(h['horas_dec'])}" + (f" · {h['partida']}" if h["partida"] else "")
            + (f" · {h['nota']}" if h["nota"] else "") for h in horas]


def verificar(conn: sqlite3.Connection, parte_id: int) -> bool:
    """Un parte cerrado (o anulado después de cerrarlo) es íntegro si la huella de su texto cuadra, si la de la firma
    es la de la imagen y si sus horas, su total y la huella de cada foto, como están hoy en la base, son las del texto
    firmado. (No se recompone entero: el nombre del cliente o de la empresa puede cambiar después sin que el parte
    cambie.) Uno abierto no tiene nada que comprobar."""
    p = _parte(conn, parte_id)
    if not p["documento"]:
        return p["estado"] != "cerrado"
    if huella(p["documento"].encode("utf-8")) != p["documento_sha256"]:
        return False
    if p["firma_cliente_png"] and huella(p["firma_cliente_png"]) != p["firma_cliente_sha256"]:
        return False
    horas, fotos = _horas(conn, parte_id), _fotos(conn, parte_id)
    doc = p["documento"].split("\n")
    bloque = doc[doc.index("Horas:") + 1:] if "Horas:" in doc else []
    esperado = [*_lineas_horas(horas), f"Total: {horas_texto(sum(h['horas_dec'] for h in horas))}"]
    if bloque[:len(esperado)] != esperado:
        return False
    desde = next((i + 1 for i, x in enumerate(doc) if x.startswith("Fotos (")), len(doc))
    huellas = [x[2:] for x in doc[desde:desde + len(fotos) + 1] if len(x) == 66 and x.startswith("- ")]
    return huellas == [f["sha256"] for f in fotos]


def ver(conn: sqlite3.Connection, parte_id: int) -> dict:
    p = _parte(conn, parte_id)
    d = {k: p[k] for k in p.keys() if k not in ("firma_cliente_png",)}
    d["estado_texto"] = ESTADOS[p["estado"]]
    d["horas"] = _horas(conn, parte_id)
    d["total_dec"] = sum(h["horas_dec"] for h in d["horas"])
    fotos = _fotos(conn, parte_id)
    d["fotos"] = [{k: v for k, v in f.items() if k != "sha256"} for f in fotos]
    d["huella"] = huella_vista_de(p, d["horas"], fotos)
    d["firma_cliente"] = ("data:image/png;base64," + base64.b64encode(p["firma_cliente_png"]).decode()
                          if p["firma_cliente_png"] else None)
    for campo in ("creado_por", "cerrado_por", "anulado_por"):
        f = conn.execute("SELECT nombre FROM persona WHERE id = ?", (p[campo],)).fetchone() if p[campo] else None
        d[campo + "_nombre"] = f["nombre"] if f else None
    d["integro"] = verificar(conn, parte_id)
    return d


def de_obra(conn: sqlite3.Connection, obra_id: int, hoy: date | None = None) -> dict:
    """Partes de la obra (del más reciente al más antiguo), las partidas para apuntar horas, el equipo y si hoy falta
    el parte."""
    hoy = hoy or date.today()
    o = _obra(conn, obra_id)
    partes = [dict(f) for f in conn.execute(
        "SELECT p.id, p.fecha, p.estado, p.trabajo, p.incidencias, p.firmante_nombre, p.sin_firma_motivo,"
        " p.nota_anulacion, (SELECT IFNULL(SUM(horas_dec), 0) FROM obra_parte_horas h WHERE h.parte_id = p.id)"
        " AS total_dec, (SELECT COUNT(*) FROM obra_parte_foto f WHERE f.parte_id = p.id) AS fotos,"
        " (SELECT COUNT(DISTINCT operario) FROM obra_parte_horas h WHERE h.parte_id = p.id) AS operarios"
        " FROM obra_parte p WHERE p.obra_id = ? ORDER BY p.fecha DESC, p.id DESC", (obra_id,))]
    for x in partes:
        x["estado_texto"] = ESTADOS[x["estado"]]
    vivos = [x for x in partes if x["estado"] != "anulado"]
    hoy_iso = hoy.isoformat()
    return {
        "obra": {"id": o["id"], "numero": o["numero"], "nombre": o["nombre"], "estado": o["estado"],
                 "estado_texto": obras.ESTADOS[o["estado"]], "inicio": o["inicio"], "fin_real": o["fin_real"]},
        "partes": partes,
        "puede": o["estado"] in ESTADOS_OBRA,
        "falta_hoy": o["estado"] == "en_obra" and not any(x["fecha"] == hoy_iso for x in vivos),
        "total_dec": sum(x["total_dec"] for x in vivos),
        "partidas": lineas_aceptadas(conn, obra_id),
        "equipo": [dict(f) for f in conn.execute("SELECT id, nombre FROM persona WHERE activa = 1 ORDER BY nombre")],
    }
