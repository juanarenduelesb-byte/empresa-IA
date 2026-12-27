"""Presupuestos (B2, PR2, PR9 y PR10): el logo, la aceptación del cliente y el PDF.

- **Aceptar.** El cliente, o quien firma en su nombre, firma con el dedo en la pantalla dentro de la validez y elige las
  líneas opcionales; o se apunta que lo aceptó en papel, con su fecha y sin firma guardada. El documento de aceptación
  lleva la huella del presupuesto, lo que elige y el total que acepta. Después no cambia (migración `presupuestos`).
- **Empezar antes de los 14 días** (RDLeg 1/2007, art. 99.3): si quien contrata puede desistir, al firmar se pregunta si
  quiere que se empiece antes; si dice que sí, el documento lleva su petición expresa y su declaración de que, cuando el
  trabajo esté hecho del todo, pierde ese derecho. Si dice que no, dice hasta qué día no conviene empezar.
- **Anular lo aceptado** (`anular`): el cliente ejerce su derecho a desistir, dentro de su plazo, o lo dejan los dos de
  acuerdo. Lo firmado no cambia; se apunta aparte con el día en que lo comunicó.
- **El borrador vuelve a lo firmado**: si había cambios sin presentar, se pierden, y lo que se ve es lo que vale.
- **PDF** (`pdf_sencillo.py`, sin librería nueva): sale de lo guardado, con el logo de hoy. No es una factura.
Borrador para abogado: `servicios/empresas-y-autonomos/presupuestos/normativa.md`.
"""

from __future__ import annotations

import base64
import binascii
import json
import sqlite3
from datetime import date, datetime, timedelta

from . import pdf_sencillo
from . import presupuestos as pr
from .consentimientos import huella, leer_firma
from .db import transaccion
from .errores import DatoNoValido
from .presupuesto_obra import _dia, _eur, _texto, num

LOGO_MAX, LOGO_LADO = 600_000, 2000
ANULAR = {"desistimiento": "El cliente ha desistido dentro de su plazo", "acuerdo": "Lo habéis dejado de acuerdo"}
DEVOLVER_DIAS = 14  # RDLeg 1/2007, anexo I.A: devolver lo cobrado en 14 días naturales desde que lo comunica


# --- Logo ----------------------------------------------------------------------------------------------------------

def guardar_logo(conn: sqlite3.Connection, jpeg_base64: str | None, momento: datetime | None = None) -> None:
    """Pone el logo (JPEG en base64) o, con None, lo quita."""
    if jpeg_base64 is None:
        conn.execute("DELETE FROM pres_logo")
        return
    try:
        datos = base64.b64decode(jpeg_base64.strip().removeprefix("data:image/jpeg;base64,"), validate=True)
    except (binascii.Error, ValueError):
        raise DatoNoValido("El logo no llega bien.") from None
    if not 100 <= len(datos) <= LOGO_MAX:
        raise DatoNoValido("El logo está vacío o pesa demasiado (hasta 600 KB).")
    try:
        ancho, alto, canales = pdf_sencillo.medidas_jpeg(datos)
    except (ValueError, IndexError):
        raise DatoNoValido("El logo tiene que ser una imagen JPEG.") from None
    if max(ancho, alto) > LOGO_LADO or canales not in (1, 3):
        raise DatoNoValido(f"El logo tiene como mucho {LOGO_LADO} píxeles de lado y colores normales (RGB).")
    conn.execute("INSERT INTO pres_logo (id, jpeg, ancho, alto, cambiado) VALUES (1, ?, ?, ?, ?) ON CONFLICT (id) DO"
                 " UPDATE SET jpeg = excluded.jpeg, ancho = excluded.ancho, alto = excluded.alto, cambiado ="
                 " excluded.cambiado", (datos, ancho, alto, (momento or datetime.now()).isoformat(timespec="seconds")))


def logo(conn: sqlite3.Connection) -> str | None:
    f = conn.execute("SELECT jpeg FROM pres_logo").fetchone()
    return "data:image/jpeg;base64," + base64.b64encode(f["jpeg"]).decode() if f else None


