"""Importar clientes, servicios, productos, bonos pendientes, citas futuras e historial de ventas desde el CSV o el
Excel de otro programa (C1, N22; citas y ventas en D5).

Tres pasos, sin guardar nada hasta el último: `analizar` lee el archivo y sugiere qué columna va a cada campo
(por el título, sin tildes ni mayúsculas), `vista` dice fila a fila qué entra, qué ya existe y qué tiene un error,
e `importar` da de alta solo las filas buenas en una sola operación y apunta lo creado para poder deshacerlo.

Las **citas** se comprueban con las mismas reglas que dar cita en la agenda (horario, ausencias, solapes de la
persona y de la sala): la vista previa las da de alta de prueba y lo deshace, así que avisa también de dos filas
del archivo que se pisan entre sí. Solo entran las que aún no han pasado.

Los **vehículos** (taller, T2) se enlazan con su dueño como los bonos (nombre y, si lo hay, teléfono): se importan
después de los clientes. Una exportación del programa anterior con el cliente y el coche en la misma fila sirve
para las dos cosas: primero como clientes y luego como vehículos. La matrícula y el bastidor no se repiten; su
formato no se comprueba (no se ha leído la norma de matriculación).

Las **partidas** del banco de precios (reformas, R1) entran con su código, capítulo, descripción, unidad, precio sin
IVA y, si el archivo lo trae, su descompuesto (mano de obra, material, maquinaria y subcontrata), que tiene que sumar
el precio. El código no se repite (sin distinguir mayúsculas). El formato BC3 (FIEBDC-3) no se lee: no se ha leído su
norma (RE15).

Las **ventas** antiguas son solo historial: no son tickets de esta caja, no se facturan ni cuentan en el cierre
ni en los informes (ya se declararon con el programa anterior). Se ven en la ficha de cada cliente.

El lector de Excel es el de `tools/negocio_texto.py` (sin librerías: el `.xlsx` es un ZIP con XML), adaptado para
devolver filas en lugar de una tabla de texto y para convertir las fechas que Excel guarda como número de serie.
"""

from __future__ import annotations

import base64
import binascii
import csv
import io
import math
import re
import sqlite3
import unicodedata
import zipfile
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from xml.etree import ElementTree as ET

from . import agenda, gestion, limpio, stock
from .clientes import _sin_nada, _validar_basicos, crear_cliente, validar_ficha
from .db import transaccion
from .errores import DatoNoValido, ErrorCentro, NoEncontrado

MAX_BYTES = 5 * 1024 * 1024
MAX_FILAS = 20_000
MAX_VISTA = 300  # filas que se devuelven en la vista previa (los errores, todos hasta este tope)
TIPOS = ("clientes", "servicios", "productos", "bonos", "citas", "ventas", "vehiculos", "partidas", "platos",
         "ingredientes")
MAX_ENCIMA = 10  # líneas que puede llevar un listado por encima de los títulos (el nombre del negocio, la fecha…)
DURACION_SIN_DECIR = 30  # una tarifa de papel casi nunca dice cuánto dura cada cosa
# Tipos que solo salen en los sectores que tienen ese módulo.
SOLO_CON_MODULO = {"vehiculos": "vehiculos", "partidas": "obras", "platos": "carta", "ingredientes": "carta"}

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}

# Campos de cada tipo: (clave, etiqueta, obligatorio, títulos de columna que se reconocen solos).
CAMPOS: dict[str, list[tuple[str, str, bool, tuple[str, ...]]]] = {
    "clientes": [
        ("nombre", "Nombre", False, ("nombre", "name", "first name", "nombre de pila")),
        ("apellidos", "Apellidos", False, ("apellidos", "apellido", "primer apellido", "surname", "last name")),
        ("nombre_completo", "Nombre y apellidos juntos", False,
         ("nombre completo", "nombre y apellidos", "cliente", "nombre cliente", "full name", "paciente", "titular",
          "propietario")),
        ("telefono", "Teléfono", False, ("telefono", "movil", "tel", "telefono movil", "telf", "tlf", "celular",
                                         "phone", "mobile", "telefono 1")),
        ("email", "Correo", False, ("email", "e mail", "correo", "correo electronico", "mail")),
        ("fecha_nacimiento", "Fecha de nacimiento", False,
         ("fecha de nacimiento", "fecha nacimiento", "nacimiento", "f nacimiento", "cumpleanos", "birthday", "cumple",
          "f nac",
          "fecha nac")),
        ("acepta_comunicaciones", "Acepta comunicaciones", False,
         ("acepta comunicaciones", "comunicaciones", "publicidad", "acepta publicidad", "newsletter",
          "consentimiento comercial", "marketing")),
        ("avisos", "Alergias o avisos", False, ("alergias", "avisos", "alertas", "aviso")),
        ("notas", "Notas", False, ("notas", "observaciones", "comentarios", "nota")),
        ("fiscal_nif", "NIF (para facturas)", False, ("nif", "dni", "nie", "cif", "nif cif", "dni nie")),
        ("fiscal_direccion", "Dirección (para facturas)", False, ("direccion", "domicilio", "direccion fiscal")),
    ],
    "servicios": [
        ("nombre", "Nombre", True, ("nombre", "servicio", "tratamiento", "descripcion", "concepto",
                                    "trabajo", "operacion")),
        ("duracion", "Duración", True, ("duracion", "duracion min", "minutos", "tiempo", "duracion minutos",
                                          "horas")),
        ("precio", "Precio con IVA", True, ("precio", "pvp", "importe", "tarifa", "precio con iva", "precio iva")),
    ],
    "productos": [
        ("nombre", "Nombre", True, ("nombre", "producto", "articulo", "descripcion", "referencia")),
        ("precio", "Precio de venta con IVA", True, ("precio", "pvp", "precio venta", "importe", "precio con iva")),
        ("stock", "Stock", False, ("stock", "existencias", "unidades", "cantidad", "stock actual")),
        ("stock_minimo", "Stock mínimo", False, ("stock minimo", "minimo", "stock min")),
    ],
    "bonos": [
        ("cliente", "Cliente (nombre y apellidos)", True, ("cliente", "nombre cliente", "nombre", "paciente",
                                                           "nombre y apellidos")),
        ("telefono", "Teléfono del cliente", False, ("telefono", "movil", "telefono cliente", "tel")),
        ("servicio", "Servicio", True, ("servicio", "tratamiento", "bono", "tipo de bono", "concepto")),
        ("sesiones", "Sesiones del bono", False, ("sesiones", "total sesiones", "sesiones totales", "n sesiones")),
        ("usadas", "Sesiones usadas", False, ("usadas", "sesiones usadas", "consumidas", "gastadas", "hechas")),
        ("restantes", "Sesiones que quedan", False, ("restantes", "pendientes", "quedan", "sesiones pendientes",
                                                     "sesiones restantes", "disponibles")),
        ("precio", "Precio pagado", False, ("precio", "importe", "pagado", "pvp")),
        ("vendido", "Fecha de venta", False, ("fecha", "fecha venta", "vendido", "fecha compra", "fecha de venta")),
        ("caduca", "Caduca", False, ("caduca", "caducidad", "vence", "vencimiento", "fecha caducidad")),
        ("anulado", "Anulado", False, ("anulado", "anulada", "cancelado")),
    ],
    "citas": [
        ("cliente", "Cliente (nombre y apellidos)", True, ("cliente", "nombre cliente", "paciente",
                                                           "nombre y apellidos", "nombre", "titular")),
        ("telefono", "Teléfono del cliente", False, ("telefono", "movil", "telefono cliente", "tel")),
        ("servicio", "Servicio", True, ("servicio", "tratamiento", "motivo", "tipo de cita", "concepto")),
        ("fecha", "Día", True, ("dia y hora", "fecha y hora", "fecha", "dia", "fecha cita", "inicio",
                                                "fecha inicio", "start")),
        ("hora", "Hora", False, ("hora", "hora inicio", "hora cita", "hora de inicio")),
        ("profesional", "Profesional", False, ("profesional", "empleado", "empleada", "trabajador", "atiende",
                                               "especialista", "fisioterapeuta", "estilista", "doctor", "doctora",
                                               "terapeuta", "dietista", "psicologo", "psicologa")),
        ("sala", "Sala, cabina o box", False, ("sala", "cabina", "box", "gabinete", "consulta")),
        ("estado", "Estado", False, ("estado", "situacion")),
        ("notas", "Notas", False, ("notas", "observaciones", "comentarios", "nota")),
    ],
    "ventas": [
        ("fecha", "Fecha", True, ("fecha", "dia", "fecha venta", "fecha ticket", "fecha de venta", "fecha factura")),
        ("cliente", "Cliente (nombre y apellidos)", True, ("cliente", "nombre cliente", "paciente",
                                                           "nombre y apellidos", "nombre", "titular")),
        ("telefono", "Teléfono del cliente", False, ("telefono", "movil", "telefono cliente", "tel")),
        ("concepto", "Concepto (servicio o producto)", True, ("concepto", "servicio", "producto", "descripcion",
                                                               "articulo", "tratamiento", "detalle")),
        ("importe", "Importe con IVA", True, ("total", "importe", "importe total", "total con iva", "pvp", "precio")),
        ("profesional", "Profesional", False, ("profesional", "empleado", "empleada", "vendedor", "vendedora",
                                               "atendido por", "trabajador")),
        ("forma_pago", "Forma de pago", False, ("forma de pago", "forma pago", "pago", "metodo de pago", "cobro")),
        ("documento", "Número de ticket o factura", False, ("ticket", "n ticket", "numero ticket", "numero", "factura",
                                                            "n factura", "numero factura", "documento",
                                                            "no ticket", "no factura", "num ticket", "num factura")),
        ("anulado", "Anulado", False, ("anulado", "anulada", "cancelado", "devuelto")),
    ],
    "vehiculos": [
        ("cliente", "Dueño (nombre y apellidos)", True, ("cliente", "propietario", "dueno", "titular",
                                                          "nombre cliente", "nombre y apellidos", "nombre propietario",
                                                          "nombre")),
        ("apellidos", "Apellidos del dueño (si van aparte)", False, ("apellidos", "apellido")),
        ("telefono", "Teléfono del dueño", False, ("telefono", "movil", "telefono cliente", "tel",
                                                   "telefono propietario")),
        ("matricula", "Matrícula", False, ("matricula", "matricula vehiculo", "n matricula", "placa")),
        ("bastidor", "Bastidor", False, ("bastidor", "vin", "n bastidor", "no bastidor", "num bastidor",
                                             "numero de bastidor", "numero bastidor", "chasis")),
        ("marca", "Marca", True, ("marca", "fabricante", "marca vehiculo")),
        ("modelo", "Modelo", True, ("modelo", "modelo vehiculo")),
        ("version", "Versión", False, ("version", "motor", "motorizacion", "acabado")),
        ("combustible", "Combustible", False, ("combustible", "carburante")),
        ("anio", "Año", False, ("ano", "anio", "year", "ano fabricacion")),
        ("color", "Color", False, ("color",)),
        ("km", "Kilómetros", False, ("km", "kms", "kilometros", "kilometraje", "km actuales")),
        ("proxima_itv", "Próxima ITV", False, ("proxima itv", "itv", "fecha itv", "caducidad itv")),
        ("proxima_revision", "Próxima revisión", False, ("proxima revision", "revision", "fecha revision")),
        ("notas", "Notas", False, ("notas", "observaciones", "comentarios", "nota")),
    ],
    "partidas": [
        ("codigo", "Código", True, ("codigo", "cod", "codigo partida", "referencia", "ref", "clave")),
        ("capitulo", "Capítulo", False, ("capitulo", "capitulo partida", "grupo", "familia", "oficio")),
        ("descripcion", "Descripción", True, ("descripcion", "resumen", "texto", "concepto", "partida",
                                              "descripcion partida", "nombre", "trabajo", "servicio")),
        ("unidad", "Unidad", True, ("unidad", "ud", "uds", "unidad de medida", "um", "u m")),
        ("precio", "Precio sin IVA", False, ("precio", "precio unitario", "pu", "precio sin iva", "importe",
                                             "precio ud", "precio por unidad")),
        ("mano_obra", "Mano de obra", False, ("mano de obra", "mo", "m o", "mano obra")),
        ("material", "Material", False, ("material", "materiales", "mat")),
        ("maquinaria", "Maquinaria", False, ("maquinaria", "maq", "medios auxiliares")),
        ("subcontrata", "Subcontrata", False, ("subcontrata", "subcontratas", "subcontratacion")),
    ],
    "platos": [
        ("nombre", "Plato", True, ("nombre", "plato", "descripcion", "producto", "articulo", "concepto", "carta")),
        ("categoria", "Apartado de la carta", False, ("categoria", "apartado", "familia", "seccion", "grupo", "tipo")),
        ("precio", "Precio de carta", False, ("precio", "pvp", "importe", "tarifa", "precio con iva", "racion")),
    ],
    "ingredientes": [
        ("nombre", "Ingrediente", True, ("ingrediente", "materia prima", "genero", "nombre", "producto", "articulo",
                                         "descripcion")),
        ("unidad", "Unidad", False, ("unidad", "ud", "medida", "formato", "unidad de medida")),
    ],
}
TABLA = {"clientes": "cliente", "servicios": "servicio", "productos": "producto", "bonos": "bono", "citas": "cita",
         "ventas": "venta_importada", "vehiculos": "vehiculo", "partidas": "partida", "platos": "plato",
         "ingredientes": "ingrediente"}


