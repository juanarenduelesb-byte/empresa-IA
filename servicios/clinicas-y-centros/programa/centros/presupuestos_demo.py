"""Demo de Presupuestos (perfil `autonomo`): una electricista inventada con sus tarifas y meses de presupuestos.

Todo es ficticio: el negocio, los clientes («ejemplo.invalid», teléfonos 600 000 2xx), las direcciones, el NIF y los
precios, que no salen de ninguna tarifa del mercado. No hay facturas ni cobros.
"""

from __future__ import annotations

import base64
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from . import agenda, banco_precios, clientes, perfiles
from . import presupuestos as pr
from . import presupuestos_firma as pf
from . import presupuestos_seguimiento as seg

NOMBRE = "Instalaciones Ejemplo (inventada)"
EQUIPO = [
    {"nombre": "Laura Méndez", "rol": "admin", "pin": "2580", "tiene_agenda": True},
    {"nombre": "Sara Pons", "rol": "recepcion", "pin": "3691", "tiene_agenda": False},
    {"nombre": "Diego Soler", "rol": "profesional", "pin": "7395", "tiene_agenda": True},
]
TARIFAS = [  # (grupo, descripción, unidad, precio sin IVA en céntimos): inventadas
    ("Averías", "Desplazamiento y diagnóstico de avería", "ud", 4000),
    ("Averías", "Hora de electricista", "h", 3500), ("Averías", "Hora de ayudante", "h", 2400),
    ("Averías", "Localizar y reparar un cortocircuito", "ud", 9500),
    ("Puntos", "Punto de luz sencillo con mecanismo", "ud", 4800),
    ("Puntos", "Punto de luz conmutado con dos mecanismos", "ud", 7200),
    ("Puntos", "Punto de luz de cruzamiento", "ud", 9800), ("Puntos", "Enchufe de 16 A con mecanismo", "ud", 4500),
    ("Puntos", "Enchufe de 25 A para cocina u horno", "ud", 6900),
    ("Puntos", "Enchufe doble con carga USB", "ud", 6200),
    ("Puntos", "Toma de televisión", "ud", 5400), ("Puntos", "Toma de red RJ45 categoría 6", "ud", 5900),
    ("Puntos", "Cambiar mecanismo existente", "ud", 1800), ("Puntos", "Timbre con pulsador", "ud", 6500),
    ("Cuadros", "Cuadro eléctrico de vivienda, 8 circuitos", "ud", 42000),
    ("Cuadros", "Cuadro eléctrico de vivienda, 12 circuitos", "ud", 58000),
    ("Cuadros", "Diferencial de 40 A", "ud", 8900), ("Cuadros", "Interruptor automático", "ud", 3200),
    ("Cuadros", "Protector contra sobretensiones", "ud", 14500), ("Cuadros", "Toma de tierra con pica", "ud", 21000),
    ("Líneas", "Línea de 1,5 mm² bajo tubo", "m", 420), ("Líneas", "Línea de 2,5 mm² bajo tubo", "m", 510),
    ("Líneas", "Línea de 6 mm² bajo tubo", "m", 890), ("Líneas", "Canaleta vista", "m", 650),
    ("Líneas", "Roza en ladrillo y tapado", "m", 1100), ("Líneas", "Cable de red categoría 6", "m", 280),
    ("Iluminación", "Montar lámpara del cliente", "ud", 2500), ("Iluminación", "Foco empotrado LED", "ud", 3400),
    ("Iluminación", "Tira LED con perfil", "m", 3800), ("Iluminación", "Luminaria estanca de garaje", "ud", 6400),
    ("Iluminación", "Luz de emergencia", "ud", 7100), ("Iluminación", "Detector de presencia", "ud", 5600),
    ("Iluminación", "Regulador de intensidad", "ud", 5200),
    ("Equipos", "Punto de recarga de coche, instalación", "ud", 69000),
    ("Equipos", "Punto de recarga de coche, equipo de 7,4 kW", "ud", 78000),
    ("Equipos", "Conectar termo eléctrico", "ud", 7800), ("Equipos", "Conectar placa de inducción", "ud", 6800),
    ("Equipos", "Videoportero de una vivienda", "ud", 34000), ("Equipos", "Termostato con wifi", "ud", 16500),
    ("Papeles", "Certificado de instalación eléctrica", "ud", 15000),
    ("Papeles", "Plano y etiquetado del cuadro", "ud", 6000),
]
CLIENTES = [  # (nombre, apellidos, empresa: nombre y NIF fiscal inventados, o None)
    ("Carmen", "Navarro Gil", None), ("Javier", "Ortega Soto", None), ("Lucía", "Serrano Vidal", None),
    ("Pablo", "Molina Rey", None), ("Elena", "Delgado Ramos", None), ("Hugo", "García Prieto", None),
    ("Marina", "Vidal Costa", None), ("Rocío", "Prieto Lara", None), ("Teresa", "Gil Moreno", None),
    ("Álvaro", "Rey Santos", None), ("Noelia", "Soto Campos", None), ("Raquel", "Lara Peña", None),
    ("Cafetería Inventada", None, ("Cafetería Inventada SL", "B22222222")),
    ("Comunidad Calle Ficticia 8", None, ("Comunidad de Propietarios Calle Ficticia 8", "H33333333")),
    ("Estudio Creativo Inventado", None, ("Estudio Creativo Inventado SL", "B11111111")),
    ("Academia de Ejemplo", None, ("Academia de Ejemplo SL", "B44444444")),
]
CONDICIONES = ("Materiales incluidos. No incluye albañilería ni pintura, salvo lo que se dice arriba.\n"
               "La mitad al empezar y el resto al terminar, por transferencia o tarjeta.\n"
               "Se empieza en los 15 días siguientes a aceptarlo.")
