"""VERI*FACTU listo para enchufar (C5, G3). Apagado: no genera nada en el uso normal y no envía nada.

Fuentes oficiales leídas en el BOE el 09/12/2026 (ver `docs/fuentes/aeat/README.md`):
- Real Decreto 1007/2023, Reglamento de los sistemas informáticos de facturación (RRSIF), consolidado a 26/11/2026.
- Orden HAC/1177/2024, especificaciones técnicas (la «Orden»), con su anexo y la corrección de errores del 08/11/2024.

Lo que dicen ellos está hecho aquí, citando artículo:
- Registro de facturación de alta (RRSIF arts. 9 y 10; anexo, bloque 3) y de anulación (RRSIF art. 11; bloque 4), con
  los nombres de campo del anexo y los datos del sistema informático (bloque 6).
- Encadenamiento con el registro anterior (RRSIF art. 10.1.ñ; Orden art. 7): NIF, número y fecha de la factura anterior
  y los primeros 64 caracteres de su huella; el primero se marca como primero; una sola cadena con altas y anulaciones.
- Comprobaciones antes de generar (Orden art. 7.i) y comprobación de la cadena con los tipos de anomalía de la lista L1E
  (Orden arts. 6.e y 7.h), con alarma (art. 6.f) y su registro de evento.
- Conservación (RRSIF art. 8.2.c; Orden art. 8): los registros no se cambian ni se borran (lo impide la base) y se
  exportan por periodo, con su registro de evento.
- Registro de eventos (Orden art. 9; bloque 5, listas L2E y L1E), encadenado, con el resumen cada 6 horas.
- Cola de envío a la AEAT (Orden art. 16): cada registro entra pendiente; control de flujo de 60 segundos y lotes de
  hasta 1.000 (anexo 2.2). Apagada: la base no deja encender el envío.

Documentos técnicos de la AEAT (Orden disposición adicional primera) leídos el 09/12/2026 desde la sede, con sus
ejemplos convertidos en pruebas (`tests/centros/test_centros_verifactu.py`):
- Huella (Orden art. 13.2): «Detalle de las especificaciones técnicas para generación de la huella o hash de los
  registros de facturación», v0.1.2 de 27/08/2024. `huella_oficial` reproduce sus tres ejemplos.
- QR (Orden art. 21): «Detalle de las especificaciones técnicas del código QR de la factura y de la URL del servicio
  de cotejo…», v0.5.0 de 10/12/2025. `url_qr` reproduce sus ejemplos.

Huecos (documentos de la AEAT que esta tanda no ha leído). No se ha escrito ningún formato de memoria: cada uno falla
con su nombre y tiene su prueba saltada:
- `xml`: espacio de nombres y XSD de los ficheros (Orden arts. 9.4, 10, 11 y 16.1); hasta entonces se conserva y se
  exporta en JSON con los nombres del anexo.
- `firma`: política de firma XAdES (Orden art. 14), que hace falta si el sistema no envía (NO VERI*FACTU).
- `envio`: servicio web, validaciones y cálculo exacto de «ImporteTotal» (Orden art. 16 y anexo).

Aunque se complete, no se puede dar a clientes hasta tener la declaración responsable del productor (RRSIF art. 13;
Orden art. 15), y el productor (la sociedad) aún no existe (M-003).
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections import Counter
from collections.abc import Callable
from datetime import datetime, timedelta
from decimal import Decimal
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from . import __version__
from .errores import DatoNoValido, ErrorCentro, NoEncontrado

AVISO = "No apto para clientes hasta la declaración responsable."
PENDIENTE = (
    "VERI*FACTU no está terminado: faltan el XSD, la firma y el servicio web de la AEAT (huella y QR ya están)."
)
HUSO = ZoneInfo("Europe/Madrid")  # Orden art. 7.e: hora del territorio desde donde se expide
ID_VERSION = "1.0"  # lista L15
TIPO_HUELLA = "01"  # lista L12: SHA-256
LARGO_HUELLA_ANTERIOR = 64  # Orden art. 7.a.4.º
MARGEN = timedelta(minutes=1)  # Orden art. 7.f y 7.i.2.º
CADA_RESUMEN = timedelta(hours=6)  # Orden art. 9.2
MAX_REGISTROS_ENVIO = 1000  # anexo 2.2: «RegistroFactura» de 1 a 1.000 veces
ESPERA_INICIAL = 60  # Orden art. 16.2: segundos entre envíos al empezar
QR_MM = (30, 40)  # Orden art. 21.1: entre 30x30 y 40x40 mm, ISO/IEC 18004, corrección de errores M
QR_CORRECCION = "M"

# Tipos de evento (lista L2E) y de anomalía (lista L1E) del anexo.
EVENTOS = {
    "01": "Inicio del funcionamiento como «NO VERI*FACTU»",
    "02": "Fin del funcionamiento como «NO VERI*FACTU»",
    "03": "Lanzamiento del proceso de detección de anomalías en los registros de facturación",
    "04": "Detección de anomalías en los registros de facturación",
    "05": "Lanzamiento del proceso de detección de anomalías en los registros de evento",
    "06": "Detección de anomalías en los registros de evento",
    "07": "Restauración de copia de seguridad",
    "08": "Exportación de registros de facturación de un periodo",
    "09": "Exportación de registros de evento de un periodo",
    "10": "Registro resumen de eventos",
    "90": "Otros",
}
ANOMALIAS = {
    "01": "Integridad: la huella no corresponde al registro",
    "03": "Integridad: otros (los datos de búsqueda no coinciden con el registro guardado)",
    "04": "Cadena: registro no primero sin registro anterior",
    "06": "Cadena: otros (datos del registro anterior que no coinciden o primero repetido)",
    "08": "Cadena: la «huella del registro anterior» no corresponde con la huella del anterior",
    "11": "Fechas: anterior a la del registro anterior",
    "13": "Fechas: posterior a la hora actual del sistema",
}

DOCUMENTOS_LEIDOS = {
    "huella": {"titulo": "Detalle de las especificaciones técnicas para generación de la huella o hash de los registros"
                         " de facturación", "version": "0.1.2", "fecha": "27/08/2024",
               "url": "https://www.agenciatributaria.es/static_files/AEAT_Desarrolladores/EEDD/IVA/VERI-FACTU/"
                      "Veri-Factu_especificaciones_huella_hash_registros.pdf"},
    "qr": {"titulo": "Detalle de las especificaciones técnicas del código QR de la factura y de la URL del servicio de"
                     " cotejo o remisión de información por parte del receptor de la factura", "version": "0.5.0",
           "fecha": "10/12/2025",
           "url": "https://www.agenciatributaria.es/static_files/AEAT_Desarrolladores/EEDD/IVA/VERI-FACTU/"
                  "DetalleEspecificacTecnCodigoQRfactura.pdf"},
}
# URL del servicio de cotejo (documento del QR, apartado 5): verificables o no, pruebas o producción.
URL_QR = {
    (True, True): "https://www2.agenciatributaria.gob.es/wlpl/TIKE-CONT/ValidarQR",
    (False, True): "https://www2.agenciatributaria.gob.es/wlpl/TIKE-CONT/ValidarQRNoVerifactu",
    (True, False): "https://prewww2.aeat.es/wlpl/TIKE-CONT/ValidarQR",
    (False, False): "https://prewww2.aeat.es/wlpl/TIKE-CONT/ValidarQRNoVerifactu",
}
TEXTO_QR = "QR tributario:"  # documento del QR, apartado 3: siempre encima del código
FRASE_VERIFACTU = "VERI*FACTU"  # Orden art. 20.1.b, solo si el sistema remite

HUECOS = {
    "xml": {"que": "Espacio de nombres y esquema XSD de los registros y de la remisión",
            "base": "Orden, arts. 9.4, 10, 11 y 16.1", "documento": "Esquemas XSD de VERI*FACTU (sede de la AEAT)"},
    "firma": {"que": "Política de firma XAdES de los registros (solo si el sistema no envía)",
              "base": "Orden, art. 14", "documento": "Especificaciones de la firma electrónica (sede de la AEAT)"},
    "envio": {"que": "Servicio web de remisión, sus validaciones y el cálculo exacto de «ImporteTotal»",
              "base": "Orden, art. 16 y anexo", "documento": "Descripción del servicio web y documento de validaciones"
                                                             " (sede de la AEAT)"},
}

Huella = Callable[[list[tuple[str, str]]], str]


class VerifactuNoDisponible(ErrorCentro):
    pass


class VerifactuAnomalia(ErrorCentro):
    pass


def _hueco(nombre: str) -> VerifactuNoDisponible:
    h = HUECOS[nombre]
    return VerifactuNoDisponible(f"Hueco «{nombre}»: {h['que']} ({h['base']}). Falta el documento: {h['documento']}."
                                 f" Ver docs/fuentes/aeat/README.md.")


# --- Estado -------------------------------------------------------------------------------------------------------

def activo(conn: sqlite3.Connection) -> bool:
    return bool(conn.execute("SELECT verifactu_activo FROM facturacion_config").fetchone()[0])


def _alarma(conn) -> bool:
    """Orden art. 6.f: la alarma sigue mientras la última comprobación de la cadena haya encontrado anomalías."""
    ultima = conn.execute("SELECT MAX(id) FROM registro_evento WHERE tipo_evento IN ('03', '05')").fetchone()[0]
    if ultima is None:
        return False
    return conn.execute("SELECT 1 FROM registro_evento WHERE id > ? AND tipo_evento IN ('04', '06')",
                        (ultima,)).fetchone() is not None


def estado(conn: sqlite3.Connection) -> dict:
    sistema = conn.execute("SELECT * FROM verifactu_sistema").fetchone()
    pendientes = conn.execute("SELECT COUNT(*) FROM cola_envio_aeat WHERE estado = 'pendiente'").fetchone()[0]
    falta_productor = [c for c in ("productor_nombre", "productor_nif", "id_sistema") if not sistema[c]]
    return {
        "activo": activo(conn), "implementado": False, "aviso": AVISO, "pendiente": PENDIENTE, "envio_aeat": False,
        "huecos": [{"nombre": n, **h} for n, h in HUECOS.items()],
        "falta_productor": falta_productor,
        "registros": conn.execute("SELECT COUNT(*) FROM registro_facturacion").fetchone()[0],
        "eventos": conn.execute("SELECT COUNT(*) FROM registro_evento").fetchone()[0],
        "pendientes_envio": pendientes,
        "aviso_envio": (f"Faltan {pendientes} registros por remitir a la AEAT: el envío está apagado."
                        if pendientes else None),  # Orden art. 16.4
        "alarma": _alarma(conn),
    }


def activar(conn: sqlite3.Connection) -> None:
    raise VerifactuNoDisponible(f"{PENDIENTE} {AVISO}")


def datos_sistema(conn: sqlite3.Connection, productor_nombre: str, productor_nif: str, id_sistema: str) -> None:
    """Datos del productor y código del sistema (bloque 6). Los pone el productor al instalar, no el centro."""
    nombre, nif, cod = " ".join(productor_nombre.split()), productor_nif.strip().upper(), id_sistema.strip().upper()
    if not nombre or len(nombre) > 120 or len(nif) != 9 or len(cod) != 2:
        raise DatoNoValido("Hacen falta el nombre del productor (hasta 120), su NIF (9) y el código del sistema (2).")
    conn.execute("UPDATE verifactu_sistema SET productor_nombre = ?, productor_nif = ?, id_sistema = ?",
                 (nombre, nif, cod))


# --- Huecos de la AEAT ----------------------------------------------------------------------------------------------

def cadena_huella(campos: list[tuple[str, str]]) -> str:
    """Documento de la huella, apartado 3: «nombre=valor» unidos por «&», en el orden del art. 13.1, sin espacios al
    principio ni al final de cada valor; si un campo no está, solo «nombre=»."""
    return "&".join(f"{nombre}={(valor or '').strip()}" for nombre, valor in campos)


def huella_oficial(campos: list[tuple[str, str]]) -> str:
    """Huella (Orden art. 13; documento de la huella, apartados 2, 3 y 5): SHA-256 de la cadena en UTF-8, en
    hexadecimal y mayúsculas, 64 caracteres."""
    return hashlib.sha256(cadena_huella(campos).encode("utf-8")).hexdigest().upper()


def url_qr(nif: str, numserie: str, fecha: str, importe: str, verificable: bool, produccion: bool = True) -> str:
    """URL del QR (documento del QR, apartados 4 a 6): cuatro parámetros obligatorios con «URL encoding» en UTF-8.
    `fecha` en DD-MM-AAAA e `importe` con punto decimal. Nunca lleva el parámetro «formato»."""
    for valor in (nif, numserie, fecha, importe):
        if not valor or any(not 32 <= ord(c) <= 126 for c in valor):
            raise DatoNoValido("Los datos del QR solo admiten caracteres ASCII imprimibles (32 a 126).")
    return URL_QR[(verificable, produccion)] + "?" + urlencode(
        {"nif": nif, "numserie": numserie, "fecha": fecha, "importe": importe})


def datos_qr(factura: dict, verificable: bool = False, produccion: bool = True) -> str:
    """URL del QR de una factura (Orden art. 21.2). Mientras no se remita a la AEAT, el sistema es «NO VERI*FACTU»."""
    try:
        campos = dict(campos_qr(factura))
    except (KeyError, TypeError):
        raise DatoNoValido("Faltan datos de la factura para el QR (NIF, número, fecha e importe).") from None
    return url_qr(campos["NIF"], campos["NumSerieFactura"], campos["FechaExpedicionFactura"], campos["ImporteTotal"],
                  verificable, produccion)


def xml_registro(registro: dict) -> str:
    """Fichero XML del registro (Orden arts. 10 y 11) con el espacio de nombres del XSD oficial (hueco «xml»)."""
    raise _hueco("xml")


def firmar(registro: dict) -> str:
    """Firma XAdES enveloped del registro (Orden art. 14) (hueco «firma»)."""
    raise _hueco("firma")


def remitir(lote: list[dict]) -> dict:
    """Envío de un lote al servicio web de la AEAT (Orden art. 16) (hueco «envio»). Además, el envío está apagado."""
    raise _hueco("envio")


# --- Formatos del anexo ---------------------------------------------------------------------------------------------

def _ahora(ahora: datetime | None) -> datetime:
    if ahora is None:
        return datetime.now(HUSO).replace(microsecond=0)
    return (ahora if ahora.tzinfo else ahora.replace(tzinfo=HUSO)).replace(microsecond=0)


def fecha_hora_huso(momento: datetime) -> str:
    """«FechaHoraHusoGenRegistro»: YYYY-MM-DDThh:mm:ssTZD (anexo; ejemplo 2024-01-01T19:20:30+01:00)."""
    return _ahora(momento).isoformat()


def fecha_anexo(iso: str) -> str:
    """Fecha del anexo: dd-mm-yyyy."""
    return f"{iso[8:10]}-{iso[5:7]}-{iso[0:4]}"


def _importe(cent: int) -> str:
    """Decimal (12,2) del anexo, guardado como texto. Cómo se escribe en la huella o en el XML es de la AEAT."""
    return str((Decimal(cent) / 100).quantize(Decimal("0.01")))


def _sistema(conn) -> dict:
    s = conn.execute("SELECT * FROM verifactu_sistema").fetchone()
    if not (s["productor_nombre"] and s["productor_nif"] and s["id_sistema"]):
        raise VerifactuNoDisponible("Faltan los datos del productor del sistema (nombre, NIF y código del sistema):"
                                    " la sociedad productora no está constituida (M-003).")
    return {
        "NombreRazon": s["productor_nombre"], "NIF": s["productor_nif"],
        "NombreSistemaInformatico": s["nombre_sistema"], "IdSistemaInformatico": s["id_sistema"],
        "Version": __version__, "NumeroInstalacion": s["numero_instalacion"],
        "TipoUsoPosibleSoloVerifactu": "N", "TipoUsoPosibleMultiOT": "N",
        # Un centro, una base: un solo obligado (Orden art. 2 no aplica). Lo calcula el sistema, no el usuario.
        "IndicadorMultiplesOT": "N",
    }


# --- Campos de la huella (Orden art. 13.1) -------------------------------------------------------------------------

def campos_huella_alta(r: dict) -> list[tuple[str, str]]:
    """Art. 13.1.a, en su orden: NIF del emisor, número y serie, fecha de expedición, tipo de factura, cuota total,
    importe total, huella del registro anterior y fecha, hora y huso de generación."""
    ant = r["Encadenamiento"].get("RegistroAnterior", {})
    return [("IDEmisorFactura", r["IDFactura"]["IDEmisorFactura"]),
            ("NumSerieFactura", r["IDFactura"]["NumSerieFactura"]),
            ("FechaExpedicionFactura", r["IDFactura"]["FechaExpedicionFactura"]),
            ("TipoFactura", r["TipoFactura"]), ("CuotaTotal", r["CuotaTotal"]), ("ImporteTotal", r["ImporteTotal"]),
            ("Huella", ant.get("Huella", "")), ("FechaHoraHusoGenRegistro", r["FechaHoraHusoGenRegistro"])]


def campos_huella_anulacion(r: dict) -> list[tuple[str, str]]:
    """Art. 13.1.b: NIF del emisor, número y serie, fecha de expedición, huella anterior y fecha de generación."""
    ant = r["Encadenamiento"].get("RegistroAnterior", {})
    return [("IDEmisorFacturaAnulada", r["IDFactura"]["IDEmisorFacturaAnulada"]),
            ("NumSerieFacturaAnulada", r["IDFactura"]["NumSerieFacturaAnulada"]),
            ("FechaExpedicionFacturaAnulada", r["IDFactura"]["FechaExpedicionFacturaAnulada"]),
            ("Huella", ant.get("Huella", "")), ("FechaHoraHusoGenRegistro", r["FechaHoraHusoGenRegistro"])]


def campos_huella_evento(r: dict) -> list[tuple[str, str]]:
    """Art. 13.1.c: productor, sistema, versión, instalación, NIF del obligado, tipo de evento, huella anterior
    y fecha."""
    s, ant = r["SistemaInformatico"], r["Encadenamiento"].get("EventoAnterior", {})
    # Documento de la huella, apartado 3.c: NIF o, si el productor no tiene NIF español, IDOtro/ID.
    return [("NIF", s.get("NIF", "")), ("ID", s.get("IDOtro", {}).get("ID", "")),
            ("IdSistemaInformatico", s["IdSistemaInformatico"]), ("Version", s["Version"]),
            ("NumeroInstalacion", s["NumeroInstalacion"]), ("NIF", r["ObligadoEmision"]["NIF"]),
            ("TipoEvento", r["TipoEvento"]), ("HuellaEvento", ant.get("HuellaEvento", "")),
            ("FechaHoraHusoGenEvento", r["FechaHoraHusoGenEvento"])]


# --- Registros de facturación ---------------------------------------------------------------------------------------

def _ultimo(conn, tabla: str) -> sqlite3.Row | None:
    return conn.execute(f"SELECT * FROM {tabla} ORDER BY id DESC LIMIT 1").fetchone()


def _encadenamiento(ultimo: sqlite3.Row | None) -> tuple[dict, dict]:
    """Bloque «Encadenamiento» y columnas de la tabla (Orden art. 7.a y 7.b)."""
    if ultimo is None:
        return {"PrimerRegistro": "S"}, {"primer_registro": 1, "anterior_id_emisor": None, "anterior_num_serie": None,
                                         "anterior_fecha": None, "anterior_huella": None}
    ant = {"IDEmisorFactura": ultimo["id_emisor"], "NumSerieFactura": ultimo["num_serie_factura"],
           "FechaExpedicionFactura": ultimo["fecha_expedicion"],
           "Huella": ultimo["huella"][:LARGO_HUELLA_ANTERIOR]}
    return {"RegistroAnterior": ant}, {"primer_registro": 0, "anterior_id_emisor": ant["IDEmisorFactura"],
                                       "anterior_num_serie": ant["NumSerieFactura"],
                                       "anterior_fecha": ant["FechaExpedicionFactura"],
                                       "anterior_huella": ant["Huella"]}


def _antes_de_generar(conn, tabla: str, momento: datetime, huella_fn: Huella) -> None:
    """Orden art. 7.i: el último registro está bien encadenado y su hora no pasa de la actual en más de un minuto."""
    ultimo = _ultimo(conn, tabla)
    if ultimo is None:
        return
    if datetime.fromisoformat(ultimo["generado_en"]) > momento + MARGEN:
        raise VerifactuAnomalia("El último registro tiene una hora posterior a la actual: revisa el reloj antes de"
                                " seguir (Orden art. 7.i).")
    anomalias = _verificar(conn, tabla, huella_fn, momento, desde_id=ultimo["id"])
    if anomalias:
        raise VerifactuAnomalia(f"El último registro no está bien encadenado ({anomalias[0]['descripcion']}): no se"
                                " genera ninguno nuevo hasta resolverlo (Orden arts. 6.f y 7.i).")


def _desglose(f: sqlite3.Row, tipos: list[tuple[int, int, int]] | None = None) -> list[dict]:
    """«Desglose» (anexo, bloque 3): lo sujeto al tipo del centro y lo exento por el art. 20 de la Ley del IVA (E1),
    que es el texto de exención del programa. Claves que el asesor fiscal del centro tiene que confirmar."""
    # `tipos`: tipo, base y cuota de cada tipo de IVA, si la factura lleva varios (GT1); sin ellos, el de la factura.
    lineas = []
    if f["rebu"]:
        # K3 (22/12/2026): venta en el régimen de bienes usados. La Orden, anexo, lista L8A (leída en el BOE): «03
        # Operaciones a las que se aplique el régimen especial de bienes usados…». Qué importe van en la base y la cuota
        # (el margen o el total) lo dicen las validaciones de la AEAT, no leídas (hueco `envio`): no se ponen.
        return [{"Impuesto": "01", "ClaveRegimen": "03", "CalificacionOperacion": "S1"}]
    if f["inversion_sp"]:
        # R6 (15/12/2026): factura de obra con inversión del sujeto pasivo (Ley 37/1992, art. 84.Uno.2.º f). La Orden,
        # anexo, lista L9 (leída en el BOE el 15/12/2026): «S2 Operación Sujeta y No exenta - Con Inversión del sujeto
        # pasivo». Si con S2 van o no «TipoImpositivo» y «CuotaRepercutida» lo dicen las validaciones de la AEAT, que
        # no se han leído (hueco `envio`): no se ponen.
        return [{"Impuesto": "01", "ClaveRegimen": "01", "CalificacionOperacion": "S2",
                 "BaseImponibleOimporteNoSujeto": _importe(f["base_cent"])}]
    if f["base_cent"] or f["cuota_cent"] or not f["exento_cent"]:
        lineas += [{"Impuesto": "01", "ClaveRegimen": "01", "CalificacionOperacion": "S1",
                    "TipoImpositivo": _importe(bp), "BaseImponibleOimporteNoSujeto": _importe(base),
                    "CuotaRepercutida": _importe(cuota)}
                   for bp, base, cuota in tipos or [(f["tipo_iva_bp"], f["base_cent"], f["cuota_cent"])]]
    if f["exento_cent"]:
        lineas.append({"Impuesto": "01", "ClaveRegimen": "01", "OperacionExenta": "E1",
                       "BaseImponibleOimporteNoSujeto": _importe(f["exento_cent"])})
    return lineas


def _tipo_factura(conn, f: sqlite3.Row) -> tuple[str, dict]:
    """Lista L2. La rectificativa del programa es total y por diferencias («I», lista L3): R5 si rectifica una
    simplificada; si no, R4 («resto»), que el asesor fiscal tiene que confirmar caso a caso (R1 a R3 dependen del
    motivo legal)."""
    if f["tipo"] == "simplificada":
        return "F2", {}
    if f["tipo"] == "completa":
        return "F1", {}
    orig = conn.execute("SELECT * FROM factura WHERE id = ?", (f["rectifica_id"],)).fetchone()
    extra = {"TipoRectificativa": "I", "FacturasRectificadas": [{"IDFacturaRectificada": {
        "IDEmisorFactura": orig["emisor_nif"], "NumSerieFactura": orig["codigo"],
        "FechaExpedicionFactura": fecha_anexo(orig["fecha"])}}]}
    return ("R5" if orig["tipo"] == "simplificada" else "R4"), extra


def bloque_alta(conn: sqlite3.Connection, factura_id: int, encadenamiento: dict, generado_en: str) -> dict:
    """Bloque 3 «RegistroAlta» sin huella (RRSIF art. 10.1; anexo de la Orden)."""
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la factura {factura_id}.")
    from . import facturacion  # usa este módulo: se importa aquí para no hacer un ciclo
    tipo, extra = _tipo_factura(conn, f)
    descripcion = "; ".join(ln["descripcion"] for ln in conn.execute(
        "SELECT descripcion FROM linea_factura WHERE factura_id = ? ORDER BY id", (factura_id,)))[:500]
    r: dict = {
        "IDVersion": ID_VERSION,
        "IDFactura": {"IDEmisorFactura": f["emisor_nif"], "NumSerieFactura": f["codigo"],
                      "FechaExpedicionFactura": fecha_anexo(f["fecha"])},
        "NombreRazonEmisor": f["emisor_nombre"], "TipoFactura": tipo, **extra,
    }
    if f["ticket_id"]:
        cobro = conn.execute("SELECT fecha FROM ticket WHERE id = ?", (f["ticket_id"],)).fetchone()["fecha"][:10]
        if cobro != f["fecha"]:
            r["FechaOperacion"] = fecha_anexo(cobro)  # RRSIF art. 10.1.e
    trabajo = conn.execute("SELECT fecha_operacion FROM gestion_factura WHERE factura_id = ?", (factura_id,)).fetchone()
    if trabajo and trabajo[0] != f["fecha"]:
        r["FechaOperacion"] = fecha_anexo(trabajo[0])  # GT1: el día en que se terminó el trabajo
    r["DescripcionOperacion"] = descripcion or "Servicios y productos del centro"
    if f["destinatario_nif"]:
        r["Destinatarios"] = [{"IDDestinatario": {"NombreRazon": f["destinatario_nombre"],
                                                  "NIF": f["destinatario_nif"]}}]
    r.update({"Desglose": _desglose(f, facturacion.tipos_iva(conn, f)), "CuotaTotal": _importe(f["cuota_cent"]),
              "ImporteTotal": _importe(f["total_cent"]), "Encadenamiento": encadenamiento,
              "SistemaInformatico": _sistema(conn), "FechaHoraHusoGenRegistro": generado_en,
              "TipoHuella": TIPO_HUELLA})
    return r


def _insertar_registro(conn, tipo: str, factura: sqlite3.Row, bloque: dict, columnas: dict, huella_fn: Huella,
                       campos: list[tuple[str, str]]) -> int:
    bloque["Huella"] = huella_fn(campos)
    fila = {"tipo": tipo, "factura_id": factura["id"], "id_emisor": factura["emisor_nif"],
            "num_serie_factura": factura["codigo"], "fecha_expedicion": fecha_anexo(factura["fecha"]),
            "tipo_factura": bloque.get("TipoFactura"),
            "cuota_total_cent": factura["cuota_cent"] if tipo == "alta" else None,
            "importe_total_cent": factura["total_cent"] if tipo == "alta" else None, **columnas,
            "generado_en": bloque["FechaHoraHusoGenRegistro"], "tipo_huella": TIPO_HUELLA, "huella": bloque["Huella"],
            "contenido": json.dumps(bloque, ensure_ascii=False)}
    rid = conn.execute(f"INSERT INTO registro_facturacion ({', '.join(fila)}) VALUES ({', '.join('?' * len(fila))})",
                       tuple(fila.values())).lastrowid
    conn.execute("INSERT INTO cola_envio_aeat (registro_id) VALUES (?)", (rid,))
    return rid


def generar_alta(conn: sqlite3.Connection, factura_id: int, ahora: datetime | None = None,
                 huella_fn: Huella = huella_oficial) -> int:
    """Registro de alta de una factura (RRSIF art. 9), encadenado y en la cola de envío. Devuelve su id."""
    momento = _ahora(ahora)
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la factura {factura_id}.")
    if conn.execute("SELECT 1 FROM registro_facturacion WHERE factura_id = ? AND tipo = 'alta'",
                    (factura_id,)).fetchone():
        raise DatoNoValido(f"La factura {f['codigo']} ya tiene su registro de alta.")
    _antes_de_generar(conn, "registro_facturacion", momento, huella_fn)
    encad, columnas = _encadenamiento(_ultimo(conn, "registro_facturacion"))
    bloque = bloque_alta(conn, factura_id, encad, fecha_hora_huso(momento))
    return _insertar_registro(conn, "alta", f, bloque, columnas, huella_fn, campos_huella_alta(bloque))


def generar_anulacion(conn: sqlite3.Connection, factura_id: int, ahora: datetime | None = None,
                      huella_fn: Huella = huella_oficial) -> int:
    """Registro de anulación (RRSIF art. 11) de una factura emitida por error, en la misma cadena (Orden art. 7.d)."""
    momento = _ahora(ahora)
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la factura {factura_id}.")
    if not conn.execute("SELECT 1 FROM registro_facturacion WHERE factura_id = ? AND tipo = 'alta'",
                        (factura_id,)).fetchone():
        raise DatoNoValido(f"La factura {f['codigo']} no tiene registro de alta que anular.")
    if conn.execute("SELECT 1 FROM registro_facturacion WHERE factura_id = ? AND tipo = 'anulacion'",
                    (factura_id,)).fetchone():
        raise DatoNoValido(f"El registro de la factura {f['codigo']} ya está anulado.")
    _antes_de_generar(conn, "registro_facturacion", momento, huella_fn)
    encad, columnas = _encadenamiento(_ultimo(conn, "registro_facturacion"))
    bloque = {"IDVersion": ID_VERSION,
              "IDFactura": {"IDEmisorFacturaAnulada": f["emisor_nif"], "NumSerieFacturaAnulada": f["codigo"],
                            "FechaExpedicionFacturaAnulada": fecha_anexo(f["fecha"])},
              "Encadenamiento": encad, "SistemaInformatico": _sistema(conn),
              "FechaHoraHusoGenRegistro": fecha_hora_huso(momento), "TipoHuella": TIPO_HUELLA}
    return _insertar_registro(conn, "anulacion", f, bloque, columnas, huella_fn, campos_huella_anulacion(bloque))


def registrar(conn: sqlite3.Connection, factura_id: int, tipo: str = "alta") -> None:
    """Punto donde cada factura emitida deja su registro encadenado. Con VERI*FACTU apagado no hace nada."""
    if not activo(conn):
        return
    # Inalcanzable mientras la base solo admita verifactu_activo = 0. Con la huella oficial hecha, esto genera.
    (generar_alta if tipo == "alta" else generar_anulacion)(conn, factura_id)


def campos_huella_de(conn: sqlite3.Connection, tabla: str, fila: sqlite3.Row) -> list[tuple[str, str]]:
    bloque = json.loads(fila["contenido"])
    if tabla == "registro_evento":
        return campos_huella_evento(bloque)
    return (campos_huella_alta if fila["tipo"] == "alta" else campos_huella_anulacion)(bloque)


# --- Trazabilidad y comprobación de la cadena (Orden arts. 6 y 7) --------------------------------------------------

def _anomalia(codigo: str, fila: sqlite3.Row) -> dict:
    return {"tipo_anomalia": codigo, "descripcion": ANOMALIAS[codigo], "id": fila["id"]}


def _enlace_ok(tabla: str, anterior: sqlite3.Row, fila: sqlite3.Row) -> tuple[bool, bool]:
    """(datos del anterior coinciden, huella anterior coincide) entre dos registros seguidos."""
    if tabla == "registro_evento":
        datos = (fila["anterior_tipo"], fila["anterior_generado_en"]) == (anterior["tipo_evento"],
                                                                          anterior["generado_en"])
    else:
        datos = (fila["anterior_id_emisor"], fila["anterior_num_serie"], fila["anterior_fecha"]) == (
            anterior["id_emisor"], anterior["num_serie_factura"], anterior["fecha_expedicion"])
    return datos, fila["anterior_huella"] == anterior["huella"][:LARGO_HUELLA_ANTERIOR]


def _columnas_coinciden(tabla: str, fila: sqlite3.Row) -> bool:
    """Las columnas que sirven para encadenar y buscar dicen lo mismo que el bloque guardado."""
    b = json.loads(fila["contenido"])
    if tabla == "registro_evento":
        ant = b["Encadenamiento"].get("EventoAnterior", {})
        esperado = (b["FechaHoraHusoGenEvento"], b["HuellaEvento"], b["TipoEvento"],
                    int(b["Encadenamiento"].get("PrimerEvento") == "S"), ant.get("HuellaEvento"),
                    ant.get("TipoEvento"), ant.get("FechaHoraHusoGenEvento"))
        real = (fila["generado_en"], fila["huella"], fila["tipo_evento"], fila["primer_evento"],
                fila["anterior_huella"], fila["anterior_tipo"], fila["anterior_generado_en"])
        return esperado == real
    ant = b["Encadenamiento"].get("RegistroAnterior", {})
    idf = b["IDFactura"]
    num = idf.get("NumSerieFactura") or idf.get("NumSerieFacturaAnulada")
    esperado = (b["FechaHoraHusoGenRegistro"], b["Huella"], num, int(b["Encadenamiento"].get("PrimerRegistro") == "S"),
                ant.get("Huella"), ant.get("NumSerieFactura"), ant.get("IDEmisorFactura"),
                ant.get("FechaExpedicionFactura"))
    real = (fila["generado_en"], fila["huella"], fila["num_serie_factura"], fila["primer_registro"],
            fila["anterior_huella"], fila["anterior_num_serie"], fila["anterior_id_emisor"], fila["anterior_fecha"])
    return esperado == real


def _verificar(conn, tabla: str, huella_fn: Huella, ahora: datetime, desde_id: int | None = None,
               hasta_id: int | None = None) -> list[dict]:
    primero = "primer_evento" if tabla == "registro_evento" else "primer_registro"
    filas = conn.execute(f"SELECT * FROM {tabla} WHERE id >= ? AND id <= ? ORDER BY id",
                         (desde_id or 0, hasta_id or 2**62)).fetchall()
    if not filas:
        return []
    anterior = conn.execute(f"SELECT * FROM {tabla} WHERE id < ? ORDER BY id DESC LIMIT 1",
                            (filas[0]["id"],)).fetchone()
    anomalias = []
    for fila in filas:
        if huella_fn(campos_huella_de(conn, tabla, fila)) != fila["huella"]:
            anomalias.append(_anomalia("01", fila))
        if not _columnas_coinciden(tabla, fila):
            anomalias.append(_anomalia("03", fila))
        if anterior is None:
            if not fila[primero]:
                anomalias.append(_anomalia("04", fila))
        elif fila[primero]:
            anomalias.append(_anomalia("06", fila))
        else:
            datos_ok, huella_ok = _enlace_ok(tabla, anterior, fila)
            if not huella_ok:
                anomalias.append(_anomalia("08", fila))
            if not datos_ok:
                anomalias.append(_anomalia("06", fila))
            if datetime.fromisoformat(fila["generado_en"]) < datetime.fromisoformat(anterior["generado_en"]):
                anomalias.append(_anomalia("11", fila))
        if datetime.fromisoformat(fila["generado_en"]) > ahora + MARGEN:
            anomalias.append(_anomalia("13", fila))
        anterior = fila
    return anomalias


def verificar_cadena(conn: sqlite3.Connection, huella_fn: Huella = huella_oficial, ahora: datetime | None = None,
                     desde_id: int | None = None, hasta_id: int | None = None,
                     tabla: str = "registro_facturacion") -> list[dict]:
    """Comprueba toda o parte de la cadena (Orden arts. 6.b, 6.e y 7.h). Devuelve las anomalías (lista L1E)."""
    if tabla not in ("registro_facturacion", "registro_evento"):
        raise DatoNoValido("Cadena desconocida.")
    return _verificar(conn, tabla, huella_fn, _ahora(ahora), desde_id, hasta_id)


def comprobar(conn: sqlite3.Connection, huella_fn: Huella = huella_oficial, ahora: datetime | None = None,
              tabla: str = "registro_facturacion") -> list[dict]:
    """Lanza la detección de anomalías y deja sus eventos (L2E 03/04 o 05/06). Si hay anomalías, la alarma sigue
    encendida hasta que otra comprobación salga limpia (Orden art. 6.f)."""
    momento = _ahora(ahora)
    anomalias = verificar_cadena(conn, huella_fn, momento, tabla=tabla)
    n = conn.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]
    de_facturas = tabla == "registro_facturacion"
    suf, reg = ("RegFacturacion", "Facturacion") if de_facturas else ("RegEvento", "Evento")
    proceso: dict = {f"RealizadoProcesoSobreIntegridadHuellas{suf}": "S",
                     f"NumeroDeRegistros{reg}ProcesadosSobreIntegridadHuellas": n,
                     f"RealizadoProcesoSobreIntegridadFirmas{suf}": "N",  # sin firma: hueco «firma»
                     f"RealizadoProcesoSobreTrazabilidadCadena{suf}": "S",
                     f"NumeroDeRegistros{reg}ProcesadosSobreTrazabilidadCadena": n,
                     f"RealizadoProcesoSobreTrazabilidadFechas{suf}": "S",
                     f"NumeroDeRegistros{reg}ProcesadosSobreTrazabilidadFechas": n}
    # Sin comprobar antes: si la cadena está rota, el evento que lo cuenta tiene que poder escribirse.
    evento(conn, "03" if de_facturas else "05", {f"LanzamientoProcesoDeteccionAnomalias{suf}": proceso}, momento,
           huella_fn, comprobar_antes=False)
    for a in anomalias:
        fila = conn.execute(f"SELECT * FROM {tabla} WHERE id = ?", (a["id"],)).fetchone()
        if de_facturas:
            anomalo = {"IDEmisorFactura": fila["id_emisor"], "NumSerieFactura": fila["num_serie_factura"],
                       "FechaExpedicionFactura": fila["fecha_expedicion"]}
            datos = {"DeteccionAnomaliasRegFacturacion": {"TipoAnomalia": a["tipo_anomalia"],
                                                          "RegistroFacturacionAnomalo": anomalo}}
        else:
            datos = {"DeteccionAnomaliasRegEvento": {"TipoAnomalia": a["tipo_anomalia"], "RegEventoAnomalo":
                     {"TipoEvento": fila["tipo_evento"], "FechaHoraHusoEvento": fila["generado_en"],
                      "HuellaEvento": fila["huella"][:LARGO_HUELLA_ANTERIOR]}}}
        evento(conn, "04" if de_facturas else "06", datos, momento, huella_fn, comprobar_antes=False)
    return anomalias


def navegar(conn: sqlite3.Connection, registro_id: int, ahora: datetime | None = None) -> dict:
    """Desde un registro, el anterior y el siguiente, diciendo si el enlace de huella y el orden de fechas son
    correctos entre sí y con la hora actual (Orden art. 7.h)."""
    momento = _ahora(ahora)
    fila = conn.execute("SELECT * FROM registro_facturacion WHERE id = ?", (registro_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el registro {registro_id}.")

    def salto(a: sqlite3.Row | None, b: sqlite3.Row | None) -> dict | None:
        if a is None or b is None:
            return None
        datos_ok, huella_ok = _enlace_ok("registro_facturacion", a, b)
        fa, fb = datetime.fromisoformat(a["generado_en"]), datetime.fromisoformat(b["generado_en"])
        return {"id": (b if b["id"] != fila["id"] else a)["id"], "huella_ok": huella_ok and datos_ok,
                "fechas_ok": fa <= fb and max(fa, fb) <= momento + MARGEN}

    anterior = conn.execute("SELECT * FROM registro_facturacion WHERE id < ? ORDER BY id DESC LIMIT 1",
                            (registro_id,)).fetchone()
    siguiente = conn.execute("SELECT * FROM registro_facturacion WHERE id > ? ORDER BY id LIMIT 1",
                             (registro_id,)).fetchone()
    return {"registro": json.loads(fila["contenido"]), "anterior": salto(anterior, fila),
            "siguiente": salto(fila, siguiente)}


# --- Registro de eventos (Orden art. 9) ---------------------------------------------------------------------------

def evento(conn: sqlite3.Connection, tipo: str, datos_propios: dict | None = None, ahora: datetime | None = None,
           huella_fn: Huella = huella_oficial, otros: str | None = None, comprobar_antes: bool = True) -> int:
    """Genera un registro de evento encadenado (bloque 5). Devuelve su id."""
    if tipo not in EVENTOS:
        raise DatoNoValido(f"Tipo de evento desconocido: «{tipo}».")
    momento = _ahora(ahora)
    if comprobar_antes:
        _antes_de_generar(conn, "registro_evento", momento, huella_fn)
    ultimo = _ultimo(conn, "registro_evento")
    centro = conn.execute("SELECT nombre, nif FROM centro").fetchone()
    if not centro or not (centro["nif"] or "").strip():
        raise DatoNoValido("Falta el NIF del centro.")
    if ultimo is None:
        encad = {"PrimerEvento": "S"}
        cols = {"primer_evento": 1, "anterior_tipo": None, "anterior_generado_en": None, "anterior_huella": None}
    else:
        ant = {"TipoEvento": ultimo["tipo_evento"], "FechaHoraHusoGenEvento": ultimo["generado_en"],
               "HuellaEvento": ultimo["huella"][:LARGO_HUELLA_ANTERIOR]}
        encad = {"EventoAnterior": ant}
        cols = {"primer_evento": 0, "anterior_tipo": ant["TipoEvento"],
                "anterior_generado_en": ant["FechaHoraHusoGenEvento"], "anterior_huella": ant["HuellaEvento"]}
    bloque = {"IDVersion": ID_VERSION, "SistemaInformatico": _sistema(conn),
              "ObligadoEmision": {"NombreRazon": centro["nombre"], "NIF": centro["nif"]},
              "FechaHoraHusoGenEvento": fecha_hora_huso(momento), "TipoEvento": tipo}
    if datos_propios:
        bloque["DatosPropiosEvento"] = datos_propios
    if otros:
        bloque["OtrosDatosEvento"] = otros[:100]
    bloque.update({"Encadenamiento": encad, "TipoHuella": TIPO_HUELLA})
    bloque["HuellaEvento"] = huella_fn(campos_huella_evento(bloque))
    fila = {"tipo_evento": tipo, **cols, "generado_en": bloque["FechaHoraHusoGenEvento"], "tipo_huella": TIPO_HUELLA,
            "huella": bloque["HuellaEvento"], "contenido": json.dumps(bloque, ensure_ascii=False)}
    return conn.execute(f"INSERT INTO registro_evento ({', '.join(fila)}) VALUES ({', '.join('?' * len(fila))})",
                        tuple(fila.values())).lastrowid


def _entre(conn, tabla: str, desde: datetime, hasta: datetime, incluir_desde: bool = True) -> list[sqlite3.Row]:
    """Filas generadas entre dos momentos, comparando fechas y no textos (el huso cambia en verano)."""
    filas = []
    for f in conn.execute(f"SELECT * FROM {tabla} ORDER BY id"):
        g = datetime.fromisoformat(f["generado_en"])
        if (desde <= g if incluir_desde else desde < g) and g <= hasta:
            filas.append(f)
    return filas


def _rango_facturas(conn, desde: datetime, hasta: datetime) -> dict:
    filas = _entre(conn, "registro_facturacion", desde, hasta, incluir_desde=False)
    altas = [f for f in filas if f["tipo"] == "alta"]
    datos: dict = {"NumeroDeRegistrosFacturacionAltaGenerados": len(altas),
                   "SumaCuotaTotalAlta": _importe(sum(f["cuota_total_cent"] for f in altas)),
                   "SumaImporteTotalAlta": _importe(sum(f["importe_total_cent"] for f in altas)),
                   "NumeroDeRegistrosFacturacionAnulacionGenerados": len(filas) - len(altas)}
    for clave, f in (("RegistroFacturacionInicialPeriodo", filas[:1]), ("RegistroFacturacionFinalPeriodo", filas[-1:])):
        if f:
            datos[clave] = {"IDEmisorFactura": f[0]["id_emisor"], "NumSerieFactura": f[0]["num_serie_factura"],
                            "FechaExpedicionFactura": f[0]["fecha_expedicion"], "Huella": f[0]["huella"]}
    return datos


def resumen_si_toca(conn: sqlite3.Connection, ahora: datetime | None = None, huella_fn: Huella = huella_oficial,
                    al_cerrar: bool = False) -> int | None:
    """Orden art. 9.2: un registro resumen por cada 6 horas de funcionamiento, aunque no haya pasado nada, y otro al
    cerrar. Devuelve su id, o None si aún no toca."""
    momento = _ahora(ahora)
    ref = conn.execute("SELECT generado_en FROM registro_evento WHERE tipo_evento = '10' ORDER BY id DESC LIMIT 1"
                       ).fetchone() or conn.execute("SELECT generado_en FROM registro_evento ORDER BY id LIMIT 1"
                                                    ).fetchone()
    if ref is None:
        return None  # sin funcionamiento todavía (falta el evento de inicio)
    desde = datetime.fromisoformat(ref["generado_en"])
    if not al_cerrar and momento - desde < CADA_RESUMEN:
        return None
    tipos = Counter(f["tipo_evento"] for f in _entre(conn, "registro_evento", desde, momento, incluir_desde=False)
                    if f["tipo_evento"] != "10")
    datos: dict = {"TipoEvento": [{"TipoEvento": t, "NumeroDeEventos": n} for t, n in sorted(tipos.items())][:20]}
    datos.update(_rango_facturas(conn, desde, momento))
    return evento(conn, "10", {"ResumenEventos": datos}, momento, huella_fn,
                  otros=None if tipos else "Sin eventos en el periodo")


# --- Conservación y exportación (RRSIF art. 8.2.c; Orden art. 8) ---------------------------------------------------

def exportar(conn: sqlite3.Connection, desde: str, hasta: str, ahora: datetime | None = None,
             huella_fn: Huella = huella_oficial) -> str:
    """Exporta los registros de facturación generados en un periodo (fechas AAAA-MM-DD, ambas incluidas), con su
    evento (L2E 08). Copia fiel de los bloques con los nombres del anexo, en JSON hasta tener el XSD (hueco «xml»).
    Los registros siguen conservados en el programa: no se ofrece dejar de conservarlos."""
    momento = _ahora(ahora)
    if not (len(desde) == len(hasta) == 10 and desde <= hasta):
        raise DatoNoValido("El periodo va de una fecha a otra (AAAA-MM-DD).")
    try:
        ini_dt = _ahora(datetime.fromisoformat(desde))
        fin_dt = _ahora(datetime.fromisoformat(hasta) + timedelta(days=1) - timedelta(seconds=1))
    except ValueError:
        raise DatoNoValido("El periodo va de una fecha a otra (AAAA-MM-DD).") from None
    ini, fin = fecha_hora_huso(ini_dt), fecha_hora_huso(fin_dt)
    filas = _entre(conn, "registro_facturacion", ini_dt, fin_dt)
    registros = [{"RegistroAlta" if f["tipo"] == "alta" else "RegistroAnulacion": json.loads(f["contenido"])}
                 for f in filas]
    altas = [f for f in filas if f["tipo"] == "alta"]
    datos: dict = {"FechaHoraHusoInicioPeriodoExport": ini, "FechaHoraHusoFinPeriodoExport": fin}
    for clave, f in (("RegistroFacturacionInicialPeriodo", filas[:1]), ("RegistroFacturacionFinalPeriodo", filas[-1:])):
        if f:
            datos[clave] = {"IDEmisorFactura": f[0]["id_emisor"], "NumSerieFactura": f[0]["num_serie_factura"],
                            "FechaExpedicionFactura": f[0]["fecha_expedicion"], "Huella": f[0]["huella"]}
    datos.update({"NumeroDeRegistrosFacturacionAltaExportados": len(altas),
                  "SumaCuotaTotalAlta": _importe(sum(f["cuota_total_cent"] for f in altas)),
                  "SumaImporteTotalAlta": _importe(sum(f["importe_total_cent"] for f in altas)),
                  "NumeroDeRegistrosFacturacionAnulacionExportados": len(filas) - len(altas),
                  "RegistrosFacturacionExportadosDejanDeConservarse": "N"})
    evento(conn, "08", {"ExportacionRegFacturacionPeriodo": datos}, momento, huella_fn)
    return json.dumps({"formato": "JSON con los nombres del anexo de la Orden HAC/1177/2024 (provisional hasta el XSD"
                                  " oficial de la AEAT)", "periodo": [ini, fin], "registros": registros},
                      ensure_ascii=False, indent=1)


# --- Cola de envío a la AEAT (Orden art. 16), apagada --------------------------------------------------------------

def siguiente_lote(conn: sqlite3.Connection, ahora: datetime | None = None,
                   ultimo_envio: datetime | None = None) -> list[int]:
    """Registros que saldrían en el siguiente envío según el control de flujo (art. 16.2): cuando pasan «t» segundos
    desde el anterior o se juntan 1.000, lo que llegue antes; en orden de generación (art. 16.4)."""
    momento = _ahora(ahora)
    espera = conn.execute("SELECT espera_segundos FROM verifactu_sistema").fetchone()[0]
    ids = [f[0] for f in conn.execute("SELECT registro_id FROM cola_envio_aeat WHERE estado = 'pendiente'"
                                      " ORDER BY registro_id LIMIT ?", (MAX_REGISTROS_ENVIO,))]
    toca = (ultimo_envio is None or momento - _ahora(ultimo_envio) >= timedelta(seconds=espera)
            or len(ids) >= MAX_REGISTROS_ENVIO)
    return ids if toca else []


def procesar_cola(conn: sqlite3.Connection, ahora: datetime | None = None) -> dict:
    """Con el envío apagado no sale nada: dice cuántos faltan por remitir (art. 16.4)."""
    envio = conn.execute("SELECT envio_activo FROM verifactu_sistema").fetchone()[0]
    pendientes = conn.execute("SELECT COUNT(*) FROM cola_envio_aeat WHERE estado = 'pendiente'").fetchone()[0]
    if not envio:
        return {"enviados": 0, "pendientes": pendientes,
                "motivo": "Envío a la AEAT apagado: falta el servicio web oficial y la declaración responsable."}
    raise _hueco("envio")  # inalcanzable mientras la base solo admita envio_activo = 0


# --- QR (Orden arts. 20 y 21) ---------------------------------------------------------------------------------------

def campos_qr(factura: dict) -> list[tuple[str, str]]:
    """Datos que lleva la URL del QR (Orden art. 21.2.b), con el formato del documento del QR (apartado 6)."""
    return [("NIF", factura["emisor_nif"]), ("NumSerieFactura", factura["codigo"]),
            ("FechaExpedicionFactura", fecha_anexo(factura["fecha"])),
            ("ImporteTotal", _importe(factura["total_cent"]))]