def tipos(perfil=None) -> tuple[str, ...]:
    """Lo que se puede importar en este centro (los vehículos, solo en el taller)."""
    if perfil is not None and "carta" in perfil.modulos:  # un bar no lleva aquí clientes, citas ni caja
        return ("platos", "ingredientes")
    if perfil is not None and "presupuestos" in perfil.modulos:  # B1: sin caja no hay productos, bonos ni ventas
        return ("clientes", "servicios", "citas", "partidas")
    return tuple(t for t in TIPOS if t not in SOLO_CON_MODULO
                 or (perfil is not None and SOLO_CON_MODULO[t] in perfil.modulos))


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def normaliza(texto: str) -> str:
    """«Teléfono móvil:» → «telefono movil». Para comparar títulos de columna y nombres."""
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def _digitos(tel: str | None) -> str:
    d = re.sub(r"\D", "", tel or "")
    return d[-9:] if len(d) >= 9 else d


# ---------- leer el archivo ----------

def _col(ref: str) -> tuple[int, int]:
    letras = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letras:
        n = n * 26 + ord(ch) - 64
    return int(ref[len(letras):]) - 1, n - 1


def _xlsx(datos: bytes, hoja: str | None) -> tuple[list[str], str, list[list[str]]]:
    try:
        zf = zipfile.ZipFile(io.BytesIO(datos))
        shared = []
        if "xl/sharedStrings.xml" in zf.namelist():
            for si in ET.fromstring(zf.read("xl/sharedStrings.xml")).findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        destino = {r.get("Id"): r.get("Target") for r in rels.findall("rel:Relationship", NS)}
        hojas = []
        for s in wb.find("m:sheets", NS).findall("m:sheet", NS):
            t = destino.get(s.get(f"{{{NS['r']}}}id"), "").lstrip("/")
            hojas.append((s.get("name"), t if t.startswith("xl/") else "xl/" + t))
        fechas = _estilos_fecha(zf)
        if not hojas:
            raise DatoNoValido("El Excel no tiene hojas.")
        nombres = [n for n, _ in hojas]
        # Sin elegir hoja, la primera que tenga algo: con la primera en blanco no se llegaba a poder elegir otra
        elegida = hoja if hoja in nombres else next(
            (n for n, r in hojas if any(x.text for x in ET.fromstring(zf.read(r)).iter()
                                        if x.tag.endswith(("}v", "}t")))), nombres[0])
        ruta = dict(hojas)[elegida]
        grid: dict[tuple[int, int], str] = {}
        maxr = maxc = -1
        for c in ET.fromstring(zf.read(ruta)).iter(f"{{{NS['m']}}}c"):
            ref, tipo = c.get("r"), c.get("t")
            if not ref:
                continue
            ri, ci = _col(ref)
            v = c.find("m:v", NS)
            if tipo == "s" and v is not None and v.text and v.text.isdigit() and int(v.text) < len(shared):
                val = shared[int(v.text)]
            elif tipo == "inlineStr":
                val = "".join(t.text or "" for t in c.iter(f"{{{NS['m']}}}t"))
            elif v is not None and v.text is not None:
                val = v.text
                if tipo not in ("str", "b", "e"):
                    val = _numero_excel(val, int(c.get("s") or 0) in fechas)
            else:
                continue
            if val == "":
                continue
            grid[(ri, ci)] = val
            maxr, maxc = max(maxr, ri), max(maxc, ci)
            if ri >= MAX_FILAS + 1:
                raise DatoNoValido(f"El archivo pasa de {MAX_FILAS:,} filas: pártelo en varios.".replace(",", "."))
        filas = [[grid.get((r, c), "") for c in range(maxc + 1)] for r in range(maxr + 1)]
        return nombres, elegida, filas
    except (zipfile.BadZipFile, KeyError, ET.ParseError, AttributeError):
        raise DatoNoValido("No se puede leer este Excel. Guárdalo otra vez como .xlsx o como CSV.") from None


def _estilos_fecha(zf: zipfile.ZipFile) -> set[int]:
    """Índices de estilo de celda con formato de fecha (14–22 y los propios con d, m, y)."""
    if "xl/styles.xml" not in zf.namelist():
        return set()
    raiz = ET.fromstring(zf.read("xl/styles.xml"))
    propios = {}
    nf = raiz.find("m:numFmts", NS)
    if nf is not None:
        for f in nf.findall("m:numFmt", NS):
            codigo = re.sub(r'"[^"]*"|\[[^\]]*\]', "", f.get("formatCode", "").lower())
            propios[int(f.get("numFmtId"))] = bool(re.search(r"[dy]", codigo)) and "h" not in codigo.replace("ch", "")
    xfs = raiz.find("m:cellXfs", NS)
    salida = set()
    if xfs is not None:
        for i, xf in enumerate(xfs.findall("m:xf", NS)):
            n = int(xf.get("numFmtId") or 0)
            if 14 <= n <= 17 or n == 22 or propios.get(n):
                salida.add(i)
    return salida


def _numero_excel(v: str, es_fecha: bool) -> str:
    try:
        f = float(v)
    except ValueError:
        return v
    if es_fecha and 1 <= f < 2958466:
        dias, minutos_dia = divmod(round(f * 1440), 1440)  # la hora va en los decimales: 46034,77 son las 18:30
        dia = (date(1899, 12, 30) + timedelta(days=dias)).isoformat()
        return f"{dia} {minutos_dia // 60:02d}:{minutos_dia % 60:02d}" if minutos_dia else dia
    if f == int(f) and abs(f) < 1e15:
        return str(int(f))
    texto = repr(round(f, 6))
    # 24.793 es veinticuatro con setecientos noventa y tres, no veinticuatro mil: con un cero más ya no parece un
    # millar.
    return f"{texto}0" if re.fullmatch(r"-?\d+\.\d{3}", texto) else texto


def _descifra(datos: bytes) -> str:
    """El texto del archivo, lo guarde quien lo guarde. Leído con las letras de otro, «María» entra como «Mar’a»."""
    if datos.startswith((b"\xff\xfe", b"\xfe\xff")):  # «Texto Unicode» de Excel
        return datos.decode("utf-16", errors="replace")
    try:
        return datos.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    if datos.startswith(b"\xef\xbb\xbf"):
        return datos[3:].decode("utf-8", errors="replace")
    # Excel guarda el CSV con las letras de Windows, o con las de Mac si es un Mac. En un archivo de Mac las vocales con
    # tilde son signos que en Windows nadie pone dentro de una palabra («Mar‡», «TelŽfono», «Direcci—n»).
    de_mac = re.search(rb"(?i)[a-z][\x87\x8e\x9c][a-z\s;,]|ci\x97n", datos)
    de_windows = re.search(rb"[\xe1\xe9\xed\xf3\xfa\xf1\xd1\xc1\xc9\xcd\xd3\xda\xfc]", datos)
    return datos.decode("mac_roman" if de_mac and not de_windows else "cp1252", errors="replace")


def _csv(datos: bytes) -> list[list[str]]:
    texto = _descifra(datos)
    try:
        dialecto = csv.Sniffer().sniff(texto[:8000], delimiters=";,\t|")
    except csv.Error:
        class dialecto(csv.excel):  # noqa: N801  (sin tocar csv.excel, que es de todos)
            delimiter = ";" if texto[:2000].count(";") >= texto[:2000].count(",") else ","
    filas = []
    # Del archivo solo se adivina el separador. Las comillas dobladas («dice ""hola""») son siempre una comilla: si no
    # salía ninguna al principio, el resto del archivo perdía texto y las columnas se corrían sin avisar.
    lector = csv.reader(io.StringIO(texto, newline=""), delimiter=dialecto.delimiter, quotechar='"', doublequote=True,
                        skipinitialspace=dialecto.skipinitialspace)
    try:
        for i, fila in enumerate(lector):
            if i > MAX_FILAS:
                raise DatoNoValido(f"El archivo pasa de {MAX_FILAS:,} filas: pártelo en varios.".replace(",", "."))
            filas.append([c.strip() for c in fila])
    except csv.Error:
        raise DatoNoValido("El archivo no se puede leer como CSV: puede tener unas comillas sin cerrar. Guárdalo otra"
                           " vez desde Excel como CSV.") from None
    return filas


def _sin_escape(celda: str) -> str:
    """Quita la comilla que pone una exportación delante de «=», «+», «-» o «@» para que no sea una fórmula."""
    return celda[1:] if celda[:1] == "'" and celda[1:2] in ("=", "+", "-", "@") else celda


