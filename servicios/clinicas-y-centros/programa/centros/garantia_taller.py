"""Taller (T9 y T10, TA13 y TA16): garantía de cada reparación y días de estancia.

**La norma.** RD 1457/1986, arts. 15 y 16 (texto consolidado del BOE, BOE-A-1986-18896, última modificación
20/06/2020, leídos el 13/12/2026 en T10; copia literal en `servicios/oficios/taller/normativa.md`).

**Garantía (TA13).**
- Art. 16.1: «Todas las reparaciones o instalaciones efectuadas en cualquier taller quedarán garantizadas, al menos,
  en las condiciones que establece este artículo.» Por eso toda reparación entregada tiene garantía, aunque el taller
  no haya apuntado ninguna: si no la apunta, vale la de la ley.
- Art. 16.2: «La garantía que otorgue el taller al respecto caducará a los tres meses o 2.000 kilómetros recorridos.
  La garantía relativa a la reparación de vehículos industriales caducará a los quince días o 2.000 kilómetros
  recorridos.» El taller puede dar más (Gestión › Garantía y estancia), no menos (lo protege la base, migración 0041).
  Vence con lo primero que llegue («a los tres meses o 2.000 kilómetros»). El RD no dice qué es un vehículo
  industrial: lo marca el taller en la ficha del coche.
- Art. 16.2: «El período de garantía se entenderá desde la fecha de entrega del vehículo». Los kilómetros se cuentan
  desde los que tenía al entrar (el programa no apunta otros al entregar).
- Art. 16.2: «salvo que las piezas incluidas en la reparación tengan un plazo de garantía superior, en cuyo caso y
  para éstas regirá el de mayor duración». Antes de entregar se apunta el plazo de la pieza; para ella vale el mayor.
- Art. 16.2: «tendrá validez siempre que el vehículo no sea manipulado o reparado por terceros» y 16.5 (piezas que
  trae el cliente, que el taller no garantiza): el programa no lo sabe; lo dice la pantalla y lo decide el taller.
- Art. 16.3 y 16.4: la garantía es total y el taller «deberá reparar gratuitamente dicha avería». El trabajo en
  garantía se apunta **a 0 €** con la orden de la que es garantía y el motivo (lo protege la base).

**Estancia (TA16).** Art. 15.2: «Únicamente podrán devengarse gastos de estancia cuando, confeccionado el presupuesto
o reparado el vehículo, y puesto en conocimiento del usuario este hecho, no proceda dicho usuario al pronunciamiento
sobre la aceptación o no del presupuesto o a la retirada del vehículo en el plazo de tres días hábiles. En todo caso,
dichos gastos de estancia sólo procederán cuando el vehículo se encuentre en locales bajo custodia del taller y por
los días que excedan del citado plazo.» Se apunta cuándo se avisó al cliente (el programa no envía nada) y si el
coche está bajo custodia del taller. Pasados **tres días hábiles** (o más, si el taller espera más), el programa cuenta
los días que pasan hasta que decide o recoge (o hasta hoy) y **propone** el cargo con el precio por día del taller (el
RD no pone precio). Nunca lo cobra solo: no hay ninguna función que lo cargue; lo decide una persona al cobrar.

**Por confirmar con el abogado:** cómo se cuentan los días hábiles (el RD no lo dice; el programa salta sábados,
domingos y festivos del taller, como el presupuesto) y si «los días que excedan» son naturales (así los cuenta).
Borrador sin revisión legal.
"""

from __future__ import annotations

import calendar
import sqlite3
from datetime import date, datetime, timedelta

from . import presupuesto_taller as pt
from .db import transaccion
from .errores import DatoNoValido
from .ocultas_taller import MEDIOS

# Art. 16.2: «a los tres meses o 2.000 kilómetros recorridos»; industriales, «a los quince días o 2.000 kilómetros».
LEY_MESES, LEY_KM, LEY_DIAS_INDUSTRIAL = 3, 2000, 15
# Art. 15.2: «en el plazo de tres días hábiles».
LEY_DIAS_HABILES_ESTANCIA = 3
NORMA = ("RD 1457/1986: la garantía es, al menos, de tres meses o 2.000 km (quince días o 2.000 km en vehículos "
         "industriales), lo primero que llegue, desde la entrega; si una pieza tiene más, para ella vale la suya "
         "(art. 16.2). La estancia solo corre pasados tres días hábiles desde el aviso, con el coche bajo custodia "
         "del taller (art. 15.2). Aquí se puede dar más, no menos; el precio por día lo pone el taller.")
