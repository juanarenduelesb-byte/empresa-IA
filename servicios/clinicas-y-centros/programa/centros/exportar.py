"""Exportar todo el centro (C1, N22): portabilidad en CSV y JSON, en un ZIP que se descarga desde Gestión.

Dentro del ZIP:
- Hojas para personas, en CSV con `;`, coma decimal y fechas 25/03/2027 (las abre bien una hoja de cálculo en
  español): clientes, servicios, productos, bonos con sesiones, citas y ventas. Las de clientes, servicios,
  productos y bonos llevan los mismos títulos que entiende la importación, así que sirven para pasar a otro
  centro o volver a cargar los datos.
- `centro.json`: todas las tablas tal cual, con sus claves, para otro programa (las imágenes de las firmas, en
  base64). Sin los PIN ni la contraseña del correo: lo único que no sale del centro.
- `tablas/`: las mismas tablas en CSV, una por archivo.
- `archivos/`: las fotos y documentos de las fichas con su huella SHA-256 como nombre.

Cada exportación queda apuntada (quién y cuándo) y no se borra: lleva datos de salud en los sectores clínicos.
"""

from __future__ import annotations

import base64
import csv
import io
import json
import re
import sqlite3
import zipfile
from datetime import date, datetime
from pathlib import Path

from .db import version

FORMATO = "varios-centros/1"
OCULTAS = {("persona", "pin_hash"), ("cliente", "socio_pin_hash"), ("correo_config", "contrasena")}
# importacion_alta: interna, solo sirve para deshacer una importación en este mismo centro. Las notas
# confidenciales de psicología (y la clave de cada profesional) no salen nunca: solo las lee quien las escribe.
SIN_EXPORTAR = {"importacion_alta", "nota_confidencial", "clave_notas"}


def _ahora() -> datetime:
    return datetime.now().replace(microsecond=0)


def _euros(cent: int | None) -> str:
    if cent is None:
        return ""
    signo = "-" if cent < 0 else ""
    return f"{signo}{abs(cent) // 100},{abs(cent) % 100:02d}"


def _fecha(iso: str | None) -> str:
    if not iso:
        return ""
    try:
        d = date.fromisoformat(iso[:10])
    except ValueError:
        return iso
    return d.strftime("%d/%m/%Y") + (f" {iso[11:16]}" if len(iso) > 10 else "")


def _texto(v) -> str:
    v = "" if v is None else str(v)
    if re.fullmatch(r"-\d+,\d\d", v):  # un importe negativo es un número, no una fórmula (K7: una venta con pérdida)
        return v
    return "'" + v if v[:1] in ("=", "+", "-", "@") else v  # que la hoja no lo tome por una fórmula


def _csv(titulos: list[str], filas) -> bytes:
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    w.writerow(titulos)
    for f in filas:
        w.writerow([_texto(x) if isinstance(x, str) else ("" if x is None else x) for x in f])
    return ("﻿" + salida.getvalue()).encode("utf-8")  # con BOM: Excel lo abre con las tildes bien


def _huellas(conn: sqlite3.Connection) -> list[str]:
    """Las huellas de los archivos que nombra la base (fotos, documentos, justificantes), de todas las tablas que se
    exportan: con una lista a mano, las fotos de las órdenes, las obras y las limpiezas se quedaban fuera."""
    huellas = set()
    for t in tablas(conn):
        for c in {c["name"] for c in conn.execute(f"PRAGMA table_info({t})")} & {"sha256", "adjunto_sha256",
                                                                                 "imagen_sha256"}:
            huellas |= {f[0] for f in conn.execute(f"SELECT DISTINCT {c} FROM {t} WHERE {c} IS NOT NULL")}  # noqa: S608
    return sorted(huellas)


def tablas(conn: sqlite3.Connection) -> list[str]:
    return [f["name"] for f in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
        if f["name"] not in SIN_EXPORTAR]