# --- Aceptar -------------------------------------------------------------------------------------------------------

def fin_desistimiento(d: dict, celebrado: date) -> date | None:
    """Último día para desistir si el contrato se celebra ese día (arts. 102.1 y 104.a). None si no hay ese derecho."""
    dias = pr.DESISTIMIENTO.get(d["contrato"])
    return celebrado + timedelta(days=dias) if dias else None


def componer_aceptacion(d: dict, lineas: list[dict], v: dict) -> str:
    """Lo que firma el cliente. `v`: huella del presupuesto, firmante, cuándo, cómo, y si pide empezar antes."""
    elegidas = [ln for ln in lineas if ln["opcional"] and ln["elegida"]]
    fuera = [ln for ln in lineas if ln["opcional"] and not ln["elegida"]]
    t = pr._suma_elegidas(d, lineas)
    cliente = d["cliente"]["nombre"]
    quien = f"{v['firmante_nombre']}, en nombre de {cliente}" if v["firmante_autorizado"] else v["firmante_nombre"]
    cuando = v["decidido_en"]
    texto = [f"ACEPTACIÓN DEL PRESUPUESTO {d['numero']}" + (f", versión {d['version']}" if d["version"] > 1 else ""),
             f"{d['emisor']['nombre']} · NIF {d['emisor']['nif']}", f"Trabajo: {d['titulo']}", ""]
    if elegidas:
        texto += ["Con estas líneas opcionales:", *[f"- {ln['descripcion']}: {_eur(ln['importe_cent'])} sin IVA"
                                                    for ln in elegidas]]
    if fuera:
        texto += ["Sin estas líneas opcionales:", *[f"- {ln['descripcion']}" for ln in fuera]]
    texto += [f"Total aceptado, con impuestos: {_eur(t['total_cent'])}"
              + (f", {pr.CADA[d['cada']]}" if d.get("cada") else ""),
              f"Huella SHA-256 del presupuesto: {v['documento_sha256']}", ""]
    fin = fin_desistimiento(d, date.fromisoformat(cuando[:10]))
    if fin and v["empezar_antes"] and v["aceptado_medio"] == "papel":
        # No lo dice el cliente aquí: lo que vale es lo que ponga el papel, y el programa no lo ha visto.
        texto += ["Se apunta que en el papel pide expresamente que el trabajo empiece antes de que acabe el plazo para"
                  f" desistir ({_dia(fin.isoformat())}) y declara que, cuando esté completamente hecho, habrá perdido"
                  " su derecho de desistimiento (Real Decreto Legislativo 1/2007, arts. 99.3 y 103.a).", ""]
    elif fin and v["empezar_antes"]:
        texto += ["Pido expresamente que el trabajo empiece antes de que acabe el plazo para desistir"
                  f" ({_dia(fin.isoformat())}). Sé que, cuando esté completamente hecho, habré perdido mi derecho de"
                  " desistimiento, y que si desisto antes pagaré la parte ya hecha (Real Decreto Legislativo 1/2007,"
                  " arts. 99.3, 103.a y 108).", ""]
    elif fin:
        texto += [f"No pide que se empiece antes de que acabe el plazo para desistir ({_dia(fin.isoformat())}).", ""]
    if v["aceptado_medio"] == "firma":
        texto.append(f"Firma: {quien}, el {_dia(cuando)} a las {cuando[11:16]}.")
    else:
        texto.append(f"Aceptado en papel por {quien} el {_dia(cuando)}. El papel firmado lo guarda el negocio.")
    return "\n".join(texto)


