"""Fit II (F2, FT3): cuotas mensuales de los socios, con su factura y la remesa SEPA de adeudos directos.

**Tarifas y cuotas.** Dirección pone las tarifas («Ilimitada», «2 días por semana»…). Recepción da de alta la cuota
de un socio en una tarifa desde un día; la cuota copia el importe de la tarifa, así que cambiar la tarifa no toca
lo que ya pagan los socios dados de alta. Un socio tiene como mucho una cuota abierta; la baja cierra la cuota el
último día de un mes.

**Mandato SEPA.** Domiciliar exige que el socio haya firmado una orden de domiciliación (mandato) del esquema básico
(CORE): referencia única (máximo 35 caracteres), fecha de firma, titular e IBAN de su cuenta. El IBAN se comprueba
con sus dígitos de control (ISO 13616, módulo 97). Un mandato no se borra: se revoca. Sin mandato vigente no hay
cuota domiciliada.

**Recibos y facturas.** «Generar las cuotas del mes» crea un recibo por cada cuota que vale ese mes, cada uno con
su factura simplificada de la serie C (misma numeración correlativa y sin huecos que el resto de N13). Es
idempotente: lo que ya está generado no se repite.

**Remesa.** Junta los recibos pendientes en un fichero XML de adeudos directos SEPA (mensaje ISO 20022
pain.008.001.02) con la fecha de cargo que elija el centro, separando el primer adeudo de cada mandato (FRST) de los
siguientes (RCUR). El centro lo **descarga** y lo sube él mismo a la banca de su empresa: el programa no se conecta
con ningún banco. Una remesa con la fecha de cargo aún por llegar se puede anular (si no se ha subido al banco) y sus
recibos vuelven a quedar pendientes.

Validación (G2): con el esquema XSD oficial en `docs/fuentes/sepa/` y el validador de D-049 instalado, cada remesa
se valida contra el esquema al prepararla y antes de descargarla (`sepa_esquema.py`). Sin ellos la pantalla dice
«Remesa sin validar con el esquema oficial» y el fichero no se debe subir a un banco de verdad.
"""

from __future__ import annotations

import re
import sqlite3
import unicodedata
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta

from . import facturacion, sepa_esquema
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

NS = "urn:iso:std:iso:20022:tech:xsd:pain.008.001.02"
SERIE = "C"
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre")
# Longitud del IBAN de los países SEPA más habituales en un gimnasio en España; el resto, entre 15 y 34.
LARGO_IBAN = {"ES": 24, "PT": 25, "FR": 27, "DE": 22, "IT": 27, "AD": 24, "GB": 22, "IE": 22, "NL": 18, "BE": 16}
# Repaso del 22/12/2026: la factura de un recibo se puede rectificar (total, en negativo) desde Caja. Un recibo así ya
# no se cobra: ni va a una remesa, ni es deuda.
SIN_RECTIFICAR = "NOT EXISTS (SELECT 1 FROM factura rf WHERE rf.rectifica_id = r.factura_id)"
_REF = re.compile(r"^[A-Za-z0-9+?/:().,' -]{1,35}$")
_BIC = re.compile(r"^[A-Z]{6}[A-Z0-9]{2}([A-Z0-9]{3})?$")


# --- IBAN, identificador de acreedor y texto SEPA ------------------------------------------------------------------


def _numerico(texto: str) -> int:
    """Letras a números (A=10 … Z=35), como piden ISO 13616 y el identificador de acreedor del EPC."""
    return int("".join(str(int(c, 36)) for c in texto))


def normaliza_iban(iban: str | None) -> str:
    return re.sub(r"[\s-]", "", iban or "").upper()


def iban_valido(iban: str) -> bool:
    i = normaliza_iban(iban)
    if not re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}", i):
        return False
    if len(i) != LARGO_IBAN.get(i[:2], len(i)):
        return False
    return _numerico(i[4:] + i[:4]) % 97 == 1


def valida_iban(iban: str) -> str:
    i = normaliza_iban(iban)
    if not iban_valido(i):
        raise DatoNoValido("El IBAN no es correcto: revisa que esté completo y sin errores (los dígitos de control"
                           " no cuadran).")
    return i


def iban_con_control(pais: str, bban: str) -> str:
    """Pone los dígitos de control a un número de cuenta (BBAN). Lo usan la demo y las pruebas."""
    control = 98 - _numerico(bban + pais + "00") % 97
    return f"{pais}{control:02d}{bban}"


def iban_oculto(iban: str) -> str:
    i = normaliza_iban(iban)
    return f"{i[:4]} •••• {i[-4:]}" if len(i) > 8 else i


def iban_agrupado(iban: str) -> str:
    i = normaliza_iban(iban)
    return " ".join(i[k:k + 4] for k in range(0, len(i), 4))


def identificador_acreedor(nif: str, pais: str = "ES", sufijo: str = "000") -> str:
    """Identificador de acreedor SEPA: país, dos dígitos de control (módulo 97 sobre el NIF y el país, sin el
    sufijo), sufijo comercial de tres caracteres y el NIF. El definitivo lo confirma el banco del centro."""
    nif = re.sub(r"[^A-Z0-9]", "", (nif or "").upper())
    if not nif:
        raise DatoNoValido("Falta el NIF del centro para calcular el identificador de acreedor.")
    control = 98 - _numerico(nif + pais + "00") % 97
    return f"{pais}{control:02d}{sufijo}{nif}"


def identificador_valido(ident: str) -> bool:
    i = re.sub(r"\s", "", ident or "").upper()
    if not re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{3}[A-Z0-9]{1,28}", i):
        return False
    return _numerico(i[7:] + i[:2] + i[2:4]) % 97 == 1


