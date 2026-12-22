"""Concesionario (K3; CO5, CO8, CO11, CO12 y CO13): señal, venta con su factura, cobros, entrega, garantía y libro.

Normas leídas en el BOE el 22/12/2026, copiadas en `servicios/oficios/concesionario/normativa.md`:

- **Factura en REBU** (Ley 37/1992, art. 138; RD 1619/2012, art. 6.1.o): no consigna aparte la cuota y lleva la mención
  «régimen especial de los bienes usados». La base (el margen) y la cuota que se declaran quedan en `coche_venta` y en
  el libro: nunca en la factura, que diría cuánto gana la casa.
- **Libro registro del REBU** (RD 1624/1992, art. 51.a): los siete datos de cada coche.
- **Efectivo** (Ley 7/2012, art. 7.Uno): una operación de 1.000 € o más no se paga en efectivo, sumando todos los
  pagos en que se fraccione; 10.000 € si quien paga es una persona física que justifica que no tiene su domicilio
  fiscal en España. La señal es parte de esa operación.
- **Señal** (Ley 37/1992, art. 75.Dos; RD 1619/2012, art. 2.1): un pago a cuenta devenga IVA al cobrarlo y pide
  factura. El programa lo **avisa** y no la emite: cómo se calcula en REBU lo dice el asesor (docs/21, 22.c).
- **Garantía** (RDLeg 1/2007, arts. 120.1, 122 y 123.1): a un consumidor, tres años desde la entrega; en segunda mano
  se puede pactar menos, nunca menos de un año. El plazo se para desde que el cliente deja el coche hasta que se le
  devuelve arreglado, y de ese fallo se responde un año más. A una empresa, lo que se pacte (art. 59.1).
- **Defectos conocidos** (art. 115 ter.5): el comprador los acepta «de forma expresa y por separado».

Nada de esto lo ha revisado un asesor ni un abogado. VERI*FACTU sigue apagado (`verifactu.py`).
"""

from __future__ import annotations

import csv
import io
import sqlite3
from datetime import date, datetime, timedelta

from . import caja, coches, facturacion, verifactu
from . import coches_cuentas as cuentas
from .db import transaccion
from .errores import CajaCerrada, DatoNoValido, NoEncontrado
from .vehiculos import _fecha, _km, _texto

MENCION_REBU = "régimen especial de los bienes usados"  # RD 1619/2012, art. 6.1.o), literal
NORMA_REBU = "RD 1619/2012, art. 6.1.o; Ley 37/1992, art. 138"
FORMAS = {"transferencia": "Transferencia", "tarjeta": "Tarjeta", "bizum": "Bizum", "financiera": "La financiera",
          "efectivo": "Efectivo"}
LIMITE_EFECTIVO_CENT = 100_000  # Ley 7/2012, art. 7.Uno.1: «igual o superior a 1.000 euros»
LIMITE_NO_RESIDENTE_CENT = 1_000_000  # «el citado importe será de 10.000 euros»
GARANTIA_LEGAL_MESES = 36  # RDLeg 1/2007, art. 120.1, párrafo primero
GARANTIA_MINIMA_MESES = 12  # párrafo segundo: «no podrá ser inferior a un año desde la entrega»
AVISO_SENAL = ("La señal es un pago a cuenta: devenga IVA el día que se cobra y pide su factura (Ley 37/1992, art."
               " 75.Dos; RD 1619/2012, art. 2.1). El programa la apunta, pero esa factura no la hace: pregunta a tu"
               " asesor.")
FACTURAS_COCHE = ("(f.id IN (SELECT factura_id FROM coche_venta)"
                  " OR f.rectifica_id IN (SELECT factura_id FROM coche_venta))")