MOTIVOS_AVISO = {"decidir": "que decida el presupuesto", "recoger": "que recoja el coche"}


def _cuando(momento: datetime | None) -> datetime:
    return (momento or datetime.now()).replace(microsecond=0)


def _entero_o_nada(valor, nombre: str, minimo: int, maximo: int) -> int | None:
    if valor in (None, ""):
        return None
    if isinstance(valor, bool) or not isinstance(valor, int) or not minimo <= valor <= maximo:
        raise DatoNoValido(f"{nombre[0].upper()}{nombre[1:]} va de {minimo} a {maximo}, o vacío.")
    return valor


# --- Ajustes del taller -----------------------------------------------------------------------------------------------

def ajustes(conn: sqlite3.Connection) -> dict:
    """Lo que tiene apuntado el taller (vacío: vale la ley) y lo que se aplica de verdad."""
    c = dict(conn.execute("SELECT garantia_meses, garantia_km, estancia_dias_habiles, estancia_precio_dia_cent"
                          " FROM centro").fetchone())
    propia = bool(c["garantia_meses"] or c["garantia_km"])
    return {**c, "norma": NORMA, "ley": {"meses": LEY_MESES, "km": LEY_KM, "dias_industrial": LEY_DIAS_INDUSTRIAL,
                                         "estancia_dias_habiles": LEY_DIAS_HABILES_ESTANCIA},
            "garantia_de": "taller" if propia else "ley",
            "garantia_aplica": ({"meses": c["garantia_meses"], "km": c["garantia_km"]} if propia
                                else {"meses": LEY_MESES, "km": LEY_KM}),
            "estancia_dias_aplica": c["estancia_dias_habiles"] or LEY_DIAS_HABILES_ESTANCIA}


def guardar_ajustes(conn: sqlite3.Connection, garantia_meses=None, garantia_km=None, estancia_dias_habiles=None,
                    estancia_precio_dia_cent=None) -> dict:
    # Menos que la ley no (arts. 16.2 y 15.2); vacío es la ley.
    valores = (_entero_o_nada(garantia_meses, "los meses de garantía (la ley pide al menos 3, art. 16.2)",
                              LEY_MESES, 120),
               _entero_o_nada(garantia_km, "los kilómetros de garantía (la ley pide al menos 2.000, art. 16.2)",
                              LEY_KM, 1_000_000),
               _entero_o_nada(estancia_dias_habiles,
                              "los días hábiles antes de contar estancia (la ley pide al menos 3, art. 15.2)",
                              LEY_DIAS_HABILES_ESTANCIA, 60),
               _entero_o_nada(estancia_precio_dia_cent, "el precio por día de estancia (céntimos)", 0, 10**7))
    with transaccion(conn):
        conn.execute("UPDATE centro SET garantia_meses = ?, garantia_km = ?, estancia_dias_habiles = ?,"
                     " estancia_precio_dia_cent = ?", valores)
    return ajustes(conn)


# --- Garantía (TA13) --------------------------------------------------------------------------------------------------

def sumar_meses(dia: date, meses: int) -> date:
    m = dia.month - 1 + meses
    anio, mes = dia.year + m // 12, m % 12 + 1
    return date(anio, mes, min(dia.day, calendar.monthrange(anio, mes)[1]))


def plazo_que_aplica(conn: sqlite3.Connection, industrial: bool) -> tuple[str, int | None, int | None, int | None]:
    """(de dónde sale, meses, días, km) de la garantía que se da hoy. Sin plazo del taller vale la ley (art. 16.1 y
    16.2); con plazo del taller, el suyo, que nunca baja de la ley (lo comprueba `guardar_ajustes` y la base)."""
    a = ajustes(conn)
    if a["garantia_meses"] or a["garantia_km"]:
        return "taller", a["garantia_meses"], None, a["garantia_km"]
    if industrial:
        return "ley", None, LEY_DIAS_INDUSTRIAL, LEY_KM
    return "ley", LEY_MESES, None, LEY_KM


