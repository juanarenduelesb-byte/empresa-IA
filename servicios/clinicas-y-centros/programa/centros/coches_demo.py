"""La demo de Concesionario (K1 a K5): «Coches Ejemplo», todo inventado.

Marcas y modelos que no existen, matrículas «0001 XXA» (las españolas no llevan vocales), bastidores que empiezan por
INVENTADO, NIF 00000000T y B00000000 y precios puestos a ojo: no son de mercado ni salen de ninguna subasta.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

from . import agenda, coches, lotes_coches, mesa_coches, venta_coches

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
    dueno = conn.execute("SELECT id FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()["id"]
    for n, (dias, coche, compra, precio, estado, gastos, faltan) in enumerate(STOCK, 1):
        dar_de_alta(conn, n, dias, coche, compra, precio, estado, gastos, faltan, oficina, ahora)
    coches.poner_precio(conn, 5, 13_990 * E, oficina, ahora - timedelta(days=20))  # el parado, ya rebajado
    _mesa(conn, ahora, dueno, oficina)
    _ventas(conn, ahora, clientes, oficina)
    _agenda(conn, ahora, clientes)


# Reglas de un dueño inventado: importes a ojo, sin IVA. Cada empresa pone los suyos.
REGLAS = {"transporte_cent": 210 * E, "puesta_a_punto_cent": 600 * E, "gestoria_cent": 95 * E, "garantia_cent": 180 * E,
          "comision_fija_cent": 120 * E, "comision_bp": 150, "comision_en_precio": False, "imprevistos_bp": 200,
          "coste_dia_cent": 6 * E, "dias_previstos": 45, "margen_min_cent": 1_000 * E, "margen_min_bp": 900,
          "escalon_cent": 50 * E}
# (días y hora en que cierra, lote, qué se hizo: acción e importe)
LOTES = [
    (0, "18:30", {"numero": "A-104", "marca": "Norvia", "modelo": "Lince", "version": "1.0 Gasolina 95", "km": 52_300,
                  "combustible": "gasolina", "matriculado": "2021-09-14", "tributacion": "rebu",
                  "salida_cent": 7_500 * E,
                  "venta_prevista_cent": 12_400 * E, "danos": "Arañazo en el paragolpes delantero."}, None),
    (1, "12:00", {"numero": "A-118", "marca": "Aldera", "modelo": "Terral", "version": "1.6 Diésel 120", "km": 96_100,
                  "combustible": "diesel", "matriculado": "2020-01-30", "tributacion": "iva", "salida_cent": 9_000 * E,
                  "venta_prevista_cent": 15_900 * E, "puesta_a_punto_cent": 850 * E}, ("pujado", 9_600)),
    (1, "17:00", {"numero": "B-007", "marca": "Tarsis", "modelo": "Uno", "version": "1.2 GLP", "km": 131_000,
                  "combustible": "glp", "matriculado": "2016-07-19", "tributacion": "rebu", "salida_cent": 5_900 * E,
                  "venta_prevista_cent": 6_900 * E}, None),
    (3, "10:00", {"numero": "B-031", "marca": "Norvia", "modelo": "Ibis", "km": 74_000, "combustible": "hibrido",
                  "matriculado": "2022-04-05", "tributacion": "rebu", "salida_cent": 11_000 * E}, None),
    (-4, "16:00", {"numero": "Z-550", "marca": "Aldera", "modelo": "Bora", "km": 88_000, "combustible": "gasolina",
                   "matriculado": "2019-02-21", "tributacion": "rebu", "salida_cent": 8_000 * E,
                   "venta_prevista_cent": 13_200 * E}, ("perdido", 10_900)),
    (-1, "11:00", {"numero": "Z-561", "marca": "Tarsis", "modelo": "Furgón L1", "km": 103_500, "combustible": "diesel",
                   "matriculado": "2019-10-08", "tributacion": "iva", "salida_cent": 6_000 * E,
                   "venta_prevista_cent": 12_700 * E}, ("ganado", 7_250)),
]


def _mesa(conn: sqlite3.Connection, ahora: datetime, dueno: int, oficina: int) -> None:
    mesa_coches.guardar_reglas(conn, REGLAS, dueno, ahora - timedelta(days=200))
    lotes_coches.guardar_busqueda(conn, {"nombre": "Gasolina con pocos kilómetros", "combustible": "gasolina",
                                         "km_max": 70_000, "en_precio": True}, dueno, momento=ahora)
    for dias, hora, datos, hecho in LOTES:
        cierra = f"{(ahora.date() + timedelta(days=dias)).isoformat()}T{hora}"
        lid = mesa_coches.crear(conn, {"origen": "Subastas Ejemplo", "cierra": cierra, **datos}, oficina,
                                ahora - timedelta(days=5))
        if hecho:
            mesa_coches.decidir(conn, lid, hecho[0], dueno, hecho[1] * E, es_dueno=True, motivo="Demo inventada",
                                momento=ahora - timedelta(hours=3))


# Coches ya vendidos: (días desde la compra, coche, compra, gastos, días desde la venta, precio, venta, cobrado,
# entregado hace). El tercero se vendió perdiendo; el cuarto está sin cobrar del todo ni entregar.
VENDIDOS = [
    (75, {"marca": "Norvia", "modelo": "Lince", "version": "1.5 Gasolina 110", "km": 48_000, "combustible": "gasolina",
          "cambio": "manual", "matriculado": "2021-05-20", "color": "Blanco"},
     {**SUBASTA, "tributacion": "rebu", "precio_cent": 9_300 * E},
     [("transporte", "Grúa desde la subasta", 190), ("taller", "Revisión y dos neumáticos", 370)],
     30, 12_600 * E, {"consumidor": True, "garantia_meses": 12, "garantia_pactada": True}, 12_600, 27),
    (64, {"marca": "Tarsis", "modelo": "Furgón L1", "version": "2.0 Diésel", "km": 121_000, "combustible": "diesel",
          "cambio": "manual", "matriculado": "2018-03-12", "color": "Blanco"},
     {**SUBASTA, "tributacion": "iva", "precio_cent": 10_890 * E, "iva_cent": 1_890 * E},
     [("taller", "Embrague", 780)], 17, 14_520 * E, {"consumidor": False, "garantia_meses": 3}, 14_520, 16),
    (140, {"marca": "Aldera", "modelo": "Bora", "version": "1.4 Gasolina", "km": 139_500, "combustible": "gasolina",
           "cambio": "automatico", "matriculado": "2015-10-01", "color": "Gris",
           "defectos": "Aire acondicionado sin carga. Golpe reparado en la puerta izquierda."},
     {**PARTICULAR, "precio_cent": 6_800 * E}, [("taller", "Caja de cambios", 1_240)],
     9, 6_950 * E, {"consumidor": True, "garantia_meses": 12, "garantia_pactada": True}, 6_950, 8),
    (52, {"marca": "Norvia", "modelo": "Ibis", "version": "1.6 Híbrido", "km": 66_700, "combustible": "hibrido",
          "cambio": "automatico", "matriculado": "2021-12-03", "color": "Verde"},
     {**SUBASTA, "tributacion": "rebu", "precio_cent": 15_100 * E},
     [("transporte", "Grúa desde la subasta", 210), ("taller", "Revisión", 260)],
     1, 19_400 * E, {"consumidor": True, "garantia_meses": 24, "garantia_pactada": True}, 4_000, None),
]


ESPERADO = {1: 12_900, 2: 14_300, 4: 19_900}  # a cuánto se creía que se venderían los de la mesa


def _de_la_mesa(conn: sqlite3.Connection, coche_id: int, coche: dict, compra: dict, esperado: int, oficina: int,
                cuando: datetime) -> None:
    remate = compra["precio_cent"] - compra.get("iva_cent", 0)  # en un lote con IVA se puja sin él
    lid = mesa_coches.crear(conn, {
        "origen": "Subastas Ejemplo", "numero": f"Y-{coche_id:03d}", "tributacion": compra["tributacion"],
        "venta_prevista_cent": esperado, **{c: coche[c] for c in ("marca", "modelo", "version", "km", "combustible",
                                                                  "cambio", "matriculado")}}, oficina, cuando)
    mesa_coches.decidir(conn, lid, "ganado", oficina, remate, momento=cuando)
    conn.execute("UPDATE lote SET coche_id = ? WHERE id = ?", (coche_id, lid))


def _ventas(conn: sqlite3.Connection, ahora: datetime, clientes: list[int], oficina: int) -> None:
    n = len(STOCK)
    # Las facturas de una serie van por orden de fecha: se emiten de la más antigua a la más reciente.
    for k, (dias, coche, compra, gastos, hace, precio, trato, cobrado, entregado) in enumerate(VENDIDOS, 1):
        cid = dar_de_alta(conn, n + k, dias, coche, compra, precio, "a_la_venta", gastos, (), oficina, ahora)
        if compra["canal"] == "subasta":  # vino de la mesa: con lo que se esperaba, para compararlo (CO6)
            _de_la_mesa(conn, cid, coche, compra, ESPERADO[k] * E, oficina, ahora - timedelta(days=dias))
        dia = (ahora - timedelta(days=hace)).replace(hour=11, minute=20)
        cl = clientes[3 + k]
        venta_coches.vender(conn, cid, {
            "cliente_id": cl, "precio_cent": precio, **trato,
            "destinatario": {"nif": "00000000T", "direccion": f"Calle Inventada {k}, 00000 Ejemplo"}}, oficina,
            momento=dia)
        venta_coches.cobrar(conn, cid, "financiera" if k == 1 else "transferencia", cobrado * E, oficina, momento=dia)
        if entregado is not None:
            venta_coches.entregar(conn, cid, {"fecha": (ahora.date() - timedelta(days=entregado)).isoformat(),
                                              "km": coche["km"] + 12, "defectos_aceptados": True}, oficina, ahora)
        if k == 1:
            venta_coches.abrir_garantia(conn, cid, "Testigo del motor encendido",
                                        (ahora.date() - timedelta(days=2)).isoformat(), oficina, ahora)
    # Uno del stock, apartado con señal hasta dentro de unos días.
    venta_coches.reservar(conn, 3, {
        "cliente_id": clientes[8], "precio_cent": 7_490 * E, "senal_cent": 300 * E, "forma": "tarjeta",
        "hasta": (ahora.date() + timedelta(days=4)).isoformat(),
        "condiciones": "Se devuelve si el coche no pasa la revisión (condición inventada)."},
        oficina, momento=(ahora - timedelta(days=1)).replace(hour=17, minute=45))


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