def _cliente(conn: sqlite3.Connection, cliente_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT *, TRIM(nombre || ' ' || IFNULL(apellidos, '')) AS completo FROM cliente WHERE id = ?",
                     (cliente_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    return f


def _es(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


# --- Cobros --------------------------------------------------------------------------------------------------------

def pagado(conn: sqlite3.Connection, coche_id: int, cliente_id: int) -> int:
    return conn.execute("SELECT IFNULL(SUM(CASE tipo WHEN 'devolucion' THEN -importe_cent ELSE importe_cent END), 0)"
                        " FROM coche_cobro WHERE coche_id = ? AND cliente_id = ?", (coche_id, cliente_id)).fetchone()[0]


def efectivo(conn: sqlite3.Connection, coche_id: int, cliente_id: int) -> int:
    """El efectivo de ese cliente que la casa tiene por ese coche (lo que ha entrado menos lo que ha salido)."""
    return conn.execute("SELECT IFNULL(SUM(CASE tipo WHEN 'devolucion' THEN -importe_cent ELSE importe_cent END), 0)"
                        " FROM coche_cobro WHERE coche_id = ? AND cliente_id = ? AND forma = 'efectivo'",
                        (coche_id, cliente_id)).fetchone()[0]


def _comprobar_efectivo(forma: str, precio_cent: int, no_residente: bool, nota: str | None,
                        consumidor: bool = True) -> None:
    if forma != "efectivo" or precio_cent < LIMITE_EFECTIVO_CENT:
        return
    if no_residente and not consumidor:
        raise DatoNoValido("El límite de 10.000 € es solo para una persona física que no compra como empresario ni"
                           " profesional (Ley 7/2012, art. 7.Uno.1): esta venta es a una empresa.")
    if not no_residente:
        raise DatoNoValido("Una venta de 1.000 € o más no se cobra en efectivo, tampoco la señal ni una parte (Ley"
                           " 7/2012, art. 7.Uno). Usa transferencia o tarjeta y guarda el justificante cinco años.")
    if precio_cent >= LIMITE_NO_RESIDENTE_CENT:
        raise DatoNoValido("Tampoco quien no tiene su domicilio fiscal en España paga en efectivo una venta de"
                           " 10.000 € o más (Ley 7/2012, art. 7.Uno.1).")
    if not nota:
        raise DatoNoValido("Escribe en la nota cómo ha justificado que no tiene su domicilio fiscal en España (Ley"
                           " 7/2012, art. 7.Uno.1).")


def _cobro(conn: sqlite3.Connection, coche_id: int, cliente_id: int, tipo: str, forma: str, importe_cent: int,
           precio_cent: int, persona_id: int, momento: datetime, nota: str | None, no_residente: bool,
           consumidor: bool = True) -> None:
    if forma not in FORMAS:
        raise DatoNoValido("Elige cómo se paga: " + ", ".join(x.lower() for x in FORMAS.values()) + ".")
    importe = coches._cent(importe_cent, "Importe")
    nota = _texto(nota, "la nota", 200)
    dia = momento.date().isoformat()
    if caja.caja_cerrada(conn, dia):  # el cierre ya contó ese día, como en el Taller y en Reformas
        raise CajaCerrada(f"La caja del {_es(dia)} ya está cerrada: no admite más cobros ni devoluciones.")
    if tipo != "devolucion":
        _comprobar_efectivo(forma, precio_cent, no_residente, nota, consumidor)
        falta = precio_cent - pagado(conn, coche_id, cliente_id)
        if importe > falta:
            raise DatoNoValido(f"Pasa de lo que falta por cobrar ({coches._euros(max(falta, 0))} €).")
    elif importe > pagado(conn, coche_id, cliente_id):
        raise DatoNoValido("No se devuelve más de lo que ha pagado"
                           f" ({coches._euros(pagado(conn, coche_id, cliente_id))} €).")
    elif (forma == "efectivo" and precio_cent >= LIMITE_EFECTIVO_CENT
          and importe > (hay := max(efectivo(conn, coche_id, cliente_id), 0))):
        # La ley habla de «las operaciones», no de quién paga a quién: criterio prudente nuestro (docs/21, 22.i).
        raise DatoNoValido("En una venta de 1.000 € o más solo se devuelve en efectivo lo que se cobró en efectivo"
                           f" ({coches._euros(hay)} €; Ley 7/2012, art. 7.Uno). Usa transferencia.")
    conn.execute("INSERT INTO coche_cobro (coche_id, cliente_id, tipo, forma, importe_cent, no_residente, nota,"
                 " persona_id, momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 (coche_id, cliente_id, tipo, forma, importe, int(no_residente and forma == "efectivo"), nota,
                  persona_id, momento.isoformat(timespec="seconds")))


def _efectivo_ya_cobrado(conn: sqlite3.Connection, coche_id: int, cliente_id: int, precio_cent: int,
                         consumidor: bool) -> None:
    """Lo cobrado en efectivo cuando la operación era más barata también cuenta: los pagos fraccionados se suman (Ley
    7/2012, art. 7.Uno.2). Una señal de 500 € en efectivo no vale si al final el coche se factura por 1.200 €. Ni
    la de un no residente si al final compra una empresa: su límite es solo para personas físicas (art. 7.Uno.1)."""
    if precio_cent < LIMITE_EFECTIVO_CENT:
        return
    hay = min(efectivo(conn, coche_id, cliente_id), pagado(conn, coche_id, cliente_id))
    justificado = conn.execute("SELECT MIN(no_residente) FROM coche_cobro WHERE coche_id = ? AND cliente_id = ? AND"
                               " forma = 'efectivo' AND tipo <> 'devolucion'", (coche_id, cliente_id)).fetchone()[0]
    if hay > 0 and not (justificado and consumidor and precio_cent < LIMITE_NO_RESIDENTE_CENT):
        raise DatoNoValido(f"Ya ha pagado {coches._euros(hay)} € en efectivo, y a este precio la venta no admite"
                           " efectivo, tampoco una parte (Ley 7/2012, art. 7.Uno.1 y 2). Anula la reserva devolviéndole"
                           " el efectivo y cóbrale por transferencia o tarjeta.")


# --- Señal ---------------------------------------------------------------------------------------------------------

def reserva_viva(conn: sqlite3.Connection, coche_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM coche_reserva WHERE coche_id = ? AND estado = 'viva'", (coche_id,)).fetchone()


def reservar(conn: sqlite3.Connection, coche_id: int, datos: dict, persona_id: int, puede_rebajar: bool = True,
             momento: datetime | None = None) -> int:
    """Aparta el coche para un cliente, con señal o sin ella. Por debajo del precio puesto, solo administración o el
    dueño (`puede_rebajar`)."""
    momento = momento or datetime.now()
    with transaccion(conn):
        c = coches._fila(conn, coche_id)
        if c["estado"] != "a_la_venta":
            raise DatoNoValido(f"El coche está {coches.ESTADOS[c['estado']].lower()}: solo se reserva uno a la venta.")
        cliente = _cliente(conn, datos.get("cliente_id") or 0)
        precio = coches._cent(datos.get("precio_cent"), "Precio acordado")
        puesto = coches.precio_actual(conn, coche_id)
        if precio < puesto and not puede_rebajar:
            raise DatoNoValido(f"El precio puesto es {coches._euros(puesto)} €: rebajarlo es de administración o del"
                               " dueño.")
        senal = coches._cent(datos.get("senal_cent") or 0, "Señal", 0)
        if senal > precio:
            raise DatoNoValido("La señal no puede pasar del precio.")
        hasta = _fecha(datos.get("hasta"), "hasta la que se guarda")
        if hasta is None or hasta < momento.date():
            raise DatoNoValido("Di hasta qué día se le guarda el coche (hoy o después).")
        condiciones = _texto(datos.get("condiciones"), "qué pasa con la señal si no lo compra", 500, obligatorio=True)
        if len(condiciones) < 5:
            raise DatoNoValido("Escribe qué pasa con la señal si no lo compra.")
        rid = conn.execute(
            "INSERT INTO coche_reserva (coche_id, cliente_id, precio_cent, senal_cent, hasta, condiciones, persona_id,"
            " momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (coche_id, cliente["id"], precio, senal, hasta.isoformat(), condiciones, persona_id,
             momento.isoformat(timespec="seconds"))).lastrowid
        if senal:
            _cobro(conn, coche_id, cliente["id"], "senal", datos.get("forma"), senal, precio, persona_id, momento,
                   datos.get("nota"), bool(datos.get("no_residente")))
        conn.execute("UPDATE coche SET estado = 'reservado' WHERE id = ?", (coche_id,))
    return rid


def anular_reserva(conn: sqlite3.Connection, coche_id: int, motivo: str, persona_id: int,
                   devolver_cent: int = 0, forma: str | None = None, momento: datetime | None = None) -> None:
    """Quita la reserva y el coche vuelve a la venta. Cuánto se devuelve de la señal lo decide la casa según lo pactado
    (docs/21, 22.h): el programa solo lo apunta."""
    momento = momento or datetime.now()
    r = reserva_viva(conn, coche_id)
    if not r:
        raise DatoNoValido("El coche no está reservado.")
    motivo = _texto(motivo, "el motivo", 300, obligatorio=True)
    if len(motivo) < 5:
        raise DatoNoValido("Escribe el motivo.")
    with transaccion(conn):
        if devolver_cent:
            _cobro(conn, coche_id, r["cliente_id"], "devolucion", forma, devolver_cent, r["precio_cent"], persona_id,
                   momento, "Señal de la reserva anulada", False)
        conn.execute("UPDATE coche_reserva SET estado = 'anulada', anulada_por = ?, anulada_en = ?, anulada_motivo = ?"
                     " WHERE id = ?", (persona_id, momento.isoformat(timespec="seconds"), motivo, r["id"]))
        conn.execute("UPDATE coche SET estado = 'a_la_venta' WHERE id = ?", (coche_id,))


# --- Venta ---------------------------------------------------------------------------------------------------------

def venta_vigente(conn: sqlite3.Connection, coche_id: int) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT v.*, f.codigo AS factura, f.fecha FROM coche_venta v JOIN factura f ON f.id = v.factura_id"
        " WHERE v.coche_id = ? AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = v.factura_id)",
        (coche_id,)).fetchone()


def _destinatario(cliente: sqlite3.Row, datos: dict | None) -> dict:
    d = datos or {}
    dest = {"nombre": facturacion._limpio(d.get("nombre") or cliente["fiscal_nombre"] or cliente["completo"]),
            "nif": facturacion._limpio(d.get("nif") or cliente["fiscal_nif"]).upper(),
            "direccion": facturacion._limpio(d.get("direccion") or cliente["fiscal_direccion"])}
    if not all(dest.values()):
        raise DatoNoValido("La factura de un coche lleva nombre, NIF y domicilio del comprador (RD 1619/2012, art."
                           " 6.1.c, d y e): escríbelos.")
    return {f"destinatario_{k}": v for k, v in dest.items()}


def _precio_operacion(conn: sqlite3.Connection, coche_id: int, cliente_id: int) -> int:
    """El importe de la operación de ese cliente con ese coche: el mayor que se le facturó o se le reservó."""
    return conn.execute("SELECT IFNULL(MAX(precio_cent), 0) FROM (SELECT precio_cent FROM coche_venta WHERE coche_id ="
                        " ?1 AND cliente_id = ?2 UNION ALL SELECT precio_cent FROM coche_reserva WHERE coche_id = ?1"
                        " AND cliente_id = ?2)", (coche_id, cliente_id)).fetchone()[0]


def _garantia(datos: dict, consumidor: bool) -> tuple[int, int]:
    meses = datos.get("garantia_meses")
    if meses is None:
        meses = GARANTIA_LEGAL_MESES if consumidor else 0
    if isinstance(meses, bool) or not isinstance(meses, int) or not 0 <= meses <= 60:
        raise DatoNoValido("La garantía va en meses, de 0 a 60.")
    pactada = bool(datos.get("garantia_pactada"))
    if consumidor and meses < GARANTIA_MINIMA_MESES:
        raise DatoNoValido("A un consumidor, la garantía de un coche usado no puede bajar de un año, ni pactándolo"
                           " (RDLeg 1/2007, art. 120.1).")
    if consumidor and meses < GARANTIA_LEGAL_MESES and not pactada:
        raise DatoNoValido("A un consumidor son tres años de garantía si no se pacta menos (RDLeg 1/2007, art. 120.1)."
                           " Marca que el plazo menor está pactado por escrito.")
    return meses, int(pactada and consumidor)


def _insertar_factura(conn: sqlite3.Connection, cab: dict, linea: tuple, base: int, cuota: int, tipo_bp: int,
                      rebu: int, momento: datetime) -> int:
    cab = {**cab, "tipo_iva_bp": tipo_bp, "base_cent": base, "cuota_cent": cuota, "exento_cent": 0,
           "total_cent": base + cuota, "rebu": rebu, "emitida_en": momento.isoformat(timespec="seconds")}
    fid = conn.execute(f"INSERT INTO factura ({', '.join(cab)}) VALUES ({', '.join('?' * len(cab))})",  # noqa: S608
                       tuple(cab.values())).lastrowid
    conn.execute("INSERT INTO linea_factura (factura_id, descripcion, cantidad, precio_unit_cent, total_cent,"
                 " exento_iva) VALUES (?, ?, ?, ?, ?, 0)", (fid, *linea))
    verifactu.registrar(conn, fid, "alta")
    return fid


def vender(conn: sqlite3.Connection, coche_id: int, datos: dict, persona_id: int, es_dueno: bool = False,
           momento: datetime | None = None) -> int:
    """Emite la factura completa del coche y lo da por vendido. Devuelve el id de la factura.

    `datos`: cliente_id, precio_cent, consumidor, garantia_meses, garantia_pactada, regimen (si no, el propuesto),
    motivo y destinatario. Si está reservado, tiene que ser para ese cliente."""
    momento = momento or datetime.now()
    with transaccion(conn):
        c = coches._fila(conn, coche_id)
        if c["estado"] not in ("a_la_venta", "reservado"):
            raise DatoNoValido(f"El coche está {coches.ESTADOS[c['estado']].lower()}: solo se vende uno a la venta o"
                               " reservado.")
        cliente = _cliente(conn, datos.get("cliente_id") or 0)
        r = reserva_viva(conn, coche_id)
        if r and r["cliente_id"] != cliente["id"]:
            raise DatoNoValido(f"Está reservado para {_cliente(conn, r['cliente_id'])['completo']}: anula antes la"
                               " reserva.")
        if not isinstance(datos.get("consumidor"), bool):
            raise DatoNoValido("Di si quien compra es un particular o una empresa: de eso depende la garantía.")
        precio = coches._cent(datos.get("precio_cent"), "Precio de venta")
        ya = pagado(conn, coche_id, cliente["id"])
        if precio < ya:
            raise DatoNoValido(f"Ya ha pagado {coches._euros(ya)} €: la factura no puede ser de menos.")
        _efectivo_ya_cobrado(conn, coche_id, cliente["id"], precio, datos["consumidor"])
        cabe = coches.regimen(conn, coche_id)
        if cabe["regimen"] is None:
            raise DatoNoValido(cabe["motivo"])
        regimen = datos.get("regimen") or cabe["regimen"]
        if regimen not in cuentas.REGIMENES:
            raise DatoNoValido("El régimen es «rebu» o «general».")
        motivo = _texto(datos.get("motivo"), "el motivo", 300)
        if regimen != cabe["regimen"]:
            if regimen == "rebu":
                raise DatoNoValido(f"No cabe el REBU. {cabe['motivo']} {cabe['norma']}.")
            if not es_dueno:
                raise DatoNoValido("Ir por el régimen general cuando cabe el REBU (Ley 37/1992, art. 135.Dos) lo decide"
                                   " el dueño.")
            if not motivo or len(motivo) < 5:
                raise DatoNoValido("Escribe por qué va en régimen general si cabe el REBU.")
        else:
            motivo = None
        meses, pactada = _garantia(datos, datos["consumidor"])
        dest = _destinatario(cliente, datos.get("destinatario"))
        emisor = facturacion._emisor(conn)
        compra = coches.compra_vigente(conn, coche_id)
        iva = cuentas.iva_de_la_venta(regimen, precio, compra["precio_cent"])
        fecha = momento.date().isoformat()
        if fecha < compra["fecha"]:
            raise DatoNoValido("La venta no puede ser anterior a la compra.")
        serie = facturacion._serie(conn, None, "completa")
        anio, numero, codigo = facturacion._numerar(conn, serie, fecha)
        partes = [f"{c['marca']} {c['modelo']}", c["version"],
                  f"matrícula {c['matricula']}" if c["matricula"] else None,
                  f"bastidor {c['bastidor']}" if c["bastidor"] else None,
                  f"primera matriculación {_es(c['matriculado'])}" if c["matriculado"] else None,
                  f"{c['km']:,} km".replace(",", ".") if c["km"] is not None else None, "vehículo usado"]
        rebu = regimen == "rebu"
        base, cuota, tipo_bp = (precio, 0, 0) if rebu else (iva["base_cent"], iva["cuota_cent"],
                                                            cuentas.TIPO_GENERAL_BP)
        fid = _insertar_factura(conn, {
            "serie": serie, "anio": anio, "numero": numero, "codigo": codigo, "tipo": "completa", "fecha": fecha,
            "ticket_id": None, "rectifica_id": None, "motivo": None, "emisor_nombre": emisor["nombre"],
            "emisor_nif": emisor["nif"], "emisor_direccion": emisor["direccion"], "cliente_id": cliente["id"], **dest,
            "emitida_por": persona_id}, (", ".join(p for p in partes if p), 1, base, base), base, cuota, tipo_bp,
            int(rebu), momento)
        conn.execute(
            "INSERT INTO coche_venta (coche_id, cliente_id, factura_id, compra_id, regimen, propuesto, motivo, norma,"
            " precio_cent, compra_cent, base_cent, cuota_cent, consumidor, garantia_meses, garantia_pactada, defectos,"
            " persona_id, momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (coche_id, cliente["id"], fid, compra["id"], regimen, cabe["regimen"], motivo, cabe["norma"], precio,
             compra["precio_cent"], iva["base_cent"], iva["cuota_cent"], int(datos["consumidor"]), meses, pactada,
             c["defectos"], persona_id, momento.isoformat(timespec="seconds")))
        if r:
            conn.execute("UPDATE coche_reserva SET estado = 'vendida' WHERE id = ?", (r["id"],))
        conn.execute("UPDATE coche SET estado = 'vendido' WHERE id = ?", (coche_id,))
        return fid