def fijar(conn: sqlite3.Connection, orden_id: int, entregado_en: str) -> bool:
    """Al entregar una reparación, copia en la orden la garantía que se da: la del taller o, si no tiene, la de la
    ley (art. 16.1: «quedarán garantizadas, al menos»). Lo llama `orden_taller.entregar` dentro de su transacción solo
    si el coche se ha reparado. Cambiar luego el plazo del taller no cambia lo dado."""
    o = pt._orden(conn, orden_id)
    industrial = bool(conn.execute("SELECT industrial FROM vehiculo WHERE id = ?", (o["vehiculo_id"],)).fetchone()[0])
    base, meses, dias, km = plazo_que_aplica(conn, industrial)
    desde = date.fromisoformat(entregado_en[:10])  # art. 16.2: «desde la fecha de entrega del vehículo»
    if meses:
        hasta_dia = sumar_meses(desde, meses).isoformat()
    elif dias:
        hasta_dia = (desde + timedelta(days=dias)).isoformat()
    else:
        hasta_dia = None
    hasta_km = o["km_entrada"] + km if km and o["km_entrada"] is not None else None
    conn.execute("INSERT INTO orden_garantia (orden_id, meses, km, desde, km_desde, hasta_dia, hasta_km, creado, dias,"
                 " base, industrial) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 (orden_id, meses, km, desde.isoformat(), o["km_entrada"], hasta_dia, hasta_km, entregado_en, dias,
                  base, int(industrial)))
    return True


def apuntar_pieza(conn: sqlite3.Connection, trabajo_id: int, persona_id: int, meses: int | None = None,
                  km: int | None = None, nota: str | None = None, momento: datetime | None = None) -> None:
    """El plazo de garantía de una pieza (el de su fabricante o proveedor), si es mayor que el de la reparación. Art.
    16.2: «salvo que las piezas incluidas en la reparación tengan un plazo de garantía superior, en cuyo caso y para
    éstas regirá el de mayor duración». Se apunta antes de entregar y no cambia."""
    momento = _cuando(momento)
    meses = _entero_o_nada(meses, "los meses de garantía de la pieza", 1, 240)
    km = _entero_o_nada(km, "los kilómetros de garantía de la pieza", 1, 2_000_000)
    if meses is None and km is None:
        raise DatoNoValido("Escribe los meses o los kilómetros de garantía de la pieza.")
    nota = " ".join((nota or "").split()) or None
    if nota and len(nota) > 300:
        raise DatoNoValido("La nota va hasta 300 caracteres.")
    with transaccion(conn):
        t = conn.execute("SELECT t.tipo, t.estado, t.orden_id, v.industrial FROM orden_trabajo t JOIN orden o"
                         " ON o.id = t.orden_id JOIN vehiculo v ON v.id = o.vehiculo_id WHERE t.id = ?",
                         (trabajo_id,)).fetchone()
        if not t or t["tipo"] != "pieza" or t["estado"] != "aceptado":
            raise DatoNoValido("El plazo de garantía se apunta en una pieza aceptada de la orden.")
        if conn.execute("SELECT 1 FROM orden_entrega WHERE orden_id = ?", (t["orden_id"],)).fetchone():
            raise DatoNoValido("El coche ya se ha entregado: el plazo de la pieza se apunta antes.")
        _, r_meses, r_dias, r_km = plazo_que_aplica(conn, bool(t["industrial"]))
        mas_tiempo = meses is not None and (r_meses is not None or r_dias is not None) and (
            meses > r_meses if r_meses is not None else True)
        mas_km = km is not None and r_km is not None and km > r_km
        if not (mas_tiempo or mas_km):
            raise DatoNoValido("Solo hace falta apuntarlo si la pieza tiene más garantía que la reparación (art. "
                               "16.2): con la misma o menos, ya la cubre la de la reparación.")
        if conn.execute("SELECT 1 FROM pieza_garantia WHERE trabajo_id = ?", (trabajo_id,)).fetchone():
            raise DatoNoValido("Esta pieza ya tiene su plazo de garantía apuntado; no cambia.")
        conn.execute("INSERT INTO pieza_garantia (trabajo_id, meses, km, nota, persona_id, creado)"
                     " VALUES (?, ?, ?, ?, ?, ?)", (trabajo_id, meses, km, nota, persona_id,
                                                    momento.isoformat(timespec="seconds")))