# (días atrás, cliente, título, contrato, líneas [(tarifa por el principio de su texto, cantidad, opcional)], qué pasó,
#  extras de la cabecera). `qué pasó`: borrador, espera, aceptado, o el motivo por el que se perdió.
CASOS = [
    (118, 0, "Cambiar el cuadro eléctrico", "fuera", [("Cuadro eléctrico de vivienda, 8", 1), ("Diferencial", 1),
     ("Certificado", 1)], "aceptado", {}),
    (110, 12, "Iluminación del salón de la cafetería", "empresa", [("Foco empotrado", 14), ("Regulador", 2),
     ("Luz de emergencia", 3)], "aceptado", {"descuento_bp": 500}),
    (103, 1, "Enchufes de la cocina", "fuera", [("Enchufe de 16 A", 6), ("Enchufe de 25 A", 1)], "precio", {}),
    (97, 2, "Punto de recarga en el garaje", "fuera", [("Punto de recarga de coche, instalación", 1),
     ("Punto de recarga de coche, equipo", 1), ("Línea de 6 mm²", 22)], "otro_proveedor", {}),
    (91, 13, "Luz del portal con detectores", "fuera", [("Detector", 5), ("Luminaria estanca", 5)], "aceptado", {}),
    (84, 3, "Avería: salta el diferencial", "urgente", [("Desplazamiento", 1), ("Localizar", 1)], "aceptado", {}),
    (77, 4, "Red por cable en el piso", "fuera", [("Toma de red", 6), ("Cable de red", 85)], "no_lo_hace", {}),
    (70, 14, "Electricidad del estudio nuevo", "empresa", [("Cuadro eléctrico de vivienda, 12", 1),
     ("Enchufe de 16 A", 18), ("Toma de red", 10), ("Foco empotrado", 12)], "aceptado", {"descuento_bp": 700}),
    (63, 5, "Lámparas del salón y del pasillo", "local", [("Montar lámpara", 5)], "aceptado", {}),
    (58, 6, "Instalación completa de un piso", "fuera", [("Cuadro eléctrico de vivienda, 12", 1),
     ("Punto de luz sencillo", 9), ("Punto de luz conmutado", 4), ("Enchufe de 16 A", 26), ("Roza", 60),
     ("Certificado", 1)], "precio", {}),
    (52, 7, "Placa de inducción y horno", "fuera", [("Conectar placa", 1), ("Enchufe de 25 A", 1)], "aceptado", {}),
    (46, 15, "Red y enchufes de dos aulas", "empresa", [("Toma de red", 12), ("Enchufe doble", 8),
     ("Canaleta", 40)], "plazo", {}),
    (41, 8, "Videoportero", "fuera", [("Videoportero", 1)], "sin_respuesta", {}),
    (36, 9, "Tira LED de la cocina", "distancia", [("Tira LED", 4), ("Regulador", 1, True)], "aceptado", {}),
    (34, 10, "Cambiar todos los mecanismos", "fuera", [("Cambiar mecanismo", 31)], "espera", {}),  # caducado
    (29, 13, "Luces de emergencia del garaje", "fuera", [("Luz de emergencia", 8), ("Luminaria estanca", 6)],
     "espera", {}),  # caduca mañana
    (25, 11, "Protección contra sobretensiones", "fuera", [("Protector", 1), ("Plano", 1, True)], "espera", {}),
    (19, 0, "Punto de recarga", "fuera", [("Punto de recarga de coche, instalación", 1),
     ("Punto de recarga de coche, equipo", 1), ("Protector", 1, True)], "espera", {}),
    (15, 12, "Terraza de la cafetería", "empresa", [("Luminaria estanca", 6), ("Línea de 2,5 mm²", 45),
     ("Tira LED", 12, True)], "espera", {"descuento_bp": 500, "validez_dias": 20}),
    (11, 2, "Termostato y termo", "fuera", [("Termostato", 1), ("Conectar termo", 1)], "aceptado", {}),
    (8, 14, "Mantenimiento del cuadro", "empresa", [("Hora de electricista", 3), ("Plano", 1)], "espera", {}),
    (6, 4, "Despacho en casa", "fuera", [("Enchufe doble", 3), ("Toma de red", 2), ("Punto de luz sencillo", 1)],
     "espera", {}),
    (3, 6, "Instalación del baño", "fuera", [("Punto de luz sencillo", 2), ("Enchufe de 16 A", 2),
     ("Foco empotrado", 4, True)], "espera", {}),
    (1, 15, "Carteles luminosos de la academia", "empresa", [("Hora de electricista", 5), ("Línea de 1,5 mm²", 18)],
     "borrador", {}),
    (0, 7, "Luz del jardín", None, [("Luminaria estanca", 4), ("Línea de 2,5 mm²", None)], "borrador", {}),
]


