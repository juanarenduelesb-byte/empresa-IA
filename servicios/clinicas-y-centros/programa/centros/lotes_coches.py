"""Concesionario (K4; CO2, CO3 y CO6 en lo que no depende de fuera): lotes desde un archivo, búsquedas y lo aprendido.

**Lotes desde un CSV o un Excel.** El archivo lo baja el dueño de la subasta. El programa propone qué columna es cada
dato por su título, el dueño lo corrige y se **recuerda por subasta** (`lote_plantilla`). Hay vista previa y solo entran
las filas buenas; un lote que ya está abierto, o que ya se decidió y cierra el mismo día, no se repite. No se leen
correos ni páginas de subastas: no se ha leído el formato de ninguna y es salir a internet (fase E, D-044).

**Búsquedas.** Los coches que interesan; cada lote abierto que encaja sale con el porqué y un texto **para copiar**.
Nada se manda solo.

**Lo aprendido (CO6), con cuentas y no con IA.** Compara, en los coches que se ganaron en la mesa y ya se vendieron, lo
que se previó con lo que pasó. Se resume con la **mediana** (un coche raro no la mueve) y no se saca ninguna conclusión
con menos de `MINIMO_CONCLUIR` ventas. Nunca cambia las reglas: lo enseña y decide el dueño. Los mínimos son nuestros.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import date, datetime
from statistics import median

from . import coches, importar, venta_coches
from . import coches_cuentas as cuentas
from . import mesa_coches as mesa
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .vehiculos import _texto

MAX_FILAS = 2000
MAX_CENT = 10_000_000_000  # el mismo tope que al escribir el lote a mano (`rutas_coches._CENT`)
MINIMO_CONCLUIR = 5  # ventas para decir «te pasas» o «te quedas corto»
MINIMO_PRECIO = 3  # ventas del mismo modelo para proponer a cuánto se vendería

# (clave, etiqueta, títulos que se reconocen solos). Los títulos son los corrientes en español e inglés, no los de
# ninguna subasta concreta.
CAMPOS = [
    ("numero", "N.º de lote", ("lote", "n lote", "numero de lote", "num lote", "lot", "lot number", "referencia",
                               "ref")),
    ("marca", "Marca", ("marca", "make", "brand", "fabricante")),
    ("modelo", "Modelo", ("modelo", "model")),
    ("version", "Versión", ("version", "acabado", "motorizacion", "trim")),
    ("matricula", "Matrícula", ("matricula", "placa", "registration", "plate")),
    ("bastidor", "Bastidor", ("bastidor", "vin", "chasis", "n bastidor", "numero de bastidor")),
    ("matriculado", "Primera matriculación (fecha o año)", (
        "primera matriculacion", "fecha matriculacion", "fecha de matriculacion", "f matriculacion", "matriculacion",
        "ano", "anio", "year", "first registration")),
    ("km", "Kilómetros", ("km", "kms", "kilometros", "kilometraje", "mileage", "odometer")),
    ("combustible", "Combustible", ("combustible", "fuel", "motor")),
    ("cambio", "Cambio", ("cambio", "caja de cambios", "transmision", "gearbox", "transmission")),
    ("salida", "Precio de salida", ("precio de salida", "precio salida", "salida", "puja inicial", "precio inicial",
                                    "starting price", "start price", "precio")),
    ("cierra", "Cierra (día, o día y hora)", ("cierre", "cierra", "fin", "fecha cierre", "fecha fin", "end date",
                                              "closes")),
    ("cierra_hora", "Hora del cierre", ("hora", "hora cierre", "hora fin", "hora de cierre")),
    ("iva", "Cómo va el IVA", ("iva", "regimen", "regimen iva", "tipo iva", "vat", "fiscalidad")),
    ("venta", "Lo venderías a", ("precio de venta", "pvp", "venta prevista", "precio previsto")),
    ("danos", "Daños", ("danos", "observaciones", "comentarios", "estado", "damage", "damages")),
    ("enlace", "Enlace", ("enlace", "url", "link", "web")),
]
CLAVES = {c for c, _, _ in CAMPOS}


# --- Lotes desde un archivo (CO2) ----------------------------------------------------------------------------------

def sugerir(titulos: list[str]) -> dict[str, int]:
    norm = [importar.normaliza(t) for t in titulos]
    sugerido: dict[str, int] = {}
    for clave, _, sinonimos in CAMPOS:
        for s in sinonimos:  # por orden: el título más propio gana
            i = next((i for i, t in enumerate(norm) if t == s and i not in sugerido.values()), None)
            if i is not None:
                sugerido[clave] = i
                break
    return sugerido


def analizar(conn: sqlite3.Connection, contenido_base64: str, nombre: str, origen: str | None = None,
             hoja: str | None = None) -> dict:
    """Lee el archivo y propone las columnas: las que se asignaron la última vez para esa subasta, si caben."""
    leido = importar.leer(contenido_base64, nombre, hoja)
    filas = leido["filas"]
    ancho = max(len(f) for f in filas)
    titulos = filas[0] + [""] * (ancho - len(filas[0]))
    origen = _texto(origen, "la subasta", 80)
    p = conn.execute("SELECT * FROM lote_plantilla WHERE origen = ?", (origen,)).fetchone() if origen else None
    guardadas = json.loads(p["columnas"]) if p else {}
    usa = bool(guardadas) and max(guardadas.values()) < ancho
    return {"hojas": leido["hojas"], "hoja": leido["hoja"], "titulos": titulos, "filas": len(filas) - 1,
            "muestra": [f + [""] * (ancho - len(f)) for f in filas[1:6]],
            "columnas": guardadas if usa else sugerir(titulos), "recordada": usa,
            "con_titulos": bool(p["con_titulos"]) if usa else True,
            "tributacion": p["tributacion"] if p else "rebu",
            "campos": [{"clave": c, "etiqueta": e} for c, e, _ in CAMPOS]}


def _tributacion(texto: str, por_defecto: str) -> str:
    t = f" {importar.normaliza(texto or '')} "
    if t == "  ":
        return por_defecto
    if any(f" {x} " in t for x in ("rebu", "margen", "margin", "bienes usados")):
        return "rebu"
    if any(f" {x} " in t for x in ("iva", "vat", "general", "21", "desglosado", "deducible")):
        # «sin IVA» o «IVA no deducible» dicen lo contrario de «IVA»: mejor preguntar que acertar a medias.
        if any(f" {x} " in t for x in ("no", "sin", "non", "not")):
            raise DatoNoValido(f"IVA: «{texto}» no está claro. Escribe «REBU» o «IVA».")
        return "iva"
    raise DatoNoValido(f"IVA: «{texto}» no se reconoce. Escribe «REBU» o «IVA».")


def _cambio(texto: str) -> str | None:
    t = importar.normaliza(texto or "")
    if not t:
        return None
    if t.startswith("man"):
        return "manual"
    if t.startswith("aut"):
        return "automatico"
    raise DatoNoValido(f"Cambio: «{texto}» no se reconoce (manual o automático).")


def _matriculado(texto: str) -> tuple[str | None, bool]:
    """La fecha y si solo se sabe el año. Con solo el año se guarda el 1 de enero y se marca: al pasar al stock no se
    copia, para que un día inventado no acabe en la factura."""
    t = (texto or "").strip()
    if re.fullmatch(r"(19|20)\d{2}", t):
        return f"{t}-01-01", True
    return importar.fecha(t, "Primera matriculación"), False


def _cierra(dia: str, hora: str) -> str | None:
    dia, hora = (dia or "").strip(), (hora or "").strip()
    if not dia:
        return None
    if re.fullmatch(r"0?\.\d+", hora):  # Excel guarda la hora como fracción del día
        minutos = round(float(hora) * 1440)
        hora = f"{minutos // 60}:{minutos % 60:02d}"
    m = (re.search(r"[ T](\d{1,2}):(\d{2})", dia)
         or re.fullmatch(r"(\d{1,2})[:.](\d{2})(?::\d{2})?\s*(?:h|horas)?", hora.lower()))
    if hora and not m:
        raise DatoNoValido(f"Hora del cierre: «{hora}» no es una hora (usa 18:30).")
    h, minuto = (int(m[1]), int(m[2])) if m else (23, 59)
    if h > 23 or minuto > 59:
        raise DatoNoValido(f"Hora del cierre: «{hora or dia}» no es una hora (usa 18:30).")
    d = importar.fecha(dia, "Cierra")
    if d < "2000":
        # `fecha` lee «05/01/27» como 1927 si aún no ha llegado 2027 (piensa en nacimientos). Una subasta no es de 1927.
        if re.match(r"\d{4}|\d{1,2}\D\d{1,2}\D\d{4}", dia):
            raise DatoNoValido(f"Cierra: «{dia}» es de hace demasiado.")
        d = f"20{d[2:]}"
    return f"{d}T{h:02d}:{minuto:02d}"


def _miles(texto: str) -> str:
    """En una subasta, «12,500» son doce mil quinientos: nadie pone un coche a doce euros y medio."""
    t = re.sub(r"(?i)[€\s]|eur(os)?", "", texto)
    return t.replace(",", "") if re.fullmatch(r"[1-9]\d{0,2}(,\d{3})+", t) else texto


def _lote(c: dict[str, str], origen: str, tributacion: str) -> dict:
    matriculado, solo_anio = _matriculado(c.get("matriculado", ""))
    d = {"origen": origen, "numero": c.get("numero") or None, "marca": c.get("marca"), "modelo": c.get("modelo"),
         "version": c.get("version") or None, "matricula": c.get("matricula") or None,
         "bastidor": c.get("bastidor") or None, "matriculado": matriculado, "solo_anio": solo_anio,
         "km": importar.entero(re.sub(r"(?i)\s*kms?\.?$", "", c.get("km", "")), "Kilómetros", 0, 3_000_000),
         "combustible": importar._combustible(c.get("combustible", "")), "cambio": _cambio(c.get("cambio", "")),
         "salida_cent": importar.centimos(_miles(c.get("salida", "")), "Precio de salida", MAX_CENT) or None,
         "venta_prevista_cent": importar.centimos(_miles(c.get("venta", "")), "Lo venderías a", MAX_CENT) or None,
         "cierra": _cierra(c.get("cierra", ""), c.get("cierra_hora", "")),
         "tributacion": _tributacion(c.get("iva", ""), tributacion), "danos": c.get("danos") or None,
         "enlace": c.get("enlace") or None}
    v = mesa._limpiar(d)
    for clave, nombre in (("marca", "la marca"), ("modelo", "el modelo")):
        if not v.get(clave):
            raise DatoNoValido(f"Falta {nombre}.")
    return d


def importar_lotes(conn: sqlite3.Connection, contenido_base64: str, nombre: str, origen: str, columnas: dict[str, int],
                   tributacion: str, persona_id: int, con_titulos: bool = True, hoja: str | None = None,
                   guardar: bool = False, momento: datetime | None = None) -> dict:
    """La vista previa y, con `guardar`, también el alta: la misma comprobación en las dos. Las filas buenas entran
    todas o ninguna."""
    origen = _texto(origen, "la subasta", 80, obligatorio=True)
    if len(origen) < 2:
        raise DatoNoValido("Escribe de qué subasta es el archivo.")
    if tributacion not in cuentas.TRIBUTACION:
        raise DatoNoValido("Di cómo va el IVA de los lotes que no lo digan.")
    if set(columnas) - CLAVES:
        raise DatoNoValido("Hay una columna asignada a un dato que no existe.")
    if len(set(columnas.values())) != len(columnas):
        raise DatoNoValido("Una columna está asignada a dos datos.")
    for clave in ("marca", "modelo"):
        if clave not in columnas:
            raise DatoNoValido("Di qué columna es la marca y cuál el modelo.")
    filas = importar.leer(contenido_base64, nombre, hoja)["filas"][1 if con_titulos else 0:]
    if len(filas) > MAX_FILAS:
        raise DatoNoValido(f"El archivo tiene más de {MAX_FILAS:,} lotes: pártelo en varios.".replace(",", "."))
    abiertos = conn.execute("SELECT origen, numero, matricula, bastidor FROM lote WHERE estado IN (?, ?)",
                            mesa.ABIERTOS).fetchall()
    vistos = {("n", x["origen"].casefold(), x["numero"].casefold()) for x in abiertos if x["numero"]}
    vistos |= {(k, x[k]) for x in abiertos for k in ("matricula", "bastidor") if x[k]}
    # Los que ya se decidieron: el mismo número, matrícula o bastidor, cerrando el mismo día, es el mismo lote (el
    # archivo de mañana los vuelve a traer). Si cierra otro día, es otra subasta y entra.
    decididos = {}
    for x in conn.execute("SELECT origen, numero, matricula, bastidor, estado, substr(cierra, 1, 10) AS dia FROM lote"
                          " WHERE estado NOT IN (?, ?) AND cierra IS NOT NULL ORDER BY id", mesa.ABIERTOS):
        suyas = [("n", x["origen"].casefold(), x["numero"].casefold())] if x["numero"] else []
        suyas += [(k, x[k]) for k in ("matricula", "bastidor") if x[k]]
        decididos |= {(k, x["dia"]): mesa.ESTADOS[x["estado"]].lower() for k in suyas}
    r = reglas = mesa.reglas(conn)
    salida, buenos = [], []
    for i, f in enumerate(filas, 2 if con_titulos else 1):
        celdas = {k: (f[c].strip() if c < len(f) else "") for k, c in columnas.items()}
        fila = {"fila": i, "texto": " ".join(x for x in (celdas.get("marca"), celdas.get("modelo"),
                                                         celdas.get("version")) if x),
                "numero": celdas.get("numero") or None, "estado": "entra", "motivo": None, "puja_maxima_cent": None}
        try:
            d = _lote(celdas, origen, tributacion)
            v = mesa._limpiar(d)
            claves = {("n", origen.casefold(), v["numero"].casefold())} if v["numero"] else set()
            claves |= {(k, v[k]) for k in ("matricula", "bastidor") if v[k]}
            if claves & vistos:
                fila.update(estado="ya_esta", motivo="Ya está abierto o repetido en el archivo")
            elif antes := next((decididos[k, (v["cierra"] or "")[:10]] for k in claves
                                if (k, (v["cierra"] or "")[:10]) in decididos), None):
                fila.update(estado="ya_esta", motivo=f"Ya lo tienes como {antes}")
            else:
                vistos |= claves
                buenos.append(d)
                if r and v["venta_prevista_cent"] and v["tributacion"] != "fuera":
                    fila["puja_maxima_cent"] = mesa.puja_maxima({**v, "puja_con_iva": 0}, reglas)
        except DatoNoValido as e:
            fila.update(estado="error", motivo=str(e))
        salida.append(fila)
    cuantos = {e: sum(x["estado"] == e for x in salida) for e in ("entra", "ya_esta", "error")}
    if guardar:
        if not buenos:
            raise DatoNoValido("No hay ningún lote nuevo que dar de alta.")
        with transaccion(conn):
            for d in buenos:
                mesa.crear(conn, {k: x for k, x in d.items() if x is not None}, persona_id, momento)
            conn.execute(
                "INSERT INTO lote_plantilla (origen, columnas, con_titulos, tributacion, persona_id, momento)"
                " VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (origen) DO UPDATE SET columnas = excluded.columnas,"
                " con_titulos = excluded.con_titulos, tributacion = excluded.tributacion,"
                " persona_id = excluded.persona_id, momento = excluded.momento",
                (origen, json.dumps(columnas, sort_keys=True), int(con_titulos), tributacion, persona_id,
                 (momento or datetime.now()).isoformat(timespec="seconds")))
    return {"filas": salida, "cuantos": cuantos, "guardado": guardar}


# --- Búsquedas (CO3) -----------------------------------------------------------------------------------------------

def _palabras(texto: str | None) -> list[str]:
    return [p for p in (importar.normaliza(x) for x in (texto or "").split(",")) if p]


def guardar_busqueda(conn: sqlite3.Connection, datos: dict, persona_id: int, busqueda_id: int | None = None,
                     momento: datetime | None = None) -> int:
    v = {"nombre": _texto(datos.get("nombre"), "el nombre", 60, obligatorio=True),
         "marcas": _texto(datos.get("marcas"), "las marcas", 300),
         "modelos": _texto(datos.get("modelos"), "los modelos", 300),
         "combustible": datos.get("combustible") or None, "cambio": datos.get("cambio") or None,
         "anio_min": datos.get("anio_min"), "km_max": datos.get("km_max"),
         "salida_max_cent": datos.get("salida_max_cent"), "en_precio": int(bool(datos.get("en_precio"))),
         "activa": int(datos.get("activa", True) is not False)}
    if len(v["nombre"]) < 2:
        raise DatoNoValido("Ponle un nombre a la búsqueda.")
    if v["combustible"] not in (None, *coches.COMBUSTIBLES) or v["cambio"] not in (None, *coches.CAMBIOS):
        raise DatoNoValido("El combustible o el cambio no son de la lista.")
    for clave, minimo, maximo in (("anio_min", 1900, 2100), ("km_max", 0, 3_000_000),
                                  ("salida_max_cent", 1, 10_000_000_000)):
        x = v[clave]
        if x is not None and (isinstance(x, bool) or not isinstance(x, int) or not minimo <= x <= maximo):
            raise DatoNoValido("El año, los kilómetros o el precio de la búsqueda no son válidos.")
    if not any(v[k] is not None for k in ("marcas", "modelos", "combustible", "cambio", "anio_min", "km_max",
                                          "salida_max_cent")) and not v["en_precio"]:
        raise DatoNoValido("Di al menos una cosa que buscas: si no, encajarían todos los lotes.")
    otra = conn.execute("SELECT id FROM lote_busqueda WHERE nombre = ?", (v["nombre"],)).fetchone()
    if otra and otra["id"] != busqueda_id:
        raise DatoNoValido(f"Ya hay una búsqueda que se llama «{v['nombre']}».")
    if busqueda_id is None:
        v |= {"persona_id": persona_id, "momento": (momento or datetime.now()).isoformat(timespec="seconds")}
        return conn.execute(f"INSERT INTO lote_busqueda ({', '.join(v)})"  # noqa: S608
                            f" VALUES ({', '.join('?' * len(v))})", tuple(v.values())).lastrowid
    if not conn.execute("UPDATE lote_busqueda SET " + ", ".join(f"{k} = ?" for k in v) + " WHERE id = ?",  # noqa: S608
                        (*v.values(), busqueda_id)).rowcount:
        raise NoEncontrado(f"No existe la búsqueda {busqueda_id}.")
    return busqueda_id


def borrar_busqueda(conn: sqlite3.Connection, busqueda_id: int) -> None:
    if not conn.execute("DELETE FROM lote_busqueda WHERE id = ?", (busqueda_id,)).rowcount:
        raise NoEncontrado(f"No existe la búsqueda {busqueda_id}.")


def busquedas(conn: sqlite3.Connection) -> list[dict]:
    return [dict(f) for f in conn.execute("SELECT * FROM lote_busqueda ORDER BY nombre")]


def encaja(b: dict, lote: dict) -> list[str] | None:
    """Los motivos por los que encaja, o None. Si la búsqueda pide un dato y el lote no lo trae, no encaja: se diría
    que cumple algo que no se sabe."""
    motivos = []
    for clave, campo in (("marcas", "marca"), ("modelos", "modelo")):
        if _palabras(b[clave]):
            texto = f" {importar.normaliza(lote[campo])} "
            hallada = next((p for p in _palabras(b[clave]) if f" {p} " in texto), None)
            if hallada is None:
                return None
            motivos.append(lote[campo])
    for clave, tabla in (("combustible", coches.COMBUSTIBLES), ("cambio", coches.CAMBIOS)):
        if b[clave]:
            if lote[clave] != b[clave]:
                return None
            motivos.append(tabla[b[clave]].lower())
    if b["anio_min"] is not None:
        if not lote["matriculado"] or int(lote["matriculado"][:4]) < b["anio_min"]:
            return None
        motivos.append(f"de {lote['matriculado'][:4]}")
    if b["km_max"] is not None:
        if lote["km"] is None or lote["km"] > b["km_max"]:
            return None
        motivos.append(f"{lote['km']:,} km".replace(",", "."))
    if b["salida_max_cent"] is not None:
        if not lote["salida_cent"] or lote["salida_cent"] > b["salida_max_cent"]:
            return None
        motivos.append(f"sale a {coches._euros(lote['salida_cent'])} €")
    if b["en_precio"]:
        if not lote["salida_cent"] or not lote["puja_maxima_cent"] or lote["salida_cent"] > lote["puja_maxima_cent"]:
            return None
        motivos.append("la salida cabe en tu máxima")
    return motivos


def _aviso(x: dict, nombre: str) -> str:
    partes = [f"{x['marca']} {x['modelo']}" + (f" {x['version']}" if x["version"] else ""),
              f"{x['matriculado'][:4]}" if x["matriculado"] else None,
              f"{x['km']:,} km".replace(",", ".") if x["km"] is not None else None]
    texto = f"{nombre}: {', '.join(p for p in partes if p)}. {x['origen']}" + (
        f", lote {x['numero']}" if x["numero"] else "") + "."
    if x["cierra"]:
        texto += f" Cierra el {venta_coches._es(x['cierra'])} a las {x['cierra'][11:]}."
    if x["salida_cent"]:
        texto += f" Sale a {coches._euros(x['salida_cent'])} €."
    if x["puja_maxima_cent"]:
        texto += f" Tu puja máxima: {coches._euros(x['puja_maxima_cent'])} €."
    return texto + (f" {x['enlace']}" if x["enlace"] else "")


def que_encajan(conn: sqlite3.Connection, ahora: datetime | None = None) -> list[dict]:
    """Los lotes en estudio que siguen abiertos y encajan con alguna búsqueda activa, con el aviso para copiar."""
    activas = [b for b in busquedas(conn) if b["activa"]]
    salida = []
    for x in mesa.lista(conn, "estudio", ahora) if activas else []:
        if x["cerrado"]:
            continue
        hallazgos = [(b["nombre"], m) for b in activas if (m := encaja(b, x)) is not None]
        if hallazgos:
            salida.append({**{k: x[k] for k in ("id", "marca", "modelo", "version", "origen", "numero", "cierra",
                                                "salida_cent", "puja_maxima_cent", "km", "matriculado")},
                           "busquedas": [{"nombre": n, "motivos": m} for n, m in hallazgos],
                           "aviso": _aviso(x, hallazgos[0][0])})
    return salida


# --- Lo aprendido (CO6) --------------------------------------------------------------------------------------------

def vendidos_parecidos(conn: sqlite3.Connection, marca: str, modelo: str) -> dict:
    """A cuánto ha vendido la casa ese mismo modelo. Propone la mediana solo con `MINIMO_PRECIO` ventas o más: es lo
    que pasó aquí, no el precio de mercado, y no mira año ni kilómetros (por eso se enseñan)."""
    m, n = importar.normaliza(marca or ""), importar.normaliza(modelo or "")
    ventas = [dict(f) for f in conn.execute(
        "SELECT c.id AS coche_id, c.marca, c.modelo, c.version, c.matriculado, c.km, v.precio_cent, f.fecha"
        " FROM coche_venta v JOIN factura f ON f.id = v.factura_id JOIN coche c ON c.id = v.coche_id"
        " WHERE NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = v.factura_id) ORDER BY f.fecha DESC,"
        " v.id DESC")
        if importar.normaliza(f["marca"]) == m and importar.normaliza(f["modelo"]) == n]
    return {"ventas": ventas[:10], "numero": len(ventas), "minimo": MINIMO_PRECIO,
            "propuesta_cent": round(median(v["precio_cent"] for v in ventas)) if len(ventas) >= MINIMO_PRECIO else None}


def _pct(real: int, previsto: int) -> float | None:
    return round((real - previsto) * 100 / previsto, 1) if previsto else None


def previsto_y_real(conn: sqlite3.Connection, hoy: date) -> dict:
    """Cada coche que salió de la mesa y se ha vendido: lo que se esperaba al ganarlo y lo que pasó."""
    filas = []
    for x in conn.execute(
            "SELECT l.id AS lote_id, l.coche_id, k.puja_cent, k.venta_prevista_cent, k.gastos_cent, k.dias_previstos,"
            " k.margen_cent, k.cuenta FROM lote l JOIN lote_calculo k ON k.id = (SELECT MAX(id) FROM lote_calculo WHERE"
            " lote_id = l.id AND accion = 'ganado') WHERE l.coche_id IS NOT NULL ORDER BY l.id"):
        v = venta_coches.venta_vigente(conn, x["coche_id"])
        if not v:
            continue
        real = venta_coches.resultado_real(conn, v)
        c = coches._fila(conn, x["coche_id"])
        compra = conn.execute("SELECT fecha FROM coche_compra WHERE id = ?", (v["compra_id"],)).fetchone()[0]
        # Lo que se apunta en la ficha son facturas: los imprevistos y los días en casa de la mesa no lo son. Para
        # comparar lo mismo con lo mismo, los días en casa (una estimación, no una factura) no entran en lo previsto.
        estancia = sum(g["cent"] for g in json.loads(x["cuenta"])["gastos_detalle"] if g["tipo"] == "estancia")
        previstos = x["gastos_cent"] - estancia
        dias = (date.fromisoformat(v["fecha"]) - date.fromisoformat(compra)).days
        filas.append({"coche_id": c["id"], "coche": f"{c['marca']} {c['modelo']}", "referencia": c["referencia"],
                      "fecha": v["fecha"], "venta_prevista_cent": x["venta_prevista_cent"],
                      "venta_cent": v["precio_cent"],
                      "venta_pct": _pct(v["precio_cent"], x["venta_prevista_cent"]),
                      "gastos_previstos_cent": previstos, "gastos_cent": real["gastos_cent"],
                      "gastos_de_mas_cent": real["gastos_cent"] - previstos,
                      "dias_previstos": x["dias_previstos"], "dias": dias, "dias_de_mas": dias - x["dias_previstos"],
                      "margen_previsto_cent": x["margen_cent"] + estancia, "margen_cent": real["margen_neto_cent"]})
    resumen, consejos = None, []
    if filas:
        resumen = {"venta_pct": round(median(f["venta_pct"] for f in filas), 1),
                   "gastos_de_mas_cent": round(median(f["gastos_de_mas_cent"] for f in filas)),
                   "dias_de_mas": round(median(f["dias_de_mas"] for f in filas)),
                   "margen_de_menos_cent": round(median(f["margen_previsto_cent"] - f["margen_cent"] for f in filas))}
    if len(filas) >= MINIMO_CONCLUIR:
        n = len(filas)
        if resumen["venta_pct"] <= -2:
            consejos.append(f"En tus {n} coches de la mesa, la mitad se vendió por lo menos un"
                            f" {abs(resumen['venta_pct']):g} % por debajo de lo que esperabas".replace(".", ",")
                            + ". Prueba la cuenta con un precio de venta más bajo.")
        if resumen["gastos_de_mas_cent"] >= 5_000:
            consejos.append(f"Los gastos se te van {coches._euros(resumen['gastos_de_mas_cent'])} € por encima de tus"
                            " reglas (mediana): sube la puesta a punto o los imprevistos.")
        if resumen["dias_de_mas"] >= 7:
            consejos.append(f"Tardas {resumen['dias_de_mas']} días más de lo previsto (mediana): sube los días de tus"
                            " reglas.")
        if not consejos:
            consejos.append(f"Tus reglas aciertan: en tus {n} coches de la mesa, lo previsto y lo real van cerca.")
    return {"coches": filas, "numero": len(filas), "minimo": MINIMO_CONCLUIR, "resumen": resumen, "consejos": consejos}
