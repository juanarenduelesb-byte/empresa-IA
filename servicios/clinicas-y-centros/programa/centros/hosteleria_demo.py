# ruff: noqa: E501  (las recetas se leen mejor en una línea cada una)
"""Demo de Hostelería: un restaurante inventado con su carta, sus costes y un mes de registros de cocina.

Todo es ficticio: el local, los proveedores, los precios y las personas. Los alérgenos de cada ingrediente son los de un
producto corriente y sirven de ejemplo: cada local pone los de sus etiquetas.
"""

from __future__ import annotations

import random
import sqlite3
from datetime import datetime, timedelta

from . import carta, cocina, perfiles

EQUIPO = [
    {"nombre": "Laura Méndez", "rol": "admin", "pin": "2580", "tiene_agenda": False},
    {"nombre": "Sara Pons", "rol": "recepcion", "pin": "3691", "tiene_agenda": False},
    {"nombre": "Diego Soler", "rol": "profesional", "pin": "7395", "tiene_agenda": False},
    {"nombre": "Marta Ruiz", "rol": "profesional", "pin": "4826", "tiene_agenda": False},
    {"nombre": "Irene Calvo", "rol": "profesional", "pin": "5162", "tiene_agenda": False},
]
HUERTA, MAR, CARNES, SECOS, LACTEOS, BODEGA = ("Frutas Inventadas", "Pescados Ejemplo", "Cárnicas Ficticias",
                                               "Almacén de Prueba", "Lácteos Inventados", "Bodega Ejemplo")