def leer(contenido_base64: str, nombre: str, hoja: str | None = None) -> dict:
    """Devuelve {hojas, hoja, filas} con todas las celdas como texto y sin filas vacías."""
    try:
        datos = base64.b64decode(contenido_base64, validate=True)
    except (binascii.Error, ValueError):
        raise DatoNoValido("El archivo no ha llegado bien. Vuelve a elegirlo.") from None
    if not datos:
        raise DatoNoValido("El archivo está vacío.")
    if len(datos) > MAX_BYTES:
        raise DatoNoValido("El archivo pasa de 5 MB: guarda solo las columnas que hacen falta o pártelo en varios.")
    ext = nombre.lower().rsplit(".", 1)[-1] if "." in nombre else ""
    if datos[:2] == b"PK" or ext in ("xlsx", "xlsm"):
        hojas, elegida, filas = _xlsx(datos, hoja)
    elif ext == "xls" or datos[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise DatoNoValido("Es un Excel antiguo (.xls). Ábrelo y guárdalo como .xlsx o como CSV.")
    elif ext in ("csv", "txt", "tsv", "") or b"\x00" not in datos[:2000]:
        hojas, elegida, filas = [], None, _csv(datos)
    else:
        raise DatoNoValido("Solo se leen archivos CSV o Excel (.xlsx).")
    filas = [[_sin_escape(limpio.texto(str(c)).strip()) for c in f] for f in filas if any(str(c).strip() for c in f)]
    if not filas:
        raise DatoNoValido("El archivo no tiene datos.")
    return {"hojas": hojas, "hoja": elegida, "filas": filas}


def sugerir(tipo: str, titulos: list[str]) -> dict[str, int]:
    """Campo → número de columna, por el título. Cada columna va a un solo campo; gana el título exacto."""
    norm = [normaliza(t) for t in titulos]
    sugerido: dict[str, int] = {}
    usadas: set[int] = set()
    for exacto in (True, False):
        for clave, _, _, sinonimos in CAMPOS[tipo]:
            if clave in sugerido:
                continue
            for i, t in enumerate(norm):
                if i in usadas or not t:
                    continue
                if (t in sinonimos) if exacto else any(t.startswith(s + " ") for s in sinonimos):
                    sugerido[clave] = i
                    usadas.add(i)
                    break
    if tipo == "clientes" and "nombre_completo" in sugerido and "nombre" in sugerido:
        sugerido.pop("nombre_completo")  # con «Nombre» y «Apellidos» separados, «Cliente» suele ser otra cosa
    if tipo == "ventas":  # con «Precio» (de una unidad) y «Total», el importe es el total
        total = next((i for i, t in enumerate(norm) if t == "total" or t.startswith("total ")), None)
        if total is not None and sugerido.get("importe") != total and total not in sugerido.values():
            sugerido["importe"] = total
    return sugerido


def fila_de_titulos(filas: list[list[str]], perfil=None) -> int:
    """Dónde están los títulos. Muchos listados llevan encima el nombre del negocio, la fecha o el periodo: si una fila
    de las primeras reconoce más columnas que la primera (y al menos dos), los títulos son esos."""
    def cuantas(f: list[str]) -> int:
        return max(len(sugerir(t, f)) for t in tipos(perfil))

    notas = [cuantas(f) for f in filas[:MAX_ENCIMA]]
    mejor = max(notas)
    return notas.index(mejor) if mejor >= 2 else 0


def adivina_tarifa(filas: list[list[str]], perfil=None) -> tuple[str, dict[str, int]] | None:
    """Una lista de precios sin títulos («Corte | 25 € | 45'»), como la que cuelga en la pared: qué columna es cada
    cosa, por lo que lleva dentro. None si no parece una lista de precios."""
    tipo = next((t for t in ("platos", "servicios") if t in tipos(perfil)), None)
    if tipo is None:
        return None

    def parecen(i: int, como) -> int:
        return sum(1 for f in filas if i < len(f) and re.search(como, f[i].strip()))

    ancho = max(len(f) for f in filas)
    precio = r"(?i)^(desde |a partir de )?\d+([.,]\d{1,2})?\s*(€|eur|euros)?$|\d\s*€"
    dinero = [parecen(i, precio) for i in range(ancho)]
    dura = [parecen(i, r"(?i)^\d+\s*('|m|min|minutos|h|horas?|h ?\d+( ?m(in)?)?)\.?$") for i in range(ancho)]
    letras = [parecen(i, r"^[^\d]*[A-Za-zÁ-ú]{3}") for i in range(ancho)]
    nombre, precio = letras.index(max(letras)), dinero.index(max(dinero))
    if nombre == precio or dinero[precio] < max(2, len(filas) / 2) or letras[nombre] < 2:
        return None
    columnas = {"nombre": nombre, "precio": precio}
    if tipo == "servicios" and max(dura) >= 2 and dura.index(max(dura)) not in (nombre, precio):
        columnas["duracion"] = dura.index(max(dura))
    return tipo, columnas


def campos(tipo: str, perfil=None) -> list[dict]:
    lista = [{"clave": c, "etiqueta": e, "obligatorio": o and not _sin_codigo(tipo, c, perfil)}
             for c, e, o, _ in CAMPOS[tipo]]
    if tipo == "clientes" and perfil is not None:
        lista += [{"clave": "ficha." + c.clave, "etiqueta": c.etiqueta, "obligatorio": False}
                  for c in perfil.campos_ficha]
    if tipo == "citas" and _con_animales(perfil):
        lista.append({"clave": "animal", "etiqueta": "Animal (nombre)", "obligatorio": False})
    return lista


# Veterinaria: cada cita es de un animal del cliente (repaso del 07/12: la importación las daba sin animal).
TITULOS_ANIMAL = ("animal", "mascota", "nombre animal", "nombre mascota", "nombre del animal", "paciente animal")


def _con_animales(perfil) -> bool:
    return perfil is not None and "animales" in perfil.modulos


def _animal_importado(conn: sqlite3.Connection, cliente_id: int, nombre: str) -> int:
    """El animal de la cita importada: por su nombre entre los de alta del cliente, o el único que tenga."""
    from . import animales

    if not nombre:
        return animales.para_cita(conn, cliente_id, None)
    iguales = [f["id"] for f in conn.execute("SELECT id, nombre FROM animal WHERE cliente_id = ? AND baja IS NULL",
                                             (cliente_id,)) if normaliza(f["nombre"]) == normaliza(nombre)]
    if len(iguales) != 1:
        raise DatoNoValido(f"El cliente no tiene {'un solo' if iguales else 'ningún'} animal de alta que se llame"
                           f" «{nombre}»: dalo de alta en su ficha (o corrige el nombre).")
    return iguales[0]


def analizar(contenido_base64: str, nombre: str, hoja: str | None = None, perfil=None) -> dict:
    leido = leer(contenido_base64, nombre, hoja)
    filas = leido["filas"]
    ancho = max(len(f) for f in filas)
    encima = fila_de_titulos(filas, perfil)
    titulos = filas[encima] + [""] * (ancho - len(filas[encima]))
    disponibles = tipos(perfil)
    sugerencias = {t: sugerir(t, titulos) for t in disponibles}
    if "nombre" in (cli := sugerencias.get("clientes", {})) and "apellidos" not in cli:
        # Una sola columna «Nombre» con «Ana Pérez Ruiz» dentro: son el nombre y los apellidos juntos
        i = cli["nombre"]
        valores = [f[i] for f in filas[encima + 1:] if i < len(f) and f[i].strip()]
        if sum(1 for x in valores if len(x.split()) > 1) * 2 > len(valores):
            cli["nombre_completo"] = cli.pop("nombre")
    for c in (perfil.campos_ficha if perfil is not None else []):
        for i, t in enumerate(titulos):
            if normaliza(t) in (normaliza(c.etiqueta), c.clave.replace("_", " ")) \
                    and i not in sugerencias["clientes"].values():
                sugerencias["clientes"]["ficha." + c.clave] = i
    if _con_animales(perfil):
        for i, t in enumerate(titulos):
            if normaliza(t) in TITULOS_ANIMAL and i not in sugerencias["citas"].values():
                sugerencias["citas"]["animal"] = i
                break
    # El tipo más probable: el que reconoce más columnas (en empate, el primero: clientes).
    probable = max(disponibles, key=lambda t: (len(sugerencias[t]), -TIPOS.index(t)))
    con_titulos = True
    if len(sugerencias[probable]) < 2 and (tarifa := adivina_tarifa(filas, perfil)):
        probable, sugerencias[tarifa[0]] = tarifa
        con_titulos, encima = False, -1
        titulos = [""] * ancho
    return {
        "hojas": leido["hojas"], "hoja": leido["hoja"], "titulos": titulos, "filas": len(filas) - max(encima, 0) - 1,
        "muestra": [f + [""] * (ancho - len(f)) for f in filas[encima + 1:encima + 6]],
        "con_titulos": con_titulos, "tipo_probable": probable, "sugerencias": sugerencias,
        "campos": {t: campos(t, perfil) for t in disponibles},
    }


# ---------- convertir cada celda ----------

MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
MES_EN_LETRA = re.compile(r"(\d{1,2}) (?:de )?(ene(?:ro)?|feb(?:rero)?|mar(?:zo)?|abr(?:il)?|may(?:o)?|jun(?:io)?"
                          r"|jul(?:io)?|ago(?:sto)?|sept?(?:iembre)?|oct(?:ubre)?|nov(?:iembre)?|dic(?:iembre)?)"
                          r" (?:del? )?(\d{4}|\d{2})")


def fecha(texto: str, campo: str, futura: bool = False) -> str | None:
    """Fecha en AAAA-MM-DD. `futura`: puede ser de los años que vienen (una ITV, una cita), así que «27» es 2027."""
    t = (texto or "").strip()
    if not t:
        return None
    if m := MES_EN_LETRA.fullmatch(normaliza(t)):  # «12-mar-88», como lo guarda Excel en español
        t = f"{m.group(1)}/{MESES.index(m.group(2)[:3]) + 1}/{m.group(3)}"
    t = t.split(" ")[0].split("T")[0]
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y", "%Y/%m/%d"):
        try:
            d = datetime.strptime(t, formato).date()
        except ValueError:
            continue
        if formato.endswith("%y") and not futura and d.year > date.today().year:
            d = d.replace(year=d.year - 100)  # 15/03/85 es 1985, no 2085
        return d.isoformat()
    if re.fullmatch(r"\d{4,5}", t) and 20000 < int(t) < 80000:  # número de serie de Excel que llegó como texto
        return (date(1899, 12, 30) + timedelta(days=int(t))).isoformat()
    raise DatoNoValido(f"{campo}: «{texto}» no es una fecha (usa 25/03/1990).")


def punto_decimal(textos: list[str]) -> bool:
    """Si en esa columna el punto son decimales: hay algún «25.50» o «0.350», y ninguno de esos lleva coma."""
    return any("," not in t and re.search(r"\.(\d{1,2}|\d{4,})$|^-?0\.\d", t)
               for t in (re.sub(r"[^\d.,-]", "", x or "") for x in textos))


def con_coma(texto: str) -> str:
    """«1.500» → «1,5000», para las columnas en las que el punto son decimales: así no parece un millar."""
    return re.sub(r"\.(\d{3})(?!\d)", r",\g<1>0", texto) if texto.count(".") == 1 and "," not in texto else texto


def centimos(texto: str, campo: str, maximo: int = 10_000_000) -> int | None:
    t = re.sub(r"(?i)€|euros?|eur|\s", "", texto or "")
    t = re.sub(r"(?<=\d)[.,]-+$", "", t)  # «25.-», como en muchas tarifas
    t = re.sub(r"(?<=\d)['´`’](?=\d{1,2}$)", ",", t)  # «25'50», como se escribe a mano
    if not t:
        return None
    # «12,350» y «0.350» son tarifas con tres decimales: leídas como millares, 35 céntimos pasaban a 350 euros.
    if re.fullmatch(r"-?[1-9]\d{0,2}(\.\d{3})+(,\d+)?", t):  # 1.234,50
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?[1-9]\d{0,2}(,\d{3})+\.\d+|-?[1-9]\d{0,2}(,\d{3}){2,}", t):  # 1,234.50
        t = t.replace(",", "")
    else:
        t = t.replace(",", ".")
    try:
        valor = round(float(t) * 100)
    except (ValueError, OverflowError):
        raise DatoNoValido(f"{campo}: «{texto}» no es un importe (usa 25,50).") from None
    if valor < 0:
        raise DatoNoValido(f"{campo}: no puede ser negativo.")
    if valor > maximo:
        raise DatoNoValido(f"{campo}: «{texto}» es demasiado alto.")
    return valor


def entero(texto: str, campo: str, minimo: int = 0, maximo: int = 100_000) -> int | None:
    t = (texto or "").strip()
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", t):  # 1.200 unidades
        t = t.replace(".", "")
    if not t:
        return None
    t = re.sub(r"(?i)\s*(uds?|unidades|sesiones|ses)\.?$", "", t).replace(",", ".")
    try:
        f = float(t)
    except ValueError:
        raise DatoNoValido(f"{campo}: «{texto}» no es un número.") from None
    if not math.isfinite(f) or f != int(f) or not minimo <= f <= maximo:
        raise DatoNoValido(f"{campo}: tiene que ser un número entero entre {minimo} y {maximo:,}.".replace(",", "."))
    return int(f)


def minutos(texto: str, campo: str = "Duración") -> int | None:
    t = normaliza(texto or "")
    if not t:
        return None
    t = re.sub(r"^hora (?=y )", "1 hora ", t)  # «hora y media»
    t = re.sub(r"\b(?:un[ao]?|(dos)|(tres)) (?=h|m)", lambda m: "2 " if m.group(1) else "3 " if m.group(2) else "1 ", t)
    t = re.sub(r"^tres cuartos( de hora)?$", "45", re.sub(r"^media hora$", "30", re.sub(r"^cuarto de hora$", "15", t)))
    for dicho, son in ((" y media", " 30"), (" y cuarto", " 15"), (" y tres cuartos", " 45")):
        t = re.sub(rf"(?<=h|a|s){dicho}$", son, t)
    if m := re.fullmatch(r"(\d{1,2}) (\d{2})", t) if ":" in (texto or "") else None:  # 1:30
        total = int(m.group(1)) * 60 + int(m.group(2))
    elif m := re.fullmatch(r"(?:(\d+(?: \d+)?) ?(?:h|hora|horas))? ?(?:(\d+) ?(?:m|min|minutos|mins)?)?", t):
        horas = float(m.group(1).replace(" ", ".")) if m.group(1) else 0
        total = round(horas * 60) + (int(m.group(2)) if m.group(2) else 0)
    else:
        total = 0
    if not 5 <= total <= 600:
        raise DatoNoValido(f"{campo}: «{texto}» no es una duración (usa minutos, como 45, o 1 h 30 min).")
    return total


SI = {"si", "s", "yes", "y", "1", "true", "verdadero", "x", "acepta", "ok"}
NO = {"no", "n", "0", "false", "falso", "", "no acepta"}


def si_no(texto: str, campo: str) -> bool:
    t = normaliza(texto or "")
    if t in SI:
        return True
    if t in NO:
        return False
    raise DatoNoValido(f"{campo}: «{texto}» tiene que ser sí o no.")


# ---------- vista previa: qué pasa con cada fila ----------

_DINERO = ("precio", "importe", "mano_obra", "material", "maquinaria", "subcontrata")


def _euros(cent: int) -> str:
    return f"{cent / 100:,.2f} €".translate(str.maketrans(",.", ".,"))


def _celdas(fila: list[str], columnas: dict[str, int]) -> dict[str, str]:
    return {campo: (fila[i].strip() if i < len(fila) else "") for campo, i in columnas.items()}


def _cliente(c: dict[str, str], perfil) -> dict:
    nombre, apellidos = c.get("nombre", ""), c.get("apellidos", "")
    if not nombre and c.get("nombre_completo"):
        completo = c["nombre_completo"]
        if "," in completo:  # «García López, Ana»
            apellidos, nombre = (x.strip() for x in completo.split(",", 1))
        else:
            partes = completo.split()
            # «Mª Carmen Gil» se llama Mª Carmen: con «Mª» de nombre, los mensajes la saludaban así
            n = 2 if len(partes) > 2 and normaliza(partes[0]) in ("ma", "m", "m a") else 1
            nombre, apellidos = " ".join(partes[:n]), " ".join(partes[n:])
    if not nombre:
        raise DatoNoValido("Falta el nombre.")
    email = c.get("email") or None
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise DatoNoValido(f"Correo: «{email}» no es un correo válido.")
    tel = c.get("telefono") or None
    if tel and len(re.sub(r"\D", "", tel)) < 9:
        raise DatoNoValido(f"Teléfono: «{tel}» es demasiado corto.")
    ficha = {}
    por_clave = {x.clave: x for x in (perfil.campos_ficha if perfil is not None else [])}
    for campo, valor in c.items():
        if not campo.startswith("ficha.") or not valor:
            continue
        cf = por_clave.get(campo[6:])
        if cf is None:
            raise DatoNoValido(f"La ficha de este sector no tiene el campo «{campo[6:]}».")
        if cf.tipo == "fecha":
            ficha[cf.clave] = fecha(valor, cf.etiqueta)
        elif cf.tipo == "si_no":
            ficha[cf.clave] = si_no(valor, cf.etiqueta)
        elif cf.tipo == "numero":
            try:
                ficha[cf.clave] = float(valor.replace(",", "."))
            except ValueError:
                raise DatoNoValido(f"{cf.etiqueta}: «{valor}» no es un número.") from None
        elif cf.tipo == "opcion":
            elegida = next((o for o in (cf.opciones or []) if normaliza(o) == normaliza(valor)), None)
            if elegida is None:
                raise DatoNoValido(f"{cf.etiqueta}: «{valor}» no es una de las opciones "
                                   f"({', '.join(cf.opciones or [])}).")
            ficha[cf.clave] = elegida
        else:
            ficha[cf.clave] = valor
    if perfil is not None:
        ficha = validar_ficha(ficha, perfil.campos_ficha)
    # Los mismos topes que la pantalla de la ficha: lo que entrara más largo ya no se podría volver a guardar.
    for campo, etiqueta, tope in (("avisos", "Alergias o avisos", 500), ("notas", "Notas", 2000),
                                  ("telefono", "Teléfono", 30), ("email", "Correo", 120), ("fiscal_nif", "NIF", 20),
                                  ("fiscal_direccion", "Dirección", 200)):
        if len(c.get(campo) or "") > tope:
            raise DatoNoValido(f"{etiqueta}: pasa de {tope:,} caracteres.".replace(",", "."))
    if len(apellidos) > 120:
        raise DatoNoValido("Apellidos: pasan de 120 caracteres.")
    datos = {
        "nombre": nombre[:120], "apellidos": apellidos or None, "telefono": tel, "email": email,
        "fecha_nacimiento": fecha(c.get("fecha_nacimiento", ""), "Fecha de nacimiento"),
        "acepta_comunicaciones": si_no(c.get("acepta_comunicaciones", ""), "Acepta comunicaciones"),
        "avisos": c.get("avisos") or None, "notas": c.get("notas") or None,
        "fiscal_nif": c.get("fiscal_nif") or None, "fiscal_direccion": c.get("fiscal_direccion") or None,
        "ficha": ficha,
    }
    if datos["fecha_nacimiento"] and datos["fecha_nacimiento"] > date.today().isoformat():
        raise DatoNoValido("Fecha de nacimiento: es posterior a hoy.")
    if datos["fiscal_nif"] or datos["fiscal_direccion"]:
        datos["fiscal_nombre"] = " ".join(x for x in (nombre, apellidos) if x)[:120]
    # Lo que la ficha no admite se dice en su fila: al guardar, paraba la importación entera sin decir cuál era.
    _validar_basicos({k: v for k, v in datos.items() if k != "ficha"})
    return datos


def _es_total(fila: list[str]) -> bool:
    """«Total clientes: 154» al final de un listado."""
    llenas = [x for x in fila if x.strip()]
    return len(llenas) <= 2 and bool(llenas) and re.match(r"(?i)(sub)?total(es)?\b", llenas[0].strip()) is not None


# Lo que se escribe para no dejar la casilla en blanco. No es un dato, y dejaba fuera la ficha entera.
SIN_DATO = {"", "no", "no tiene", "no hay", "no consta", "no da", "no facilita", "no sabe", "ninguno", "ninguna", "n a",
            "na", "nc", "ns", "s n", "sn", "x", "xx", "xxx", "pendiente", "desconocido", "falta", "sin datos",
            "sin dato", "sin telefono", "sin movil", "sin correo", "sin email", "sin mail"}
FECHA_VACIA = re.compile(r"0{1,4}[/.-]0{1,2}[/.-]0{1,4}|0?1[/.-]0?1[/.-](1900|0001)|(1900|0001)-01-0[01]|1899-12-3[01]"
                         r"|3[01][/.-]12[/.-]1899")
TELEFONO = re.compile(r"(?:(?:\+|00)?34[\s.-]*)?[6-9](?:[\s.-]*\d){8}(?!\d)")


def _sin_dato(texto: str) -> bool:
    return normaliza(texto) in SIN_DATO


# «Intolerante al amoniaco» o «reacción al tinte» son lo mismo para quien va a dar la cita (R5, 27/12)
HABLA = re.compile(r"(?i)al[eé]rg|intoleran|anafil|reacci[oó]n(?:es)? (?:al?|con|por)\b")


def _habla_de_alergia(notas: str) -> bool:
    """«Sin alergias conocidas» no es una alergia: una alarma falsa enseña a no mirar las de verdad. Si duda, sí."""
    if not re.search(HABLA, notas):
        return False
    if re.search(r"(?i)\b(salvo|excepto|menos|pero|aunque|solo|s[oó]lo)\b", notas):
        return True
    que = r"(?:alergi(?:a|as|co|ca)|intoleran(?:cia|cias|te))"
    que = rf"{que}(?: (?:ni|o|y|e) (?:es |tiene )?{que})?"
    niega = re.compile(r"(?:(?:sin|no|ninguna|niega|no (?:tiene|hay|refiere|consta|constan|presenta)|no es)"
                       rf"(?: ninguna| ningun tipo de)? {que}(?: conocidas?| a nada| alguna)?"
                       rf"|{que} (?:no|ninguna|ningunas|no tiene|ninguna conocida|no conocidas?|no constan?))")
    trozos = [normaliza(x) for x in re.split(r"[.;,\n·]", notas) if re.search(HABLA, x)]
    return not all(niega.fullmatch(x) for x in trozos)


def _arregla_cliente(c: dict[str, str]) -> tuple[dict[str, str], str | None]:
    """Lo que en una libreta es normal y aquí dejaba fuera la ficha entera: dos teléfonos en la misma casilla, un
    cumpleaños sin año, «no tiene» en el correo. No se pierde nada: lo que no cabe en su sitio va a las notas, y se
    avisa."""
    c, a_notas = dict(c), []
    for campo in ("telefono", "email", "fecha_nacimiento", "fiscal_nif", "fiscal_direccion"):
        if c.get(campo) and _sin_dato(c[campo]):
            c[campo] = ""
    tel = re.sub(r"^(\d{9,})\.0$", r"\1", c.get("telefono", ""))  # un teléfono que pasó por una hoja de cálculo
    if re.fullmatch(r"\d[.,]?\d*[eE]\+?\d+", tel):  # «6,11E+08»: Excel ha guardado la cuenta, y no el teléfono
        cifras, ceros = re.split(r"[eE]\+?", tel)
        entero_, _, resto = cifras.replace(",", ".").partition(".")
        if len(resto) == int(ceros):  # están todas
            tel = entero_ + resto
        else:
            tel, _ = "", a_notas.append(f"Teléfono sin todas sus cifras (así venía en el archivo): {tel}")
    if tel and re.fullmatch(r"(\d)\1{5,}", re.sub(r"\D", "", tel)):  # 000000000 o 999999999: relleno
        tel, _ = "", a_notas.append(f"Teléfono: {tel}")
    if tel:
        c["telefono"] = tel
    elif "telefono" in c:
        c["telefono"] = ""
    trozos = [x.strip() for x in re.split(r"[/;,\n]|\s+[yo-]\s+", tel) if x.strip()]
    if not (len(trozos) > 1 and all(len(re.sub(r"\D", "", x)) >= 9 for x in trozos)):
        trozos = [x.strip() for x in TELEFONO.findall(tel)]  # «611… 622…», «611… (madre) 622… (hija)»
        if (len(trozos) == 1 and len(tel) > 30) or (len(trozos) > 1 and re.search(r"[^\W\d_]{2}", tel)):
            a_notas.append(f"Teléfono: {' '.join(tel.split())}")  # con lo que dice de cada uno
            c["telefono"], trozos = next((x for x in trozos if re.sub(r"\D", "", x)[-9] in "67"), trozos[0]), []
    if len(trozos) > 1:
        movil = next((x for x in trozos if re.sub(r"\D", "", x)[-9:][0] in "67"), trozos[0])
        c["telefono"] = movil
        a_notas.append("Otro teléfono: " + ", ".join(x for x in trozos if x != movil))
    correos = [x for x in re.split(r"[\s;,/]+", c.get("email", "")) if x]
    if len(correos) > 1 and all("@" in x for x in correos):
        c["email"] = correos[0]
        a_notas.append("Otro correo: " + ", ".join(correos[1:]))
    nacio = c.get("fecha_nacimiento", "").strip()
    if FECHA_VACIA.fullmatch(nacio.split(" ")[0]):  # la fecha que ponen otros programas cuando no la saben
        nacio = c["fecha_nacimiento"] = ""
    if nacio:
        try:
            fecha(nacio, "Fecha de nacimiento")
        except DatoNoValido:
            if re.fullmatch(r"\d{1,2}[/. -](\d{1,2}|[a-zA-Z]{3,10})\.?|\d{1,2} de [a-zA-Z]{4,10}", nacio):
                c["fecha_nacimiento"] = ""
                a_notas.append(f"Cumpleaños: {nacio}")
    avisos = ["A las notas: " + " · ".join(a_notas)] if a_notas else []
    if _sin_nada(c.get("avisos", "")):
        c["avisos"] = ""
    notas, alerta = c.get("notas", ""), c.get("avisos", "")
    if _habla_de_alergia(notas) and normaliza(notas) not in normaliza(alerta):
        # En «Observaciones» nadie la ve al dar la cita; en «Alergias o avisos» sale en la agenda
        alerta = f"{notas} · {alerta}" if alerta else notas
        avisos.append("Habla de una alergia: también va a «Alergias o avisos», que se ve en la agenda")
    if len(alerta) > 500:  # en la agenda no cabe entero: lo que falta, en las notas
        if normaliza(alerta) not in normaliza(notas) and alerta != notas:
            a_notas.append(f"Alergias o avisos: {alerta}")
        alerta = alerta[:470].rstrip() + "… (sigue en las notas)"
        avisos.append("El aviso es largo: entero, en las notas")
    if alerta:
        c["avisos"] = alerta
    c["notas"] = " · ".join(x for x in [notas, *a_notas] if x)
    return c, ". ".join(avisos) or None


def _precio_de_tarifa(texto: str) -> int | None:
    """«desde 60 €» es 60; «15-18 €» y «48 + IVA» los decide el dueño, y se le dice qué escribir."""
    t = re.sub(r"(?i)^\s*(desde|a partir de)\s+", "", texto or "")
    if re.search(r"(?i)\+\s*iva|sin iva", t):
        raise DatoNoValido(f"Precio: «{texto}» va sin IVA. Escribe el precio con IVA, el que paga el cliente.")
    if re.search(r"\d\s*€?\s*(-|–|/|a)\s*\d", t):
        raise DatoNoValido(f"Precio: «{texto}» son dos precios. Deja uno, o haz dos filas (corto y largo, por"
                           " ejemplo).")
    return centimos(t, "Precio")


def _plato(c: dict[str, str]) -> dict:
    nombre = c.get("nombre", "").strip()
    if len(nombre) < 2:
        raise DatoNoValido("Falta el nombre del plato.")
    precio = _precio_de_tarifa(c.get("precio", ""))
    if len(c.get("categoria", "").strip()) == 1:
        raise DatoNoValido("El apartado de la carta lleva entre 2 y 40 letras.")
    if precio is None and not c.get("categoria"):
        raise DatoNoValido("Solo trae el nombre. Si es el título de un apartado, está bien que no entre.")
    return {"nombre": nombre[:80], "categoria": c.get("categoria", "")[:40] or None, "precio_cent": precio}


UNIDAD_INGREDIENTE = {"g": "g", "gr": "g", "grs": "g", "gramo": "g", "gramos": "g", "kg": "g", "kgs": "g", "kilo": "g",
                      "kilos": "g", "ml": "ml", "l": "ml", "lt": "ml", "litro": "ml", "litros": "ml", "cl": "ml",
                      "ud": "ud", "uds": "ud", "u": "ud", "unidad": "ud", "unidades": "ud", "pieza": "ud",
                      "piezas": "ud", "docena": "ud", "docenas": "ud", "bote": "ud", "lata": "ud"}


def _ingrediente(c: dict[str, str]) -> tuple[dict, str | None]:
    """El ingrediente, con la unidad de las recetas. Entra «sin revisar»: los alérgenos los marca una persona."""
    nombre, escrita = c.get("nombre", "").strip(), normaliza(c.get("unidad", ""))
    if len(nombre) < 2:
        raise DatoNoValido("Falta el nombre del ingrediente.")
    palabras = re.sub(r"(\d)([a-z])", r"\1 \2", escrita).split()  # «5L», «saco 25 kg»
    unidad = next((UNIDAD_INGREDIENTE[x] for x in palabras if x in UNIDAD_INGREDIENTE), None)
    aviso = None if unidad else "No dice si va por peso, por litros o por unidades: entra en gramos."
    return {"nombre": nombre[:80], "unidad": unidad or "g"}, aviso


def _servicio(c: dict[str, str]) -> dict:
    if not c.get("nombre"):
        raise DatoNoValido("Falta el nombre del servicio.")
    duracion = minutos(c.get("duracion", "")) or DURACION_SIN_DECIR
    precio = _precio_de_tarifa(c.get("precio", ""))
    if precio is None:
        raise DatoNoValido("Falta el precio.")
    return {"nombre": c["nombre"][:80], "duracion_min": duracion, "precio_cent": precio}


def _producto(c: dict[str, str]) -> dict:
    if not c.get("nombre"):
        raise DatoNoValido("Falta el nombre del producto.")
    precio = centimos(c.get("precio", ""), "Precio")
    if precio is None:
        raise DatoNoValido("Falta el precio.")
    return {"nombre": c["nombre"][:80], "precio_cent": precio,
            "stock": entero(c.get("stock", ""), "Stock", 0, 10_000) or 0,
            "stock_minimo": entero(c.get("stock_minimo", ""), "Stock mínimo", 0, 10_000) or 0}


class _Buscador:
    """Clientes y servicios del centro, para enlazar los bonos por nombre (y teléfono si lo hay)."""

    def __init__(self, conn: sqlite3.Connection):
        self.por_nombre: dict[str, list[int]] = {}
        self.por_tel: dict[str, list[int]] = {}
        for f in conn.execute("SELECT id, nombre, apellidos, telefono FROM cliente"):
            self.por_nombre.setdefault(normaliza(f"{f['nombre']} {f['apellidos'] or ''}"), []).append(f["id"])
            if _digitos(f["telefono"]):
                self.por_tel.setdefault(_digitos(f["telefono"]), []).append(f["id"])
        self.servicios = {normaliza(f["nombre"]): f["id"] for f in conn.execute("SELECT id, nombre FROM servicio")}

    def cliente(self, nombre: str, telefono: str) -> int:
        if _digitos(telefono):
            ids = self.por_tel.get(_digitos(telefono), [])
            if len(ids) == 1:
                return ids[0]
        n = normaliza(nombre)
        if "," in nombre:
            ap, no = nombre.split(",", 1)
            n = normaliza(f"{no} {ap}")
        ids = self.por_nombre.get(n, [])
        if len(ids) == 1:
            return ids[0]
        if len(ids) > 1:
            raise DatoNoValido(f"Hay {len(ids)} clientes que se llaman «{nombre}»: añade la columna del teléfono.")
        raise DatoNoValido(f"No hay ningún cliente «{nombre}». Importa antes los clientes.")

    def servicio(self, nombre: str) -> int:
        sid = self.servicios.get(normaliza(nombre))
        if sid is None:
            raise DatoNoValido(f"No hay ningún servicio «{nombre}». Créalo en Gestión › Servicios o impórtalo antes.")
        return sid


def _bono(c: dict[str, str], buscador: _Buscador) -> dict:
    if not c.get("cliente"):
        raise DatoNoValido("Falta el cliente.")
    if not c.get("servicio"):
        raise DatoNoValido("Falta el servicio.")
    if c.get("anulado") and si_no(c["anulado"], "Anulado"):
        raise DatoNoValido("Está anulado: no se pasa.")
    cliente_id = buscador.cliente(c["cliente"], c.get("telefono", ""))
    servicio_id = buscador.servicio(c["servicio"])
    total = entero(c.get("sesiones", ""), "Sesiones", 1, 500)
    usadas = entero(c.get("usadas", ""), "Usadas", 0, 500)
    quedan = entero(c.get("restantes", ""), "Quedan", 0, 500)
    if total is None and quedan is None:
        raise DatoNoValido("Faltan las sesiones (las del bono o las que quedan).")
    if total is None:
        total = quedan + (usadas or 0)
        usadas = usadas or 0
    elif usadas is None:
        usadas = total - quedan if quedan is not None else 0
    elif quedan is not None and total - usadas != quedan:
        raise DatoNoValido(f"No cuadra: {total} sesiones, {usadas} usadas y {quedan} que quedan.")
    if total < 1:
        raise DatoNoValido("Un bono tiene al menos una sesión.")
    if not 0 <= usadas <= total:
        raise DatoNoValido(f"Usadas ({usadas}) tiene que estar entre 0 y {total}.")
    if usadas == total:
        raise DatoNoValido("Ya no le quedan sesiones: no hace falta pasarlo.")
    vendido = fecha(c.get("vendido", ""), "Fecha de venta") or date.today().isoformat()
    caduca = fecha(c.get("caduca", ""), "Caduca", futura=True)
    if caduca and caduca < vendido:
        raise DatoNoValido("Caduca antes de la fecha de venta.")
    if caduca and caduca < date.today().isoformat():
        raise DatoNoValido(f"Caducó el {date.fromisoformat(caduca).strftime('%d/%m/%Y')}.")
    return {"cliente_id": cliente_id, "servicio_id": servicio_id, "sesiones": total, "usadas": usadas,
            "precio_cent": centimos(c.get("precio", ""), "Precio") or 0, "vendido": vendido, "caduca": caduca}


def fecha_hora(texto_fecha: str, texto_hora: str, campo: str = "Día") -> str:
    """«15/01/2027» y «10:30», o «15/01/2027 10:30» en una sola celda, a «2027-01-15T10:30»."""
    t = (texto_fecha or "").strip()
    hora = (texto_hora or "").strip()
    if not hora:
        m = re.search(r"[ T](\d{1,2})[:.h](\d{2})", t)
        if m:
            hora = f"{m.group(1)}:{m.group(2)}"
    dia = fecha(t, campo, futura=True)
    if dia is None:
        raise DatoNoValido(f"Falta el {campo.lower()}.")
    if not hora:
        raise DatoNoValido("Falta la hora (en su columna o junto al día, como 15/01/2027 10:30).")
    if re.fullmatch(r"0?\.\d+", hora):  # Excel guarda la hora como fracción del día
        minutos_dia = round(float(hora) * 1440)
        hora = f"{minutos_dia // 60}:{minutos_dia % 60:02d}"
    m = re.fullmatch(r"(\d{1,2})[:.h](\d{2})(?::\d{2})?\s*(?:h|horas)?", hora.lower())
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise DatoNoValido(f"Hora: «{texto_hora or hora}» no es una hora (usa 10:30).")
    return f"{dia}T{int(m.group(1)):02d}:{m.group(2)}"


class _Equipo:
    """Profesionales con agenda y salas del centro, para enlazar las citas por nombre."""

    def __init__(self, conn: sqlite3.Connection):
        self.personas = [dict(f) for f in conn.execute(
            "SELECT id, nombre FROM persona WHERE activa = 1 AND tiene_agenda = 1 ORDER BY id")]
        self.salas = [dict(f) for f in conn.execute("SELECT id, nombre FROM sala ORDER BY id")]

    def persona(self, nombre: str) -> int:
        if not nombre:
            if len(self.personas) == 1:
                return self.personas[0]["id"]
            raise DatoNoValido("Falta el profesional (hay varios con agenda): añade su columna.")
        n = normaliza(nombre)
        exacto = [p["id"] for p in self.personas if normaliza(p["nombre"]) == n]
        if len(exacto) == 1:
            return exacto[0]
        por_nombre = [p["id"] for p in self.personas if normaliza(p["nombre"]).split(" ")[0] == n.split(" ")[0]]
        if len(por_nombre) == 1:
            return por_nombre[0]
        if len(por_nombre) > 1:
            raise DatoNoValido(f"Hay varios profesionales que se llaman «{nombre}»: pon el nombre y el apellido.")
        raise DatoNoValido(f"No hay ningún profesional con agenda que se llame «{nombre}». Dalo de alta en"
                           " Gestión › Equipo o cambia el nombre en el archivo.")

    def sala(self, nombre: str) -> int | None:
        if not nombre:
            return None
        ids = [x["id"] for x in self.salas if normaliza(x["nombre"]) == normaliza(nombre)]
        if len(ids) != 1:
            raise DatoNoValido(f"No hay ninguna sala, cabina o box que se llame «{nombre}».")
        return ids[0]


ANULADAS = {"anulada", "anulado", "cancelada", "cancelado", "borrada", "eliminada", "no vino", "no asistio"}


def _cita(c: dict[str, str], buscador: _Buscador, equipo: _Equipo, ahora: str) -> dict:
    if not c.get("cliente"):
        raise DatoNoValido("Falta el cliente.")
    if not c.get("servicio"):
        raise DatoNoValido("Falta el servicio.")
    if normaliza(c.get("estado", "")) in ANULADAS:
        raise DatoNoValido(f"Está «{c['estado']}»: no se pasa.")
    inicio = fecha_hora(c.get("fecha", ""), c.get("hora", ""))
    if inicio < ahora[:16]:
        raise DatoNoValido("Ya ha pasado: solo se pasan las citas que faltan (lo anterior, con el historial de"
                           " ventas).")
    if len(c.get("notas", "")) > 500:
        raise DatoNoValido("Notas: pasan de 500 caracteres.")
    return {"cliente_id": buscador.cliente(c["cliente"], c.get("telefono", "")),
            "servicio_id": buscador.servicio(c["servicio"]), "persona_id": equipo.persona(c.get("profesional", "")),
            "sala_id": equipo.sala(c.get("sala", "")), "inicio": inicio, "notas": c.get("notas") or None}


def _venta(c: dict[str, str], buscador: _Buscador, hoy: str) -> dict:
    if not c.get("cliente"):
        raise DatoNoValido("Falta el cliente: el historial va a la ficha de cada cliente.")
    if not c.get("concepto"):
        raise DatoNoValido("Falta el concepto.")
    if c.get("anulado") and si_no(c["anulado"], "Anulado"):
        raise DatoNoValido("Está anulada: no se pasa.")
    dia = fecha(c.get("fecha", ""), "Fecha")
    if dia is None:
        raise DatoNoValido("Falta la fecha.")
    if dia > hoy:
        raise DatoNoValido("La fecha es posterior a hoy.")
    importe = centimos(c.get("importe", ""), "Importe")
    if importe is None:
        raise DatoNoValido("Falta el importe.")
    for campo, etiqueta, maximo in (("concepto", "Concepto", 120), ("profesional", "Profesional", 120),
                                    ("forma_pago", "Forma de pago", 40), ("documento", "Número", 40)):
        if len(c.get(campo, "")) > maximo:
            raise DatoNoValido(f"{etiqueta}: pasa de {maximo} caracteres.")
    return {"cliente_id": buscador.cliente(c["cliente"], c.get("telefono", "")), "fecha": dia,
            "concepto": c["concepto"], "importe_cent": importe, "profesional": c.get("profesional") or None,
            "forma_pago": c.get("forma_pago") or None, "documento": c.get("documento") or None}


COMBUSTIBLES_IMPORTAR = (("gasolina", "gasolina"), ("diesel", "diesel"), ("gasoil", "diesel"), ("gasoleo", "diesel"),
                         ("hibrido", "hibrido"), ("electrico", "electrico"), ("glp", "glp"), ("autogas", "glp"))


def _combustible(texto: str) -> str | None:
    """«Diésel», «Gasóleo A», «Híbrido enchufable» o «Gasolina 95» → la clave de la ficha; vacío, sin combustible."""
    t = normaliza(texto or "")
    if not t:
        return None
    for prefijo, clave in COMBUSTIBLES_IMPORTAR:
        if t == prefijo or t.startswith(prefijo + " "):
            return clave
    if t in ("otro", "otros", "gnc", "gas natural", "hidrogeno"):
        return "otro"
    raise DatoNoValido(f"Combustible: «{texto}» no se reconoce (gasolina, diésel, híbrido, eléctrico, GLP u otro).")


def _vehiculo(conn: sqlite3.Connection, c: dict[str, str], buscador: _Buscador, hoy: str) -> dict:
    """Una fila de vehículos: el dueño por su nombre (y teléfono) y los datos con las reglas de la ficha."""
    from . import vehiculos

    if not c.get("cliente"):
        raise DatoNoValido("Falta el dueño.")
    nombre = f"{c['cliente']} {c.get('apellidos', '')}".strip()
    datos = {"cliente_id": buscador.cliente(nombre, c.get("telefono", ""))}
    datos["matricula"] = vehiculos.limpiar(c.get("matricula"))
    datos["bastidor"] = vehiculos.limpiar_bastidor(c.get("bastidor"))
    if not datos["matricula"] and not datos["bastidor"]:
        raise DatoNoValido("Falta la matrícula o el bastidor.")
    for clave in ("marca", "modelo", "version", "color", "notas"):
        if c.get(clave):
            datos[clave] = c[clave]
    datos["combustible"] = _combustible(c.get("combustible", ""))
    datos["anio"] = entero(c.get("anio", ""), "Año", 1900, int(hoy[:4]) + 1)
    datos["km"] = entero(c.get("km", "").lower().replace("km", "").strip(), "Kilómetros", 0, 3_000_000)
    itv = re.sub(r"^\s*(\d{1,2})[/-](\d{4})\s*$", r"01/\1/\2", c.get("proxima_itv", ""))  # «05/2027»: desde el día 1
    datos["proxima_itv"] = fecha(itv, "Próxima ITV", futura=True)
    datos["proxima_revision"] = fecha(c.get("proxima_revision", ""), "Próxima revisión", futura=True)
    # Las mismas reglas que al darlo de alta en la ficha (marca y modelo obligatorios, largos…), sin guardar nada.
    # Matrícula y bastidor repetidos no son un error: la fila se salta como «repetida» (lo mira `_repetida`).
    vehiculos._limpiar(conn, {k: v for k, v in datos.items() if k not in ("cliente_id", "km", "matricula", "bastidor")},
                       date.fromisoformat(hoy))
    for clave, nombre_campo in (("marca", "la marca"), ("modelo", "el modelo")):
        if not datos.get(clave):
            raise DatoNoValido(f"Falta {nombre_campo}.")
    return datos


def _partida(c: dict[str, str]) -> dict:
    """Una partida del banco de precios (R1, RE8). Las partes del descompuesto que falten cuentan como 0 si hay
    alguna; sin ninguna, la partida entra sin descompuesto (R3 avisará de que no puede comprobar el 40 %)."""
    from . import banco_precios

    datos = {"codigo": c.get("codigo"), "capitulo": c.get("capitulo") or None,
             "descripcion": c.get("descripcion"), "unidad": c.get("unidad"),
             "precio_cent": centimos(c.get("precio", ""), "Precio")}
    for campo, parte in (("mano_obra", "mano_obra_cent"), ("material", "material_cent"),
                         ("maquinaria", "maquinaria_cent"), ("subcontrata", "subcontrata_cent")):
        datos[parte] = centimos(c.get(campo, ""), banco_precios.NOMBRE_PARTE[parte])
    return banco_precios.limpiar(datos)


def _sin_codigo(tipo: str, campo: str, perfil) -> bool:
    """Tarifas de un autónomo (B5, F1): su Excel no suele llevar códigos ni unidades. Sin código se le da uno (T-001…) y
    sin unidad, «ud»."""
    return (tipo == "partidas" and campo in ("codigo", "unidad") and perfil is not None
            and "presupuestos" in perfil.modulos)


def _codigos_libres(conn: sqlite3.Connection):
    from . import banco_precios

    n = int(banco_precios.codigo_libre(conn)[2:])
    while True:
        yield f"T-{n:03d}"
        n += 1


def _misma_tarifa(conn: sqlite3.Connection, descripcion: str, vistos: dict) -> str | None:
    """Sin código, una tarifa es la misma si dice lo mismo (sin mirar tildes ni mayúsculas)."""
    clave = ("tarifa", normaliza(descripcion))
    if clave in vistos:
        return "Repetida en el archivo."
    vistos[clave] = True
    if any(normaliza(f["descripcion"]) == clave[1] for f in conn.execute("SELECT descripcion FROM partida")):
        return "Ya tienes una tarifa con ese texto."
    return None


def _clave_venta(d: dict) -> tuple:
    return ("venta", d["cliente_id"], d["fecha"], normaliza(d["concepto"]), d["importe_cent"], d["documento"] or "")


def _repetida(conn: sqlite3.Connection, tipo: str, datos: dict, vistos: dict) -> str | None:
    """Motivo si la fila ya existe en el centro o más arriba en el mismo archivo; None si es nueva."""
    if tipo == "clientes":
        tel, email = _digitos(datos["telefono"]), (datos["email"] or "").lower()
        claves = [("tel", tel)] if len(tel) >= 9 else []
        claves += [("email", email)] if email else []
        if not claves:
            claves = [("nombre", normaliza(f"{datos['nombre']} {datos['apellidos'] or ''}"))]
        quien = f"{datos['nombre']} {datos['apellidos'] or ''}".strip()

        def otra(nombre: str) -> str:
            # Una madre y su hija con el mismo teléfono: se quedaba fuera la segunda y parecía un duplicado sin más
            return "" if normaliza(nombre).split()[:1] == normaliza(quien).split()[:1] else (
                f" Allí se llama «{nombre}»: si es otra persona, dala de alta a mano.")

        for k, v in claves:
            if (k, v) in vistos:
                return f"Repetido en el archivo (fila {vistos[(k, v)]})." + otra(vistos[("de", k, v)])
        if "_tels" not in vistos:  # una sola lectura por vista previa
            hay = [(f"{f['nombre']} {f['apellidos'] or ''}".strip(), _digitos(f["telefono"]),
                    (f["email"] or "").lower())
                   for f in conn.execute("SELECT nombre, apellidos, telefono, email FROM cliente")]
            vistos["_tels"] = {t: n for n, t, _ in hay}
            vistos["_correos"] = {e: n for n, _, e in hay if e}
            vistos["_nombres"] = {normaliza(n) for n, _, _ in hay}
        if len(tel) >= 9 and tel in vistos["_tels"]:
            return "Ya existe un cliente con ese teléfono." + otra(vistos["_tels"][tel])
        if email and email in vistos["_correos"]:
            return "Ya existe un cliente con ese correo." + otra(vistos["_correos"][email])
        if claves[0][0] == "nombre" and claves[0][1] in vistos["_nombres"]:
            return "Ya existe un cliente con ese nombre (y la fila no trae teléfono ni correo para distinguirlo)."
        vistos.update({("de", k, v): quien for k, v in claves})
        return claves
    if tipo in ("servicios", "productos", "platos", "ingredientes"):
        clave = ("nombre", normaliza(datos["nombre"]))
        if clave in vistos:
            otro = "precio_cent" in datos and vistos[("precio", clave)] != datos["precio_cent"]
            return f"Repetido en el archivo (fila {vistos[clave]})." + (
                " Tiene otro precio: si es otra cosa, dale otro nombre («Corte caballero»)." if otro else "")
        tabla = TABLA[tipo]
        if any(normaliza(f["nombre"]) == clave[1] for f in conn.execute(f"SELECT nombre FROM {tabla}")):  # noqa: S608
            return f"Ya existe un {tabla} con ese nombre."
        vistos[("precio", clave)] = datos.get("precio_cent")
        return [clave]
    if tipo == "citas":
        clave = ("cita", datos["cliente_id"], datos["inicio"])
        if clave in vistos:
            return f"Repetida en el archivo (fila {vistos[clave]})."
        if conn.execute("SELECT 1 FROM cita WHERE cliente_id = ? AND substr(inicio, 1, 16) = ? AND estado != 'anulada'",
                        (datos["cliente_id"], datos["inicio"])).fetchone():
            return "Ya tiene una cita a esa hora."
        return [clave]
    if tipo == "vehiculos":
        claves = [(k, datos[k]) for k in ("matricula", "bastidor") if datos[k]]
        for k, v in claves:
            if (k, v) in vistos:
                return f"Repetido en el archivo (fila {vistos[(k, v)]})."
        for k, v in claves:
            if conn.execute(f"SELECT 1 FROM vehiculo WHERE {k} = ?", (v,)).fetchone():  # noqa: S608
                return f"Ya hay un vehículo con {'esa matrícula' if k == 'matricula' else 'ese bastidor'}."
        return claves
    if tipo == "partidas":
        clave = ("codigo", datos["codigo"])
        if clave in vistos:
            return f"Repetida en el archivo (fila {vistos[clave]})."
        if conn.execute("SELECT 1 FROM partida WHERE upper(codigo) = ?", (datos["codigo"],)).fetchone():
            return "Ya hay una partida con ese código."
        return [clave]
    if tipo == "ventas":
        clave = _clave_venta(datos)
        if clave in vistos:
            return f"Repetida en el archivo (fila {vistos[clave]})."
        if "_ventas" not in vistos:
            vistos["_ventas"] = {_clave_venta(dict(f)) for f in conn.execute(
                "SELECT cliente_id, fecha, concepto, importe_cent, documento FROM venta_importada")}
        if clave in vistos["_ventas"]:
            return "Ya estaba importada."
        return [clave]
    clave = ("bono", datos["cliente_id"], datos["servicio_id"], datos["sesiones"], datos["usadas"], datos["vendido"])
    if clave in vistos:
        return f"Repetido en el archivo (fila {vistos[clave]})."
    # Sin mirar las usadas: desde la primera importación puede haber gastado alguna.
    if conn.execute("SELECT 1 FROM bono WHERE cliente_id = ? AND servicio_id = ? AND sesiones_total = ? AND anulado = 0"
                    " AND substr(vendido, 1, 10) = ?", (datos["cliente_id"], datos["servicio_id"], datos["sesiones"],
                                                        datos["vendido"][:10])).fetchone():
        return "Ya tiene un bono igual de ese día."
    return [clave]


def _de_ejemplo(conn: sqlite3.Connection, datos: dict) -> dict | None:
    """El servicio del alta que se llama igual y sigue con su precio inventado."""
    return next((dict(f) for f in conn.execute("SELECT id, nombre, precio_cent FROM servicio WHERE precio_ejemplo = 1")
                 if normaliza(f["nombre"]) == normaliza(datos["nombre"])), None)


class _Ensayo(Exception):
    """Para deshacer las citas dadas de alta de prueba en la vista previa."""


def _dar_cita(conn: sqlite3.Connection, d: dict) -> int:
    """Da de alta la cita importada con las reglas de la agenda. Si el servicio necesita sala y el archivo no la
    dice, la primera que esté libre."""
    if d["sala_id"] is None and conn.execute("SELECT necesita_sala FROM servicio WHERE id = ?",
                                             (d["servicio_id"],)).fetchone()["necesita_sala"]:
        salas = [f["id"] for f in conn.execute("SELECT id FROM sala WHERE activa = 1 ORDER BY id")]
        ultimo: ErrorCentro | None = None
        for sala in salas:
            try:
                return agenda.crear_cita(conn, d["cliente_id"], d["persona_id"], d["servicio_id"], d["inicio"],
                                         sala_id=sala, notas=d["notas"], animal_id=d.get("animal_id"))
            except ErrorCentro as e:
                ultimo = e
        raise ultimo or DatoNoValido("El servicio necesita sala y el centro no tiene ninguna.")
    return agenda.crear_cita(conn, d["cliente_id"], d["persona_id"], d["servicio_id"], d["inicio"],
                             sala_id=d["sala_id"], notas=d["notas"], animal_id=d.get("animal_id"))


def vista(conn: sqlite3.Connection, tipo: str, filas: list[list[str]], columnas: dict[str, int],
          con_titulos: bool = True, perfil=None, ahora: str | None = None) -> dict:
    """Qué pasa con cada fila: «nueva», «repetida» (se salta) o «error» con el motivo. No guarda nada."""
    if tipo not in tipos(perfil):
        raise DatoNoValido("Elige qué vas a importar: clientes, servicios, productos, bonos, citas o ventas"
                           + (" o vehículos." if "vehiculos" in tipos(perfil) else "")
                           + (" o partidas del banco de precios." if "partidas" in tipos(perfil) else "")
                           + ("" if {"vehiculos", "partidas"} & set(tipos(perfil)) else "."))
    if tipo == "citas":  # las citas se dan de alta de prueba (para ver solapes y horario) y se deshace
        salida: dict = {}
        try:
            with transaccion(conn):
                salida = _vista(conn, tipo, filas, columnas, con_titulos, perfil, ahora, ensayo=True)
                raise _Ensayo
        except _Ensayo:
            pass
        return salida
    return _vista(conn, tipo, filas, columnas, con_titulos, perfil, ahora)


def _vista(conn: sqlite3.Connection, tipo: str, filas: list[list[str]], columnas: dict[str, int],
           con_titulos: bool, perfil, ahora: str | None, ensayo: bool = False) -> dict:
    ahora = ahora or _ahora()
    validos = {c["clave"] for c in campos(tipo, perfil)}
    for campo, i in columnas.items():
        if campo not in validos:
            raise DatoNoValido(f"«{campo}» no es un campo de {tipo}.")
        if not isinstance(i, int) or i < 0:
            raise DatoNoValido("Columna no válida.")
    if len(set(columnas.values())) != len(columnas):
        raise DatoNoValido("Una misma columna no puede ir a dos campos.")
    primera = fila_de_titulos(filas, perfil) + 2 if con_titulos else 1
    datos_filas = filas[primera - 1:]
    titulos = filas[primera - 2] if con_titulos else []

    def titulo(campo: str) -> str:
        i = columnas.get(campo, len(titulos))
        return normaliza(titulos[i]) if i < len(titulos) else ""

    en_horas = titulo("duracion").startswith("hora")
    marca_y_modelo = "modelo" not in columnas and "modelo" in titulo("marca")
    obligatorios = [e for c, e, o, _ in CAMPOS[tipo]
                    if o and c not in columnas and not _sin_codigo(tipo, c, perfil)]
    if tipo == "clientes" and not ({"nombre", "nombre_completo"} & columnas.keys()):
        obligatorios.append("Nombre (o «Nombre y apellidos juntos»)")
    if tipo == "servicios" and {"nombre", "precio"} <= columnas.keys():  # una tarifa sin duraciones también entra
        obligatorios = [x for x in obligatorios if x != "Duración"]
    if tipo == "vehiculos" and marca_y_modelo:  # «Marca/Modelo» en la misma columna: se parte abajo
        obligatorios = [x for x in obligatorios if x != "Modelo"]
    if tipo == "vehiculos" and not ({"matricula", "bastidor"} & columnas.keys()):
        obligatorios.append("Matrícula o Bastidor")
    if tipo == "partidas" and not ({"precio", "mano_obra", "material", "maquinaria", "subcontrata"}
                                   & columnas.keys()):
        obligatorios.append("Precio sin IVA (o las columnas de su descompuesto)")
    if tipo == "bonos" and not ({"sesiones", "restantes"} & columnas.keys()):
        obligatorios.append("Sesiones del bono o Sesiones que quedan")
    if tipo == "citas" and "profesional" not in columnas and conn.execute(
            "SELECT COUNT(*) FROM persona WHERE activa = 1 AND tiene_agenda = 1").fetchone()[0] > 1:
        obligatorios.append("Profesional (hay varios con agenda)")
    if obligatorios:
        raise DatoNoValido("Falta decir qué columna es: " + ", ".join(obligatorios) + ".")
    buscador = _Buscador(conn) if tipo in ("bonos", "citas", "ventas", "vehiculos") else None
    equipo = _Equipo(conn) if tipo == "citas" else None
    vistos: dict = {}
    salida = []
    codigos = apartado = None
    dinero = [c for c in _DINERO if c in columnas]
    con_punto = punto_decimal([_celdas(f, columnas)[c] for f in datos_filas for c in dinero])
    for n, fila in enumerate(datos_filas, start=primera):
        celdas = _celdas(fila, columnas)
        if con_punto:
            celdas |= {c: con_coma(celdas[c]) for c in dinero}
        aviso = None
        if en_horas and re.fullmatch(r"\d+([.,]\d+)?", celdas.get("duracion", "")):
            celdas["duracion"] = f"{celdas['duracion'].replace('.', ',')} h"
        if marca_y_modelo:
            marca, _, modelo = re.sub(r"\s*/\s*", " ", celdas["marca"]).strip().partition(" ")
            celdas |= {"marca": marca, "modelo": modelo.strip()}
        try:
            if _es_total(fila):
                raise DatoNoValido("Parece la línea del total del listado, no una ficha.")
            if tipo == "clientes":
                celdas, aviso = _arregla_cliente(celdas)
                datos = _cliente(celdas, perfil)
            elif tipo == "servicios":
                datos = _servicio(celdas)
                if not celdas.get("duracion"):
                    aviso = f"No dice cuánto dura: entra con {DURACION_SIN_DECIR} minutos. Cámbialo en «Servicios»."
            elif tipo == "platos":
                if "categoria" not in columnas:  # sin esa columna, el apartado es la línea sola de encima («POSTRES»)
                    titulo_solo = " ".join(celdas["nombre"].split())
                    if len([x for x in fila if x.strip()]) == 1 and 2 <= len(titulo_solo) <= 40:
                        apartado = titulo_solo.capitalize() if titulo_solo.isupper() else titulo_solo
                        raise DatoNoValido(f"Es el título de un apartado: lo de debajo va a «{apartado}». Si era un"
                                           " plato, ponle su precio.")
                    celdas["categoria"] = apartado or ""
                datos = _plato(celdas)
            elif tipo == "ingredientes":
                datos, aviso = _ingrediente(celdas)
            elif tipo == "productos":
                datos = _producto(celdas)
            elif tipo == "citas":
                datos = _cita(celdas, buscador, equipo, ahora)
                if _con_animales(perfil):
                    datos["animal_id"] = _animal_importado(conn, datos["cliente_id"], celdas.get("animal", ""))
            elif tipo == "ventas":
                datos = _venta(celdas, buscador, ahora[:10])
            elif tipo == "vehiculos":
                datos = _vehiculo(conn, celdas, buscador, ahora[:10])
            elif tipo == "partidas":
                if _sin_codigo(tipo, "codigo", perfil) and not celdas.get("codigo", "").strip():
                    codigos = codigos or _codigos_libres(conn)
                    celdas = {**celdas, "codigo": next(codigos)}
                    ya = _misma_tarifa(conn, celdas.get("descripcion", ""), vistos)
                    if ya:
                        salida.append({"fila": n, "estado": "repetida", "motivo": ya, "celdas": celdas})
                        continue
                if _sin_codigo(tipo, "unidad", perfil) and not celdas.get("unidad", "").strip():
                    celdas = {**celdas, "unidad": "ud"}
                datos = _partida(celdas)
            else:
                datos = _bono(celdas, buscador)
        except DatoNoValido as e:
            salida.append({"fila": n, "estado": "error", "motivo": str(e), "celdas": celdas})
            continue
        rep = _repetida(conn, tipo, datos, vistos)
        ejemplo = _de_ejemplo(conn, datos) if tipo == "servicios" and isinstance(rep, str) else None
        if ejemplo and ejemplo["id"] not in vistos:
            # El alta trae servicios con precios inventados: el del archivo es el de verdad y no se puede perder.
            vistos[ejemplo["id"]] = n
            salida.append({"fila": n, "estado": "repetida", "motivo": rep, "celdas": celdas, "datos": datos,
                           "cambia": ejemplo["id"], "aviso": "Estaba con un precio de ejemplo "
                           f"({_euros(ejemplo['precio_cent'])}): se pone el tuyo, {_euros(datos['precio_cent'])}."})
            continue
        if isinstance(rep, str):
            salida.append({"fila": n, "estado": "repetida", "motivo": rep, "celdas": celdas})
            continue
        if ensayo:  # la cita, de prueba: si no cabe (horario, ausencia, solape), el motivo de la agenda
            try:
                with transaccion(conn):
                    _dar_cita(conn, datos)
            except ErrorCentro as e:
                salida.append({"fila": n, "estado": "error", "motivo": str(e), "celdas": celdas})
                continue
        for k in rep:
            vistos[k] = n
        # En la vista previa, el dinero como se ha entendido: un «12.500» mal leído se ve antes de importarlo.
        leer_precio = _precio_de_tarifa if tipo in ("servicios", "platos") else (lambda t: centimos(t, "Importe"))
        vistas = {c: _euros(leer_precio(celdas[c])) for c in dinero if celdas[c]}
        salida.append({"fila": n, "estado": "nueva", "datos": datos, "celdas": celdas | vistas}
                      | ({"aviso": aviso} if aviso else {}))
    return {
        "tipo": tipo, "filas": salida,
        "nuevas": sum(f["estado"] == "nueva" for f in salida),
        "repetidas": sum(f["estado"] == "repetida" for f in salida),
        "errores": sum(f["estado"] == "error" for f in salida),
        "cambian": sum("cambia" in f for f in salida),
    }


def resumen_vista(v: dict) -> dict:
    """La vista para la pantalla: los recuentos, todos los errores y repetidas (hasta el tope) y una muestra."""
    malas = [f for f in v["filas"] if f["estado"] != "nueva"][:MAX_VISTA]
    entran = [f for f in v["filas"] if f["estado"] == "nueva"]
    buenas = ([f for f in entran if f.get("aviso")] + [f for f in entran if not f.get("aviso")])[:20]
    orden = {"error": 0, "repetida": 1, "nueva": 2}  # lo que hay que mirar, primero
    limpia = [{k: x for k, x in f.items() if k != "datos"}
              for f in sorted(malas + buenas, key=lambda f: (orden[f["estado"]], f["fila"]))]
    return {"tipo": v["tipo"], "nuevas": v["nuevas"], "repetidas": v["repetidas"], "errores": v["errores"],
            "cambian": v["cambian"], "filas": limpia, "recortada": len(malas) == MAX_VISTA}


# ---------- importar y deshacer ----------

@contextmanager
def _en_la_fila(n: int):
    """Si una fila no se puede guardar, no se guarda ninguna: que se sepa cuál hay que arreglar."""
    try:
        yield
    except DatoNoValido as e:
        raise DatoNoValido(f"No se ha importado nada. Fila {n}: {e}") from e


def importar(conn: sqlite3.Connection, tipo: str, filas: list[list[str]], columnas: dict[str, int],
             archivo: str, persona_id: int, hoja: str | None = None, con_titulos: bool = True,
             perfil=None, ahora: str | None = None) -> dict:
    """Da de alta las filas nuevas en una sola operación y apunta cada alta para poder deshacerla."""
    with transaccion(conn):
        v = vista(conn, tipo, filas, columnas, con_titulos, perfil, ahora)
        if not v["nuevas"] and not v["cambian"]:
            raise DatoNoValido("No hay ninguna fila nueva que importar.")
        imp = conn.execute(
            "INSERT INTO importacion (tipo, archivo, hoja, persona_id, momento, filas, creadas, repetidas, errores)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (tipo, archivo[:200], hoja, persona_id, _ahora(), len(v["filas"]), v["nuevas"], v["repetidas"],
             v["errores"])).lastrowid
        tabla = TABLA[tipo]
        for f in v["filas"]:
            with _en_la_fila(f["fila"]):
                if "cambia" in f:  # no es un alta: «Deshacer» no lo toca
                    dura = f["datos"]["duracion_min"] if f["celdas"].get("duracion") else None
                    gestion.cambiar_servicio(conn, f["cambia"], precio_cent=f["datos"]["precio_cent"],
                                             duracion_min=dura)
                if f["estado"] != "nueva":
                    continue
                d = f["datos"]
                if tipo == "clientes":
                    ref = crear_cliente(conn, campos=perfil.campos_ficha if perfil is not None else None, **d)
                elif tipo == "servicios":
                    ref = gestion.alta_servicio(conn, d["nombre"], d["duracion_min"], d["precio_cent"])
                elif tipo == "productos":
                    ref = gestion.alta_producto(conn, d["nombre"], d["precio_cent"], d["stock_minimo"], persona_id)
                    if d["stock"]:
                        stock.entrada(conn, ref, d["stock"], persona_id, f"Importado de «{archivo[:60]}»")
                elif tipo == "citas":
                    ref = _dar_cita(conn, d)  # la vista ya ha comprobado que cabe, en este mismo orden
                elif tipo == "vehiculos":
                    from . import vehiculos

                    ref = vehiculos.crear(conn, d["cliente_id"], {k: v for k, v in d.items() if k != "cliente_id"},
                                          persona_id, momento=datetime.fromisoformat(ahora or _ahora()),
                                          origen_km="importado")
                elif tipo == "partidas":
                    from . import banco_precios

                    ref = banco_precios.crear(conn, d, momento=datetime.fromisoformat(ahora or _ahora()))
                elif tipo == "platos":  # fuera de la carta: hasta que tenga receta no se sabe qué alérgenos lleva
                    from . import carta

                    ref = carta.guardar_plato(conn, persona_id, ahora or _ahora(), {
                        "tipo": "plato", "nombre": d["nombre"], "categoria": d["categoria"], "rinde_d": 10,
                        "precio_cent": d["precio_cent"], "en_carta": False, "lineas": []})
                elif tipo == "ingredientes":
                    from . import carta

                    ref = carta.crear_ingrediente(conn, persona_id, ahora or _ahora(), d["nombre"], d["unidad"])
                elif tipo == "ventas":
                    ref = conn.execute(
                        "INSERT INTO venta_importada (importacion_id, cliente_id, fecha, concepto, importe_cent,"
                        " profesional, forma_pago, documento) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (imp, d["cliente_id"], d["fecha"], d["concepto"], d["importe_cent"], d["profesional"],
                         d["forma_pago"], d["documento"])).lastrowid
                else:
                    from .bonos import crear_bono

                    ref = crear_bono(conn, d["cliente_id"], d["servicio_id"], d["sesiones"], d["precio_cent"],
                                     d["vendido"], d["caduca"])
                    if d["usadas"]:
                        conn.execute("UPDATE bono SET sesiones_usadas = ? WHERE id = ?", (d["usadas"], ref))
                conn.execute("INSERT INTO importacion_alta (importacion_id, tabla, ref_id) VALUES (?, ?, ?)",
                             (imp, tabla, ref))
    return {"id": imp, "creadas": v["nuevas"], "repetidas": v["repetidas"], "errores": v["errores"],
            "cambiadas": v["cambian"]}