def piezas_con_plazo(conn: sqlite3.Connection, orden_id: int) -> dict[int, dict]:
    return {f["trabajo_id"]: dict(f) for f in conn.execute(
        "SELECT g.trabajo_id, g.meses, g.km, g.nota, t.descripcion FROM pieza_garantia g JOIN orden_trabajo t"
        " ON t.id = g.trabajo_id WHERE t.orden_id = ? ORDER BY g.trabajo_id", (orden_id,))}


def _mayor_dia(a: str | None, b: str | None) -> str | None:
    """El mayor de dos «hasta el día»; vacío es sin límite de tiempo."""
    return None if a is None or b is None else max(a, b)


def _mayor_km(a: int | None, b: int | None) -> int | None:
    return None if a is None or b is None else max(a, b)


def garantia(conn: sqlite3.Connection, orden_id: int) -> dict | None:
    g = conn.execute("SELECT * FROM orden_garantia WHERE orden_id = ?", (orden_id,)).fetchone()
    return dict(g) if g else None


def _vigente(hasta_dia: str | None, hasta_km: int | None, dia: date, km: int | None) -> bool:
    if hasta_dia and dia.isoformat() > hasta_dia:
        return False
    return not (hasta_km is not None and km is not None and km > hasta_km)


def en_garantia(conn: sqlite3.Connection, vehiculo_id: int, dia: date, km: int | None,
                sin_orden: int | None = None) -> list[dict]:
    """Las reparaciones de este coche que siguen en garantía el `dia` con `km`: vence con lo primero que llegue (art.
    16.2: «a los tres meses o 2.000 kilómetros»). Una pieza con más garantía sigue cubierta aunque la reparación ya
    no lo esté (16.2: «para éstas regirá el de mayor duración»)."""
    filas = conn.execute(
        "SELECT g.*, o.numero, o.motivo FROM orden_garantia g JOIN orden o ON o.id = g.orden_id"
        " WHERE o.vehiculo_id = ? AND o.id IS NOT ? ORDER BY g.desde DESC", (vehiculo_id, sin_orden))
    fuera = []
    for g in filas:
        base = _vigente(g["hasta_dia"], g["hasta_km"], dia, km)
        desde = date.fromisoformat(g["desde"])
        piezas = []
        for p in piezas_con_plazo(conn, g["orden_id"]).values():
            p_dia = sumar_meses(desde, p["meses"]).isoformat() if p["meses"] else None
            p_km = g["km_desde"] + p["km"] if p["km"] and g["km_desde"] is not None else None
            # Para la pieza vale el mayor de los dos plazos, en tiempo y en kilómetros.
            hasta_dia, hasta_km = _mayor_dia(g["hasta_dia"], p_dia), _mayor_km(g["hasta_km"], p_km)
            if not base and _vigente(hasta_dia, hasta_km, dia, km):
                piezas.append({**p, "hasta_dia": hasta_dia, "hasta_km": hasta_km})
        if not base and not piezas:
            continue
        if base:
            trabajos = [t[0] for t in conn.execute(
                "SELECT descripcion FROM orden_trabajo WHERE orden_id = ? AND estado = 'aceptado' ORDER BY id",
                (g["orden_id"],))]
            hasta_dia, hasta_km = g["hasta_dia"], g["hasta_km"]
        else:
            trabajos = [p["descripcion"] for p in piezas]
            hasta_dia = None if any(p["hasta_dia"] is None for p in piezas) else max(p["hasta_dia"] for p in piezas)
            hasta_km = None if any(p["hasta_km"] is None for p in piezas) else max(p["hasta_km"] for p in piezas)
        fuera.append({**dict(g), "trabajos": trabajos, "solo_piezas": not base,
                      "dias_quedan": (date.fromisoformat(hasta_dia) - dia).days if hasta_dia else None,
                      "km_quedan": hasta_km - km if hasta_km is not None and km is not None else None})
    return fuera