T = (1, ["trigo"])
# nombre, unidad, proveedor, formato, cantidad en su unidad, euros, alérgenos
INGREDIENTES = [
    ("Aceite de oliva virgen extra", "ml", SECOS, "Garrafa de 5 l", 5000, 34.50, []),
    ("Aceite de girasol", "ml", SECOS, "Garrafa de 10 l", 10000, 17.90, []),
    ("Sal", "g", SECOS, "Saco de 5 kg", 5000, 2.40, []),
    ("Pimentón de la Vera", "g", SECOS, "Lata de 750 g", 750, 13.20, []),
    ("Azúcar", "g", SECOS, "Saco de 5 kg", 5000, 5.60, []),
    ("Harina de trigo", "g", SECOS, "Saco de 10 kg", 10000, 7.90, [T]),
    ("Pan rallado", "g", SECOS, "Bolsa de 5 kg", 5000, 9.80, [T]),
    ("Pan de hogaza", "g", SECOS, "Hogaza de 1 kg", 1000, 3.60, [T]),
    ("Pan de hamburguesa", "ud", SECOS, "Bolsa de 12", 12, 6.20, [T, (3, []), (7, []), (11, [])]),
    ("Arroz bomba", "g", SECOS, "Saco de 5 kg", 5000, 16.50, []),
    ("Garbanzos", "g", SECOS, "Saco de 5 kg", 5000, 11.40, []),
    ("Almendra molida", "g", SECOS, "Bolsa de 1 kg", 1000, 11.80, [(8, ["almendras"])]),
    ("Nueces peladas", "g", SECOS, "Bolsa de 1 kg", 1000, 12.60, [(8, ["nueces"])]),
    ("Chocolate negro 70 %", "g", SECOS, "Caja de 2,5 kg", 2500, 31.00, [(6, []), (7, [], "puede")]),
    ("Mostaza de Dijon", "g", SECOS, "Bote de 1 kg", 1000, 6.40, [(10, []), (12, [])]),
    ("Vinagre de Jerez", "ml", SECOS, "Garrafa de 2 l", 2000, 7.80, [(12, [])]),
    ("Miel", "g", SECOS, "Bote de 1 kg", 1000, 8.90, []),
    ("Tomate frito", "g", SECOS, "Lata de 3 kg", 3000, 6.90, []),
    ("Salsa de soja", "ml", SECOS, "Botella de 1 l", 1000, 5.20, [T, (6, [])]),
    ("Salsa brava", "g", SECOS, "Cubo de 2 kg", 2000, 9.40, [(9, [])]),
    ("Anchoas en aceite", "g", MAR, "Lata de 500 g", 500, 24.00, [(4, [])]),
    ("Caldo de pescado", "ml", MAR, "Brik de 1 l", 1000, 3.10, [(2, []), (4, []), (9, [])]),
    ("Merluza", "g", MAR, "Por kilo", 1000, 14.80, [(4, [])]),
    ("Bacalao desalado", "g", MAR, "Por kilo", 1000, 16.90, [(4, [])]),
    ("Atún rojo", "g", MAR, "Por kilo", 1000, 29.50, [(4, [])]),
    ("Pulpo cocido", "g", MAR, "Por kilo", 1000, 27.00, [(14, [])]),
    ("Calamar", "g", MAR, "Por kilo", 1000, 12.40, [(14, [])]),
    ("Mejillones", "g", MAR, "Malla de 5 kg", 5000, 16.50, [(14, [])]),
    ("Gambas", "g", MAR, "Caja de 2 kg", 2000, 27.80, [(2, []), (12, [])]),
    ("Jamón ibérico", "g", CARNES, "Taco de 1 kg", 1000, 38.00, []),
    ("Chorizo", "g", CARNES, "Paquete de 2 kg", 2000, 17.80, [(7, [], "puede")]),
    ("Carrillera de cerdo", "g", CARNES, "Por kilo", 1000, 9.60, []),
    ("Solomillo de ternera", "g", CARNES, "Por kilo", 1000, 34.50, []),
    ("Carne picada de ternera", "g", CARNES, "Por kilo", 1000, 10.80, []),
    ("Pollo de corral", "g", CARNES, "Por kilo", 1000, 6.90, []),
    ("Beicon", "g", CARNES, "Paquete de 1 kg", 1000, 8.70, []),
    ("Leche entera", "ml", LACTEOS, "Caja de 6 l", 6000, 5.90, [(7, [])]),
    ("Mantequilla", "g", LACTEOS, "Bloque de 1 kg", 1000, 9.40, [(7, [])]),
    ("Nata para cocinar", "ml", LACTEOS, "Brik de 1 l", 1000, 3.90, [(7, [])]),
    ("Queso crema", "g", LACTEOS, "Cubo de 2 kg", 2000, 13.60, [(7, [])]),
    ("Queso manchego curado", "g", LACTEOS, "Pieza de 3 kg", 3000, 48.00, [(7, []), (3, [])]),
    ("Queso de cabra", "g", LACTEOS, "Rulo de 1 kg", 1000, 11.20, [(7, [])]),
    ("Huevos", "ud", LACTEOS, "Cartón de 30", 30, 7.20, [(3, [])]),
    ("Patata", "g", HUERTA, "Saco de 25 kg", 25000, 21.00, []),
    ("Cebolla", "g", HUERTA, "Saco de 10 kg", 10000, 9.50, []),
    ("Ajo", "g", HUERTA, "Malla de 1 kg", 1000, 5.80, []),
    ("Tomate", "g", HUERTA, "Caja de 6 kg", 6000, 13.20, []),
    ("Pimiento rojo", "g", HUERTA, "Caja de 5 kg", 5000, 12.50, []),
    ("Pimientos de Padrón", "g", HUERTA, "Bolsa de 1 kg", 1000, 6.80, []),
    ("Lechuga y brotes", "g", HUERTA, "Bolsa de 500 g", 500, 3.90, []),
    ("Apio", "g", HUERTA, "Manojo de 500 g", 500, 1.40, [(9, [])]),
    ("Setas", "g", HUERTA, "Caja de 1 kg", 1000, 8.90, []),
    ("Espárragos trigueros", "g", HUERTA, "Manojo de 500 g", 500, 3.80, []),
    ("Limón", "g", HUERTA, "Malla de 2 kg", 2000, 4.20, []),
    ("Perejil", "g", HUERTA, "Manojo de 100 g", 100, 0.90, []),
    ("Vino blanco para cocinar", "ml", BODEGA, "Garrafa de 5 l", 5000, 9.80, [(12, [])]),
    ("Vino tinto para cocinar", "ml", BODEGA, "Garrafa de 5 l", 5000, 10.90, [(12, [])]),
    ("Helado de vainilla", "g", LACTEOS, "Cubo de 5 l", 2600, 19.50, [(3, []), (7, []), (8, ["almendras"], "puede")]),
]
# Elaboraciones: nombre, unidad, cuánto sale, receta (ingrediente, cantidad, merma en %)
ELABORACIONES = [
    ("Mayonesa de la casa", "g", 1000, [("Huevos", 3, 0), ("Aceite de girasol", 850, 0), ("Limón", 40, 50), ("Sal", 8, 0)]),
    ("Alioli", "g", 1000, [("@Mayonesa de la casa", 960, 0), ("Ajo", 40, 15)]),
    ("Bechamel de croquetas", "g", 2500, [("Leche entera", 2000, 0), ("Mantequilla", 220, 0), ("Harina de trigo", 260, 0), ("Sal", 15, 0)]),
    ("Sofrito", "g", 2000, [("Cebolla", 1200, 12), ("Pimiento rojo", 500, 18), ("Tomate", 900, 5), ("Ajo", 40, 15), ("Aceite de oliva virgen extra", 200, 0)]),
    ("Vinagreta de mostaza y miel", "ml", 1000, [("Aceite de oliva virgen extra", 650, 0), ("Vinagre de Jerez", 200, 0), ("Mostaza de Dijon", 90, 0), ("Miel", 60, 0)]),
    ("Salsa verde", "ml", 1500, [("Caldo de pescado", 1100, 0), ("Vino blanco para cocinar", 250, 0), ("Harina de trigo", 50, 0), ("Ajo", 30, 15), ("Perejil", 40, 20), ("Aceite de oliva virgen extra", 120, 0)]),
    ("Romesco", "g", 1000, [("Pimiento rojo", 450, 18), ("Tomate", 300, 5), ("Almendra molida", 120, 0), ("Aceite de oliva virgen extra", 160, 0), ("Vinagre de Jerez", 30, 0), ("Ajo", 15, 15)]),
    ("Salsa de vino tinto", "ml", 1200, [("Vino tinto para cocinar", 1500, 0), ("Cebolla", 300, 12), ("Apio", 80, 20), ("Mantequilla", 60, 0)]),
]
# apartado, nombre, descripción, precio, receta de una ración, «puede contener»
PLATOS = [
    ("Para picar", "Croquetas de jamón", "Seis unidades", 11.50, [("@Bechamel de croquetas", 210, 0), ("Jamón ibérico", 28, 0), ("Huevos", 0.6, 0), ("Pan rallado", 45, 0), ("Aceite de girasol", 40, 0)], []),
    ("Para picar", "Patatas bravas", "", 7.50, [("Patata", 280, 18), ("Salsa brava", 60, 0), ("Aceite de girasol", 45, 0)], []),
    ("Para picar", "Patatas con alioli", "", 7.50, [("Patata", 280, 18), ("@Alioli", 60, 0), ("Aceite de girasol", 45, 0)], []),
    ("Para picar", "Ensaladilla con gambas", "", 9.80, [("Patata", 160, 18), ("Gambas", 45, 40), ("@Mayonesa de la casa", 60, 0), ("Huevos", 0.5, 0)], []),
    ("Para picar", "Tabla de quesos", "Con nueces y miel", 16.00, [("Queso manchego curado", 90, 4), ("Queso de cabra", 70, 0), ("Nueces peladas", 25, 0), ("Miel", 15, 0), ("Pan de hogaza", 80, 0)], []),
    ("Para picar", "Jamón ibérico", "Con pan de hogaza y tomate", 22.00, [("Jamón ibérico", 90, 12), ("Pan de hogaza", 90, 0), ("Tomate", 60, 10), ("Aceite de oliva virgen extra", 10, 0)], []),
    ("Para picar", "Pimientos de Padrón", "", 8.00, [("Pimientos de Padrón", 180, 3), ("Aceite de oliva virgen extra", 25, 0), ("Sal", 2, 0)], []),
    ("Para picar", "Chorizo al vino blanco", "", 9.50, [("Chorizo", 150, 0), ("Vino blanco para cocinar", 120, 0), ("Pan de hogaza", 60, 0)], []),
    ("Para picar", "Anchoas con mantequilla", "Cuatro tostas", 14.50, [("Anchoas en aceite", 48, 10), ("Mantequilla", 20, 0), ("Pan de hogaza", 60, 0)], []),
    ("Entrantes", "Ensalada de la huerta", "Vinagreta de mostaza y miel", 11.00, [("Lechuga y brotes", 90, 8), ("Tomate", 120, 5), ("Cebolla", 25, 12), ("@Vinagreta de mostaza y miel", 35, 0)], []),
    ("Entrantes", "Ensalada de queso de cabra", "Con nueces", 13.50, [("Lechuga y brotes", 90, 8), ("Queso de cabra", 90, 0), ("Nueces peladas", 25, 0), ("Miel", 12, 0), ("@Vinagreta de mostaza y miel", 30, 0)], []),
    ("Entrantes", "Tomate con atún", "", 15.00, [("Tomate", 250, 5), ("Atún rojo", 70, 8), ("Aceite de oliva virgen extra", 20, 0), ("Cebolla", 20, 12)], []),
    ("Entrantes", "Trigueros con romesco", "", 12.00, [("Espárragos trigueros", 200, 20), ("@Romesco", 70, 0), ("Aceite de oliva virgen extra", 12, 0)], []),
    ("Entrantes", "Huevos rotos con jamón", "", 14.00, [("Patata", 260, 18), ("Huevos", 2, 0), ("Jamón ibérico", 40, 0), ("Aceite de girasol", 50, 0)], []),
    ("Entrantes", "Setas a la plancha", "Con ajo y perejil", 12.50, [("Setas", 220, 10), ("Ajo", 6, 15), ("Perejil", 5, 20), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Entrantes", "Garbanzos con chorizo", "Plato de cuchara", 12.00, [("Garbanzos", 90, 0), ("Chorizo", 50, 0), ("@Sofrito", 90, 0), ("Pimentón de la Vera", 2, 0)], []),
    ("Pescados", "Pulpo a la brasa", "Con puré de patata", 21.00, [("Pulpo cocido", 170, 0), ("Patata", 200, 18), ("Mantequilla", 20, 0), ("Pimentón de la Vera", 2, 0), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Pescados", "Merluza en salsa verde", "", 19.50, [("Merluza", 200, 30), ("@Salsa verde", 160, 0), ("Espárragos trigueros", 40, 20)], []),
    ("Pescados", "Bacalao con sofrito", "", 19.00, [("Bacalao desalado", 190, 12), ("@Sofrito", 140, 0), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Pescados", "Calamares a la andaluza", "Con alioli", 14.50, [("Calamar", 200, 22), ("Harina de trigo", 50, 0), ("@Alioli", 40, 0), ("Aceite de girasol", 60, 0), ("Limón", 40, 0)], [(4, "Se fríe en la misma freidora que el pescado")]),
    ("Pescados", "Mejillones al vapor", "", 11.50, [("Mejillones", 500, 0), ("Vino blanco para cocinar", 80, 0), ("Limón", 30, 0)], []),
    ("Pescados", "Tataki de atún", "Con salsa de soja", 23.50, [("Atún rojo", 160, 8), ("Salsa de soja", 30, 0), ("Lechuga y brotes", 25, 8)], [(11, "Se corta en la mesa donde se preparan los panes con sésamo")]),
    ("Pescados", "Arroz con gambas", "Mínimo dos personas. Precio por persona", 18.50, [("Arroz bomba", 100, 0), ("Gambas", 110, 40), ("Caldo de pescado", 350, 0), ("@Sofrito", 70, 0), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Carnes", "Carrillera al vino tinto", "", 18.50, [("Carrillera de cerdo", 260, 15), ("@Salsa de vino tinto", 140, 0), ("Patata", 180, 18)], []),
    ("Carnes", "Solomillo a la plancha", "Con patatas y pimientos", 26.00, [("Solomillo de ternera", 210, 12), ("Patata", 180, 18), ("Pimientos de Padrón", 60, 3), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Carnes", "Hamburguesa de la casa", "Con queso y beicon", 15.50, [("Carne picada de ternera", 180, 0), ("Pan de hamburguesa", 1, 0), ("Queso manchego curado", 25, 4), ("Beicon", 30, 0), ("Tomate", 40, 5), ("Lechuga y brotes", 15, 8), ("Patata", 180, 18)], []),
    ("Carnes", "Pollo asado con limón", "", 14.50, [("Pollo de corral", 350, 25), ("Limón", 60, 0), ("Patata", 200, 18), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Carnes", "Arroz con setas", "Mínimo dos personas. Precio por persona", 16.50, [("Arroz bomba", 100, 0), ("Setas", 120, 10), ("@Sofrito", 70, 0), ("Vino blanco para cocinar", 50, 0), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Postres", "Tarta de queso", "", 7.00, [("Queso crema", 130, 0), ("Huevos", 0.7, 0), ("Azúcar", 35, 0), ("Nata para cocinar", 55, 0), ("Harina de trigo", 4, 0)], [(8, "Se hace en la misma mesa que la tarta de almendra")]),
    ("Postres", "Tarta de almendra", "Sin harina", 6.80, [("Almendra molida", 60, 0), ("Huevos", 1, 0), ("Azúcar", 50, 0), ("Limón", 10, 50)], [(1, "Se hace en el mismo horno y la misma mesa que la tarta de queso, que lleva harina")]),
    ("Postres", "Coulant de chocolate", "Con helado de vainilla", 7.50, [("Chocolate negro 70 %", 55, 0), ("Mantequilla", 40, 0), ("Huevos", 1, 0), ("Azúcar", 30, 0), ("Harina de trigo", 15, 0), ("Helado de vainilla", 50, 0)], []),
    ("Postres", "Torrija con helado", "", 7.20, [("Pan de hogaza", 90, 0), ("Leche entera", 150, 0), ("Huevos", 0.5, 0), ("Azúcar", 30, 0), ("Helado de vainilla", 50, 0)], []),
    ("Postres", "Arroz con leche", "", 6.00, [("Arroz bomba", 35, 0), ("Leche entera", 250, 0), ("Azúcar", 30, 0), ("Limón", 5, 50)], []),
]
PUNTOS = [
    ("Cámara de pescado", "pescado", None, None, "10:00", "17:00", 1.9),
    ("Cámara de carne", "preparados", None, None, "10:00", "17:00", 2.8),
    ("Cámara de comida preparada", "frio_largo", None, None, "10:00", "17:00", 3.1),
    ("Congelador", "congelado", None, None, "10:00", None, -19.6),
    ("Cámara de verdura", "propia", None, 80, "10:00", None, 5.2),
    ("Baño maría", "caliente", None, None, "13:30", "21:00", 68.0),
]
ZONAS = [
    ("Plancha y fogones", "Desengrasante, aclarar y secar. Al cerrar cada servicio.", 1),
    ("Mesas y tablas de corte", "Lavar, desinfectar y dejar secar al aire. Cada tabla con su color.", 1),
    ("Suelo de cocina", "Barrer y fregar con desinfectante.", 1),
    ("Cámaras por dentro", "Vaciar por baldas, lavar, aclarar y desinfectar.", 7),
    ("Campana y filtros", "Filtros al lavavajillas y campana con desengrasante.", 7),
    ("Congelador a fondo", "Pasar el género, descongelar, limpiar y volver a cargar a −18 °C.", 30),
]


def _d(x: float) -> int:
    return round(x * 10)


def crear(conn: sqlite3.Connection, ahora: datetime, semilla: int = 11) -> dict:
    rnd = random.Random(semilla)
    ahora = ahora.replace(second=0, microsecond=0)
    perfiles.iniciar_centro(conn, "hosteleria", "Taberna Ejemplo (inventada)",
                            [perfiles.PersonaAlta(**p) for p in EQUIPO], salas=["Cocina"],
                            horario=[perfiles.Tramo(dia_semana=d, abre="12:00", cierra="23:30") for d in range(7)])
    per = {f["nombre"].split()[0]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    hoy = ahora.date()

    def cuando(dias: int, hora: str) -> str:
        return f"{(hoy - timedelta(days=dias)).isoformat()}T{hora}:00"

    ids: dict[str, int] = {}
    for i, (n, u, prov, formato, cant, euros, ale) in enumerate(INGREDIENTES):
        t = cuando(34, f"{9 + i // 20:02d}:{i % 20 * 3:02d}")
        ids[n] = carta.crear_ingrediente(conn, per["Sara"], t, n, u)
        carta.poner_precio(conn, per["Sara"], t, ids[n], prov, formato, _d(cant), round(euros * 100), t[:10])
        carta.poner_alergenos(conn, per["Sara"], t, ids[n], [
            {"codigo": a[0], "cuales": a[1], "tipo": a[2] if len(a) > 2 else "contiene"} for a in ale])

    def lineas(receta: list[tuple]) -> list[dict]:
        return [{"elaboracion_id" if n[0] == "@" else "ingrediente_id": ids[n],
                 "cantidad_d": _d(c), "merma_bp": m * 100} for n, c, m in receta]

    t = cuando(32, "17:20")
    for n, u, sale, receta in ELABORACIONES:
        ids["@" + n] = carta.guardar_plato(conn, per["Sara"], t, {"nombre": n, "tipo": "elaboracion", "unidad": u,
                                                                  "rinde_d": _d(sale), "lineas": lineas(receta)})
    platos: dict[str, dict] = {}
    for cat, n, desc, precio, receta, puede in PLATOS:
        platos[n] = {"nombre": n, "tipo": "plato", "categoria": cat, "descripcion": desc, "rinde_d": 10,
                     "precio_cent": round(precio * 100), "lineas": lineas(receta), "en_carta": False,
                     "puede": [{"codigo": c, "motivo": m} for c, m in puede]}
        platos[n]["id"] = carta.guardar_plato(conn, per["Sara"], t, platos[n])
    tarde = {"Tataki de atún", "Torrija con helado"}
    # La primera carta entra entera, en una sola versión.
    conn.execute("UPDATE plato SET en_carta = 1 WHERE tipo = 'plato' AND nombre NOT IN (?, ?)", tuple(sorted(tarde)))
    carta._versiona(conn, per["Sara"], cuando(31, "11:05"), "Primera carta en el programa")
    carta.poner_ajustes(conn, 1000, 7000)

    for n, p in platos.items():
        p["en_carta"] = n not in tarde

    def cambia(n: str, dias: int, hora: str, quien: str = "Sara", **c) -> None:
        platos[n].update(c)
        carta.guardar_plato(conn, per[quien], cuando(dias, hora), platos[n], platos[n]["id"])

    cambia("Tataki de atún", 24, "12:10", en_carta=True)
    cambia("Torrija con helado", 19, "10:40", en_carta=True)
    cambia("Jamón ibérico", 12, "16:30", "Laura", precio_cent=2300)
    # Compras del mes: el pulpo y las gambas suben; la salsa brava viene de otro proveedor y hay que mirar su etiqueta.
    for n, dias, prov, formato, cant, euros in [
            ("Pulpo cocido", 9, MAR, "Por kilo", 1000, 31.50), ("Gambas", 6, MAR, "Caja de 2 kg", 2000, 31.90),
            ("Aceite de oliva virgen extra", 5, SECOS, "Garrafa de 5 l", 5000, 32.90),
            ("Merluza", 4, MAR, "Por kilo", 1000, 15.60), ("Huevos", 3, LACTEOS, "Cartón de 30", 30, 7.50),
            ("Salsa brava", 1, "Salsas de Prueba", "Cubo de 3 kg", 3000, 12.30)]:
        carta.poner_precio(conn, per["Sara"], cuando(dias, "11:15"), ids[n], prov, formato, _d(cant),
                           round(euros * 100), cuando(dias, "11:15")[:10])

    puntos = [(cocina.guardar_punto(conn, {"nombre": n, "regla": r, "min_d": a, "max_d": b, "hora_1": h1,
                                           "hora_2": h2}), n, h1, h2, base) for n, r, a, b, h1, h2, base in PUNTOS]
    zonas = [(cocina.guardar_zona(conn, {"nombre": n, "como": c, "cada_dias": d}), d) for n, c, d in ZONAS]
    cocina.firmar_plan(conn, per["Laura"], cuando(31, "12:30"), "Laura Méndez")
    equipo = ["Diego", "Marta", "Irene"]
    fuera = {(22, "Cámara de carne", 1): (5.4, 3.2, 0), (15, "Baño maría", 1): (58.5, 66.0, 2),
             (8, "Cámara de pescado", 2): (6.8, 3.0, 1), (3, "Congelador", 1): (-14.2, -18.9, 0)}
    for dias in range(30, 0, -1):
        for pid, n, h1, h2, base in puntos:
            for turno, tope in ((1, h1), (2, h2)):
                if tope is None:
                    continue
                q = per[equipo[(dias + turno) % 3]]
                m = datetime.fromisoformat(cuando(dias, tope)) - timedelta(minutes=rnd.randint(6, 48))
                raro = fuera.get((dias, n, turno))
                v = raro[0] if raro else base + rnd.uniform(-0.9, 0.9) * (1 if base < 50 else 2)
                r = cocina.apuntar(conn, q, m.isoformat(), pid, turno, _d(v))
                if raro:
                    cocina.medida(conn, q, (m + timedelta(minutes=2)).isoformat(), r["id"], cocina.MEDIDAS[raro[2]])
                    cocina.apuntar(conn, q, (m + timedelta(minutes=34)).isoformat(), pid, turno, _d(raro[1]),
                                   "Repetida después de la medida")
        for zid, cada in zonas:
            if dias % cada == (0 if cada == 1 else 2 + zid % 3) or (cada == 30 and dias == 27):
                cocina.limpiar(conn, per[equipo[(dias + zid) % 3]], cuando(dias, f"23:{35 + zid:02d}"), zid)
        if dias % 4 == 1:
            que = ("Caldo de cocido", "Carrilleras", "Sofrito", "Arroz con leche")[dias // 4 % 4]
            q = per[equipo[dias % 3]]
            p = cocina.empezar(conn, q, cuando(dias, "16:10"), "enfriar", que, _d(74))
            cocina.leer_proceso(conn, q, cuando(dias, "17:00"), p, _d(28.5))
            cocina.leer_proceso(conn, q, cuando(dias, "17:52"), p, _d(8.6))
        if dias % 5 == 2:
            q = per[equipo[(dias + 1) % 3]]
            p = cocina.empezar(conn, q, cuando(dias, "13:05"), "recalentar", "Carrillera al vino tinto")
            cocina.leer_proceso(conn, q, cuando(dias, "13:31"), p, _d(78), True)
    for plato, dias in (("Arroz con setas", 9), ("Carrillera al vino tinto", 9), ("Tarta de queso", 9),
                        ("Merluza en salsa verde", 2), ("Tarta de almendra", 2)):
        x = cocina.guardar_testigo(conn, per["Marta"], cuando(dias, "14:20"), plato,
                                   "Comida de empresa, 55 personas" if dias == 9 else "Bautizo, 46 personas", 150,
                                   "nevera")
        if plato == "Arroz con setas":
            cocina.tirar_testigo(conn, per["Marta"], cuando(1, "18:00"), x)

    # El día de hoy, a medias: una cámara fuera de su límite sin medida todavía, otra sin apuntar y un caldo enfriando.
    def hace(minutos: int) -> str:
        return max(ahora - timedelta(minutes=minutos), ahora.replace(hour=0, minute=1)).isoformat()

    for pid, n, _h1, _h2, base in puntos[:5]:
        if n != "Cámara de verdura":
            cocina.apuntar(conn, per["Diego"], hace(95 - pid), pid, 1, _d(6.1 if n == "Cámara de pescado" else base))
    p = cocina.empezar(conn, per["Marta"], hace(70), "enfriar", "Caldo de cocido", _d(71))
    cocina.leer_proceso(conn, per["Marta"], hace(28), p, _d(24.5))
    cocina.limpiar(conn, per["Irene"], hace(40), zonas[1][0])
    conn.commit()
    return {"sector": "hosteleria", "dia": hoy.isoformat(), "citas": 0, "clientes": 0,
            "equipo": [(p["nombre"], p["rol"], p["pin"]) for p in EQUIPO], "platos": len(PLATOS)}