def historial(conn: sqlite3.Connection) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT i.*, p.nombre AS persona, d.nombre AS deshecha_por_nombre FROM importacion i"
        " JOIN persona p ON p.id = i.persona_id LEFT JOIN persona d ON d.id = i.deshecha_por"
        " ORDER BY i.id DESC LIMIT 50")]


def _nombre_de(conn: sqlite3.Connection, tabla: str, ref: int) -> str:
    if tabla == "cliente":
        f = conn.execute("SELECT nombre || coalesce(' ' || apellidos, '') AS n FROM cliente WHERE id = ?", (ref,))
    elif tabla == "cita":
        f = conn.execute("SELECT c.nombre || coalesce(' ' || c.apellidos, '') || ' · ' || strftime('%d/%m/%Y %H:%M',"
                         " ci.inicio) AS n FROM cita ci JOIN cliente c ON c.id = ci.cliente_id WHERE ci.id = ?", (ref,))
    elif tabla == "venta_importada":
        f = conn.execute("SELECT c.nombre || coalesce(' ' || c.apellidos, '') || ' · ' || v.concepto AS n"
                         " FROM venta_importada v JOIN cliente c ON c.id = v.cliente_id WHERE v.id = ?", (ref,))
    elif tabla == "vehiculo":
        f = conn.execute("SELECT IFNULL(matricula, bastidor) || ' · ' || marca || ' ' || modelo AS n FROM vehiculo"
                         " WHERE id = ?", (ref,))
    elif tabla == "partida":
        f = conn.execute("SELECT codigo || ' · ' || descripcion AS n FROM partida WHERE id = ?", (ref,))
    elif tabla == "bono":
        f = conn.execute("SELECT c.nombre || coalesce(' ' || c.apellidos, '') || ' · ' || s.nombre AS n FROM bono b"
                         " JOIN cliente c ON c.id = b.cliente_id JOIN servicio s ON s.id = b.servicio_id"
                         " WHERE b.id = ?", (ref,))
    else:
        f = conn.execute(f"SELECT nombre AS n FROM {tabla} WHERE id = ?", (ref,))  # noqa: S608
    fila = f.fetchone()
    return fila["n"] if fila else "—"


