"""Presupuestos para autónomos (B1, PR4 a PR8 de `servicios/empresas-y-autonomos/TERMINADO.md`; D-057, propuesta).

- **Borrador** (`pres`, `pres_linea`). Cuelga del cliente. Cada línea sale de la tarifa (se copian descripción, unidad y
  precio sin IVA: cambiar la tarifa después no cambia el presupuesto) o se escribe a mano. Puede faltarle la cantidad o
  el precio mientras se prepara; así no se presenta.
- **Cuentas**, siempre en código. Importe = cantidad × precio, menos el descuento de la línea. El descuento general se
  aplica a la base de cada tipo de IVA y la cuota se calcula sobre esa base. Todo al céntimo, con las mitades hacia
  arriba. La retención de IRPF (RD 439/2007, art. 95.1) va sobre la base y es una previsión: aquí no se factura.
- **IVA.** 21, 10 o 4 % (Ley 37/1992, arts. 90 y 91) o sin IVA con su motivo, por línea o para todo. Lo elige el
  autónomo: el programa no comprueba si corresponde y el documento no lo afirma.
- **Opcionales.** Una línea opcional no suma en el total; el cliente la elige al aceptar.
- **Presentar.** Copia el borrador con el texto exacto del documento y su huella, y le da número la primera vez
  (P-año-número; no es una numeración de facturas). Cambiar el borrador y volver a presentar crea la versión siguiente;
  la anterior queda «sustituida» y se conserva. Lo presentado lo protege la base (migración `presupuestos`).
- **Validez.** La pone el autónomo, 30 días si no dice otra cosa: es el mínimo del RD 58/1988, art. 3.1, para quien
  repara aparatos de uso doméstico; para lo demás no se ha leído ningún plazo. Callar no es aceptar (RDLeg 1/2007,
  art. 101.1): sin respuesta, caduca.
- **Desistimiento.** Al presentar hay que decir quién contrata y dónde firma: si es un consumidor fuera del local, el
  documento lleva la información y el formulario del anexo I del RDLeg 1/2007. Borrador para abogado.
- **El texto se vuelve a componer para comprobarlo** (`verificar`). Por eso cada documento guarda su `plantilla`: si
  cambia la redacción (también la legal), los ya presentados tienen que seguir saliendo con la suya. Lo vigila
  `tests/centros/test_textos_congelados.py`.
Copia literal de la norma: `servicios/empresas-y-autonomos/presupuestos/normativa.md`.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta

from . import banco_precios, visto
from .consentimientos import huella
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .presupuesto_obra import _dia, _eur, _redondea, _texto, importe, num

TIPOS_IVA = {2100: "21 %", 1000: "10 %", 400: "4 %", 0: "Sin IVA"}
# RD 439/2007, art. 95.1 (15 y 7 %) y 95.6 (1 %, quien está en módulos y trabaja para una empresa).
RETENCIONES = {0: "Sin retención", 100: "1 % (en módulos)", 700: "7 %", 1500: "15 %"}
CADA = {"mes": "cada mes", "trimestre": "cada tres meses", "semestre": "cada seis meses", "anio": "cada año"}
MESES = {"mes": 1, "trimestre": 3, "semestre": 6, "anio": 12}
# Consumidor (RDLeg 1/2007, art. 3.1): un particular, y también una comunidad de vecinos o una asociación sin ánimo de
# lucro. Por eso las opciones no dicen «particular».
CONTRATOS = {
    "empresa": "Una empresa o un profesional",
    "local": "Un consumidor, y firma en mi local",
    "fuera": "Un consumidor, y firma en su casa o fuera de mi local",
    "visita": "Un consumidor al que visité sin que lo pidiera",
    "distancia": "Un consumidor, y acepta a distancia (correo, teléfono)",
    "urgente": "Un consumidor que me llamó para una reparación o mantenimiento urgente",
}
DESISTIMIENTO = {"fuera": 14, "distancia": 14, "visita": 30}  # RDLeg 1/2007, art. 102.1
MOTIVOS = {"precio": "Precio", "plazo": "Plazo", "otro_proveedor": "Eligió a otro", "no_lo_hace": "Al final no lo hace",
           "sin_respuesta": "No contestó", "otro": "Otro"}
VALIDEZ_DIAS = 30
MAX_LINEAS = 200
AVISO = "Presupuesto. No es una factura."
PLANTILLA = 1  # redacción de `componer`, `texto_desistimiento` y `componer_aceptacion`; si cambia, sube y conserva la 1
ESTADOS = {"borrador": "Borrador", "presentado": "Espera respuesta", "caducado": "Caducado", "aceptado": "Aceptado",
           "rechazado": "Perdido", "anulado": "Anulado"}


def _pct(bp: int) -> str:
    return f"{bp / 100:g}".replace(".", ",") + " %"


def _entero(valor, nombre: str, minimo: int, maximo: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int) or not minimo <= valor <= maximo:
        raise DatoNoValido(f"{nombre} no es válido.")
    return valor


def _parrafos(valor, nombre: str, maximo: int) -> str | None:
    """Texto que conserva los saltos de línea (condiciones)."""
    lineas = [" ".join(x.split()) for x in (valor or "").splitlines()]
    texto = "\n".join(lineas).strip("\n")
    if len(texto) > maximo:
        raise DatoNoValido(f"{nombre} tienen como mucho {maximo} caracteres.")
    return texto or None


# --- Cuentas -------------------------------------------------------------------------------------------------------

def importe_linea(cantidad_mil: int, precio_cent: int, descuento_bp: int) -> int:
    bruto = importe(cantidad_mil, precio_cent)
    return bruto - _redondea(bruto * descuento_bp, 10000)


def totales(lineas: list[dict], descuento_bp: int, retencion_bp: int) -> dict:
    """Bases por tipo de IVA, cuotas, total y retención de unas líneas con `importe_cent` e `iva_bp`."""
    por_tipo = []
    for tipo in sorted({ln["iva_bp"] for ln in lineas}, reverse=True):
        bruta = sum(ln["importe_cent"] for ln in lineas if ln["iva_bp"] == tipo)
        base = bruta - _redondea(bruta * descuento_bp, 10000)
        por_tipo.append({"iva_bp": tipo, "bruta_cent": bruta, "base_cent": base,
                         "cuota_cent": _redondea(base * tipo, 10000)})
    suma = sum(t["bruta_cent"] for t in por_tipo)
    base = sum(t["base_cent"] for t in por_tipo)
    cuota = sum(t["cuota_cent"] for t in por_tipo)
    retencion = _redondea(base * retencion_bp, 10000)
    return {"por_tipo": por_tipo, "suma_cent": suma, "descuento_cent": suma - base, "base_cent": base,
            "cuota_cent": cuota, "total_cent": base + cuota, "retencion_cent": retencion,
            "a_cobrar_cent": base + cuota - retencion}


# --- Borrador ------------------------------------------------------------------------------------------------------

def _pres(conn: sqlite3.Connection, pres_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM pres WHERE id = ?", (pres_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe el presupuesto {pres_id}.")
    return f


def _ultima(conn: sqlite3.Connection, pres_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM pres_version WHERE pres_id = ? ORDER BY version DESC LIMIT 1",
                        (pres_id,)).fetchone()


def _editable(conn: sqlite3.Connection, pres_id: int) -> sqlite3.Row:
    p = _pres(conn, pres_id)
    u = _ultima(conn, pres_id)
    if u and u["estado"] == "aceptado":  # también si luego se anuló: lo firmado se conserva como está
        raise DatoNoValido(f"El presupuesto {p['numero']} está aceptado: ya no se cambia. Si hay más trabajo, haz otro"
                           " («Repetir»).")
    return p


def _linea(conn: sqlite3.Connection, linea_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM pres_linea WHERE id = ?", (linea_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la línea {linea_id}.")
    return f


def pres_de_linea(conn: sqlite3.Connection, linea_id: int) -> int:
    return _linea(conn, linea_id)["pres_id"]


def cliente_de(conn: sqlite3.Connection, pres_id: int) -> int:
    return _pres(conn, pres_id)["cliente_id"]


def _toca(conn: sqlite3.Connection, pres_id: int, momento: datetime) -> None:
    conn.execute("UPDATE pres SET cambiado = ? WHERE id = ?", (momento.isoformat(timespec="seconds"), pres_id))


def _campos(datos: dict) -> dict:
    """Los datos de la cabecera, comprobados. Solo los que vienen."""
    c: dict = {}
    if "titulo" in datos:
        c["titulo"] = _texto(datos["titulo"], "el título", 120)
        if not c["titulo"]:
            raise DatoNoValido("Escribe para qué es el presupuesto (por ejemplo, «Pintar el salón»).")
    if "lugar" in datos:
        c["lugar"] = _texto(datos["lugar"], "el lugar", 200)
    if "condiciones" in datos:
        c["condiciones"] = _parrafos(datos["condiciones"], "Las condiciones", 2000)
    if "sin_iva_motivo" in datos:
        c["sin_iva_motivo"] = _texto(datos["sin_iva_motivo"], "el motivo de ir sin IVA", 300, minimo=5)
    for clave, tabla, texto in (("iva_bp", TIPOS_IVA, "El IVA es del 21, del 10 o del 4 %, o sin IVA con su motivo."),
                                ("retencion_bp", RETENCIONES, "La retención de IRPF es del 15, del 7 o del 1 %, o"
                                 " ninguna."),
                                ("contrato", CONTRATOS, "Elige quién contrata y dónde firma.")):
        if clave in datos:
            if datos[clave] not in tabla or isinstance(datos[clave], bool):
                raise DatoNoValido(texto)
            c[clave] = datos[clave]
    if "descuento_bp" in datos:
        c["descuento_bp"] = _entero(datos["descuento_bp"], "El descuento (de 0 a 100 %)", 0, 10000)
    if "cada" in datos:  # E2: lo que se cobra cada cierto tiempo
        if datos["cada"] is not None and datos["cada"] not in CADA:
            raise DatoNoValido("Se cobra una vez, o cada mes, tres meses, seis meses o año.")
        c["cada"] = datos["cada"]
    if "validez_dias" in datos:
        c["validez_dias"] = _entero(datos["validez_dias"], "La validez (de 1 a 365 días)", 1, 365)
    return c


def crear(conn: sqlite3.Connection, cliente_id: int, datos: dict, persona_id: int,
          momento: datetime | None = None) -> int:
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    c = _campos({"titulo": None, **datos})
    # Las condiciones suelen ser las mismas: si no vienen, las del último presupuesto.
    if "condiciones" not in datos:
        ant = conn.execute("SELECT condiciones FROM pres ORDER BY id DESC LIMIT 1").fetchone()
        c["condiciones"] = ant["condiciones"] if ant else None
    ahora = (momento or datetime.now()).isoformat(timespec="seconds")
    c |= {"cliente_id": cliente_id, "persona_id": persona_id, "creado": ahora, "cambiado": ahora}
    return conn.execute(f"INSERT INTO pres ({', '.join(c)}) VALUES ({', '.join('?' * len(c))})",  # noqa: S608
                        (*c.values(),)).lastrowid


def cambiar(conn: sqlite3.Connection, pres_id: int, datos: dict, momento: datetime | None = None,
            vistos: dict | None = None) -> None:
    p = _editable(conn, pres_id)
    visto.campos(vistos, p, datos, "este dato del presupuesto")
    c = _campos(datos)
    if c:
        conn.execute(f"UPDATE pres SET {', '.join(f'{k} = ?' for k in c)} WHERE id = ?",  # noqa: S608
                     (*c.values(), pres_id))
        _toca(conn, pres_id, momento or datetime.now())


def descartar(conn: sqlite3.Connection, pres_id: int) -> None:
    """Borra un borrador que nunca se ha presentado."""
    p = _pres(conn, pres_id)
    if p["numero"]:
        raise DatoNoValido(f"El presupuesto {p['numero']} ya se presentó: no se borra. Márcalo como perdido.")
    with transaccion(conn):
        conn.execute("UPDATE pres SET copia_de = NULL WHERE copia_de = ?", (pres_id,))
        conn.execute("DELETE FROM pres_linea WHERE pres_id = ?", (pres_id,))
        conn.execute("DELETE FROM pres WHERE id = ?", (pres_id,))


def _datos_linea(conn: sqlite3.Connection, datos: dict) -> dict:
    c: dict = {}
    if "descripcion" in datos:
        c["descripcion"] = _texto(datos["descripcion"], "la descripción", 500)
        if not c["descripcion"]:
            raise DatoNoValido("Escribe qué se hace en esta línea.")
    if "unidad" in datos:
        c["unidad"] = banco_precios.limpiar_unidad(datos["unidad"])
    if "cantidad_mil" in datos:
        v = datos["cantidad_mil"]
        c["cantidad_mil"] = None if v is None else _entero(v, "La cantidad", 1, 1_000_000_000)
    if "precio_cent" in datos:
        v = datos["precio_cent"]
        c["precio_cent"] = None if v is None else _entero(v, "El precio (sin IVA)", 0, 100_000_000)
    if "descuento_bp" in datos:
        c["descuento_bp"] = _entero(datos["descuento_bp"], "El descuento de la línea (de 0 a 100 %)", 0, 10000)
    if "iva_bp" in datos:
        if datos["iva_bp"] is not None and datos["iva_bp"] not in TIPOS_IVA:
            raise DatoNoValido("El IVA es del 21, del 10 o del 4 %, o sin IVA con su motivo.")
        c["iva_bp"] = datos["iva_bp"]
    if "opcional" in datos:
        c["opcional"] = int(bool(datos["opcional"]))
    return c


def anadir_linea(conn: sqlite3.Connection, pres_id: int, datos: dict, momento: datetime | None = None,
                 origen: str | None = None, por_revisar: str | None = None) -> int:
    """Una línea de la tarifa (`partida_id`: se copia como está hoy, y manda su precio) o escrita a mano."""
    _editable(conn, pres_id)
    if conn.execute("SELECT COUNT(*) FROM pres_linea WHERE pres_id = ?", (pres_id,)).fetchone()[0] >= MAX_LINEAS:
        raise DatoNoValido(f"Un presupuesto tiene como mucho {MAX_LINEAS} líneas.")
    partida_id = datos.get("partida_id")
    if partida_id is not None:
        p = conn.execute("SELECT * FROM partida WHERE id = ? AND activa = 1", (partida_id,)).fetchone()
        if not p:
            raise NoEncontrado("Ese servicio no está en tus tarifas o está de baja.")
        datos = {**datos, "descripcion": p["descripcion"], "unidad": p["unidad"], "precio_cent": p["precio_cent"]}
    c = _datos_linea(conn, {"descripcion": None, "unidad": "ud", **datos})
    orden = (conn.execute("SELECT MAX(orden) FROM pres_linea WHERE pres_id = ?", (pres_id,)).fetchone()[0] or 0) + 1
    c |= {"pres_id": pres_id, "partida_id": partida_id, "orden": orden, "por_revisar": por_revisar,
          "origen": origen or ("tarifa" if partida_id is not None else "mano")}
    lid = conn.execute(f"INSERT INTO pres_linea ({', '.join(c)}) VALUES ({', '.join('?' * len(c))})",  # noqa: S608
                       (*c.values(),)).lastrowid
    _toca(conn, pres_id, momento or datetime.now())
    return lid


def huella_linea(ln: sqlite3.Row | dict) -> str:
    """Lo que enseña el formulario de una línea, con el IVA suyo (o ninguno), no el que hereda."""
    return visto.huella([ln[k] for k in ("descripcion", "unidad", "cantidad_mil", "precio_cent", "descuento_bp",
                                         "iva_bp", "opcional")])


def huella_borrador(p: sqlite3.Row, lineas: list[dict]) -> str:
    """Todo lo que se presenta: quien pulsa «Presentar» manda al cliente lo que tiene delante, no otra cosa."""
    return visto.huella([p[k] for k in ("titulo", "lugar", "iva_bp", "descuento_bp", "retencion_bp", "validez_dias",
                                        "condiciones", "contrato", "sin_iva_motivo", "cada")],
                        [(ln["id"], ln["huella"]) for ln in lineas])


def cambiar_linea(conn: sqlite3.Connection, linea_id: int, datos: dict, mover: str | None = None,
                  momento: datetime | None = None, huella_vista: str | None = None) -> None:
    ln = _linea(conn, linea_id)
    _editable(conn, ln["pres_id"])
    visto.comprobar(huella_vista, huella_linea(ln), "esta línea")
    c = _datos_linea(conn, datos)
    if c:
        # Una persona la ha tocado: ya no está por revisar (si faltan la cantidad o el precio, se dice aparte).
        c["por_revisar"] = None
        conn.execute(f"UPDATE pres_linea SET {', '.join(f'{k} = ?' for k in c)} WHERE id = ?",  # noqa: S608
                     (*c.values(), linea_id))
    if mover is not None:
        if mover not in ("arriba", "abajo"):
            raise DatoNoValido("La línea se mueve arriba o abajo.")
        ids = [f[0] for f in conn.execute("SELECT id FROM pres_linea WHERE pres_id = ? ORDER BY orden, id",
                                          (ln["pres_id"],))]
        i = ids.index(linea_id)
        j = i - 1 if mover == "arriba" else i + 1
        if 0 <= j < len(ids):
            ids[i], ids[j] = ids[j], ids[i]
            conn.executemany("UPDATE pres_linea SET orden = ? WHERE id = ?", [(n, x) for n, x in enumerate(ids, 1)])
    _toca(conn, ln["pres_id"], momento or datetime.now())


def quitar_linea(conn: sqlite3.Connection, linea_id: int, momento: datetime | None = None,
                 huella_vista: str | None = None) -> None:
    ln = _linea(conn, linea_id)
    _editable(conn, ln["pres_id"])
    visto.comprobar(huella_vista, huella_linea(ln), "esta línea")
    conn.execute("DELETE FROM pres_linea WHERE id = ?", (linea_id,))
    _toca(conn, ln["pres_id"], momento or datetime.now())


def lineas_borrador(conn: sqlite3.Connection, p: sqlite3.Row) -> list[dict]:
    salida = []
    for n, f in enumerate(conn.execute(
            "SELECT l.*, t.codigo AS codigo, t.precio_cent AS tarifa_cent FROM pres_linea l LEFT JOIN partida t"
            " ON t.id = l.partida_id WHERE l.pres_id = ? ORDER BY l.orden, l.id", (p["id"],)), start=1):
        ln = dict(f)
        ln["numero"] = n
        ln["huella"] = huella_linea(f)
        ln["iva_propio"] = ln["iva_bp"] is not None
        ln["iva_bp"] = p["iva_bp"] if ln["iva_bp"] is None else ln["iva_bp"]
        ln["opcional"] = bool(ln["opcional"])
        falta = [t for t, k in (("la cantidad", "cantidad_mil"), ("el precio", "precio_cent")) if ln[k] is None]
        ln["falta"] = f"Falta {' y '.join(falta)}." if falta else None
        ln["importe_cent"] = 0 if falta else importe_linea(ln["cantidad_mil"], ln["precio_cent"], ln["descuento_bp"])
        salida.append(ln)
    return salida


# --- Presentar -----------------------------------------------------------------------------------------------------

def _emisor(conn: sqlite3.Connection) -> dict:
    c = dict(conn.execute("SELECT nombre, nif, direccion, telefono FROM centro").fetchone())
    correo = conn.execute("SELECT remitente FROM correo_config").fetchone()
    faltan = [t for k, t in (("nif", "tu NIF"), ("direccion", "tu dirección"), ("telefono", "tu teléfono"))
              if not (c[k] or "").strip()]
    if faltan:
        raise DatoNoValido(f"Falta {', '.join(faltan)}: van en el presupuesto (RDLeg 1/2007, art. 60.2.b). Ponlos en"
                           " Presupuestos › Mis datos.")
    return {**{k: c[k].strip() for k in c}, "correo": correo["remitente"] if correo else None}


def _destinatario(conn: sqlite3.Connection, cliente_id: int) -> dict:
    """A quién va, como sale en el documento: sus datos de factura o, si no tiene, su nombre."""
    c = conn.execute("SELECT nombre, apellidos, fiscal_nombre, fiscal_nif, fiscal_direccion FROM cliente WHERE id = ?",
                     (cliente_id,)).fetchone()
    return {"nombre": c["fiscal_nombre"] or " ".join(x for x in (c["nombre"], c["apellidos"]) if x),
            "nif": c["fiscal_nif"] or None, "direccion": c["fiscal_direccion"] or None}


def _numero(conn: sqlite3.Connection, anio: int) -> str:
    ultimo = conn.execute("SELECT MAX(CAST(substr(numero, 8) AS INTEGER)) FROM pres WHERE numero GLOB ?",
                          (f"P-{anio}-*",)).fetchone()[0] or 0
    return f"P-{anio}-{ultimo + 1:04d}"


def lo_que_falta(conn: sqlite3.Connection, p: sqlite3.Row, lineas: list[dict]) -> list[str]:
    """Todo lo que impide presentarlo, para decirlo de una vez."""
    faltan = []
    if not lineas:
        faltan.append("Añade al menos una línea.")
    elif all(ln["opcional"] for ln in lineas):
        faltan.append("Todas las líneas son opcionales: tiene que haber al menos una que no lo sea.")
    faltan += [f"Línea {ln['numero']}, {ln['descripcion'][:60]}: {ln['falta'][0].lower()}{ln['falta'][1:]}"
               for ln in lineas if ln["falta"]]
    faltan += [f"Línea {ln['numero']}, {ln['descripcion'][:60]}: revísala y guárdala ({ln['por_revisar']})"
               for ln in lineas if ln["por_revisar"] and not ln["falta"]]
    if any(ln["iva_bp"] == 0 for ln in lineas) and not p["sin_iva_motivo"]:
        faltan.append("Hay líneas sin IVA: escribe por qué (sale en el presupuesto).")
    if p["cada"] and not p["condiciones"]:
        faltan.append(f"Se cobra {CADA[p['cada']]}: escribe en las condiciones cuánto dura y cómo se deja.")
    if p["contrato"] is None:
        faltan.append("Di quién contrata y dónde firma: decide qué hay que contarle del derecho a desistir.")
    try:
        _emisor(conn)
    except DatoNoValido as e:
        faltan.append(str(e))
    return faltan


def texto_desistimiento(d: dict) -> list[str]:
    """RDLeg 1/2007, art. 97.1.j y m, y anexo I (modelo A con las instrucciones 1.a, 2 y 6, y modelo B)."""
    e = d["emisor"]
    contacto = ", ".join(x for x in (e["nombre"], e["direccion"], e["telefono"], e["correo"]) if x)
    if d["contrato"] == "urgente":
        return ["DERECHO DE DESISTIMIENTO",
                "Ha pedido expresamente esta visita para una reparación o un mantenimiento urgente: no tiene derecho de"
                " desistimiento sobre ese trabajo ni sobre las piezas de recambio necesarias (Real Decreto Legislativo"
                " 1/2007, art. 103.h). Sí lo tiene, durante catorce días naturales desde que contrata, sobre cualquier"
                " otro servicio o bien que se añada."]
    dias = DESISTIMIENTO.get(d["contrato"])
    if not dias:
        return []
    letras = {14: "catorce", 30: "treinta"}[dias]
    return [
        "DERECHO DE DESISTIMIENTO",
        f"Tiene usted derecho a desistir del presente contrato en un plazo de {letras} días naturales sin necesidad de"
        " justificación.",
        f"El plazo de desistimiento expirará a los {letras} días naturales del día de la celebración del contrato.",
        f"Para ejercer el derecho de desistimiento, deberá usted notificarnos ({contacto}) su decisión de desistir del"
        " contrato a través de una declaración inequívoca (por ejemplo, una carta enviada por correo postal o correo"
        " electrónico). Podrá utilizar el modelo de formulario de desistimiento que figura a continuación, aunque su"
        " uso no es obligatorio.",
        "Para cumplir el plazo de desistimiento, basta con que la comunicación relativa al ejercicio por su parte de"
        " este derecho sea enviada antes de que venza el plazo correspondiente.",
        "Consecuencias del desistimiento:",
        "En caso de desistimiento por su parte, le devolveremos todos los pagos recibidos de usted, incluidos los"
        " gastos de entrega (con la excepción de los gastos adicionales resultantes de la elección por su parte de una"
        " modalidad de entrega diferente a la modalidad menos costosa de entrega ordinaria que ofrezcamos) sin ninguna"
        " demora indebida y, en todo caso, a más tardar 14 días naturales a partir de la fecha en la que se nos informe"
        " de su decisión de desistir del presente contrato. Procederemos a efectuar dicho reembolso utilizando el mismo"
        " medio de pago empleado por usted para la transacción inicial, a no ser que haya usted dispuesto expresamente"
        " lo contrario; en todo caso, no incurrirá en ningún gasto como consecuencia del reembolso.",
        "Si usted ha solicitado que la prestación de servicios dé comienzo durante el período de desistimiento, nos"
        " abonará un importe proporcional a la parte ya prestada del servicio en el momento en que nos haya comunicado"
        " su desistimiento, en relación con el objeto total del contrato.",
        "",
        "MODELO DE FORMULARIO DE DESISTIMIENTO",
        "(sólo debe cumplimentar y enviar el presente formulario si desea desistir del contrato)",
        f"– A la atención de {contacto}:",
        "– Por la presente le comunico/comunicamos (*) que desisto de mi/desistimos de nuestro (*) contrato de"
        f" prestación del siguiente servicio: {d['titulo']} (presupuesto {d['numero']})",
        "– Pedido el (*): ____________________",
        "– Nombre del consumidor y usuario o de los consumidores y usuarios: ____________________",
        "– Domicilio del consumidor y usuario o de los consumidores y usuarios: ____________________",
        "– Firma del consumidor y usuario o de los consumidores y usuarios (solo si el presente formulario se presenta"
        " en papel): ____________________",
        "– Fecha: ____________________",
        "(*) Táchese lo que no proceda.",
    ]


def texto_cada(d: dict) -> str:
    return f"Es un servicio que se repite: ese total se factura {CADA[d['cada']]} mientras dure."


def componer(d: dict, lineas: list[dict]) -> str:
    """El texto exacto del presupuesto. `d` es lo guardado en `datos`; cambiar una coma cambia la huella."""
    e, c, t = d["emisor"], d["cliente"], d["totales"]
    texto = [f"{e['nombre']} · NIF {e['nif']} · {e['direccion']} · {e['telefono']}"
             + (f" · {e['correo']}" if e["correo"] else ""),
             f"PRESUPUESTO {d['numero']}" + (f" · versión {d['version']}" if d["version"] > 1 else ""),
             AVISO, "",
             f"Cliente: {c['nombre']}" + (f" · NIF {c['nif']}" if c["nif"] else "")
             + (f" · {c['direccion']}" if c["direccion"] else ""),
             f"Trabajo: {d['titulo']}" + (f" · {d['lugar']}" if d["lugar"] else ""), "",
             "Precios por unidad sin IVA:"]

    def linea(ln: dict) -> str:
        dto = f" − {_pct(ln['descuento_bp'])}" if ln["descuento_bp"] else ""
        return (f"{ln['numero']}. {ln['descripcion']}: {num(ln['cantidad_mil'])} {ln['unidad']} ×"
                f" {_eur(ln['precio_cent'])}{dto} = {_eur(ln['importe_cent'])} ({TIPOS_IVA[ln['iva_bp']]}"
                + (" de IVA)" if ln["iva_bp"] else ")"))

    texto += [linea(ln) for ln in lineas if not ln["opcional"]]
    opcionales = [ln for ln in lineas if ln["opcional"]]
    if opcionales:
        texto += ["", "Opcional (no está en el total; se elige al aceptar):", *[linea(ln) for ln in opcionales]]
    texto.append("")
    if t["descuento_cent"]:
        texto += [f"Suma: {_eur(t['suma_cent'])}",
                  f"Descuento del {_pct(d['descuento_bp'])}: −{_eur(t['descuento_cent'])}"]
    for x in t["por_tipo"]:
        texto.append(f"Base al {TIPOS_IVA[x['iva_bp']]}: {_eur(x['base_cent'])} · IVA {_eur(x['cuota_cent'])}"
                     if x["iva_bp"] else f"Base sin IVA: {_eur(x['base_cent'])}")
    texto.append(f"TOTAL con impuestos: {_eur(t['total_cent'])}")
    if d.get("cada"):
        texto.append(texto_cada(d))
    if d["sin_iva_motivo"]:
        texto.append(f"Sin IVA: {d['sin_iva_motivo']}")
    if d["retencion_bp"]:
        texto.append(f"Retención de IRPF prevista del {_pct(d['retencion_bp'])}: −{_eur(t['retencion_cent'])}. A pagar:"
                     f" {_eur(t['a_cobrar_cent'])}")
    texto += ["", f"Válido hasta el {_dia(d['valido_hasta'])} incluido. Si no hay respuesta, no se entiende aceptado."]
    if d["condiciones"]:
        texto += ["", "Condiciones:", *d["condiciones"].split("\n")]
    desistimiento = texto_desistimiento(d)
    if desistimiento:
        texto += ["", *desistimiento]
    texto += ["", f"Presentado el {_dia(d['presentado_en'])}."]
    return "\n".join(texto)


def presentar(conn: sqlite3.Connection, pres_id: int, persona_id: int, momento: datetime | None = None,
              huella_vista: str | None = None) -> int:
    """Presenta el borrador como versión nueva. Si había una esperando respuesta, queda sustituida. Todo o nada."""
    momento = momento or datetime.now()
    with transaccion(conn):
        p = _editable(conn, pres_id)
        lineas = lineas_borrador(conn, p)
        visto.comprobar(huella_vista, huella_borrador(p, lineas), "este presupuesto", "presentarlo")
        faltan = lo_que_falta(conn, p, lineas)
        if faltan:
            raise DatoNoValido(" ".join(faltan[:6]))
        cuando = momento.isoformat(timespec="seconds")
        anterior = _ultima(conn, pres_id)
        numero = p["numero"] or _numero(conn, momento.year)
        version = (anterior["version"] if anterior else 0) + 1
        t = totales([ln for ln in lineas if not ln["opcional"]], p["descuento_bp"], p["retencion_bp"])
        d = {"numero": numero, "version": version, "emisor": _emisor(conn),
             "cliente": _destinatario(conn, p["cliente_id"]),
             **{k: p[k] for k in ("titulo", "lugar", "descuento_bp", "retencion_bp", "validez_dias", "condiciones",
                                  "contrato")},
             "sin_iva_motivo": p["sin_iva_motivo"] if any(ln["iva_bp"] == 0 for ln in lineas) else None,
             "totales": t, "presentado_en": cuando, "plantilla": PLANTILLA,
             **({"cada": p["cada"]} if p["cada"] else {}),  # solo si lo lleva: los de siempre se guardan igual
             "valido_hasta": (momento.date() + timedelta(days=p["validez_dias"])).isoformat()}
        documento = componer(d, lineas)
        # Un doble toque no hace otra versión: sería igual que la que el cliente ya tiene.
        if anterior and anterior["estado"] == "presentado" and anterior["documento"] == componer(
                {**d, "version": anterior["version"]}, lineas):
            raise DatoNoValido(f"El presupuesto {numero} ya está presentado hoy así: no hay nada que cambiar.")
        if anterior and anterior["estado"] == "presentado":
            conn.execute("UPDATE pres_version SET estado = 'sustituido', decidido_en = ?, decidido_por = ?"
                         " WHERE id = ?", (cuando, persona_id, anterior["id"]))
        conn.execute("UPDATE pres SET numero = ?, cambiado = ? WHERE id = ?", (numero, cuando, pres_id))
        vid = conn.execute(
            "INSERT INTO pres_version (pres_id, version, numero, datos, base_cent, cuota_cent, retencion_cent,"
            " total_cent, presentado_en, valido_hasta, documento, documento_sha256, persona_id)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (pres_id, version, numero, json.dumps(d, ensure_ascii=False, sort_keys=True), t["base_cent"],
             t["cuota_cent"], t["retencion_cent"], t["total_cent"], cuando, d["valido_hasta"], documento,
             huella(documento.encode("utf-8")), persona_id)).lastrowid
        conn.executemany(
            "INSERT INTO pres_version_linea (version_id, numero, partida_id, descripcion, unidad, cantidad_mil,"
            " precio_cent, descuento_bp, iva_bp, opcional, importe_cent) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(vid, ln["numero"], ln["partida_id"], ln["descripcion"], ln["unidad"], ln["cantidad_mil"],
              ln["precio_cent"], ln["descuento_bp"], ln["iva_bp"], int(ln["opcional"]), ln["importe_cent"])
             for ln in lineas])
        return vid


# --- Lo presentado -------------------------------------------------------------------------------------------------

def version(conn: sqlite3.Connection, version_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM pres_version WHERE id = ?", (version_id,)).fetchone()
    if not f:
        raise NoEncontrado(f"No existe la versión {version_id}.")
    return f


def lineas_version(conn: sqlite3.Connection, version_id: int) -> list[dict]:
    return [{**dict(f), "opcional": bool(f["opcional"])} for f in conn.execute(
        "SELECT * FROM pres_version_linea WHERE version_id = ? ORDER BY numero", (version_id,))]


def anulacion(conn: sqlite3.Connection, version_id: int | None) -> dict | None:
    """Si un presupuesto aceptado se anuló después: por qué, qué día y quién lo apuntó."""
    f = conn.execute("SELECT * FROM pres_anulacion WHERE version_id = ?", (version_id,)).fetchone()
    return dict(f) if f else None


def estado_visible(v: sqlite3.Row | dict | None, hoy: date, anulado: bool = False) -> str:
    if v is None:
        return "borrador"
    if anulado:
        return "anulado"
    return "caducado" if v["estado"] == "presentado" and hoy.isoformat() > v["valido_hasta"] else v["estado"]


def exige_abierta(v: sqlite3.Row) -> None:
    if v["estado"] != "presentado":
        texto = "sustituido por otra versión" if v["estado"] == "sustituido" else ESTADOS[v["estado"]].lower()
        raise DatoNoValido(f"El presupuesto {v['numero']} está {texto}.")


def rechazar(conn: sqlite3.Connection, version_id: int, persona_id: int, motivo: str, nota: str | None = None,
             momento: datetime | None = None) -> None:
    """El cliente no lo quiere (o no contesta y se da por perdido). Se puede cambiar y presentar otra versión."""
    if motivo not in MOTIVOS:
        raise DatoNoValido("Elige por qué se ha perdido.")
    with transaccion(conn):
        exige_abierta(version(conn, version_id))
        conn.execute("UPDATE pres_version SET estado = 'rechazado', motivo = ?, nota_decision = ?, decidido_en = ?,"
                     " decidido_por = ? WHERE id = ?",
                     (motivo, _texto(nota, "la nota", 300), (momento or datetime.now()).isoformat(timespec="seconds"),
                      persona_id, version_id))


def repetir(conn: sqlite3.Connection, pres_id: int, persona_id: int, cliente_id: int | None = None,
            momento: datetime | None = None) -> dict:
    """Otro borrador con las mismas líneas, a los precios de hoy de la tarifa. Dice qué precios han cambiado."""
    p = _pres(conn, pres_id)
    with transaccion(conn):
        datos = {k: p[k] for k in ("titulo", "lugar", "iva_bp", "sin_iva_motivo", "descuento_bp", "retencion_bp",
                                   "validez_dias", "condiciones", "cada")}
        otro = cliente_id is not None and cliente_id != p["cliente_id"]
        if otro:
            datos["lugar"] = None
        nuevo = crear(conn, cliente_id if otro else p["cliente_id"], datos, persona_id, momento)
        conn.execute("UPDATE pres SET copia_de = ? WHERE id = ?", (pres_id, nuevo))
        cambios = []
        for f in conn.execute("SELECT l.*, t.activa, t.precio_cent AS hoy_cent FROM pres_linea l LEFT JOIN partida t"
                              " ON t.id = l.partida_id WHERE l.pres_id = ? ORDER BY l.orden, l.id",
                              (pres_id,)).fetchall():
            precio = f["precio_cent"]
            if f["partida_id"] is not None and f["activa"] and precio != f["hoy_cent"]:
                cambios.append({"descripcion": f["descripcion"], "antes_cent": precio, "ahora_cent": f["hoy_cent"]})
                precio = f["hoy_cent"]
            conn.execute(
                "INSERT INTO pres_linea (pres_id, partida_id, descripcion, unidad, cantidad_mil, precio_cent,"
                " descuento_bp, iva_bp, opcional, origen, por_revisar, orden)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (nuevo, f["partida_id"], f["descripcion"], f["unidad"], f["cantidad_mil"], precio, f["descuento_bp"],
                 f["iva_bp"], f["opcional"], f["origen"], f["por_revisar"], f["orden"]))
    return {"id": nuevo, "precios_cambiados": cambios}


def comparar(conn: sqlite3.Connection, antes_id: int, despues_id: int) -> dict:
    """Qué cambia de una versión a otra del mismo presupuesto. Las líneas se emparejan por descripción y unidad."""
    a, b = version(conn, antes_id), version(conn, despues_id)
    if a["pres_id"] != b["pres_id"]:
        raise DatoNoValido("Solo se comparan versiones del mismo presupuesto.")
    la, lb = lineas_version(conn, antes_id), lineas_version(conn, despues_id)
    quitadas, cambiadas, puestas = [], [], []
    for ln in lb:
        par = next((x for x in la if (x["descripcion"], x["unidad"]) == (ln["descripcion"], ln["unidad"])), None)
        if par is None:
            puestas.append(ln)
            continue
        la.remove(par)
        campos = [k for k in ("cantidad_mil", "precio_cent", "descuento_bp", "iva_bp", "opcional", "importe_cent")
                  if par[k] != ln[k]]
        if campos:
            cambiadas.append({"antes": par, "ahora": ln, "campos": campos})
    quitadas = la
    return {"antes": a["version"], "ahora": b["version"], "quitadas": quitadas, "puestas": puestas,
            "cambiadas": cambiadas, "total_antes_cent": a["total_cent"], "total_ahora_cent": b["total_cent"]}


# --- Vistas --------------------------------------------------------------------------------------------------------

def _cliente(conn: sqlite3.Connection, cliente_id: int) -> dict:
    return dict(conn.execute("SELECT id, TRIM(nombre || ' ' || IFNULL(apellidos, '')) AS nombre, telefono, email"
                             " FROM cliente WHERE id = ?", (cliente_id,)).fetchone())


_VERSION = ("id", "version", "numero", "estado", "base_cent", "cuota_cent", "retencion_cent", "total_cent",
            "presentado_en", "valido_hasta", "decidido_en", "motivo", "nota_decision", "aceptado_medio",
            "firmante_nombre", "aceptado_total_cent")


def _cambios_sin_presentar(conn: sqlite3.Connection, p: sqlite3.Row, lineas: list[dict], u: sqlite3.Row) -> bool:
    """El borrador ya no dice lo mismo que la última versión presentada."""
    d = json.loads(u["datos"])
    campos = ("numero", "partida_id", "descripcion", "unidad", "cantidad_mil", "precio_cent", "descuento_bp", "iva_bp",
              "opcional")
    if any(p[k] != d[k] for k in ("titulo", "lugar", "descuento_bp", "retencion_bp", "validez_dias", "condiciones",
                                  "contrato")) or p["cada"] != d.get("cada"):
        return True
    if _destinatario(conn, p["cliente_id"]) != d["cliente"]:  # por ejemplo, ha pedido que salga su NIF
        return True
    if any(ln["iva_bp"] == 0 for ln in lineas) and p["sin_iva_motivo"] != d["sin_iva_motivo"]:
        return True
    return [[ln[k] for k in campos] for ln in lineas] != [[x[k] for k in campos] for x in lineas_version(conn, u["id"])]


def ver(conn: sqlite3.Connection, pres_id: int, hoy: date | None = None) -> dict:
    hoy = hoy or date.today()
    p = _pres(conn, pres_id)
    lineas = lineas_borrador(conn, p)
    versiones = []
    for f in conn.execute("SELECT * FROM pres_version WHERE pres_id = ? ORDER BY version DESC", (pres_id,)):
        v = {k: f[k] for k in _VERSION}
        v["anulacion"] = anulacion(conn, f["id"])
        v["estado_visible"] = estado_visible(f, hoy, v["anulacion"] is not None)
        v["estado_texto"] = "Sustituido" if f["estado"] == "sustituido" else ESTADOS[v["estado_visible"]]
        v["motivo_texto"] = MOTIVOS.get(f["motivo"])
        versiones.append(v)
    u = _ultima(conn, pres_id)
    estado = estado_visible(u, hoy, bool(versiones and versiones[0]["anulacion"]))
    cerrado = estado in ("aceptado", "anulado")
    return {**dict(p), "cliente": _cliente(conn, p["cliente_id"]), "lineas": lineas, "versiones": versiones,
            "huella": huella_borrador(p, lineas),
            "totales": totales([ln for ln in lineas if not ln["opcional"]], p["descuento_bp"], p["retencion_bp"]),
            "opcionales_cent": sum(ln["importe_cent"] for ln in lineas if ln["opcional"]),
            "estado": estado, "estado_texto": ESTADOS[estado], "editable": not cerrado,
            "sin_presentar": u is not None and not cerrado and _cambios_sin_presentar(conn, p, lineas, u),
            "falta": lo_que_falta(conn, p, lineas),
            "aviso_validez": p["validez_dias"] < 30,
            # Un particular no está entre los obligados a retener (RD 439/2007, art. 76.1): se avisa, no se impide.
            "aviso_retencion": p["retencion_bp"] > 0 and p["contrato"] not in (None, "empresa"),
            "opciones": opciones()}


def opciones() -> dict:
    return {"iva": {str(k): v for k, v in TIPOS_IVA.items()}, "retencion": {str(k): v for k, v in RETENCIONES.items()},
            "contrato": CONTRATOS, "cada": CADA, "motivos": MOTIVOS, "unidades": banco_precios.UNIDADES}


def lista(conn: sqlite3.Connection, hoy: date | None = None, estado: str = "", q: str = "",
          cliente_id: int | None = None, limite: int = -1) -> list[dict]:
    """Presupuestos, el último tocado primero, con su última versión. `q` busca en número, título y cliente. Con
    `limite` da solo los primeros (la pantalla); las cuentas y el seguimiento los piden todos."""
    hoy = hoy or date.today()
    donde, params = ["1 = 1"], []
    if cliente_id is not None:
        donde.append("p.cliente_id = ?")
        params.append(cliente_id)
    q = " ".join((q or "").split())[:60]
    if q:
        donde.append("(IFNULL(p.numero, '') LIKE ? OR p.titulo LIKE ? OR (c.nombre || ' ' || IFNULL(c.apellidos, ''))"
                     " LIKE ?)")
        params += [f"%{q}%"] * 3
    salida = []
    for f in conn.execute(
            "SELECT p.id, p.numero, p.titulo, p.cliente_id, p.cambiado, p.descuento_bp, p.retencion_bp, p.iva_bp,"
            " TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente, c.telefono, c.email, v.id AS version_id,"
            " v.version, v.estado, v.total_cent, v.presentado_en, v.valido_hasta, v.decidido_en, v.motivo,"
            " v.aceptado_total_cent, a.version_id AS anulada FROM pres p JOIN cliente c ON c.id = p.cliente_id"
            " LEFT JOIN pres_version v ON v.id"
            " = (SELECT id FROM pres_version WHERE pres_id = p.id ORDER BY version DESC LIMIT 1)"
            " LEFT JOIN pres_anulacion a ON a.version_id = v.id"
            f" WHERE {' AND '.join(donde)} ORDER BY p.cambiado DESC, p.id DESC", params):  # noqa: S608
        x = dict(f)
        x["estado"] = estado_visible(f if f["version_id"] else None, hoy, x.pop("anulada") is not None)
        if estado and x["estado"] != estado:
            continue
        x["estado_texto"] = ESTADOS[x["estado"]]
        x["motivo_texto"] = MOTIVOS.get(f["motivo"])
        if x["estado"] == "borrador":
            lineas = lineas_borrador(conn, f)
            x["total_cent"] = totales([ln for ln in lineas if not ln["opcional"]], f["descuento_bp"],
                                      f["retencion_bp"])["total_cent"]
        elif x["estado"] in ("aceptado", "anulado"):
            x["total_cent"] = f["aceptado_total_cent"]
        salida.append(x)
        if len(salida) == limite:
            break
    return salida


def recuento(conn: sqlite3.Connection, hoy: date | None = None) -> dict:
    r = dict.fromkeys(ESTADOS, 0)
    for x in lista(conn, hoy):
        r[x["estado"]] += 1
    if not r["anulado"]:  # lo raro solo se enseña si hay alguno
        del r["anulado"]
    return r


def _suma_elegidas(d: dict, lineas: list[dict]) -> dict:
    return totales([ln for ln in lineas if not ln["opcional"] or ln["elegida"]], d["descuento_bp"], d["retencion_bp"])


def verificar(conn: sqlite3.Connection, version_id: int) -> bool:
    """Rehace las cuentas y el texto con lo guardado y lo compara con el documento y su huella."""
    v = version(conn, version_id)
    d, lineas = json.loads(v["datos"]), lineas_version(conn, version_id)
    if any(ln["importe_cent"] != importe_linea(ln["cantidad_mil"], ln["precio_cent"], ln["descuento_bp"])
           for ln in lineas):
        return False
    t = totales([ln for ln in lineas if not ln["opcional"]], d["descuento_bp"], d["retencion_bp"])
    return (t == d["totales"] and (t["base_cent"], t["cuota_cent"], t["total_cent"], t["retencion_cent"])
            == (v["base_cent"], v["cuota_cent"], v["total_cent"], v["retencion_cent"])
            and componer(d, lineas) == v["documento"]
            and huella(v["documento"].encode("utf-8")) == v["documento_sha256"])


def documento(conn: sqlite3.Connection, version_id: int, hoy: date | None = None) -> dict:
    """Una versión presentada para verla e imprimirla."""
    v = version(conn, version_id)
    d = {k: v[k] for k in (*_VERSION, "pres_id", "documento", "documento_sha256")}
    d["anulacion"] = anulacion(conn, version_id)
    d["estado_visible"] = estado_visible(v, hoy or date.today(), d["anulacion"] is not None)
    d["datos"] = json.loads(v["datos"])
    d["lineas"] = lineas_version(conn, version_id)
    d["desistimiento"] = texto_desistimiento(d["datos"])
    d["integro"] = verificar(conn, version_id)
    return d


# --- Mis datos -----------------------------------------------------------------------------------------------------

def guardar_datos(conn: sqlite3.Connection, nombre: str, nif: str, direccion: str, telefono: str) -> None:
    """Lo que sale en la cabecera de los presupuestos nuevos. Los ya presentados no cambian."""
    campos = {"nombre": _texto(nombre, "el nombre", 120, 2), "nif": _texto(nif, "el NIF", 20, 5),
              "direccion": _texto(direccion, "la dirección", 300, 5),
              "telefono": _texto(telefono, "el teléfono", 30, 6)}
    for k, t in (("nombre", "tu nombre"), ("nif", "tu NIF"), ("direccion", "tu dirección"),
                 ("telefono", "tu teléfono")):
        if not campos[k]:
            raise DatoNoValido(f"Escribe {t}: va en el presupuesto.")
    conn.execute("UPDATE centro SET nombre = ?, nif = ?, direccion = ?, telefono = ?", (*campos.values(),))
