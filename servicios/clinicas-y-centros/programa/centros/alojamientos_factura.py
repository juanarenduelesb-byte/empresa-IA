"""Alojamientos (A7, 18/12/2026; AL6 y AL16): la factura de la estancia con su IVA.

Normas leídas en el BOE el 18/12/2026 con `curl` (texto consolidado; copia literal en
`servicios/oficios/alojamientos/normativa.md`, §1 bis y §1 quater):

- **Ley 37/1992, art. 20.Uno.23.º** (https://www.boe.es/buscar/act.php?id=BOE-A-1992-28740, «Última actualización
  publicada el 25/11/2026»). Está exento el arrendamiento de «edificios o partes de los mismos destinados
  exclusivamente a viviendas» (letra b), pero «la exención no comprenderá» (letra e', en la redacción del **Real
  Decreto-ley 29/2026, art. 7.Uno**, «con efectos desde el 1 de diciembre de 2026»; BOE-A-2026-20823) «los
  arrendamientos de apartamentos o viviendas amueblados cuando concurran cualquiera de las siguientes circunstancias:
  – El arrendador se obligue a la prestación de alguno de los servicios complementarios propios de la industria
  hotelera, tales como los de restaurante, limpieza, lavado de ropa u otros análogos. – Su duración a favor de un
  mismo arrendatario no supere las 30 noches, excepto si se produce en el apartamento o vivienda arrendada en la que el
  arrendador tenga su residencia habitual, en cuyo caso estarán exentos».
- **Ley 37/1992, art. 91.Uno.2.2.º** (RDL 29/2026, art. 7.Dos, desde el 1/12/2026): al 10 % «los servicios de
  hostelería, acampamento y balneario […]. Se incluyen en este número los arrendamientos de apartamentos o viviendas
  amueblados a que se refiere el artículo 20.Uno.23.º, letra e’)».
- **Ley 37/1992, art. 75.Uno.7.º** (devengo): «En los arrendamientos […] en el momento en que resulte exigible la parte
  del precio que comprenda cada percepción». Por eso una reserva contratada antes del 1/12/2026 puede tener el IVA
  devengado antes del cambio: se avisa y lo dice el asesor.
- **RD 1619/2012** (https://www.boe.es/buscar/act.php?id=BOE-A-2012-14696, «Última actualización publicada el
  31/03/2026»): **art. 4.1.a**, factura simplificada si no pasa de 400 € con IVA (el alojamiento no está en la lista
  del 4.2, que sube a 3.000 €; ver pregunta 20.h); **art. 6.1** (completa: número y serie, fecha, nombre, NIF del
  destinatario en las operaciones en España de quien está establecido aquí, 6.1.d 3.º, domicilio, descripción con el
  precio unitario sin impuesto, tipo, cuota aparte y fecha de la operación si no es la de la factura, 6.1.f a i; si
  está exenta, «una referencia […] a los preceptos correspondientes de la Ley del Impuesto», 6.1.j); **art. 7.1**
  (simplificada: número, fecha, fecha de la operación, NIF y nombre del que la expide, qué se presta, tipo y «IVA
  incluido», contraprestación total y la mención del 6.1.j) y **7.2** (NIF y domicilio del destinatario si lo pide).

**Qué hace el programa.** Por reserva **propone** el régimen con su motivo y cada requisito citado: exenta (art.
20.Uno.23.º), al 10 % (art. 91.Uno.2.2.º) o sin propuesta (lo decide el dueño). Lo que el programa no puede saber lo
dice el dueño en cada unidad (`unidad_iva`): si está **amueblada**, si se obliga a **servicios hoteleros** (y cuáles) y
si es donde **vive**. Recepción factura con lo propuesto; elegir otra cosa (o facturar sin propuesta) es del dueño, con
el motivo, que queda en la factura (lo «confirma el dueño», TERMINADO AL16). Lo que es del asesor (pregunta 20.e de
docs/21) se avisa y no se decide: si la limpieza de salida o la ropa de cama cuentan como servicio complementario, si
las 30 noches se cuentan por contrato o sumando reservas del mismo huésped (se avisa si las seguidas pasan de 30), qué
pasa si factura la plataforma, si una habitación es «apartamento o vivienda» y si es «vivienda» (letra b) un apartamento
turístico de más de 30 noches.

**El precio de la reserva lleva el IVA incluido** (es lo que paga el huésped; hipótesis de producto: la norma de
consumo que lo pide no se ha leído). La base sale de quitarle el tipo, como en la caja (`facturacion.base_y_cuota`).

**La factura** va en la serie de la caja (simplificada o completa, `facturacion.py`, N13), con una línea de la
estancia (noches × precio por noche sin IVA, redondeado al céntimo; el total de la línea es la base). Pasa por
`verifactu.registrar` como todas (apagado: no genera nada). Una vigente por reserva; para cambiarla, se **rectifica**
(rectificativa total por diferencias, mismo tipo) y se emite otra. Si la reserva cambia después de facturar, se avisa.

No hecho y dicho: tasa turística (no leída), cobros de la estancia (la factura no apunta el pago), facturas por
anticipos o por partes de una estancia, la «FechaOperacion» del registro VERI*FACTU (RRSIF art. 10.1.e; mismo hueco
que la pregunta 19.h) y las ventas de Informes (solo entra en el resumen de impuestos). Borrador sin revisión fiscal.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime

from . import alojamientos as al
from . import facturacion, verifactu
from .consentimientos import AVISO_BORRADOR, huella
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

FECHA_CAMBIO = date(2026, 12, 1)  # RDL 29/2026, art. 7.Uno y Dos: «Con efectos desde el 1 de diciembre de 2026»
MAX_NOCHES_10 = 30  # art. 20.Uno.23.º e'): «no supere las 30 noches»
# RD 1619/2012, art. 4.1.a: «no exceda de 400 euros, Impuesto sobre el Valor Añadido incluido»
MAX_SIMPLIFICADA_CENT = 40000
REGIMENES = {"exenta": 0, "reducido": 1000, "general": 2100}
NOMBRES = {"exenta": "Exenta de IVA", "reducido": "IVA del 10 %", "general": "IVA del 21 %"}
ART_E = "Ley 37/1992, art. 20.Uno.23.º e') (RDL 29/2026, art. 7.Uno)"
ART_10 = "Ley 37/1992, art. 91.Uno.2.2.º (RDL 29/2026, art. 7.Dos)"
ART_B = "Ley 37/1992, art. 20.Uno.23.º b)"
ART_DEVENGO = "Ley 37/1992, art. 75.Uno.7.º"
NORMA_FACTURA = "RD 1619/2012, arts. 4.1, 6.1 y 7.1"
# RD 1619/2012, art. 6.1.j y 7.1.i: la referencia al precepto de la Ley que la exime.
MENCION_EXENTA = "Operación exenta del IVA: Ley 37/1992, art. 20.Uno.23.º."
TIPOS_FACTURA = ("simplificada", "completa")


def _dia(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def _eur(cent: int) -> str:
    signo = "-" if cent < 0 else ""
    entero, resto = divmod(abs(cent), 100)
    return signo + f"{entero:,}".replace(",", ".") + f",{resto:02d} €"


def _texto(valor, nombre: str, maximo: int, minimo: int = 1) -> str | None:
    t = facturacion._limpio(valor if isinstance(valor, str) else None)
    if not t:
        return None
    if len(t) < minimo:
        raise DatoNoValido(f"Escribe {nombre} (al menos {minimo} letras).")
    if len(t) > maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} tiene como mucho {maximo} caracteres.")
    return t


def _persona(conn: sqlite3.Connection, persona_id: int) -> str:
    f = conn.execute("SELECT nombre FROM persona WHERE id = ? AND activa = 1", (persona_id,)).fetchone()
    if not f:
        raise NoEncontrado("La persona no existe o está dada de baja.")
    return f["nombre"]


def _reserva(conn: sqlite3.Connection, reserva_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM reserva WHERE id = ?", (reserva_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la reserva {reserva_id}.")
    return f


# --- Lo que dice el dueño de cada unidad ---------------------------------------------------------------------------

def iva_unidad(conn: sqlite3.Connection, unidad_id: int) -> dict | None:
    """Lo último que dijo el dueño de la unidad para el IVA, con quién y cuándo; None si no lo ha dicho."""
    f = conn.execute("SELECT i.*, p.nombre AS quien FROM unidad_iva i JOIN persona p ON p.id = i.persona_id"
                     " WHERE i.unidad_id = ? ORDER BY i.id DESC LIMIT 1", (unidad_id,)).fetchone()
    if not f:
        return None
    return {"amueblada": bool(f["amueblada"]), "servicios_hoteleros": bool(f["servicios_hoteleros"]),
            "servicios": f["servicios"], "residencia_dueno": bool(f["residencia_dueno"]), "quien": f["quien"],
            "momento": f["momento"]}


def guardar_iva_unidad(conn: sqlite3.Connection, unidad_id: int, d: dict, persona_id: int,
                       momento: datetime | None = None) -> dict:
    """El dueño dice de la unidad lo que pide el art. 20.Uno.23.º e'). Vale para las facturas siguientes; las ya
    emitidas no cambian. Se guarda como una fila nueva (queda quién y cuándo)."""
    momento = momento or datetime.now()
    al._fila_unidad(conn, unidad_id)
    _persona(conn, persona_id)
    valores = {}
    for campo, texto in (("amueblada", "si está amueblada"), ("servicios_hoteleros", "si das servicios hoteleros"),
                         ("residencia_dueno", "si es donde vives")):
        if not isinstance(d.get(campo), bool):
            raise DatoNoValido(f"Di {texto} (sí o no): lo pide la {ART_E}.")
        valores[campo] = int(d[campo])
    servicios = _texto(d.get("servicios"), "qué servicios das", 300, minimo=3)
    if valores["servicios_hoteleros"] and not servicios:
        raise DatoNoValido("Di qué servicios das durante la estancia (restaurante, limpieza, lavado de ropa u otros"
                           f" análogos, {ART_E}).")
    conn.execute("INSERT INTO unidad_iva (unidad_id, amueblada, servicios_hoteleros, servicios, residencia_dueno,"
                 " persona_id, momento) VALUES (?, ?, ?, ?, ?, ?, ?)",
                 (unidad_id, valores["amueblada"], valores["servicios_hoteleros"],
                  servicios if valores["servicios_hoteleros"] else None, valores["residencia_dueno"], persona_id,
                  momento.isoformat(timespec="seconds")))
    return iva_unidad(conn, unidad_id)


# --- La propuesta (AL16) -------------------------------------------------------------------------------------------

def _seguidas(conn: sqlite3.Connection, r: sqlite3.Row) -> int:
    """Noches del mismo titular en la misma unidad, sumando las reservas confirmadas pegadas a esta (la salida de una
    es la llegada de la otra). Para el aviso de las 30 noches «a favor de un mismo arrendatario» (pregunta 20.e)."""
    filas = conn.execute("SELECT id, llegada, salida FROM reserva WHERE unidad_id = ? AND cliente_id = ?"
                         " AND estado = 'confirmada' ORDER BY llegada", (r["unidad_id"], r["cliente_id"])).fetchall()
    bloque_ini, bloque_fin, total = r["llegada"], r["salida"], al.noches(r["llegada"], r["salida"])
    cambiado = True
    while cambiado:
        cambiado = False
        for f in filas:
            if f["id"] == r["id"]:
                continue
            if f["salida"] == bloque_ini:
                bloque_ini, total, cambiado = f["llegada"], total + al.noches(f["llegada"], f["salida"]), True
            elif f["llegada"] == bloque_fin:
                bloque_fin, total, cambiado = f["salida"], total + al.noches(f["llegada"], f["salida"]), True
    return total


def propuesta(conn: sqlite3.Connection, reserva_id: int) -> dict:
    """El régimen de IVA que propone el programa para la reserva, con su motivo, cada requisito citado y los avisos.
    `regimen` es None cuando el programa no propone nada (lo decide el dueño con su asesor)."""
    r = _reserva(conn, reserva_id)
    u = conn.execute("SELECT nombre, tipo FROM unidad WHERE id = ?", (r["unidad_id"],)).fetchone()
    iva = iva_unidad(conn, r["unidad_id"])
    noches = al.noches(r["llegada"], r["salida"])
    llegada = date.fromisoformat(r["llegada"])
    avisos: list[str] = []
    requisitos = [
        {"texto": "Estancia desde el 1/12/2026 (redacción del RDL 29/2026)",
         "articulo": "RDL 29/2026, art. 7.Uno y Dos",
         "cumple": llegada >= FECHA_CAMBIO},
        {"texto": "Apartamento o vivienda amueblados", "articulo": ART_E,
         "cumple": None if iva is None else iva["amueblada"]},
        {"texto": "El dueño se obliga a servicios propios de la industria hotelera (restaurante, limpieza, lavado de"
                  " ropa u otros análogos)", "articulo": f"{ART_E}, primer guion",
         "cumple": None if iva is None else iva["servicios_hoteleros"]},
        {"texto": f"{noches} noches: no pasa de 30 a favor de un mismo arrendatario",
         "articulo": f"{ART_E}, segundo guion",
         "cumple": noches <= MAX_NOCHES_10},
        {"texto": "Es la vivienda donde el dueño tiene su residencia habitual (entonces, exenta)",
         "articulo": f"{ART_E}, segundo guion, excepción", "cumple": None if iva is None else iva["residencia_dueno"]},
    ]
    if u["tipo"] == "habitacion":
        avisos.append("Es una habitación: si cuenta como «apartamento o vivienda» lo confirma tu asesor"
                      " (pregunta 20.e).")
    if r["fecha_contrato"] < FECHA_CAMBIO.isoformat():
        avisos.append(f"La reserva se hizo el {_dia(r['fecha_contrato'])}, antes del 1/12/2026: el IVA se devenga"
                      " cuando"
                      f" se puede exigir el precio ({ART_DEVENGO}). Si se cobró antes, puede ir con la ley anterior:"
                      " lo dice tu asesor.")
    if r["origen"] in ("airbnb", "booking", "vrbo"):
        avisos.append("Reserva de plataforma: la factura de la estancia la hace el alojamiento; si la plataforma"
                      " factura"
                      " algo al huésped por su cuenta, no cambia esta. Lo confirma tu asesor (pregunta 20.e).")
    seguidas = _seguidas(conn, r)
    if noches <= MAX_NOCHES_10 < seguidas:
        avisos.append(f"El mismo titular tiene reservas seguidas en esta unidad que suman {seguidas} noches. Si las 30"
                      " noches se cuentan sumándolas, esta estancia estaría exenta: lo dice tu asesor (pregunta 20.e).")

    def sale(regimen: str | None, motivo: str, articulo: str | None) -> dict:
        return {"regimen": regimen, "nombre": NOMBRES.get(regimen, "Sin propuesta"), "motivo": motivo,
                "articulo": articulo, "requisitos": requisitos, "avisos": avisos, "noches": noches,
                "iva_unidad": iva, "unidad": u["nombre"]}

    if llegada < FECHA_CAMBIO:
        return sale(None, "La estancia empieza antes del 1/12/2026: la redacción anterior del art. 20.Uno.23.º e')"
                          " no se"
                          " ha leído. Lo decide el dueño con su asesor.", None)
    if iva is None:
        return sale(None, f"Falta decir en la unidad «{u['nombre']}» si está amueblada, si das servicios hoteleros y si"
                          " vives en ella: sin eso no se puede proponer.", None)
    if not iva["amueblada"]:
        return sale(None, f"Sin amueblar no es la letra e'): el alquiler de vivienda puede estar exento ({ART_B}), pero"
                          " lo dice tu asesor.", None)
    if iva["servicios_hoteleros"]:
        return sale("reducido", f"Amueblada y con servicios propios de la industria hotelera ({iva['servicios']}): no"
                                f" está exenta ({ART_E}, primer guion) y va al 10 % ({ART_10}).", f"{ART_E}; {ART_10}")
    if noches <= MAX_NOCHES_10 and iva["residencia_dueno"]:
        return sale("exenta", f"{noches} noches, pero en la vivienda donde el dueño tiene su residencia habitual:"
                              f" «estarán exentos» ({ART_E}, segundo guion).", ART_E)
    if noches <= MAX_NOCHES_10:
        return sale("reducido", f"Amueblada y de {noches} noches (no pasa de 30): no está exenta ({ART_E}, segundo"
                                f" guion) y va al 10 % ({ART_10}).", f"{ART_E}; {ART_10}")
    return sale("exenta", f"Amueblada, sin servicios hoteleros y de {noches} noches (más de 30): no entra en la"
                          " letra e')"
                          f" y queda en la exención del alquiler de vivienda ({ART_B}). Propuesta: si un apartamento"
                          " turístico es «vivienda» a estos efectos lo dice tu asesor.", ART_B)


# --- La factura (AL6) ----------------------------------------------------------------------------------------------

def _vigente(conn: sqlite3.Connection, reserva_id: int) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT x.*, f.codigo, f.fecha, f.tipo, f.total_cent FROM reserva_factura x"
        " JOIN factura f ON f.id = x.factura_id"
        " WHERE x.reserva_id = ? AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = x.factura_id)",
        (reserva_id,)).fetchone()


def _destinatario(conn: sqlite3.Connection, cliente_id: int, dado: dict | None) -> dict:
    c = conn.execute("SELECT nombre, apellidos, fiscal_nombre, fiscal_nif, fiscal_direccion FROM cliente WHERE id = ?",
                     (cliente_id,)).fetchone()
    dado = dado or {}
    nombre = facturacion._limpio(dado.get("nombre")) or facturacion._limpio(c["fiscal_nombre"]) or " ".join(
        x for x in (c["nombre"], c["apellidos"]) if x)
    nif = (facturacion._limpio(dado.get("nif")) or facturacion._limpio(c["fiscal_nif"])).upper()
    domicilio = facturacion._limpio(dado.get("direccion")) or facturacion._limpio(c["fiscal_direccion"])
    for valor, nombre_campo, maximo in ((nombre, "nombre", 200), (nif, "NIF", 20), (domicilio, "domicilio", 300)):
        if len(valor) > maximo:
            raise DatoNoValido(f"El {nombre_campo} del destinatario tiene como mucho {maximo} caracteres.")
    return {"destinatario_nombre": nombre or None, "destinatario_nif": nif or None,
            "destinatario_direccion": domicilio or None}


def componer(f: dict, r: dict, regimen: str, base: int, cuota: int, total: int, noches: int, motivo: str | None,
             emitida_por: str) -> str:
    """El texto exacto de la factura de la estancia. Cambiar una coma cambia la huella."""
    completa = f["tipo"] == "completa"
    por_noche = round(base / noches) if regimen != "exenta" else round(total / noches)
    texto = [
        f"{f['emisor_nombre']} · NIF {f['emisor_nif']} · {f['emisor_direccion']}",
        f"FACTURA{'' if completa else ' SIMPLIFICADA'} {f['codigo']} · Fecha de expedición: {_dia(f['fecha'])}",
        AVISO_BORRADOR,
        "",
    ]
    if f["destinatario_nombre"] and (completa or f["destinatario_nif"]):
        texto.append(f"Cliente: {f['destinatario_nombre']} · NIF {f['destinatario_nif']} ·"
                     f" {f['destinatario_direccion']}")
    texto += [
        f"Reserva {r['numero']} · {r['unidad']}",
        f"Fecha de la operación: estancia del {_dia(r['llegada'])} al {_dia(r['salida'])} ({noches} noches).",
        "",
    ]
    if regimen == "exenta":
        texto += [f"Alojamiento: {noches} noches × {_eur(por_noche)} por noche (redondeado al céntimo)"
                  f" = {_eur(total)}", "", MENCION_EXENTA, f"Total de la factura: {_eur(total)}"]
    else:
        tipo = "10 %" if regimen == "reducido" else "21 %"
        texto += [f"Alojamiento: {noches} noches × {_eur(por_noche)} por noche sin IVA (redondeado al céntimo)"
                  f" = {_eur(base)}", "",
                  f"Base imponible: {_eur(base)}", f"IVA del {tipo}: {_eur(cuota)}",
                  f"Total de la factura (IVA incluido): {_eur(total)}"]
        if regimen == "reducido":
            texto.append(f"IVA del 10 % por arrendamiento de apartamento o vivienda amueblados ({ART_10}).")
    if motivo:
        texto.append(f"IVA elegido por el dueño: {motivo}")
    texto += ["", f"Emitida por {emitida_por}, en nombre de {f['emisor_nombre']}."]
    return "\n".join(texto)


def _insertar(conn: sqlite3.Connection, cab: dict, lineas: list[tuple], base: int, cuota: int, exento: int,
              tipo_bp: int, momento: datetime) -> int:
    """Como `facturacion._insertar`, pero con el tipo de la factura (no el del centro) y la línea sin IVA."""
    cab = {**cab, "tipo_iva_bp": tipo_bp, "base_cent": base, "cuota_cent": cuota, "exento_cent": exento,
           "total_cent": base + cuota + exento, "emitida_en": momento.isoformat(timespec="seconds")}
    factura_id = conn.execute(f"INSERT INTO factura ({', '.join(cab)}) VALUES ({', '.join('?' * len(cab))})",  # noqa: S608
                              tuple(cab.values())).lastrowid
    conn.executemany(
        "INSERT INTO linea_factura (factura_id, descripcion, cantidad, precio_unit_cent, total_cent, exento_iva)"
        " VALUES (?, ?, ?, ?, ?, ?)", [(factura_id, *ln) for ln in lineas])
    verifactu.registrar(conn, factura_id, "alta")
    return factura_id


def emitir(conn: sqlite3.Connection, reserva_id: int, persona_id: int, regimen: str, tipo: str = "simplificada",
           destinatario: dict | None = None, motivo: str | None = None, puede_elegir: bool = False,
           serie: str | None = None, momento: datetime | None = None) -> int:
    """Emite la factura de la estancia. `puede_elegir` es del dueño: sin él, solo con lo que propone el programa.
    Devuelve el id de la factura."""
    momento = momento or datetime.now()
    if regimen not in REGIMENES:
        raise DatoNoValido("El IVA de la estancia es «exenta», «reducido» (10 %) o «general» (21 %).")
    if tipo not in TIPOS_FACTURA:
        raise DatoNoValido("La factura es simplificada o completa.")
    with transaccion(conn):
        r = _reserva(conn, reserva_id)
        if r["estado"] != "confirmada":
            raise DatoNoValido("Una reserva anulada no se factura.")
        if (v := _vigente(conn, reserva_id)) is not None:
            raise DatoNoValido(f"La reserva ya tiene la factura {v['codigo']}. Para cambiarla, rectifícala primero.")
        quien = _persona(conn, persona_id)
        p = propuesta(conn, reserva_id)
        motivo = _texto(motivo, "el motivo del IVA", 300, minimo=5)
        if regimen != p["regimen"]:
            if not puede_elegir:
                raise DatoNoValido("Elegir otro IVA que el propuesto (o facturar sin propuesta) es del dueño: lo"
                                   " confirma él, con el motivo.")
            if not motivo:
                raise DatoNoValido(f"La propuesta es «{p['nombre']}»: si eliges «{NOMBRES[regimen]}», escribe por qué"
                                   " (queda en la factura).")
        else:
            motivo = None
        total = r["precio_cent"]
        if total <= 0:
            raise DatoNoValido("La reserva no tiene precio: apúntalo antes de facturar.")
        dest = _destinatario(conn, r["cliente_id"], destinatario)
        if tipo == "simplificada":
            if total > MAX_SIMPLIFICADA_CENT:
                raise DatoNoValido("La estancia pasa de 400 € con IVA: va en factura completa (RD 1619/2012, art."
                                   " 4.1.a).")
            if not (dest["destinatario_nif"] and dest["destinatario_direccion"]):
                # Art. 7.2: NIF y domicilio solo si los pide el destinatario. Sin ellos, la simplificada va sin él.
                dest = {"destinatario_nombre": None, "destinatario_nif": None, "destinatario_direccion": None}
        elif not all(dest.values()):
            raise DatoNoValido("La factura completa lleva nombre, NIF y domicilio del cliente (RD 1619/2012, art."
                               " 6.1.c,"
                               " d 3.º y e): apúntalos en su ficha (datos fiscales) o aquí.")
        tipo_bp = REGIMENES[regimen]
        if regimen == "exenta":
            base, cuota, exento = 0, 0, total
        else:
            base, cuota = facturacion.base_y_cuota(total, tipo_bp)
            exento = 0
        emisor = facturacion._emisor(conn)
        fecha = momento.date().isoformat()
        codigo_serie = facturacion._serie(conn, serie, tipo)
        anio, numero, codigo = facturacion._numerar(conn, codigo_serie, fecha)
        noches = p["noches"]
        linea_total = exento if regimen == "exenta" else base
        lineas = [(f"Alojamiento en {p['unidad']} del {_dia(r['llegada'])} al {_dia(r['salida'])} (reserva"
                   f" {r['numero']})", noches, round(linea_total / noches), linea_total, int(regimen == "exenta"))]
        cab = {"serie": codigo_serie, "anio": anio, "numero": numero, "codigo": codigo, "tipo": tipo, "fecha": fecha,
               "ticket_id": None, "rectifica_id": None, "motivo": None, "emisor_nombre": emisor["nombre"],
               "emisor_nif": emisor["nif"], "emisor_direccion": emisor["direccion"], "cliente_id": r["cliente_id"],
               **dest, "emitida_por": persona_id}
        factura_id = _insertar(conn, cab, lineas, base, cuota, exento, tipo_bp, momento)
        f = dict(conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone())
        doc = componer(f, {"numero": r["numero"], "unidad": p["unidad"], "llegada": r["llegada"],
                           "salida": r["salida"]}, regimen, base, cuota, total, noches, motivo, quien)
        conn.execute(
            "INSERT INTO reserva_factura (reserva_id, reserva_version, factura_id, regimen, propuesto, motivo,"
            " requisitos, noches, documento, documento_sha256, persona_id, creado)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (reserva_id, r["version"], factura_id, regimen, p["regimen"], motivo,
             json.dumps({"motivo": p["motivo"], "requisitos": p["requisitos"], "avisos": p["avisos"]},
                        ensure_ascii=False), noches, doc, huella(doc.encode("utf-8")), persona_id,
             momento.isoformat(timespec="seconds")))
        return factura_id


def de_factura_id(conn: sqlite3.Connection, factura_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM reserva_factura WHERE factura_id = ?", (factura_id,)).fetchone()


def rectificar(conn: sqlite3.Connection, factura_id: int, motivo: str, persona_id: int, fecha: str | None = None,
               serie: str | None = None, momento: datetime | None = None) -> int:
    """Rectificativa total por diferencias de la factura de una estancia: la misma línea en negativo, mismo tipo.
    Después se puede emitir otra. Devuelve el id de la rectificativa."""
    momento = momento or datetime.now()
    motivo = facturacion._limpio(motivo)
    if len(motivo) < 5:
        raise DatoNoValido("La rectificativa lleva el motivo.")
    with transaccion(conn):
        x = de_factura_id(conn, factura_id)
        if x is None:
            raise NoEncontrado("Esa factura no es de una estancia.")
        original = conn.execute("SELECT * FROM factura WHERE id = ?", (factura_id,)).fetchone()
        if conn.execute("SELECT codigo FROM factura WHERE rectifica_id = ?", (factura_id,)).fetchone():
            raise DatoNoValido(f"La factura {original['codigo']} ya está rectificada.")
        _persona(conn, persona_id)
        fecha = (fecha or momento.date().isoformat())[:10]
        try:
            fecha = date.fromisoformat(fecha).isoformat()
        except ValueError:
            raise DatoNoValido(f"Fecha no válida: «{fecha}».") from None
        if fecha < original["fecha"]:
            raise DatoNoValido("La rectificativa no puede tener fecha anterior a la factura que rectifica.")
        emisor = facturacion._emisor(conn)
        codigo_serie = facturacion._serie(conn, serie, "rectificativa")
        anio, numero, codigo = facturacion._numerar(conn, codigo_serie, fecha)
        lineas = [(ln["descripcion"], -ln["cantidad"], ln["precio_unit_cent"], -ln["total_cent"], ln["exento_iva"])
                  for ln in conn.execute("SELECT * FROM linea_factura WHERE factura_id = ? ORDER BY id", (factura_id,))]
        numero_reserva = conn.execute("SELECT numero FROM reserva WHERE id = ?", (x["reserva_id"],)).fetchone()[0]
        return _insertar(conn, {
            "serie": codigo_serie, "anio": anio, "numero": numero, "codigo": codigo, "tipo": "rectificativa",
            "fecha": fecha, "ticket_id": None, "rectifica_id": factura_id,
            "motivo": f"Rectifica la factura {original['codigo']} del {_dia(original['fecha'])} (estancia de la reserva"
                      f" {numero_reserva}): {motivo}",
            "emisor_nombre": emisor["nombre"], "emisor_nif": emisor["nif"], "emisor_direccion": emisor["direccion"],
            "cliente_id": original["cliente_id"], "destinatario_nombre": original["destinatario_nombre"],
            "destinatario_nif": original["destinatario_nif"],
            "destinatario_direccion": original["destinatario_direccion"], "emitida_por": persona_id,
        }, lineas, -original["base_cent"], -original["cuota_cent"], -original["exento_cent"],
            original["tipo_iva_bp"], momento)


# --- Para la pantalla y la API -------------------------------------------------------------------------------------

def facturas(conn: sqlite3.Connection, reserva_id: int) -> list[dict]:
    """Las facturas de la estancia (también las rectificadas, con su rectificativa)."""
    salida = []
    for x in conn.execute(
            "SELECT x.id, x.factura_id, x.regimen, x.propuesto, x.motivo, x.reserva_version, x.creado, f.codigo,"
            " f.fecha,"
            " f.tipo, f.total_cent, f.base_cent, f.cuota_cent, f.exento_cent, p.nombre AS quien,"
            " r.codigo AS rectificada_por, r.id AS rectificativa_id"
            " FROM reserva_factura x JOIN factura f ON f.id = x.factura_id JOIN persona p ON p.id = x.persona_id"
            " LEFT JOIN factura r ON r.rectifica_id = f.id WHERE x.reserva_id = ? ORDER BY x.id", (reserva_id,)):
        d = dict(x)
        d["nombre_regimen"] = NOMBRES[d["regimen"]]
        d["vigente"] = d["rectificada_por"] is None
        salida.append(d)
    return salida


def de_reserva(conn: sqlite3.Connection, reserva_id: int) -> dict:
    """Todo lo de la factura de una estancia para su pantalla: propuesta, lo dicho de la unidad, facturas y avisos."""
    r = _reserva(conn, reserva_id)
    lista = facturas(conn, reserva_id)
    vigente = next((x for x in lista if x["vigente"]), None)
    avisos = []
    if vigente and vigente["reserva_version"] != r["version"]:
        avisos.append(f"La reserva ha cambiado después de la factura {vigente['codigo']}: si cambió el precio o las"
                      " fechas, rectifícala y emite otra.")
    if vigente and r["estado"] == "anulada":
        avisos.append(f"La reserva está anulada y la factura {vigente['codigo']} sigue vigente: si no hubo estancia,"
                      " rectifícala (lo que se devuelve, lo dice tu asesor).")
    return {"reserva_id": reserva_id, "unidad_id": r["unidad_id"], "estado": r["estado"],
            "precio_cent": r["precio_cent"], "propuesta": propuesta(conn, reserva_id), "facturas": lista,
            "vigente": vigente, "avisos": avisos, "regimenes": NOMBRES,
            "simplificada_hasta_cent": MAX_SIMPLIFICADA_CENT, "puede_simplificada": r["precio_cent"]
            <= MAX_SIMPLIFICADA_CENT, "destinatario": _destinatario(conn, r["cliente_id"], None),
            "verifactu": verifactu.estado(conn), "norma": NORMA_FACTURA}


def documento(conn: sqlite3.Connection, factura_id: int) -> dict:
    x = de_factura_id(conn, factura_id)
    if x is None:
        raise NoEncontrado("Esa factura no es de una estancia.")
    return {"factura_id": factura_id, "reserva_id": x["reserva_id"], "documento": x["documento"],
            "documento_sha256": x["documento_sha256"], "regimen": x["regimen"], "nombre_regimen": NOMBRES[x["regimen"]],
            "propuesto": x["propuesto"], "motivo": x["motivo"], "requisitos": json.loads(x["requisitos"])}


def de_factura(conn: sqlite3.Connection, factura_id: int) -> dict | None:
    """Para `facturacion.factura_completa`: la reserva y el régimen si la factura es de una estancia (o la
    rectifica)."""
    f = conn.execute("SELECT rectifica_id FROM factura WHERE id = ?", (factura_id,)).fetchone()
    if f is None:
        return None
    x = de_factura_id(conn, factura_id) or (de_factura_id(conn, f["rectifica_id"]) if f["rectifica_id"] else None)
    if x is None:
        return None
    r = conn.execute("SELECT numero, llegada, salida FROM reserva WHERE id = ?", (x["reserva_id"],)).fetchone()
    return {"reserva_id": x["reserva_id"], "reserva": r["numero"], "llegada": r["llegada"], "salida": r["salida"],
            "regimen": x["regimen"], "nombre_regimen": NOMBRES[x["regimen"]],
            "mencion_exenta": MENCION_EXENTA if x["regimen"] == "exenta" else None}


# Para impuestos (`gastos._ventas`): las facturas de estancias y sus rectificativas.
FACTURAS_ESTANCIA = ("(f.id IN (SELECT factura_id FROM reserva_factura)"
                     " OR f.rectifica_id IN (SELECT factura_id FROM reserva_factura))")