def aceptar(conn: sqlite3.Connection, version_id: int, persona_id: int, firmante_nombre: str, medio: str = "firma",
            firma_base64: str | None = None, autorizado: bool = False, opcionales: list[int] | None = None,
            empezar_antes: bool | None = None, fecha_papel: str | None = None,
            momento: datetime | None = None) -> None:
    """El cliente acepta esa versión, con las líneas opcionales que elija (`opcionales`: sus números)."""
    momento = momento or datetime.now()
    with transaccion(conn):
        v = pr.version(conn, version_id)
        pr.exige_abierta(v)
        d = json.loads(v["datos"])
        dia = momento.date()
        if medio == "papel":
            try:
                dia = date.fromisoformat(fecha_papel or "")
            except ValueError:
                raise DatoNoValido("Di qué día lo firmó en papel.") from None
            if not v["presentado_en"][:10] <= dia.isoformat() <= momento.date().isoformat():
                raise DatoNoValido("El día del papel va entre el día en que se presentó y hoy.")
        elif medio != "firma":
            raise DatoNoValido("Se acepta con firma en la pantalla o en papel.")
        if dia.isoformat() > v["valido_hasta"]:
            raise DatoNoValido(f"El presupuesto {v['numero']} valía hasta el {_dia(v['valido_hasta'])}: preséntalo otra"
                               " vez.")
        firmante = _texto(firmante_nombre, "el nombre de quien acepta", 120, minimo=2)
        if not firmante:
            raise DatoNoValido("Escribe el nombre de quien acepta.")
        lineas = pr.lineas_version(conn, version_id)
        posibles = {ln["numero"] for ln in lineas if ln["opcional"]}
        elegidas = set(opcionales or [])
        if elegidas - posibles:
            raise DatoNoValido("Solo se eligen las líneas opcionales de este presupuesto.")
        if pr.DESISTIMIENTO.get(d["contrato"]):
            if not isinstance(empezar_antes, bool):
                raise DatoNoValido("Pregunta si quiere que empieces antes de que acabe su plazo para desistir: si es"
                                   " que sí, tiene que pedirlo expresamente (RDLeg 1/2007, art. 99.3).")
        else:
            empezar_antes = None
        firma = leer_firma(firma_base64 or "") if medio == "firma" else None
        for ln in lineas:
            ln["elegida"] = int(ln["numero"] in elegidas) if ln["opcional"] else None
        cuando = (momento if medio == "firma" else datetime.combine(dia, datetime.min.time())
                  ).isoformat(timespec="seconds")
        datos = {"firmante_nombre": firmante, "firmante_autorizado": int(bool(autorizado)), "decidido_en": cuando,
                 "aceptado_medio": medio, "empezar_antes": None if empezar_antes is None else int(empezar_antes)}
        doc = componer_aceptacion(d, lineas, {**datos, "documento_sha256": v["documento_sha256"]})
        conn.executemany("UPDATE pres_version_linea SET elegida = ? WHERE id = ?",
                         [(ln["elegida"], ln["id"]) for ln in lineas if ln["opcional"]])
        datos |= {"estado": "aceptado", "decidido_por": persona_id, "aceptacion_documento": doc,
                  "aceptado_total_cent": pr._suma_elegidas(d, lineas)["total_cent"],
                  "aceptacion_sha256": huella(doc.encode("utf-8")), "firma_png": firma,
                  "firma_sha256": huella(firma) if firma else None}
        conn.execute(f"UPDATE pres_version SET {', '.join(f'{k} = ?' for k in datos)} WHERE id = ?",  # noqa: S608
                     (*datos.values(), version_id))
        _borrador_como_lo_firmado(conn, v["pres_id"], d, lineas, momento)