def de_orden(conn: sqlite3.Connection, orden_id: int) -> list[dict]:
    """Aviso de la recepción: lo que sigue en garantía de este coche el día y con los kilómetros con que entró."""
    o = pt._orden(conn, orden_id)
    return en_garantia(conn, o["vehiculo_id"], date.fromisoformat(o["entrada"][:10]), o["km_entrada"], orden_id)


def anadir_en_garantia(conn: sqlite3.Connection, orden_id: int, de_orden_id: int, persona_id: int, descripcion: str,
                       motivo: str, tipo: str = "mano_obra", mano_obra_decimas: int | None = None, cantidad: int = 1,
                       momento: datetime | None = None) -> int:
    """Un trabajo en garantía de una reparación anterior de este coche: a 0 €, con la orden y el motivo. Va al
    presupuesto como cualquier otro trabajo y el cliente lo acepta igual (art. 14.5)."""
    momento = _cuando(momento)
    motivo = " ".join((motivo or "").split())
    if not 3 <= len(motivo) <= 300:
        raise DatoNoValido("Escribe el motivo de la garantía (de 3 a 300 caracteres): qué falló de lo reparado.")
    with transaccion(conn):
        vigentes = {g["orden_id"]: g for g in de_orden(conn, orden_id)}
        if de_orden_id not in vigentes:
            raise DatoNoValido("Esa reparación no está en garantía con el día y los kilómetros con que ha entrado el "
                               "coche (o no es de este coche).")
        g = vigentes[de_orden_id]
        texto = " ".join((descripcion or "").split())
        if not texto:
            raise DatoNoValido("Escribe qué se hace en garantía.")
        tid = pt.anadir_trabajo(conn, orden_id, persona_id, tipo=tipo, descripcion=f"En garantía de {g['numero']}: "
                                f"{texto}"[:300], mano_obra_decimas=mano_obra_decimas, cantidad=cantidad,
                                precio_unit_cent=0, momento=momento)
        conn.execute("INSERT INTO orden_trabajo_garantia (trabajo_id, de_orden_id, motivo, persona_id, creado)"
                     " VALUES (?, ?, ?, ?, ?)", (tid, de_orden_id, motivo, persona_id,
                                                 momento.isoformat(timespec="seconds")))
        return tid


def trabajos_en_garantia(conn: sqlite3.Connection, orden_id: int) -> dict[int, dict]:
    return {f["trabajo_id"]: dict(f) for f in conn.execute(
        "SELECT x.trabajo_id, x.motivo, o.numero AS de_orden FROM orden_trabajo_garantia x"
        " JOIN orden_trabajo t ON t.id = x.trabajo_id JOIN orden o ON o.id = x.de_orden_id WHERE t.orden_id = ?",
        (orden_id,))}


# --- Estancia (TA16) --------------------------------------------------------------------------------------------------

def avisar(conn: sqlite3.Connection, orden_id: int, motivo: str, persona_id: int, medio: str, nota: str | None = None,
           momento: datetime | None = None, bajo_custodia: bool = True) -> int:
    """Apunta que se ha avisado al cliente para que decida el presupuesto o recoja el coche (art. 15.2: «puesto en
    conocimiento del usuario este hecho») y si el coche queda en locales bajo custodia del taller. No envía nada."""
    momento = _cuando(momento)
    if motivo not in MOTIVOS_AVISO:
        raise DatoNoValido("El aviso es para que decida el presupuesto o para que recoja el coche.")
    if medio not in MEDIOS:
        raise DatoNoValido("Di cómo se avisó: en persona, por teléfono, por correo o por mensaje.")
    nota = " ".join((nota or "").split()) or None
    if nota and len(nota) > 300:
        raise DatoNoValido("La nota va hasta 300 caracteres.")
    with transaccion(conn):
        o = pt._orden(conn, orden_id)
        if motivo == "decidir" and not (o["estado"] == "esperando_aceptacion" and pt._presentado(conn, orden_id)):
            raise DatoNoValido("Se avisa para decidir con el presupuesto presentado y sin decidir.")
        if motivo == "recoger":
            from .orden_taller import puede_entregarse
            ok, porque, _ = puede_entregarse(conn, orden_id, momento.date())
            if not ok:
                raise DatoNoValido(f"Todavía no se puede recoger: {porque}")
        return conn.execute("INSERT INTO orden_aviso (orden_id, motivo, medio, nota, avisado_en, persona_id,"
                            " bajo_custodia) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (orden_id, motivo, medio, nota, momento.isoformat(timespec="seconds"),
                             persona_id, int(bool(bajo_custodia)))).lastrowid


