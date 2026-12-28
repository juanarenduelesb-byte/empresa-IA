# ruff: noqa: E501  (las recetas se leen mejor en una línea cada una)
"""Demo de Hostelería: un restaurante inventado con su carta, sus costes, su almacén, sus turnos, sus reservas y un mes de registros de cocina.

Todo es ficticio: el local, los proveedores, los precios y las personas. Los alérgenos de cada ingrediente son los de un
producto corriente y sirven de ejemplo: cada local pone los de sus etiquetas.
"""

from __future__ import annotations

import base64
import random
import sqlite3
from datetime import datetime, timedelta

from . import almacen, carta, cocina, perfiles, sala, turnos, ventas_tpv

EQUIPO = [
    {"nombre": "Laura Méndez", "rol": "admin", "pin": "2580", "tiene_agenda": False},
    {"nombre": "Sara Pons", "rol": "recepcion", "pin": "3691", "tiene_agenda": False},
    {"nombre": "Diego Soler", "rol": "profesional", "pin": "7395", "tiene_agenda": False},
    {"nombre": "Marta Ruiz", "rol": "profesional", "pin": "4826", "tiene_agenda": False},
    {"nombre": "Irene Calvo", "rol": "profesional", "pin": "5162", "tiene_agenda": False},
    {"nombre": "Luis Ortega", "rol": "profesional", "pin": "6284", "tiene_agenda": False},
    {"nombre": "Ana Vidal", "rol": "profesional", "pin": "9173", "tiene_agenda": False},
]
HUERTA, MAR, CARNES, SECOS, LACTEOS, BODEGA = ("Frutas Inventadas", "Pescados Ejemplo", "Cárnicas Ficticias",
                                               "Almacén de Prueba", "Lácteos Inventados", "Bodega Ejemplo")
PROVEEDORES = (HUERTA, MAR, CARNES, SECOS, LACTEOS, BODEGA)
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
# Una sola freidora para todo: lo que se fríe puede llevar trazas de lo demás. Es lo primero que mira un cocinero (R2).
FREIDORA = {1: "las croquetas y los calamares, que llevan harina", 3: "las croquetas, que llevan huevo",
            7: "las croquetas, que llevan leche", 14: "los calamares"}


def _freidora(*codigos: int) -> list[tuple[int, str]]:
    return [(c, f"Se fríe en la misma freidora que {FREIDORA[c]}") for c in codigos]