def anular(conn: sqlite3.Connection, version_id: int, persona_id: int, motivo: str, dia: str | None = None,
           nota: str | None = None, momento: datetime | None = None) -> None:
    """Un presupuesto aceptado que al final no se hace. `dia`: cuándo lo comunicó el cliente (hoy si no se dice)."""
    momento = momento or datetime.now()
    if motivo not in ANULAR:
        raise DatoNoValido("Di si el cliente ha desistido en su plazo o si lo habéis dejado de acuerdo.")
    with transaccion(conn):
        v = pr.version(conn, version_id)
        if v["estado"] != "aceptado":
            raise DatoNoValido("Solo se anula un presupuesto aceptado. Si no lo quiere, apúntalo como perdido.")
        if pr.anulacion(conn, version_id):
            raise DatoNoValido(f"El presupuesto {v['numero']} ya está anulado.")
        from . import gestion_factura  # GT1; usa este módulo: se importa aquí para no hacer un ciclo
        if (q := conn.execute("SELECT hasta FROM gestion_cuota WHERE version_id = ?", (version_id,)).fetchone()) and (
                q["hasta"] is None):
            raise DatoNoValido(f"El presupuesto {v['numero']} tiene cuotas en marcha: termínalas antes.")
        if facturas := gestion_factura.vigentes(conn, version_id):
            raise DatoNoValido(f"El presupuesto {v['numero']} está facturado ({gestion_factura._codigos(facturas)}):"
                               " rectifica antes la factura.")
        try:
            cuando = date.fromisoformat(dia) if dia else momento.date()
        except ValueError:
            raise DatoNoValido("El día en que te lo dijo no es válido.") from None
        aceptado = date.fromisoformat(v["decidido_en"][:10])
        if not aceptado <= cuando <= momento.date():
            raise DatoNoValido("El día en que te lo dijo va entre el día en que aceptó y hoy.")
        if motivo == "desistimiento":
            fin = fin_desistimiento(json.loads(v["datos"]), aceptado)
            if fin is None:
                raise DatoNoValido("Según lo que pusiste al presentarlo, este cliente no tiene plazo para desistir: si"
                                   " lo dejáis, apúntalo de acuerdo entre los dos.")
            if cuando > fin:
                raise DatoNoValido(f"El plazo para desistir acabó el {_dia(fin.isoformat())}. Cuenta el día en que lo"
                                   " mandó, no el día en que lo leíste; si fue después, apúntalo de acuerdo entre los"
                                   " dos.")
        conn.execute("INSERT INTO pres_anulacion (version_id, motivo, dia, nota, momento, persona_id)"
                     " VALUES (?, ?, ?, ?, ?, ?)",
                     (version_id, motivo, cuando.isoformat(), _texto(nota, "la nota", 300),
                      momento.isoformat(timespec="seconds"), persona_id))


def _borrador_como_lo_firmado(conn: sqlite3.Connection, pres_id: int, d: dict, lineas: list[dict],
                              momento: datetime) -> None:
    conn.execute("UPDATE pres SET titulo = ?, lugar = ?, descuento_bp = ?, retencion_bp = ?, validez_dias = ?,"
                 " condiciones = ?, contrato = ?, sin_iva_motivo = COALESCE(?, sin_iva_motivo), cada = ?, cambiado = ?"
                 " WHERE id = ?",
                 (*(d[k] for k in ("titulo", "lugar", "descuento_bp", "retencion_bp", "validez_dias", "condiciones",
                                   "contrato", "sin_iva_motivo")), d.get("cada"),
                  momento.isoformat(timespec="seconds"), pres_id))
    conn.execute("DELETE FROM pres_linea WHERE pres_id = ?", (pres_id,))
    general = conn.execute("SELECT iva_bp FROM pres WHERE id = ?", (pres_id,)).fetchone()[0]
    conn.executemany(
        "INSERT INTO pres_linea (pres_id, partida_id, descripcion, unidad, cantidad_mil, precio_cent, descuento_bp,"
        " iva_bp, opcional, origen, orden) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(pres_id, ln["partida_id"], ln["descripcion"], ln["unidad"], ln["cantidad_mil"], ln["precio_cent"],
          ln["descuento_bp"], None if ln["iva_bp"] == general else ln["iva_bp"], int(ln["opcional"]),
          "tarifa" if ln["partida_id"] else "mano", ln["numero"]) for ln in lineas])


def verificar(conn: sqlite3.Connection, version_id: int) -> bool:
    """El presupuesto y, si está aceptado, la aceptación, su total y la firma son los que se guardaron."""
    if not pr.verificar(conn, version_id):
        return False
    v = pr.version(conn, version_id)
    if v["estado"] != "aceptado":
        return True
    d, lineas = json.loads(v["datos"]), pr.lineas_version(conn, version_id)
    return (componer_aceptacion(d, lineas, dict(v)) == v["aceptacion_documento"]
            and huella(v["aceptacion_documento"].encode("utf-8")) == v["aceptacion_sha256"]
            and pr._suma_elegidas(d, lineas)["total_cent"] == v["aceptado_total_cent"]
            and (v["firma_png"] is None or huella(v["firma_png"]) == v["firma_sha256"]))