def _fin(conn: sqlite3.Connection, orden_id: int, motivo: str, desde: str) -> str | None:
    """Cuándo deja de contar un aviso: el cliente decide o recoge o, desde el repaso del 22/12, el taller cambia lo que
    le había dicho (otro presupuesto, o el coche vuelve al taller). Lo que tarde el taller no es del cliente: hay que
    avisarle otra vez (art. 15.2: «puesto en conocimiento del usuario este hecho»)."""
    if motivo == "decidir":
        return conn.execute("SELECT MIN(decidido_en) FROM orden_presupuesto WHERE orden_id = ? AND estado IN"
                            " ('aceptado', 'rechazado', 'sustituido') AND decidido_en >= ?",
                            (orden_id, desde)).fetchone()[0]
    return conn.execute("SELECT MIN(m) FROM (SELECT entregado_en AS m FROM orden_entrega WHERE orden_id = ?"
                        " UNION ALL SELECT momento FROM orden_estado WHERE orden_id = ? AND desde = 'listo'"
                        " AND hasta != 'entregado' AND momento >= ?)", (orden_id, orden_id, desde)).fetchone()[0]


def estancia(conn: sqlite3.Connection, orden_id: int, dia: date | None = None) -> dict:
    """Por cada aviso (el último de cada motivo): hasta cuándo no corre la estancia (tres días hábiles, art. 15.2, o
    más si el taller espera más), los días que pasan y el cargo **propuesto**. Solo con el coche bajo custodia del
    taller (15.2: «sólo procederán cuando el vehículo se encuentre en locales bajo custodia del taller y por los días
    que excedan del citado plazo»). Nunca se cobra solo: es una propuesta para quien cobra."""
    dia = dia or date.today()
    a = ajustes(conn)
    habiles = a["estancia_dias_aplica"]
    avisos = [dict(f) for f in conn.execute(
        "SELECT x.*, p.nombre AS quien FROM orden_aviso x JOIN persona p ON p.id = x.persona_id WHERE x.orden_id = ?"
        " ORDER BY x.id", (orden_id,))]
    tramos = []
    for motivo in MOTIVOS_AVISO:
        ultimo = next((x for x in reversed(avisos) if x["motivo"] == motivo), None)
        if not ultimo:
            continue
        t = {"motivo": motivo, "motivo_texto": MOTIVOS_AVISO[motivo], "avisado_en": ultimo["avisado_en"],
             "medio_texto": MEDIOS[ultimo["medio"]], "quien": ultimo["quien"],
             "bajo_custodia": bool(ultimo["bajo_custodia"]), "libre_hasta": None, "dias": 0, "propuesta_cent": None}
        fin = _fin(conn, orden_id, motivo, ultimo["avisado_en"])
        t["terminado_en"] = fin
        libre = pt.sumar_habiles(conn, date.fromisoformat(ultimo["avisado_en"][:10]), habiles)
        t["libre_hasta"] = libre.isoformat()
        if t["bajo_custodia"]:  # fuera de la custodia del taller no hay estancia: cero días
            hasta = date.fromisoformat(fin[:10]) if fin else dia
            t["dias"] = max(0, (hasta - libre).days)
        if a["estancia_precio_dia_cent"] is not None:
            t["propuesta_cent"] = t["dias"] * a["estancia_precio_dia_cent"]
        tramos.append(t)
    dias = sum(t["dias"] for t in tramos)
    propuesta = sum(t["propuesta_cent"] or 0 for t in tramos) if any(t["propuesta_cent"] is not None
                                                                     for t in tramos) else None
    return {"avisos": avisos, "tramos": tramos, "dias": dias, "propuesta_cent": propuesta, "dias_habiles": habiles,
            "con_precio": a["estancia_precio_dia_cent"] is not None, "se_cobra_solo": False, "norma": NORMA}