def _tarifa(conn: sqlite3.Connection, principio: str) -> int:
    return conn.execute("SELECT id FROM partida WHERE descripcion LIKE ? ORDER BY id", (principio + "%",)).fetchone()[0]


def crear(conn: sqlite3.Connection, ahora: datetime, sector: str = "autonomo") -> dict:
    ahora = ahora.replace(second=0, microsecond=0)
    hoy = ahora.date()
    equipo = [perfiles.PersonaAlta(**p) for p in EQUIPO]
    perfil = perfiles.iniciar_centro(conn, sector, NOMBRE, equipo, salas=["Furgoneta"])
    pr.guardar_datos(conn, NOMBRE, "00000000T", "Calle Inventada 12, bajo · 28000 Ciudad Demo", "600000200")
    pf.guardar_logo(conn, base64.b64encode((Path(__file__).parent / "demo_logo.jpg").read_bytes()).decode("ascii"),
                    ahora)
    titular, oficina, colaborador = (f["id"] for f in conn.execute("SELECT id FROM persona ORDER BY id"))
    inicio = ahora - timedelta(days=130)
    for i, (grupo, desc, unidad, precio) in enumerate(TARIFAS, start=1):
        banco_precios.crear(conn, {"codigo": f"T-{i:03d}", "capitulo": grupo, "descripcion": desc, "unidad": unidad,
                                   "precio_cent": precio}, momento=inicio, ejemplo=True)
    ids = []
    for i, (nombre, apellidos, empresa) in enumerate(CLIENTES, start=1):
        cid = clientes.crear_cliente(conn, nombre, apellidos, telefono=f"6000002{i:02d}",
                                     email=f"cliente{i}@ejemplo.invalid" if i % 4 else None,
                                     campos=perfil.campos_ficha)
        if empresa:
            conn.execute("UPDATE cliente SET fiscal_nombre = ?, fiscal_nif = ?, fiscal_direccion = ? WHERE id = ?",
                         (*empresa, f"Calle Ficticia {i} · 28000 Ciudad Demo", cid))
        ids.append(cid)
    hechos = [_caso(conn, ids, titular, oficina, ahora, caso) for caso in CASOS]
    _versiones(conn, hechos, oficina, ahora)
    _agenda(conn, ids, titular, colaborador, hoy)
    return {"sector": sector, "dia": hoy.isoformat(), "clientes": len(ids), "citas": conn.execute(
        "SELECT COUNT(*) FROM cita").fetchone()[0], "equipo": [(p["nombre"], p["rol"], p["pin"]) for p in EQUIPO]}