def documento(conn: sqlite3.Connection, version_id: int, hoy: date | None = None) -> dict:
    """La versión para verla: lo presentado, el logo y, si está aceptada, la aceptación con su firma."""
    d = pr.documento(conn, version_id, hoy)
    v = pr.version(conn, version_id)
    d["logo"] = logo(conn)
    d["integro"] = verificar(conn, version_id)
    d["aceptacion"] = v["aceptacion_documento"]
    d["empezar_antes"] = None if v["empezar_antes"] is None else bool(v["empezar_antes"])
    d["firma"] = "data:image/png;base64," + base64.b64encode(v["firma_png"]).decode() if v["firma_png"] else None
    dia = date.fromisoformat(v["decidido_en"][:10]) if v["decidido_en"] else hoy or date.today()
    fin = fin_desistimiento(d["datos"], dia)
    d["desistir_hasta"] = fin.isoformat() if fin else None
    if d["anulacion"]:
        d["anulacion"] |= {"motivo_texto": ANULAR[d["anulacion"]["motivo"]], "devolver_hasta": (
            date.fromisoformat(d["anulacion"]["dia"]) + timedelta(days=DEVOLVER_DIAS)).isoformat()
            if d["anulacion"]["motivo"] == "desistimiento" else None}
    return d


# --- PDF -----------------------------------------------------------------------------------------------------------

NO_VALE = {"sustituido": "SUSTITUIDO por otra versión: esta ya no vale.",
           "rechazado": "NO ACEPTADO: este presupuesto ya no vale."}
IZQ, DER, ABAJO = 50.0, 545.0, 780.0


def nombre_pdf(v: sqlite3.Row | dict) -> str:
    return f"presupuesto-{v['numero']}" + (f"-v{v['version']}" if v["version"] > 1 else "") + ".pdf"


def hacer_pdf(conn: sqlite3.Connection, version_id: int) -> tuple[str, bytes]:
    """El PDF de una versión presentada: lo mismo que dice el documento guardado, con el logo."""
    v = pr.version(conn, version_id)
    if not verificar(conn, version_id):
        raise DatoNoValido("Este presupuesto no coincide con lo que se presentó: no se hace el PDF.")
    d, lineas, t = json.loads(v["datos"]), pr.lineas_version(conn, version_id), json.loads(v["datos"])["totales"]
    p = pdf_sencillo.Pdf(f"Presupuesto {v['numero']} · {d['emisor']['nombre']}")
    p.pagina()
    y = _cabecera(conn, p, d)
    anulado = pr.anulacion(conn, version_id)
    no_vale = (f"ANULADO el {_dia(anulado['dia'])}: este presupuesto ya no vale." if anulado
               else NO_VALE.get(v["estado"]))
    if no_vale:
        p.texto(IZQ, y, no_vale, 11, negrita=True)
        y += 22
    y = _tabla(p, y, lineas)
    y = _totales(p, y, d, t)

    def parrafo(texto: str, tamano: float = 9, negrita: bool = False, gris: float = 0, tras: float = 4) -> None:
        nonlocal y
        for trozo in pdf_sencillo.partir(texto, tamano, DER - IZQ, negrita):
            if y > ABAJO:
                p.pagina()
                y = 60
            p.texto(IZQ, y, trozo, tamano, negrita, gris)
            y += tamano * 1.35
        y += tras

    if d.get("cada"):
        parrafo(pr.texto_cada(d), negrita=True)
    if d["sin_iva_motivo"]:
        parrafo(f"Sin IVA: {d['sin_iva_motivo']}")
    if d["condiciones"]:
        y += 8
        parrafo("Condiciones", 10.5, negrita=True, tras=2)
        for x in d["condiciones"].split("\n"):
            parrafo(x, tras=1)
    y += 6
    parrafo(f"{pr.AVISO} Válido hasta el {_dia(d['valido_hasta'])} incluido. Si no hay respuesta, no se entiende"
            " aceptado.", 8, gris=0.35)
    if v["estado"] == "presentado":
        if y > ABAJO - 90:
            p.pagina()
            y = 60
        y += 14
        p.texto(IZQ, y, "Acepto el presupuesto. Nombre, fecha y firma del cliente:", 9)
        p.linea(IZQ, y + 62, IZQ + 260, y + 62, gris=0.4)
        y += 80
    elif v["estado"] == "aceptado":
        if y > ABAJO - 200:
            p.pagina()
            y = 60
        y += 10
        for i, x in enumerate(v["aceptacion_documento"].split("\n")):
            parrafo(x, 10.5 if i == 0 else 8.5, negrita=i == 0, tras=1)
        if v["firma_png"]:
            if y > ABAJO - 80:
                p.pagina()
                y = 60
            try:
                _, alto = p.png(v["firma_png"], IZQ, y, 200, 70)
            except ValueError:
                parrafo("La firma está guardada en el programa.")
            else:
                p.linea(IZQ, y + alto + 2, IZQ + 200, y + alto + 2, gris=0.4)
                y += alto + 14
    desistimiento = pr.texto_desistimiento(d)
    if desistimiento:
        p.pagina()
        y = 60
        for i, x in enumerate(desistimiento):
            titulo = i == 0 or x.startswith("MODELO")
            parrafo(x, 10.5 if titulo else 8.5, negrita=titulo, tras=5)
    total = len(p.paginas)
    for i in range(total):
        p.texto(IZQ, 815, f"{v['numero']}" + (f" · versión {v['version']}" if v["version"] > 1 else "")
                + f" · {d['emisor']['nombre']}", 7.5, gris=0.45, pagina=i)
        p.texto(DER, 815, f"Página {i + 1} de {total}", 7.5, gris=0.45, derecha=True, pagina=i)
    return nombre_pdf(v), p.bytes()


