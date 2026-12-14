"""Taller (T12, TA3): siniestros. Datos de la aseguradora y del perito, la valoración apuntada a mano, y el reparto
entre la aseguradora y el cliente (la franquicia y lo que no cubra la valoración).

**Lo que dice la norma.** El RD 1457/1986 (arts. 9, 14, 15 y 16, leídos del BOE; copia literal en
`servicios/oficios/taller/normativa.md`) no habla de aseguradoras ni de peritos. Lo que sí se aplica:
- **Art. 14.5**: se trabaja con la conformidad del cliente («la firma del presupuesto») o su renuncia. La valoración
  del perito no sustituye esa conformidad: el siniestro va encima de una orden normal, con su presupuesto aceptado.
- **Art. 16.7**: el taller tiene que «devolver al cliente de forma inmediata las cantidades percibidas en exceso [...]
  sobre los presupuestos aceptados». Por eso, entre la aseguradora y el cliente nunca se factura más de lo aceptado
  (la base lo vuelve a comprobar en `siniestro_factura`).
- **Art. 15.1**: la factura al cliente va desglosada. En la forma «dos facturas», la del cliente lleva el desglose
  entero de la reparación en su documento y dice qué parte paga la aseguradora.

**El reparto** (código fijo, sin IA). Con R lo aceptado de la reparación (lo que facturaría `factura_taller.lineas`,
sin otros cargos), V la última valoración del perito y F la franquicia:
- lo que cubre la valoración: min(V, R) (16.7: nunca más de lo aceptado);
- la aseguradora: lo cubierto menos la franquicia, y nunca menos de 0;
- el cliente: la franquicia (hasta lo cubierto) más lo que no cubre la valoración (R − min(V, R)), porque es lo que
  aceptó al firmar el presupuesto. Los otros cargos (la estancia, por ejemplo) son del cliente.
Si el taller pacta otra cosa con la aseguradora, que el perito amplíe la valoración: se apunta otra y manda la última.

**Cómo se factura** lo dice el asesor fiscal del taller (pregunta 15.c de `docs/21-trabajo-nocturno.md`). Mientras no
conteste, el ajuste está «sin decidir» y una orden con siniestro **no se factura** desde el programa (el reparto sí se
ve). Hay dos formas preparadas, que enciende dirección apuntando quién lo ha dicho:
- «dos facturas»: una completa a la aseguradora con su parte y otra al cliente con la franquicia, lo no cubierto y
  los otros cargos;
- «una al cliente»: la factura entera al cliente, con lo que paga la aseguradora apuntado en el documento.
Cómo va el IVA en cada forma (hoy cada factura lo desglosa de su total, como el resto) es del asesor.

Datos de aseguradoras y peritos: los apunta el taller; ni se buscan ni se envían a ningún sitio. Borrador sin revisión
legal ni fiscal.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime

from . import presupuesto_taller as pt
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

NORMA = "RD 1457/1986, arts. 14.5, 15.1 y 16.7"
FORMAS = {
    "sin_decidir": "Sin decidir: las órdenes con siniestro no se facturan desde el programa hasta que lo diga el "
                   "asesor fiscal",
    "dos_facturas": "Dos facturas: a la aseguradora su parte y al cliente la franquicia y lo que no cubra la "
                    "valoración",
    "una_al_cliente": "Una factura al cliente por todo, con lo que paga la aseguradora apuntado",
}
ESTADOS_ABIERTOS = ("recepcion", "esperando_aceptacion", "en_taller", "esperando_piezas", "listo")


def _cuando(momento: datetime | None) -> str:
    return (momento or datetime.now()).replace(microsecond=0).isoformat(timespec="seconds")


def _texto(valor, nombre: str, maximo: int, minimo: int = 1) -> str | None:
    if valor is not None and not isinstance(valor, str):
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es un texto.")
    valor = " ".join((valor or "").split())
    if not valor:
        return None
    if not minimo <= len(valor) <= maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va de {minimo} a {maximo} caracteres.")
    return valor


def _correo(valor) -> str | None:
    valor = _texto(valor, "el correo", 200, minimo=3)
    if valor and "@" not in valor:
        raise DatoNoValido("El correo no parece un correo.")
    return valor


def _dia(valor, nombre: str) -> str | None:
    if valor in (None, ""):
        return None
    try:
        return date.fromisoformat(str(valor)[:10]).isoformat()
    except ValueError:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} no es una fecha (AAAA-MM-DD).") from None


def _importe(valor, nombre: str, minimo: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int) or not minimo <= valor <= 10**8:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va de {pt._eur(minimo)} a 1.000.000 € (IVA incluido).")
    return valor


def _es(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


# --- Aseguradoras -----------------------------------------------------------------------------------------------------

def crear_aseguradora(conn: sqlite3.Connection, nombre: str, persona_id: int, nif: str | None = None,
                      direccion: str | None = None, telefono: str | None = None, email: str | None = None,
                      nota: str | None = None, momento: datetime | None = None) -> int:
    nombre = _texto(nombre, "el nombre de la aseguradora", 120, minimo=2)
    if not nombre:
        raise DatoNoValido("Escribe el nombre de la aseguradora.")
    with transaccion(conn):
        if conn.execute("SELECT 1 FROM aseguradora WHERE lower(nombre) = lower(?)", (nombre,)).fetchone():
            raise DatoNoValido(f"Ya hay una aseguradora «{nombre}».")
        return conn.execute(
            "INSERT INTO aseguradora (nombre, nif, direccion, telefono, email, nota, persona_id, creado)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (nombre, (_texto(nif, "el NIF", 20) or "").upper() or None, _texto(direccion, "la dirección", 200, 3),
             _texto(telefono, "el teléfono", 30), _correo(email), _texto(nota, "la nota", 300), persona_id,
             _cuando(momento))).lastrowid


def cambiar_aseguradora(conn: sqlite3.Connection, aseguradora_id: int, activa: bool) -> None:
    with transaccion(conn):
        _aseguradora(conn, aseguradora_id)
        conn.execute("UPDATE aseguradora SET activa = ? WHERE id = ?", (1 if activa else 0, aseguradora_id))


def _aseguradora(conn: sqlite3.Connection, aseguradora_id: int) -> sqlite3.Row:
    a = conn.execute("SELECT * FROM aseguradora WHERE id = ?", (aseguradora_id,)).fetchone()
    if not a:
        raise NoEncontrado(f"No existe la aseguradora {aseguradora_id}.")
    return a


def aseguradoras(conn: sqlite3.Connection, solo_activas: bool = False) -> list[dict]:
    filas = conn.execute(
        "SELECT a.id, a.nombre, a.nif, a.direccion, a.telefono, a.email, a.nota, a.activa,"
        " (SELECT COUNT(*) FROM orden_siniestro s WHERE s.aseguradora_id = a.id) AS siniestros"
        f" FROM aseguradora a {'WHERE a.activa = 1' if solo_activas else ''} ORDER BY a.activa DESC, a.nombre")
    return [dict(f) for f in filas]


# --- El siniestro de la orden y la valoración del perito --------------------------------------------------------------

def _siniestro(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT s.*, a.nombre AS aseguradora, a.nif AS aseguradora_nif, a.direccion AS"
                        " aseguradora_direccion FROM orden_siniestro s JOIN aseguradora a ON a.id = s.aseguradora_id"
                        " WHERE s.orden_id = ?", (orden_id,)).fetchone()


def _facturada(conn: sqlite3.Connection, orden_id: int) -> bool:
    from . import factura_taller  # factura_taller usa este módulo
    return factura_taller.vigente(conn, orden_id) is not None


def abrir(conn: sqlite3.Connection, orden_id: int, persona_id: int, aseguradora_id: int, numero: str,
          poliza: str | None = None, fecha_siniestro: str | None = None, perito_nombre: str | None = None,
          perito_empresa: str | None = None, perito_telefono: str | None = None, perito_email: str | None = None,
          nota: str | None = None, momento: datetime | None = None) -> None:
    """Apunta que la orden es un siniestro: aseguradora, número, póliza, día y perito. Una vez por orden, con la orden
    abierta y antes de facturarla; no cambia."""
    with transaccion(conn):
        o = pt._orden(conn, orden_id)
        if o["estado"] not in ESTADOS_ABIERTOS:
            raise DatoNoValido("El siniestro se apunta con la orden abierta.")
        if _facturada(conn, orden_id):
            raise DatoNoValido("La orden ya está facturada: el siniestro se apunta antes.")
        if _siniestro(conn, orden_id):
            raise DatoNoValido("Esta orden ya tiene su siniestro apuntado: no cambia.")
        a = _aseguradora(conn, aseguradora_id)
        if not a["activa"]:
            raise DatoNoValido(f"La aseguradora «{a['nombre']}» está de baja.")
        numero = _texto(numero, "el número de siniestro", 40)
        if not numero:
            raise DatoNoValido("Escribe el número de siniestro que da la aseguradora.")
        fecha = _dia(fecha_siniestro, "el día del siniestro")
        if fecha and fecha > _cuando(momento)[:10]:
            raise DatoNoValido("El día del siniestro no puede ser posterior a hoy.")
        conn.execute(
            "INSERT INTO orden_siniestro (orden_id, aseguradora_id, numero, poliza, fecha_siniestro, perito_nombre,"
            " perito_empresa, perito_telefono, perito_email, nota, persona_id, creado)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (orden_id, aseguradora_id, numero, _texto(poliza, "la póliza", 40), fecha,
             _texto(perito_nombre, "el nombre del perito", 120, 2),
             _texto(perito_empresa, "la empresa del perito", 120, 2),
             _texto(perito_telefono, "el teléfono del perito", 30), _correo(perito_email),
             _texto(nota, "la nota", 300), persona_id, _cuando(momento)))


def valorar(conn: sqlite3.Connection, orden_id: int, persona_id: int, importe_cent: int, franquicia_cent: int,
            perito_nombre: str | None = None, fecha: str | None = None, referencia: str | None = None,
            nota: str | None = None, momento: datetime | None = None) -> int:
    """Apunta a mano la valoración del perito (IVA incluido) y la franquicia del cliente. No cambia: si el perito
    amplía o corrige, se apunta otra y manda la última. Antes de facturar."""
    cuando = _cuando(momento)
    with transaccion(conn):
        s = _siniestro(conn, orden_id)
        if not s:
            raise DatoNoValido("Primero apunta el siniestro (aseguradora y número).")
        if pt._orden(conn, orden_id)["estado"] == "anulada":
            raise DatoNoValido("La orden está anulada.")
        if _facturada(conn, orden_id):
            raise DatoNoValido("La orden ya está facturada: la valoración se apunta antes.")
        importe = _importe(importe_cent, "la valoración del perito", 1)
        franquicia = _importe(franquicia_cent, "la franquicia", 0)
        if franquicia > importe:
            raise DatoNoValido("La franquicia no puede ser mayor que la valoración.")
        perito = _texto(perito_nombre, "el nombre del perito", 120, 2) or s["perito_nombre"]
        if not perito:
            raise DatoNoValido("Escribe quién es el perito que da la valoración.")
        dia = _dia(fecha, "el día de la valoración") or cuando[:10]
        if dia > cuando[:10]:
            raise DatoNoValido("El día de la valoración no puede ser posterior a hoy.")
        return conn.execute(
            "INSERT INTO siniestro_valoracion (orden_id, importe_cent, franquicia_cent, perito_nombre, fecha,"
            " referencia, nota, persona_id, creado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (orden_id, importe, franquicia, perito, dia, _texto(referencia, "la referencia", 60),
             _texto(nota, "la nota", 300), persona_id, cuando)).lastrowid


def valoracion(conn: sqlite3.Connection, orden_id: int) -> sqlite3.Row | None:
    """La última valoración del perito: es la que manda."""
    return conn.execute("SELECT * FROM siniestro_valoracion WHERE orden_id = ? ORDER BY id DESC LIMIT 1",
                        (orden_id,)).fetchone()


def repartir(reparacion_cent: int, valoracion_cent: int, franquicia_cent: int) -> dict:
    """El reparto de lo aceptado de la reparación entre la aseguradora y el cliente (ver el docstring del módulo).
    Entre los dos suman siempre lo aceptado: ni un céntimo más (RD 1457/1986, art. 16.7)."""
    cubierto = min(valoracion_cent, reparacion_cent)
    aseguradora = max(0, cubierto - franquicia_cent)
    franquicia = cubierto - aseguradora
    no_cubierto = reparacion_cent - cubierto
    r = {"reparacion_cent": reparacion_cent, "valoracion_cent": valoracion_cent,
         "franquicia_poliza_cent": franquicia_cent, "cubierto_cent": cubierto, "aseguradora_cent": aseguradora,
         "franquicia_cent": franquicia, "no_cubierto_cent": no_cubierto, "cliente_cent": franquicia + no_cubierto,
         "sobra_valoracion_cent": max(0, valoracion_cent - reparacion_cent)}
    assert r["aseguradora_cent"] + r["cliente_cent"] == reparacion_cent  # 16.7
    return r


def _eur(cent: int) -> str:
    return pt._eur(cent)


def textos_reparto(s: sqlite3.Row | dict, v: sqlite3.Row | dict, r: dict) -> list[str]:
    """Lo que se le explica al cliente (y va en el documento de la factura)."""
    salida = [f"Siniestro {s['numero']} de {s['aseguradora']}" + (f", póliza {s['poliza']}" if s["poliza"] else "")
              + f". Valoración del perito {v['perito_nombre']} del {_es(v['fecha'])}: {_eur(v['importe_cent'])}"
              + (f" (ref. {v['referencia']})" if v["referencia"] else "") + "."]
    partes = []
    if r["franquicia_cent"]:
        partes.append(f"franquicia {_eur(r['franquicia_cent'])}")
    if r["no_cubierto_cent"]:
        partes.append(f"lo que no cubre la valoración {_eur(r['no_cubierto_cent'])}")
    salida.append(f"Reparación aceptada: {_eur(r['reparacion_cent'])}. Paga la aseguradora: "
                  f"{_eur(r['aseguradora_cent'])}. A cargo del cliente: {_eur(r['cliente_cent'])}"
                  + (f" ({' y '.join(partes)})" if partes else "") + ".")
    if r["sobra_valoracion_cent"]:
        salida.append(f"La valoración pasa de lo aceptado en {_eur(r['sobra_valoracion_cent'])}: no se factura, porque "
                      "nunca se cobra más de lo aceptado (RD 1457/1986, art. 16.7).")
    return salida


# --- Cómo se factura (lo dice el asesor fiscal) ---------------------------------------------------------------------

def forma(conn: sqlite3.Connection) -> str:
    return conn.execute("SELECT forma FROM siniestro_ajuste WHERE id = 1").fetchone()["forma"]


def ajuste(conn: sqlite3.Connection) -> dict:
    a = dict(conn.execute("SELECT * FROM siniestro_ajuste WHERE id = 1").fetchone())
    historia = [dict(x) for x in conn.execute(
        "SELECT h.desde, h.hasta, h.quien_lo_dijo, h.momento, p.nombre AS quien FROM siniestro_ajuste_historia h"
        " JOIN persona p ON p.id = h.persona_id ORDER BY h.id DESC")]
    return {"forma": a["forma"], "forma_texto": FORMAS[a["forma"]], "quien_lo_dijo": a["quien_lo_dijo"],
            "cambiado": a["cambiado"], "formas": FORMAS, "historia": historia,
            "aviso": "Cómo se factura un siniestro (a quién y cómo va el IVA) lo dice el asesor fiscal del taller. "
                     "Mientras esté «sin decidir», las órdenes con siniestro no se facturan desde el programa."}


def guardar_forma(conn: sqlite3.Connection, nueva: str, quien_lo_dijo: str, persona_id: int,
                  momento: datetime | None = None) -> dict:
    """Dirección apunta cómo se facturan los siniestros y quién lo ha dicho (el asesor fiscal). Queda en la historia.
    Las facturas ya emitidas no cambian."""
    if nueva not in FORMAS:
        raise DatoNoValido("La forma es «sin decidir», «dos facturas» o «una al cliente».")
    quien = _texto(quien_lo_dijo, "quién lo ha dicho", 200, 3)
    if not quien:
        raise DatoNoValido("Apunta quién lo ha dicho (por ejemplo, el asesor fiscal y el día).")
    cuando = _cuando(momento)
    with transaccion(conn):
        antes = forma(conn)
        if antes == nueva:
            raise DatoNoValido("Ya está así.")
        conn.execute("UPDATE siniestro_ajuste SET forma = ?, quien_lo_dijo = ?, persona_id = ?, cambiado = ?"
                     " WHERE id = 1", (nueva, quien, persona_id, cuando))
        conn.execute("INSERT INTO siniestro_ajuste_historia (desde, hasta, quien_lo_dijo, persona_id, momento)"
                     " VALUES (?, ?, ?, ?, ?)", (antes, nueva, quien, persona_id, cuando))
    return ajuste(conn)


# --- Para la factura y para la orden ----------------------------------------------------------------------------------

def para_factura(conn: sqlite3.Connection, orden_id: int, reparacion_cent: int) -> dict | None:
    """Lo que `factura_taller` necesita de un siniestro: None si la orden no es un siniestro. `puede` es False (con
    su motivo) mientras falte la valoración o la forma esté sin decidir."""
    s = _siniestro(conn, orden_id)
    if not s:
        return None
    v = valoracion(conn, orden_id)
    f = forma(conn)
    salida = {"siniestro": dict(s), "valoracion": dict(v) if v else None, "forma": f, "forma_texto": FORMAS[f],
              "reparto": None, "textos": [], "puede": True, "motivo": None}
    if v:
        salida["reparto"] = repartir(reparacion_cent, v["importe_cent"], v["franquicia_cent"])
        salida["textos"] = textos_reparto(s, v, salida["reparto"])
    if not v:
        salida.update(puede=False, motivo="Es un siniestro: falta apuntar la valoración del perito y la franquicia.")
    elif f == "sin_decidir":
        salida.update(puede=False, motivo="Es un siniestro: cómo se factura (a la aseguradora y la franquicia al "
                                          "cliente, o todo al cliente) lo dice el asesor fiscal. Hasta que dirección "
                                          "lo apunte en Gestión › Siniestros, esta orden no se factura desde aquí.")
    elif f == "dos_facturas" and salida["reparto"]["aseguradora_cent"] and not (s["aseguradora_nif"]
                                                                               and s["aseguradora_direccion"]):
        salida.update(puede=False, motivo=f"Faltan el NIF y la dirección de {s['aseguradora']} para hacerle su "
                                          "factura (Taller › Siniestros › Aseguradoras).")
    return salida


def de_orden(conn: sqlite3.Connection, orden_id: int, ahora: datetime | None = None) -> dict | None:
    """Para la orden: el siniestro, sus valoraciones (la última manda), el reparto con lo aceptado hoy y la forma."""
    s = _siniestro(conn, orden_id)
    if not s:
        return None
    from . import factura_taller
    ls, _ = factura_taller.lineas(conn, orden_id, ahora)
    reparacion = sum(x["total_cent"] for x in ls)
    datos = para_factura(conn, orden_id, reparacion)
    vals = [dict(x) for x in conn.execute(
        "SELECT v.*, p.nombre AS quien FROM siniestro_valoracion v JOIN persona p ON p.id = v.persona_id"
        " WHERE v.orden_id = ? ORDER BY v.id DESC", (orden_id,))]
    facturas = [dict(x) for x in conn.execute(
        "SELECT x.factura_id, x.para, x.forma, x.aseguradora_cent, x.cliente_cent, f.codigo, f.total_cent,"
        " (SELECT r.codigo FROM factura r WHERE r.rectifica_id = f.id) AS rectificada_por"
        " FROM siniestro_factura x JOIN factura f ON f.id = x.factura_id WHERE x.orden_id = ? ORDER BY x.factura_id",
        (orden_id,))]
    return {**datos, "valoraciones": vals, "facturas": facturas, "norma": NORMA,
            "se_puede_valorar": not _facturada(conn, orden_id) and pt._orden(conn, orden_id)["estado"] != "anulada"}
