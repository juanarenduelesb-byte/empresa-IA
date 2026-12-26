"""Facturación (C5): series, factura simplificada (ticket) y completa, rectificativa, exención por servicio y
libro de facturas en CSV para la gestoría.

Reglas en código fijo:
- Cada serie numera por año, correlativa y sin huecos (`T2027-00001`); la fecha no va hacia atrás dentro de la
  serie. Lo comprueba este módulo y la base no deja repetir número.
- Los precios del centro llevan el IVA incluido. Base y cuota se calculan sobre la suma de lo no exento de la
  factura con el tipo del centro (`facturacion_config.tipo_iva_bp`, por defecto 21 %), redondeando al céntimo.
  Lo exento va aparte con el texto de exención. La marca de exento es la que tenía el servicio al cobrar.
- Un ticket tiene como mucho una factura vigente. Para pasar un ticket de simplificada a completa, o corregir
  una factura, se emite una rectificativa (serie R, por diferencias, importes en negativo) y otra nueva.
- Una factura emitida no se cambia ni se borra (lo impide la base). Una rectificativa no se rectifica.
- VERI*FACTU: ver `verifactu.py` (desactivado).

Borrador para revisar con el asesor fiscal del centro: límites de la factura simplificada, textos de exención y
tipos de IVA por servicio no están decididos (ver docs/21, «Pendiente de tu aprobación»).
"""

from __future__ import annotations

import csv
import io
import sqlite3
from dataclasses import dataclass
from datetime import datetime

from . import verifactu
from .agenda import a_fecha
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

TIPOS = ("simplificada", "completa")


@dataclass
class Destinatario:
    nombre: str
    nif: str
    direccion: str


def _limpio(texto: str | None) -> str:
    return " ".join((texto or "").split())


def datos_emisor(conn: sqlite3.Connection, nif: str, direccion: str) -> None:
    """NIF y dirección del centro, que salen en cada factura. Sin ellos no se factura."""
    nif, direccion = _limpio(nif).upper(), _limpio(direccion)
    if not nif or not direccion:
        raise DatoNoValido("Hacen falta el NIF y la dirección del centro.")
    conn.execute("UPDATE centro SET nif = ?, direccion = ?", (nif, direccion))