def texto_sepa(texto: str | None, maximo: int) -> str:
    """Texto con el juego de caracteres básico de SEPA: sin tildes ni eñes y solo letras, cifras y / - ? : ( ) . , ' +
    y espacio; lo demás pasa a espacio. Recortado al máximo de cada campo."""
    t = unicodedata.normalize("NFKD", texto or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^A-Za-z0-9/\-?:().,'+ ]", " ", t)
    return " ".join(t.split())[:maximo].strip()


def _importe(cent: int) -> str:
    return f"{cent // 100}.{cent % 100:02d}"


def nombre_mes(periodo: str) -> str:
    anio, mes = periodo.split("-")
    return f"{MESES[int(mes) - 1]} de {anio}"


def _periodo(periodo: str) -> tuple[date, date]:
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", periodo or ""):  # se compara como texto: «2027-3» no serviría
            raise ValueError
        anio, mes = (int(x) for x in periodo.split("-"))
        primero = date(anio, mes, 1)
    except ValueError:
        raise DatoNoValido("El mes va como 2027-01.") from None
    ultimo = (primero.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    return primero, ultimo


def _dia(texto: str, campo: str) -> date:
    try:
        return date.fromisoformat((texto or "")[:10])
    except ValueError:
        raise DatoNoValido(f"{campo}: la fecha no es válida.") from None


def _persona(conn, persona_id: int) -> None:
    if not conn.execute("SELECT 1 FROM persona WHERE id = ? AND activa = 1", (persona_id,)).fetchone():
        raise NoEncontrado("La persona no existe o está dada de baja.")


def _cliente(conn, cliente_id: int) -> sqlite3.Row:
    c = conn.execute("SELECT id, nombre, apellidos FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
    if not c:
        raise NoEncontrado(f"No existe el socio {cliente_id}.")
    return c


# --- Acreedor (datos del centro) ----------------------------------------------------------------------------------


def acreedor(conn: sqlite3.Connection) -> dict:
    fila = conn.execute("SELECT * FROM sepa_acreedor").fetchone()
    nif = conn.execute("SELECT nif FROM centro").fetchone()["nif"]
    sugerido = None
    if nif:
        try:
            sugerido = identificador_acreedor(nif)
        except DatoNoValido:
            sugerido = None
    if not fila:
        return {"configurado": False, "sugerido": sugerido}
    return {"configurado": True, "identificador": fila["identificador"], "iban": iban_agrupado(fila["iban"]),
            "bic": fila["bic"], "sugerido": sugerido}


def guardar_acreedor(conn: sqlite3.Connection, identificador: str, iban: str, bic: str | None = None) -> None:
    ident = re.sub(r"\s", "", identificador or "").upper()
    if not identificador_valido(ident):
        raise DatoNoValido("El identificador de acreedor no es correcto. Te lo da tu banco al contratar el cobro de"
                           " recibos (empieza por ES, dos cifras, tres caracteres y el NIF del centro).")
    i = valida_iban(iban)
    b = (bic or "").strip().upper() or None
    if b and not _BIC.fullmatch(b):
        raise DatoNoValido("El BIC son 8 u 11 letras y cifras (o déjalo vacío).")
    conn.execute("INSERT INTO sepa_acreedor (id, identificador, iban, bic) VALUES (1, ?, ?, ?) ON CONFLICT (id) DO"
                 " UPDATE SET identificador = excluded.identificador, iban = excluded.iban, bic = excluded.bic",
                 (ident, i, b))


# --- Tarifas ------------------------------------------------------------------------------------------------------


def tarifas(conn: sqlite3.Connection, todas: bool = False) -> list[dict]:
    sql = ("SELECT t.id, t.nombre, t.importe_cent, t.activa, (SELECT COUNT(*) FROM cuota c WHERE c.tarifa_id = t.id"
           " AND c.hasta IS NULL) AS socios FROM tarifa t")
    sql += "" if todas else " WHERE t.activa = 1"
    return [dict(f) for f in conn.execute(sql + " ORDER BY t.importe_cent, t.nombre")]


def crear_tarifa(conn: sqlite3.Connection, nombre: str, importe_cent: int) -> int:
    nombre = " ".join((nombre or "").split())
    if not 1 <= len(nombre) <= 60:
        raise DatoNoValido("El nombre de la tarifa: entre 1 y 60 letras.")
    if not 1 <= importe_cent <= 100000:
        raise DatoNoValido("La cuota va de 0,01 € a 1.000 € al mes.")
    if conn.execute("SELECT 1 FROM tarifa WHERE nombre = ?", (nombre,)).fetchone():
        raise DatoNoValido(f"Ya hay una tarifa «{nombre}».")
    return conn.execute("INSERT INTO tarifa (nombre, importe_cent) VALUES (?, ?)", (nombre, importe_cent)).lastrowid


def cambiar_tarifa(conn: sqlite3.Connection, tarifa_id: int, importe_cent: int | None = None,
                   activa: bool | None = None) -> None:
    """El importe nuevo vale para las altas de ahora en adelante; los socios ya dados de alta siguen con el suyo."""
    if not conn.execute("SELECT 1 FROM tarifa WHERE id = ?", (tarifa_id,)).fetchone():
        raise NoEncontrado("No existe esa tarifa.")
    if importe_cent is not None:
        if not 1 <= importe_cent <= 100000:
            raise DatoNoValido("La cuota va de 0,01 € a 1.000 € al mes.")
        conn.execute("UPDATE tarifa SET importe_cent = ? WHERE id = ?", (importe_cent, tarifa_id))
    if activa is not None:
        conn.execute("UPDATE tarifa SET activa = ? WHERE id = ?", (int(activa), tarifa_id))


# --- Mandatos -----------------------------------------------------------------------------------------------------


def _mandato_vigente(conn, cliente_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM mandato WHERE cliente_id = ? AND revocado_en IS NULL",
                        (cliente_id,)).fetchone()


def crear_mandato(conn: sqlite3.Connection, cliente_id: int, titular: str, iban: str, fecha_firma: str,
                  persona_id: int, hoy: date, referencia: str | None = None, bic: str | None = None) -> dict:
    """Apunta el mandato que el socio ha firmado en papel o en la tablet. La referencia, si no la trae, se genera
    (FIT + socio + número de mandato). Los recibos pendientes que se quedaron con un mandato revocado pasan a este: si
    no, no entrarían en ninguna remesa. Devuelve la referencia y cuántos son."""
    _cliente(conn, cliente_id)
    _persona(conn, persona_id)
    titular = " ".join((titular or "").split())
    if not 2 <= len(titular) <= 70:
        raise DatoNoValido("El titular de la cuenta: entre 2 y 70 letras.")
    i = valida_iban(iban)
    firma = _dia(fecha_firma, "Fecha de firma")
    if firma > hoy:
        raise DatoNoValido("La fecha de firma no puede ser posterior a hoy.")
    b = (bic or "").strip().upper() or None
    if b and not _BIC.fullmatch(b):
        raise DatoNoValido("El BIC son 8 u 11 letras y cifras (o déjalo vacío).")
    with transaccion(conn):
        if _mandato_vigente(conn, cliente_id):
            raise DatoNoValido("Este socio ya tiene un mandato vigente. Para cambiar de cuenta, revócalo primero y"
                               " apunta el nuevo firmado.")
        if referencia:
            referencia = referencia.strip()
            if not _REF.fullmatch(referencia):
                raise DatoNoValido("La referencia del mandato: hasta 35 letras, cifras y signos básicos, sin tildes.")
        else:
            n = conn.execute("SELECT COUNT(*) FROM mandato WHERE cliente_id = ?", (cliente_id,)).fetchone()[0] + 1
            referencia = f"FIT{cliente_id:06d}-{n:02d}"
        if conn.execute("SELECT 1 FROM mandato WHERE referencia = ?", (referencia,)).fetchone():
            raise DatoNoValido(f"Ya hay un mandato con la referencia «{referencia}».")
        mandato_id = conn.execute(
            "INSERT INTO mandato (cliente_id, referencia, fecha_firma, titular, iban, bic, creado, creado_por)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (cliente_id, referencia, firma.isoformat(), titular, i, b, datetime.now().isoformat(timespec="seconds"),
             persona_id)).lastrowid
        pasan = conn.execute("UPDATE recibo AS r SET mandato_id = ? WHERE r.cliente_id = ? AND r.estado = 'pendiente'"
                             f" AND {SIN_RECTIFICAR}", (mandato_id, cliente_id)).rowcount  # noqa: S608 (fijo)
    return {"referencia": referencia, "recibos_pendientes": pasan}


def revocar_mandato(conn: sqlite3.Connection, cliente_id: int, persona_id: int, momento: datetime) -> dict:
    """El socio retira la domiciliación. Sus recibos pendientes no entran en ninguna remesa nueva."""
    _persona(conn, persona_id)
    with transaccion(conn):
        m = _mandato_vigente(conn, cliente_id)
        if not m:
            raise DatoNoValido("Este socio no tiene ningún mandato vigente.")
        conn.execute("UPDATE mandato SET revocado_en = ?, revocado_por = ? WHERE id = ?",
                     (momento.isoformat(timespec="seconds"), persona_id, m["id"]))
        pendientes = conn.execute("SELECT COUNT(*) FROM recibo WHERE mandato_id = ? AND estado = 'pendiente'",
                                  (m["id"],)).fetchone()[0]
    return {"recibos_pendientes": pendientes}


# --- Cuotas -------------------------------------------------------------------------------------------------------


def alta_cuota(conn: sqlite3.Connection, cliente_id: int, tarifa_id: int, desde: str, persona_id: int,
               hoy: date, importe_cent: int | None = None, motivo_especial: str | None = None) -> int:
    """Da de alta la cuota con el importe de la tarifa o, con `importe_cent`, a un precio especial (F3, FT4:
    familiar, estudiante, pactado), que lleva siempre el motivo. Quién puede ponerlo lo decide la API (dirección)."""
    _cliente(conn, cliente_id)
    _persona(conn, persona_id)
    d = _dia(desde, "Desde")
    if d < hoy.replace(day=1):  # con el último día del mes pasado se le cobraría ese mes entero por un día
        raise DatoNoValido("La cuota empieza este mes o más adelante.")
    with transaccion(conn):
        t = conn.execute("SELECT * FROM tarifa WHERE id = ? AND activa = 1", (tarifa_id,)).fetchone()
        if not t:
            raise NoEncontrado("Esa tarifa no existe o ya no se ofrece.")
        if not _mandato_vigente(conn, cliente_id):
            raise DatoNoValido("Para domiciliar la cuota, apunta antes el mandato SEPA firmado por el socio.")
        if conn.execute("SELECT 1 FROM cuota WHERE cliente_id = ? AND hasta IS NULL", (cliente_id,)).fetchone():
            raise DatoNoValido("Este socio ya tiene una cuota. Para cambiarle de tarifa, dale de baja la actual a fin"
                               " de mes y da de alta la nueva desde el día 1.")
        otra = conn.execute("SELECT MAX(hasta) FROM cuota WHERE cliente_id = ? AND hasta >= ?",
                            (cliente_id, d.isoformat())).fetchone()[0]
        if otra:  # las dos valdrían el mismo mes y se le cobraría dos veces
            siguiente = date.fromisoformat(otra) + timedelta(days=1)
            raise DatoNoValido(f"Este socio tiene una cuota hasta el {otra[8:10]}/{otra[5:7]}/{otra[:4]}: la nueva"
                               f" empieza el {siguiente:%d/%m/%Y} o después, para no cobrarle dos veces el mismo mes.")
        importe, motivo = t["importe_cent"], None
        if importe_cent is not None and importe_cent != t["importe_cent"]:
            if not 1 <= importe_cent <= 100000:
                raise DatoNoValido("El precio especial va de 0,01 € a 1.000 € al mes.")
            motivo = " ".join((motivo_especial or "").split())
            if not 5 <= len(motivo) <= 120:
                raise DatoNoValido("Di por qué tiene un precio especial (entre 5 y 120 letras): familiar, estudiante…")
            importe = importe_cent
        return conn.execute("INSERT INTO cuota (cliente_id, tarifa_id, importe_cent, desde, creado, creado_por,"
                            " motivo_especial) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (cliente_id, tarifa_id, importe, d.isoformat(),
                             datetime.now().isoformat(timespec="seconds"), persona_id, motivo)).lastrowid


def baja_cuota(conn: sqlite3.Connection, cliente_id: int, ultimo_mes: str, hoy: date) -> dict:
    """Cierra la cuota el último día del mes indicado: ese mes aún se cobra; el siguiente, ya no."""
    _, ultimo = _periodo(ultimo_mes)
    with transaccion(conn):
        c = conn.execute("SELECT * FROM cuota WHERE cliente_id = ? AND hasta IS NULL", (cliente_id,)).fetchone()
        if not c:
            raise DatoNoValido("Este socio no tiene ninguna cuota abierta.")
        if ultimo < hoy.replace(day=1) - timedelta(days=1):
            raise DatoNoValido("La baja es a final de este mes o de uno posterior.")
        if ultimo.isoformat() < c["desde"]:
            raise DatoNoValido("La baja no puede ser antes de que empiece la cuota.")
        generados = conn.execute("SELECT COUNT(*) FROM recibo WHERE cuota_id = ? AND periodo > ?",
                                 (c["id"], ultimo_mes)).fetchone()[0]
        if generados:
            raise DatoNoValido("Ya hay recibos generados después de ese mes: la baja tiene que ser más tarde.")
        conn.execute("UPDATE cuota SET hasta = ? WHERE id = ?", (ultimo.isoformat(), c["id"]))
    return {"hasta": ultimo.isoformat()}


def de_cliente(conn: sqlite3.Connection, cliente_id: int) -> dict:
    """Cuota, mandato y últimos recibos de un socio, para su ficha. El IBAN sale tapado."""
    _cliente(conn, cliente_id)
    c = conn.execute("SELECT c.*, t.nombre AS tarifa, t.importe_cent AS importe_tarifa FROM cuota c"
                     " JOIN tarifa t ON t.id = c.tarifa_id"
                     " WHERE c.cliente_id = ? ORDER BY c.hasta IS NULL DESC, c.desde DESC LIMIT 1",
                     (cliente_id,)).fetchone()
    m = _mandato_vigente(conn, cliente_id)
    recibos = [dict(r) for r in conn.execute(
        "SELECT r.id, r.periodo, r.importe_cent, r.estado, f.codigo AS factura, f.id AS factura_id,"
        " rm.fecha_cobro, r.devuelto_en, r.motivo_devolucion, r.deuda_cobrada_en, r.deuda_forma,"
        f" NOT {SIN_RECTIFICAR} AS rectificado"  # noqa: S608 (fijo)
        " FROM recibo r JOIN factura f ON f.id = r.factura_id LEFT JOIN remesa rm ON rm.id ="
        " r.remesa_id WHERE r.cliente_id = ? ORDER BY r.periodo DESC LIMIT 12", (cliente_id,))]
    return {
        "cuota": None if not c else {
            "id": c["id"], "tarifa": c["tarifa"], "importe_cent": c["importe_cent"], "desde": c["desde"],
            "hasta": c["hasta"], "importe_tarifa_cent": c["importe_tarifa"], "motivo_especial": c["motivo_especial"]},
        "mandato": None if not m else {"referencia": m["referencia"], "fecha_firma": m["fecha_firma"],
                                       "titular": m["titular"], "iban": iban_oculto(m["iban"])},
        "recibos": [{**r, "motivo_texto": MOTIVOS_DEVOLUCION.get(r["motivo_devolucion"])} for r in recibos],
        "debe_cent": _debe(conn, cliente_id),
    }


# --- Recibos del mes ----------------------------------------------------------------------------------------------


def _cuotas_del_mes(conn, periodo: str) -> list[sqlite3.Row]:
    primero, ultimo = _periodo(periodo)
    return conn.execute(
        "SELECT c.*, t.nombre AS tarifa, cl.nombre, cl.apellidos FROM cuota c JOIN tarifa t ON t.id = c.tarifa_id"
        " JOIN cliente cl ON cl.id = c.cliente_id WHERE c.desde <= ? AND (c.hasta IS NULL OR c.hasta >= ?)"
        " ORDER BY cl.nombre, cl.apellidos, c.id", (ultimo.isoformat(), primero.isoformat())).fetchall()


def generar_mes(conn: sqlite3.Connection, periodo: str, persona_id: int, hoy: date) -> dict:
    """Crea el recibo y la factura (serie C) de cada cuota que vale en el mes y aún no los tiene. Las cuotas de
    socios sin mandato vigente se saltan y se devuelven para que recepción lo arregle."""
    primero, _ = _periodo(periodo)
    siguiente = (hoy.replace(day=28) + timedelta(days=4)).replace(day=1)
    if primero > siguiente:
        raise DatoNoValido("Las cuotas se generan como mucho para el mes que viene.")
    _persona(conn, persona_id)
    creados, sin_mandato = [], []
    with transaccion(conn):
        emisor = facturacion._emisor(conn)
        if not conn.execute("SELECT 1 FROM serie WHERE codigo = ?", (SERIE,)).fetchone():
            facturacion.crear_serie(conn, SERIE, "simplificada", "Cuotas mensuales de los socios")
        serie = facturacion._serie(conn, SERIE, "simplificada")
        fecha = hoy.isoformat()
        for c in _cuotas_del_mes(conn, periodo):
            if conn.execute("SELECT 1 FROM recibo WHERE cuota_id = ? AND periodo = ?", (c["id"], periodo)).fetchone():
                continue
            m = _mandato_vigente(conn, c["cliente_id"])
            nombre = f"{c['nombre']} {c['apellidos'] or ''}".strip()
            if not m:
                sin_mandato.append({"cliente_id": c["cliente_id"], "cliente": nombre})
                continue
            anio, numero, codigo = facturacion._numerar(conn, serie, fecha)
            concepto = f"Cuota {c['tarifa']} · {nombre_mes(periodo)}"
            factura_id = facturacion._insertar(conn, {
                "serie": serie, "anio": anio, "numero": numero, "codigo": codigo, "tipo": "simplificada",
                "fecha": fecha, "ticket_id": None, "rectifica_id": None, "motivo": None,
                "emisor_nombre": emisor["nombre"], "emisor_nif": emisor["nif"], "emisor_direccion": emisor["direccion"],
                "cliente_id": c["cliente_id"], "destinatario_nombre": None, "destinatario_nif": None,
                "destinatario_direccion": None, "emitida_por": persona_id,
            }, [(concepto, 1, c["importe_cent"], c["importe_cent"], 0)])
            conn.execute("INSERT INTO recibo (cuota_id, cliente_id, periodo, importe_cent, factura_id, mandato_id,"
                         " creado) VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (c["id"], c["cliente_id"], periodo, c["importe_cent"], factura_id, m["id"],
                          datetime.now().isoformat(timespec="seconds")))
            creados.append({"cliente": nombre, "factura": codigo, "importe_cent": c["importe_cent"]})
    return {"periodo": periodo, "creados": len(creados), "total_cent": sum(x["importe_cent"] for x in creados),
            "facturas": [x["factura"] for x in creados], "sin_mandato": sin_mandato}