def _cabecera(conn, p: pdf_sencillo.Pdf, d: dict, titulo: str = "Presupuesto",
              fechas: list[str] | None = None) -> float:
    e, c = d["emisor"], d["cliente"]
    y = 50.0
    f = conn.execute("SELECT jpeg FROM pres_logo").fetchone()
    if f:
        _, alto = p.jpeg(f["jpeg"], IZQ, y, 170, 60)
        y += alto + 16
    else:
        y += 8
    arriba = 58.0
    p.texto(DER, arriba, titulo + (f" · versión {d['version']}" if d["version"] > 1 else ""), 9, gris=0.4,
            derecha=True)
    p.texto(DER, arriba + 19, d["numero"], 17, negrita=True, derecha=True)
    fechas = fechas or [f"Fecha {_dia(d['presentado_en'])}", f"Válido hasta el {_dia(d['valido_hasta'])}"]
    for i, texto in enumerate(fechas):
        p.texto(DER, arriba + 34 + i * 12, texto, 9, derecha=True)
    for i, (texto, tamano) in enumerate([(e["nombre"], 11), (f"NIF {e['nif']}", 9), (e["direccion"], 9),
                                         (" · ".join(x for x in (e["telefono"], e["correo"]) if x), 9)]):
        for trozo in pdf_sencillo.partir(texto, tamano, 330, negrita=i == 0):
            p.texto(IZQ, y, trozo, tamano, negrita=i == 0)
            y += tamano * 1.35
    y = max(y, arriba + 28 + 12 * len(fechas)) + 4
    p.linea(IZQ, y, DER, y, 1.2, 0)
    y += 14
    cliente = [(x, neg) for x, neg in ((c["nombre"], True), (f"NIF {c['nif']}" if c["nif"] else "", False),
                                       (c["direccion"] or "", False),
                                       (d["titulo"] + (f" · {d['lugar']}" if d["lugar"] else ""), False)) if x]
    trozos = [(tr, neg) for x, neg in cliente for tr in pdf_sencillo.partir(x, 9.5, DER - IZQ - 24, neg)]
    alto = len(trozos) * 13 + 24
    p.caja(IZQ, y, DER - IZQ, alto)
    p.texto(IZQ + 12, y + 14, "Cliente", 8, gris=0.4)
    for i, (tr, neg) in enumerate(trozos):
        p.texto(IZQ + 12, y + 27 + i * 13, tr, 9.5, negrita=neg)
    return y + alto + 22


