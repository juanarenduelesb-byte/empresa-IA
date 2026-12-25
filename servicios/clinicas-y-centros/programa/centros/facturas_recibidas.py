"""Facturas de proveedores (E3; FA2 a FA4 y LI1 a LI3 de los `TERMINADO.md` de empresas-y-autonomos y complementos-ia;
D-066, propuesta): una bandeja donde entran los documentos y una persona los revisa.

- **Entran** arrastrándolos o desde la **carpeta vigilada** (`facturas-por-revisar`, junto a la de archivos):
  lo que se guarda ahí aparece al abrir la bandeja. El programa la lee; no mueve ni borra nada de ella.
- **Una vez.** El mismo documento no entra dos veces (por su huella) y la misma factura con otro archivo avisa (por
  proveedor y número, como en los gastos).
- **Una persona apunta.** El gasto es el de siempre (`gestion_gasto`), con el documento como justificante. Antes tiene
  que **cuadrar** con el total que pone la factura: si no, no se apunta.
- **El lector está apagado.** `crear_app` admite uno y nadie se lo pasa: elegir proveedor, coste y contrato de encargado
  y sacar el documento del ordenador es otra decisión. Lo que lea rellena el formulario y nada más; si no tiene la forma
  pedida, se tira entero, y lo que no cuadra se dice. En la demo hay una lectura escrita a mano, y la pantalla lo dice.
- **La factura electrónica sí se lee sola**, sin IA (`factura_electronica.py`): Facturae y UBL. Rellena el formulario al
  entrar, avisa si no va a nombre del negocio y la apunta una persona, como las demás. Otro XML no entra, y se dice.
"""

from __future__ import annotations

import base64
import hashlib
import json
import sqlite3
import time
from collections.abc import Callable
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from . import archivos, factura_electronica, gestion_cuentas, gestion_gasto
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .gastos import MAX_ADJUNTO, _guardar_adjunto
from .presupuesto_obra import _eur, _redondea, _texto

CARPETA = "facturas-por-revisar"
XML = "application/xml"  # la factura electrónica: solo entra si se ha podido leer
REPOSO = 10  # segundos sin cambiar para dar por copiado un archivo
MAX_DE_GOLPE = 200  # documentos nuevos que se traen cada vez que se mira la carpeta
# Un lector recibe el documento y su tipo, y devuelve un diccionario con la forma de `Lectura`.
Lector = Callable[[bytes, str], dict]
_Euros = Field(default=None, ge=0, le=1_000_000, decimal_places=2, allow_inf_nan=False)