def resumen_mes(conn: sqlite3.Connection, periodo: str, hoy: date) -> dict:
    """Lo que ve recepción en «Caja › Cuotas»: los recibos del mes, lo que falta por generar y por remesar."""
    _periodo(periodo)
    recibos = []
    for r in conn.execute(
            "SELECT r.id, r.cliente_id, r.importe_cent, r.estado, r.secuencia, f.codigo AS factura, f.id AS"
            " factura_id, t.nombre AS tarifa, cl.nombre || ' ' || COALESCE(cl.apellidos, '') AS cliente,"
            " rm.fecha_cobro, rm.id AS remesa_id, m.revocado_en, r.motivo_devolucion, r.deuda_cobrada_en,"
            f" c.motivo_especial, NOT {SIN_RECTIFICAR} AS rectificado"  # noqa: S608 (fijo)
            " FROM recibo r JOIN factura f ON f.id = r.factura_id"
            " JOIN cuota c ON c.id = r.cuota_id JOIN tarifa t ON t.id = c.tarifa_id JOIN cliente cl ON cl.id ="
            " r.cliente_id JOIN mandato m ON m.id = r.mandato_id LEFT JOIN remesa rm ON rm.id = r.remesa_id"
            " WHERE r.periodo = ? ORDER BY cl.nombre, cl.apellidos", (periodo,)):
        d = dict(r)
        d["cliente"] = d["cliente"].strip()
        d["cargado"] = d["estado"] == "remesado" and d["fecha_cobro"] <= hoy.isoformat()
        d["rectificado"] = bool(d["rectificado"])
        d["mandato_revocado"] = d.pop("revocado_en") is not None
        recibos.append(d)
    hechos = {r["cliente_id"] for r in recibos}
    faltan, sin_mandato = 0, []
    for c in _cuotas_del_mes(conn, periodo):
        if c["cliente_id"] in hechos and conn.execute("SELECT 1 FROM recibo WHERE cuota_id = ? AND periodo = ?",
                                                      (c["id"], periodo)).fetchone():
            continue
        if _mandato_vigente(conn, c["cliente_id"]):
            faltan += 1
        else:
            sin_mandato.append({"cliente_id": c["cliente_id"], "cliente": f"{c['nombre']} {c['apellidos'] or ''}"
                                .strip()})
    remesables = remesables_todos(conn)
    return {
        "periodo": periodo, "nombre_mes": nombre_mes(periodo), "recibos": recibos, "por_generar": faltan,
        "sin_mandato": sin_mandato,
        "totales": {"recibos": len(recibos), "importe_cent": sum(r["importe_cent"] for r in recibos),
                    "pendientes": sum(1 for r in recibos if r["estado"] == "pendiente"
                                      and not r["rectificado"]),
                    "en_remesa": sum(1 for r in recibos if r["estado"] == "remesado"),
                    "devueltos": sum(1 for r in recibos if r["estado"] == "devuelto")},
        "remesables": {"recibos": len(remesables), "importe_cent": sum(r["importe_cent"] for r in remesables)},
        "socios_con_cuota": conn.execute("SELECT COUNT(*) FROM cuota WHERE hasta IS NULL OR hasta >= ?",
                                         (hoy.isoformat(),)).fetchone()[0],
    }