def _columnas(conn: sqlite3.Connection, tabla: str) -> list[str]:
    return [c["name"] for c in conn.execute(f"PRAGMA table_info({tabla})") if (tabla, c["name"]) not in OCULTAS]


def _valor_json(v):
    if isinstance(v, bytes):
        return {"base64": base64.b64encode(v).decode()}
    return v


def hoja_partidas(conn: sqlite3.Connection) -> bytes:
    """Reformas (R1, RE8): el banco de precios con los títulos que entiende la importación de partidas, para
    llevárselo a Excel o a otro programa y volver a cargarlo. Importes sin IVA."""
    return _csv(
        ["Código", "Capítulo", "Descripción", "Unidad", "Precio sin IVA", "Mano de obra", "Material", "Maquinaria",
         "Subcontrata", "De baja"],
        ([f["codigo"], f["capitulo"], f["descripcion"], f["unidad"], _euros(f["precio_cent"])]
         + [None if f[k] is None else _euros(f[k]) for k in ("mano_obra_cent", "material_cent", "maquinaria_cent",
                                                              "subcontrata_cent")]
         + ["no" if f["activa"] else "sí"]
         for f in conn.execute("SELECT * FROM partida ORDER BY capitulo IS NULL, capitulo, codigo")))


def _hojas(conn: sqlite3.Connection, ficha_etiquetas: dict[str, str], con_animales: bool = False,
           con_vehiculos: bool = False, con_obras: bool = False,
           con_coches: bool = False) -> dict[str, bytes]:
    hojas = {}
    claves_ficha = list(ficha_etiquetas)
    filas = []
    for c in conn.execute("SELECT * FROM cliente ORDER BY nombre, apellidos, id"):
        ficha = json.loads(c["ficha"] or "{}")
        filas.append([c["id"], c["nombre"], c["apellidos"], c["telefono"], c["email"], _fecha(c["fecha_nacimiento"]),
                      "sí" if c["acepta_comunicaciones"] else "no", c["avisos"], c["notas"], c["fiscal_nif"],
                      c["fiscal_direccion"], _fecha(c["creado"])]
                     + [("sí" if ficha.get(k) else "no") if isinstance(ficha.get(k), bool) else ficha.get(k)
                        for k in claves_ficha])
    hojas["clientes.csv"] = _csv(["Código", "Nombre", "Apellidos", "Teléfono", "Correo", "Fecha de nacimiento",
                                  "Acepta comunicaciones", "Alergias", "Notas", "NIF", "Dirección", "Alta"]
                                 + [ficha_etiquetas[k] for k in claves_ficha], filas)
    hojas["servicios.csv"] = _csv(
        ["Servicio", "Duración", "Precio", "Activo"],
        ([s["nombre"], s["duracion_min"], _euros(s["precio_cent"]), "sí" if s["activo"] else "no"]
         for s in conn.execute("SELECT * FROM servicio ORDER BY nombre")))
    hojas["productos.csv"] = _csv(
        ["Producto", "Precio", "Stock", "Stock mínimo", "Activo"],
        ([p["nombre"], _euros(p["precio_cent"]), p["stock"], p["stock_minimo"], "sí" if p["activo"] else "no"]
         for p in conn.execute("SELECT * FROM producto ORDER BY nombre")))
    hojas["bonos.csv"] = _csv(
        ["Cliente", "Teléfono", "Servicio", "Sesiones", "Usadas", "Quedan", "Precio", "Fecha de venta", "Caduca",
         "Anulado"],
        ([f"{b['nombre']} {b['apellidos'] or ''}".strip(), b["telefono"], b["servicio"], b["sesiones_total"],
          b["sesiones_usadas"], b["sesiones_total"] - b["sesiones_usadas"], _euros(b["precio_cent"]),
          _fecha(b["vendido"]), _fecha(b["caduca"]), "sí" if b["anulado"] else "no"]
         for b in conn.execute(
             "SELECT b.*, c.nombre, c.apellidos, c.telefono, s.nombre AS servicio FROM bono b"
             " JOIN cliente c ON c.id = b.cliente_id JOIN servicio s ON s.id = b.servicio_id ORDER BY b.vendido")))
    # En veterinaria cada cita es de un animal: la hoja lo lleva (por su nombre, como lo entiende la
    # importación) para que, al volver a cargarla, la cita no se quede sin animal si el dueño tiene varios.
    hojas["citas.csv"] = _csv(
        ["Día y hora", "Hasta", "Cliente", "Código de cliente"] + (["Animal"] if con_animales else [])
        + ["Servicio", "Profesional", "Sala", "Estado", "Notas"],
        ([_fecha(x["inicio"]), x["fin"][11:16], f"{x['cn']} {x['ca'] or ''}".strip(), x["cliente_id"]]
         + ([x["animal"]] if con_animales else [])
         + [x["sn"], x["pn"], x["sala"], x["estado"].replace("_", " "), x["notas"]]
         for x in conn.execute(
             "SELECT ci.*, c.nombre AS cn, c.apellidos AS ca, s.nombre AS sn, p.nombre AS pn, sa.nombre AS sala,"
             " an.nombre AS animal FROM cita ci JOIN cliente c ON c.id = ci.cliente_id"
             " JOIN servicio s ON s.id = ci.servicio_id JOIN persona p ON p.id = ci.persona_id"
             " LEFT JOIN sala sa ON sa.id = ci.sala_id LEFT JOIN animal an ON an.id = ci.animal_id"
             " ORDER BY ci.inicio, ci.id")))
    hojas["ventas.csv"] = _csv(
        ["Ticket", "Fecha", "Cliente", "Tipo", "Concepto", "Cantidad", "Precio", "Total", "Profesional", "Anulado"],
        ([v["numero"], _fecha(v["fecha"]), f"{v['cn'] or ''} {v['ca'] or ''}".strip(), v["tipo"], v["descripcion"],
          v["cantidad"], _euros(v["precio_unit_cent"]), _euros(v["total_cent"]), v["pn"],
          "sí" if v["anulado"] else "no"]
         for v in conn.execute(
             "SELECT t.numero, t.fecha, t.anulado, c.nombre AS cn, c.apellidos AS ca, l.*, p.nombre AS pn"
             " FROM linea_ticket l JOIN ticket t ON t.id = l.ticket_id LEFT JOIN cliente c ON c.id = t.cliente_id"
             " LEFT JOIN persona p ON p.id = l.persona_id ORDER BY t.fecha, t.id, l.id")))
    if con_vehiculos:  # taller (T2): con los títulos que entiende la importación de vehículos
        from .vehiculos import BAJAS, COMBUSTIBLES

        hojas["vehiculos.csv"] = _csv(
            ["Propietario", "Teléfono", "Matrícula", "Bastidor", "Marca", "Modelo", "Versión", "Combustible", "Año",
             "Color", "Kilómetros", "Próxima ITV", "Próxima revisión", "Notas", "Baja"],
            ([f"{v['cn']} {v['ca'] or ''}".strip(), v["telefono"], v["matricula"], v["bastidor"], v["marca"],
              v["modelo"], v["version"], COMBUSTIBLES.get(v["combustible"], ""), v["anio"], v["color"], v["km"],
              _fecha(v["proxima_itv"]), _fecha(v["proxima_revision"]), v["notas"], BAJAS.get(v["baja"], "")]
             for v in conn.execute(
                 "SELECT v.*, c.nombre AS cn, c.apellidos AS ca, c.telefono,"
                 " (SELECT k.km FROM vehiculo_km k WHERE k.vehiculo_id = v.id AND NOT EXISTS"
                 "  (SELECT 1 FROM vehiculo_km x WHERE x.corrige_id = k.id) ORDER BY k.fecha DESC, k.id DESC LIMIT 1)"
                 " AS km FROM vehiculo v JOIN cliente c ON c.id = v.cliente_id ORDER BY v.id")))
    if conn.execute("SELECT 1 FROM pres").fetchone():  # presupuestos (B1): las tarifas y los presupuestos
        from .presupuestos import lista as presupuestos_todos

        hojas["tarifas.csv"] = hoja_partidas(conn)
        hojas["presupuestos.csv"] = _csv(
            ["Número", "Versión", "Cliente", "Trabajo", "Estado", "Total con impuestos", "Presentado", "Válido hasta",
             "Decidido", "Por qué se perdió"],
            ((p["numero"] or "", p["version"] or "", p["cliente"], p["titulo"], p["estado_texto"],
              _euros(p["total_cent"]), _fecha((p["presentado_en"] or "")[:10]), _fecha(p["valido_hasta"]),
              _fecha((p["decidido_en"] or "")[:10]), p["motivo_texto"] or "") for p in presupuestos_todos(conn)))
    if con_obras:  # reformas (R1): banco de precios (se vuelve a cargar) y obras
        from .obras import ESTADOS, TIPOS

        hojas["partidas.csv"] = hoja_partidas(conn)
        hojas["obras.csv"] = _csv(
            ["Número", "Cliente", "Teléfono", "Obra", "Dirección", "Código postal", "Municipio", "Tipo",
             "Vivienda terminada", "Estado", "Inicio", "Fin previsto", "Fin real", "Jefe de obra", "Notas"],
            ([o["numero"], f"{o['cn']} {o['ca'] or ''}".strip(), o["telefono"], o["nombre"], o["direccion"],
              o["codigo_postal"], o["municipio"], TIPOS[o["tipo"]],
              _fecha(o["vivienda_terminada"]) if o["vivienda_terminada"] and len(o["vivienda_terminada"]) > 4
              else o["vivienda_terminada"], ESTADOS[o["estado"]], _fecha(o["inicio"]), _fecha(o["fin_previsto"]),
              _fecha(o["fin_real"]), o["jefe"], o["notas"]]
             for o in conn.execute(
                 "SELECT o.*, c.nombre AS cn, c.apellidos AS ca, c.telefono, j.nombre AS jefe FROM obra o"
                 " JOIN cliente c ON c.id = o.cliente_id LEFT JOIN persona j ON j.id = o.jefe_id ORDER BY o.id")))
    if con_coches:  # concesionario (K7, F3 de K6): lo de la casa, para abrirlo sin mirar las tablas
        hojas.update(_hojas_coches(conn))
    return hojas