class IvaLeido(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: Decimal = Field(ge=0, le=100, decimal_places=2, allow_inf_nan=False)
    base: Decimal = Field(gt=0, le=1_000_000, decimal_places=2, allow_inf_nan=False)
    cuota: Decimal | None = _Euros


class Lectura(BaseModel):
    """Lo que puede decir un lector. Lo que no vea va vacío: no se rellena por él."""
    model_config = ConfigDict(extra="forbid")

    proveedor: str | None = Field(default=None, max_length=120)
    nif: str | None = Field(default=None, max_length=30)
    numero: str | None = Field(default=None, max_length=40)
    fecha: date | None = None
    vencimiento: date | None = None
    iva: list[IvaLeido] = Field(default=[], max_length=4)
    retencion: Decimal | None = Field(default=None, ge=0, le=50, decimal_places=2, allow_inf_nan=False)
    total: Decimal | None = _Euros
    fecha_operacion: date | None = None
    concepto: str | None = Field(default=None, max_length=200)


def _entrar(conn: sqlite3.Connection, carpeta: Path | None, contenido: bytes, nombre: str, origen: str,
            persona_id: int | None, momento: datetime) -> int | None:
    """Guarda el documento y lo pone en la bandeja. None si ya estaba."""
    electronica = None
    if factura_electronica.es_xml(contenido):
        if carpeta is None:
            raise DatoNoValido("Este programa no tiene carpeta de archivos configurada: no se puede adjuntar.")
        if len(contenido) > MAX_ADJUNTO:
            raise DatoNoValido(f"El documento pasa de {MAX_ADJUNTO // (1024 * 1024)} MB.")
        electronica = factura_electronica.leer(contenido)
        sha, mime, tamano = _sha(contenido), XML, len(contenido)
    else:
        sha, mime, tamano = _guardar_adjunto(carpeta, base64.b64encode(contenido).decode("ascii"))
    archivos.escribir(Path(carpeta), contenido)  # si el del disco estaba dañado, volver a traerlo lo arregla
    if conn.execute("SELECT 1 FROM factura_recibida WHERE sha256 = ?", (sha,)).fetchone():
        return None
    limpio = "".join(c for c in " ".join(nombre.split()) if c.isprintable())[-200:] or "Documento"
    fid = conn.execute(
        "INSERT INTO factura_recibida (nombre, sha256, mime, tamano, origen, llegada, persona_id)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (limpio, sha, mime, tamano, origen, momento.isoformat(timespec="seconds"), persona_id)).lastrowid
    if electronica:
        guardar_lectura(conn, fid, Lectura.model_validate(electronica.datos),
                        f"el propio archivo ({electronica.formato})", momento.date(), electronica.avisos,
                        electronica.papel["cliente"])
    return fid


def subir(conn: sqlite3.Connection, carpeta: Path | None, contenido_base64: str, nombre: str, persona_id: int,
          momento: datetime | None = None) -> int:
    try:
        contenido = base64.b64decode(contenido_base64, validate=True)
    except ValueError:
        raise DatoNoValido("El documento no llega bien.") from None
    with transaccion(conn):
        rid = _entrar(conn, carpeta, contenido, nombre, "subida", persona_id, momento or datetime.now())
    if rid is None:
        r = conn.execute("SELECT r.nombre, r.estado, g.recepcion FROM factura_recibida r LEFT JOIN gestion_gasto g"
                         " ON g.id = r.gasto_id WHERE r.sha256 = ?", (_sha(contenido),)).fetchone()
        donde = {"pendiente": "está por revisar", "apuntada": f"ya es el gasto {r['recepcion']}",
                 "descartada": "se descartó: puedes recuperarlo"}[r["estado"]]
        raise DatoNoValido(f"Ese documento ya entró («{r['nombre']}») y {donde}.")
    return rid


def _sha(contenido: bytes) -> str:
    return hashlib.sha256(contenido).hexdigest()


def donde(carpeta: Path) -> Path:
    """Al lado de la de archivos, no dentro: la copia de seguridad copia esa entera."""
    return Path(carpeta).parent / CARPETA


def mirar_carpeta(conn: sqlite3.Connection, carpeta: Path | None, momento: datetime | None = None) -> dict:
    """Trae lo nuevo de la carpeta vigilada. Solo archivos sueltos, nunca enlaces ni subcarpetas; no toca nada."""
    momento, nuevas, sin_leer, aviso = momento or datetime.now(), 0, [], None
    if carpeta is None:
        return {"nuevas": 0, "sin_leer": [], "aviso": None}
    vigilada = donde(carpeta)
    try:
        vigilada.mkdir(parents=True, exist_ok=True)
        rutas = sorted(vigilada.iterdir())
    except OSError:  # no es una carpeta, no hay permiso…: la bandeja se abre igual
        return {"nuevas": 0, "sin_leer": [], "aviso": "No se puede mirar la carpeta de facturas: revisa que exista y"
                                                      " que el programa pueda leerla."}
    conocidas = {x[0] for x in conn.execute("SELECT sha256 FROM factura_recibida")}
    for ruta in rutas:
        if ruta.name.startswith((".", "~")) or ruta.is_symlink() or not ruta.is_file():
            continue
        if nuevas == MAX_DE_GOLPE:
            aviso = f"Han entrado {MAX_DE_GOLPE} y quedan más en la carpeta: abre la bandeja otra vez para traerlas."
            break
        try:
            antes = ruta.stat()
            if time.time() - antes.st_mtime < REPOSO:  # se está copiando o acaba de llegar: la próxima vez
                aviso = aviso or "Hay archivos que acaban de llegar a la carpeta: entran en unos segundos."
                continue
            if not 0 < antes.st_size <= MAX_ADJUNTO:
                sin_leer.append(ruta.name)
                continue
            contenido = ruta.read_bytes()
            if len(contenido) != antes.st_size:
                continue
        except OSError:
            sin_leer.append(ruta.name)
            continue
        if _sha(contenido) in conocidas:
            continue
        electronica = factura_electronica.es_xml(contenido)
        if archivos.tipo_mime(contenido) is None and not electronica:
            sin_leer.append(ruta.name)
            continue
        try:
            with transaccion(conn):
                nuevas += _entrar(conn, carpeta, contenido, ruta.name, "carpeta", None, momento) is not None
        except DatoNoValido as e:  # un XML que no es una factura de las que se leen: se dice por qué
            if not electronica:
                raise
            sin_leer.append(f"{ruta.name} ({str(e).rstrip('.')})")
    # Un nombre que no es texto válido no se puede mandar a la pantalla tal cual.
    legibles = [x.encode("utf-8", "replace").decode("utf-8") for x in sin_leer[:20]]
    if len(sin_leer) > len(legibles):  # callarlo haría creer que las demás sí han entrado
        legibles.append(f"y {len(sin_leer) - len(legibles)} más")
    return {"nuevas": nuevas, "sin_leer": legibles, "aviso": aviso}


# --- Leer (apagado) ------------------------------------------------------------------------------------------------

def _cent(x: Decimal | None) -> int | None:
    return None if x is None else int(x * 100)


def ordenar(lectura: Lectura, hoy: date | None = None) -> dict:
    """Lo leído, con la forma del formulario, y lo que no cuadra o falta. No corrige nada: lo dice."""
    dudas, lineas = [], []
    for x in lectura.iva:
        tipo = int(x.tipo * 100)
        if tipo not in gestion_gasto.TIPOS_IVA:
            dudas.append(f"Pone un IVA del {x.tipo} %, que no es ninguno de los que hay: míralo.")
            continue
        base, cuota = _cent(x.base), _cent(x.cuota)
        exacta = _redondea(base * tipo, 10000)
        if cuota is not None and abs(cuota - exacta) > gestion_gasto.MARGEN_CENT:
            dudas.append(f"El {gestion_gasto.TIPOS_IVA[tipo]} de {_eur(base)} son {_eur(exacta)}, y se ha leído"
                         f" {_eur(cuota)}.")
        lineas.append({"tipo_bp": tipo, "base_cent": base, "cuota_cent": exacta if cuota is None else cuota})
    retencion = int((lectura.retencion or 0) * 100)
    for clave, nombre in (("proveedor", "el proveedor"), ("nif", "el NIF"), ("numero", "el número"),
                          ("fecha", "la fecha"), ("total", "el total")):
        if getattr(lectura, clave) is None:
            dudas.append(f"No se ha leído {nombre}.")
    if not lineas:
        dudas.append("No se ha leído ninguna base.")
    if len({x["tipo_bp"] for x in lineas}) < len(lineas):
        dudas.append("El mismo IVA sale dos veces: suma sus bases en una línea.")
    if lectura.fecha and hoy and lectura.fecha > hoy:
        dudas.append("La fecha leída todavía no ha llegado.")
    if lectura.fecha and hoy and lectura.fecha.year < hoy.year - 6:
        dudas.append("La factura es de hace más de seis años: así no se puede apuntar.")
    if lectura.fecha and lectura.vencimiento and not 0 <= (lectura.vencimiento - lectura.fecha).days <= 366:
        dudas.append("El vencimiento es anterior a la factura o de más de un año después: corrígelo.")
    if (dia := lectura.fecha_operacion) and hoy and not (dia <= hoy and dia.year >= hoy.year - 6):
        dudas.append("El día del servicio o la compra todavía no ha llegado o es de hace más de seis años: corrígelo.")
    total = _cent(lectura.total)
    if lineas and total is not None and (no := no_cuadra(lineas, retencion, total)):
        dudas.append(no)
    return {"proveedor": lectura.proveedor, "nif": lectura.nif, "numero": lectura.numero,
            "fecha": lectura.fecha and lectura.fecha.isoformat(),
            "vencimiento": lectura.vencimiento and lectura.vencimiento.isoformat(), "lineas": lineas,
            "retencion_bp": retencion, "total_cent": total, "concepto": lectura.concepto,
            "fecha_operacion": lectura.fecha_operacion and lectura.fecha_operacion.isoformat(), "dudas": dudas}


def leer(conn: sqlite3.Connection, carpeta: Path | None, factura_id: int, lector: Lector | None, nombre: str,
         hoy: date | None = None) -> dict:
    if lector is None:
        raise DatoNoValido("Este programa no tiene lector: copia los datos del documento.")
    r = _pendiente(conn, factura_id)
    try:
        lectura = Lectura.model_validate(lector(archivos.leer_huella(Path(carpeta), r["sha256"]), r["mime"]))
    except ValidationError:
        raise DatoNoValido("La lectura no ha llegado bien y no se ha guardado nada. Copia los datos a mano.") from None
    except Exception:  # noqa: BLE001  (red, cuota, lo que sea: a mano sigue funcionando)
        raise DatoNoValido("Ahora mismo no se puede leer. Copia los datos a mano.") from None
    return guardar_lectura(conn, factura_id, lectura, nombre, hoy)


def guardar_lectura(conn: sqlite3.Connection, factura_id: int, lectura: Lectura, nombre: str,
                    hoy: date | None = None, avisos: list[str] | None = None, cliente: dict | None = None) -> dict:
    """`avisos` y `cliente` los trae la factura electrónica: lo que hay que mirar y a nombre de quién va."""
    datos = ordenar(lectura, hoy or date.today())
    datos["dudas"] += avisos or []
    if cliente:
        datos["cliente"] = cliente
    conn.execute("UPDATE factura_recibida SET lectura = ?, lectura_de = ? WHERE id = ? AND estado = 'pendiente'",
                 (json.dumps(datos, ensure_ascii=False, sort_keys=True), nombre, factura_id))
    return datos


# --- Revisar y apuntar ---------------------------------------------------------------------------------------------

def no_cuadra(lineas: list[dict], retencion_bp: int, total_cent: int) -> str | None:
    """Bases más cuotas tienen que dar el total que pone el papel. Hay quien imprime el total ya sin la retención; ahí
    se admite un céntimo, porque base, cuota y retención se redondean por separado y el proveedor quizá solo al final"""
    base = sum(x["base_cent"] for x in lineas)
    suma = base + sum(x["cuota_cent"] for x in lineas)
    neto = suma - _redondea(base * retencion_bp, 10000)
    if total_cent == suma or (retencion_bp and abs(total_cent - neto) <= 1):
        return None
    sin = retencion_bp and abs(total_cent - neto) < abs(total_cent - suma)  # se dice contra el más parecido
    esperado = neto if sin else suma
    return (f"No cuadra: las bases y el IVA{', menos la retención,' if sin else ''} suman {_eur(esperado)} y la factura"
            f" pone {_eur(total_cent)}. Hay {_eur(abs(esperado - total_cent))} de diferencia.")


def _fila(conn: sqlite3.Connection, factura_id: int) -> sqlite3.Row:
    r = conn.execute("SELECT * FROM factura_recibida WHERE id = ?", (factura_id,)).fetchone()
    if r is None:
        raise NoEncontrado("No existe ese documento.")
    return r


def _pendiente(conn: sqlite3.Connection, factura_id: int) -> sqlite3.Row:
    r = _fila(conn, factura_id)
    if r["estado"] != "pendiente":
        raise DatoNoValido(f"Ese documento ya está {'apuntado' if r['estado'] == 'apuntada' else 'descartado'}.")
    return r


def apuntar(conn: sqlite3.Connection, carpeta: Path | None, factura_id: int, persona_id: int, total_cent: int,
            datos: dict, momento: datetime | None = None) -> int:
    """El gasto, con el documento como justificante. Lo decide una persona y solo si cuadra. Todo o nada."""
    momento = momento or datetime.now()
    with transaccion(conn):
        r = _pendiente(conn, factura_id)
        if isinstance(total_cent, bool) or not isinstance(total_cent, int) or total_cent <= 0:
            raise DatoNoValido("Escribe el total que pone la factura: sirve para comprobar que cuadra.")
        iva = [{"tipo_bp": t, "base_cent": b, "cuota_cent": c} for t, b, c in gestion_gasto._desglose(datos["lineas"])]
        if no := no_cuadra(iva, datos.get("retencion_bp") or 0, total_cent):
            raise DatoNoValido(no)
        archivos.leer_huella(Path(carpeta), r["sha256"])  # que siga en la carpeta y sin tocar
        gid = gestion_gasto.apuntar(conn, persona_id, carpeta=carpeta, momento=momento,
                                    adjunto_guardado=(r["sha256"], r["mime"]), **datos)
        conn.execute("UPDATE factura_recibida SET estado = 'apuntada', gasto_id = ?, decidida_en = ?, decidida_por = ?"
                     " WHERE id = ?", (gid, momento.isoformat(timespec="seconds"), persona_id, factura_id))
    return gid


def descartar(conn: sqlite3.Connection, factura_id: int, persona_id: int, motivo: str,
              momento: datetime | None = None) -> None:
    motivo = _texto(motivo, "el motivo", 200, 3)
    if not motivo:
        raise DatoNoValido("Di por qué no se apunta.")
    with transaccion(conn):
        _pendiente(conn, factura_id)
        conn.execute("UPDATE factura_recibida SET estado = 'descartada', motivo = ?, decidida_en = ?, decidida_por = ?"
                     " WHERE id = ?", (motivo, (momento or datetime.now()).isoformat(timespec="seconds"), persona_id,
                                       factura_id))


def recuperar(conn: sqlite3.Connection, factura_id: int) -> None:
    """Vuelve a la bandeja lo descartado, y lo apuntado si su gasto se anuló."""
    r = _fila(conn, factura_id)
    if r["estado"] == "pendiente" or (r["estado"] == "apuntada" and _gasto_vigente(conn, r["gasto_id"])):
        raise DatoNoValido("Ese documento no está descartado ni se ha anulado su gasto.")
    conn.execute("UPDATE factura_recibida SET estado = 'pendiente', gasto_id = NULL, motivo = NULL, decidida_en = NULL,"
                 " decidida_por = NULL WHERE id = ?", (factura_id,))


def _gasto_vigente(conn: sqlite3.Connection, gasto_id: int | None) -> int | None:
    """El gasto que vale hoy: si se corrigió, el que lo sustituye; si se anuló, ninguno."""
    x = conn.execute("SELECT v.id FROM gestion_gasto a JOIN gestion_gasto v ON v.recepcion = a.recepcion AND"
                     " v.anulado_en IS NULL WHERE a.id = ?", (gasto_id,)).fetchone()
    return x[0] if x else None


def _lectura(conn: sqlite3.Connection, guardada: str | None) -> dict | None:
    """Lo leído y sus dudas. A nombre de quién va se mira cada vez: el NIF del negocio se puede poner después."""
    if not guardada:
        return None
    lectura = json.loads(guardada)
    if cliente := lectura.get("cliente"):
        mio = factura_electronica.nif(conn.execute("SELECT nif FROM centro").fetchone()[0])
        if mio and cliente["nif"] != mio:  # sin el NIF del negocio no se puede mirar: la pantalla lo pide
            suyo = f"el NIF {cliente['nif']}" if cliente["nif"] else "ningún NIF"
            lectura["dudas"].append(f"Va a nombre de {cliente['nombre']}, con {suyo}, y el tuyo es {mio}: mira si es"
                                    " para ti.")
    return lectura


def ver(conn: sqlite3.Connection, factura_id: int) -> dict:
    r = dict(_fila(conn, factura_id))
    r["lectura"] = _lectura(conn, r["lectura"])
    return r


def papel(conn: sqlite3.Connection, carpeta: Path | None, factura_id: int) -> dict | None:
    """Lo que dice una factura electrónica, para verla al lado del formulario. De un PDF o una foto, nada."""
    if _fila(conn, factura_id)["mime"] != XML:
        return None
    return factura_electronica.leer(documento(conn, carpeta, factura_id)[1]).papel


def mi_negocio(conn: sqlite3.Connection, nombre: str, nif: str) -> None:
    """Nombre y NIF del negocio en el programa suelto: con el NIF se mira si cada factura electrónica va a su nombre."""
    nombre, limpio = _texto(nombre, "el nombre", 120, 2), gestion_gasto._nif(nif)
    if not nombre or not limpio:
        raise DatoNoValido("Escribe el nombre y el NIF de tu negocio.")
    conn.execute("UPDATE centro SET nombre = ?, nif = ?", (nombre, limpio))


def hoy(conn: sqlite3.Connection, dia: date) -> dict:
    """Para «Hoy» de quien solo lleva facturas de proveedores: lo que espera a una persona y lo que hay que pagar."""
    pendientes = bandeja(conn)["pendientes"]
    pagar = gestion_cuentas.por_pagar(conn, dia)
    fin = (dia + timedelta(days=gestion_cuentas.PROXIMOS_DIAS)).isoformat()
    desde = (dia - timedelta(days=365)).isoformat()
    mes = gestion_gasto.lista(conn, dia.replace(day=1).isoformat(), dia.isoformat())
    return {"tiene_nif": bool(conn.execute("SELECT nif FROM centro").fetchone()[0]),
            "por_revisar": len(pendientes), "pendientes": pendientes[:6],
            "con_dudas": sum(1 for x in pendientes if x["lectura"] and x["lectura"]["dudas"]),
            "pagos": [x for x in pagar if x["vencimiento"] <= fin],
            "sin_completar": gestion_gasto.lista(conn, desde, dia.isoformat())["totales"]["sin_completar"],
            "mes": {"numero": mes["totales"]["numero"], "total_cent": mes["totales"]["total_cent"]}}


def documento(conn: sqlite3.Connection, carpeta: Path | None, factura_id: int) -> tuple[str, bytes]:
    r = _fila(conn, factura_id)
    if carpeta is None:
        raise NoEncontrado("Este programa no tiene carpeta de archivos.")
    return r["mime"], archivos.leer_huella(Path(carpeta), r["sha256"])


def bandeja(conn: sqlite3.Connection) -> dict:
    """Lo que espera, lo más antiguo primero, y lo último que se decidió."""
    def fila(x: sqlite3.Row) -> dict:
        lectura = _lectura(conn, x["lectura"])
        return {**{k: x[k] for k in ("id", "nombre", "mime", "origen", "llegada", "estado", "motivo",
                                     "decidida_en", "lectura_de", "recepcion", "proveedor_nombre")},
                "gasto_id": _gasto_vigente(conn, x["gasto_id"]),
                "lectura": lectura and {k: lectura[k] for k in ("proveedor", "total_cent", "dudas")}}
    consulta = ("SELECT r.*, g.recepcion, g.proveedor_nombre FROM factura_recibida r LEFT JOIN gestion_gasto g"
                " ON g.id = r.gasto_id WHERE r.estado ")
    return {"tiene_nif": bool(conn.execute("SELECT nif FROM centro").fetchone()[0]),
            "pendientes": [fila(x) for x in conn.execute(consulta + "= 'pendiente' ORDER BY r.id")],
            "decididas": [fila(x) for x in conn.execute(consulta + "<> 'pendiente' ORDER BY r.decidida_en DESC, r.id"
                                                                   " DESC LIMIT 30")]}