# --- Remesa SEPA (pain.008.001.02) --------------------------------------------------------------------------------


def remesables_todos(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Recibos pendientes (de cualquier mes) con mandato vigente y la factura sin rectificar: los que entran en la
    próxima remesa."""
    return conn.execute(
        "SELECT r.*, m.referencia, m.fecha_firma, m.titular, m.iban, m.bic, f.codigo AS factura, t.nombre AS tarifa"
        " FROM recibo r JOIN mandato m ON m.id = r.mandato_id JOIN factura f ON f.id = r.factura_id"
        " JOIN cuota c ON c.id = r.cuota_id JOIN tarifa t ON t.id = c.tarifa_id"
        f" WHERE r.estado = 'pendiente' AND m.revocado_en IS NULL AND {SIN_RECTIFICAR}"  # noqa: S608 (fijo)
        " ORDER BY r.periodo, r.id").fetchall()


def _secuencia(conn, mandato_id: int) -> str:
    """FRST si es el primer adeudo de ese mandato en una remesa no anulada; RCUR si ya hubo otro."""
    previo = conn.execute("SELECT 1 FROM recibo r JOIN remesa rm ON rm.id = r.remesa_id WHERE r.mandato_id = ?"
                          " AND rm.anulada_en IS NULL LIMIT 1", (mandato_id,)).fetchone()
    return "RCUR" if previo else "FRST"


def _sub(padre: ET.Element, etiqueta: str, texto: str | None = None, **attrs) -> ET.Element:
    el = ET.SubElement(padre, etiqueta, attrs)
    if texto is not None:
        el.text = texto
    return el


def _agente(padre: ET.Element, etiqueta: str, bic: str | None) -> None:
    fin = _sub(_sub(padre, etiqueta), "FinInstnId")
    if bic:
        _sub(fin, "BIC", bic)
    else:
        _sub(_sub(fin, "Othr"), "Id", "NOTPROVIDED")


def xml_remesa(mensaje_id: str, creada: datetime, fecha_cobro: date, centro: str, acr: sqlite3.Row,
               lineas: list[tuple[str, sqlite3.Row]]) -> str:
    """El fichero pain.008.001.02: cabecera del grupo y un bloque de pago por tipo de secuencia (FRST y RCUR)."""
    doc = ET.Element("Document", {"xmlns": NS})
    raiz = _sub(doc, "CstmrDrctDbtInitn")
    total = sum(r["importe_cent"] for _, r in lineas)
    cab = _sub(raiz, "GrpHdr")
    _sub(cab, "MsgId", mensaje_id)
    _sub(cab, "CreDtTm", creada.strftime("%Y-%m-%dT%H:%M:%S"))
    _sub(cab, "NbOfTxs", str(len(lineas)))
    _sub(cab, "CtrlSum", _importe(total))
    _sub(_sub(cab, "InitgPty"), "Nm", texto_sepa(centro, 70))
    for secuencia in ("FRST", "RCUR"):
        grupo = [r for s, r in lineas if s == secuencia]
        if not grupo:
            continue
        pago = _sub(raiz, "PmtInf")
        _sub(pago, "PmtInfId", f"{mensaje_id}-{secuencia}")
        _sub(pago, "PmtMtd", "DD")
        _sub(pago, "NbOfTxs", str(len(grupo)))
        _sub(pago, "CtrlSum", _importe(sum(r["importe_cent"] for r in grupo)))
        tipo = _sub(pago, "PmtTpInf")
        _sub(_sub(tipo, "SvcLvl"), "Cd", "SEPA")
        _sub(_sub(tipo, "LclInstrm"), "Cd", "CORE")
        _sub(tipo, "SeqTp", secuencia)
        _sub(pago, "ReqdColltnDt", fecha_cobro.isoformat())
        _sub(_sub(pago, "Cdtr"), "Nm", texto_sepa(centro, 70))
        _sub(_sub(_sub(pago, "CdtrAcct"), "Id"), "IBAN", acr["iban"])
        _agente(pago, "CdtrAgt", acr["bic"])
        _sub(pago, "ChrgBr", "SLEV")
        otro = _sub(_sub(_sub(_sub(pago, "CdtrSchmeId"), "Id"), "PrvtId"), "Othr")
        _sub(otro, "Id", acr["identificador"])
        _sub(_sub(otro, "SchmeNm"), "Prtry", "SEPA")
        for r in grupo:
            tx = _sub(pago, "DrctDbtTxInf")
            _sub(_sub(tx, "PmtId"), "EndToEndId", r["factura"])
            _sub(tx, "InstdAmt", _importe(r["importe_cent"]), Ccy="EUR")
            mandato = _sub(_sub(tx, "DrctDbtTx"), "MndtRltdInf")
            _sub(mandato, "MndtId", r["referencia"])
            _sub(mandato, "DtOfSgntr", r["fecha_firma"])
            _agente(tx, "DbtrAgt", r["bic"])
            _sub(_sub(tx, "Dbtr"), "Nm", texto_sepa(r["titular"], 70))
            _sub(_sub(_sub(tx, "DbtrAcct"), "Id"), "IBAN", r["iban"])
            _sub(_sub(tx, "RmtInf"), "Ustrd",
                 texto_sepa(f"Cuota {r['tarifa']} {nombre_mes(r['periodo'])} factura {r['factura']}", 140))
    ET.indent(doc)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(doc, encoding="unicode") + "\n"


def crear_remesa(conn: sqlite3.Connection, fecha_cobro: str, persona_id: int, momento: datetime) -> dict:
    """Junta todos los recibos pendientes con mandato vigente en una remesa con la fecha de cargo indicada."""
    cobro = _dia(fecha_cobro, "Fecha de cargo")
    if cobro <= momento.date():
        raise DatoNoValido("La fecha de cargo tiene que ser posterior a hoy. Tu banco te dice con cuántos días de"
                           " antelación hay que entregarle la remesa.")
    if cobro > momento.date() + timedelta(days=60):
        raise DatoNoValido("La fecha de cargo, como mucho dentro de 60 días.")
    _persona(conn, persona_id)
    with transaccion(conn):
        acr = conn.execute("SELECT * FROM sepa_acreedor").fetchone()
        if not acr:
            raise DatoNoValido("Faltan los datos del centro para cobrar recibos: identificador de acreedor e IBAN"
                               " (Caja › Cuotas, los pone dirección).")
        recibos = remesables_todos(conn)
        if not recibos:
            raise DatoNoValido("No hay recibos pendientes para remesar. Genera antes las cuotas del mes.")
        centro = conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]
        lineas = []
        primeros: set[int] = set()
        for r in recibos:
            # Un mandato nuevo con dos meses pendientes: el primero va como FRST y el otro como RCUR.
            sec = "RCUR" if r["mandato_id"] in primeros else _secuencia(conn, r["mandato_id"])
            if sec == "FRST":
                primeros.add(r["mandato_id"])
            lineas.append((sec, r))
        total = sum(r["importe_cent"] for r in recibos)
        remesa_id = conn.execute(
            "INSERT INTO remesa (mensaje_id, creada_en, creada_por, fecha_cobro, recibos, total_cent, xml)"
            " VALUES ('pendiente', ?, ?, ?, ?, ?, '')",
            (momento.isoformat(timespec="seconds"), persona_id, cobro.isoformat(), len(recibos), total)).lastrowid
        mensaje_id = f"REM{remesa_id:05d}-{momento:%Y%m%d%H%M%S}"
        xml = xml_remesa(mensaje_id, momento, cobro, centro, acr, lineas)
        validacion = sepa_esquema.validar(xml)
        if validacion.estado == "no_valida":  # con el esquema oficial puesto, una remesa mala no se crea
            raise DatoNoValido(f"{validacion.motivo} No se ha preparado. " + " · ".join(validacion.errores))
        conn.execute("UPDATE remesa SET mensaje_id = ?, xml = ? WHERE id = ?", (mensaje_id, xml, remesa_id))
        for sec, r in lineas:
            conn.execute("UPDATE recibo SET estado = 'remesado', remesa_id = ?, secuencia = ? WHERE id = ?",
                         (remesa_id, sec, r["id"]))
    return {"id": remesa_id, "mensaje_id": mensaje_id, "recibos": len(recibos), "total_cent": total,
            "fecha_cobro": cobro.isoformat(), "nombre": nombre_fichero(remesa_id, cobro.isoformat()),
            "validacion": validacion.estado, "validacion_texto": validacion.motivo}


def nombre_fichero(remesa_id: int, fecha_cobro: str) -> str:
    return f"remesa-{remesa_id:05d}-cargo-{fecha_cobro}.xml"


def remesas(conn: sqlite3.Connection, limite: int = 12) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT rm.id, rm.mensaje_id, rm.creada_en, rm.fecha_cobro, rm.recibos, rm.total_cent, rm.anulada_en,"
        " rm.motivo_anulada, p.nombre AS creada_por FROM remesa rm JOIN persona p ON p.id = rm.creada_por"
        " ORDER BY rm.id DESC LIMIT ?", (limite,))]


def xml_de(conn: sqlite3.Connection, remesa_id: int) -> tuple[str, str]:
    r = conn.execute("SELECT xml, fecha_cobro, anulada_en FROM remesa WHERE id = ?", (remesa_id,)).fetchone()
    if not r:
        raise NoEncontrado("No existe esa remesa.")
    if r["anulada_en"]:
        raise DatoNoValido("Esa remesa está anulada: no la subas al banco.")
    return r["xml"], nombre_fichero(remesa_id, r["fecha_cobro"])


def xml_para_descargar(conn: sqlite3.Connection, remesa_id: int) -> tuple[str, str, sepa_esquema.Resultado]:
    """El fichero de la remesa, validado otra vez justo antes de salir del programa (el esquema puede haberse puesto
    después de prepararla). Si no cumple el esquema oficial, no se descarga."""
    xml, nombre = xml_de(conn, remesa_id)
    v = sepa_esquema.validar(xml)
    if v.estado == "no_valida":
        raise DatoNoValido(f"{v.motivo} No se descarga: anúlala y prepárala otra vez. " + " · ".join(v.errores))
    return xml, nombre, v


def anular_remesa(conn: sqlite3.Connection, remesa_id: int, motivo: str, persona_id: int, momento: datetime) -> dict:
    """Solo antes de la fecha de cargo y si no se ha subido al banco: sus recibos vuelven a quedar pendientes."""
    motivo = " ".join((motivo or "").split())
    if not 5 <= len(motivo) <= 200:
        raise DatoNoValido("Di por qué se anula la remesa (entre 5 y 200 letras).")
    _persona(conn, persona_id)
    with transaccion(conn):
        r = conn.execute("SELECT * FROM remesa WHERE id = ?", (remesa_id,)).fetchone()
        if not r:
            raise NoEncontrado("No existe esa remesa.")
        if r["anulada_en"]:
            raise DatoNoValido("Esa remesa ya está anulada.")
        if r["fecha_cobro"] <= momento.date().isoformat():
            raise DatoNoValido("La fecha de cargo ya ha llegado: si el banco la cobró, los recibos están cobrados."
                               " Las devoluciones se apuntan recibo a recibo.")
        if conn.execute("SELECT 1 FROM recibo WHERE remesa_id = ? AND estado <> 'remesado'", (remesa_id,)).fetchone():
            raise DatoNoValido("Algún recibo de esta remesa ya tiene otro estado: no se puede anular entera.")
        conn.execute("UPDATE remesa SET anulada_en = ?, anulada_por = ?, motivo_anulada = ? WHERE id = ?",
                     (momento.isoformat(timespec="seconds"), persona_id, motivo, remesa_id))
        n = conn.execute("UPDATE recibo SET estado = 'pendiente', remesa_id = NULL, secuencia = NULL WHERE"
                         " remesa_id = ?", (remesa_id,)).rowcount
    return {"recibos": n}


# --- Recibos devueltos (F3, FT4) ----------------------------------------------------------------------------------
# El banco del socio puede devolver un adeudo ya cargado: sin saldo, cuenta cerrada, o porque el socio lo pide a su
# banco (en el esquema básico, hasta ocho semanas después del cargo). El centro se entera por su banco y lo apunta
# aquí, recibo a recibo, con el motivo. El recibo queda «devuelto», la deuda sale en la ficha del socio, en el pase
# de lista y en «Hoy» (con el WhatsApp escrito para avisarle; nada se envía solo), y se cobra en recepción. Cobrarla
# no hace otro ticket ni otra factura (la del mes ya existe): entra en la caja de ese día por su forma de pago.
#
# Motivos: los códigos de devolución (return) y reembolso (refund) de la guía oficial de la EPC «Guidance on reason
# codes for SDD R-transactions», EPC173-14 versión 8.0 (28/11/2024), §3, leída el 09/12/2026 (G2; enlace en
# docs/fuentes/sepa/README.md). Solo los que pueden llegar después del cargo; los de rechazo antes del cargo
# («Reject» solo: FF01, MD02, CNOR, DNOR, ED05) no, porque el recibo no llega a cargarse. Según la guía, en algunos
# países el banco no puede usar AM04 ni AC04 y manda MS03 en su lugar. El texto es nuestro, en palabras del centro.

MOTIVOS_DEVOLUCION = {
    "AM04": "Sin saldo suficiente",
    "MD06": "El socio pidió la devolución a su banco",
    "MS02": "El socio lo rechazó sin dar motivo",
    "MS03": "El banco no da el motivo",
    "AC04": "Cuenta cancelada",
    "AC01": "IBAN incorrecto",
    "AC06": "Cuenta bloqueada",
    "AG01": "La cuenta no admite adeudos",
    "MD01": "Sin mandato o mandato no válido",
    "MD07": "El titular de la cuenta ha fallecido",
    "AM05": "Recibo duplicado",
    "RR04": "Motivo legal del banco",
}
# Con estos motivos el próximo recibo volverá a fallar: hay que pedir otra cuenta o un mandato nuevo.
REVISAR_MANDATO = {"AC01", "AC04", "AC06", "AG01", "MD01", "MD07"}
FORMAS_DEUDA = ("efectivo", "tarjeta", "bizum", "transferencia")


def _recibo(conn, recibo_id: int) -> sqlite3.Row:
    r = conn.execute("SELECT r.*, rm.fecha_cobro, rm.anulada_en AS remesa_anulada FROM recibo r"
                     " LEFT JOIN remesa rm ON rm.id = r.remesa_id WHERE r.id = ?", (recibo_id,)).fetchone()
    if not r:
        raise NoEncontrado("No existe ese recibo.")
    return r


def _debe(conn, cliente_id: int) -> int:
    return conn.execute("SELECT COALESCE(SUM(r.importe_cent), 0) FROM recibo r WHERE r.cliente_id = ? AND r.estado ="
                        f" 'devuelto' AND r.deuda_cobrada_en IS NULL AND {SIN_RECTIFICAR}",  # noqa: S608 (fijo)
                        (cliente_id,)).fetchone()[0]


def marcar_devuelto(conn: sqlite3.Connection, recibo_id: int, motivo: str, persona_id: int, momento: datetime,
                    nota: str | None = None) -> dict:
    """Apunta que el banco devolvió el recibo. Solo un recibo remesado, de una remesa no anulada y con la fecha de
    cargo ya pasada. Devuelve lo que debe ahora el socio y si hay que revisar su mandato."""
    if motivo not in MOTIVOS_DEVOLUCION:
        raise DatoNoValido("Elige el motivo de la devolución que da el banco.")
    nota = " ".join((nota or "").split()) or None
    if nota and len(nota) > 200:
        raise DatoNoValido("La nota va hasta 200 letras.")
    _persona(conn, persona_id)
    with transaccion(conn):
        r = _recibo(conn, recibo_id)
        if r["estado"] == "devuelto":
            raise DatoNoValido("Ese recibo ya está apuntado como devuelto.")
        if r["estado"] != "remesado" or r["remesa_anulada"]:
            raise DatoNoValido("Solo se devuelve un recibo que ha ido al banco en una remesa.")
        if r["fecha_cobro"] > momento.date().isoformat():
            raise DatoNoValido(f"La remesa se carga el {r['fecha_cobro'][8:10]}/{r['fecha_cobro'][5:7]}: hasta"
                               " entonces el banco no puede devolver el recibo. Si hay que quitarlo, anula la remesa.")
        conn.execute("UPDATE recibo SET estado = 'devuelto', devuelto_en = ?, devuelto_por = ?, motivo_devolucion = ?,"
                     " nota_devolucion = ? WHERE id = ?",
                     (momento.isoformat(timespec="seconds"), persona_id, motivo, nota, recibo_id))
        return {"debe_cent": _debe(conn, r["cliente_id"]), "revisar_mandato": motivo in REVISAR_MANDATO}


def deshacer_devolucion(conn: sqlite3.Connection, recibo_id: int, persona_id: int) -> None:
    """Por si se apuntó por error: el recibo vuelve a «cargado». No si la deuda ya se cobró en recepción."""
    _persona(conn, persona_id)
    with transaccion(conn):
        r = _recibo(conn, recibo_id)
        if r["estado"] != "devuelto":
            raise DatoNoValido("Ese recibo no está devuelto.")
        if r["deuda_cobrada_en"]:
            raise DatoNoValido("La deuda de ese recibo ya se cobró en recepción: no se puede deshacer.")
        conn.execute("UPDATE recibo SET estado = 'remesado', devuelto_en = NULL, devuelto_por = NULL,"
                     " motivo_devolucion = NULL, nota_devolucion = NULL WHERE id = ?", (recibo_id,))


def cobrar_deuda(conn: sqlite3.Connection, recibo_id: int, forma: str, persona_id: int, momento: datetime) -> dict:
    """Cobra en recepción un recibo devuelto. Entra en la caja de ese día (si no está cerrada)."""
    from . import caja
    from .errores import CajaCerrada

    if forma not in FORMAS_DEUDA:
        raise DatoNoValido("Elige cómo paga: efectivo, tarjeta, bizum o transferencia.")
    _persona(conn, persona_id)
    with transaccion(conn):
        r = _recibo(conn, recibo_id)
        if r["estado"] != "devuelto":
            raise DatoNoValido("Solo se cobra en recepción un recibo devuelto.")
        if r["deuda_cobrada_en"]:
            raise DatoNoValido("Ese recibo ya está cobrado.")
        if conn.execute("SELECT 1 FROM factura WHERE rectifica_id = ?", (r["factura_id"],)).fetchone():
            raise DatoNoValido("La factura de ese recibo está rectificada: ya no se debe.")
        if caja.caja_cerrada(conn, momento.date().isoformat()):
            raise CajaCerrada("La caja de hoy ya está cerrada: cóbralo mañana.")
        conn.execute("UPDATE recibo SET deuda_cobrada_en = ?, deuda_cobrada_por = ?, deuda_forma = ? WHERE id = ?",
                     (momento.isoformat(timespec="seconds"), persona_id, forma, recibo_id))
        return {"debe_cent": _debe(conn, r["cliente_id"])}


def texto_deuda(nombre: str, periodos: list[str], importe_cent: int, centro: str) -> str:
    """WhatsApp para avisar al socio (lo manda la persona de recepción; nada se envía solo)."""
    meses = " y ".join(nombre_mes(p) for p in periodos)
    euros = f"{importe_cent // 100},{importe_cent % 100:02d}"
    recibo = "el recibo" if len(periodos) == 1 else "los recibos"
    return (f"Hola, {nombre}: el banco nos ha devuelto {recibo} de la cuota de {meses} ({euros}"
            f" €). Puedes pagarlo en recepción la próxima vez que vengas. Si ha cambiado tu cuenta, tráenos la nueva"
            f" y lo arreglamos. Gracias. {centro}")


def deudas(conn: sqlite3.Connection, centro: str) -> list[dict]:
    """Socios con recibos devueltos sin cobrar, con lo que deben y el WhatsApp escrito (para «Hoy» y «Cuotas»)."""
    por_socio: dict[int, dict] = {}
    for r in conn.execute(
            "SELECT r.id, r.cliente_id, r.periodo, r.importe_cent, r.motivo_devolucion, r.devuelto_en, cl.nombre,"
            " cl.apellidos, cl.telefono FROM recibo r JOIN cliente cl ON cl.id = r.cliente_id"
            f" WHERE r.estado = 'devuelto' AND r.deuda_cobrada_en IS NULL AND {SIN_RECTIFICAR}"  # noqa: S608 (fijo)
            " ORDER BY r.devuelto_en, r.periodo"):
        d = por_socio.setdefault(r["cliente_id"], {
            "cliente_id": r["cliente_id"], "cliente": f"{r['nombre']} {r['apellidos'] or ''}".strip(),
            "telefono": r["telefono"], "recibos": [], "debe_cent": 0, "revisar_mandato": False})
        d["recibos"].append({"id": r["id"], "periodo": r["periodo"], "importe_cent": r["importe_cent"],
                             "motivo": r["motivo_devolucion"], "motivo_texto": MOTIVOS_DEVOLUCION.get(
                                 r["motivo_devolucion"], r["motivo_devolucion"]), "devuelto_en": r["devuelto_en"]})
        d["debe_cent"] += r["importe_cent"]
        d["revisar_mandato"] |= r["motivo_devolucion"] in REVISAR_MANDATO
    for d in por_socio.values():
        d["whatsapp"] = texto_deuda(d["cliente"].split(" ")[0], [x["periodo"] for x in d["recibos"]], d["debe_cent"],
                                    centro)
    return sorted(por_socio.values(), key=lambda d: d["recibos"][0]["devuelto_en"])