def de_factura_id(conn: sqlite3.Connection, factura_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM coche_venta WHERE factura_id = ?", (factura_id,)).fetchone()


def rectificar(conn: sqlite3.Connection, factura_id: int, motivo: str, persona_id: int, fecha: str | None = None,
               serie: str | None = None, momento: datetime | None = None) -> int:
    """Rectificativa total por diferencias. El coche vuelve a la venta (o a preparación, si ya se había entregado) y lo
    cobrado sigue apuntado: se devuelve o cuenta para la factura siguiente al mismo cliente."""
    momento = momento or datetime.now()
    motivo = facturacion._limpio(motivo)
    if len(motivo) < 5:
        raise DatoNoValido("La rectificativa lleva el motivo.")
    with transaccion(conn):
        v = de_factura_id(conn, factura_id)
        if v is None:
            raise NoEncontrado("Esa factura no es de un coche.")
        o = conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone()
        if conn.execute("SELECT 1 FROM factura WHERE rectifica_id = ?", (factura_id,)).fetchone():
            raise DatoNoValido(f"La factura {o['codigo']} ya está rectificada.")
        coches._persona(conn, persona_id)
        dia = _fecha(fecha, "de la rectificativa") or momento.date()
        if dia.isoformat() < o["fecha"]:
            raise DatoNoValido("La rectificativa no puede tener fecha anterior a la factura que rectifica.")
        emisor = facturacion._emisor(conn)
        codigo_serie = facturacion._serie(conn, serie, "rectificativa")
        anio, numero, codigo = facturacion._numerar(conn, codigo_serie, dia.isoformat())
        ln = conn.execute("SELECT * FROM linea_factura WHERE factura_id = ?", (factura_id,)).fetchone()
        rid = _insertar_factura(conn, {
            "serie": codigo_serie, "anio": anio, "numero": numero, "codigo": codigo, "tipo": "rectificativa",
            "fecha": dia.isoformat(), "ticket_id": None, "rectifica_id": factura_id,
            "motivo": f"Rectifica la factura {o['codigo']} del {_es(o['fecha'])}: {motivo}",
            "emisor_nombre": emisor["nombre"], "emisor_nif": emisor["nif"], "emisor_direccion": emisor["direccion"],
            "cliente_id": o["cliente_id"], "destinatario_nombre": o["destinatario_nombre"],
            "destinatario_nif": o["destinatario_nif"], "destinatario_direccion": o["destinatario_direccion"],
            "emitida_por": persona_id}, (ln["descripcion"], -1, ln["precio_unit_cent"], -ln["total_cent"]),
            -o["base_cent"], -o["cuota_cent"], o["tipo_iva_bp"], o["rebu"], momento)
        entrega = conn.execute("SELECT km FROM coche_entrega WHERE venta_id = ?", (v["id"],)).fetchone()
        c = coches._fila(conn, v["coche_id"])
        otro = coches.en_casa(conn, c["matricula"], c["bastidor"], c["id"])
        if otro:
            raise DatoNoValido(f"Ese coche ha vuelto y está en casa con otra ficha ({otro['referencia']}): al anular"
                               " esta factura estaría dos veces. Véndelo o dale de baja antes en esa ficha.")
        conn.execute("UPDATE coche SET estado = ? WHERE id = ?",
                     ("preparacion" if entrega else "a_la_venta", v["coche_id"]))
        if entrega:  # vuelve por lo menos con los de la entrega: con los de antes, la factura siguiente diría menos
            conn.execute("UPDATE coche SET km = ? WHERE id = ?", (entrega["km"], v["coche_id"]))
        return rid


def cobrar(conn: sqlite3.Connection, coche_id: int, forma: str, importe_cent: int, persona_id: int,
           nota: str | None = None, no_residente: bool = False, momento: datetime | None = None) -> None:
    v = venta_vigente(conn, coche_id)
    if not v:
        raise DatoNoValido("Antes de cobrar, vende el coche (o resérvalo con su señal).")
    _cobro(conn, coche_id, v["cliente_id"], "pago", forma, importe_cent, v["precio_cent"], persona_id,
           momento or datetime.now(), nota, no_residente, bool(v["consumidor"]))


def devolver(conn: sqlite3.Connection, coche_id: int, cliente_id: int, forma: str, importe_cent: int, persona_id: int,
             nota: str | None = None, momento: datetime | None = None) -> None:
    """Devuelve dinero a un cliente que ya no tiene la venta en vigor (factura rectificada o reserva anulada)."""
    v, r = venta_vigente(conn, coche_id), reserva_viva(conn, coche_id)
    if (v and v["cliente_id"] == cliente_id) or (r and r["cliente_id"] == cliente_id):
        raise DatoNoValido("Ese cliente tiene la venta o la reserva en vigor: rectifica la factura o anula la reserva"
                           " antes de devolverle dinero.")
    _cobro(conn, coche_id, cliente_id, "devolucion", forma, importe_cent, _precio_operacion(conn, coche_id, cliente_id),
           persona_id, momento or datetime.now(), nota, False)


# --- Entrega y garantía --------------------------------------------------------------------------------------------

def mas_meses(d: date, meses: int) -> date:
    """De fecha a fecha; si el mes no tiene ese día, el último del mes."""
    anio, mes = d.year + (d.month - 1 + meses) // 12, (d.month - 1 + meses) % 12 + 1
    ultimo = (date(anio + mes // 12, mes % 12 + 1, 1) - timedelta(days=1)).day
    return date(anio, mes, min(d.day, ultimo))


def entregar(conn: sqlite3.Connection, coche_id: int, datos: dict, persona_id: int,
             momento: datetime | None = None) -> None:
    """Apunta la entrega: desde ese día corre la garantía (RDLeg 1/2007, arts. 120.1 y 123.1)."""
    momento = momento or datetime.now()
    v = venta_vigente(conn, coche_id)
    if not v:
        raise DatoNoValido("Primero se vende, con su factura; después se entrega.")
    if conn.execute("SELECT 1 FROM coche_entrega WHERE venta_id = ?", (v["id"],)).fetchone():
        raise DatoNoValido("El coche ya está entregado.")
    dia = coches._dia(datos.get("fecha"), "de la entrega", momento.date())
    if dia.isoformat() < v["fecha"]:
        raise DatoNoValido("La entrega no puede ser anterior a la factura.")
    c = coches._fila(conn, coche_id)
    km = _km(datos.get("km"))
    if c["km"] is not None and km < c["km"]:
        raise DatoNoValido(f"Son menos kilómetros que los de la ficha ({c['km']:,} km)."
                           .replace(",", ".") + " Corrige el que esté mal.")
    aceptados = bool(datos.get("defectos_aceptados"))
    if v["defectos"] and v["consumidor"] and not aceptados:
        raise DatoNoValido("Hay defectos conocidos: el comprador tiene que aceptarlos de forma expresa y por separado"
                           " (RDLeg 1/2007, art. 115 ter.5). Imprime la hoja de entrega y que la firme.")
    conn.execute("INSERT INTO coche_entrega (venta_id, fecha, km, defectos_aceptados, nota, persona_id, momento)"
                 " VALUES (?, ?, ?, ?, ?, ?, ?)",
                 (v["id"], dia.isoformat(), km, int(aceptados and bool(v["defectos"])),
                  _texto(datos.get("nota"), "la nota", 500), persona_id, momento.isoformat(timespec="seconds")))


def garantia(conn: sqlite3.Connection, venta: sqlite3.Row, hoy: date) -> dict | None:
    """Hasta cuándo responde la casa, con los días que el coche ha estado en arreglo por garantía sumados (art. 122)."""
    e = conn.execute("SELECT * FROM coche_entrega WHERE venta_id = ?", (venta["id"],)).fetchone()
    if not e or not venta["garantia_meses"]:
        return None
    casos = [dict(f) for f in conn.execute("SELECT * FROM coche_garantia WHERE venta_id = ? ORDER BY id",
                                           (venta["id"],))]
    hasta, parados = mas_meses(date.fromisoformat(e["fecha"]), venta["garantia_meses"]), 0
    for x in casos if venta["consumidor"] else []:
        recibido = date.fromisoformat(x["recibido"])
        if recibido <= hasta:  # un plazo que ya terminó no se suspende: ese arreglo no lo alarga
            dias = ((date.fromisoformat(x["devuelto"]) if x["devuelto"] else hoy) - recibido).days
            parados, hasta = parados + dias, hasta + timedelta(days=dias)
    for x in casos:  # art. 122.3: un año más por el mismo fallo, desde que se devuelve arreglado
        x["mismo_fallo_hasta"] = (mas_meses(date.fromisoformat(x["devuelto"]), 12).isoformat()
                                  if x["devuelto"] and venta["consumidor"] else None)
    return {"desde": e["fecha"], "hasta": hasta.isoformat(), "meses": venta["garantia_meses"], "dias_parados": parados,
            "vigente": hoy <= hasta, "en_arreglo": any(x["devuelto"] is None for x in casos), "casos": casos}


def abrir_garantia(conn: sqlite3.Connection, coche_id: int, aviso: str, recibido: str, persona_id: int,
                   momento: datetime | None = None) -> int:
    momento = momento or datetime.now()
    v = venta_vigente(conn, coche_id)
    g = garantia(conn, v, momento.date()) if v else None
    if not g:
        raise DatoNoValido("Ese coche no tiene una garantía en marcha (vendido, con garantía y entregado).")
    if g["en_arreglo"]:
        raise DatoNoValido("Ya hay un arreglo por garantía abierto: ciérralo antes.")
    aviso = _texto(aviso, "qué le pasa", 500, obligatorio=True)
    if len(aviso) < 5:
        raise DatoNoValido("Escribe qué le pasa al coche.")
    dia = coches._dia(recibido, "en que lo dejó", momento.date())
    if dia.isoformat() < g["desde"]:
        raise DatoNoValido("No lo pudo dejar antes de la entrega.")
    if g["casos"] and dia.isoformat() < g["casos"][-1]["devuelto"]:
        raise DatoNoValido(f"El arreglo anterior se le devolvió el {_es(g['casos'][-1]['devuelto'])}: no pudo dejarlo"
                           " antes, y esos días contarían dos veces.")
    # Fuera de plazo también se apunta: puede ser el mismo fallo (art. 122.3) o una atención; lo decide la casa.
    return conn.execute("INSERT INTO coche_garantia (venta_id, aviso, recibido, persona_id, momento)"
                        " VALUES (?, ?, ?, ?, ?)", (v["id"], aviso, dia.isoformat(), persona_id,
                                                    momento.isoformat(timespec="seconds"))).lastrowid


def cerrar_garantia(conn: sqlite3.Connection, coche_id: int, solucion: str, devuelto: str,
                    momento: datetime | None = None) -> None:
    v = venta_vigente(conn, coche_id)
    x = v and conn.execute("SELECT * FROM coche_garantia WHERE venta_id = ? AND devuelto IS NULL",
                           (v["id"],)).fetchone()
    if not x:
        raise DatoNoValido("No hay ningún arreglo por garantía abierto.")
    solucion = _texto(solucion, "qué se ha hecho", 500, obligatorio=True)
    if len(solucion) < 5:
        raise DatoNoValido("Escribe qué se ha hecho.")
    dia = coches._dia(devuelto, "en que se le devolvió", (momento or datetime.now()).date())
    if dia.isoformat() < x["recibido"]:
        raise DatoNoValido("No se pudo devolver antes de recibirlo.")
    conn.execute("UPDATE coche_garantia SET devuelto = ?, solucion = ? WHERE id = ?", (dia.isoformat(), solucion,
                                                                                       x["id"]))


# --- Para las pantallas --------------------------------------------------------------------------------------------

def resultado_real(conn: sqlite3.Connection, v: sqlite3.Row) -> dict:
    """Lo que ha dejado de verdad (CO13): con la compra y el régimen de su factura y los gastos apuntados hasta hoy."""
    gastos = conn.execute("SELECT IFNULL(SUM(base_cent), 0) FROM coche_gasto WHERE coche_id = ? AND anulado_por IS"
                          " NULL", (v["coche_id"],)).fetchone()[0]
    iva = conn.execute("SELECT iva_cent FROM coche_compra WHERE id = ?", (v["compra_id"],)).fetchone()[0]
    return cuentas.resultado(v["regimen"], v["precio_cent"], v["compra_cent"], iva, gastos)


def _retenido(conn: sqlite3.Connection, coche_id: int, cliente_id: int) -> int:
    """Lo que la casa se quedó de las señales al anular la reserva, según lo pactado: no es dinero por devolver. Lo
    devuelto al anular lleva la misma hora que la anulación."""
    return sum(max(f["senal_cent"] - f["devuelto"], 0) for f in conn.execute(
        "SELECT r.senal_cent, (SELECT IFNULL(SUM(x.importe_cent), 0) FROM coche_cobro x WHERE x.coche_id = r.coche_id"
        " AND x.cliente_id = r.cliente_id AND x.tipo = 'devolucion' AND x.momento = r.anulada_en) AS devuelto"
        " FROM coche_reserva r WHERE r.coche_id = ? AND r.cliente_id = ? AND r.estado = 'anulada'",
        (coche_id, cliente_id)))


def de_coche(conn: sqlite3.Connection, coche_id: int, hoy: date) -> dict:
    """La parte comercial de la ficha del coche: reserva, venta, cobros, entrega y garantía. Sin compra ni margen: la
    ven los tres roles (lo de gestión lo añade `coches.ficha`)."""
    r, v = reserva_viva(conn, coche_id), venta_vigente(conn, coche_id)
    salida: dict = {"reserva": None, "venta": None, "por_devolver": [], "formas": FORMAS}
    if r:
        cl = _cliente(conn, r["cliente_id"])
        salida["reserva"] = {**{k: r[k] for k in ("id", "cliente_id", "precio_cent", "senal_cent", "hasta",
                                                  "condiciones", "momento")}, "cliente": cl["completo"],
                             "telefono": cl["telefono"], "vencida": r["hasta"] < hoy.isoformat(),
                             "aviso": AVISO_SENAL if r["senal_cent"] else None}
    if v:
        cl = _cliente(conn, v["cliente_id"])
        ya = pagado(conn, coche_id, v["cliente_id"])
        e = conn.execute("SELECT * FROM coche_entrega WHERE venta_id = ?", (v["id"],)).fetchone()
        salida["venta"] = {**{k: v[k] for k in ("id", "cliente_id", "factura_id", "factura", "fecha", "regimen",
                                                "precio_cent", "consumidor", "garantia_meses", "garantia_pactada",
                                                "defectos")},
                           "regimen_texto": cuentas.REGIMENES[v["regimen"]], "cliente": cl["completo"],
                           "telefono": cl["telefono"], "pagado_cent": ya, "falta_cent": v["precio_cent"] - ya,
                           "entrega": dict(e) if e else None, "garantia": garantia(conn, v, hoy)}
    vigente = v["cliente_id"] if v else r["cliente_id"] if r else None
    for f in conn.execute("SELECT DISTINCT cliente_id FROM coche_cobro WHERE coche_id = ?", (coche_id,)):
        ya = pagado(conn, coche_id, f["cliente_id"])
        if f["cliente_id"] != vigente and ya:
            salida["por_devolver"].append({"cliente_id": f["cliente_id"], "importe_cent": ya,
                                           "retenido_cent": min(_retenido(conn, coche_id, f["cliente_id"]), ya),
                                           "cliente": _cliente(conn, f["cliente_id"])["completo"]})
    salida["cobros"] = [{**dict(f), "forma_texto": FORMAS[f["forma"]]} for f in conn.execute(
        "SELECT x.id, x.tipo, x.forma, x.importe_cent, x.nota, x.momento, x.cliente_id, p.nombre AS persona,"
        " TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente FROM coche_cobro x JOIN persona p"
        " ON p.id = x.persona_id JOIN cliente c ON c.id = x.cliente_id WHERE x.coche_id = ? ORDER BY x.id",
        (coche_id,))]
    return salida


def de_cliente(conn: sqlite3.Connection, cliente_id: int, hoy: date) -> list[dict]:
    """Los coches de un cliente para su ficha (K7, F5 de la auditoría K6): los que tiene reservados y los comprados.
    Lo ven los tres roles: ni compra ni margen."""
    salida = []
    for f in conn.execute("SELECT coche_id FROM coche_venta WHERE cliente_id = ? UNION SELECT coche_id FROM"
                          " coche_reserva WHERE cliente_id = ? ORDER BY coche_id DESC", (cliente_id, cliente_id)):
        c = conn.execute("SELECT * FROM coche WHERE id = ?", (f["coche_id"],)).fetchone()
        x = de_coche(conn, c["id"], hoy)
        fila = {"id": c["id"], "marca": c["marca"], "modelo": c["modelo"], "matricula": c["matricula"],
                "referencia": c["referencia"]}
        if x["venta"] and x["venta"]["cliente_id"] == cliente_id:
            v = x["venta"]
            salida.append({**fila, "que": "comprado", "fecha": v["fecha"], "precio_cent": v["precio_cent"],
                           "falta_cent": v["falta_cent"], "entregado": bool(v["entrega"]),
                           "garantia_hasta": v["garantia"]["hasta"] if v["garantia"] else None,
                           "en_garantia": bool(v["garantia"] and v["garantia"]["vigente"])})
        elif x["reserva"] and x["reserva"]["cliente_id"] == cliente_id:
            r = x["reserva"]
            salida.append({**fila, "que": "reservado", "fecha": r["momento"][:10], "precio_cent": r["precio_cent"],
                           "hasta": r["hasta"], "senal_cent": r["senal_cent"]})
    return salida


def lista(conn: sqlite3.Connection, desde: str, hasta: str, hoy: date) -> dict:
    """Las ventas en vigor entre dos fechas con lo que dejan (CO13), y sus totales."""
    ventas = []
    for v in conn.execute(
            "SELECT v.*, f.codigo AS factura, f.fecha, c.referencia, c.matricula, c.marca, c.modelo,"
            " TRIM(cl.nombre || ' ' || IFNULL(cl.apellidos, '')) AS cliente, co.fecha AS comprado,"
            " EXISTS (SELECT 1 FROM coche_entrega e WHERE e.venta_id = v.id) AS entregado"
            " FROM coche_venta v JOIN factura f ON f.id = v.factura_id JOIN coche c ON c.id = v.coche_id"
            " JOIN cliente cl ON cl.id = v.cliente_id JOIN coche_compra co ON co.id = v.compra_id"
            " WHERE f.fecha BETWEEN ? AND ? AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id ="
            " v.factura_id) ORDER BY f.fecha DESC, v.id DESC", (desde, hasta)):
        x = resultado_real(conn, v)
        ventas.append({**{k: v[k] for k in ("id", "coche_id", "factura_id", "factura", "fecha", "referencia",
                                            "matricula", "marca", "modelo", "cliente", "regimen", "precio_cent",
                                            "entregado")},
                       "falta_cent": v["precio_cent"] - pagado(conn, v["coche_id"], v["cliente_id"]),
                       "dias": (date.fromisoformat(v["fecha"]) - date.fromisoformat(v["comprado"])).days,
                       "coste_cent": x["coste_compra_cent"] + x["gastos_cent"], "iva_cent": x["iva_venta_cent"],
                       "margen_cent": x["margen_neto_cent"]})
    n = len(ventas)
    return {"ventas": ventas, "totales": {
        "numero": n, "precio_cent": sum(v["precio_cent"] for v in ventas),
        "iva_cent": sum(v["iva_cent"] for v in ventas),
        "margen_cent": sum(v["margen_cent"] for v in ventas), "falta_cent": sum(v["falta_cent"] for v in ventas),
        "margen_medio_cent": round(sum(v["margen_cent"] for v in ventas) / n) if n else None,
        "dias_medios": round(sum(v["dias"] for v in ventas) / n) if n else None}}


# --- El libro del REBU (CO8) ---------------------------------------------------------------------------------------

COLUMNAS_LIBRO = ("Descripción del bien", "Documento de compra", "Fecha de compra", "Precio de compra",
                  "Factura de venta", "Fecha de venta", "Precio de venta", "IVA de la venta", "Régimen general")


def libro_rebu(conn: sqlite3.Connection, desde: str, hasta: str) -> list[dict]:
    """Los siete datos del RD 1624/1992, art. 51.a), de cada coche comprado con derecho al REBU que se compró o se
    vendió entre las dos fechas. Los que al final van en régimen general se quedan, con su indicación (7.º). Una venta
    rectificada sale con su rectificativa en negativo. Cada venta lleva la compra con la que se facturó: si después se
    corrige la compra, lo ya facturado no cambia ni desaparece."""
    filas = []
    for c in conn.execute("SELECT * FROM coche ORDER BY id"):
        def apunte(compra, factura=None, vendido=None, venta=None, iva=None, general=False, c=c) -> dict:
            return {"coche_id": c["id"], "descripcion": f"{c['marca']} {c['modelo']}, " + ", ".join(
                x for x in (c["matricula"], c["bastidor"]) if x), "documento": compra["documento_numero"],
                "comprado": compra["comprado"], "compra_cent": compra["compra_cent"], "factura": factura,
                "vendido": vendido, "venta_cent": venta, "iva_cent": iva, "general": general}

        # Cada venta, con la compra con la que se facturó: si después se corrige la compra, lo ya anotado no cambia.
        ventas = conn.execute(
            "SELECT v.regimen, v.precio_cent, v.cuota_cent, f.codigo, f.fecha, r.codigo AS rect, r.fecha AS rect_fecha,"
            " x.fecha AS comprado, x.documento_numero, x.precio_cent AS compra_cent, x.tributacion FROM coche_venta v"
            " JOIN factura f ON f.id = v.factura_id JOIN coche_compra x ON x.id = v.compra_id"
            " LEFT JOIN factura r ON r.rectifica_id = f.id WHERE v.coche_id = ? ORDER BY v.id", (c["id"],)).fetchall()
        for v in ventas:
            if v["tributacion"] not in cuentas.LETRA_135:
                continue
            general = v["regimen"] == "general"
            filas.append(apunte(v, v["codigo"], v["fecha"], v["precio_cent"], v["cuota_cent"], general))
            if v["rect"]:
                filas.append(apunte(v, v["rect"], v["rect_fecha"], -v["precio_cent"], -v["cuota_cent"], general))
        if not ventas or ventas[-1]["rect"]:
            ultima = conn.execute("SELECT fecha AS comprado, documento_numero, precio_cent AS compra_cent, tributacion"
                                  " FROM coche_compra WHERE coche_id = ? ORDER BY id DESC LIMIT 1",
                                  (c["id"],)).fetchone()
            if ultima["tributacion"] in cuentas.LETRA_135:
                filas.append(apunte(ultima))
    filas.sort(key=lambda a: (a["comprado"], a["coche_id"]))  # estable: cada venta seguida de su rectificativa
    return [a for a in filas if desde <= a["comprado"] <= hasta or (a["vendido"] and desde <= a["vendido"] <= hasta)]


def libro_csv(conn: sqlite3.Connection, desde: str, hasta: str) -> str:
    def texto(v):
        return "'" + v if v and v[:1] in ("=", "+", "-", "@") else v or ""

    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    w.writerow(COLUMNAS_LIBRO)
    for a in libro_rebu(conn, desde, hasta):
        w.writerow([texto(a["descripcion"]), texto(a["documento"]), _es(a["comprado"]), coches._euros(a["compra_cent"]),
                    a["factura"] or "", _es(a["vendido"]) if a["vendido"] else "",
                    "" if a["venta_cent"] is None else coches._euros(a["venta_cent"]),
                    "" if a["iva_cent"] is None else coches._euros(a["iva_cent"]), "sí" if a["general"] else ""])
    return salida.getvalue()


# --- Lo que piden otros módulos ------------------------------------------------------------------------------------

def de_factura(conn: sqlite3.Connection, factura_id: int) -> dict | None:
    """Para `facturacion.factura_completa`: el coche y la mención si la factura es de un coche (o la rectifica)."""
    f = conn.execute("SELECT rectifica_id, rebu FROM factura WHERE id = ?", (factura_id,)).fetchone()
    v = f and (de_factura_id(conn, factura_id)
               or (de_factura_id(conn, f["rectifica_id"]) if f["rectifica_id"] else None))
    if not v:
        return None
    c = coches._fila(conn, v["coche_id"])
    return {"coche_id": c["id"], "referencia": c["referencia"], "matricula": c["matricula"], "rebu": bool(f["rebu"]),
            "mencion": MENCION_REBU if f["rebu"] else None, "norma": NORMA_REBU if f["rebu"] else None}


def impuestos(conn: sqlite3.Connection, desde: str, hasta: str) -> dict:
    """Para el resumen del trimestre (`gastos.py`): el IVA de las ventas de coches (en REBU, el del margen), el de las
    compras con IVA y los gastos de los coches, y lo que se ingresó y costó lo vendido. Las rectificativas restan."""
    s = {"base_cent": 0, "cuota_cent": 0, "ingresos_cent": 0, "coste_cent": 0, "rebu_cent": 0, "ventas": 0}
    for v in conn.execute(
            "SELECT v.*, f.rectifica_id FROM factura f JOIN coche_venta v"  # noqa: S608
            " ON v.factura_id = IFNULL(f.rectifica_id, f.id)"
            f" WHERE {FACTURAS_COCHE} AND f.fecha BETWEEN ? AND ?", (desde, hasta)):
        signo = -1 if v["rectifica_id"] else 1
        x = resultado_real(conn, v)
        s["base_cent"] += signo * v["base_cent"]
        s["cuota_cent"] += signo * v["cuota_cent"]
        s["ingresos_cent"] += signo * (v["precio_cent"] - v["cuota_cent"])
        s["coste_cent"] += signo * (x["coste_compra_cent"] + x["gastos_cent"])
        s["rebu_cent"] += signo * v["precio_cent"] if v["regimen"] == "rebu" else 0
        s["ventas"] += signo
    gastos = conn.execute("SELECT IFNULL(SUM(iva_cent), 0) FROM coche_gasto WHERE anulado_por IS NULL AND fecha BETWEEN"
                          " ? AND ?", (desde, hasta)).fetchone()[0]
    compras = conn.execute(
        "SELECT IFNULL(SUM(x.iva_cent), 0) FROM coche_compra x WHERE x.tributacion = 'iva' AND x.fecha BETWEEN ? AND ?"
        " AND x.id = (SELECT MAX(id) FROM coche_compra WHERE coche_id = x.coche_id)", (desde, hasta)).fetchone()[0]
    return {**s, "soportado_cent": gastos + compras}


def cobros_del_dia(conn: sqlite3.Connection, dia: str) -> dict:
    """Para la caja: lo cobrado por coches ese día por forma de pago (las devoluciones restan)."""
    por_forma: dict[str, int] = {}
    n = 0
    for f in conn.execute("SELECT forma, COUNT(*) AS n, SUM(CASE tipo WHEN 'devolucion' THEN -importe_cent ELSE"
                          " importe_cent END) AS s FROM coche_cobro WHERE substr(momento, 1, 10) = ? GROUP BY forma",
                          (dia,)):
        por_forma[f["forma"]] = f["s"]
        n += f["n"]
    return {"cobros": n, "importe_cent": sum(por_forma.values()), "por_forma": por_forma}