def _caso(conn, ids, titular, oficina, ahora, caso) -> int:
    dias, cliente, titulo, contrato, lineas, fin, extras = caso
    momento = ahora - timedelta(days=dias) if dias else ahora - timedelta(minutes=20)
    datos = {"titulo": titulo, "condiciones": CONDICIONES, **extras}
    if contrato:
        datos["contrato"] = contrato
    if contrato in ("fuera", "urgente"):
        datos["lugar"] = f"Calle Inventada {10 + cliente}, Ciudad Demo"
    pid = pr.crear(conn, ids[cliente], datos, titular, momento)
    for principio, cantidad, *opcional in lineas:
        pr.anadir_linea(conn, pid, {"partida_id": _tarifa(conn, principio), "opcional": bool(opcional),
                                    "cantidad_mil": cantidad * 1000 if cantidad else None}, momento)
    if fin == "borrador":
        return pid
    vid = pr.presentar(conn, pid, oficina, momento)
    seg.apuntar(conn, vid, oficina, "envio", "correo" if cliente % 3 == 0 else "whatsapp",
                momento=momento + timedelta(minutes=5))
    if dias in (41, 34, 29, 25):  # a estos ya se les ha recordado una vez
        seg.apuntar(conn, vid, oficina, "recordatorio", "telefono", momento=momento + timedelta(days=6))
    respuesta = momento + timedelta(days=min(6, max(dias - 1, 0)))
    if fin in pr.MOTIVOS:
        notas = {"precio": "Tenía otro 150 € más barato", "plazo": "Lo quería antes de las clases"}
        pr.rechazar(conn, vid, oficina, fin, notas.get(fin), respuesta)
    elif fin == "aceptado":
        from .demo import firma_demo

        quien = conn.execute("SELECT nombre, apellidos, fiscal_nif FROM cliente WHERE id = ?",
                             (ids[cliente],)).fetchone()
        empresa = quien["fiscal_nif"] is not None
        papel = dias in (91, 63)
        pf.aceptar(conn, vid, oficina, "Ana Inventada" if empresa else f"{quien['nombre']} {quien['apellidos']}",
                   medio="papel" if papel else "firma", fecha_papel=respuesta.date().isoformat() if papel else None,
                   firma_base64=None if papel else base64.b64encode(firma_demo(cliente)).decode("ascii"),
                   autorizado=empresa, opcionales=[2] if contrato == "distancia" else [],
                   empezar_antes=dias % 2 == 0 if contrato in pr.DESISTIMIENTO else None, momento=respuesta)
        if dias == 52:  # una se echa atrás dentro de sus 14 días
            pf.anular(conn, vid, oficina, "desistimiento", nota="Se cambia de casa",
                      momento=respuesta + timedelta(days=4))
    return pid


def _versiones(conn, hechos, oficina, ahora) -> None:
    """La terraza de la cafetería se negocia: segunda versión con más línea y mejor descuento."""
    pid = hechos[18]
    momento = ahora - timedelta(days=9)
    linea = pr.ver(conn, pid)["lineas"][1]["id"]
    pr.cambiar_linea(conn, linea, {"cantidad_mil": 60000}, momento=momento)
    pr.cambiar(conn, pid, {"descuento_bp": 1000}, momento)
    vid = pr.presentar(conn, pid, oficina, momento)
    seg.apuntar(conn, vid, oficina, "envio", "whatsapp", momento=momento + timedelta(minutes=5))
    seg.apuntar(conn, vid, oficina, "nota", texto="Quiere consultarlo con su socia antes de fin de año",
                momento=momento + timedelta(days=2))


def _agenda(conn, ids, titular, colaborador, hoy: date) -> None:
    servicios = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM servicio")}
    planes = [("Visita para presupuestar", titular, 7, "10:00"), ("Trabajo de medio día", colaborador, 2, "09:30"),
              ("Visita para presupuestar", titular, 9, "12:00"), ("Repaso y entrega", titular, 0, "17:00"),
              ("Trabajo de medio día", colaborador, 13, "16:00")]
    dia, puestas = hoy, 0
    while puestas < 3:  # hoy (si se abre) y los días siguientes que se abre
        if agenda.tramos_del_dia(conn, dia, None):
            for nombre, persona, cliente, hora in planes[: 5 - puestas]:
                hueco = agenda.primer_hueco(conn, servicios[nombre], f"{dia.isoformat()}T{hora}", persona_id=persona)
                if hueco and hueco.inicio[:10] == dia.isoformat():
                    agenda.crear_cita(conn, ids[(cliente + 3 * puestas) % len(ids)], persona, servicios[nombre],
                                      hueco.inicio)
            puestas += 1
        dia += timedelta(days=1)