def _hojas_coches(conn: sqlite3.Connection) -> dict[str, bytes]:
    from . import coches, coches_cuentas, mesa_coches, venta_coches

    hoy = _ahora().date()
    stock = []
    for c in coches.lista(conn, "todos", hoy=hoy):
        x = coches.compra_vigente(conn, c["id"])
        gastos = conn.execute("SELECT IFNULL(SUM(base_cent), 0) FROM coche_gasto WHERE coche_id = ? AND anulado_por IS"
                              " NULL", (c["id"],)).fetchone()[0]
        stock.append([c["referencia"], c["matricula"], c["bastidor"], c["marca"], c["modelo"], c["version"], c["km"],
                      c["combustible_texto"], c["cambio_texto"], _fecha(c["matriculado"]), c["color"],
                      c["estado_texto"], _fecha(x["fecha"]), coches.CANALES[x["canal"]], x["vendedor_nombre"],
                      x["vendedor_nif"], x["documento_numero"], _euros(x["precio_cent"]), _euros(x["iva_cent"]),
                      coches_cuentas.TRIBUTACION[x["tributacion"]], _euros(gastos), _euros(c["precio_cent"]),
                      c["defectos"], c["notas"]])
    ventas = venta_coches.lista(conn, "0001-01-01", "9999-12-31", hoy)["ventas"]
    return {
        "coches.csv": _csv(
            ["Referencia", "Matrícula", "Bastidor", "Marca", "Modelo", "Versión", "Kilómetros", "Combustible", "Cambio",
             "Primera matriculación", "Color", "Estado", "Fecha de compra", "Dónde", "Vendedor", "NIF del vendedor",
             "Documento de compra", "Precio de compra", "IVA de la compra", "Cómo tributó", "Gastos sin IVA",
             "Precio de venta", "Defectos", "Notas"], stock),
        "ventas_coches.csv": _csv(
            ["Factura", "Fecha", "Referencia", "Matrícula", "Marca", "Modelo", "Cliente", "Régimen", "Precio de venta",
             "Coste", "IVA", "Ha dejado", "Por cobrar", "Días hasta venderlo", "Entregado"],
            ([v["factura"], _fecha(v["fecha"]), v["referencia"], v["matricula"], v["marca"], v["modelo"], v["cliente"],
              coches_cuentas.REGIMENES[v["regimen"]], _euros(v["precio_cent"]), _euros(v["coste_cent"]),
              _euros(v["iva_cent"]), _euros(v["margen_cent"]), _euros(v["falta_cent"]), v["dias"],
              "Sí" if v["entregado"] else "No"] for v in ventas)),
        "lotes.csv": _csv(
            ["Origen", "Lote", "Marca", "Modelo", "Versión", "Kilómetros", "Cierra", "Precio de salida",
             "A cuánto se vendería", "Estado", "Remate", "Motivo"],
            ([x["origen"], x["numero"], x["marca"], x["modelo"], x["version"], x["km"],
              (x["cierra"] or "").replace("T", " "), _euros(x["salida_cent"]), _euros(x["venta_prevista_cent"]),
              x["estado_texto"], _euros(x["remate_cent"]), x["motivo"]] for x in mesa_coches.lista(conn, "todos")))}