# apartado, nombre, descripción, precio, receta de una ración, «puede contener»
PLATOS = [
    ("Para picar", "Croquetas de jamón", "Seis unidades", 11.50, [("@Bechamel de croquetas", 210, 0), ("Jamón ibérico", 28, 0), ("Huevos", 0.6, 0), ("Pan rallado", 45, 0), ("Aceite de girasol", 40, 0)], _freidora(14)),
    ("Para picar", "Patatas bravas", "", 7.50, [("Patata", 280, 18), ("Salsa brava", 60, 0), ("Aceite de girasol", 45, 0)], _freidora(1, 3, 7, 14)),
    ("Para picar", "Patatas con alioli", "", 7.50, [("Patata", 280, 18), ("@Alioli", 60, 0), ("Aceite de girasol", 45, 0)], _freidora(1, 7, 14)),
    ("Para picar", "Ensaladilla con gambas", "", 9.80, [("Patata", 160, 18), ("Gambas", 45, 40), ("@Mayonesa de la casa", 60, 0), ("Huevos", 0.5, 0)], []),
    ("Para picar", "Tabla de quesos", "Con nueces y miel", 16.00, [("Queso manchego curado", 90, 4), ("Queso de cabra", 70, 0), ("Nueces peladas", 25, 0), ("Miel", 15, 0), ("Pan de hogaza", 80, 0)], []),
    ("Para picar", "Jamón ibérico", "Con pan de hogaza y tomate", 22.00, [("Jamón ibérico", 90, 12), ("Pan de hogaza", 90, 0), ("Tomate", 60, 10), ("Aceite de oliva virgen extra", 10, 0)], []),
    ("Para picar", "Pimientos de Padrón", "", 8.00, [("Pimientos de Padrón", 180, 3), ("Aceite de oliva virgen extra", 25, 0), ("Sal", 2, 0)], []),
    ("Para picar", "Chorizo al vino blanco", "", 9.50, [("Chorizo", 150, 0), ("Vino blanco para cocinar", 120, 0), ("Pan de hogaza", 60, 0)], []),
    ("Para picar", "Mejillones con tomate", "", 12.00, [("Mejillones", 450, 0), ("Tomate frito", 80, 0), ("Ajo", 6, 15)], []),
    ("Para picar", "Gambas al ajillo", "", 15.50, [("Gambas", 130, 40), ("Ajo", 12, 15), ("Aceite de oliva virgen extra", 45, 0), ("Pan de hogaza", 50, 0)], []),
    ("Para picar", "Anchoas con mantequilla", "Cuatro tostas", 14.50, [("Anchoas en aceite", 48, 10), ("Mantequilla", 20, 0), ("Pan de hogaza", 60, 0)], []),
    ("Entrantes", "Ensalada de la huerta", "Vinagreta de mostaza y miel", 11.00, [("Lechuga y brotes", 90, 8), ("Tomate", 120, 5), ("Cebolla", 25, 12), ("@Vinagreta de mostaza y miel", 35, 0)], []),
    ("Entrantes", "Ensalada de queso de cabra", "Con nueces", 13.50, [("Lechuga y brotes", 90, 8), ("Queso de cabra", 90, 0), ("Nueces peladas", 25, 0), ("Miel", 12, 0), ("@Vinagreta de mostaza y miel", 30, 0)], []),
    ("Entrantes", "Tomate con atún", "", 15.00, [("Tomate", 250, 5), ("Atún rojo", 70, 8), ("Aceite de oliva virgen extra", 20, 0), ("Cebolla", 20, 12)], []),
    ("Entrantes", "Trigueros con romesco", "", 12.00, [("Espárragos trigueros", 200, 20), ("@Romesco", 70, 0), ("Aceite de oliva virgen extra", 12, 0)], []),
    ("Entrantes", "Huevos rotos con jamón", "", 14.00, [("Patata", 260, 18), ("Huevos", 2, 0), ("Jamón ibérico", 40, 0), ("Aceite de girasol", 50, 0)], _freidora(1, 7, 14)),
    ("Entrantes", "Pimientos rojos con anchoas", "", 13.00, [("Pimiento rojo", 200, 18), ("Anchoas en aceite", 30, 10), ("Aceite de oliva virgen extra", 15, 0)], []),
    ("Entrantes", "Setas a la plancha", "Con ajo y perejil", 12.50, [("Setas", 220, 10), ("Ajo", 6, 15), ("Perejil", 5, 20), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Entrantes", "Garbanzos con chorizo", "Plato de cuchara", 12.00, [("Garbanzos", 90, 0), ("Chorizo", 50, 0), ("@Sofrito", 90, 0), ("Pimentón de la Vera", 2, 0)], []),
    ("Pescados", "Pulpo a la brasa", "Con puré de patata", 21.00, [("Pulpo cocido", 170, 0), ("Patata", 200, 18), ("Mantequilla", 20, 0), ("Pimentón de la Vera", 2, 0), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Pescados", "Merluza en salsa verde", "", 19.50, [("Merluza", 200, 30), ("@Salsa verde", 160, 0), ("Espárragos trigueros", 40, 20)], []),
    ("Pescados", "Merluza a la plancha", "Con ensalada", 18.00, [("Merluza", 200, 30), ("Lechuga y brotes", 50, 8), ("Limón", 30, 0), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Pescados", "Bacalao con sofrito", "", 19.00, [("Bacalao desalado", 190, 12), ("@Sofrito", 140, 0), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Pescados", "Calamares a la andaluza", "Con alioli", 14.50, [("Calamar", 200, 22), ("Harina de trigo", 50, 0), ("@Alioli", 40, 0), ("Aceite de girasol", 60, 0), ("Limón", 40, 0)], _freidora(7)),
    ("Pescados", "Mejillones al vapor", "", 11.50, [("Mejillones", 500, 0), ("Vino blanco para cocinar", 80, 0), ("Limón", 30, 0)], []),
    ("Pescados", "Tataki de atún", "Con salsa de soja", 23.50, [("Atún rojo", 160, 8), ("Salsa de soja", 30, 0), ("Lechuga y brotes", 25, 8)], [(11, "Se corta en la mesa donde se preparan los panes con sésamo")]),
    ("Pescados", "Arroz con gambas", "Mínimo dos personas. Precio por persona", 18.50, [("Arroz bomba", 100, 0), ("Gambas", 110, 40), ("Caldo de pescado", 350, 0), ("@Sofrito", 70, 0), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Carnes", "Carrillera al vino tinto", "", 18.50, [("Carrillera de cerdo", 260, 15), ("@Salsa de vino tinto", 140, 0), ("Patata", 180, 18)], []),
    ("Carnes", "Solomillo a la plancha", "Con patatas y pimientos", 26.00, [("Solomillo de ternera", 210, 12), ("Patata", 180, 18), ("Pimientos de Padrón", 60, 3), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Carnes", "Hamburguesa de la casa", "Con queso y beicon", 15.50, [("Carne picada de ternera", 180, 0), ("Pan de hamburguesa", 1, 0), ("Queso manchego curado", 25, 4), ("Beicon", 30, 0), ("Tomate", 40, 5), ("Lechuga y brotes", 15, 8), ("Patata", 180, 18)], []),
    ("Carnes", "Hamburguesa con queso de cabra", "Con cebolla", 15.80, [("Carne picada de ternera", 180, 0), ("Pan de hamburguesa", 1, 0), ("Queso de cabra", 40, 0), ("Cebolla", 50, 12), ("Patata", 180, 18)], []),
    ("Carnes", "Pollo asado con limón", "", 14.50, [("Pollo de corral", 350, 25), ("Limón", 60, 0), ("Patata", 200, 18), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Carnes", "Arroz con setas", "Mínimo dos personas. Precio por persona", 16.50, [("Arroz bomba", 100, 0), ("Setas", 120, 10), ("@Sofrito", 70, 0), ("Vino blanco para cocinar", 50, 0), ("Aceite de oliva virgen extra", 20, 0)], []),
    ("Postres", "Tarta de queso", "", 7.00, [("Queso crema", 130, 0), ("Huevos", 0.7, 0), ("Azúcar", 35, 0), ("Nata para cocinar", 55, 0), ("Harina de trigo", 4, 0)], [(8, "Se hace en la misma mesa que la tarta de almendra")]),
    ("Postres", "Tarta de almendra", "Sin harina", 6.80, [("Almendra molida", 60, 0), ("Huevos", 1, 0), ("Azúcar", 50, 0), ("Limón", 10, 50)], [(1, "Se hace en el mismo horno y la misma mesa que la tarta de queso, que lleva harina")]),
    ("Postres", "Coulant de chocolate", "Con helado de vainilla", 7.50, [("Chocolate negro 70 %", 55, 0), ("Mantequilla", 40, 0), ("Huevos", 1, 0), ("Azúcar", 30, 0), ("Harina de trigo", 15, 0), ("Helado de vainilla", 50, 0)], []),
    ("Postres", "Helado de vainilla con nueces", "", 5.80, [("Helado de vainilla", 120, 0), ("Nueces peladas", 15, 0), ("Miel", 10, 0)], []),
    ("Postres", "Queso crema con miel", "", 6.20, [("Queso crema", 120, 0), ("Miel", 25, 0), ("Nueces peladas", 10, 0)], []),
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

# Cómo se guarda cada cosa. Los límites de «frio» son de ejemplo: cada local pone los de sus etiquetas.
FRIO = {"Anchoas en aceite": 80, "Bacalao desalado": 40, "Pulpo cocido": 40, "Mejillones": 60, "Carrillera de cerdo": 40,
        "Solomillo de ternera": 40, "Pollo de corral": 40, "Beicon": 50, "Leche entera": 80, "Mantequilla": 80,
        "Nata para cocinar": 60, "Queso crema": 60, "Queso manchego curado": 80, "Queso de cabra": 60,
        "Lechuga y brotes": 80, "Setas": 80}
CONSERVA = {"Merluza": "pescado", "Atún rojo": "pescado", "Calamar": "pescado", "Carne picada de ternera": "picada",
            "Gambas": "congelado", "Helado de vainilla": "congelado"} | dict.fromkeys(FRIO, "frio")
CAMARA = {"Merluza", "Atún rojo", "Calamar", "Mejillones"}  # el pescado viene dos veces por semana
SIN_TRAER = ("Aceite de girasol", "Harina de trigo", "Nata para cocinar", "Solomillo de ternera", "Tomate", "Huevos",
             "Queso crema")  # esta semana no han venido: por eso hoy están bajo mínimos
MERMAS = [(26, "caido", None, "Croquetas de jamón", 1), (23, "estropeado", "Lechuga y brotes", None, 900),
          (20, "devuelto", None, "Solomillo a la plancha", 1), (18, "cocina", None, "Tarta de queso", 6),
          (15, "estropeado", "Tomate", None, 2200), (11, "devuelto", None, "Arroz con gambas", 2),
          (9, "cocina", None, "Bechamel de croquetas", 1200), (5, "caido", "Huevos", None, 12),
          (4, "estropeado", "Setas", None, 700), (2, "devuelto", None, "Merluza en salsa verde", 1)]

# Turnos de cada semana: puesto, horas de contrato, días (0 es lunes) y tramos.
COCINA_, SALA_ = [("11:30", "16:00"), ("20:00", "23:30")], [("12:00", "16:30"), ("20:00", "23:30")]
CUADRANTE = {"Sara": ("Sala", 40, range(5), [("10:00", "14:00"), ("16:00", "20:00")]),
             "Diego": ("Cocina", 40, range(1, 6), COCINA_), "Marta": ("Cocina", 40, range(2, 7), COCINA_),
             "Luis": ("Cocina", 32, (0, 4, 5, 6), COCINA_), "Irene": ("Sala", 40, range(1, 6), SALA_),
             "Ana": ("Sala", 40, range(2, 7), SALA_)}

# Sala: zona, mesas (nombre, plazas) y cuáles se tocan.
SALA = [("Comedor", [("1", 2), ("2", 2), ("3", 4), ("4", 4), ("5", 4), ("6", 4), ("7", 6), ("8", 2)],
         [("1", "2"), ("3", "4"), ("4", "5"), ("5", "6")]),
        ("Terraza", [("T1", 4), ("T2", 4), ("T3", 4), ("T4", 2), ("T5", 2)], [("T1", "T2"), ("T2", "T3"), ("T4", "T5")]),
        ("Salón", [("S1", 12), ("S2", 12), ("S3", 12), ("S4", 12)], [("S1", "S2"), ("S2", "S3"), ("S3", "S4")])]
MENUS = [("Menú de grupo", 34.00, ["Jamón ibérico", "Croquetas de jamón", "Ensalada de la huerta", "Merluza en salsa verde",
                                   "Carrillera al vino tinto", "Tarta de queso"]),
         ("Menú para picar", 24.00, ["Tabla de quesos", "Ensaladilla con gambas", "Calamares a la andaluza",
                                     "Huevos rotos con jamón", "Arroz con leche"])]
QUIEN_RESERVA = ["Carmen Navarro", "Pablo Rueda", "Elena Vidal", "Jorge Castaño", "Nuria Sanz", "Tomás Prieto",
                 "Raquel Gil", "Hugo Lamas", "Beatriz Oliva", "Andrés Cobo", "Silvia Marín", "Óscar Peña", "Lola Reina"]


def _d(x: float) -> int:
    return round(x * 10)


def _ventas(conn: sqlite3.Connection, quien: int, platos: dict, vendido: dict, dias: int, hoy, cuando) -> None:
    """El archivo que saldría de un TPV inventado: nombres en mayúsculas y sin tildes, bebidas y su fila de total."""
    def corto(n: str) -> str:
        t = n.upper().translate(str.maketrans("ÁÉÍÓÚÑ", "AEIOUN"))
        return t.replace(" DE ", " ").replace(" CON ", " C/ ").replace("ENSALADILLA", "ENSAL.")

    filas = ["Fecha;Artículo;Uds.;Importe"]
    total = 0
    for d in range(dias + 7, dias, -1) if dias + 7 in vendido else range(28, dias, -1):
        dia = f"{hoy - timedelta(days=d):%d/%m/%Y}"
        for n, u in vendido[d].items():
            if u:
                total += u * platos[n]["precio_cent"]
                filas.append(f"{dia};{corto(n)};{u};{u * platos[n]['precio_cent'] / 100:.2f}".replace(".", ","))
        for n, u, e in (("CAÑA", 85, 2.4), ("COPA VINO TINTO", 38, 3.5), ("AGUA 1/2", 30, 2.2), ("CAFE SOLO", 42, 1.6)):
            total += round(u * e * 100)
            filas.append(f"{dia};{n};{u};{u * e:.2f}".replace(".", ","))
    filas.append(f"TOTAL;;;{total / 100:.2f}".replace(".", ","))
    datos = {"nombre": f"cierre-{hoy - timedelta(days=dias + 1):%Y-%m-%d}.csv", "con_titulos": True,
             "contenido_base64": base64.b64encode("\n".join(filas).encode("cp1252")).decode(),
             "columnas": {"fecha": 0, "plato": 1, "unidades": 2, "importe": 3}}
    nombres = {ventas_tpv.importar.normaliza(corto(n)): p["id"] for n, p in platos.items()}
    nombres |= dict.fromkeys(("cana", "copa vino tinto", "agua 1 2", "cafe solo"))
    ventas_tpv.traer(conn, quien, cuando(dias, "10:15"), datos, nombres)


def _almacen(conn: sqlite3.Connection, per: dict, ids: dict, platos: dict, cuando, hoy, rnd: random.Random) -> list:
    """Un mes de almacén: recuento cada semana, mercancía con su temperatura, su lote y su fecha, y lo que se tira."""
    fmt = {i[0]: (_d(i[4]), i[2], i[1]) for i in INGREDIENTES}
    nombre = {v: k for k, v in ids.items() if k in fmt}
    # Lo que se vende cada día y lo que eso gasta. En la cocina siempre se va algo más de lo que dice la receta.
    libro, vendido, gasta = carta.Libro(conn), {}, {}
    gusto = {n: rnd.choice((1, 2, 2, 3, 3, 4, 6)) for n in platos}
    de_mas = {n: rnd.uniform(1.01, 1.06) for n in fmt} | {"Jamón ibérico": 1.24, "Gambas": 1.15}
    for d in range(28, 0, -1):
        finde = (hoy - timedelta(days=d)).weekday() >= 4
        vendido[d] = {n: max(0, round(g * rnd.uniform(0.5, 1.4) * (1.7 if finde else 1))) for n, g in gusto.items()}
        gasta[d] = dict.fromkeys(fmt, 0.0)
        for n, u in vendido[d].items():
            for k, x in libro.gasto(platos[n]["id"], u * 10).items():
                gasta[d][nombre[k]] += float(x) * de_mas[nombre[k]]
    semana = {n: max(round(sum(g[n] for g in gasta.values()) / 4), c // 3) for n, (c, _p, _u) in fmt.items()}

    def redondo(n: str, d: float) -> int:  # nadie cuenta al gramo: de 50 en 50, y las unidades enteras
        return max(0, round(d / (10 if fmt[n][2] == "ud" else 500)) * (10 if fmt[n][2] == "ud" else 500))

    for n, (c, _p, _u) in fmt.items():
        como = CONSERVA.get(n, "ambiente")
        almacen.poner_ficha(conn, ids[n], como, FRIO.get(n), max(redondo(n, semana[n] * 0.45), min(c, semana[n]) // 4))
    for i, (prov, nota) in enumerate(((MAR, "Pedir antes de las 18:00 para el día siguiente"), (HUERTA, "Reparte de lunes a sábado"),
                       (CARNES, "Pedido mínimo de 60 €"), (SECOS, None), (LACTEOS, "No reparte los lunes"),
                       (BODEGA, None))):
        almacen.poner_proveedor(conn, prov, f"60000030{i}", nota)
    hay = {n: float(semana[n]) * rnd.uniform(1.0, 1.4) for n in fmt}
    equipo, dia_visto = ["Diego", "Marta", "Irene"], 28

    def pasa(dias: int) -> None:
        nonlocal dia_visto
        for d in range(dia_visto, dias, -1):  # se cuenta por la mañana: lo de ese día todavía no se ha vendido
            for n in hay:
                hay[n] = max(0.0, hay[n] - gasta[d][n])
        dia_visto = dias

    def llega(dias: int, prov: str, solo: set[str] | None = None) -> None:
        lin, quien = [], per[equipo[dias % 3]]
        for n, (c, p, _u) in fmt.items():
            if p != prov or (solo is not None and n not in solo) or (dias < 7 and n in SIN_TRAER):
                continue
            trozo = 0.62 if n in CAMARA else 1.2
            envases = -(-(semana[n] * trozo + semana[n] * 0.45 - hay[n]) // c)
            if envases < 1:
                continue
            x = {"ingrediente_id": ids[n], "cantidad_d": int(envases) * c, "lote": f"{n[0]}{rnd.randint(1000, 9999)}"}
            como = CONSERVA.get(n, "ambiente")
            if como != "ambiente":
                tope = {"pescado": 40, "picada": 20, "congelado": -180}.get(como, FRIO.get(n))
                x["temp_d"] = tope - rnd.randint(6, 18)
            d = hoy - timedelta(days=dias)
            if como in ("frio", "picada") and n not in ("Pulpo cocido", "Mejillones"):
                x |= {"fecha_limite": (d + timedelta(days=rnd.randint(7, 19))).isoformat(), "fecha_tipo": "caducidad"}
            elif prov in (SECOS, BODEGA) and n != "Pan de hogaza":
                x |= {"fecha_limite": (d + timedelta(days=rnd.randint(150, 400))).isoformat(),
                      "fecha_tipo": "preferente"}
            if (dias, n) == (17, "Merluza"):
                x |= {"temp_d": 84, "aceptado": False, "motivo": "Llega a 8,4 °C y sin hielo: se devuelve"}
            elif (dias, n) == (13, "Helado de vainilla"):
                x |= {"temp_d": -165, "motivo": "Sigue duro y sin escarcha: directo al congelador"}
            if x.get("aceptado", True):
                hay[n] += envases * c
            lin.append(x)
        if not lin:
            return
        ped = almacen.guardar_pedido(conn, per["Sara"], cuando(dias + 1, "17:20"), prov, [
            {"ingrediente_id": x["ingrediente_id"], "envases": x["cantidad_d"] // fmt[nombre[x["ingrediente_id"]]][0]}
            for x in lin], (hoy - timedelta(days=dias)).isoformat())
        almacen.marcar_pedido(conn, per["Sara"], cuando(dias + 1, "17:25"), ped)
        r = almacen.recibir(conn, quien, cuando(dias, f"{9 + PROVEEDORES.index(prov) // 3:02d}:{10 + dias:02d}"), prov, lin,
                            ped, f"{prov[0]}-{4000 + 31 - dias}")
        if dias == 20 and prov == HUERTA:
            almacen.anotar_recepcion(conn, quien, cuando(dias, "10:40"), r["id"],
                                     "Una caja de tomate venía golpeada: el proveedor la descuenta")

    dias_mermas = {m[0]: m for m in MERMAS}
    for dias in range(28, 0, -1):
        pasa(dias)
        if dias in (28, 21, 14, 7, 1):
            for n in hay:
                hay[n] = float(redondo(n, hay[n]))
            almacen.contar(conn, per[equipo[dias // 7 % 3]], cuando(dias, "08:40"), [
                {"ingrediente_id": ids[n], "contado_d": int(hay[n])} for n in fmt])
        if dias % 7 == 6:
            for prov in PROVEEDORES:
                llega(dias, prov)
        elif dias % 7 == 3:
            llega(dias, MAR, CAMARA)
        if dias in dias_mermas:
            _x, motivo, ing, pl, cuanto = dias_mermas[dias]
            pid = None if pl is None else ids["@" + pl] if "@" + pl in ids else platos[pl]["id"]
            almacen.tirar(conn, per[equipo[dias % 3]], cuando(dias, "16:20"), motivo, _d(cuanto),
                          ids[ing] if ing else None, pid)
            for k, x in ({ids[ing]: _d(cuanto)} if ing else libro.gasto(pid, _d(cuanto))).items():
                hay[nombre[k]] = max(0.0, hay[nombre[k]] - float(x))
        if dias % 7 == 1:  # cada semana se trae el cierre del TPV, hasta anteayer
            _ventas(conn, per["Sara"], platos, vendido, dias, hoy, cuando)
    x = almacen.tirar(conn, per["Irene"], cuando(2, "22:10"), "caido", _d(90), ids["Jamón ibérico"])
    almacen.anular_merma(conn, per["Sara"], cuando(1, "12:00"), x, "Eran 9 gramos, no 90")
    # Lo de hace más de una semana ya se gastó; de lo último, quedan por mirar unas pocas partidas.
    ahora = cuando(1, "19:00")
    abiertas = 0
    for p in almacen.partidas(conn, cuando(0, "09:00")):
        if p["momento"][:10] > cuando(9, "00:00")[:10] and abiertas < 3:
            abiertas += 1
        else:
            almacen.cerrar_partida(conn, per["Marta"], ahora, p["id"])
    return [((MAR, [("Merluza", 5), ("Calamar", 4), ("Mejillones", 1)]), 0),
            ((CARNES, [("Solomillo de ternera", 4), ("Pollo de corral", 5)]), 1)]


def _turnos(conn: sqlite3.Connection, per: dict, ahora: datetime, rnd: random.Random) -> None:
    """Cuatro semanas fichadas, la de ahora a medias y la que viene sin publicar, con un descanso que no llega."""
    puesto = {p["nombre"]: p["id"] for p in turnos.puestos(conn)}
    barra = puesto["Barra"]
    for n, (pu, h, _dias, _tramos) in CUADRANTE.items():
        turnos.poner_ficha(conn, per[n], puesto[pu], h * 60, False)
    lunes = turnos.lunes(ahora.date().isoformat())
    for s in range(-4, 2):
        ini = lunes + timedelta(days=7 * s)
        hecho = min(ahora, datetime.combine(ini, ahora.time()) - timedelta(days=4)).isoformat()
        for n, (pu, _h, dias, tramos) in CUADRANTE.items():
            for d in dias:
                for a, b in tramos:
                    if (s, n, d, a) == (1, "Irene", 4, "20:00"):
                        b = "00:30"
                    turnos.poner_turno(conn, per["Sara"], hecho, per[n], (ini + timedelta(days=d)).isoformat(), a, b,
                                       barra if n == "Ana" and d == 6 else puesto[pu])
        if s < 1:
            turnos.publicar(conn, per["Sara"], hecho, ini.isoformat())
    olvido = None
    for n, (_pu, _h, dias, tramos) in CUADRANTE.items():
        for k in range(-28, 1):
            fecha = ahora.date() + timedelta(days=k)
            if fecha.weekday() not in dias:
                continue
            for i, (a, b) in enumerate(tramos):
                ent = datetime.fromisoformat(f"{fecha}T{a}") + timedelta(minutes=rnd.randint(-9, 6))
                sal = datetime.fromisoformat(f"{fecha}T{b}") + timedelta(minutes=rnd.randint(-2, 14))
                if ent > ahora or (k == 0 and n == "Sara" and ent + timedelta(hours=1) > ahora):
                    continue
                turnos.fichar(conn, per[n], ent.isoformat(), "entrada")
                if n == "Sara" and i == 0:
                    for tipo, m in (("pausa", 95), ("vuelta", 112)):
                        if ent + timedelta(minutes=m) <= ahora:
                            turnos.fichar(conn, per[n], (ent + timedelta(minutes=m)).isoformat(), tipo)
                if n == "Irene" and olvido is None and k >= -6 and k < 0 and i == 1:
                    olvido = fecha.isoformat()  # se fue sin fichar
                elif sal <= ahora:
                    turnos.fichar(conn, per[n], sal.isoformat(), "salida")
    manana = ahora.replace(hour=0, minute=5).isoformat()
    if olvido:
        turnos.pedir(conn, per["Irene"], manana, olvido, "Se me olvidó fichar al salir. Cerré a las 23:40 con Diego")
    for n, tras, motivo, conforme in (("Marta", 12, "Fichó tarde: estaba descargando el pescado", True),
                                      ("Ana", 5, "La tablet estaba sin batería al entrar", None)):
        f = conn.execute("SELECT id, momento FROM fichaje WHERE persona_id = ? AND tipo = 'entrada' AND momento < ?"
                         " ORDER BY momento DESC LIMIT 1", (per[n], (ahora - timedelta(days=tras)).isoformat())).fetchone()
        antes = datetime.fromisoformat(f["momento"])
        x = turnos.corregir(conn, per["Sara"], (antes + timedelta(hours=7)).isoformat(), motivo, fichaje_id=f["id"],
                            momento=(antes - timedelta(minutes=20)).isoformat())
        if conforme:
            turnos.responder(conn, per[n], (antes + timedelta(days=1)).isoformat(), x, True)


def _sala(conn: sqlite3.Connection, per: dict, platos: dict, ahora: datetime, rnd: random.Random) -> None:
    """Tres semanas de reservas. De las de hace más de una semana ya solo queda cuánta gente vino."""
    zonas, mesas = {}, {}
    t0 = (ahora - timedelta(days=30)).isoformat()
    for z, ms, juntas in SALA:
        zonas[z] = sala.guardar_zona(conn, t0, z)
        for n, p in ms:
            mesas[n] = sala.guardar_mesa(conn, t0, {"zona_id": zonas[z], "nombre": n, "plazas": p})
        conn.executemany("INSERT INTO sala_junta (mesa_a, mesa_b) VALUES (?, ?)", [(mesas[a], mesas[b]) for a, b in juntas])
    los = {n: sala.guardar_menu(conn, n, round(e * 100), [platos[p]["id"] for p in ps]) for n, e, ps in MENUS}
    serv = {s["nombre"]: s for s in sala.local(conn)["servicios"]}
    horas = {"Comida": ("13:30", "14:00", "14:30", "15:00"), "Cena": ("20:30", "21:00", "21:30", "22:00")}
    cuantas = 0

    def reserva(dias: int, turno: str, hora: str, personas: int, nombre: str, antes: int = 2, **mas) -> int:
        nonlocal cuantas
        cuantas += 1
        fecha = (ahora.date() + timedelta(days=dias)).isoformat()
        cuando = min(ahora - timedelta(hours=3), datetime.fromisoformat(f"{fecha}T12:00") - timedelta(days=antes))
        datos = {"fecha": fecha, "servicio_id": serv[turno]["id"], "hora": hora, "personas": personas, "nombre": nombre,
                 "telefono": f"6000004{cuantas % 100:02d}", **mas}
        if "mesas" not in datos and not datos.get("espera"):
            op = sala.proponer(conn, fecha, datos["servicio_id"], hora, personas, datos.get("zona_id"))
            datos["mesas"] = op[0]["mesas"] if op else []
        rid = sala.guardar(conn, per["Sara" if cuantas % 3 else "Ana"], cuando.isoformat(), datos)["id"]
        momento = datetime.fromisoformat(f"{fecha}T{hora}")
        if datos.get("espera"):
            return rid
        if dias <= 1 and cuantas % 4:
            t = min(cuando + timedelta(hours=2), ahora).isoformat()
            sala.avisar(conn, per["Sara"], t, rid)
            sala.mover(conn, per["Sara"], t, rid, "confirmada")
        if momento <= ahora:
            if dias < 0 and cuantas % 17 == 0:
                sala.mover(conn, per["Ana"], (momento + timedelta(minutes=40)).isoformat(), rid, "no_vino")
                return rid
            sala.mover(conn, per["Ana"], momento.isoformat(), rid, "sentada")
            fin = momento + timedelta(minutes=95)
            if fin <= ahora:
                sala.mover(conn, per["Ana"], fin.isoformat(), rid, "terminada")
        return rid

    for dias in range(-20, 6):
        finde = (ahora.date() + timedelta(days=dias)).weekday() >= 4
        if dias == 0:
            continue
        for turno in ("Comida", "Cena"):
            for _ in range(rnd.randint(3, 5) + (3 if finde else 0) if dias <= 1 else rnd.randint(1, 3)):
                reserva(dias, turno, rnd.choice(horas[turno]), rnd.choice((2, 2, 2, 3, 4, 4, 5, 6)),
                        rnd.choice(QUIEN_RESERVA), alergias=[rnd.choice((1, 7, 2))] if rnd.random() < 0.15 else [])
    grupo = reserva(0, "Comida", "14:00", 46, "Comida de empresa (inventada)", 12, menu_id=los["Menú de grupo"],
                    encargo=True, senal_cent=30000, zona_id=zonas["Salón"], alergias=[7],
                    mesas=[mesas[n] for n in ("S1", "S2", "S3", "S4")], nota="Una tarta aparte para las velas")
    sala.cobrar_senal(conn, per["Sara"], (ahora - timedelta(hours=2)).isoformat(), grupo)
    for turno, hora, n, nombre, mas in (
            ("Comida", "13:30", 2, "Carmen Navarro", {}), ("Comida", "14:00", 4, "Pablo Rueda", {"alergias": [2, 14]}),
            ("Comida", "14:00", 3, "Elena Vidal", {}), ("Comida", "14:30", 6, "Jorge Castaño", {"nota": "Trona"}),
            ("Comida", "14:30", 2, "Nuria Sanz", {"zona_id": zonas["Terraza"]}),
            ("Cena", "20:30", 2, "Tomás Prieto", {}), ("Cena", "21:00", 4, "Raquel Gil", {"alergias": [1]}),
            ("Cena", "21:00", 8, "Hugo Lamas", {"nota": "Cumpleaños"}), ("Cena", "21:30", 2, "Beatriz Oliva", {}),
            ("Cena", "21:30", 4, "Andrés Cobo", {"mesas": []}), ("Cena", "22:00", 2, "Silvia Marín", {"alergias": [8]}),
            ("Cena", "21:30", 6, "Óscar Peña", {"espera": True})):
        reserva(0, turno, hora, n, nombre, **mas)
    for plato in ("Croquetas de jamón", "Ensalada de la huerta"):
        cocina.guardar_testigo(conn, per["Marta"], (ahora - timedelta(minutes=25)).isoformat(), plato,
                               "Comida de empresa, 46 personas", 150, "nevera", grupo)
    sala.borrar_pasadas(conn, ahora.isoformat())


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
    en_camino = _almacen(conn, per, ids, platos, cuando, hoy, rnd)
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

    for prov, dias in en_camino:  # lo que tiene que llegar hoy y mañana
        lineas_p = [{"ingrediente_id": ids[n], "envases": e} for n, e in prov[1]]
        x = almacen.guardar_pedido(conn, per["Sara"], cuando(1, "17:30"), prov[0], lineas_p,
                                   (hoy + timedelta(days=dias)).isoformat())
        almacen.marcar_pedido(conn, per["Sara"], cuando(1, "17:34"), x)

    # El día de hoy, a medias: una cámara fuera de su límite sin medida todavía, otra sin apuntar y un caldo enfriando.
    def hace(minutos: int) -> str:
        return max(ahora - timedelta(minutes=minutos), ahora.replace(hour=0, minute=1)).isoformat()

    for pid, n, _h1, _h2, base in puntos[:5]:
        if n != "Cámara de verdura":
            cocina.apuntar(conn, per["Diego"], hace(95 - pid), pid, 1, _d(6.1 if n == "Cámara de pescado" else base))
    _turnos(conn, per, ahora, rnd)
    _sala(conn, per, platos, ahora, rnd)
    p = cocina.empezar(conn, per["Marta"], hace(70), "enfriar", "Caldo de cocido", _d(71))
    cocina.leer_proceso(conn, per["Marta"], hace(28), p, _d(24.5))
    cocina.limpiar(conn, per["Irene"], hace(40), zonas[1][0])
    conn.commit()
    return {"sector": "hosteleria", "dia": hoy.isoformat(), "citas": 0, "clientes": 0,
            "equipo": [(p["nombre"], p["rol"], p["pin"]) for p in EQUIPO], "platos": len(PLATOS)}