def base_y_cuota(total_cent: int, tipo_iva_bp: int) -> tuple[int, int]:
    """Desglosa un importe con IVA incluido: base redondeada al céntimo (mitades hacia arriba) y cuota."""
    divisor = 10000 + tipo_iva_bp
    signo = -1 if total_cent < 0 else 1
    base = signo * ((abs(total_cent) * 10000 * 2 + divisor) // (2 * divisor))
    return base, total_cent - base


def _serie(conn, codigo: str | None, tipo: str) -> str:
    if codigo is None:
        # La serie de las cuotas de los socios (fit, FT3) la numera `cuotas.py`: nunca es la de la caja por defecto.
        # Primero la que trae el programa; si no está activa, la más antigua. Por orden alfabético, crear la «A» para
        # otro local le cambiaba la serie a todas las facturas de la caja (repaso del 24/12/2026).
        fila = conn.execute("SELECT codigo FROM serie WHERE tipo = ? AND activa = 1 AND codigo NOT IN (SELECT f.serie"
                            " FROM recibo r JOIN factura f ON f.id = r.factura_id)"
                            " ORDER BY codigo NOT IN ('T', 'F', 'R'), rowid LIMIT 1",
                            (tipo,)).fetchone()
        if not fila:
            raise DatoNoValido(f"No hay ninguna serie activa de facturas de tipo {tipo}.")
        return fila["codigo"]
    fila = conn.execute("SELECT * FROM serie WHERE codigo = ?", (codigo,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe la serie «{codigo}».")
    if not fila["activa"]:
        raise DatoNoValido(f"La serie «{codigo}» no está activa.")
    if fila["tipo"] != tipo:
        raise DatoNoValido(f"La serie «{codigo}» es de facturas de tipo {fila['tipo']}, no {tipo}.")
    return codigo


def crear_serie(conn: sqlite3.Connection, codigo: str, tipo: str, descripcion: str) -> None:
    if tipo not in (*TIPOS, "rectificativa"):
        raise DatoNoValido(f"Tipo de serie desconocido: «{tipo}».")
    codigo = codigo.strip().upper()
    if not (1 <= len(codigo) <= 4 and codigo.isascii() and codigo.isalpha()):
        raise DatoNoValido("El código de la serie son de 1 a 4 letras (A-Z).")
    if conn.execute("SELECT 1 FROM serie WHERE codigo = ?", (codigo,)).fetchone():
        raise DatoNoValido(f"Ya existe la serie «{codigo}».")
    conn.execute("INSERT INTO serie (codigo, tipo, descripcion) VALUES (?, ?, ?)", (codigo, tipo, descripcion))


def _numerar(conn, serie: str, fecha: str) -> tuple[int, int, str]:
    anio = int(fecha[:4])
    ultima = conn.execute("SELECT MAX(numero) AS n, MAX(fecha) AS f FROM factura WHERE serie = ? AND anio = ?",
                          (serie, anio)).fetchone()
    if ultima["f"] and fecha[:10] < ultima["f"][:10]:
        raise DatoNoValido(f"La serie {serie} ya tiene una factura del {ultima['f'][:10]}: no se puede emitir"
                           " otra con fecha anterior.")
    numero = (ultima["n"] or 0) + 1
    return anio, numero, f"{serie}{anio}-{numero:05d}"


def _emisor(conn) -> dict:
    centro = conn.execute("SELECT nombre, nif, direccion FROM centro").fetchone()
    if not centro:
        raise DatoNoValido("El centro todavía no está dado de alta.")
    if not _limpio(centro["nif"]) or not _limpio(centro["direccion"]):
        raise DatoNoValido("Faltan el NIF y la dirección del centro para facturar.")
    return dict(centro)


def factura_vigente(conn: sqlite3.Connection, ticket_id: int) -> sqlite3.Row | None:
    """La factura del ticket que no ha sido rectificada, si hay."""
    return conn.execute(
        "SELECT f.* FROM factura f WHERE f.ticket_id = ? AND f.tipo <> 'rectificativa'"
        " AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id)", (ticket_id,)
    ).fetchone()


def sin_factura(conn: sqlite3.Connection, desde: str, hasta: str) -> dict:
    """Repaso del 26/12/2026: los tickets cobrados entre dos fechas (incluidas) que no salen en el libro de esas fechas
    porque solo tienen ticket, o porque su factura se hizo después (`despues`). Impuestos sí los cuenta: sin decirlo,
    la gestoría recibía dos cifras de ventas distintas. `ultimo` es el último día con alguno sin factura."""
    s = {"tickets": 0, "total_cent": 0, "despues": 0, "despues_cent": 0, "ultimo": None}
    for t in conn.execute(
            "SELECT substr(t.fecha, 1, 10) AS dia, t.total_cent, (SELECT MAX(f.fecha) FROM factura f WHERE"
            " f.ticket_id = t.id AND f.tipo <> 'rectificativa' AND NOT EXISTS (SELECT 1 FROM factura r WHERE"
            " r.rectifica_id = f.id)) AS facturado FROM ticket t WHERE t.anulado = 0 AND t.total_cent > 0"
            " AND substr(t.fecha, 1, 10) BETWEEN ? AND ? ORDER BY t.fecha", (desde, hasta)):
        if t["facturado"] is None:
            s["tickets"] += 1
            s["total_cent"] += t["total_cent"]
            s["ultimo"] = t["dia"]
        elif t["facturado"][:10] > hasta:
            s["despues"] += 1
            s["despues_cent"] += t["total_cent"]
    return s


def _insertar(conn, cabecera: dict, lineas: list[tuple]) -> int:
    tipo_bp = conn.execute("SELECT tipo_iva_bp FROM facturacion_config").fetchone()["tipo_iva_bp"]
    sujeto = sum(ln[3] for ln in lineas if not ln[4])
    exento = sum(ln[3] for ln in lineas if ln[4])
    base, cuota = base_y_cuota(sujeto, tipo_bp)
    cab = {**cabecera, "tipo_iva_bp": tipo_bp, "base_cent": base, "cuota_cent": cuota, "exento_cent": exento,
           "total_cent": sujeto + exento, "emitida_en": datetime.now().isoformat(timespec="seconds")}
    columnas = ", ".join(cab)
    factura_id = conn.execute(f"INSERT INTO factura ({columnas}) VALUES ({', '.join('?' * len(cab))})",
                              tuple(cab.values())).lastrowid
    conn.executemany(
        "INSERT INTO linea_factura (factura_id, descripcion, cantidad, precio_unit_cent, total_cent, exento_iva)"
        " VALUES (?, ?, ?, ?, ?, ?)", [(factura_id, *ln) for ln in lineas])
    verifactu.registrar(conn, factura_id, "alta")
    return factura_id


def emitir(
    conn: sqlite3.Connection,
    ticket_id: int,
    emitida_por: int,
    tipo: str = "simplificada",
    destinatario: Destinatario | None = None,
    serie: str | None = None,
    fecha: str | None = None,
) -> int:
    """Emite la factura de un ticket cobrado. Devuelve el id de la factura."""
    if tipo not in TIPOS:
        raise DatoNoValido(f"Tipo de factura desconocido: «{tipo}» (simplificada o completa).")
    with transaccion(conn):
        ticket = conn.execute("SELECT * FROM ticket WHERE id = ?", (ticket_id,)).fetchone()
        if not ticket:
            raise NoEncontrado(f"No existe el ticket {ticket_id}.")
        if ticket["anulado"]:
            raise DatoNoValido("No se factura un ticket anulado.")
        if not conn.execute("SELECT 1 FROM persona WHERE id = ? AND activa = 1", (emitida_por,)).fetchone():
            raise NoEncontrado("La persona que emite no existe o está dada de baja.")
        if (vigente := factura_vigente(conn, ticket_id)) is not None:
            raise DatoNoValido(f"El ticket ya tiene la factura {vigente['codigo']}. Para cambiarla, rectifícala"
                               " primero.")
        dest = {"destinatario_nombre": None, "destinatario_nif": None, "destinatario_direccion": None}
        if tipo == "completa":
            if destinatario is None:
                raise DatoNoValido("La factura completa lleva nombre, NIF y dirección del destinatario.")
            d = Destinatario(_limpio(destinatario.nombre), _limpio(destinatario.nif).upper(),
                             _limpio(destinatario.direccion))
            if not (d.nombre and d.nif and d.direccion):
                raise DatoNoValido("La factura completa lleva nombre, NIF y dirección del destinatario.")
            dest = {"destinatario_nombre": d.nombre, "destinatario_nif": d.nif, "destinatario_direccion": d.direccion}
        emisor = _emisor(conn)
        fecha = fecha or ticket["fecha"][:10]
        try:
            fecha = a_fecha(fecha[:10] + "T00:00").date().isoformat()
        except (DatoNoValido, ValueError):
            raise DatoNoValido(f"Fecha no válida: «{fecha}».") from None
        if fecha < ticket["fecha"][:10]:
            raise DatoNoValido("La factura no puede tener fecha anterior al cobro.")
        codigo_serie = _serie(conn, serie, tipo)
        anio, numero, codigo = _numerar(conn, codigo_serie, fecha)
        lineas = [(f["descripcion"], f["cantidad"], f["precio_unit_cent"], f["total_cent"], f["exento_iva"])
                  for f in conn.execute("SELECT * FROM linea_ticket WHERE ticket_id = ? ORDER BY id", (ticket_id,))]
        return _insertar(conn, {
            "serie": codigo_serie, "anio": anio, "numero": numero, "codigo": codigo, "tipo": tipo, "fecha": fecha,
            "ticket_id": ticket_id, "rectifica_id": None, "motivo": None, "emisor_nombre": emisor["nombre"],
            "emisor_nif": emisor["nif"], "emisor_direccion": emisor["direccion"], "cliente_id": ticket["cliente_id"],
            **dest, "emitida_por": emitida_por,
        }, lineas)


def rectificar(
    conn: sqlite3.Connection,
    factura_id: int,
    motivo: str,
    emitida_por: int,
    fecha: str | None = None,
    serie: str | None = None,
) -> int:
    """Rectificativa total por diferencias: las mismas líneas en negativo, con el motivo. Devuelve su id."""
    from . import certificacion_obra  # usa este módulo: se importa aquí para no hacer un ciclo
    cert = certificacion_obra.de_factura_id(conn, factura_id)
    if cert is not None:
        # R3: la factura de una certificación de obra lleva base sin IVA y su propio tipo; la anula su módulo (y
        # solo la última de la obra, para que lo certificado a origen cuadre).
        return certificacion_obra.rectificar(conn, cert["id"], motivo, emitida_por, fecha=fecha, serie=serie)
    from . import alojamientos_factura  # A7: la factura de una estancia lleva su propio tipo y la línea sin IVA
    if alojamientos_factura.de_factura_id(conn, factura_id) is not None:
        return alojamientos_factura.rectificar(conn, factura_id, motivo, emitida_por, fecha=fecha, serie=serie)
    from . import venta_coches  # K3: la de un coche va en REBU o en general, y al rectificarla el coche vuelve al stock
    if venta_coches.de_factura_id(conn, factura_id) is not None:
        return venta_coches.rectificar(conn, factura_id, motivo, emitida_por, fecha=fecha, serie=serie)
    from . import gestion_factura  # GT1: la que sale de un presupuesto lleva varios tipos de IVA y su documento
    if gestion_factura.de_factura_id(conn, factura_id) is not None:
        return gestion_factura.rectificar(conn, factura_id, motivo, emitida_por, fecha=fecha, serie=serie)
    motivo = _limpio(motivo)
    if len(motivo) < 5:
        raise DatoNoValido("La rectificativa lleva el motivo.")
    with transaccion(conn):
        original = conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone()
        if not original:
            raise NoEncontrado(f"No existe la factura {factura_id}.")
        if original["tipo"] == "rectificativa":
            raise DatoNoValido("Una rectificativa no se rectifica: se emite otra factura.")
        if conn.execute("SELECT codigo FROM factura WHERE rectifica_id = ?", (factura_id,)).fetchone():
            raise DatoNoValido(f"La factura {original['codigo']} ya está rectificada.")
        if not conn.execute("SELECT 1 FROM persona WHERE id = ? AND activa = 1", (emitida_por,)).fetchone():
            raise NoEncontrado("La persona que emite no existe o está dada de baja.")
        fecha = (fecha or datetime.now().date().isoformat())[:10]
        try:
            fecha = a_fecha(fecha + "T00:00").date().isoformat()
        except (DatoNoValido, ValueError):
            raise DatoNoValido(f"Fecha no válida: «{fecha}».") from None
        if fecha < original["fecha"]:
            raise DatoNoValido("La rectificativa no puede tener fecha anterior a la factura que rectifica.")
        cargo = conn.execute("SELECT rm.fecha_cobro FROM recibo r JOIN remesa rm ON rm.id = r.remesa_id"
                             " WHERE r.factura_id = ? AND r.estado = 'remesado' AND rm.fecha_cobro > ?",
                             (factura_id, fecha)).fetchone()
        if cargo:  # Fit: el banco se lo cobraría igual
            raise DatoNoValido(f"El recibo de esta factura va en una remesa que se carga el {cargo[0][8:10]}/"
                               f"{cargo[0][5:7]}: anula antes la remesa, o rectifícala cuando se haya cargado.")
        emisor = _emisor(conn)
        codigo_serie = _serie(conn, serie, "rectificativa")
        anio, numero, codigo = _numerar(conn, codigo_serie, fecha)
        lineas = [(f["descripcion"], -f["cantidad"], f["precio_unit_cent"], -f["total_cent"], f["exento_iva"])
                  for f in conn.execute("SELECT * FROM linea_factura WHERE factura_id = ? ORDER BY id", (factura_id,))]
        return _insertar(conn, {
            "serie": codigo_serie, "anio": anio, "numero": numero, "codigo": codigo, "tipo": "rectificativa",
            "fecha": fecha, "ticket_id": original["ticket_id"], "rectifica_id": factura_id,
            "motivo": f"Rectifica la factura {original['codigo']} del {_fecha_es(original['fecha'])}: {motivo}",
            "emisor_nombre": emisor["nombre"], "emisor_nif": emisor["nif"], "emisor_direccion": emisor["direccion"],
            "cliente_id": original["cliente_id"], "destinatario_nombre": original["destinatario_nombre"],
            "destinatario_nif": original["destinatario_nif"],
            "destinatario_direccion": original["destinatario_direccion"], "emitida_por": emitida_por,
        }, lineas)


def tipos_iva(conn: sqlite3.Connection, f: sqlite3.Row) -> list[tuple[int, int, int]]:
    """Tipo, base y cuota de cada tipo de IVA de la factura (RD 1619/2012, art. 6.2.c). Casi todas llevan uno solo y
    está en la propia factura; las que llevan varios (GT1) lo tienen en `factura_iva`. Quien necesite el tipo, que use
    esto."""
    varios = conn.execute("SELECT tipo_bp, base_cent, cuota_cent FROM factura_iva WHERE factura_id = ?"
                          " ORDER BY tipo_bp DESC", (f["id"],)).fetchall()
    return [tuple(x) for x in varios] or [(f["tipo_iva_bp"], f["base_cent"], f["cuota_cent"])]


def _fecha_es(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def factura_completa(conn: sqlite3.Connection, factura_id: int) -> dict:
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la factura {factura_id}.")
    config = conn.execute("SELECT texto_exencion FROM facturacion_config").fetchone()
    rectificada = conn.execute("SELECT codigo FROM factura WHERE rectifica_id = ?", (factura_id,)).fetchone()
    lineas = [dict(x) for x in conn.execute(
        "SELECT descripcion, cantidad, precio_unit_cent, total_cent, exento_iva FROM linea_factura"
        " WHERE factura_id = ? ORDER BY id", (factura_id,))]
    estancia = _de_estancia(conn, factura_id)
    return {
        **dict(f),
        "lineas": lineas,
        "tipos_iva": [{"tipo_bp": t, "base_cent": b, "cuota_cent": c} for t, b, c in tipos_iva(conn, f)],
        # A7: la estancia exenta lleva su propio precepto (RD 1619/2012, art. 6.1.j), no el texto del centro.
        "texto_exencion": (estancia["mencion_exenta"] if estancia else config["texto_exencion"])
        if f["exento_cent"] else None,
        "rectificada_por": rectificada["codigo"] if rectificada else None,
        "verifactu": verifactu.estado(conn),
        "taller": _de_taller(conn, factura_id),
        "obra": _de_obra(conn, factura_id),
        "estancia": estancia,
        "coche": _de_coche(conn, factura_id),
    }


def _de_coche(conn: sqlite3.Connection, factura_id: int) -> dict | None:
    """K3: el coche y la mención del REBU si la factura es de un coche de Concesionario (o la rectifica)."""
    from . import venta_coches
    return venta_coches.de_factura(conn, factura_id)


def _de_estancia(conn: sqlite3.Connection, factura_id: int) -> dict | None:
    """A7: la reserva y el régimen de IVA si la factura es de una estancia de Alojamientos (o la rectifica)."""
    from . import alojamientos_factura
    return alojamientos_factura.de_factura(conn, factura_id)


def _de_taller(conn: sqlite3.Connection, factura_id: int) -> dict | None:
    """T11: lo del taller (orden, coche, firma, piezas sustituidas, art. 16.6 y 9.1) si la factura es de una orden."""
    from . import factura_taller  # factura_taller usa este módulo: se importa aquí para no hacer un ciclo
    return factura_taller.de_factura(conn, factura_id)


def _de_obra(conn: sqlite3.Connection, factura_id: int) -> dict | None:
    """R3: la obra y la certificación si la factura es de una certificación de Reformas (o la rectifica)."""
    from . import certificacion_obra
    return certificacion_obra.de_factura(conn, factura_id)


def _euros(cent: int) -> str:
    signo = "-" if cent < 0 else ""
    return f"{signo}{abs(cent) // 100},{abs(cent) % 100:02d}"


COLUMNAS_LIBRO = ("Serie", "Número", "Fecha", "Tipo", "Rectifica", "NIF destinatario", "Nombre destinatario",
                  "Base imponible", "Tipo IVA %", "Cuota IVA", "Exento", "Total")


def libro_csv(conn: sqlite3.Connection, desde: str, hasta: str) -> str:
    """Libro de facturas emitidas entre dos fechas (incluidas), para la gestoría.

    CSV con `;` y coma decimal, que abre bien una hoja de cálculo en español. Los textos que empiezan por
    `=`, `+`, `-` o `@` se escapan para que la hoja no los tome por fórmulas. Una factura con varios tipos de IVA sale
    en una fila por tipo, seguidas; lo exento va en la primera, y los totales de sus filas suman el de la factura.
    """
    for d in (desde, hasta):
        try:
            datetime.strptime(d, "%Y-%m-%d")
        except ValueError:
            raise DatoNoValido(f"Fecha no válida: «{d}» (formato AAAA-MM-DD).") from None
    if desde > hasta:
        raise DatoNoValido("La fecha de inicio va después de la de fin.")

    def texto(v):
        v = v or ""
        return "'" + v if v[:1] in ("=", "+", "-", "@") else v

    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    w.writerow(COLUMNAS_LIBRO)
    for f in conn.execute(
        "SELECT f.*, o.codigo AS rectifica FROM factura f LEFT JOIN factura o ON o.id = f.rectifica_id"
        " WHERE f.fecha BETWEEN ? AND ? ORDER BY f.fecha, f.serie, f.numero", (desde, hasta)
    ):
        # K3: en REBU la factura no lleva base ni cuota (Ley 37/1992, art. 138); van en el libro propio del régimen (RD
        # 1624/1992, art. 51.a), que se descarga desde Coches › Ventas.
        exento = f["exento_cent"]
        for bp, base, cuota in tipos_iva(conn, f):
            iva = (("REBU: ver su libro", "", "") if f["rebu"]
                   else (_euros(base), f"{bp // 100},{bp % 100:02d}", _euros(cuota)))
            total = f["total_cent"] if f["rebu"] else base + cuota + exento
            w.writerow((f["serie"], f["codigo"], f["fecha"], f["tipo"], f["rectifica"] or "",
                        texto(f["destinatario_nif"]), texto(f["destinatario_nombre"]), *iva, _euros(exento),
                        _euros(total)))
            exento = 0
    return salida.getvalue()