COLUMNAS = (350.0, 425.0, 462.0, 545.0)  # donde acaban la cantidad, el precio, el IVA y el importe


def _tabla(p: pdf_sencillo.Pdf, y: float, lineas: list[dict]) -> float:
    def titulos(y: float) -> float:
        p.texto(IZQ, y, "Trabajo", 8, negrita=True, gris=0.35)
        for x, texto in zip(COLUMNAS, ("Cantidad", "Precio sin IVA", "IVA", "Importe"), strict=True):
            p.texto(x, y, texto, 8, negrita=True, gris=0.35, derecha=True)
        p.linea(IZQ, y + 5, DER, y + 5, 0.8, 0.3)
        return y + 19

    y = titulos(y)
    opcional = False
    for ln in [x for x in lineas if not x["opcional"]] + [x for x in lineas if x["opcional"]]:
        texto = ln["descripcion"] + (f" (descuento del {pr._pct(ln['descuento_bp'])})" if ln["descuento_bp"] else "")
        trozos = pdf_sencillo.partir(texto, 9.5, COLUMNAS[0] - IZQ - 62)
        if y + len(trozos) * 12.5 + (20 if ln["opcional"] and not opcional else 0) > ABAJO:
            p.pagina()
            y = titulos(60)
        if ln["opcional"] and not opcional:
            opcional = True
            p.texto(IZQ, y + 3, "Opcional: no está en el total, se elige al aceptar", 8.5, negrita=True)
            p.linea(IZQ, y + 8, DER, y + 8, gris=0.6)
            y += 22
        for x, cifra in zip(COLUMNAS, (f"{num(ln['cantidad_mil'])} {ln['unidad']}", _eur(ln["precio_cent"]),
                                       pr._pct(ln["iva_bp"]) if ln["iva_bp"] else "Sin IVA",
                                       _eur(ln["importe_cent"])), strict=True):
            p.texto(x, y, cifra, 9.5, derecha=True)
        for tr in trozos:
            p.texto(IZQ, y, tr, 9.5)
            y += 12.5
        p.linea(IZQ, y - 5, DER, y - 5, gris=0.88)
        y += 8
    return y


def _totales(p: pdf_sencillo.Pdf, y: float, d: dict, t: dict, retencion: str = "Retención de IRPF prevista",
             sin_iva: str = "Base sin IVA") -> float:
    filas = []
    if t["descuento_cent"]:
        filas += [("Suma", _eur(t["suma_cent"])),
                  (f"Descuento del {pr._pct(d['descuento_bp'])}", _eur(-t["descuento_cent"]))]
    for x in t["por_tipo"]:
        filas.append((f"Base al {pr._pct(x['iva_bp'])}" if x["iva_bp"] else sin_iva, _eur(x["base_cent"])))
        if x["iva_bp"]:
            filas.append((f"IVA del {pr._pct(x['iva_bp'])}", _eur(x["cuota_cent"])))
    resto = [(f"{retencion} ({pr._pct(d['retencion_bp'])})", _eur(-t["retencion_cent"])),
             ("A pagar", _eur(t["a_cobrar_cent"]))] if d["retencion_bp"] else []
    if y + (len(filas) + len(resto)) * 14 + 40 > ABAJO:
        p.pagina()
        y = 60
    y += 6
    for nombre, cifra in filas:
        p.texto(440, y, nombre, 9.5, gris=0.3, derecha=True)
        p.texto(DER, y, cifra, 9.5, derecha=True)
        y += 14
    p.linea(330, y - 5, DER, y - 5, 0.8, 0.3)
    p.texto(440, y + 10, "Total con impuestos", 12, negrita=True, derecha=True)
    p.texto(DER, y + 10, _eur(t["total_cent"]), 12, negrita=True, derecha=True)
    y += 28
    for nombre, cifra in resto:
        p.texto(440, y, nombre, 9.5, gris=0.3, derecha=True)
        p.texto(DER, y, cifra, 9.5, derecha=True)
        y += 14
    return y + 6