LEEME = """Exportación completa del centro «{centro}» ({sector}), hecha el {cuando} por {quien}.

Hojas para abrir con Excel, Numbers o LibreOffice (separadas por punto y coma):
  clientes.csv   Fichas de clientes ({clientes}).
  servicios.csv  Servicios y precios.
  productos.csv  Productos, precio y stock.
  bonos.csv      Bonos con las sesiones usadas y las que quedan.
  citas.csv      Todas las citas{animal}.
  ventas.csv     Lo cobrado, línea a línea (las facturas, en Caja › Facturas › Libro de facturas).{mas}
Las de clientes, servicios, productos y bonos se pueden volver a cargar en Gestión › Importar y exportar;
las citas que aún no han pasado, como «Citas futuras», y las ventas, como «Historial de ventas».

Para otro programa:
  centro.json    Todas las tablas con sus claves (formato {formato}, versión de la base {version}).
  tablas/        Las mismas tablas, una por archivo CSV.
  archivos/      Fotos y documentos de las fichas; el nombre de cada uno es su huella SHA-256
                 (columnas sha256, adjunto_sha256 e imagen_sha256 de las tablas).

Los PIN del equipo no se exportan. Este archivo lleva datos personales{salud}: guárdalo en un sitio
seguro y bórralo cuando ya no haga falta.
"""

