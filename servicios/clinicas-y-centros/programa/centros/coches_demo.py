"""La demo de Concesionario (K1 a K5): «Coches Ejemplo», todo inventado.

Marcas y modelos que no existen, matrículas «0001 XXA» (las españolas no llevan vocales), bastidores que empiezan por
INVENTADO, NIF 00000000T y B00000000 y precios puestos a ojo: no son de mercado ni salen de ninguna subasta.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

from . import agenda, coches

SUBASTA = {"canal": "subasta", "vendedor_nombre": "Subastas Ejemplo SL", "vendedor_nif": "B00000000"}
PARTICULAR = {"canal": "particular", "tributacion": "particular", "vendedor_nombre": "Vendedor Inventado",
              "vendedor_nif": "00000000T"}
E = 100  # céntimos

# (días desde la compra, coche, compra, precio de venta, estado, gastos, papeles que faltan)
STOCK = [
    (2, {"marca": "Norvia", "modelo": "Lince", "version": "1.5 Gasolina 110", "km": 61_200, "combustible": "gasolina",
         "cambio": "manual", "matriculado": "2021-03-18", "color": "Gris"},
     {**SUBASTA, "tributacion": "rebu", "precio_cent": 9_150 * E}, None, "en_camino", [], ("permiso", "ficha_tecnica",
                                                                                           "informe_dgt")),
    (9, {"marca": "Aldera", "modelo": "Terral", "version": "2.0 Diésel 150", "km": 118_400, "combustible": "diesel",
         "cambio": "automatico", "matriculado": "2019-06-04", "color": "Blanco",
         "defectos": "Roce en la aleta trasera derecha. Pantalla central con una raya."},
     {**SUBASTA, "tributacion": "iva", "precio_cent": 13_310 * E, "iva_cent": 2_310 * E}, 16_900 * E, "preparacion",
     [("transporte", "Grúa desde la subasta", 180), ("taller", "Revisión, aceite y cuatro neumáticos", 640)],
     ("informe_dgt",)),
    (24, {"marca": "Tarsis", "modelo": "Uno", "version": "1.0 Gasolina 75", "km": 74_900, "combustible": "gasolina",
          "cambio": "manual", "matriculado": "2018-11-20", "color": "Rojo"},
     {**PARTICULAR, "precio_cent": 5_200 * E}, 7_490 * E, "a_la_venta",
     [("taller", "Frenos y correa", 380), ("gestoria", "Cambio de nombre", 90)], ()),
    (41, {"marca": "Norvia", "modelo": "Ibis Familiar", "version": "1.6 Híbrido", "km": 89_300,
          "combustible": "hibrido",
          "cambio": "automatico", "matriculado": "2020-02-11", "color": "Azul"},
     {**SUBASTA, "tributacion": "rebu", "precio_cent": 14_400 * E}, 18_750 * E, "a_la_venta",
     [("subasta", "Comisión de la subasta", 320), ("transporte", "Grúa desde la subasta", 210),
      ("taller", "Revisión y batería auxiliar", 415)], ()),
    (118, {"marca": "Aldera", "modelo": "Bora Cabrio", "version": "2.0 Gasolina 180", "km": 97_800,
           "combustible": "gasolina", "cambio": "manual", "matriculado": "2016-05-09", "color": "Negro",
           "defectos": "La capota tarda en cerrar cuando hace frío."},
     {**SUBASTA, "tributacion": "rebu", "precio_cent": 11_900 * E}, 14_900 * E, "a_la_venta",
     [("transporte", "Grúa desde la subasta", 240), ("taller", "Embrague", 910)], ()),
    (322, {"marca": "Tarsis", "modelo": "Furgón L2", "version": "2.2 Diésel", "km": 164_000, "combustible": "diesel",
           "cambio": "manual", "matriculado": "2017-09-27", "color": "Blanco"},
     {**PARTICULAR, "precio_cent": 8_700 * E}, 10_900 * E, "a_la_venta",
     [("taller", "Distribución y suspensión", 1_150)], ("itv",)),
    (33, {"marca": "Tarsis", "modelo": "Clásico 850", "version": "Restaurado", "km": 41_000, "combustible": "gasolina",
          "cambio": "manual", "matriculado": "1984-04-02", "color": "Crema"},
     {**PARTICULAR, "precio_cent": 1_800 * E}, 7_900 * E, "preparacion",
     [("taller", "Motor, chapa y pintura", 2_950)], ("itv", "informe_dgt")),
]
PAPELES = ("permiso", "ficha_tecnica", "compra", "itv", "informe_dgt")


def _iva(base: int) -> int:
    return round(base * 21 / 100)


def dar_de_alta(conn: sqlite3.Connection, n: int, dias: int, coche: dict, compra: dict, precio: int | None,
                estado: str, gastos: list, faltan: tuple, persona_id: int, ahora: datetime) -> int:
    """Un coche de la demo con su compra de hace `dias`, sus gastos y sus papeles. `n` da matrícula y bastidor."""
    dia = ahora.date() - timedelta(days=dias)
    entonces = datetime.combine(dia, datetime.min.time()).replace(hour=10)
    cid = coches.crear(conn, {**coche, "matricula": f"{n:04d} XXA", "bastidor": f"INVENTADO{n:08d}", "estado": estado
                              if precio else "en_camino", **({"precio_cent": precio} if precio else {})},
                       {**compra, "fecha": dia.isoformat(), "documento_numero": f"EJ-{dia:%Y%m}-{n:03d}"}, persona_id,
                       entonces)
    for k, (tipo, concepto, base) in enumerate(gastos):
        cuando = min(entonces + timedelta(days=2 + 2 * k), ahora)
        coches.apuntar_gasto(conn, cid, {"tipo": tipo, "concepto": concepto, "fecha": cuando.date().isoformat(),
                                         "base_cent": base * E, "iva_cent": _iva(base * E),
                                         "proveedor": {"taller": "Taller Ejemplo", "transporte": "Grúas Ejemplo",
                                                       "gestoria": "Gestoría Ejemplo"}.get(tipo, "Subastas Ejemplo"),
                                         "factura_numero": f"F-{n}{k}"}, persona_id, cuando)
    for tipo in PAPELES:
        if tipo in faltan:
            continue
        caduca = {"caduca": (dia + timedelta(days=300 + 11 * n)).isoformat()} if tipo == "itv" else {}
        coches.apuntar_documento(conn, cid, {"tipo": tipo, "fecha": dia.isoformat(), **caduca}, persona_id, None,
                                 entonces)
    return cid


def crear(conn: sqlite3.Connection, ahora: datetime, clientes: list[int]) -> None:
    oficina = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()["id"]
    for n, (dias, coche, compra, precio, estado, gastos, faltan) in enumerate(STOCK, 1):
        dar_de_alta(conn, n, dias, coche, compra, precio, estado, gastos, faltan, oficina, ahora)
    coches.poner_precio(conn, 5, 13_990 * E, oficina, ahora - timedelta(days=20))  # el parado, ya rebajado
    _agenda(conn, ahora, clientes)


def _agenda(conn: sqlite3.Connection, ahora: datetime, clientes: list[int]) -> None:
    """Unas visitas y pruebas de conducción de hoy y de los días siguientes, repartidas entre los comerciales."""
    comerciales = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    servicios = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM servicio")}
    ver, probar = servicios["Visita para ver un coche"], servicios["Prueba de conducción"]
    dia: date = ahora.date()
    for k in range(14):
        cuando = dia + timedelta(days=k // 4)
        servicio = probar if k % 3 == 2 else ver
        hueco = agenda.primer_hueco(conn, servicio, f"{cuando.isoformat()}T{10 + k % 4 * 2:02d}:00",
                                    persona_id=comerciales[k % len(comerciales)], dias=4)
        if hueco:
            agenda.crear_cita(conn, clientes[10 + k], comerciales[k % len(comerciales)], servicio, hueco.inicio,
                              sala_id=hueco.sala_id)