def deshacer(conn: sqlite3.Connection, importacion_id: int, persona_id: int) -> dict:
    """Quita lo que dio de alta la importación y que nadie ha usado todavía.

    Lo que ya se ha usado (un cliente con cita, cobro, firma o ficha abierta; un servicio con citas; un bono
    con sesiones gastadas en el programa) se queda y se dice cuál. Un producto que entró con stock no se puede
    borrar (su movimiento de stock no se borra nunca): se deja a cero con su ajuste y se desactiva.
    """
    imp = conn.execute("SELECT * FROM importacion WHERE id = ?", (importacion_id,)).fetchone()
    if imp is None:
        raise NoEncontrado("No existe esa importación.")
    if imp["deshecha_en"]:
        raise DatoNoValido("Esa importación ya se deshizo.")
    quitadas, se_quedan, desactivados = 0, [], 0
    with transaccion(conn):
        altas = conn.execute("SELECT tabla, ref_id FROM importacion_alta WHERE importacion_id = ? ORDER BY ref_id DESC",
                             (importacion_id,)).fetchall()
        for a in altas:
            tabla, ref = a["tabla"], a["ref_id"]
            if not conn.execute(f"SELECT 1 FROM {tabla} WHERE id = ?", (ref,)).fetchone():  # noqa: S608
                continue
            nombre = _nombre_de(conn, tabla, ref)
            try:
                with transaccion(conn):
                    if tabla == "cliente":  # los avisos solo preparados no cuentan como uso
                        conn.execute("DELETE FROM aviso WHERE cliente_id = ? AND estado = 'preparado'", (ref,))
                    elif tabla == "vehiculo":  # un vehículo con órdenes, otro dueño o kilómetros apuntados, se queda
                        usado = ("SELECT EXISTS (SELECT 1 FROM orden WHERE vehiculo_id = :v)"
                                 " OR (SELECT COUNT(*) FROM vehiculo_dueno WHERE vehiculo_id = :v) > 1"
                                 " OR EXISTS (SELECT 1 FROM vehiculo_km WHERE vehiculo_id = :v"
                                 " AND origen != 'importado')")
                        if conn.execute(usado, {"v": ref}).fetchone()[0]:
                            raise sqlite3.IntegrityError("vehículo usado")
                        conn.execute("DELETE FROM vehiculo_km WHERE vehiculo_id = ?", (ref,))
                        conn.execute("DELETE FROM vehiculo_dueno WHERE vehiculo_id = ?", (ref,))
                    elif tabla == "plato":  # con receta o ya en la carta, se queda
                        if conn.execute("SELECT en_carta = 1 OR EXISTS (SELECT 1 FROM plato_linea WHERE plato_id = :p)"
                                        " FROM plato WHERE id = :p", {"p": ref}).fetchone()[0]:
                            raise sqlite3.IntegrityError("plato usado")
                    elif tabla == "partida":  # una partida cambiada o dada de baja en el programa, se queda
                        if conn.execute("SELECT cambiado IS NOT NULL OR activa = 0 FROM partida WHERE id = ?",
                                        (ref,)).fetchone()[0]:
                            raise sqlite3.IntegrityError("partida usada")
                    elif tabla == "cita":  # una cita importada que ya se ha atendido, movido o anulado, se queda
                        cita = conn.execute("SELECT estado, llego_en, confirmada_en FROM cita WHERE id = ?",
                                            (ref,)).fetchone()
                        if cita["estado"] != "pendiente" or cita["llego_en"]:
                            raise sqlite3.IntegrityError("cita usada")
                        conn.execute("DELETE FROM aviso WHERE cita_id = ? AND estado = 'preparado'", (ref,))
                    conn.execute(f"DELETE FROM {tabla} WHERE id = ?", (ref,))  # noqa: S608
                quitadas += 1
                continue
            except sqlite3.IntegrityError:
                pass
            if tabla == "producto" and _solo_entrada_importada(conn, ref):
                p = conn.execute("SELECT stock, nombre FROM producto WHERE id = ?", (ref,)).fetchone()
                if p["stock"]:
                    stock.ajuste(conn, ref, 0, persona_id, "Importación deshecha")
                conn.execute("UPDATE producto SET activo = 0, nombre = ? WHERE id = ?",
                             (f"{p['nombre'][:60]} (importación deshecha {importacion_id})", ref))
                desactivados += 1
                quitadas += 1
                continue
            se_quedan.append(nombre)
        conn.execute("UPDATE importacion SET deshecha_en = ?, deshecha_por = ?, quitadas = ?, se_quedan = ?"
                     " WHERE id = ?", (_ahora(), persona_id, quitadas, len(se_quedan), importacion_id))
    return {"quitadas": quitadas, "se_quedan": se_quedan, "desactivados": desactivados}


def _solo_entrada_importada(conn: sqlite3.Connection, producto_id: int) -> bool:
    movs = conn.execute("SELECT motivo, nota FROM movimiento_stock WHERE producto_id = ?", (producto_id,)).fetchall()
    usado = conn.execute("SELECT 1 FROM linea_ticket WHERE tipo = 'producto' AND ref_id = ?", (producto_id,)).fetchone()
    return not usado and len(movs) == 1 and movs[0]["motivo"] == "entrada" and (movs[0]["nota"] or "").startswith(
        "Importado de")