LEEME_SIN_CLIENTES = LEEME[:LEEME.index("  clientes.csv")].rstrip("\n") + "{mas}\n" + LEEME[
    LEEME.index("\nPara otro programa"):]

LEEME_COCHES = """
  coches.csv     Todos los coches con su compra, sus gastos y su precio.
  ventas_coches.csv  Las ventas en vigor con lo que ha dejado cada una.
  lotes.csv      Los lotes de la mesa de compra y qué se decidió."""


def exportar(conn: sqlite3.Connection, persona_id: int, carpeta_archivos: Path | None = None,
             ficha_etiquetas: dict[str, str] | None = None, sensibles: bool = False,
             ahora: datetime | None = None, con_animales: bool = False,
             con_vehiculos: bool = False, con_obras: bool = False,
             con_coches: bool = False, modulos: set[str] | None = None) -> tuple[str, bytes]:
    """Devuelve (nombre del archivo, bytes del ZIP) y apunta la exportación. `modulos`: los del negocio, para sacar las
    hojas de Hostelería y de Gestión, y no sacar las de clientes y citas donde no los hay."""
    from . import exportar_negocio

    ahora = ahora or _ahora()
    centro = conn.execute("SELECT * FROM centro WHERE id = 1").fetchone()
    quien = conn.execute("SELECT nombre FROM persona WHERE id = ?", (persona_id,)).fetchone()
    n_clientes = conn.execute("SELECT COUNT(*) FROM cliente").fetchone()[0]
    datos = {"formato": FORMATO, "version_base": version(conn), "exportado": ahora.isoformat(), "tablas": {}}
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as z:
        sin_clientes = modulos is not None and not modulos & {"clientes", "agenda", "caja", "reservas", "coches"}
        if not sin_clientes:
            for nombre, contenido in _hojas(conn, ficha_etiquetas or {}, con_animales, con_vehiculos, con_obras,
                                            con_coches).items():
                z.writestr(nombre, contenido)
        suyas = exportar_negocio.hojas(conn, modulos or set(), ahora)
        for nombre, (contenido, _) in suyas.items():
            z.writestr(nombre, contenido)
        lineas_suyas = "".join(f"\n  {nombre}  {que}" for nombre, (_, que) in suyas.items())
        for t in tablas(conn):
            cols = _columnas(conn, t)
            filas = conn.execute(f"SELECT {', '.join(cols)} FROM {t} ORDER BY rowid").fetchall()  # noqa: S608
            datos["tablas"][t] = [{c: _valor_json(f[c]) for c in cols} for f in filas]
            z.writestr(f"tablas/{t}.csv", _csv(cols, ([("(imagen en centro.json)" if isinstance(f[c], bytes)
                                                         else f[c]) for c in cols] for f in filas)))
        z.writestr("centro.json", json.dumps(datos, ensure_ascii=False, indent=1))
        if carpeta_archivos is not None:
            for a in _huellas(conn):
                ruta = Path(carpeta_archivos) / a[:2] / a
                if ruta.is_file():
                    z.write(ruta, f"archivos/{a}")
        leeme = LEEME_SIN_CLIENTES if sin_clientes else LEEME
        z.writestr("LEEME.txt", leeme.format(
            centro=centro["nombre"] if centro else "", sector=centro["sector"] if centro else "",
            cuando=ahora.strftime("%d/%m/%Y a las %H:%M"), quien=quien["nombre"] if quien else "",
            clientes=n_clientes, formato=FORMATO, version=version(conn),
            salud=" y de salud" if sensibles or (modulos and "sala" in modulos) else "",
            animal=", con el animal de cada una" if con_animales else "",
            mas=("\n  vehiculos.csv  Vehículos con su dueño y sus últimos kilómetros (se vuelven a cargar"
                       " como «Vehículos»)." if con_vehiculos else "")
            + ("\n  partidas.csv   Banco de precios con su descompuesto, sin IVA (se vuelve a cargar como «Partidas"
                   " del banco de precios»).\n  obras.csv      Obras con su cliente, dirección, tipo, estado y fechas."
                   if con_obras else "") + (LEEME_COCHES if con_coches else "") + lineas_suyas).replace("\n", "\r\n"))
    contenido = zbuf.getvalue()
    conn.execute("INSERT INTO exportacion (persona_id, momento, tamano, clientes) VALUES (?, ?, ?, ?)",
                 (persona_id, ahora.isoformat(), len(contenido), n_clientes))
    nombre = f"centro-exportacion-{ahora.strftime('%Y%m%d-%H%M')}.zip"
    return nombre, contenido


def historial(conn: sqlite3.Connection) -> list[dict]:
    return [dict(f) for f in conn.execute(
        "SELECT e.momento, e.tamano, e.clientes, p.nombre AS persona FROM exportacion e"
        " JOIN persona p ON p.id = e.persona_id ORDER BY e.id DESC LIMIT 20")]
