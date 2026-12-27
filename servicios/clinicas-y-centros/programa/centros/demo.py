"""Centro inventado para enseñar el programa (`python -m centros --demo`). Todo es ficticio.

Los PIN de la demo se imprimen en la consola al arrancar: no son secretos porque la base de la demo es de
usar y tirar y solo lleva datos inventados.
"""

from __future__ import annotations

import sqlite3
import struct
import zlib
from datetime import date, datetime, timedelta
from pathlib import Path

from . import agenda, perfiles
from .clientes import crear_cliente

EQUIPO_DEMO = [
    {"nombre": "Admin Demo", "rol": "admin", "pin": "2580", "tiene_agenda": False},
    {"nombre": "Recepción Demo", "rol": "recepcion", "pin": "3691", "tiene_agenda": False},
    {"nombre": "Profesional Uno", "rol": "profesional", "pin": "4826", "comision_servicios_bp": 1000},
    {"nombre": "Profesional Dos", "rol": "profesional", "pin": "7395", "comision_servicios_bp": 1000},
]

CLIENTES_DEMO = [
    ("Cliente", "Inventado Uno", "600000001"),
    ("Cliente", "Inventado Dos", "600000002"),
    ("Cliente", "Inventado Tres", "600000003"),
    ("Cliente", "Inventado Cuatro", "600000004"),
    ("Cliente", "Inventado Cinco", "600000005"),
]

# Cuánto sale cada servicio en la agenda de la demo (1 si no se dice), para que se parezca a un centro de verdad:
# en fisio casi todo son sesiones; suelo pélvico y punción seca, menos.
PESOS_DEMO = {"fisio": {"Sesión de fisioterapia": 8, "Revisión": 3, "Fisioterapia deportiva": 2, "Punción seca": 2},
              "psicologia": {"Sesión de seguimiento": 8, "Sesión online": 3, "Primera consulta": 2,
                             "Terapia de pareja": 2},
              "nutricion": {"Revisión": 8, "Revisión con plan nuevo": 3, "Primera consulta": 2,
                            "Medición de composición corporal": 2, "Consulta online": 2},
              # Veterinaria: sobre todo consultas y vacunas; alguna cirugía en el quirófano (VE3).
              "veterinaria": {"Consulta": 8, "Vacunación": 5, "Revisión": 4, "Desparasitación": 2,
                              "Implantación de chip": 1, "Consulta de urgencia": 1, "Esterilización": .6,
                              "Cirugía menor": .6, "Limpieza dental con anestesia": .5},
              # Taller (T1): sobre todo aceite, revisiones y frenos; distribución y embrague, pocos.
              "taller": {"Cambio de aceite y filtro": 6, "Revisión de mantenimiento": 4,
                         "Cambio de pastillas de freno (un eje)": 3, "Diagnosis con máquina": 3,
                         "Cambio de cuatro neumáticos con equilibrado": 2, "Revisión antes de la ITV": 2,
                         "Cambio de kit de distribución": .5, "Cambio de embrague": .4}}

NOMBRES_DEMO = {
    "peluqueria": "Peluquería Demo (inventada)",
    "estetica": "Centro de Estética Demo (inventado)",
    "dental": "Clínica Dental Demo (inventada)",
    "fisio": "Clínica de Fisioterapia Demo (inventada)",
    "psicologia": "Centro de Psicología Demo (inventado)",
    "nutricion": "Consulta de Nutrición Demo (inventada)",
    "veterinaria": "Clínica Veterinaria Demo (inventada)",
    "fit": "Estudio Fit Demo (inventado)",
    "taller": "Talleres Ejemplo (inventado)",
    "reformas": "Reformas Ejemplo (inventada)",
    "alojamientos": "Apartamentos Ejemplo (inventados)",
    "concesionario": "Coches Ejemplo (inventada)",
}


def siguiente_dia_abierto(conn: sqlite3.Connection, desde: date) -> date:
    for d in range(8):
        dia = desde + timedelta(days=d)
        if agenda.tramos_del_dia(conn, dia):
            return dia
    return desde


def crear_demo(conn: sqlite3.Connection, sector: str = "peluqueria", hoy: date | None = None) -> dict:
    """Da de alta el centro de la demo con equipo, clientes, stock y unas citas. Devuelve un resumen."""
    hoy = hoy or datetime.now().date()
    equipo = [perfiles.PersonaAlta(**p) for p in EQUIPO_DEMO]
    perfil = perfiles.iniciar_centro(conn, sector, NOMBRES_DEMO.get(sector, f"Centro demo ({sector})"), equipo)
    conn.execute("UPDATE producto SET stock = 10")
    clientes = [crear_cliente(conn, n, a, telefono=t) for n, a, t in CLIENTES_DEMO]
    profesionales = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    salas = [f["id"] for f in conn.execute("SELECT id FROM sala ORDER BY id")]
    servicios = [f["id"] for f in conn.execute("SELECT id FROM servicio ORDER BY id")]
    dia = siguiente_dia_abierto(conn, hoy)
    citas = 0
    for i, (hora, prof, sala) in enumerate([("10:00", 0, 0), ("10:00", 1, 1), ("11:30", 0, 0), ("12:00", 1, 1)]):
        hueco = agenda.primer_hueco(conn, servicios[i % len(servicios)], f"{dia.isoformat()}T{hora}",
                                    persona_id=profesionales[prof], sala_id=salas[sala % len(salas)])
        if hueco:
            agenda.crear_cita(conn, clientes[i], hueco.persona_id, servicios[i % len(servicios)], hueco.inicio,
                              sala_id=hueco.sala_id)
            citas += 1
    return {"sector": perfil.sector, "dia": dia.isoformat(), "citas": citas, "clientes": len(clientes),
            "equipo": [(p["nombre"], p["rol"], p["pin"]) for p in EQUIPO_DEMO]}


# --- Demo completa: varias semanas de actividad inventada para enseñar el programa ---

EQUIPO_COMPLETO = [
    {"nombre": "Laura Méndez", "rol": "admin", "pin": "2580", "tiene_agenda": False},
    {"nombre": "Sara Pons", "rol": "recepcion", "pin": "3691", "tiene_agenda": False},
    {"nombre": "Marta Ruiz", "rol": "profesional", "pin": "4826", "comision_servicios_bp": 1000,
     "comision_productos_bp": 500},
    {"nombre": "Diego Soler", "rol": "profesional", "pin": "7395", "comision_servicios_bp": 1000,
     "comision_productos_bp": 500},
    {"nombre": "Irene Calvo", "rol": "profesional", "pin": "5162", "comision_servicios_bp": 1200,
     "comision_productos_bp": 500},
]

NOMBRES = ["Lucía", "Carmen", "Ana", "Elena", "Paula", "Sofía", "Julia", "Alba", "Nerea", "Claudia", "Andrea",
           "Marina", "Laia", "Noelia", "Raquel", "Pilar", "Teresa", "Rocío", "Javier", "Pablo", "Álvaro", "Hugo",
           "Daniel", "Sergio", "Iván", "Rubén", "Marcos", "Adrián"]
APELLIDOS = ["García Prieto", "Navarro Gil", "Serrano Vidal", "Molina Rey", "Ortega Soto", "Delgado Ramos",
             "Castro León", "Iglesias Peña", "Rubio Marín", "Vega Cano", "Fuentes Mora", "Herrera Sanz",
             "Romero Lago", "Blanco Pardo", "Cabrera Luna", "Campos Rivas", "Lorenzo Quintana", "Paredes Caro"]
FICHA_EJEMPLO = {
    "peluqueria": [{"tipo_cabello": "Fino y liso"}, {"tipo_cabello": "Grueso y ondulado"},
                   {"tipo_cabello": "Rizado", "alergia_tinte": "Picor leve con tintes con amoniaco"}],
    "estetica": [{"tipo_piel": "Mixta", "fototipo": "III"}, {"tipo_piel": "Normal", "fototipo": "II"},
                 {"tipo_piel": "Grasa", "fototipo": "IV", "medicacion": "Ninguna"},
                 {"tipo_piel": "Seca y sensible", "fototipo": "II", "alergias": "Látex"},
                 {"tipo_piel": "Mixta", "fototipo": "III",
                  "contraindicaciones": "Tatuaje en la pierna izquierda: no pasar el láser por encima"},
                 {"tipo_piel": "Sensible", "fototipo": "II",
                  "contraindicaciones": "Rojeces tras el último peeling: valorar antes de repetir"}],
    "dental": [{"alergias": "Ninguna conocida", "anticoagulantes": False}, {"anticoagulantes": False},
               {"alergias": "Penicilina", "anticoagulantes": False},
               {"anticoagulantes": True, "medicacion": "Anticoagulante oral (dato inventado)"},
               {"alergias": "Látex", "anticoagulantes": False}, {"anticoagulantes": False, "medicacion": "Ninguna"}],
    "psicologia": [{"ocupacion": "Enfermera", "contacto_preferido": "WhatsApp"},
                   {"ocupacion": "Estudiante", "derivado_por": "Su médico de cabecera"},
                   {"ocupacion": "Autónomo", "contacto_preferido": "Correo"},
                   {"contacto_preferido": "Solo en consulta"}, {"ocupacion": "Opositora", "derivado_por": "Una amiga"}],
    "nutricion": [{"tipo_alimentacion": "Sin restricciones", "actividad_fisica": "Camina 30 minutos al día"},
                  {"tipo_alimentacion": "Vegetariana", "actividad_fisica": "Yoga dos días"},
                  {"tipo_alimentacion": "Sin restricciones", "derivado_por": "Su médico de cabecera"},
                  {"actividad_fisica": "Gimnasio tres días", "tipo_alimentacion": "Sin restricciones"},
                  {"tipo_alimentacion": "Sin gluten", "derivado_por": "Una amiga"}],
    "fisio": [{"profesion": "Administrativa", "lateralidad": "Diestro"},
              {"profesion": "Repartidor", "deporte": "Pádel"},
              {"profesion": "Profesora", "deporte": "Correr", "lateralidad": "Zurdo"},
              {"profesion": "Programador", "derivado_por": "Su médico de cabecera"},
              {"deporte": "Fútbol", "lateralidad": "Diestro"}, {"profesion": "Jubilada", "derivado_por": "Una amiga"}],
    "taller": [{"contacto_preferido": "WhatsApp", "como_nos_conocio": "Recomendación"},
               {"contacto_preferido": "Llamada"}, {"contacto_preferido": "Correo", "como_nos_conocio": "Internet"},
               {"contacto_preferido": "Llamada", "empresa_flota": "Reparto Inventado SL"},
               {"como_nos_conocio": "Aseguradora"}],
    "reformas": [{"contacto_preferido": "WhatsApp", "como_nos_conocio": "Recomendación"},
                 {"contacto_preferido": "Llamada", "como_nos_conocio": "Obra cercana"},
                 {"contacto_preferido": "Correo", "como_nos_conocio": "Internet"},
                 {"como_nos_conocio": "Administrador de fincas", "administrador_fincas": "Fincas Inventadas SL"}],
}
FORMULAS_EJEMPLO = [("Marca A (inventada)", "6.1", "20 vol", "1:1,5", 35, "raíz", "Cobertura total de canas"),
                    ("Marca A (inventada)", "7.3", "10 vol", "1:2", 30, "medios y puntas", "Reflejo dorado suave"),
                    ("Marca B (inventada)", "5.0", "30 vol", "1:1", 40, "raíz", "Muy buen resultado")]

AJUSTES_FORMULA = [  # (tono, minutos) -> (tono, minutos, resultado); todo inventado
    lambda t, m: (t, m + 5, "Más tiempo: la raíz cogía menos"),
    lambda t, m: (t.split(".")[0] + ".13", m, "Un punto más cálido, como pidió"),
    lambda t, m: (t, max(m - 5, 15), "Algo menos de tiempo: quedó perfecto"),
]


def crear_demo_completa(conn: sqlite3.Connection, sector: str = "peluqueria", ahora: datetime | None = None,
                        semilla: int = 7, carpeta_archivos: Path | None = None) -> dict:
    """Centro inventado con tres semanas de citas cobradas, el día de hoy en marcha y la semana que viene.

    Todo es ficticio (nombres de una lista, teléfonos 600 000 1xx). Sirve para que la demo se vea como un
    centro de verdad: agenda llena, clientes con historial, caja con tickets, bonos, fórmulas y stock bajo.
    """
    import random

    if sector in ("autonomo", "gestion"):  # B1 (D-057): sin caja; su demo son meses de presupuestos
        from . import presupuestos_demo

        r = presupuestos_demo.crear(conn, ahora or datetime.now(), sector)
        if sector == "gestion":  # GT4: además, facturas, cobros, gastos y pagos
            from . import gestion_demo

            gestion_demo.completar(conn, ahora or datetime.now(), carpeta_archivos)
        return r
    if sector == "facturas":  # E3: sin citas ni caja; su demo son tres meses de gastos y la bandeja
        from . import facturas_demo

        return facturas_demo.crear(conn, ahora or datetime.now(), carpeta_archivos)
    if sector == "hosteleria":  # HP3: sin citas ni caja; su demo son la carta y un mes de cocina
        from . import hosteleria_demo

        return hosteleria_demo.crear(conn, ahora or datetime.now())
    from . import bonos as _bonos  # noqa: F401  (los bonos se venden con la caja)
    from . import caja, formulas

    rnd = random.Random(semilla)
    ahora = (ahora or datetime.now()).replace(second=0, microsecond=0)
    equipo = [perfiles.PersonaAlta(**p) for p in EQUIPO_COMPLETO]
    perfil = perfiles.iniciar_centro(conn, sector, NOMBRES_DEMO.get(sector, f"Centro demo ({sector})"), equipo)
    conn.execute("UPDATE producto SET stock = 60")
    primer_producto = conn.execute("SELECT id FROM producto ORDER BY id").fetchone()
    if primer_producto:
        conn.execute("UPDATE producto SET stock = 1 WHERE id = ?", (primer_producto["id"],))
    conn.commit()

    from . import gestion

    # Horario propio: la tercera profesional solo trabaja por la mañana (se ve en la agenda y en Gestión).
    ultima = conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id DESC").fetchone()
    if ultima and conn.execute("SELECT COUNT(*) FROM persona WHERE tiene_agenda = 1").fetchone()[0] >= 3:
        mananas = [t for t in gestion.horario_centro(conn) if t["abre"] < "14:00"]
        gestion.guardar_horario_persona(conn, ultima["id"],
                                        [{**t, "cierra": min(t["cierra"], "14:00")} for t in mananas])

    hoy = ahora.date()
    clientes = []
    sin_barba = set()
    vistos = set()
    while len(clientes) < 48:
        n, a = rnd.choice(NOMBRES), rnd.choice(APELLIDOS)
        if (n, a) in vistos:
            continue
        vistos.add((n, a))
        i = len(clientes) + 1
        nac = date(rnd.randint(1958, 2004), rnd.randint(1, 12), rnd.randint(1, 28))
        if i in (3, 17):  # dos cumpleaños hoy
            try:
                nac = nac.replace(month=hoy.month, day=hoy.day)
            except ValueError:  # 29 de febrero en un año que no es bisiesto
                pass
        ficha = rnd.choice(FICHA_EJEMPLO.get(sector, [{}]))
        clientes.append(crear_cliente(
            conn, n, a, telefono=f"6000001{i:02d}",
            email=f"cliente{i}@ejemplo.invalid" if i % 3 else None,
            fecha_nacimiento=nac.isoformat(), acepta_comunicaciones=i % 5 != 0,
            avisos="Prefiere que la llamen por la tarde" if i == 9 else None,
            ficha=ficha or None, campos=perfil.campos_ficha,
        ))
        if n in NOMBRES[:NOMBRES.index("Javier")]:  # nombres de mujer: nadie les arregla la barba en la demo
            sin_barba.add(clientes[-1])
    profesionales = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    servicios = [dict(f) for f in conn.execute(
        "SELECT id, nombre, duracion_min, precio_cent, consentimiento FROM servicio WHERE solo_caja = 0 ORDER BY id")]
    productos = [f["id"] for f in conn.execute("SELECT id FROM producto WHERE stock > 1 ORDER BY id")]
    recepcion = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion'").fetchone()["id"]
    cortos = [s for s in servicios if s["duracion_min"] <= 60] or servicios

    un_dia = bool({"historia_clinica", "odontograma", "animales", "vehiculos"} & set(perfil.modulos))
    # En la peluquería, tampoco en lo ya pasado ni hoy, que es el día que se enseña (R2). La semana que viene se deja
    # como estaba: de ella salen la lista de espera y las citas que nombran los guiones y el Recepcionista.
    pasado_un_dia = "formula_color" in perfil.modulos
    # Alojamientos (A11, F3 de la auditoría A10): sin las citas, tickets, bonos ni lista de espera de un centro, que
    # contradecían las reservas (entregas de llaves por la mañana a quien no llega hoy, limpiezas repetidas fuera de su
    # módulo, cobros en caja). Su agenda la deja `alojamientos_demo.crear`, a partir de las llegadas de verdad.
    # Concesionario (K1), igual: ni tickets ni bonos; las visitas de su agenda las pone `coches_demo.crear`.
    aloja = bool({"reservas", "coches"} & set(perfil.modulos))
    if "clases" in perfil.modulos:  # fit: el horario de clases va antes, para que los entrenamientos no lo pisen
        _demo_fit_horario(conn, ahora)

    def llenar_dia(dia: date, por_persona: int) -> list[int]:
        hechas = []
        if aloja:
            return hechas
        for prof in profesionales:
            desde = f"{dia.isoformat()}T09:00"
            for _ in range(por_persona):
                grupo = cortos if rnd.random() < .8 else servicios
                pesos = PESOS_DEMO.get(sector)
                s = rnd.choices(grupo, [pesos.get(x["nombre"], 1) for x in grupo])[0] if pesos else rnd.choice(grupo)
                hueco = agenda.primer_hueco(conn, s["id"], desde, persona_id=prof, dias=1)
                if not hueco or hueco.inicio[:10] != dia.isoformat():
                    break
                # Nadie está en dos sitios a la vez (D6): el cliente se elige entre los que no tienen otra cita
                # a esa hora con otra persona del equipo; en clínicas, ni otra ese mismo día (un paciente no va a
                # tres sesiones de psicología en una mañana). Se pasa al siguiente de la lista sin tirar otra vez
                # los dados, para que el resto de la demo salga igual.
                desde_c, hasta_c = (dia.isoformat(), f"{dia.isoformat()}T24") if (
                    un_dia or pasado_un_dia and dia <= hoy) else (hueco.inicio, hueco.fin)
                elegido = clientes.index(rnd.choice(clientes))
                for k in range(len(clientes)):
                    cliente = clientes[(elegido + k) % len(clientes)]
                    if s["nombre"] == "Arreglo de barba" and cliente in sin_barba:
                        continue
                    if not conn.execute("SELECT 1 FROM cita WHERE cliente_id = ? AND estado != 'anulada'"
                                        " AND inicio < ? AND fin > ?", (cliente, hasta_c, desde_c)).fetchone():
                        break
                cita = agenda.crear_cita(conn, cliente, prof, s["id"], hueco.inicio, sala_id=hueco.sala_id)
                hechas.append(cita)
                salto = rnd.choice([0, 0, 15, 30])
                fin = datetime.fromisoformat(hueco.fin) + timedelta(minutes=salto)
                desde = fin.strftime("%Y-%m-%dT%H:%M")
        return hechas

    def cobrar_cita(cita_id: int) -> None:
        c = conn.execute("SELECT * FROM cita WHERE id = ?", (cita_id,)).fetchone()
        s = next(x for x in servicios if x["id"] == c["servicio_id"])
        lineas = [caja.Linea("servicio", s["id"], persona_id=c["persona_id"], cita_id=cita_id)]
        total = s["precio_cent"]
        if productos and rnd.random() < .12:
            pid = rnd.choice(productos)
            lineas.append(caja.Linea("producto", pid, persona_id=c["persona_id"]))
            total += conn.execute("SELECT precio_cent FROM producto WHERE id = ?", (pid,)).fetchone()["precio_cent"]
        forma = rnd.choices(["tarjeta", "efectivo", "bizum"], [6, 3, 2])[0]
        pagos = [caja.Pago(forma, total)] if total else []
        caja.cobrar(conn, c["fin"], recepcion, lineas, pagos, cliente_id=c["cliente_id"])

    # Tres semanas atrás: todo atendido y cobrado, con algún «no vino».
    citas_total = 0
    visita_sin_cobrar = False
    for d in range(21, 0, -1):
        dia = hoy - timedelta(days=d)
        if not agenda.tramos_del_dia(conn, dia):
            continue
        for cid in llenar_dia(dia, rnd.randint(4, 6)):
            citas_total += 1
            if rnd.random() < .05:
                agenda.marcar_no_vino(conn, cid)
            elif d <= 3 and not visita_sin_cobrar:  # una visita reciente se quedó sin cobrar («te lo apunto»)
                agenda.marcar_llegada(conn, cid, conn.execute("SELECT inicio FROM cita WHERE id = ?",
                                                              (cid,)).fetchone()["inicio"])
                visita_sin_cobrar = True
            else:
                cobrar_cita(cid)

    # Hoy (o el siguiente día abierto): lo pasado, atendido; lo que está en curso, con la llegada marcada.
    dia_hoy = siguiente_dia_abierto(conn, hoy)
    citas_hoy = llenar_dia(dia_hoy, 6)
    citas_total += len(citas_hoy)
    llegada_sin_cobrar = False
    for cid in citas_hoy:
        c = conn.execute("SELECT * FROM cita WHERE id = ?", (cid,)).fetchone()
        ini, fin = datetime.fromisoformat(c["inicio"]), datetime.fromisoformat(c["fin"])
        if dia_hoy != hoy:
            continue
        if fin <= ahora:
            if not llegada_sin_cobrar:
                agenda.marcar_llegada(conn, cid, c["inicio"])
                llegada_sin_cobrar = True
            elif rnd.random() < .08:
                agenda.marcar_no_vino(conn, cid)
            else:
                cobrar_cita(cid)
        elif ini <= ahora:
            agenda.marcar_llegada(conn, cid, c["inicio"])

    # Días cerrados de ejemplo: vacaciones de un profesional la semana que viene y un festivo más adelante.
    admin = conn.execute("SELECT id FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()["id"]
    vacaciones = dia_hoy + timedelta(days=8)
    gestion.anadir_festivo(conn, vacaciones.isoformat(), (vacaciones + timedelta(days=2)).isoformat(), "Vacaciones",
                           admin, persona_id=profesionales[1])
    gestion.anadir_festivo(conn, (dia_hoy + timedelta(days=15)).isoformat(), None, "Fiesta local", admin)

    # La semana que viene, con la agenda a medio llenar.
    for d in range(1, 11):
        dia = dia_hoy + timedelta(days=d)
        if agenda.tramos_del_dia(conn, dia):
            citas_total += len(llenar_dia(dia, rnd.randint(2, 4)))

    # Lista de espera (C2): tres clientes que querían venir antes de lo que había, apuntados hace unos días.
    from . import espera

    con_cita = {f["cliente_id"] for f in conn.execute("SELECT DISTINCT cliente_id FROM cita WHERE inicio >= ?",
                                                      (agenda.a_texto(ahora),))}
    libres = [] if aloja else [cl for cl in clientes if cl not in con_cita][:3]
    activos = [x for x in servicios if x["precio_cent"] > 0] or servicios  # reformas: las visitas no se cobran
    deseos = [(profesionales[0], "manana", "Prefiere a primera hora"), (None, "cualquiera", None),
              (None, "tarde", "Sale de trabajar a las 17:00")]
    for k, (cl, (persona, franja, nota)) in enumerate(zip(libres, deseos, strict=False)):
        espera.apuntar(conn, cl, activos[k % len(activos)]["id"], recepcion, dia_hoy.isoformat(),
                       hasta=(dia_hoy + timedelta(days=14)).isoformat() if k == 0 else None, persona_id=persona,
                       franja=franja, nota=nota, momento=(ahora - timedelta(days=3 - k, hours=2)).isoformat(
                           timespec="seconds"))

    # Confirmaciones apuntadas por recepción: casi todo lo de hoy y mañana, menos lo de más adelante.
    rnd_conf = random.Random(semilla + 1)
    for c in conn.execute("SELECT id, inicio FROM cita WHERE estado = 'pendiente' AND llego_en IS NULL"
                          " AND inicio >= ? ORDER BY id", (agenda.a_texto(ahora),)).fetchall():
        dias_falta = (date.fromisoformat(c["inicio"][:10]) - hoy).days
        if rnd_conf.random() < (.8 if dias_falta <= 1 else .45 if dias_falta <= 4 else .15):
            agenda.marcar_confirmada(conn, c["id"], (ahora - timedelta(hours=rnd_conf.randint(2, 30))).strftime(
                "%Y-%m-%dT%H:%M"))

    # Bonos vendidos y fórmulas de color (peluquería).
    # En estética, el bono típico es el de fotodepilación (seis sesiones al precio de cinco); si no, el primero.
    # En fisio, el de sesiones de fisioterapia.
    servicio_bono = next((x for x in servicios if x["consentimiento"] == "Fotodepilación"
                          or x["nombre"] in ("Sesión de fisioterapia", "Sesión de seguimiento", "Revisión")),
                         next((x for x in servicios if x["precio_cent"] > 0), servicios[0]))
    # Un taller no vende bonos, ni una empresa de reformas (sus visitas no se cobran).
    for cl in clientes[:4] if not {"ordenes", "obras", "reservas", "coches"} & set(perfil.modulos) else []:
        caja.cobrar(conn, (ahora - timedelta(days=10)).strftime("%Y-%m-%dT10:00"), recepcion,
                    [caja.Linea("bono", servicio_bono["id"], sesiones=5,
                                precio_unit_cent=servicio_bono["precio_cent"] * 4)],
                    [caja.Pago("tarjeta", servicio_bono["precio_cent"] * 4)], cliente_id=cl)
    if aloja:  # A11 (F3): solo los datos fiscales; las facturas son las de las estancias (A9), no tickets
        from . import facturacion

        facturacion.datos_emisor(conn, *EMISOR_DEMO)
        for cl, (nombre, nif, direccion) in zip(clientes[4:6], FISCALES_DEMO, strict=True):
            conn.execute("UPDATE cliente SET fiscal_nombre = ?, fiscal_nif = ?, fiscal_direccion = ? WHERE id = ?",
                         (nombre, nif, direccion, cl))
    elif "obras" not in perfil.modulos:  # reformas: sus facturas son las de las certificaciones (R3), no tickets
        _demo_caja(conn, rnd, ahora, clientes, recepcion, servicio_bono["id"], productos,
                   facturas_de_tickets="ordenes" not in perfil.modulos)
    if "formula_color" in perfil.modulos:
        for i, cl in enumerate(clientes[:16]):
            for k in range(1 + i % 3):
                # Cada clienta repite su fórmula con algún ajuste de una visita a otra, como en un salón de verdad.
                m, t, o, pr, mi, z, r = FORMULAS_EJEMPLO[i % len(FORMULAS_EJEMPLO)]
                if k:
                    t, mi, r = AJUSTES_FORMULA[(i + k) % len(AJUSTES_FORMULA)](t, mi)
                formulas.registrar(conn, cl, profesionales[i % len(profesionales)], m, t,
                                   fecha=(hoy - timedelta(days=60 - 20 * k)).isoformat(), zona=z, oxidante=o,
                                   proporcion=pr, tiempo_min=mi, resultado=r)
    if "notas_confidenciales" in perfil.modulos:
        _demo_psicologia(conn, rnd, ahora, perfil.sector)
    elif "mediciones" in perfil.modulos:
        _demo_nutricion(conn, rnd, ahora, perfil.sector)
    elif "historia_clinica" in perfil.modulos:
        _demo_fisio(conn, rnd, ahora, profesionales, perfil.sector, carpeta_archivos)
    elif "notas_sesion" in perfil.modulos:
        _demo_estetica(conn, rnd, ahora, profesionales, carpeta_archivos)
    if "animales" in perfil.modulos:
        _demo_veterinaria(conn, rnd, ahora)
    if "vehiculos" in perfil.modulos:
        _demo_taller(conn, rnd, ahora, perfil, carpeta_archivos)
    if "obras" in perfil.modulos:
        _demo_reformas(conn, ahora, clientes, carpeta_archivos)
    if "reservas" in perfil.modulos:  # alojamientos (A4, AP3; perfil activo desde A1, 16/12)
        from . import alojamientos_demo

        alojamientos_demo.crear(conn, ahora, clientes)
    if "coches" in perfil.modulos:  # concesionario (K1)
        from . import coches_demo

        coches_demo.crear(conn, ahora, clientes)
    if "odontograma" in perfil.modulos:
        _demo_dental(conn, rnd, ahora, profesionales, carpeta_archivos)
    socio_demo = _demo_fit(conn, rnd, ahora, clientes) if "clases" in perfil.modulos else None
    if "cuotas" in perfil.modulos:
        _demo_cuotas(conn, rnd, ahora, clientes)
    _demo_gastos(conn, ahora, carpeta_archivos)
    if "avisos" in perfil.modulos:  # avisos encendidos, con enlace de reseña y correo del centro inventados
        from . import avisos, correo

        for tipo in ("recordatorio", "cumpleanos", "sin_venir", "sin_cobrar"):
            avisos.cambiar_config(conn, tipo, activo=True)
        if "revisiones" in perfil.modulos:
            avisos.cambiar_config(conn, "revision", activo=True)
        if "obras" in perfil.modulos:  # R5: certificaciones sin cobrar
            avisos.cambiar_config(conn, "obra_sin_cobrar", activo=True)
        avisos.cambiar_config(conn, "resena", activo=True, enlace=ENLACE_RESENA_DEMO)
        avisos.cambiar_config(conn, "recordatorio", por_correo=True)
        correo.cambiar_remitente(conn, CORREO_DEMO)
    conn.commit()
    return {"sector": perfil.sector, "dia": dia_hoy.isoformat(), "citas": citas_total, "clientes": len(clientes),
            "equipo": [(p["nombre"], p["rol"], p["pin"]) for p in EQUIPO_COMPLETO], "socio_demo": socio_demo}


# Reformas (R1, RE8): banco de precios inventado. (capítulo, código, descripción, unidad, mano de obra, material,
# maquinaria, subcontrata) en euros sin IVA; None = sin descompuesto (solo el precio, en la columna de material
# no: en `PRECIO_SIN_DESCOMPUESTO`). Precios de ejemplo: cada empresa pone los suyos. El resto de la demo rica (RP3,
# unas 150 partidas), en `BANCO_RP3` (R9).
BANCO_DEMO = [
    ("Demoliciones", "DEM-001", "Demolición de alicatado de paredes, con retirada a pie de carga", "m²", 9, 0, 1.2, 0),
    ("Demoliciones", "DEM-002", "Demolición de solado y rodapié, con retirada a pie de carga", "m²", 8.5, 0, 1.5, 0),
    ("Demoliciones", "DEM-003", "Desmontaje de aparato sanitario", "ud", 25, 0, 0, 0),
    ("Demoliciones", "DEM-004", "Contenedor de escombros, cambio y transporte a vertedero autorizado", "ud", 0, 0, 0,
     180),
    ("Albañilería", "ALB-001", "Tabique de ladrillo hueco doble, recibido con mortero", "m²", 18, 9.5, 0.5, 0),
    ("Albañilería", "ALB-002", "Recrecido de suelo con mortero, 4 cm", "m²", 7, 4.5, 0.5, 0),
    ("Albañilería", "ALB-003", "Ayudas de albañilería a las instalaciones", "pa", 150, 20, 0, 0),
    ("Fontanería", "FON-001", "Instalación de agua fría, caliente y desagües de un baño completo", "ud", 380, 260, 0,
     0),
    ("Fontanería", "FON-002", "Plato de ducha de resina de 80 × 120 cm, colocado", "ud", 60, 240, 0, 0),
    ("Fontanería", "FON-003", "Inodoro de porcelana con cisterna, colocado", "ud", 45, 190, 0, 0),
    ("Fontanería", "FON-004", "Mueble de lavabo con lavabo y grifo, colocado", "ud", 50, 310, 0, 0),
    ("Fontanería", "FON-005", "Mampara de ducha de vidrio templado, colocada", "ud", None, None, None, None),
    ("Electricidad", "ELE-001", "Punto de luz sencillo, con mecanismo", "ud", 28, 12, 0, 0),
    ("Electricidad", "ELE-002", "Toma de corriente de 16 A, con mecanismo", "ud", 26, 11, 0, 0),
    ("Electricidad", "ELE-003", "Revisión y adecuación del cuadro eléctrico de la vivienda", "ud", 0, 0, 0, 220),
    ("Alicatados y solados", "ALI-001", "Alicatado con azulejo cerámico, recibido con cemento cola", "m²", 22, 18,
     0, 0),
    ("Alicatados y solados", "ALI-002", "Solado con gres porcelánico, recibido con cemento cola", "m²", 24, 26, 0, 0),
    ("Alicatados y solados", "ALI-003", "Rodapié cerámico, recibido con cemento cola", "m", 6, 4, 0, 0),
    ("Pintura", "PIN-001", "Pintura plástica lisa en paredes, dos manos", "m²", 5.5, 1.5, 0, 0),
    ("Pintura", "PIN-002", "Pintura plástica lisa en techos, dos manos", "m²", 6, 1.5, 0, 0),
    ("Carpintería", "CAR-001", "Puerta de paso lisa, colocada con su herraje", "ud", 70, 210, 0, 0),
    ("Carpintería", "CAR-002", "Ventana de aluminio con rotura de puente térmico, colocada", "ud", 0, 0, 0, 520),
]
PRECIO_SIN_DESCOMPUESTO = {"FON-005": 420}
# R9 (RP3): el resto del banco de precios de la demo, hasta unas 150 partidas. Mismo formato que BANCO_DEMO, todas con
# su descompuesto (la única sin él sigue siendo FON-005). Por capítulo: (código, descripción, unidad, mano de obra,
# material, maquinaria, subcontrata) en euros sin IVA. Precios de ejemplo inventados: cada empresa pone los suyos.
BANCO_RP3 = {
    "Demoliciones": [
        ("DEM-005", "Demolición de tabique de ladrillo hueco, con retirada a pie de carga", "m²", 12, 0, 2, 0),
        ("DEM-006", "Levantado de carpintería interior, con recuperación del marco", "ud", 18, 0, 0, 0),
        ("DEM-007", "Levantado de ventana exterior, sin recuperación", "ud", 30, 0, 0, 0),
        ("DEM-008", "Picado de enlucido de yeso en paredes", "m²", 7, 0, 0.8, 0),
        ("DEM-009", "Desmontaje de mueble de cocina, altos y bajos", "m", 14, 0, 0, 0),
        ("DEM-010", "Levantado de tarima o parqué, con retirada", "m²", 6.5, 0, 0.5, 0),
        ("DEM-011", "Desmontaje de instalación eléctrica antigua de una vivienda", "ud", 160, 0, 0, 0),
        ("DEM-012", "Desmontaje de instalación de fontanería antigua de un baño", "ud", 95, 0, 0, 0),
        ("DEM-013", "Saco de escombros de 1 m³ (big bag), con recogida", "ud", 0, 0, 0, 65),
        ("DEM-014", "Limpieza final de obra de una vivienda", "ud", 180, 20, 0, 0),
    ],
    "Albañilería": [
        ("ALB-004", "Tabique de placa de yeso laminado 15+48+15 con lana mineral", "m²", 14, 16, 0, 0),
        ("ALB-005", "Trasdosado de placa de yeso laminado sobre perfilería", "m²", 11, 12, 0, 0),
        ("ALB-006", "Enlucido de yeso en paredes, maestreado", "m²", 9, 2.5, 0, 0),
        ("ALB-007", "Enfoscado de mortero de cemento en paredes", "m²", 10, 3, 0, 0),
        ("ALB-008", "Recibido de cerco de puerta", "ud", 35, 5, 0, 0),
        ("ALB-009", "Apertura de hueco de puerta en tabique, con cargadero", "ud", 120, 40, 10, 0),
        ("ALB-010", "Cierre de hueco con ladrillo, enlucido por las dos caras", "m²", 30, 12, 0, 0),
        ("ALB-011", "Formación de peldaño con ladrillo", "m", 25, 8, 0, 0),
        ("ALB-012", "Autonivelante de suelo, 5 mm", "m²", 5, 6, 1, 0),
        ("ALB-013", "Rozas y tapado para instalaciones, por vivienda", "ud", 260, 30, 20, 0),
        ("ALB-014", "Bancada de obra para encimera", "m", 45, 20, 0, 0),
        ("ALB-015", "Hornacina en tabique de ducha", "ud", 70, 25, 0, 0),
        ("ALB-016", "Sellado de juntas con silicona neutra", "m", 2.5, 1, 0, 0),
    ],
    "Fontanería": [
        ("FON-006", "Instalación de agua fría, caliente y desagües de una cocina", "ud", 240, 150, 0, 0),
        ("FON-007", "Bañera acrílica de 170 × 70 cm, colocada", "ud", 90, 280, 0, 0),
        ("FON-008", "Grifo termostático de ducha, colocado", "ud", 35, 160, 0, 0),
        ("FON-009", "Grifo monomando de lavabo, colocado", "ud", 20, 70, 0, 0),
        ("FON-010", "Fregadero de acero inoxidable de un seno, colocado", "ud", 40, 110, 0, 0),
        ("FON-011", "Termo eléctrico de 80 l, colocado", "ud", 70, 260, 0, 0),
        ("FON-012", "Calentador estanco de gas de 11 l, colocado", "ud", 110, 450, 0, 0),
        ("FON-013", "Llave de corte de 3/4\", colocada", "ud", 15, 18, 0, 0),
        ("FON-014", "Bajante de PVC de 110 mm", "m", 16, 12, 0, 0),
        ("FON-015", "Inodoro suspendido con bastidor y pulsador, colocado", "ud", 120, 420, 0, 0),
        ("FON-016", "Toma de lavadora o lavavajillas, con desagüe", "ud", 45, 25, 0, 0),
        ("FON-017", "Radiador de aluminio de 8 elementos, colocado", "ud", 45, 140, 0, 0),
        ("FON-018", "Prueba de estanqueidad de la instalación, con boletín", "ud", 0, 0, 0, 90),
    ],
    "Electricidad": [
        ("ELE-004", "Instalación eléctrica completa de una vivienda de 80 m², con boletín", "ud", 0, 0, 0, 3200),
        ("ELE-005", "Punto de luz conmutado, con mecanismos", "ud", 40, 18, 0, 0),
        ("ELE-006", "Toma de corriente de 25 A para cocina u horno", "ud", 35, 16, 0, 0),
        ("ELE-007", "Toma de televisión y de datos", "ud", 30, 14, 0, 0),
        ("ELE-008", "Foco empotrable LED, colocado", "ud", 12, 18, 0, 0),
        ("ELE-009", "Tira LED bajo mueble de cocina, con transformador", "m", 10, 15, 0, 0),
        ("ELE-010", "Extractor de baño con temporizador, colocado", "ud", 30, 45, 0, 0),
        ("ELE-011", "Cuadro eléctrico de vivienda con diferencial y magnetotérmicos", "ud", 140, 260, 0, 0),
        ("ELE-012", "Línea de cobre de 6 mm² bajo tubo", "m", 5, 4.5, 0, 0),
        ("ELE-013", "Videoportero, colocado", "ud", 60, 180, 0, 0),
        ("ELE-014", "Punto de recarga de vehículo en garaje", "ud", 0, 0, 0, 950),
        ("ELE-015", "Detector de humo autónomo", "ud", 8, 22, 0, 0),
        ("ELE-016", "Timbre con pulsador", "ud", 15, 20, 0, 0),
    ],
    "Alicatados y solados": [
        ("ALI-004", "Alicatado con azulejo de gran formato 60 × 120", "m²", 32, 38, 0, 0),
        ("ALI-005", "Solado con tarima laminada AC4, con base", "m²", 9, 19, 0, 0),
        ("ALI-006", "Solado con tarima vinílica en clic", "m²", 8, 26, 0, 0),
        ("ALI-007", "Solado de terraza con gres antideslizante", "m²", 26, 24, 0, 0),
        ("ALI-008", "Peldaño de gres con zanquín", "m", 28, 22, 0, 0),
        ("ALI-009", "Perfil de remate de aluminio para alicatado", "m", 3, 4, 0, 0),
        ("ALI-010", "Impermeabilización de plato de ducha de obra con lámina", "m²", 14, 18, 0, 0),
        ("ALI-011", "Plato de ducha de obra con sumidero lineal", "ud", 220, 260, 0, 0),
        ("ALI-012", "Rejuntado de suelo existente", "m²", 6, 2, 0, 0),
        ("ALI-013", "Pulido y abrillantado de terrazo", "m²", 0, 0, 0, 14),
        ("ALI-014", "Mosaico vítreo en paredes", "m²", 30, 45, 0, 0),
        ("ALI-015", "Encimera de cuarzo de 2 cm, colocada", "m", 40, 260, 0, 0),
        ("ALI-016", "Frente de cocina con vidrio templado", "m²", 30, 110, 0, 0),
    ],
    "Pintura": [
        ("PIN-003", "Alisado de paredes con pasta (quitar gotelé)", "m²", 9, 2, 0, 0),
        ("PIN-004", "Pintura antihumedad en techo de baño", "m²", 7, 3, 0, 0),
        ("PIN-005", "Esmalte sintético en puertas, por las dos caras", "ud", 45, 10, 0, 0),
        ("PIN-006", "Pintura de radiador", "ud", 20, 5, 0, 0),
        ("PIN-007", "Pintura pétrea en fachada", "m²", 8, 4, 0, 0),
        ("PIN-008", "Barniz en carpintería de madera exterior", "m²", 14, 4, 0, 0),
        ("PIN-009", "Pintura de escalera de comunidad, paredes y techos", "m²", 6.5, 1.5, 0, 0),
        ("PIN-010", "Papel pintado, colocado", "m²", 10, 14, 0, 0),
        ("PIN-011", "Tratamiento antimoho previo", "m²", 3, 1.5, 0, 0),
        ("PIN-012", "Pintura de suelo de garaje con epoxi", "m²", 9, 7, 0, 0),
    ],
    "Carpintería": [
        ("CAR-003", "Puerta de paso lacada en blanco, colocada", "ud", 75, 290, 0, 0),
        ("CAR-004", "Puerta corredera en cajón, colocada", "ud", 160, 420, 0, 0),
        ("CAR-005", "Armario empotrado de dos puertas, frente e interior", "m", 80, 380, 0, 0),
        ("CAR-006", "Rodapié de madera lacado, colocado", "m", 4, 6, 0, 0),
        ("CAR-007", "Puerta de entrada blindada, colocada", "ud", 0, 0, 0, 1150),
        ("CAR-008", "Persiana de aluminio con lama térmica", "m²", 0, 0, 0, 95),
        ("CAR-009", "Mampara de bañera abatible, colocada", "ud", 40, 260, 0, 0),
        ("CAR-010", "Ventana de PVC oscilobatiente, colocada", "ud", 0, 0, 0, 610),
        ("CAR-011", "Barandilla de acero inoxidable", "m", 0, 0, 0, 180),
        ("CAR-012", "Ajuste y cambio de herrajes de puerta", "ud", 25, 15, 0, 0),
        ("CAR-013", "Vierteaguas de piedra artificial", "m", 15, 20, 0, 0),
        ("CAR-014", "Celosía de madera para tendedero", "m²", 0, 0, 0, 140),
    ],
    "Cocina": [
        ("COC-001", "Mueble bajo de cocina laminado, montado", "m", 60, 340, 0, 0),
        ("COC-002", "Mueble alto de cocina laminado, montado", "m", 50, 260, 0, 0),
        ("COC-003", "Columna de horno y microondas, montada", "ud", 70, 520, 0, 0),
        ("COC-004", "Placa de inducción de tres zonas, colocada", "ud", 30, 420, 0, 0),
        ("COC-005", "Horno multifunción, colocado", "ud", 25, 390, 0, 0),
        ("COC-006", "Campana extractora decorativa, con salida", "ud", 60, 280, 0, 0),
        ("COC-007", "Lavavajillas integrable, colocado", "ud", 35, 480, 0, 0),
        ("COC-008", "Frigorífico combi integrable, colocado", "ud", 40, 790, 0, 0),
        ("COC-009", "Grifo de cocina extraíble, colocado", "ud", 20, 120, 0, 0),
        ("COC-010", "Remates, zócalos y tiradores de cocina", "ud", 80, 160, 0, 0),
    ],
    "Climatización": [
        ("CLI-001", "Split de aire acondicionado de 3.000 frigorías, instalado", "ud", 0, 0, 0, 1050),
        ("CLI-002", "Preinstalación de aire acondicionado por conductos", "ud", 0, 0, 0, 1400),
        ("CLI-003", "Rejilla de impulsión o retorno", "ud", 15, 30, 0, 0),
        ("CLI-004", "Caldera de condensación de gas, instalada", "ud", 0, 0, 0, 2300),
        ("CLI-005", "Termostato programable wifi", "ud", 30, 110, 0, 0),
        ("CLI-006", "Suelo radiante eléctrico en baño", "m²", 20, 55, 0, 0),
        ("CLI-007", "Toallero eléctrico, colocado", "ud", 30, 150, 0, 0),
        ("CLI-008", "Recuperador de calor para vivienda", "ud", 0, 0, 0, 1900),
    ],
    "Aislamientos": [
        ("AIS-001", "Aislamiento de lana mineral de 50 mm en trasdosado", "m²", 3, 5, 0, 0),
        ("AIS-002", "Aislamiento acústico en techo con placa y lana", "m²", 16, 19, 0, 0),
        ("AIS-003", "Lámina impermeabilizante bajo plato de ducha", "m²", 8, 12, 0, 0),
        ("AIS-004", "Insuflado de cámara de aire con celulosa", "m²", 0, 0, 0, 22),
        ("AIS-005", "Sistema de aislamiento térmico por el exterior (SATE)", "m²", 0, 0, 0, 68),
        ("AIS-006", "Impermeabilización de terraza con lámina asfáltica", "m²", 14, 16, 1, 0),
        ("AIS-007", "Tratamiento de humedad por capilaridad", "m", 0, 0, 0, 85),
        ("AIS-008", "Burlete y sellado de ventanas", "ud", 15, 8, 0, 0),
    ],
    "Falsos techos": [
        ("TEC-001", "Falso techo continuo de placa de yeso laminado", "m²", 13, 11, 0, 0),
        ("TEC-002", "Falso techo de placa hidrófuga en baño", "m²", 15, 14, 0, 0),
        ("TEC-003", "Falso techo registrable de 60 × 60", "m²", 9, 12, 0, 0),
        ("TEC-004", "Foseado perimetral para luz indirecta", "m", 18, 9, 0, 0),
        ("TEC-005", "Registro de falso techo de 40 × 40", "ud", 20, 25, 0, 0),
        ("TEC-006", "Moldura de escayola, colocada", "m", 8, 6, 0, 0),
        ("TEC-007", "Reparación de techo de escayola", "m²", 22, 6, 0, 0),
        ("TEC-008", "Cajeado de bajante con placa", "m", 20, 10, 0, 0),
    ],
    "Fachadas y cubiertas": [
        ("FAC-001", "Andamio tubular homologado, montaje, alquiler mensual y desmontaje", "m²", 0, 0, 0, 14),
        ("FAC-002", "Picado y saneado de fachada", "m²", 16, 0, 2, 0),
        ("FAC-003", "Revoco de fachada con mortero monocapa", "m²", 18, 9, 1, 0),
        ("FAC-004", "Reparación de frente de forjado de balcón", "m", 45, 20, 5, 0),
        ("FAC-005", "Limpieza de fachada con agua a presión", "m²", 4, 0, 1.5, 0),
        ("FAC-006", "Sustitución de teja cerámica", "m²", 22, 18, 0, 0),
        ("FAC-007", "Canalón de zinc, colocado", "m", 16, 22, 0, 0),
        ("FAC-008", "Bajante pluvial de zinc, colocada", "m", 14, 20, 0, 0),
        ("FAC-009", "Plataforma elevadora, alquiler por día", "ud", 0, 0, 180, 0),
        ("FAC-010", "Red de protección de fachada", "m²", 2, 2, 0, 0),
    ],
    "Seguridad y residuos": [
        ("SEG-001", "Estudio básico de seguridad y salud", "ud", 0, 0, 0, 350),
        ("SEG-002", "Protecciones colectivas de la obra (barandillas, señalización)", "ud", 90, 60, 0, 0),
        ("SEG-003", "Gestión de residuos de construcción con certificado del gestor", "m³", 0, 0, 0, 42),
        ("SEG-004", "Protección de suelos y zonas comunes", "m²", 1.5, 1.5, 0, 0),
        ("SEG-005", "Equipos de protección individual de la obra", "ud", 0, 120, 0, 0),
        ("SEG-006", "Vallado provisional de obra", "m", 5, 6, 0, 0),
    ],
    "Estructura": [
        ("EST-001", "Apeo provisional con puntales", "ud", 25, 0, 8, 0),
        ("EST-002", "Viga metálica para apertura de hueco en muro de carga, colocada", "m", 90, 75, 15, 0),
        ("EST-003", "Refuerzo de viga de madera con perfil metálico", "m", 70, 55, 0, 0),
        ("EST-004", "Reparación de vigueta de forjado con tratamiento de armaduras", "m", 60, 25, 0, 0),
        ("EST-005", "Estudio de cargas e informe técnico", "ud", 0, 0, 0, 450),
        ("EST-006", "Losa de hormigón armado, 15 cm", "m²", 35, 30, 5, 0),
        ("EST-007", "Muro de bloque de hormigón de 20 cm", "m²", 22, 16, 0, 0),
        ("EST-008", "Zuncho de hormigón armado", "m", 30, 18, 2, 0),
    ],
}
# (nombre, tipo, vivienda terminada, estado, días desde el inicio, días hasta el fin previsto, nota del último paso)
OBRAS_DEMO = [
    ("Reforma de baño", "vivienda_particular", "1998", "en_obra", 10, 12, None),
    ("Reforma de cocina", "vivienda_particular", "2025", "aceptada", None, 40, None),
    ("Rehabilitación de la fachada", "comunidad", "1975", "presupuesto", None, None, None),
    ("Pintura del piso alquilado", "vivienda_alquilada", "2010-05-14", "terminada", 40, -22, None),
    ("Reforma de local comercial", "local", None, "parada", 25, 10, "Esperando la licencia del ayuntamiento"),
    ("Alicatado de baños de una promoción", "otra_constructora", None, "cerrada", 70, -40, None),
    ("Cambio de ventanas", "vivienda_particular", None, "anulada", None, None, "El cliente no sigue adelante"),
]
# R9 (RP3): seis obras más, hasta trece. Una reforma integral al 10 % con certificaciones de tres meses, una cocina que
# no llega al 10 % porque los muebles y los electrodomésticos pasan del 40 % de la base (art. 91.Uno.2.10.º c), una
# obra de otra constructora con inversión del sujeto pasivo (art. 84.Uno.2.º f; apuntada, por certificar), una
# oficina terminada y cobrada, un
# portal de comunidad aceptado que empieza pronto y un baño esperando respuesta. Todo inventado.
OBRAS_RP3 = [
    ("Reforma integral del piso", "vivienda_particular", "1979", "en_obra", 80, 25, None),
    ("Cocina con electrodomésticos", "vivienda_particular", "2004", "en_obra", 20, 15, None),
    ("Albañilería de una promoción de viviendas", "otra_constructora", None, "en_obra", 45, 60, None),
    ("Reforma de oficina", "local", None, "terminada", 60, -8, None),
    ("Portal y escalera de la comunidad", "comunidad", "1968", "aceptada", None, 50, None),
    ("Baño de la planta baja", "vivienda_particular", "1990", "presupuesto", None, None, None),
]
# R9 (RP3): la constructora para la que trabaja la empresa en la promoción (cliente de la obra con inversión del
# sujeto pasivo). Nombre, NIF y domicilio inventados.
CONSTRUCTORA_DEMO = ("Construcciones Inventadas del Norte SL", "B66666666",
                     "Polígono Ficticio, nave 4 · 28000 Ciudad Demo")
CAMINO_OBRA = ["presupuesto", "aceptada", "en_obra", "terminada", "cerrada"]
# Presupuesto de cada obra (R2): código del banco y cantidad, o sus líneas de medición
# (comentario, unidades, largo, ancho, alto; None si no va). Medidas inventadas.
PRESUPUESTOS_DEMO = {
    "Reforma de baño": [
        ("DEM-001", [("Paredes del baño", None, 7.6, None, 2.5), ("Hueco de la puerta", -1, 0.8, None, 2.1)]),
        ("DEM-002", [("Suelo", None, 2.4, 1.6, None)]), ("DEM-003", 3), ("DEM-004", 1), ("FON-001", 1),
        ("FON-002", 1), ("FON-003", 1),
        ("ALI-001", [("Paredes del baño", None, 7.6, None, 2.5), ("Hueco de la puerta", -1, 0.8, None, 2.1)]),
        ("ALI-002", [("Suelo", None, 2.4, 1.6, None)]), ("ELE-001", 2), ("ELE-002", 2), ("PIN-002", 3.84)],
    "Reforma de cocina": [
        ("DEM-001", [("Paredes", None, 9.2, None, 2.6)]), ("DEM-004", 1), ("ALB-003", 1), ("ELE-001", 4),
        ("ELE-002", 6), ("ALI-001", [("Frente de la encimera", None, 4.2, None, 0.7)]),
        ("ALI-002", [("Suelo", None, 3.5, 2.8, None)]), ("ALI-003", 12.6),
        ("PIN-001", [("Paredes", None, 12.6, None, 2.6), ("Ventana", -1, 1.2, None, 1.1)]),
        ("PIN-002", [("Techo", None, 3.5, 2.8, None)])],
    "Rehabilitación de la fachada": [
        ("ALB-003", 1), ("PIN-001", [("Fachada principal", None, 18.5, None, 12), ("Huecos", -24, 1.2, None, 1.4)])],
    "Pintura del piso alquilado": [
        ("PIN-001", [("Salón", None, 18.4, None, 2.6), ("Dormitorios", 2, 12.8, None, 2.6)]),
        ("PIN-002", [("Salón", None, 5.2, 4, None), ("Dormitorios", 2, 3.2, 3.2, None)])],
    "Reforma de local comercial": [
        ("ALB-001", [("Tabique del almacén", None, 6, None, 3)]), ("ELE-001", 8), ("ELE-002", 10), ("ELE-003", 1),
        ("CAR-001", 2)],
    "Alicatado de baños de una promoción": [("ALI-001", [("Baños", 12, 7.2, None, 2.4)])],
    "Cambio de ventanas": [("CAR-002", 5)],
    # R9 (RP3)
    "Reforma integral del piso": [
        ("DEM-005", [("Tabique entre cocina y salón", None, 3.6, None, 2.6)]), ("DEM-008", 96), ("DEM-011", 1),
        ("DEM-012", 1), ("DEM-013", 4), ("ALB-004", [("Nuevo dormitorio", None, 7.4, None, 2.6)]),
        ("ALB-006", [("Paredes de la vivienda", None, 96, None, None)]), ("ALB-013", 1), ("FON-001", 1),
        ("FON-006", 1), ("ELE-004", 1), ("ALI-002", [("Cocina y baño", None, 14.5, None, None)]),
        ("ALI-005", [("Salón y dormitorios", None, 58, None, None)]), ("CAR-003", 6), ("CAR-006", 62),
        ("PIN-003", 180), ("PIN-001", 180), ("PIN-002", 72), ("DEM-014", 1)],
    "Cocina con electrodomésticos": [
        ("DEM-009", 4.2), ("FON-006", 1), ("ELE-006", 2), ("COC-001", 4.2), ("COC-002", 3), ("COC-003", 1),
        ("COC-004", 1), ("COC-005", 1), ("COC-006", 1), ("COC-007", 1), ("COC-008", 1), ("ALI-015", 4.2)],
    "Albañilería de una promoción de viviendas": [
        ("ALB-004", [("Tabiquería de las viviendas", 12, 38, None, 2.6)]), ("ALB-005", 640), ("TEC-001", 860),
        ("ALB-016", 420)],
    "Reforma de oficina": [
        ("DEM-005", 22), ("ALB-004", 48), ("TEC-003", 120), ("ELE-005", 14), ("ELE-007", 10), ("ALI-006", 120),
        ("PIN-001", 260)],
    "Portal y escalera de la comunidad": [
        ("SEG-004", 60), ("PIN-009", [("Escalera", None, 24, None, 12)]), ("ELE-008", 18), ("ALI-012", 40)],
    "Baño de la planta baja": [
        ("DEM-001", 18), ("DEM-002", 4), ("FON-001", 1), ("ALI-011", 1), ("ALI-004", 18), ("FON-015", 1),
        ("FON-004", 1), ("CLI-007", 1)],
}


def _demo_reformas(conn: sqlite3.Connection, ahora: datetime, clientes: list[int],
                   carpeta_archivos: Path | None = None) -> None:
    """Reformas (R1): banco de precios y obras inventados, en todos los estados y tipos. Direcciones inventadas."""
    from . import banco_precios, facturacion, obras

    facturacion.datos_emisor(conn, *EMISOR_DEMO)  # van en el presupuesto (R2) y en las facturas (R3)
    banco = BANCO_DEMO + [(cap, *x) for cap, partidas in BANCO_RP3.items() for x in partidas]
    for cap, cod, desc, ud, mo, mat, maq, sub in banco:
        partes = {} if mo is None else {"mano_obra_cent": round(mo * 100), "material_cent": round(mat * 100),
                                        "maquinaria_cent": round(maq * 100), "subcontrata_cent": round(sub * 100)}
        banco_precios.crear(conn, {"codigo": cod, "capitulo": cap, "descripcion": desc, "unidad": ud,
                                   "precio_cent": round(PRECIO_SIN_DESCOMPUESTO[cod] * 100) if mo is None else None,
                                   **partes}, momento=ahora - timedelta(days=90), ejemplo=True)
    oficina = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()["id"]
    jefes = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE rol = 'profesional' ORDER BY id")]
    hoy = ahora.date()
    for i, (nombre, tipo, terminada, estado, dias_inicio, dias_fin, nota) in enumerate(OBRAS_DEMO + OBRAS_RP3):
        alta = ahora - timedelta(days=(dias_inicio or 0) + 20)
        inicio = hoy - timedelta(days=dias_inicio) if dias_inicio is not None else None
        oid = obras.crear(conn, clientes[5 + i], {
            "nombre": nombre, "tipo": tipo, "vivienda_terminada": terminada,
            "direccion": f"Calle Inventada {3 + 7 * i}, {1 + i % 4}.º {'ABCD'[i % 4]}", "codigo_postal": "28000",
            "municipio": "Ciudad Demo", "jefe_id": jefes[i % len(jefes)],
            "fin_previsto": (hoy + timedelta(days=dias_fin)).isoformat() if dias_fin is not None else None,
        }, oficina, hoy=alta.date(), momento=alta)
        hasta = CAMINO_OBRA[:CAMINO_OBRA.index(estado) + 1] if estado in CAMINO_OBRA else (
            ["presupuesto", "aceptada", "en_obra", "parada"] if estado == "parada" else ["presupuesto", "anulada"])
        _demo_presupuesto_obra(conn, oid, nombre, oficina, alta, "aceptada" in hasta, estado == "anulada")
        for paso_n, paso in enumerate(hasta[1:], start=1):
            if paso == "aceptada":
                continue  # la acepta el cliente firmando su presupuesto
            dia = (inicio or alta.date()) if paso != "aceptada" else alta.date() + timedelta(days=5)
            if paso == "terminada":
                dia = hoy + timedelta(days=dias_fin)
            elif paso == "cerrada":
                dia = hoy + timedelta(days=dias_fin + 10)
            elif paso == "parada":
                dia = hoy - timedelta(days=4)
            elif paso == "anulada":
                dia = alta.date() + timedelta(days=7)
            momento = datetime.combine(dia, datetime.min.time()).replace(hour=9 + paso_n)
            obras.cambiar_estado(conn, oid, paso, oficina, nota=nota if paso in ("parada", "anulada") else None,
                                 fecha=dia.isoformat(), hoy=dia, momento=momento)
    _demo_isp(conn, ahora, oficina)
    _demo_certificaciones(conn, ahora, oficina)
    _demo_partes_pedidos(conn, ahora, oficina, jefes, carpeta_archivos)
    _demo_coste_obra(conn, ahora, oficina)


def _demo_isp(conn: sqlite3.Connection, ahora: datetime, oficina: int) -> None:
    """R9 (RP3): la obra de la promoción es de otra constructora, que es la cliente; la empresa trabaja para el
    contratista principal en una construcción y lo ha comunicado él con su declaración escrita firmada antes de empezar
    (Ley 37/1992, art. 84.Uno.2.º f, párrafo segundo; Reglamento del IVA, art. 24 quater.6 y 7). Su primera
    certificación, todavía sin emitir, sale sin cuota, con su NIF y la mención (RD 1619/2012, art. 6.1.d 2.º y m).
    Datos inventados."""
    from . import certificacion_obra as co

    o = conn.execute("SELECT * FROM obra WHERE nombre = 'Albañilería de una promoción de viviendas'").fetchone()
    nombre, nif, domicilio = CONSTRUCTORA_DEMO
    conn.execute("UPDATE cliente SET nombre = ?, apellidos = NULL, fiscal_nombre = ?, fiscal_nif = ?,"
                 " fiscal_direccion = ? WHERE id = ?", (nombre, nombre, nif, domicilio, o["cliente_id"]))
    comunicado = date.fromisoformat(o["inicio"]) - timedelta(days=3)
    co.apuntar_isp(conn, o["id"], oficina, True, "contratista_principal", "construccion", comunicado.isoformat(),
                   "declaracion_firmada", momento=datetime.combine(comunicado, datetime.min.time()).replace(hour=12))


# R5: coste por hora general de la empresa (inventado) y gastos de las obras: obra, tipo, a quién, concepto, número de
# la factura, días antes de hoy, importe sin IVA y código de la partida (o None). La de la fontanería subcontratada en
# el baño no estaba presupuestada como subcontrata: es la obra con desvío de la demo. Empresas e importes inventados.
COSTE_HORA_DEMO = 2400
GASTOS_DEMO = [
    ("Reforma de baño", "subcontrata", "Fontanería Inventada SL", "Tomas de agua y desagües nuevos", "FI-0031", 2,
     95000, "FON-001"),
    ("Reforma de local comercial", "material", "Ferretería Inventada SL", "Tornillería y tacos para el tabique",
     "FE-0907", 20, 4500, "ALB-001"),
    ("Pintura del piso alquilado", "otro", "Aparcamiento Ficticio SA", "Aparcamiento de la furgoneta, tres días",
     "T-5521", 37, 3600, None),
    # R9 (RP3)
    ("Reforma integral del piso", "subcontrata", "Instalaciones Eléctricas Ficticias SL", "Primera parte de la"
     " instalación eléctrica", "IEF-F-301", 35, 145000, "ELE-004"),
    ("Reforma integral del piso", "maquinaria", "Alquileres Inventados SL", "Martillo picador, una semana",
     "AI-2210", 70, 9500, "DEM-008"),
    ("Reforma de oficina", "material", "Almacén de Materiales Inventado SL", "Material de agarre y tornillería",
     "AM-1180", 40, 18000, "ALB-004"),
]


# R7: subcontratas de la demo: obra, a quién, qué hace, quién dirige su trabajo, códigos de sus partidas, su
# presupuesto (número, días antes de hoy de la aceptación, importe sin IVA), días antes de hoy del inicio, REA (número
# y días antes del inicio en que se pidió la certificación, o None) y días antes del inicio en que se anotó en el
# Libro (o None). La fontanería del baño cuesta más de lo que se cobra por su partida (aviso de margen) y la
# electricidad del local no tiene ni REA ni Libro (los avisos de la Ley 32/2006). Empresas y números inventados.
SUBCONTRATAS_DEMO = [
    ("Reforma de baño", "Fontanería Inventada SL", "Instalación de agua y desagües del baño",
     "Encargado Inventado Cuatro", ["FON-001"], "FI-P-12", 12, 95000, 3, ("REA-INVENTADO-0001", 20), 1),
    ("Reforma de local comercial", "Electricidad Ficticia SL", "Instalación eléctrica del local",
     "Encargada Inventada Cinco", ["ELE-001", "ELE-002", "ELE-003"], "EF-2027-03", 9, 52000, 6, None, None),
    # R9 (RP3): la instalación eléctrica de la reforma integral, con todo en regla.
    ("Reforma integral del piso", "Instalaciones Eléctricas Ficticias SL", "Instalación eléctrica completa de la"
     " vivienda", "Encargado Inventado Seis", ["ELE-004"], "IEF-0088", 75, 290000, 62, ("REA-INVENTADO-0002", 12), 2),
]


def _demo_coste_obra(conn: sqlite3.Connection, ahora: datetime, oficina: int) -> None:
    """R5 y R7: coste por hora, subcontratas y gastos de obra, para que el coste real, el aviso de desvío y las
    subcontratas tengan algo que enseñar."""
    from . import coste_obra, subcontratas_obra
    from .partes_obra import lineas_aceptadas

    dueno = conn.execute("SELECT id FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()["id"]
    hoy = ahora.date()
    coste_obra.apuntar_coste_hora(conn, COSTE_HORA_DEMO, (hoy - timedelta(days=120)).isoformat(), dueno,
                                  momento=ahora - timedelta(days=120))
    subs = {}
    for nombre, quien, objeto, responsable, codigos, numero, dias, importe, inicio, rea, libro in SUBCONTRATAS_DEMO:
        o = conn.execute("SELECT id FROM obra WHERE nombre = ?", (nombre,)).fetchone()
        aceptado = hoy - timedelta(days=dias)
        empieza = hoy - timedelta(days=inicio)
        sid = subcontratas_obra.apuntar(conn, o["id"], oficina, {
            "forma": "empresa", "nombre": quien, "objeto": objeto, "responsable": responsable,
            "presupuesto_numero": numero, "presupuesto_fecha": aceptado.isoformat(),
            "aceptado_el": aceptado.isoformat(), "importe_cent": importe, "inicio": empieza.isoformat(),
            "lineas": [x["id"] for x in lineas_aceptadas(conn, o["id"]) if x["codigo"] in codigos]},
            hoy, momento=datetime.combine(aceptado, datetime.min.time()).replace(hour=12))
        if rea:
            subcontratas_obra.apuntar_rea(conn, sid, rea[0], (empieza - timedelta(days=rea[1])).isoformat(), hoy)
        if libro is not None:
            subcontratas_obra.apuntar_libro(conn, sid, (empieza - timedelta(days=libro)).isoformat(), hoy)
        subs[(nombre, quien)] = sid
    for nombre, tipo, quien, concepto, numero, dias, importe, codigo in GASTOS_DEMO:
        o = conn.execute("SELECT id FROM obra WHERE nombre = ?", (nombre,)).fetchone()
        linea = next((x["id"] for x in lineas_aceptadas(conn, o["id"]) if x["codigo"] == codigo), None)
        dia = hoy - timedelta(days=dias)
        sid = subs.get((nombre, quien))
        coste_obra.apuntar_gasto(conn, o["id"], oficina, tipo, concepto, numero, dia.isoformat(), importe,
                                 proveedor_nombre=None if sid else quien, linea_id=linea,
                                 momento=datetime.combine(dia, datetime.min.time()).replace(hour=17),
                                 subcontrata_id=sid)


# R4: partes de trabajo de la demo: obra, días antes de hoy, lo hecho, incidencias, horas (operario o None para el
# jefe de obra, décimas, código de la partida o None) y cómo se cierra («firma», un motivo sin firma, o None: abierto).
# Operarios y nombres inventados.
PARTES_DEMO = [
    ("Pintura del piso alquilado", 39, "Protección de suelos y lijado del salón", None,
     [(None, 80, "PIN-001"), ("Operario Inventado Uno", 80, "PIN-001")], "firma"),
    ("Pintura del piso alquilado", 38, "Primera mano en salón y dormitorios", None,
     [(None, 75, "PIN-001"), ("Operario Inventado Uno", 80, "PIN-001")], "firma"),
    ("Pintura del piso alquilado", 23, "Techos y repaso final", "Una mancha de humedad en el techo del dormitorio",
     [(None, 60, "PIN-002")], "La inquilina no estaba; firma el próximo día"),
    ("Reforma de local comercial", 24, "Replanteo y tabique del almacén", None,
     [(None, 80, "ALB-001"), ("Oficial Inventado Dos", 80, "ALB-001")], "firma"),
    ("Reforma de local comercial", 5, "Rozas para la instalación eléctrica", "Se para la obra: falta la licencia",
     [("Electricista Inventado Tres", 40, "ELE-001")], "firma"),
    ("Reforma de baño", 10, "Desmontado de sanitarios y picado del alicatado", None,
     [(None, 80, "DEM-001"), ("Operario Inventado Uno", 80, "DEM-003")], "firma"),
    ("Reforma de baño", 9, "Retirada de escombros y picado del suelo", "Tubería de plomo detrás del lavabo",
     [(None, 80, "DEM-002"), ("Operario Inventado Uno", 75, None)], "firma"),
    ("Reforma de baño", 0, "Fontanería: tomas de agua nuevas", None,
     [(None, 40, "FON-001")], None),
    # R9 (RP3): semanas de la reforma integral, la cocina, la promoción y la oficina. Hoy: la reforma integral (cerrado
    # y firmado) y la promoción (abierto); la cocina, en obra, todavía no tiene el de hoy.
    ("Reforma integral del piso", 79, "Protección de zonas comunes y demolición del tabique", None,
     [(None, 80, "DEM-005"), ("Peón Inventado Siete", 80, "DEM-005")], "firma"),
    ("Reforma integral del piso", 72, "Picado de enlucidos de toda la vivienda", None,
     [(None, 80, "DEM-008"), ("Peón Inventado Siete", 80, "DEM-008")], "firma"),
    ("Reforma integral del piso", 64, "Desmontaje de las instalaciones viejas",
     "El cuadro antiguo no tenía diferencial",
     [(None, 60, "DEM-011"), ("Peón Inventado Siete", 70, "DEM-012")], "firma"),
    ("Reforma integral del piso", 50, "Tabique del dormitorio nuevo y rozas", None,
     [(None, 80, "ALB-004"), ("Oficial Inventado Dos", 80, "ALB-013")], "firma"),
    ("Reforma integral del piso", 36, "Fontanería de cocina y baño", None,
     [(None, 70, "FON-006"), ("Oficial Inventado Dos", 80, "FON-001")], "firma"),
    ("Reforma integral del piso", 22, "Enlucido de paredes", None,
     [(None, 80, "ALB-006"), ("Oficial Inventado Dos", 80, "ALB-006")], "firma"),
    ("Reforma integral del piso", 8, "Solado de cocina y baño", "Falta una caja de gres: llega el lunes",
     [(None, 80, "ALI-002"), ("Oficial Inventado Dos", 75, "ALI-002")], "firma"),
    ("Reforma integral del piso", 0, "Tarima del salón y los dormitorios", None,
     [(None, 80, "ALI-005"), ("Oficial Inventado Dos", 80, "ALI-005")], "firma"),
    ("Cocina con electrodomésticos", 19, "Desmontaje de la cocina vieja y tomas nuevas", None,
     [(None, 60, "DEM-009"), ("Peón Inventado Siete", 60, "FON-006")], "firma"),
    ("Cocina con electrodomésticos", 7, "Montaje de muebles bajos y altos", None,
     [(None, 80, "COC-001"), ("Montador Inventado Ocho", 80, "COC-002")], "firma"),
    ("Albañilería de una promoción de viviendas", 44, "Replanteo de la tabiquería de la planta primera", None,
     [(None, 80, "ALB-004"), ("Oficial Inventado Dos", 80, "ALB-004")], "firma"),
    ("Albañilería de una promoción de viviendas", 30, "Tabiques de la planta segunda", None,
     [(None, 80, "ALB-004"), ("Oficial Inventado Dos", 80, "ALB-004"), ("Peón Inventado Siete", 80, "ALB-004")],
     "firma"),
    ("Albañilería de una promoción de viviendas", 15, "Trasdosados de la planta tercera", None,
     [(None, 80, "ALB-005"), ("Oficial Inventado Dos", 80, "ALB-005")], "firma"),
    ("Albañilería de una promoción de viviendas", 2, "Falsos techos de la planta primera",
     "El encargado de la constructora firma el lunes", [(None, 80, "TEC-001")], None),
    ("Albañilería de una promoción de viviendas", 0, "Falsos techos de la planta segunda", None,
     [(None, 60, "TEC-001"), ("Peón Inventado Siete", 80, "TEC-001")], None),
    ("Reforma de oficina", 58, "Demolición de la tabiquería vieja", None,
     [(None, 80, "DEM-005"), ("Peón Inventado Siete", 80, "DEM-005")], "firma"),
    ("Reforma de oficina", 40, "Tabiques de placa y falso techo", None,
     [(None, 80, "ALB-004"), ("Oficial Inventado Dos", 80, "TEC-003")], "firma"),
    ("Reforma de oficina", 20, "Suelo vinílico y electricidad", None,
     [(None, 80, "ALI-006"), ("Electricista Inventado Tres", 80, "ELE-005")], "firma"),
    ("Reforma de oficina", 9, "Pintura y limpieza final", None,
     [(None, 80, "PIN-001"), ("Oficial Inventado Dos", 60, "PIN-001")], "firma"),
]
PROVEEDORES_DEMO = [("Almacén de Materiales Inventado SL", "B33333333", "600000301"),
                    ("Cerámicas Ejemplo SL", "B44444444", "600000302"),
                    ("Electricidad Ficticia SL", "B55555555", "600000303")]
# R4: pedidos de la demo: obra, proveedor, días antes de hoy, líneas (qué, unidad, cantidad, código de la partida),
# recepción (días antes de hoy, albarán, lo recibido por línea o None: todo, nota) y factura (número y coste sin IVA
# por línea), o None. Precios inventados.
PEDIDOS_DEMO = [
    ("Reforma de local comercial", 0, 25, [("Placa de yeso laminado 13 mm", "ud", 14, "ALB-001"),
                                           ("Perfil metálico 48 mm", "ud", 20, "ALB-001")],
     (24, "ALB-2027-0102", None, None), ("FA-0451", [890, 210])),
    ("Reforma de local comercial", 2, 26, [("Cable 2,5 mm² 100 m", "rollo", 3, "ELE-001"),
                                           ("Caja de mecanismos", "ud", 20, "ELE-002")],
     (24, "EF-7781", {2: 15}, "Faltan 5 cajas: llegan con el siguiente pedido"), ("EF-F-2201", [5600, 95])),
    ("Reforma de baño", 1, 8, [("Azulejo blanco 20×30", "m²", 22, "ALI-001"), ("Cemento cola gris 25 kg", "saco", 8,
                                                                               None)],
     (6, "CE-3310", None, None), None),
    ("Reforma de baño", 0, 1, [("Tubo multicapa 16 mm", "m", 25, "FON-001"), ("Llave de corte", "ud", 3, "FON-001")],
     None, None),
    # R9 (RP3)
    ("Reforma integral del piso", 1, 12, [("Gres porcelánico 60×60", "m²", 16, "ALI-002"),
                                          ("Tarima laminada AC4", "m²", 62, "ALI-005")],
     (9, "CE-3402", None, None), ("CE-F-1190", [2600, 1900])),
    ("Cocina con electrodomésticos", 0, 3, [("Silicona neutra", "ud", 6, None), ("Tornillería de montaje", "caja", 2,
                                                                                 "COC-001")],
     None, None),
]


def _demo_partes_pedidos(conn: sqlite3.Connection, ahora: datetime, oficina: int, jefes: list[int],
                         carpeta_archivos: Path | None) -> None:
    """R4: partes de trabajo con horas, alguna foto (si hay carpeta) y la firma del cliente, y pedidos a proveedores
    en todos los estados. Todo inventado."""
    from . import partes_obra as pa
    from . import pedidos_obra as pe
    from . import recambios_taller

    hoy = ahora.date()

    def partida(oid, codigo):
        if not codigo:
            return None
        return next((x["id"] for x in pa.lineas_aceptadas(conn, oid) if x["codigo"] == codigo), None)

    for k, (nombre, dias, trabajo, incidencias, horas, cierre) in enumerate(PARTES_DEMO):
        o = conn.execute("SELECT * FROM obra WHERE nombre = ?", (nombre,)).fetchone()
        dia = hoy - timedelta(days=dias)
        momento = datetime.combine(dia, datetime.min.time()).replace(hour=18)
        jefe = o["jefe_id"] or jefes[0]
        pid = pa.crear(conn, o["id"], jefe, trabajo, dia.isoformat(), incidencias, hoy=dia, momento=momento)
        for operario, dec, codigo in horas:
            pa.anadir_horas(conn, pid, dec, persona_id=jefe if operario is None else None, operario=operario,
                            linea_id=partida(o["id"], codigo))
        if carpeta_archivos is not None and k % 2 == 0:
            pa.anadir_foto(conn, carpeta_archivos, pid, _b64(foto_demo(300 + k, 3)), jefe, nota="Cómo queda hoy",
                           momento=momento)
        if cierre == "firma":
            cliente = conn.execute("SELECT TRIM(nombre || ' ' || IFNULL(apellidos, '')) FROM cliente WHERE id = ?",
                                   (o["cliente_id"],)).fetchone()[0]
            pa.cerrar(conn, pid, jefe, _b64(firma_demo(400 + k)), cliente, momento=momento)
        elif cierre:
            pa.cerrar(conn, pid, jefe, sin_firma_motivo=cierre, momento=momento)
    proveedores = [recambios_taller.crear_proveedor(conn, n, oficina, nif=nif, telefono=tel,
                                                    momento=ahora - timedelta(days=60))
                   for n, nif, tel in PROVEEDORES_DEMO]
    for nombre, prov, dias, lineas, recepcion, factura in PEDIDOS_DEMO:
        o = conn.execute("SELECT * FROM obra WHERE nombre = ?", (nombre,)).fetchone()
        jefe = o["jefe_id"] or jefes[0]
        cuando = datetime.combine(hoy - timedelta(days=dias), datetime.min.time()).replace(hour=8)
        pid = pe.pedir(conn, o["id"], proveedores[prov], jefe,
                       [{"descripcion": d, "unidad": u, "cantidad_mil": c * 1000, "linea_id": partida(o["id"], cod)}
                        for d, u, c, cod in lineas], entrega="obra",
                       entrega_prevista=(cuando.date() + timedelta(days=2)).isoformat(), momento=cuando)
        if recepcion:
            d_rec, albaran, recibido, nota = recepcion
            llega = datetime.combine(hoy - timedelta(days=d_rec), datetime.min.time()).replace(hour=10)
            pe.recibir(conn, pid, jefe, albaran, {n: v * 1000 for n, v in recibido.items()} if recibido else None,
                       nota, momento=llega)
            if factura:
                numero, costes = factura
                pe.apuntar_factura(conn, pid, oficina, numero, llega.date().isoformat(),
                                   {i: c for i, c in enumerate(costes, start=1)}, momento=llega.replace(hour=17))


# R3: certificaciones de la demo, por orden de fecha (la serie de la caja no va hacia atrás): nombre de la obra, días
# antes de hoy, parte de lo presupuestado ejecutada a origen (por capítulo; el resto, como estaba) y cobro (forma y
# días antes de hoy, o None: por cobrar). La obra de otra constructora con inversión del sujeto pasivo (R6, apuntada en
# R9) trae dos certificaciones sin cuota, con el NIF de la constructora y la mención (Ley 37/1992, art. 84.Uno.2.º f;
# RD 1619/2012, art. 6.1.d 2.º y m); la prueba de R3 que pedía una demo sin facturas sin cuota se cambió con la
# aprobación de Juan del 16/12 (docs/21).
CERTIFICACIONES_DEMO = [
    ("Pintura del piso alquilado", 30, {None: 0.5}, ("transferencia", 25)),
    ("Pintura del piso alquilado", 21, {None: 1}, None),
    ("Reforma de local comercial", 10, {None: 0.4}, ("tarjeta", 8)),
    ("Reforma de baño", 3, {"Demoliciones": 1, "Fontanería": 0.5}, None),
    # R9 (RP3): de varios meses. Se emiten todas por orden de fecha con las de arriba (la serie no va hacia atrás).
    ("Reforma integral del piso", 66, {"Demoliciones": 0.8}, ("transferencia", 60)),
    ("Reforma integral del piso", 40, {"Demoliciones": 0.9, "Albañilería": 0.5, "Fontanería": 1},
     ("tarjeta", 33)),
    ("Reforma integral del piso", 18, {"Albañilería": 1, "Electricidad": 0.6}, None),
    ("Reforma de oficina", 35, {None: 0.5}, ("transferencia", 30)),
    ("Reforma de oficina", 7, {None: 1}, ("transferencia", 0)),  # cobrada hoy: sale en la caja de «Hoy»
    ("Cocina con electrodomésticos", 6, {"Demoliciones": 1, "Cocina": 0.8}, None),
    # Aprobado por Juan el 16/12: la promoción, con inversión del sujeto pasivo (sin cuota), una cobrada y otra no.
    ("Albañilería de una promoción de viviendas", 31, {None: 0.3}, ("transferencia", 20)),
    ("Albañilería de una promoción de viviendas", 16, {None: 0.6}, None),
]


def _demo_certificaciones(conn: sqlite3.Connection, ahora: datetime, oficina: int) -> None:
    """R3: certificaciones a origen con su factura al IVA propuesto, y algún cobro. NIF inventados («NIF-DEMO»)."""
    from . import caja
    from . import certificacion_obra as co

    hoy = ahora.date()
    for nombre, dias, partes, cobro in sorted(CERTIFICACIONES_DEMO, key=lambda x: -x[1]):
        o = conn.execute("SELECT * FROM obra WHERE nombre = ?", (nombre,)).fetchone()
        conn.execute("UPDATE cliente SET fiscal_nif = 'NIF-DEMO-' || id, fiscal_direccion = ? WHERE id = ?"
                     " AND fiscal_nif IS NULL", (f"{o['direccion']} · {o['codigo_postal']} {o['municipio']}",
                                                 o["cliente_id"]))
        dia = hoy - timedelta(days=dias)
        momento = datetime.combine(dia, datetime.min.time()).replace(hour=18)
        if o["fin_real"]:  # la factura sale después, pero el periodo llega hasta que terminó la obra
            dia = min(dia, date.fromisoformat(o["fin_real"]))
        previa = co.calcular(conn, o["id"], dia, None, dia)
        origen = {}
        for ln in previa["lineas"]:
            parte = partes.get(ln["capitulo"], partes.get(None))
            if parte is not None:
                origen[ln["linea_id"]] = max(ln["anterior_mil"], round(ln["presupuestado_mil"] * parte))
        tipo = co.calcular(conn, o["id"], dia, origen, dia)["iva"]["propuesto_bp"]
        cid = co.emitir(conn, o["id"], oficina, tipo, dia.isoformat(), origen, momento=momento)
        if cobro:
            forma, dias_cobro = cobro
            total = co.documento(conn, cid)["total_cent"]
            cuando = datetime.combine(hoy - timedelta(days=dias_cobro), datetime.min.time()).replace(hour=12)
            co.cobrar(conn, cid, oficina, [caja.Pago(forma, total)], nota="Pago de la certificación", momento=cuando)


def _demo_presupuesto_obra(conn: sqlite3.Connection, oid: int, nombre: str, oficina: int, alta: datetime,
                           aceptar: bool, rechazar: bool) -> None:
    """R2: el presupuesto de la obra desde el banco, presentado al día siguiente del alta con el IVA propuesto y,
    según la obra, aceptado con la firma del cliente a los cinco días (la cocina, sin la pintura) o rechazado."""
    from . import obras
    from . import presupuesto_obra as po

    def mil(x):
        return None if x is None else round(x * 1000)

    for codigo, cantidad in PRESUPUESTOS_DEMO[nombre]:
        partida = conn.execute("SELECT id FROM partida WHERE codigo = ?", (codigo,)).fetchone()["id"]
        if isinstance(cantidad, list):
            lid = po.anadir_linea(conn, oid, partida_id=partida, momento=alta)
            for comentario, uds, largo, ancho, alto in cantidad:
                po.anadir_medicion(conn, lid, comentario, mil(uds), mil(largo), mil(ancho), mil(alto))
        else:
            po.anadir_linea(conn, oid, partida_id=partida, cantidad_mil=mil(cantidad), momento=alta)
    presentado = alta + timedelta(days=1)
    propuesto = po.ver(conn, oid, presentado.date())["iva"]["propuesto_bp"]
    # Quién contrata y dónde firma (repaso del 22/12): las viviendas, en su casa y pidiendo que se empiece ya.
    tipo = conn.execute("SELECT tipo FROM obra WHERE id = ?", (oid,)).fetchone()[0]
    contrato = "fuera" if tipo in obras.VIVIENDAS else "empresa"
    pid = po.presentar(conn, oid, oficina, propuesto, momento=presentado, contrato=contrato)
    cliente = conn.execute("SELECT c.nombre || ' ' || IFNULL(c.apellidos, '') FROM obra o JOIN cliente c"
                           " ON c.id = o.cliente_id WHERE o.id = ?", (oid,)).fetchone()[0].strip()
    decide = datetime.combine(alta.date() + timedelta(days=5), datetime.min.time()).replace(hour=10)
    if aceptar:
        caps = None
        if nombre == "Reforma de cocina":  # acepta todo menos la pintura
            caps = [c["numero"] for c in po.capitulos_de(conn, pid) if c["nombre"] != "Pintura"]
        po.aceptar(conn, pid, oficina, _b64(firma_demo(oid)), cliente, capitulos=caps, momento=decide,
                   empezar_antes=True if contrato == "fuera" else None)
    elif rechazar:
        po.rechazar(conn, pid, oficina, "Le parece caro", momento=decide)


ENLACE_RESENA_DEMO = "https://resenas.ejemplo.invalid/centro-demo"  # inventado: no lleva a ningún sitio
CORREO_DEMO = "hola@centro-demo.invalid"  # inventado: el correo está en modo de prueba y no sale
EMISOR_DEMO = ("B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")  # NIF y dirección inventados
FISCALES_DEMO = [("Estudio Creativo Inventado SL", "B11111111", "Avenida Ficticia 8, 2.º B · 28000 Ciudad Demo"),
                 ("Consultoría Ejemplo SL", "B22222222", "Plaza Imaginaria 3 · 28000 Ciudad Demo")]


def _demo_caja(conn, rnd, ahora: datetime, clientes: list[int], recepcion: int, servicio_bono: int,
               productos: list[int], facturas_de_tickets: bool = True) -> None:
    """Caja de la demo: datos fiscales, facturas emitidas (simplificadas, completas y una rectificativa), una
    venta anulada y sesiones de bono gastadas. Todo inventado.

    En el taller (T14, TP3) los tickets no se facturan aquí: el taller factura desde la orden (T11) con la misma serie
    y numeración, y una serie no admite facturas con fecha anterior a la última (N13). Las facturas de las órdenes de
    las últimas semanas las hace `_demo_historial_taller`, en orden de fecha."""
    from . import caja, facturacion

    facturacion.datos_emisor(conn, *EMISOR_DEMO)
    con_datos = clientes[4:6]
    for cl, (nombre, nif, direccion) in zip(con_datos, FISCALES_DEMO, strict=True):
        conn.execute("UPDATE cliente SET fiscal_nombre = ?, fiscal_nif = ?, fiscal_direccion = ? WHERE id = ?",
                     (nombre, nif, direccion, cl))

    # Sesiones de bono gastadas desde la caja (sin cita) por las clientas que compraron bono.
    bonos_vendidos = conn.execute("SELECT id, cliente_id FROM bono WHERE anulado = 0 ORDER BY id").fetchall()
    for k, b in enumerate(bonos_vendidos[:3]):
        for veces in range(1 + k % 2):
            momento = (ahora - timedelta(days=8 - 3 * veces - k)).strftime("%Y-%m-%dT11:30")
            if momento < agenda.a_texto(ahora):
                caja.cobrar(conn, momento, recepcion, [caja.Linea("servicio", servicio_bono, bono_id=b["id"])], [],
                            cliente_id=b["cliente_id"])

    # Ventas de mostrador que luego se anulan: una con factura (sale su rectificativa) y otra sin ella.
    # En dental, sin productos, es un servicio cobrado sin cita.
    anular = []
    motivos = ((4, "Producto devuelto sin abrir"), (1, "Cobrado dos veces por error")) if productos else \
        ((4, "Se cobró el tratamiento equivocado"), (1, "Cobrado dos veces por error"))
    for dias, motivo in motivos:
        momento = (ahora - timedelta(days=dias)).strftime("%Y-%m-%dT17:45")
        if productos:
            pid = productos[dias % len(productos)]
            precio = conn.execute("SELECT precio_cent FROM producto WHERE id = ?", (pid,)).fetchone()["precio_cent"]
            linea = caja.Linea("producto", pid)
        else:
            precio = conn.execute("SELECT precio_cent FROM servicio WHERE id = ?", (servicio_bono,)).fetchone()[0]
            linea = caja.Linea("servicio", servicio_bono)
        t = caja.cobrar(conn, momento, recepcion, [linea], [caja.Pago("tarjeta", precio)])
        anular.append((t, motivo, dias))

    # Facturas de lo cobrado: completas para quien tiene datos fiscales, simplificadas para algunos más.
    hasta = agenda.a_texto(ahora)
    tickets = conn.execute("SELECT id, cliente_id, fecha FROM ticket WHERE anulado = 0 AND fecha <= ?"
                           " AND total_cent > 0 ORDER BY fecha, id", (hasta,)).fetchall() if facturas_de_tickets else []
    for t in tickets:
        if t["cliente_id"] in con_datos:
            c = conn.execute("SELECT * FROM cliente WHERE id = ?", (t["cliente_id"],)).fetchone()
            facturacion.emitir(conn, t["id"], recepcion, "completa", facturacion.Destinatario(
                c["fiscal_nombre"], c["fiscal_nif"], c["fiscal_direccion"]))
        elif rnd.random() < .3 or t["id"] == (anular[0][0] if anular else None):
            facturacion.emitir(conn, t["id"], recepcion)
    for t, motivo, dias in anular:
        caja.anular(conn, t, motivo, recepcion, (ahora - timedelta(days=dias)).strftime("%Y-%m-%dT18:10"))


# --- Gastos del centro (C3): facturas de proveedores inventados desde que empieza la demo ---

GASTOS_MENSUALES = [  # (día del mes, categoría, proveedor, concepto, total en céntimos, IVA en pb, forma de pago)
    (1, "alquiler", "Inmobiliaria Ficticia SL", "Alquiler del local", 145200, 2100, "transferencia"),
    (5, "suministros", "Eléctrica Inventada SA", "Luz del mes", 18934, 2100, "domiciliacion"),
    (8, "suministros", "Telefonía Ejemplo SA", "Teléfono e internet", 4840, 2100, "domiciliacion"),
    (10, "personal", "Nóminas del equipo (demo)", "Nóminas y Seguridad Social", 340000, 0, "transferencia"),
    (12, "gestoria", "Asesoría Imaginaria SL", "Cuota mensual de la gestoría", 9680, 2100, "domiciliacion"),
    (15, "banco", "Banco Demo", "Comisiones del datáfono", 3412, 0, "domiciliacion"),
    (20, "producto", "Distribuidora Ficticia de Belleza SL", "Pedido de producto y material", 38720, 2100,
     "transferencia"),
]
GASTOS_SUELTOS = [  # (días atrás, categoría, proveedor, concepto, total, IVA, forma de pago)
    (16, "mantenimiento", "Limpiezas Inventadas SL", "Limpieza a fondo", 12100, 2100, "tarjeta"),
    (9, "publicidad", "Imprenta Ejemplo", "Tarjetas y folletos", 8470, 2100, "tarjeta"),
    (18, "seguros", "Aseguradora Ficticia SA", "Seguro del local (semestre)", 31250, 0, "domiciliacion"),
    (6, "formacion", "Academia Inventada", "Curso de técnicas nuevas", 18150, 2100, "tarjeta"),
    (12, "equipos", "Mobiliario Demo SL", "Silla de trabajo", 26620, 2100, "tarjeta"),
]


def pdf_demo(texto: str) -> bytes:
    """PDF de una página con una línea de texto (factura de proveedor inventada para la demo)."""
    limpio = texto.encode("latin-1", "replace").replace(b"\\", b"").replace(b"(", b"").replace(b")", b"")
    flujo = b"BT /F1 14 Tf 60 760 Td (" + limpio + b") Tj 0 -24 Td (Documento inventado para la demo) Tj ET"
    objetos = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R"
               b" /Resources << /Font << /F1 5 0 R >> >> >>",
               b"<< /Length " + str(len(flujo)).encode() + b" >>\nstream\n" + flujo + b"\nendstream",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    salida = bytearray(b"%PDF-1.4\n")
    posiciones = []
    for i, o in enumerate(objetos, 1):
        posiciones.append(len(salida))
        salida += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    for pos in posiciones:
        salida += f"{pos:010d} 00000 n \n".encode()
    salida += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(salida)


def _demo_gastos(conn: sqlite3.Connection, ahora: datetime, carpeta_archivos: Path | None) -> None:
    from . import gastos

    admin = conn.execute("SELECT id FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()["id"]
    hoy = ahora.date()
    # Desde el primer ticket de la demo: antes el centro inventado no tenía actividad y saldría con pérdidas.
    primero = conn.execute("SELECT MIN(substr(fecha, 1, 10)) FROM ticket").fetchone()[0]
    inicio = date.fromisoformat(primero) if primero else hoy - timedelta(days=21)
    apuntes = []
    for meses_atras in range(4, -1, -1):
        y, m = hoy.year, hoy.month - meses_atras
        while m < 1:
            y, m = y - 1, m + 12
        for dia, *resto in GASTOS_MENSUALES:
            f = date(y, m, dia)
            if inicio <= f <= hoy:
                apuntes.append((f, *resto))
    for dias, *resto in GASTOS_SUELTOS:
        if hoy - timedelta(days=dias) >= inicio:
            apuntes.append((hoy - timedelta(days=dias), *resto))
    for k, (f, cat, prov, concepto, total, iva, forma) in enumerate(sorted(apuntes)):
        adjunto = None
        if carpeta_archivos is not None and k % 3 != 2:  # uno de cada tres, sin documento (se ve el aviso)
            adjunto = _b64(pdf_demo(f"{prov} - {concepto} - {f.strftime('%d/%m/%Y')}"))
        gastos.apuntar(conn, admin, f.isoformat(), cat, prov, total, iva, concepto=concepto,
                       numero_factura=f"F-{f.strftime('%y%m')}-{k + 1:03d}", forma_pago=forma,
                       adjunto_base64=adjunto, carpeta=carpeta_archivos, momento=ahora)


# --- Estética: consentimientos firmados, notas de sesión y fotos antes y después (todo inventado) ---

def _png(ancho: int, alto: int, filas: list[bytes], canales: int = 3) -> bytes:
    """PNG sin librerías: cada fila ya trae sus píxeles (RGB o RGBA)."""
    def trozo(tipo: bytes, datos: bytes) -> bytes:
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))
    cuerpo = zlib.compress(b"".join(b"\x00" + f for f in filas), 6)
    cabecera = struct.pack(">IIBBBBB", ancho, alto, 8, 6 if canales == 4 else 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", cabecera) + trozo(b"IDAT", cuerpo) + trozo(b"IEND", b"")


def firma_demo(semilla: int) -> bytes:
    """Una rúbrica inventada (trazo ondulado), en PNG transparente de 600 × 200 como la del lienzo."""
    import math
    import random

    rnd = random.Random(semilla)
    ancho, alto = 600, 200
    px = [bytearray(ancho * 4) for _ in range(alto)]
    a1, a2, f1, f2 = rnd.uniform(25, 45), rnd.uniform(8, 18), rnd.uniform(.025, .04), rnd.uniform(.08, .13)
    previo = None
    for x in range(60, 540):
        y = 100 + a1 * math.sin(x * f1 + semilla) * math.exp(-(x - 60) / 700) + a2 * math.sin(x * f2)
        puntos = [(x, y)] if previo is None else [(x - 1 + t / 4, previo + (y - previo) * t / 4) for t in range(1, 5)]
        for cx, cy in puntos:
            for dy in range(-2, 3):
                for dx in range(-1, 2):
                    xx, yy = int(cx) + dx, int(cy) + dy
                    if 0 <= xx < ancho and 0 <= yy < alto:
                        px[yy][xx * 4:xx * 4 + 4] = b"\x1f\x23\x28\xff"
        previo = y
    return _png(ancho, alto, [bytes(f) for f in px], canales=4)


def foto_demo(semilla: int, manchas: int) -> bytes:
    """Foto de ejemplo, sin personas: un fondo de tono cálido con manchas suaves (menos en la de «después»)."""
    import random

    rnd = random.Random(semilla)
    ancho, alto = 480, 360
    base = (rnd.randint(214, 232), rnd.randint(176, 192), rnd.randint(150, 166))
    puntos = [(rnd.randint(30, ancho - 30), rnd.randint(30, alto - 30), rnd.randint(5, 13)) for _ in range(manchas)]
    filas = []
    for y in range(alto):
        luz = 1.06 - .16 * y / alto
        fila = bytearray(bytes(min(255, int(c * luz)) for c in base) * ancho)
        for cx, cy, r in puntos:
            if abs(y - cy) < r:
                medio = int((r * r - (y - cy) ** 2) ** .5)
                for x in range(max(0, cx - medio), min(ancho, cx + medio)):
                    i = x * 3
                    fila[i:i + 3] = bytes((max(0, fila[i] - 38), max(0, fila[i + 1] - 50), max(0, fila[i + 2] - 46)))
        filas.append(bytes(fila))
    return _png(ancho, alto, filas)


EXPLICACIONES_DEMO = {
    "estetica": "Explicado en cabina: en qué consiste, número de sesiones orientativo, cuidados antes y después y"
                " alternativas. Texto de la demo.",
    "dental": "Explicado en el gabinete: en qué consiste, alternativas, riesgos frecuentes y cuidados después."
              " Texto de la demo.",
    "fisio": "Explicado en el box: en qué consiste, zonas, molestias que puede notar después y alternativas."
             " Texto de la demo.",
    "psicologia": "Explicado en la primera sesión: cómo trabajamos, número orientativo de sesiones, límites de la"
                  " confidencialidad y alternativas. Texto de la demo.",
    "nutricion": "Explicado en la primera consulta: qué medimos, cada cuánto son las revisiones, cómo es el plan y"
                 " alternativas. Texto de la demo.",
    "veterinaria": "Explicado en consulta: en qué consiste la intervención, anestesia general con intubación,"
                   " riesgo anestésico según edad y analítica previa, ayuno de 8 horas y cuidados en casa después."
                   " Texto de la demo.",
}

NOTAS_DEMO = {  # por servicio: (zona, ajustes, nota); inventado y sin valores clínicos
    "Sesión de fotodepilación": [
        ("Axilas", "Nivel 3 de 5 del equipo de la demo", "Bien tolerada. Algo de rojez que se fue en unos minutos."
         " Próxima sesión en 4 a 6 semanas."),
        ("Piernas", "Nivel 3 de 5 del equipo de la demo", "Menos vello en la parte baja. Le he recordado evitar el sol"
         " los próximos días."),
        ("Ingles", "Nivel 2 de 5 del equipo de la demo", "Zona más sensible: bajado un nivel. Sin molestias al"
         " terminar.")],
    "Peeling químico": [("Rostro", "Producto suave de la demo, 3 minutos",
                         "Piel algo tirante al terminar. Le he dado la pauta de cuidados de casa.")],
    "Micropigmentación de cejas": [("Cejas", "Tono medio de la demo", "Forma acordada con la clienta antes de empezar."
                                    " Retoque en un mes.")],
    "Limpieza facial": [("Rostro", None, "Piel con poros más cerrados que en la visita anterior. Recomendada"
                         " hidratación diaria."),
                        ("Rostro", None, "Zona T con más brillo: le he recomendado una crema más ligera.")],
    "Masaje relajante": [("Espalda", None, "Contractura en el lado derecho: insistir ahí en la próxima sesión.")],
    "Depilación de piernas": [("Piernas", "Cera tibia", "Sin incidencias. Piel algo irritada en la rodilla"
                               " izquierda: le he puesto calmante.")],
    "Manicura": [("Manos", "Esmalte semipermanente, tono nude", "Uñas algo frágiles: le he propuesto un tratamiento"
                  " fortalecedor.")],
    "Pedicura": [("Pies", None, "Durezas en el talón. Le he recomendado crema específica a diario.")],
}


def _demo_consentimientos(conn: sqlite3.Connection, rnd, ahora: datetime, sector: str,
                          menores: dict[int, tuple[list[dict], str | None]] | None = None) -> list[str]:
    """Consentimientos firmados antes de cada tratamiento que los pide, menos el de un cliente que viene hoy por
    primera vez (para que se vea el aviso «Falta firmar»). Devuelve los nombres de consentimiento del perfil.

    `menores` (psicología): cliente -> (progenitores, motivo); firman la versión de menores en su nombre."""
    from . import consentimientos

    menores = menores or {}
    perfil_nombres = [n for n in perfiles.cargar(sector).consentimientos]
    textos = consentimientos.plantillas()
    ahora_txt = agenda.a_texto(ahora)
    citas = [dict(f) for f in conn.execute(
        "SELECT ci.id, ci.cliente_id, ci.persona_id, ci.inicio, ci.fin, ci.estado, se.nombre AS servicio,"
        " se.consentimiento FROM cita ci JOIN servicio se ON se.id = ci.servicio_id"
        " WHERE ci.estado != 'anulada' ORDER BY ci.inicio, ci.id")]
    # Una clienta que viene hoy a un tratamiento con consentimiento y aún no lo ha firmado.
    antes = {(c["cliente_id"], c["consentimiento"]) for c in citas if c["consentimiento"] and c["inicio"] <= ahora_txt}
    de_hoy = [c for c in citas if c["consentimiento"] and c["inicio"][:10] == ahora_txt[:10] and c["inicio"] > ahora_txt
              and (c["cliente_id"], c["consentimiento"]) not in antes]  # primera vez: aún no lo ha firmado
    sin_firmar = (de_hoy[0]["cliente_id"], de_hoy[0]["consentimiento"]) if de_hoy else None
    firmados: set[tuple[int, str]] = set()
    semilla = 1
    for c in citas:
        clave = (c["cliente_id"], c["consentimiento"])
        if not c["consentimiento"] or clave in firmados or clave == sin_firmar:
            continue
        if c["inicio"] > ahora_txt and rnd.random() < .3:
            continue  # lo firmará el día de la sesión
        cuando = min(datetime.fromisoformat(c["inicio"]), ahora) - timedelta(minutes=rnd.randint(8, 20))
        plantilla, firmantes, motivo = c["consentimiento"], None, None
        menor_de = plantilla + consentimientos.SUFIJO_MENORES
        if c["cliente_id"] in menores and menor_de in perfil_nombres:
            plantilla = menor_de
            padres, motivo = menores[c["cliente_id"]]
            firmantes = [{**p, "firma_png_base64": _b64(firma_demo(semilla + 50 * k))} for k, p in enumerate(padres)]
        consentimientos.firmar(conn, c["cliente_id"], plantilla, _b64(firma_demo(semilla)),
                               c["persona_id"], perfil_nombres, momento=cuando, firmantes=firmantes,
                               motivo_un_firmante=motivo,
                               explicacion=EXPLICACIONES_DEMO.get(sector, EXPLICACIONES_DEMO["estetica"])
                               if textos[plantilla]["pide_explicacion"] else None)
        firmados.add(clave)
        semilla += 1
    return perfil_nombres


def _demo_estetica(conn: sqlite3.Connection, rnd, ahora: datetime, profesionales: list[int],
                   carpeta_archivos: Path | None) -> None:
    """Lo que hace creíble un centro de estética: consentimientos firmados antes de cada tratamiento que los
    pide (menos el de una clienta que viene hoy, para que se vea el aviso), notas de las sesiones hechas y fotos
    antes y después de tres clientas (si hay carpeta de archivos)."""
    from . import archivos, consentimientos, sesiones

    perfil_nombres = _demo_consentimientos(conn, rnd, ahora, "estetica")
    citas = [dict(f) for f in conn.execute(
        "SELECT ci.id, ci.cliente_id, ci.persona_id, ci.inicio, ci.fin, ci.estado, se.nombre AS servicio,"
        " se.consentimiento FROM cita ci JOIN servicio se ON se.id = ci.servicio_id"
        " WHERE ci.estado != 'anulada' ORDER BY ci.inicio, ci.id")]

    # Notas de las sesiones hechas (no de todas, como en la vida real).
    for c in citas:
        if c["estado"] != "hecha" or rnd.random() < .35:
            continue
        if c["servicio"] not in NOTAS_DEMO:
            continue
        zona, ajustes, texto = rnd.choice(NOTAS_DEMO[c["servicio"]])
        sesiones.escribir(conn, c["cliente_id"], c["persona_id"], texto, cita_id=c["id"], zona=zona,
                          ajustes=ajustes, momento=datetime.fromisoformat(c["fin"]) + timedelta(minutes=5))

    # Fotos antes y después: tres clientas con varias sesiones hechas, con su autorización firmada antes.
    if carpeta_archivos is None:
        return
    zonas = {"Sesión de fotodepilación": "Axilas", "Limpieza facial": "Rostro", "Peeling químico": "Rostro"}
    por_cliente: dict[tuple[int, str], list[dict]] = {}
    for c in citas:
        if c["estado"] == "hecha" and c["servicio"] in zonas:
            por_cliente.setdefault((c["cliente_id"], zonas[c["servicio"]]), []).append(c)
    elegidas, vistas = [], set()
    for (cl, zona), cs in sorted(por_cliente.items(), key=lambda x: (-len(x[1]), x[0])):
        if len(cs) >= 2 and cl not in vistas and len(elegidas) < 3:
            elegidas.append((cl, zona, cs))
            vistas.add(cl)
    for k, (cl, zona, cs) in enumerate(elegidas):
        primera, ultima = cs[0], cs[-1]
        firmado = datetime.fromisoformat(primera["inicio"]) - timedelta(minutes=25)
        consentimientos.firmar(conn, cl, archivos.CONSENTIMIENTO_FOTOS, _b64(firma_demo(100 + k)),
                               primera["persona_id"], perfil_nombres, momento=firmado)
        tomas = [("foto_antes", primera, 46)]
        if len(cs) >= 3:  # una intermedia para ver la evolución
            tomas.append(("foto_despues", cs[len(cs) // 2], 26))
        tomas.append(("foto_despues", ultima, 12 + 4 * k))
        for tipo, cita, manchas in tomas:
            archivos.guardar(conn, carpeta_archivos, cl, tipo, _b64(foto_demo(200 + k, manchas)),
                             cita["persona_id"], zona=zona, cita_id=cita["id"],
                             momento=datetime.fromisoformat(cita["fin"]) - timedelta(minutes=2))


def _b64(datos: bytes) -> str:
    import base64

    return base64.b64encode(datos).decode("ascii")


# --- Dental: odontogramas, planes en todos sus estados, presupuestos firmados y fotos clínicas (inventado) ---

def foto_dental_demo(semilla: int, zona: str, mejora: int = 0) -> bytes:
    """Imagen de ejemplo sin personas: formas redondeadas claras sobre fondo rosado (o en grises si es una
    radiografía). `mejora` aclara las formas para la foto de «después»."""
    import random

    rnd = random.Random(semilla)
    ancho, alto = 480, 320
    radio = zona == "Radiografía"
    fondo = (38, 40, 46) if radio else (rnd.randint(196, 212), rnd.randint(120, 136), rnd.randint(132, 146))
    formas = []
    n = 8
    for i in range(n):
        cx = 40 + i * (ancho - 80) // (n - 1)
        for arriba in (True, False):
            tono = 150 + rnd.randint(0, 40) + mejora * 12 if radio else 206 + rnd.randint(0, 22) + mejora * 6
            formas.append((cx, 112 if arriba else 208, 22, 40, min(tono, 252)))
    filas = []
    for y in range(alto):
        fila = bytearray(bytes(fondo) * ancho)
        for cx, cy, rx, ry, tono in formas:
            if abs(y - cy) < ry:
                medio = int(rx * (1 - ((y - cy) / ry) ** 4) ** .25)
                for x in range(max(0, cx - medio), min(ancho, cx + medio)):
                    color = (tono, tono, tono) if radio else (tono, tono - 6, tono - 22)
                    fila[x * 3:x * 3 + 3] = bytes(color)
        filas.append(bytes(fila))
    return _png(ancho, alto, filas)


# Hallazgos de ejemplo: (pieza, cara, estado). Obturaciones, coronas y endodoncias de antes; caries por tratar.
HALLAZGOS_DEMO = [
    [(18, "", "ausente"), (28, "", "ausente"), (16, "O", "obturacion"), (26, "O", "caries"), (26, "M", "caries"),
     (36, "", "endodoncia"), (36, "", "corona"), (46, "O", "caries"), (47, "D", "caries"), (38, "", "extraer"),
     (14, "V", "fractura"), (11, "", "fractura")],
    [(17, "O", "obturacion"), (37, "O", "sellador"), (47, "O", "sellador"), (25, "D", "caries"), (46, "", "implante")],
    [(16, "", "corona"), (24, "M", "obturacion"), (35, "O", "caries"), (48, "", "ausente"), (38, "", "ausente")],
    [(21, "", "endodoncia"), (21, "", "corona"), (45, "O", "obturacion"), (15, "O", "caries")],
    [(36, "O", "obturacion"), (36, "D", "obturacion"), (26, "", "extraer"), (27, "O", "caries")],
]


def _demo_dental(conn: sqlite3.Connection, rnd, ahora: datetime, profesionales: list[int],
                 carpeta_archivos: Path | None) -> None:
    """Lo que hace creíble una clínica dental: consentimientos firmados, odontogramas con hallazgos e historial,
    planes en todos sus estados (borrador, presupuesto por decidir, aceptado y firmado a medias, terminado y
    rechazado) y fotos clínicas de dos pacientes. Todo inventado."""
    from . import archivos, caja, odontograma, planes

    _demo_consentimientos(conn, rnd, ahora, "dental")
    perfil = perfiles.cargar("dental")
    propuestas = {k: v.model_dump() for k, v in perfil.hallazgo_tratamiento.items()}
    servicios = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM servicio")}
    hoy = ahora.date()
    # Pacientes con más visitas atendidas: los que tienen historia en la clínica.
    pacientes = [f["cliente_id"] for f in conn.execute(
        "SELECT cliente_id, COUNT(*) AS n FROM cita WHERE estado = 'hecha' GROUP BY cliente_id"
        " ORDER BY n DESC, cliente_id LIMIT 24")]
    doctor = profesionales[0]

    def en(dias: int, hora: str = "10:00") -> datetime:
        return datetime.fromisoformat(f"{(hoy - timedelta(days=dias)).isoformat()}T{hora}")

    # Odontogramas: la revisión inicial hace unos meses; algunos hallazgos ya tratados después.
    for k, cl in enumerate(pacientes):
        hallazgos = HALLAZGOS_DEMO[k % len(HALLAZGOS_DEMO)]
        if k >= len(HALLAZGOS_DEMO):  # el resto, con una parte de los hallazgos para que no sean iguales
            hallazgos = [x for i, x in enumerate(hallazgos) if (i + k) % 3]
        inicio = en(120 - k)
        for i, (pieza, cara, estado) in enumerate(hallazgos):
            odontograma.anotar(conn, cl, profesionales[k % len(profesionales)], pieza, estado, cara=cara,
                               momento=(inicio + timedelta(minutes=i)).isoformat(timespec="seconds"),
                               nota="Revisión inicial" if i == 0 else None)

    def plan(cl: int, titulo: str, dias: int, extra: list[tuple[str, int | None, str, int]] = ()) -> int:
        pid = planes.crear(conn, cl, doctor, titulo)
        conn.execute("UPDATE plan_tratamiento SET creado = ? WHERE id = ?",
                     (en(dias, "10:30").isoformat(timespec="seconds"), pid))
        planes.desde_odontograma(conn, pid, propuestas)
        for nombre, pieza, cara, fase in extra:
            planes.anadir_linea(conn, pid, servicios[nombre], fase=fase, pieza=pieza, cara=cara or None)
        return pid

    def presentar(pid: int, dias: int) -> None:
        planes.presentar(conn, pid, doctor, dia=(hoy - timedelta(days=dias)).isoformat())

    resultado = {"Empaste": "obturacion", "Extracción simple": "ausente", "Corona": "corona",
                 "Endodoncia": "endodoncia", "Implante": "implante"}

    def hacer(pid: int, cuantas: int, dias: int) -> None:
        lineas = [ln for ln in planes.ver(conn, pid)["lineas"] if ln["estado"] == "aceptada"][:cuantas]
        for i, ln in enumerate(lineas):
            nombre = next(n for n, x in servicios.items() if x == ln["servicio_id"])
            estado = resultado.get(nombre) if ln["pieza"] else None
            if estado and ln["cara"] == "" and estado == "obturacion":
                estado = None  # varias caras: el resultado se anota a mano en cada una
            if estado and ln["cara"] and estado not in odontograma.ESTADOS_CARA:
                estado = None
            planes.marcar_hecha(conn, ln["id"], doctor, estado_odontograma=estado,
                                momento=en(dias - 7 * i, "11:15").isoformat(timespec="seconds"))

    def firmar(pid: int, dias: int, semilla: int, solo: int | None = None) -> None:
        lineas = planes.ver(conn, pid)["lineas"]
        aceptadas = None if solo is None else [ln["id"] for ln in lineas[:solo]]
        planes.aceptar_firmado(conn, pid, doctor, aceptadas, _b64(firma_demo(300 + semilla)),
                               momento=en(dias, "12:05"))

    if len(pacientes) < 6:
        return
    # 1. Plan aceptado y firmado, a medias: lo de la fase 1 hecho en parte, la corona pendiente.
    p1 = plan(pacientes[0], "Rehabilitación y caries", 40, [("Limpieza dental", None, "", 1)])
    presentar(p1, 40)
    firmar(p1, 38, 1)
    hacer(p1, 3, 30)
    # 2. Presupuesto presentado hace unos días, por decidir.
    p2 = plan(pacientes[1], "Caries y revisión", 6, [("Limpieza dental", None, "", 1)])
    presentar(p2, 5)
    # 3. Plan terminado hace tiempo, firmado en su día.
    p3 = plan(pacientes[2], "Caries y limpieza", 95, [("Limpieza dental", None, "", 1)])
    presentar(p3, 95)
    firmar(p3, 94, 3)
    hacer(p3, 10, 85)
    # Lo hecho de ese plan se cobró en su día, cada tratamiento enlazado con su línea del plan (C2). Lo hecho del
    # plan 1 queda sin cobrar, para que se vea «Hecho sin cobrar» en la ficha.
    recep = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()["id"]
    for ln in planes.ver(conn, p3)["lineas"]:
        if ln["estado"] == "hecha":
            pagos = [caja.Pago("tarjeta", ln["precio_cent"])] if ln["precio_cent"] else []
            caja.cobrar(conn, ln["hecha_en"][:16], recep, [caja.Linea("servicio", ln["servicio_id"],
                        plan_linea_id=ln["id"])], pagos, cliente_id=pacientes[2])
    # 4. Rechazado (el paciente prefirió pensarlo).
    p4 = plan(pacientes[3], "Endodoncia y corona", 60, [("Endodoncia", 15, "", 2), ("Corona", 15, "", 3)])
    presentar(p4, 60)
    planes.decidir(conn, p4, doctor, aceptadas=[], dia=(hoy - timedelta(days=55)).isoformat())
    # 5. Borrador a medio hacer.
    plan(pacientes[4], "Propuesta tras la revisión", 1)
    # 6. Aceptado en parte (el blanqueamiento, no) y firmado; nada hecho todavía.
    p6 = plan(pacientes[5], "Plan con blanqueamiento", 12, [("Blanqueamiento", None, "", 2)])
    presentar(p6, 12)
    firmar(p6, 10, 6, solo=max(1, len(planes.ver(conn, p6)["lineas"]) - 1))
    # Más pacientes con tratamientos pendientes, para que la clínica tenga cartera.
    for k, cl in enumerate(pacientes[6:14]):
        pid = plan(cl, "Plan de tratamiento", 30 + k)
        if not planes.ver(conn, pid)["lineas"]:
            planes.anadir_linea(conn, pid, servicios["Limpieza dental"])
        presentar(pid, 30 + k)
        firmar(pid, 28 + k, 10 + k)
        if k % 2:
            hacer(pid, 1, 20 + k)

    # Fotos clínicas de dos pacientes: sonrisa antes y después del tratamiento y una radiografía.
    if carpeta_archivos is None:
        return
    for k, cl in enumerate(pacientes[:2]):
        tomas = [("foto_antes", "Sonrisa", 0, 40), ("foto_despues", "Sonrisa", 2, 8),
                 ("foto_antes", "Radiografía", 0, 40), ("foto_antes", "Arcada superior", 0, 40)]
        for i, (tipo, zona, mejora, dias) in enumerate(tomas):
            if k and i >= 2:
                break
            archivos.guardar(conn, carpeta_archivos, cl, tipo, _b64(foto_dental_demo(400 + 10 * k + i, zona, mejora)),
                             doctor, zona=zona, momento=en(dias - k, "10:20"))


# --- Fisio (C5): historia clínica, evolución con escala de dolor y ejercicios. Todo inventado y sin pautas clínicas
# reales: los textos solo sirven para que la pantalla se vea llena.
CASOS_FISIO = [  # (motivo, zona, antecedentes, hábitos, objetivos)
    ("Dolor lumbar desde hace tres semanas al agacharse", "Zona lumbar", "Episodios parecidos hace dos años.",
     "Trabaja sentada muchas horas.", "Volver a agacharse sin dolor y caminar una hora."),
    ("Dolor en el hombro derecho al levantar el brazo", "Hombro derecho", "Sin operaciones.",
     "Juega al pádel dos veces por semana.", "Volver a jugar al pádel en un mes."),
    ("Molestias en la rodilla izquierda al correr", "Rodilla izquierda", "Esguince de tobillo izquierdo hace años.",
     "Corre tres días por semana.", "Terminar una carrera de 10 km sin molestias."),
    ("Dolor de cuello y cabeza al final del día", "Cervical", "Sin antecedentes de interés.",
     "Muchas horas con el ordenador y poco descanso.", "Pasar el día de trabajo sin dolor de cabeza."),
    ("Recuperación tras esguince de tobillo", "Tobillo derecho", "Primer esguince.",
     "Juega al fútbol los fines de semana.", "Volver a entrenar con el equipo."),
]
EVOLUCION_FISIO = [  # notas de evolución inventadas, sin dosis ni pautas
    "Mejor que la semana pasada. Trabajo manual y ejercicios activos; los hace en casa casi todos los días.",
    "Refiere menos molestia por la mañana. Se progresa en los ejercicios y se revisa cómo los hace.",
    "Buena tolerancia a la sesión. Le he recordado no forzar si el dolor sube durante el ejercicio.",
    "Ha tenido un día malo tras un esfuerzo en el trabajo. Sesión más suave; seguimos con el plan.",
    "Se mueve con más soltura. Valoramos espaciar las sesiones si sigue así.",
]
EJERCICIOS_DEMO = [  # (nombre, zona, cómo se hace, series, repeticiones); descripciones generales escritas para la demo
    ("Puente de glúteo", "Zona lumbar", "Tumbado boca arriba con las rodillas dobladas, sube la cadera despacio hasta"
     " alinear tronco y muslos y baja sin prisa.", 3, "10 repeticiones"),
    ("Gato y camello", "Zona lumbar", "A cuatro patas, redondea la espalda mirando al ombligo y luego húndela"
     " suavemente mirando al frente. Movimiento lento y sin dolor.", 2, "10 repeticiones"),
    ("Rodillas al pecho", "Zona lumbar", "Tumbado boca arriba, lleva una rodilla al pecho con ayuda de las manos y"
     " mantén la postura respirando tranquilo. Cambia de pierna.", 2, "30 segundos por lado"),
    ("Péndulo de hombro", "Hombro", "Apoya la mano sana en una mesa, deja colgar el brazo y haz círculos pequeños"
     " dejando que el peso del brazo haga el movimiento.", 2, "1 minuto"),
    ("Rotación externa con banda", "Hombro", "Codo pegado al cuerpo y doblado, sujeta la banda y abre el antebrazo"
     " hacia fuera sin separar el codo. Vuelve despacio.", 3, "12 repeticiones"),
    ("Retracción de barbilla", "Cervical", "Sentado con la espalda apoyada, lleva la barbilla hacia atrás como"
     " haciendo papada, sin bajar la cabeza. Mantén y suelta.", 2, "10 de 5 segundos"),
    ("Estiramiento del trapecio", "Cervical", "Sentado, inclina la cabeza hacia un lado llevando la oreja al hombro"
     " sin subirlo. Mantén notando un estiramiento suave.", 2, "30 segundos por lado"),
    ("Sentadilla a la silla", "Rodilla", "De pie delante de una silla, baja como para sentarte hasta rozarla y sube"
     " empujando con los talones. Rodillas en la línea de los pies.", 3, "10 repeticiones"),
    ("Extensión de rodilla sentado", "Rodilla", "Sentado en una silla, estira la rodilla del todo, mantén un momento"
     " y baja despacio.", 3, "12 repeticiones"),
    ("Equilibrio sobre un pie", "Tobillo", "De pie junto a una pared por seguridad, levanta un pie y mantén el"
     " equilibrio sin apoyarte. Si es fácil, cierra los ojos.", 3, "30 segundos"),
    ("Elevación de talones", "Tobillo", "De pie, sube de puntillas despacio y baja controlando. Puedes apoyar las"
     " manos en una pared.", 3, "15 repeticiones"),
    ("Respiración diafragmática", None, "Tumbado con una mano en el pecho y otra en la tripa, toma aire por la nariz"
     " llevándolo a la tripa y suéltalo despacio por la boca.", None, "5 minutos"),
]
# Dibujos esquemáticos de la demo (D5): una figura de palitos por postura, hecha aquí sin librerías. Cada postura es
# (cabeza, segmentos del cuerpo, segmentos del mueble) en un lienzo de 240 × 160 con el suelo en y = 142.
POSTURAS_DEMO = {
    "puente": ((38, 124), [(52, 130, 112, 100), (112, 100, 158, 96), (158, 96, 176, 140), (52, 130, 92, 138)], []),
    "cuatro_patas": ((58, 66), [(76, 78, 160, 80), (80, 80, 82, 140), (160, 80, 160, 140), (160, 140, 204, 140)], []),
    "rodilla_pecho": ((36, 126), [(50, 132, 130, 134), (130, 134, 204, 136), (130, 134, 104, 98), (104, 98, 134, 110),
                                  (62, 132, 102, 102)], []),
    "pendulo": ((92, 52), [(104, 62, 164, 76), (164, 76, 176, 140), (164, 76, 150, 140), (112, 66, 112, 116),
                           (110, 66, 196, 80)], [(186, 82, 226, 82), (222, 82, 222, 140)]),
    "banda": ((120, 30), [(120, 44, 120, 96), (120, 96, 106, 140), (120, 96, 134, 140), (120, 54, 104, 82),
                          (104, 82, 76, 76), (120, 54, 112, 84), (112, 84, 140, 86)], [(76, 76, 40, 70)]),
    "sentado": ((112, 34), [(112, 48, 116, 98), (116, 98, 156, 98), (156, 98, 156, 140), (114, 58, 132, 86)],
                [(96, 100, 150, 100), (100, 100, 100, 140), (146, 100, 146, 140), (96, 100, 92, 50)]),
    "trapecio": ((124, 32), [(112, 48, 116, 98), (116, 98, 156, 98), (156, 98, 156, 140), (114, 58, 132, 86)],
                 [(96, 100, 150, 100), (100, 100, 100, 140), (146, 100, 146, 140), (96, 100, 92, 50)]),
    "extension": ((112, 34), [(112, 48, 116, 98), (116, 98, 156, 98), (156, 98, 198, 92), (114, 58, 132, 86)],
                  [(96, 100, 150, 100), (100, 100, 100, 140), (146, 100, 146, 140), (96, 100, 92, 50)]),
    "sentadilla": ((114, 48), [(118, 60, 128, 104), (128, 104, 162, 108), (162, 108, 152, 140), (120, 68, 168, 70)],
                   [(84, 108, 124, 108), (88, 108, 88, 140), (120, 108, 120, 140), (84, 108, 80, 60)]),
    "un_pie": ((120, 30), [(120, 44, 120, 96), (120, 96, 112, 140), (120, 96, 142, 114), (142, 114, 130, 126),
                           (120, 54, 96, 84), (120, 54, 146, 84)], []),
    "puntillas": ((120, 26), [(120, 40, 120, 92), (120, 92, 112, 132), (120, 92, 130, 132), (112, 132, 104, 140),
                              (130, 132, 138, 140), (120, 52, 160, 52)], [(170, 20, 170, 142)]),
    "tumbado": ((36, 126), [(50, 132, 130, 134), (130, 134, 204, 136), (70, 132, 96, 118), (96, 118, 112, 124)], []),
}
POSTURA_EJERCICIO = {"Puente de glúteo": "puente", "Gato y camello": "cuatro_patas",
                     "Rodillas al pecho": "rodilla_pecho",
                     "Péndulo de hombro": "pendulo", "Rotación externa con banda": "banda",
                     "Retracción de barbilla": "sentado", "Estiramiento del trapecio": "trapecio",
                     "Sentadilla a la silla": "sentadilla", "Extensión de rodilla sentado": "extension",
                     "Equilibrio sobre un pie": "un_pie", "Elevación de talones": "puntillas"}


def dibujo_ejercicio_demo(postura: str) -> bytes:
    """PNG de 240 × 160 con la figura de la postura en el color de acento, el mueble en gris y el suelo."""
    ancho, alto = 240, 160
    pix = bytearray(b"\xff" * ancho * alto * 3)

    def punto(x: float, y: float, r: float, color: tuple[int, int, int]) -> None:
        for yy in range(int(y - r), int(y + r) + 1):
            for xx in range(int(x - r), int(x + r) + 1):
                if 0 <= xx < ancho and 0 <= yy < alto and (xx - x) ** 2 + (yy - y) ** 2 <= r * r:
                    i = (yy * ancho + xx) * 3
                    pix[i:i + 3] = bytes(color)

    def linea(x0, y0, x1, y1, r, color) -> None:
        pasos = max(abs(x1 - x0), abs(y1 - y0), 1)
        for k in range(pasos + 1):
            punto(x0 + (x1 - x0) * k / pasos, y0 + (y1 - y0) * k / pasos, r, color)

    cabeza, cuerpo, mueble = POSTURAS_DEMO[postura]
    linea(10, 142, 230, 142, 1.2, (200, 200, 196))
    for seg in mueble:
        linea(*seg, 2.2, (150, 152, 160))
    for seg in cuerpo:
        linea(*seg, 3.6, (10, 107, 118))
    punto(*cabeza, 10, (10, 107, 118))
    return _png(ancho, alto, [bytes(pix[f * ancho * 3:(f + 1) * ancho * 3]) for f in range(alto)])


ZONA_EJERCICIOS = {"Zona lumbar": "Zona lumbar", "Hombro derecho": "Hombro", "Rodilla izquierda": "Rodilla",
                   "Cervical": "Cervical", "Tobillo derecho": "Tobillo"}


def _demo_fisio(conn: sqlite3.Connection, rnd, ahora: datetime, profesionales: list[int], sector: str,
                carpeta_archivos: Path | None = None) -> None:
    """Lo que hace creíble una clínica de fisio: consentimientos firmados (menos uno de hoy, para ver el aviso),
    historia clínica con valoración, evolución de cada sesión con la escala de dolor bajando poco a poco,
    biblioteca de ejercicios y planes entregados."""
    from . import ejercicios, historia, sesiones

    _demo_consentimientos(conn, rnd, ahora, sector)
    ahora_txt = agenda.a_texto(ahora)
    for nombre, zona, desc, series, reps in EJERCICIOS_DEMO:
        ejercicios.crear(conn, nombre, desc, profesionales[0], zona=zona, series=series, repeticiones=reps,
                         momento=ahora - timedelta(days=60))
    biblio = {e["nombre"]: e for e in ejercicios.biblioteca(conn)}
    if carpeta_archivos is not None:  # dibujos de ejemplo (D5); la respiración se queda sin, para ver cómo sale
        for nombre, postura in POSTURA_EJERCICIO.items():
            ejercicios.poner_imagen(conn, carpeta_archivos, biblio[nombre]["id"],
                                    _b64(dibujo_ejercicio_demo(postura)))
    citas = [dict(f) for f in conn.execute(
        "SELECT ci.id, ci.cliente_id, ci.persona_id, ci.inicio, ci.fin, ci.estado FROM cita ci"
        " WHERE ci.estado != 'anulada' ORDER BY ci.inicio, ci.id")]
    por_cliente: dict[int, list[dict]] = {}
    for c in citas:
        por_cliente.setdefault(c["cliente_id"], []).append(c)
    for k, (cl, cs) in enumerate(sorted(por_cliente.items())):
        motivo, zona, antecedentes, habitos, objetivos = CASOS_FISIO[k % len(CASOS_FISIO)]
        primera = cs[0]
        inicio = datetime.fromisoformat(primera["inicio"])
        historia.guardar(conn, cl, primera["persona_id"], {
            "motivo": motivo, "antecedentes": antecedentes, "habitos": habitos, "objetivos": objetivos,
            "alergias": "Látex" if k % 9 == 4 else ("Ninguna conocida" if k % 2 else None),
            "medicacion": "Analgésico ocasional (dato inventado)" if k % 7 == 3 else None,
            "exploracion": f"{zona}: movilidad algo limitada y dolor a la presión. Texto inventado para la demo.",
        }, momento=min(inicio, ahora) - timedelta(minutes=5))
        hechas = [c for c in cs if c["estado"] == "hecha" and c["inicio"] < ahora_txt]
        dolor = rnd.randint(6, 8)
        for i, c in enumerate(hechas):
            if i and rnd.random() < .2:
                continue  # no todas las sesiones llevan nota, como en la vida real
            sesiones.escribir(conn, cl, c["persona_id"], EVOLUCION_FISIO[(k + i) % len(EVOLUCION_FISIO)],
                              cita_id=c["id"], zona=zona, dolor=dolor,
                              momento=datetime.fromisoformat(c["fin"]) + timedelta(minutes=5))
            dolor = max(0, min(10, dolor - rnd.choice([0, 1, 1, 2]) + (1 if rnd.random() < .12 else 0)))
        if len(hechas) >= 2 and k % 3 != 2:
            propios = [e for e in biblio.values() if e["zona"] == ZONA_EJERCICIOS[zona]]
            extra = biblio["Respiración diafragmática"]
            ejercicios.entregar(conn, cl, hechas[0]["persona_id"], f"{zona} · semana 1",
                                [{"ejercicio_id": e["id"], "frecuencia": "Todos los días"} for e in propios]
                                + [{"ejercicio_id": extra["id"], "frecuencia": "Antes de dormir"}],
                                indicaciones="Hazlos sin dolor: una molestia suave es normal, un dolor que sube no.",
                                momento=datetime.fromisoformat(hechas[0]["fin"]) + timedelta(minutes=10))


# Psicología (D1): casos inventados, sin ningún dato de una persona real. (motivo, antecedentes, hábitos, objetivos)
CASOS_PSICOLOGIA = [
    ("Ansiedad en el trabajo desde hace unos meses", "Sin tratamiento psicológico previo (inventado).",
     "Duerme mal entre semana; hace deporte dos días.", "Reconocer las señales y tener herramientas propias."),
    ("Duelo por una pérdida reciente", "Nada relevante (inventado).", "Ha dejado de quedar con sus amigos.",
     "Volver a su rutina a su ritmo."),
    ("Dificultades de pareja y comunicación", "Terapia individual hace años (inventado).",
     "Trabajan los dos a turnos.", "Hablar de los conflictos sin escalar."),
    ("Bajo estado de ánimo y poca energía", "Sin antecedentes (inventado).", "Pasa mucho tiempo solo en casa.",
     "Recuperar actividades que le gustaban."),
    ("Estrés por oposiciones", "Nada relevante (inventado).", "Estudia muchas horas seguidas.",
     "Organizar el estudio y el descanso."),
]
# Notas por tipo de sesión, para que casen con la cita (D2). Todo inventado.
NOTAS_PSICOLOGIA = {
    "Primera consulta": [
        "Primera sesión: encuadre, confidencialidad y motivo de consulta. Buena disposición. Texto inventado.",
    ],
    "Sesión de seguimiento": [
        "Revisamos el registro de la semana. Identifica dos situaciones disparadoras. Texto inventado.",
        "Trabajamos respiración y reestructuración de un pensamiento automático. Tarea para casa. Texto inventado.",
        "Refiere mejoría en el sueño. Repasamos la tarea; cuesta mantenerla los fines de semana. Texto inventado.",
        "Sesión centrada en planificar actividades agradables. Se va con un plan sencillo. Texto inventado.",
    ],
    "Terapia de pareja": [
        "Sesión conjunta: cada uno cuenta qué espera de la terapia. Acordamos normas para hablar. Texto inventado.",
        "Practicamos turnos de palabra en un conflicto reciente. Mejor escucha que la semana pasada. Texto inventado.",
    ],
    "Sesión online": [
        "Sesión por videollamada sin incidencias. Repasamos la tarea y ajustamos la siguiente. Texto inventado.",
        "Videollamada: buena conexión, habla desde un sitio tranquilo. Seguimos con el plan acordado. Texto inventado.",
    ],
}
# Menores (PS4): motivo de consulta propio y quién firma por ellos. Nombres inventados.
CASOS_MENORES = [
    ("Ansiedad ante los exámenes y dolores de tripa antes del colegio", "Nada relevante (inventado).",
     "Duerme bien; deja de comer en época de exámenes.", "Que vaya al colegio más tranquilo."),
    ("Rabietas y peleas en casa desde la separación de los padres", "Sin tratamiento previo (inventado).",
     "Pasa semanas alternas con cada progenitor.", "Que pueda poner nombre a lo que siente."),
]
FIRMANTES_MENORES = [
    ([{"nombre": "Progenitora Inventada Uno", "relacion": "Madre"},
      {"nombre": "Progenitor Inventado Uno", "relacion": "Padre"}], None),
    ([{"nombre": "Progenitora Inventada Dos", "relacion": "Madre"}],
     "Tiene la patria potestad en exclusiva por resolución judicial (dato inventado para la demo)."),
]
TAREAS_DEMO = [
    ("Registro de pensamientos", "Cuando notes que te agobias, apunta en una hoja: qué pasaba, qué pensaste, qué"
     " sentiste (del 0 al 10) y qué hiciste. Una línea por situación; no hace falta escribir mucho."),
    ("Actividades agradables", "Elige tres cosas pequeñas que antes te gustaban (pasear, llamar a alguien, cocinar"
     " algo). Ponles día y hora en la semana y apunta después cómo te has sentido del 0 al 10."),
    ("Respiración diafragmática", "Dos veces al día, cinco minutos: una mano en el pecho y otra en la tripa. Coge"
     " aire por la nariz en 4 tiempos notando que sube la tripa, y suéltalo por la boca en 6."),
    ("Diario de sueño", "Cada mañana apunta a qué hora te acostaste, cuánto tardaste en dormirte, si te despertaste"
     " y cómo has descansado del 0 al 10. Tráelo a la próxima sesión."),
    ("Turnos de palabra (pareja)", "Una vez esta semana, 20 minutos: uno habla de algo que le preocupa y el otro solo"
     " escucha y resume lo que ha entendido. Luego cambiáis. Sin resolver nada todavía."),
]
ENLACE_VIDEO_DEMO = "https://videollamada.ejemplo.invalid/sala-{}"  # inventado: no lleva a ningún sitio


def _demo_psicologia(conn: sqlite3.Connection, rnd, ahora: datetime, sector: str) -> None:
    """Centro de psicología creíble: consentimientos firmados (dos menores, por sus progenitores), historia
    común, notas confidenciales de cada sesión cifradas con la clave de quien atiende y acordes con el tipo de
    sesión, enlaces de videollamada, plantillas de tareas y tareas entregadas."""
    from . import confidencial, historia, tareas, videollamada

    ahora_txt = agenda.a_texto(ahora)
    profesionales = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    for k, pid in enumerate(profesionales[:-1]):  # la última aún no lo ha puesto: se ve el aviso en la cita
        videollamada.cambiar(conn, pid, ENLACE_VIDEO_DEMO.format(k + 1))
    por_cliente: dict[int, list[dict]] = {}
    for f in conn.execute("SELECT ci.id, ci.cliente_id, ci.persona_id, ci.inicio, ci.fin, ci.estado,"
                          " se.nombre AS servicio FROM cita ci JOIN servicio se ON se.id = ci.servicio_id"
                          " WHERE ci.estado != 'anulada' ORDER BY ci.inicio, ci.id"):
        por_cliente.setdefault(f["cliente_id"], []).append(dict(f))
    # Dos menores (13 y 15 años): clientes sin terapia de pareja ni online, con alguna sesión ya hecha.
    candidatos = [cl for cl, cs in sorted(por_cliente.items())
                  if not any(c["servicio"] in ("Terapia de pareja", "Sesión online") for c in cs)
                  and any(c["estado"] == "hecha" for c in cs)][:2]
    menores = {}
    for k, cl in enumerate(candidatos):
        nac = date(ahora.year - (13 + 2 * k), 3 + k, 14)
        conn.execute("UPDATE cliente SET fecha_nacimiento = ? WHERE id = ?", (nac.isoformat(), cl))
        menores[cl] = FIRMANTES_MENORES[k]
    _demo_consentimientos(conn, rnd, ahora, sector, menores=menores)

    for nombre, texto in TAREAS_DEMO:
        tareas.crear_plantilla(conn, nombre, texto, profesionales[0], momento=ahora - timedelta(days=60))
    plantillas = {p["titulo"]: p["id"] for p in tareas.plantillas(conn)}
    para_tipo = {"Terapia de pareja": "Turnos de palabra (pareja)"}

    for k, (cl, cs) in enumerate(sorted(por_cliente.items())):
        if cl in menores:
            motivo, antecedentes, habitos, objetivos = CASOS_MENORES[candidatos.index(cl)]
        elif any(c["servicio"] == "Terapia de pareja" for c in cs):
            motivo, antecedentes, habitos, objetivos = CASOS_PSICOLOGIA[2]
        else:
            motivo, antecedentes, habitos, objetivos = [x for i, x in enumerate(CASOS_PSICOLOGIA) if i != 2][k % 4]
        primera = cs[0]
        historia.guardar(conn, cl, primera["persona_id"], {
            "motivo": motivo, "antecedentes": antecedentes, "habitos": habitos, "objetivos": objetivos},
            momento=min(datetime.fromisoformat(primera["inicio"]), ahora) - timedelta(minutes=5))
        hechas = [c for c in cs if c["estado"] == "hecha" and c["inicio"] < ahora_txt]
        vistas: dict[str, int] = {}
        for i, c in enumerate(hechas):
            if i and rnd.random() < .2:
                continue
            textos = NOTAS_PSICOLOGIA[c["servicio"]]
            n = vistas.get(c["servicio"], 0)
            vistas[c["servicio"]] = n + 1
            confidencial.escribir(conn, cl, c["persona_id"], textos[min(n, len(textos) - 1)], cita_id=c["id"],
                                  momento=datetime.fromisoformat(c["fin"]) + timedelta(minutes=5))
        # Tarea para casa al acabar una de las sesiones (no todos los pacientes tienen).
        if hechas and k % 3 != 2:
            c = hechas[-1]
            titulo = para_tipo.get(c["servicio"]) or list(plantillas)[(k + 1) % 4]
            tareas.entregar(conn, cl, c["persona_id"], plantilla_id=plantillas[titulo],
                            para_cuando="La próxima sesión" if k % 2 else "Esta semana, todos los días",
                            momento=datetime.fromisoformat(c["fin"]) + timedelta(minutes=2))


# Nutrición (D3): casos inventados, sin ningún dato de una persona real. (motivo, hábitos, objetivo, peso, talla,
# grasa, cambio por revisión en kg). Las cifras son de ejemplo: no son de nadie ni una pauta.
CASOS_NUTRICION = [
    ("Quiere perder peso tras dejar de fumar", "Pica entre horas por la tarde; cena tarde.",
     "Bajar unos kilos sin pasar hambre.", 84.0, 172, 31.0, -0.8),
    ("Cansancio y comidas muy desordenadas por el trabajo a turnos", "Come fuera tres días; poca fruta.",
     "Organizar las comidas de la semana.", 63.5, 165, 27.0, -0.2),
    ("Preparación de una carrera de 10 km", "Entrena cuatro días; desayuna poco.",
     "Comer mejor para entrenar y recuperar.", 71.0, 178, 18.5, 0.1),
    ("Recomendación de su médico de cabecera para cuidar la alimentación", "Mucho embutido y pan; poca verdura.",
     "Aprender a comer variado.", 92.5, 168, 36.0, -0.9),
    ("Dieta vegetariana desde hace poco y quiere hacerlo bien", "Mucha pasta; pocas legumbres.",
     "Un menú vegetariano completo.", 58.0, 160, 25.0, 0.0),
]
NOTAS_MEDICION = ["Medido en ayunas, con la báscula de la consulta (dato inventado).",
                  "Medido por la tarde, después de comer: tenerlo en cuenta (dato inventado).", None, None]


def _menu_demo(desayunos, medias, comidas, meriendas, cenas) -> dict:
    """Menú de siete días con lo que se pasa, rotando cada lista. Todo inventado y sin cantidades."""
    from .nutricion import COMIDAS, DIAS

    listas = (desayunos, medias, comidas, meriendas, cenas)
    return {d: {c: lista[i % len(lista)] for c, lista in zip(COMIDAS, listas, strict=True)}
            for i, d in enumerate(DIAS)}


DIETAS_DEMO = [
    ("Mediterránea equilibrada", "Agua como bebida habitual. Aceite de oliva para cocinar y aliñar. Fruta de"
     " temporada. Texto de la demo: no es una pauta para nadie.", _menu_demo(
        ["Tostada integral con tomate y aceite, y café con leche", "Yogur natural con avena y fruta",
         "Tostada integral con queso fresco y una pieza de fruta"],
        ["Una pieza de fruta", "Un puñado de frutos secos sin sal", "Yogur natural"],
        ["Lentejas con verduras y ensalada", "Pollo al horno con patata y pimiento", "Arroz con verduras y sepia",
         "Garbanzos con espinacas", "Merluza a la plancha con ensalada y pan integral", "Pasta integral con atún y"
         " tomate", "Paella de verduras y ensalada"],
        ["Fruta y un vaso de leche", "Bocadillo pequeño de pan integral con pavo", "Yogur con nueces"],
        ["Tortilla francesa con ensalada", "Crema de calabacín y pescado blanco", "Verduras salteadas con huevo",
         "Sopa de verduras y queso fresco", "Sardinas al horno con tomate", "Revuelto de setas y pan integral",
         "Ensalada completa con legumbre"])),
    ("Vegetariana completa", "Legumbre al menos cuatro días. Huevos y lácteos según tolere. Texto de la demo: no"
     " es una pauta para nadie.", _menu_demo(
        ["Porridge de avena con fruta", "Tostada integral con hummus", "Yogur con semillas y fruta"],
        ["Una pieza de fruta", "Frutos secos sin sal"],
        ["Lentejas estofadas con arroz", "Garbanzos al curry con verduras", "Tofu salteado con quinoa",
         "Alubias con verduras", "Pasta integral con lentejas y tomate", "Paella de verduras y garbanzos",
         "Ensalada de quinoa y huevo"],
        ["Fruta y yogur", "Pan integral con queso fresco"],
        ["Tortilla de patata y ensalada", "Crema de verduras y huevo duro", "Hamburguesa de legumbre casera",
         "Verduras al horno con queso fresco"])),
    ("Semana de tuppers", "Para quien come fuera de casa: se cocina el domingo y el miércoles. Texto de la demo:"
     " no es una pauta para nadie.", _menu_demo(
        ["Café con leche y tostada integral con aceite"],
        ["Fruta"],
        ["Ensalada de pasta con pollo", "Arroz con lentejas y verduras", "Ensalada de garbanzos con atún"],
        ["Yogur natural"],
        ["Pescado a la plancha y verduras", "Tortilla y ensalada", "Crema de verduras y queso fresco"])),
]


def _demo_nutricion(conn: sqlite3.Connection, rnd, ahora: datetime, sector: str) -> None:
    """Consulta de nutrición creíble: consentimientos firmados, historia común, una medición en cada consulta
    hecha (el peso cambia poco a poco y no siempre a mejor), objetivos, plantillas de dieta y planes entregados;
    consultas online con el enlace de cada dietista (la última aún no lo ha puesto) y la próxima revisión de cada
    paciente, unas con cita y otras todavía sin ella (D4)."""
    from . import historia, nutricion, revisiones, videollamada

    _demo_consentimientos(conn, rnd, ahora, sector)
    ahora_txt = agenda.a_texto(ahora)
    profesionales = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    for k, pid in enumerate(profesionales[:-1]):  # la última aún no lo ha puesto: se ve el aviso en la cita
        videollamada.cambiar(conn, pid, ENLACE_VIDEO_DEMO.format(k + 1))
    for titulo, indicaciones, menu in DIETAS_DEMO:
        nutricion.crear_plantilla(conn, titulo, menu, indicaciones, profesionales[0],
                                  momento=ahora - timedelta(days=60))
    plantillas = {p["titulo"]: p for p in nutricion.plantillas(conn)}
    por_cliente: dict[int, list[dict]] = {}
    for f in conn.execute("SELECT ci.id, ci.cliente_id, ci.persona_id, ci.inicio, ci.fin, ci.estado,"
                          " se.nombre AS servicio FROM cita ci JOIN servicio se ON se.id = ci.servicio_id"
                          " WHERE ci.estado != 'anulada' ORDER BY ci.inicio, ci.id"):
        por_cliente.setdefault(f["cliente_id"], []).append(dict(f))
    for k, (cl, cs) in enumerate(sorted(por_cliente.items())):
        motivo, habitos, objetivos, peso, talla, grasa, paso = CASOS_NUTRICION[k % len(CASOS_NUTRICION)]
        peso += (k % 7) - 3  # que no pesen todos igual
        primera = cs[0]
        historia.guardar(conn, cl, primera["persona_id"], {
            "motivo": motivo, "habitos": habitos, "objetivos": objetivos,
            "alergias": "Intolerancia a la lactosa (dato inventado)" if k % 8 == 5 else (
                "Ninguna conocida" if k % 2 else None),
            "antecedentes": "Nada relevante (inventado)." if k % 3 else None},
            momento=min(datetime.fromisoformat(primera["inicio"]), ahora) - timedelta(minutes=5))
        hechas = [c for c in cs if c["estado"] == "hecha" and c["inicio"] < ahora_txt]
        # Algunos traen mediciones de antes, apuntadas en papel, para que la gráfica tenga recorrido.
        previas = 3 if k % 4 == 0 else 0
        for i in range(previas):
            dia = (datetime.fromisoformat(primera["inicio"]) - timedelta(days=14 * (previas - i))).date()
            nutricion.medir(conn, cl, primera["persona_id"], {
                "peso_kg": peso + 0.3 * (previas - i), "talla_cm": talla if i == 0 else None},
                fecha=dia.isoformat(), nota="Pasada de su hoja en papel (dato inventado).",
                momento=min(datetime.fromisoformat(primera["inicio"]), ahora) - timedelta(minutes=20 - i))
        for i, c in enumerate(hechas):
            if c["servicio"] == "Consulta online" and i:  # por videollamada no se mide: el peso de su báscula
                nutricion.medir(conn, cl, c["persona_id"], {"peso_kg": peso}, fecha=c["inicio"][:10], cita_id=c["id"],
                                nota="Se ha pesado en casa por la mañana; lo dice el paciente (dato inventado).",
                                momento=datetime.fromisoformat(c["fin"]) - timedelta(minutes=10))
            elif i == 0 or c["servicio"] != "Revisión" or rnd.random() < .85:  # casi siempre se mide
                medidas = {"peso_kg": peso, "grasa_pct": grasa, "cintura_cm": round(peso * 1.05, 1)}
                if i == 0:
                    medidas.update(talla_cm=talla, cadera_cm=round(peso * 1.2, 1))
                if c["servicio"] == "Medición de composición corporal" or i == 0:
                    medidas["musculo_kg"] = round(peso * 0.42, 1)
                nutricion.medir(conn, cl, c["persona_id"], medidas, fecha=c["inicio"][:10], cita_id=c["id"],
                                nota=NOTAS_MEDICION[(k + i) % len(NOTAS_MEDICION)],
                                momento=datetime.fromisoformat(c["fin"]) - timedelta(minutes=10))
            peso = round(peso + paso + rnd.choice([-0.3, 0, 0, 0.2, 0.4]), 1)
            grasa = round(max(8.0, grasa + (paso * 0.4) + rnd.choice([-0.2, 0, 0.1])), 1)
        if hechas and k % 5 != 4:
            primera_hecha = hechas[0]
            meta = round(peso + paso * 8, 0) if paso < 0 else None
            nutricion.poner_objetivo(
                conn, cl, primera_hecha["persona_id"], peso_kg=meta,
                texto=None if meta else objetivos,
                momento=datetime.fromisoformat(primera_hecha["fin"]) - timedelta(minutes=3))
        if hechas and k % 3 != 2:
            p = plantillas["Vegetariana completa" if "vegetariana" in motivo.lower() else (
                "Mediterránea equilibrada" if k % 4 else "Semana de tuppers")]
            ultima = hechas[-1]
            nutricion.entregar(conn, cl, ultima["persona_id"], f"{p['titulo']} · semana {1 + k % 3}", p["menu"],
                               p["indicaciones"], plantilla_id=p["id"],
                               momento=datetime.fromisoformat(ultima["fin"]) - timedelta(minutes=2))
        # Próxima revisión, apuntada al terminar la última consulta: 2 a 4 semanas después (D4, NU4).
        if hechas and k % 6 != 5:
            ultima = hechas[-1]
            fin = datetime.fromisoformat(ultima["fin"])
            revisiones.apuntar(conn, cl, ultima["persona_id"], (fin.date() + timedelta(weeks=2 + k % 3)).isoformat(),
                               con_persona_id=ultima["persona_id"], momento=fin - timedelta(minutes=1))
    # Dos pacientes llamaron para adelantarla y aún no tienen hora: salen hoy en los avisos de revisión.
    recepcion = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion'").fetchone()["id"]
    sin_cita = [cl for cl in sorted(por_cliente) if (r := revisiones.actual(conn, cl)) and not r["cita"]]
    for k, cl in enumerate(sin_cita[:2]):
        revisiones.apuntar(conn, cl, recepcion, (ahora.date() + timedelta(days=1 + k)).isoformat(),
                           con_persona_id=revisiones.actual(conn, cl)["con_persona_id"],
                           nota="Llamó para adelantarla (dato inventado).", momento=ahora - timedelta(hours=2))


# --- Veterinaria (V1): animales, pesos, cartilla e historia, todo inventado -------------------------------------

ANIMALES_DEMO = {  # especie: (nombres, razas, peso adulto en kg (mínimo, máximo))
    "perro": (["Toby", "Luna", "Coco", "Rocky", "Kira", "Bimba", "Max", "Nala", "Thor", "Lola", "Brownie", "Canela"],
              ["Mestizo", "Labrador retriever", "Yorkshire terrier", "Beagle", "Bodeguero andaluz", "Galgo español",
               "Border collie", "Golden retriever"], (5.0, 32.0)),
    "gato": (["Misi", "Simba", "Nube", "Michi", "Olivia", "Tigre", "Mora", "Pipa"],
             ["Común europeo", "Siamés", "Persa", "Común europeo"], (3.2, 6.0)),
    "conejo": (["Copito", "Pelusa"], ["Belier enano"], (1.4, 2.2)),
    "huron": (["Chispa"], [None], (0.8, 1.6)),
    "ave": (["Kiwi"], ["Agapornis"], (0.04, 0.06)),
}
VACUNAS_DEMO = {"perro": ["Rabia", "Polivalente del perro (con leptospirosis)"], "gato": ["Trivalente felina"],
                "conejo": ["Mixomatosis y enfermedad hemorrágica"], "huron": ["Rabia"], "ave": []}
# El sexo casa con el nombre cuando el nombre lo dice (una «Thor» esterilizada como hembra no es creíble); si no,
# al azar. `rnd.choice` se llama igual en los dos casos para que el resto de la demo no cambie.
SEXO_DEMO = {**dict.fromkeys(("Toby", "Rocky", "Max", "Thor", "Simba", "Tigre", "Copito"), "macho"),
             **dict.fromkeys(("Luna", "Kira", "Bimba", "Nala", "Lola", "Canela", "Nube", "Olivia", "Mora", "Pipa",
                              "Pelusa", "Chispa"), "hembra")}
PRIMOVACUNA_DEMO = {"perro": "Polivalente del perro (con leptospirosis)", "gato": "Trivalente felina"}
HISTORIA_CACHORRO_DEMO = {
    "motivo": "Primera visita: revisión general y plan de vacunas", "antecedentes": "Llegó a casa hace dos semanas.",
    "alergias": "Ninguna conocida", "habitos": "Pienso de cachorro en cuatro tomas.",
    "exploracion": "Buen estado general. Sin parásitos visibles.", "objetivos": "Completar la primovacunación."}
HISTORIAS_VET_DEMO = [
    {"motivo": "Revisión anual y vacunas", "antecedentes": "Sin enfermedades conocidas. Adoptado de una protectora.",
     "alergias": "Ninguna conocida", "habitos": "Pienso seco dos veces al día, tres paseos.",
     "exploracion": "Buen estado general. Sarro leve en premolares.", "objetivos": "Limpieza de boca en primavera."},
    {"motivo": "Cojea de la pata trasera derecha desde hace una semana", "alergias": "Amoxicilina (vómitos)",
     "medicacion": "Antiinflamatorio cinco días (dato inventado)", "exploracion": "Dolor a la flexión de rodilla.",
     "objetivos": "Reposo y revisión en diez días."},
    {"motivo": "Picor y se rasca las orejas", "antecedentes": "Otitis el invierno pasado.",
     "alergias": "Ninguna conocida", "exploracion": "Cerumen oscuro en el oído izquierdo.",
     "objetivos": "Limpieza y gotas; revisión en dos semanas."},
]


# Taller (T2): coches de la demo. Marcas y modelos corrientes; matrículas y bastidores inventados (las matrículas
# llevan vocales y los bastidores empiezan por «DEMO»), sin consultar nada fuera del programa.
COCHES_DEMO = [("Seat", "Ibiza", "gasolina"), ("Seat", "León", "diesel"), ("Renault", "Clio", "gasolina"),
               ("Peugeot", "208", "gasolina"), ("Volkswagen", "Golf", "diesel"), ("Toyota", "Corolla", "hibrido"),
               ("Dacia", "Sandero", "glp"), ("Citroën", "C4", "diesel"), ("Kia", "Sportage", "hibrido"),
               ("Ford", "Focus", "gasolina"), ("Hyundai", "Tucson", "diesel"), ("Opel", "Corsa", "gasolina"),
               ("Nissan", "Qashqai", "gasolina"), ("Tesla", "Model 3", "electrico"), ("Fiat", "Panda", "gasolina")]
COLORES_DEMO = ("Blanco", "Gris plata", "Negro", "Rojo", "Azul marino", "Gris oscuro")


def matricula_demo(n: int) -> str:
    """Matrícula inventada número `n`: cuatro cifras y tres vocales («0137AEI»)."""
    vocales = "AEIOU"
    return f"{(n * 137) % 10000:04d}" + vocales[n % 5] + vocales[(n // 5) % 5] + vocales[(n // 25) % 5]


def _demo_taller(conn: sqlite3.Connection, rnd, ahora: datetime, perfil=None, carpeta_archivos: Path | None = None
                 ) -> None:
    """Taller creíble: cada cliente con su coche (uno de cada cinco con dos), sus kilómetros de los dos últimos
    años, la ITV y la revisión apuntadas a mano (alguna ya pasada y alguna que cae pronto), un coche que cambió de
    dueño y otro dado de baja. Con T3, dos coches recibidos hoy: uno con la recepción firmada (inspección, fotos si
    hay carpeta y un punto ya en el presupuesto) y otro a medias. Con T5, órdenes de las últimas semanas en cada
    estado (`_demo_ordenes`); con T6, quién lleva cada uno, fotos del trabajo y uno con retraso para el tablero."""
    from . import vehiculos

    hoy = ahora.date()
    recepcion = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()["id"]
    clientes = [f["id"] for f in conn.execute("SELECT id FROM cliente ORDER BY id")]
    n = 0
    coches: list[int] = []
    for i, cl in enumerate(clientes):
        for _ in range(2 if i % 5 == 2 else 1):
            n += 1
            marca, modelo, combustible = COCHES_DEMO[(n * 7) % len(COCHES_DEMO)]
            anio = hoy.year - rnd.randint(1, 16)
            alta = ahora - timedelta(days=rnd.randint(400, 900))
            # El coche no puede ser de un año posterior al siguiente de su alta (vehiculos.py): en enero la demo
            # fallaba con los de un año (repaso T14).
            anio = min(anio, alta.year + 1)
            if modelo == "Model 3":  # T16 (F12 de la auditoría): en Europa se entrega desde 2019; no hay de 2015
                anio = max(anio, min(2019, alta.year + 1))
            vid = vehiculos.crear(conn, cl, {
                "matricula": matricula_demo(n) if n % 13 else None,
                "bastidor": f"DEMO{n:013d}" if n % 3 or not n % 13 else None,
                "marca": marca, "modelo": modelo, "combustible": combustible, "anio": anio,
                "color": rnd.choice(COLORES_DEMO),
                "proxima_itv": (hoy + timedelta(days=rnd.choice((-12, 9, 21, 75, 160, 300)))).isoformat()
                if n % 4 else None,
                "proxima_revision": (hoy + timedelta(days=rnd.choice((-30, 14, 120, 240)))).isoformat()
                if n % 3 else None,
            }, recepcion, momento=alta)
            km = (hoy.year - anio) * rnd.randint(9000, 18000) + rnd.randint(0, 5000)
            for dias in sorted(rnd.sample(range(20, 700), rnd.randint(1, 3)), reverse=True):
                dia = hoy - timedelta(days=dias)
                if dia < alta.date():
                    continue
                km += rnd.randint(3000, 9000)
                vehiculos.apuntar_km(conn, vid, recepcion, km, fecha=dia.isoformat(), momento=ahora)
            coches.append(vid)
    if len(coches) > 6:
        # Uno lo compró otro cliente hace unos meses; otro se fue al desguace.
        vehiculos.cambiar_dueno(conn, coches[3], clientes[-1], recepcion,
                                desde=(hoy - timedelta(days=95)).isoformat(), momento=ahora)
        vehiculos.cambiar(conn, coches[5], {"baja": "desguace"}, hoy=hoy - timedelta(days=40))
    if perfil is not None and len(coches) > 10:
        from . import recepcion

        libres = [c for c in coches if c not in (coches[1], coches[3], coches[5], coches[8]) and conn.execute(
            "SELECT matricula IS NOT NULL FROM vehiculo WHERE id = ?", (c,)).fetchone()[0]]
        # Primero el historial (T14): sus relojes terminan antes de que `_demo_ordenes` deje uno en marcha ahora
        # (un reloj por persona, T7: empezar otro pararía el que tiene).
        _demo_historial_taller(conn, ahora, perfil, libres[7:])
        _demo_ordenes(conn, rnd, ahora, perfil, libres[:7], carpeta_archivos)
        _demo_recepciones(conn, rnd, ahora, perfil, carpeta_archivos, recepcion, [coches[1], coches[8]])


# T14 (TP3): semanas de trabajo del taller inventado. (días atrás, motivo, servicio, piezas, cómo se cobra). Cómo se
# cobra: «tarjeta», «efectivo», «parte» (paga la mitad y el resto a la recogida que no llega) o «debe» (empresa que
# paga a 30 días: sin cobrar). Todo inventado.
HISTORIAL_TALLER = [
    (27, "Revisión de los 60.000 km", "Revisión de mantenimiento", ["Aceite de motor 5W-30 (5 l)", "Filtro de aceite",
                                                                    "Filtro de aire"], "tarjeta"),
    (25, "Cambio de aceite", "Cambio de aceite y filtro", ["Aceite de motor 5W-30 (5 l)", "Filtro de aceite"],
     "efectivo"),
    (24, "No arranca por las mañanas", "Cambio de batería", ["Batería 60 Ah"], "tarjeta"),
    (22, "Pasar la ITV", "Revisión antes de la ITV", ["Escobillas limpiaparabrisas (par)"], "tarjeta"),
    (20, "Chirrían los frenos", "Cambio de pastillas de freno (un eje)", ["Pastillas de freno delanteras (juego)",
                                                                         "Líquido de frenos (1 l)"], "tarjeta"),
    (18, "No enfría el aire", "Carga de aire acondicionado", [], "efectivo"),
    (17, "Cambio de aceite", "Cambio de aceite y filtro", ["Aceite de motor 5W-30 (5 l)", "Filtro de aceite"],
     "debe"),
    (15, "Testigo del motor encendido", "Diagnosis con máquina", [], "tarjeta"),
    (13, "Revisión anual", "Revisión de mantenimiento", ["Aceite de motor 5W-30 (5 l)", "Filtro de aceite"],
     "tarjeta"),
    (11, "Vibra al frenar", "Cambio de discos y pastillas (un eje)", ["Pastillas de freno delanteras (juego)"],
     "tarjeta"),
    (10, "Neumáticos gastados", "Cambio de cuatro neumáticos con equilibrado", [], "parte"),
    (8, "Cambio de aceite", "Cambio de aceite y filtro", ["Aceite de motor 5W-30 (5 l)", "Filtro de aceite"],
     "efectivo"),
    (6, "Toca la distribución", "Cambio de kit de distribución", [], "tarjeta"),
    (4, "Revisión antes de un viaje", "Revisión de mantenimiento", ["Filtro de aire", "Líquido de frenos (1 l)"],
     "debe"),
    (3, "Pasar la ITV", "Revisión antes de la ITV", [], "tarjeta"),
]


def _demo_historial_taller(conn: sqlite3.Connection, ahora: datetime, perfil, coches: list[int]) -> None:
    """T14 (TP3): el taller con semanas de trabajo detrás y el día de hoy lleno, para que «Hoy» y el tablero se vean
    como en un taller de verdad. Todo inventado.

    - **Historial** (`HISTORIAL_TALLER`): unas quince órdenes de las últimas cuatro semanas, cada una con su
      presupuesto aceptado, el mecánico que la hizo con su reloj, la factura del taller (T11) y la entrega. Casi
      todas cobradas; dos de una empresa que paga a 30 días y una cobrada en parte, que salen en «Pendiente de
      cobrar» y en el aviso de facturas sin cobrar (T13).
    - **Hoy** (todos entraron el último día abierto; ninguno hoy, que las recepciones de hoy son las de T3): un
      presupuesto presentado esta mañana esperando que el cliente diga sí; un coche en el taller que se entrega hoy
      (presupuesto aceptado con un día hábil, art. 14.2.f) con una avería oculta avisada esta mañana que espera la
      respuesta (art. 14.6); otro listo, facturado y sin cobrar que también se entrega hoy; y uno entregado y cobrado
      esta mañana (entra en la caja del día).
    Las facturas se emiten en orden de fecha: la serie no admite una anterior a la última (N13)."""
    import base64

    from . import (
        factura_taller,
        mecanico_taller,
        ocultas_taller,
        orden_taller,
        presupuesto_taller,
        recepcion,
        tablero_taller,
        vehiculos,
    )
    from .caja import Pago

    # Un eléctrico no cambia aceite ni filtros ni embrague: el historial va con coches de motor de combustión.
    coches = [c for c in coches if conn.execute("SELECT combustible FROM vehiculo WHERE id = ?", (c,)).fetchone()[0]
              != "electrico"]
    if len(coches) < len(HISTORIAL_TALLER) + 4:
        return
    recep = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()["id"]
    jefe = conn.execute("SELECT id FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()["id"]
    mecanicos = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE rol = 'profesional' ORDER BY id")]
    servicio = {f["nombre"]: dict(f) for f in conn.execute("SELECT id, nombre, duracion_min FROM servicio")}
    pieza = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM producto WHERE activo = 1")}
    hoy = ahora.date()

    def firma(n: int) -> str:
        return base64.b64encode(firma_demo(n)).decode()

    def nombre(oid: int) -> str:
        return conn.execute("SELECT c.nombre || ' ' || IFNULL(c.apellidos, '') FROM orden o JOIN cliente c"
                            " ON c.id = o.cliente_id WHERE o.id = ?", (oid,)).fetchone()[0].strip()

    def laborable(dias: int) -> date:
        dia = hoy - timedelta(days=dias)
        while dia.weekday() >= 5:  # el taller de la demo no abre el fin de semana
            dia -= timedelta(days=1)
        return dia

    def tope(m: datetime) -> datetime:
        return min(m, ahora)

    def abre(vid: int, cuando: datetime, motivo: str, servicio_nombre: str, piezas: list[str]) -> tuple[int, int]:
        ultimo = vehiculos.kms(conn, vid)
        km = (ultimo[-1]["km"] if ultimo else 60000) + 1500 + vid * 37 % 2500
        oid = recepcion.abrir(conn, vid, recep, perfil, km, combustible=1 + vid % 4, motivo=motivo, momento=cuando)
        for p in recepcion.ver(conn, oid)["puntos"]:
            recepcion.marcar(conn, oid, p["id"], "bien", recep, None, momento=cuando)
        recepcion.firmar(conn, oid, recep, firma(vid), momento=cuando + timedelta(minutes=4))
        mano = presupuesto_taller.anadir_trabajo(conn, oid, recep, servicio_id=servicio[servicio_nombre]["id"],
                                                 momento=cuando + timedelta(minutes=6))
        for x in piezas:
            presupuesto_taller.anadir_trabajo(conn, oid, recep, tipo="pieza", producto_id=pieza[x],
                                              momento=cuando + timedelta(minutes=6))
        return oid, mano

    def presenta_y_acepta(oid: int, cuando: datetime, entrega: int, acepta: bool = True) -> None:
        pid = presupuesto_taller.presentar(conn, oid, recep, firma(900 + oid), entrega_dias_habiles=entrega,
                                           cliente_domicilio=DOMICILIOS_DEMO[oid % 2], momento=cuando)
        if acepta:
            presupuesto_taller.aceptar(conn, pid, recep, firma(950 + oid), nombre(oid),
                                       momento=cuando + timedelta(minutes=8))

    def trabaja(oid: int, mano: int, quien: int, cuando: datetime, minutos: int, listo: bool = True) -> datetime:
        tablero_taller.asignar(conn, oid, quien, jefe, momento=cuando)
        mecanico_taller.empezar(conn, mano, quien, momento=cuando + timedelta(minutes=5))
        fin = cuando + timedelta(minutes=5 + minutos)
        mecanico_taller.terminar(conn, mano, quien, momento=fin)
        if listo:
            orden_taller.cambiar_estado(conn, oid, "listo", quien, momento=fin + timedelta(minutes=10))
        return fin + timedelta(minutes=10)

    def factura(oid: int, cuando: datetime, piezas: bool) -> int:
        return factura_taller.emitir(conn, oid, recep, firma(1100 + oid), "entregadas" if piezas else "no_hay",
                                     momento=cuando)

    def cobra(fid: int, forma: str, cuando: datetime, importe: int | None = None) -> None:
        falta = factura_taller.pendiente(conn, fid)
        factura_taller.cobrar(conn, fid, recep, [Pago(forma, importe or falta)], momento=cuando)

    # Historial de las últimas semanas: cada orden entera antes de la siguiente, así las facturas van en orden.
    for k, (dias, motivo, srv, piezas, como) in enumerate(HISTORIAL_TALLER):
        dia = laborable(dias)
        cuando = datetime.combine(dia, datetime.min.time()).replace(hour=8 + k % 3, minute=15 * (k % 4))
        oid, mano = abre(coches[k], cuando, motivo, srv, piezas)
        presenta_y_acepta(oid, cuando + timedelta(minutes=12), 1)
        duracion = servicio[srv]["duracion_min"]
        listo = trabaja(oid, mano, mecanicos[k % len(mecanicos)], cuando + timedelta(minutes=40),
                        duracion + (k % 5 - 2) * 10)
        fid = factura(oid, listo + timedelta(minutes=5), bool(piezas))
        recoge = listo + timedelta(hours=3 + k % 4)
        if como in ("tarjeta", "efectivo"):
            cobra(fid, como, recoge)
        elif como == "parte":  # paga la mitad al recogerlo; el resto queda pendiente
            cobra(fid, "tarjeta", recoge, factura_taller.pendiente(conn, fid) // 2)
        orden_taller.entregar(conn, oid, recep, nombre(oid), firma(970 + oid), momento=recoge + timedelta(minutes=2))

    # Hoy (si la demo se abre de madrugada, todo queda a la hora de abrir la demo como mucho).
    resto = coches[len(HISTORIAL_TALLER):]
    ayer = laborable(1)
    temprano = datetime.combine(hoy, datetime.min.time()).replace(hour=8, minute=30)
    # 1. Entregado y cobrado esta mañana: entró ayer.
    c1 = datetime.combine(ayer, datetime.min.time()).replace(hour=9, minute=0)
    oid, mano = abre(resto[0], c1, "Cambio de aceite", "Cambio de aceite y filtro",
                     ["Aceite de motor 5W-30 (5 l)", "Filtro de aceite"])
    presenta_y_acepta(oid, c1 + timedelta(minutes=10), 1)
    listo = trabaja(oid, mano, mecanicos[0], c1 + timedelta(hours=1), 35)
    recoge = tope(temprano + timedelta(minutes=10))
    fid = factura(oid, recoge, True)
    cobra(fid, "tarjeta", recoge)
    orden_taller.entregar(conn, oid, recep, nombre(oid), firma(970 + oid), momento=recoge)
    # 2. Listo y facturado, sin cobrar todavía: lo recogen hoy (entrega prevista hoy, art. 14.2.f).
    c2 = datetime.combine(ayer, datetime.min.time()).replace(hour=10, minute=30)
    oid, mano = abre(resto[1], c2, "Ruido al frenar", "Cambio de pastillas de freno (un eje)",
                     ["Pastillas de freno delanteras (juego)"])
    presenta_y_acepta(oid, c2 + timedelta(minutes=10), 1)
    trabaja(oid, mano, mecanicos[-1], c2 + timedelta(hours=2), 55)
    factura(oid, tope(temprano + timedelta(minutes=20)), True)
    # 3. En el taller desde ayer, se entrega hoy: el mecánico está con ello.
    c3 = datetime.combine(ayer, datetime.min.time()).replace(hour=16, minute=0)
    oid, mano = abre(resto[2], c3, "Revisión antes de las vacaciones", "Revisión de mantenimiento",
                     ["Aceite de motor 5W-30 (5 l)", "Filtro de aceite", "Filtro de aire"])
    presenta_y_acepta(oid, c3 + timedelta(minutes=10), 1)
    tablero_taller.asignar(conn, oid, mecanicos[0], jefe, momento=c3 + timedelta(minutes=30))
    # Al revisarlo aparece una avería oculta: se avisa esta mañana con su importe y espera la respuesta (art. 14.6).
    oculta = ocultas_taller.detectar(conn, oid, mecanicos[0], "Amortiguador trasero izquierdo con fuga", 9850,
                                     tipo="pieza", momento=c3 + timedelta(hours=1, minutes=20))
    ocultas_taller.avisar(conn, oculta, recep, "telefono", "Le explico lo del amortiguador; lo consulta en casa",
                          momento=tope(temprano + timedelta(minutes=5)))
    # 4. Entró ayer a última hora; el presupuesto se presenta esta mañana y espera a que el cliente diga sí o no (vale
    # doce días hábiles, 14.1).
    c4 = datetime.combine(ayer, datetime.min.time()).replace(hour=18, minute=15)
    oid, _ = abre(resto[3], c4, "Hace ruido el embrague", "Cambio de embrague", [])
    presenta_y_acepta(oid, tope(temprano + timedelta(minutes=15)), 3, acepta=False)


def foto_coche_demo(semilla: int, golpe: bool) -> bytes:
    """Foto de ejemplo de una chapa (sin matrícula ni personas): gris metalizado con un arañazo o un bollo."""
    import random

    rnd = random.Random(semilla)
    ancho, alto = 480, 360
    base = rnd.choice(((150, 156, 166), (178, 40, 36), (36, 58, 110), (210, 210, 206)))
    cx, cy = rnd.randint(140, 340), rnd.randint(120, 240)
    filas = []
    for y in range(alto):
        luz = .78 + .34 * (1 - abs(y - alto * .38) / alto)
        fila = bytearray(bytes(min(255, int(c * luz)) for c in base) * ancho)
        for x in range(ancho):
            dentro = (golpe and (x - cx) ** 2 + (y - cy) ** 2 < 46 ** 2) or (
                not golpe and abs((y - cy) - (x - cx) * .35) < 2 and abs(x - cx) < 120)
            if dentro:
                i = x * 3
                k = .62 if golpe else 1.45
                fila[i:i + 3] = bytes(min(255, int(v * k)) for v in fila[i:i + 3])
        filas.append(bytes(fila))
    return _png(ancho, alto, filas)


def _demo_recepciones(conn: sqlite3.Connection, rnd, ahora: datetime, perfil, carpeta: Path | None, recepcion,
                      coches: list[int]) -> None:
    """Dos recepciones de hoy (T3): una firmada a primera hora y otra en marcha. Todo inventado."""
    import base64

    from . import vehiculos

    recepcionista = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()["id"]
    motivos = ("Ruido al frenar y testigo de pastillas encendido", "Revisión de mantenimiento y le cuesta arrancar")
    for n, (vid, motivo) in enumerate(zip(coches, motivos, strict=True)):
        momento = ahora.replace(hour=9, minute=10) if n == 0 else ahora - timedelta(minutes=12)
        momento = min(momento, ahora)
        ultimo = vehiculos.kms(conn, vid)
        km = (ultimo[-1]["km"] if ultimo else 60000) + rnd.randint(1200, 6000)
        oid = recepcion.abrir(conn, vid, recepcionista, perfil, km, combustible=1 + n, motivo=motivo,
                              entrega_prevista=(ahora.date() + timedelta(days=1 + n)).isoformat(), momento=momento)
        puntos = recepcion.ver(conn, oid)["puntos"]
        for p in puntos if n == 0 else puntos[:9]:
            resultado, nota = "bien", None
            if "delanteros" in p["nombre"] and p["grupo"] == "Frenos":
                resultado, nota = "cambiar", "Pastillas al 10 %"
            elif p["nombre"] in ("Escobillas", "Neumáticos traseros"):
                resultado, nota = "vigilar", "Al límite" if p["nombre"] == "Escobillas" else "Unos 3 mm"
            elif p["nombre"] == "Batería" and n == 1:
                resultado, nota = "cambiar", "Arranca justa"
            recepcion.marcar(conn, oid, p["id"], resultado, recepcionista, nota, momento=momento)
        recepcion.cambiar(conn, oid, recepcionista, {"objetos": "Silla infantil y gafas de sol" if n == 0 else None,
                                                     "observaciones": "Arañazo en la puerta trasera izquierda"
                                                     if n == 0 else None}, momento=momento)
        if carpeta is not None:
            for j, (zona, golpe) in enumerate((("Puerta trasera izquierda", False), ("Paragolpes delantero", True))):
                if n == 1 and j:
                    break
                recepcion.foto(conn, carpeta, oid, base64.b64encode(foto_coche_demo(vid * 10 + j, golpe)).decode(),
                               recepcionista, zona=zona, momento=momento)
        if n == 0:
            cambiar = next(p for p in recepcion.ver(conn, oid)["puntos"] if p["resultado"] == "cambiar")
            servicio = conn.execute("SELECT id FROM servicio WHERE nombre LIKE 'Cambio de pastillas%'").fetchone()
            recepcion.al_presupuesto(conn, oid, cambiar["id"], recepcionista,
                                     servicio_id=servicio["id"] if servicio else None,
                                     mano_obra_decimas=None if servicio else 10, momento=momento)
            recepcion.firmar(conn, oid, recepcionista, base64.b64encode(firma_demo(vid)).decode(),
                             momento=momento + timedelta(minutes=6))
        _demo_presupuesto(conn, oid, recepcionista, n, momento, ahora)


DOMICILIOS_DEMO = ("Calle Ficticia 1, 3.º A · 28000 Ciudad Demo", "Avenida Inventada 45 · 28000 Ciudad Demo")


def _demo_presupuesto(conn: sqlite3.Connection, oid: int, recepcionista: int, n: int, momento: datetime,
                      ahora: datetime) -> None:
    """T4: la primera recepción sale con su presupuesto (mano de obra y pastillas del almacén) presentado y aceptado
    con la firma del cliente; la segunda, con el resguardo de depósito para hacer el presupuesto (RD 1457/1986,
    art. 14). Firmas y domicilios inventados."""
    import base64

    from . import presupuesto_taller

    if not conn.execute("SELECT v.matricula FROM orden o JOIN vehiculo v ON v.id = o.vehiculo_id WHERE o.id = ?",
                        (oid,)).fetchone()[0]:
        return  # el RD 1457/1986 (art. 14.2.c) pide la matrícula
    firma_taller = base64.b64encode(firma_demo(900 + oid)).decode()
    cuando = min(momento + timedelta(minutes=20), ahora)
    if n == 0:
        pieza = conn.execute("SELECT id FROM producto WHERE nombre LIKE 'Pastillas de freno%' AND activo = 1"
                             ).fetchone()
        if pieza:
            presupuesto_taller.anadir_trabajo(conn, oid, recepcionista, tipo="pieza", producto_id=pieza["id"],
                                              momento=cuando)
        pid = presupuesto_taller.presentar(conn, oid, recepcionista, firma_taller, entrega_dias_habiles=1,
                                           cliente_domicilio=DOMICILIOS_DEMO[0], momento=cuando)
        nombre = conn.execute("SELECT c.nombre || ' ' || IFNULL(c.apellidos, '') FROM orden o JOIN cliente c"
                              " ON c.id = o.cliente_id WHERE o.id = ?", (oid,)).fetchone()[0].strip()
        presupuesto_taller.aceptar(conn, pid, recepcionista, base64.b64encode(firma_demo(950 + oid)).decode(),
                                   nombre, momento=min(cuando + timedelta(minutes=5), ahora))
    else:
        presupuesto_taller.emitir_resguardo(conn, oid, recepcionista, "presupuesto",
                                            presupuesto_taller.sumar_habiles(conn, ahora.date(), 1).isoformat(),
                                            firma_taller,
                                            DOMICILIOS_DEMO[1], momento=cuando)


def _demo_ordenes(conn: sqlite3.Connection, rnd, ahora: datetime, perfil, coches: list[int],
                  carpeta: Path | None = None) -> None:
    """T5: coches en cada estado de la orden, de las últimas semanas (todo inventado). Uno entregado hace unas semanas
    con una parte del presupuesto rechazada y que vuelve ayer (se le ofrece lo que rechazó); uno esperando piezas,
    uno aceptado en parte y en el taller, uno listo para entregar, uno devuelto sin reparar a quien perdió el resguardo
    (RD 1457/1986, art. 14.4 y 14.7.3) y uno con renuncia al presupuesto y su resguardo, ya entregado.

    T6: cada coche con quién lo lleva (uno sin nadie), fotos del trabajo si hay carpeta y el que espera piezas con la
    entrega prevista ya pasada, para que el tablero enseñe un retraso.

    T7: tiempos de los trabajos de mano de obra: unos terminados (uno pasado de lo previsto y otro por debajo), uno
    parado al esperar piezas y uno en marcha ahora que ya pasa de lo previsto.

    T8: dos proveedores inventados; el coche que espera piezas tiene el kit pedido (un primer pedido anulado porque el
    proveedor no lo tenía) con el día de llegada ya pasado, y el anticongelante recibido con su factura; el que está en
    el taller tiene una pieza recibida ayer (con su margen) y otra aceptada que todavía hay que pedir.

    T9: el taller de ejemplo tiene apuntada una garantía de 6 meses o 10.000 km y 3 días hábiles antes de contar
    estancia a 10 € el día (cifras de ejemplo del taller inventado; desde T10 no pueden bajar de la ley: 3 meses o
    2.000 km y 3 días hábiles, RD 1457/1986, arts. 16.2 y 15.2). T10: la batería del coche que está en el taller tiene
    24 meses de garantía del fabricante (art. 16.2).
    El coche que vuelve ayer trae un trabajo en garantía a 0 € de su reparación anterior; el que
    espera piezas tiene una avería oculta aceptada por teléfono; el que está en el taller, una que el cliente no
    acepta y otra recién encontrada, sin avisar, con la cuenta atrás de 48 horas corriendo (art. 14.6). Avisos al
    cliente para decidir y para recoger; el que no aceptó tarda una semana en recogerlo y se propone su estancia.

    T12: dos aseguradoras inventadas y dos siniestros: el coche en el taller, a la espera del perito, y un golpe de
    chapa listo con la valoración (285 €) y la franquicia (150 €); no cubre toda la reparación aceptada."""
    import base64

    from . import (
        garantia_taller,
        mecanico_taller,
        ocultas_taller,
        orden_taller,
        presupuesto_taller,
        recambios_taller,
        recepcion,
        tablero_taller,
        vehiculos,
    )

    if len(coches) < 6:
        return
    recep = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()["id"]
    jefe = conn.execute("SELECT id FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()["id"]
    mecanicos = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE rol = 'profesional' ORDER BY id")]
    mecanico = mecanicos[0]
    otro = mecanicos[1] if len(mecanicos) > 1 else mecanico

    def lleva(oid: int, quien: int, cuando: datetime) -> None:
        tablero_taller.asignar(conn, oid, quien, jefe, momento=cuando)

    def foto(oid: int, n: int, nota: str, quien: int, cuando: datetime) -> None:
        if carpeta is not None:
            tablero_taller.foto_trabajo(conn, carpeta, oid, base64.b64encode(foto_coche_demo(500 + n, n % 2 == 0))
                                        .decode(), quien, nota, momento=cuando)
    servicio = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM servicio")}
    pieza = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM producto WHERE activo = 1")}

    def firma(n: int) -> str:
        return base64.b64encode(firma_demo(n)).decode()

    def momento(dias: int, hora: int, minuto: int = 0) -> datetime:
        return min((ahora - timedelta(days=dias)).replace(hour=hora, minute=minuto, second=0, microsecond=0), ahora)

    def nombre(oid: int) -> str:
        return conn.execute("SELECT c.nombre || ' ' || IFNULL(c.apellidos, '') FROM orden o JOIN cliente c"
                            " ON c.id = o.cliente_id WHERE o.id = ?", (oid,)).fetchone()[0].strip()

    def abre(vid: int, cuando: datetime, motivo: str, combustible: int) -> int:
        ultimo = vehiculos.kms(conn, vid)
        km = (ultimo[-1]["km"] if ultimo else 60000) + rnd.randint(800, 4000)
        oid = recepcion.abrir(conn, vid, recep, perfil, km, combustible=combustible, motivo=motivo, momento=cuando)
        for p in recepcion.ver(conn, oid)["puntos"]:
            recepcion.marcar(conn, oid, p["id"], "bien", recep, None, momento=cuando)
        recepcion.firmar(conn, oid, recep, firma(vid), momento=cuando + timedelta(minutes=5))
        return oid

    def trabajo(oid: int, cuando: datetime, servicio_nombre: str | None = None, pieza_nombre: str | None = None,
                cantidad: int = 1) -> int:
        if servicio_nombre:
            return presupuesto_taller.anadir_trabajo(conn, oid, recep, servicio_id=servicio[servicio_nombre],
                                                     momento=cuando)
        return presupuesto_taller.anadir_trabajo(conn, oid, recep, tipo="pieza", producto_id=pieza[pieza_nombre],
                                                 cantidad=cantidad, momento=cuando)

    def escrita(oid: int, cuando: datetime, descripcion: str, precio_unit_cent: int, cantidad: int = 1) -> int:
        return presupuesto_taller.anadir_trabajo(conn, oid, recep, tipo="pieza", descripcion=descripcion,
                                                 precio_unit_cent=precio_unit_cent, cantidad=cantidad, momento=cuando)

    norte = recambios_taller.crear_proveedor(conn, "Recambios Inventados del Norte", jefe, nif="B00000011",
                                             nota="Proveedor de ejemplo (inventado)", momento=momento(30, 9))
    sur = recambios_taller.crear_proveedor(conn, "Distribuciones Ficticias Sur", jefe, nif="B00000022",
                                           nota="Proveedor de ejemplo (inventado)", momento=momento(30, 9))

    garantia_taller.guardar_ajustes(conn, garantia_meses=6, garantia_km=10000, estancia_dias_habiles=3,
                                    estancia_precio_dia_cent=1000)  # ejemplo inventado (T9), no baja de la ley

    def presupuesta(oid: int, cuando: datetime, dom: int, entrega: int = 1) -> int:
        return presupuesto_taller.presentar(conn, oid, recep, firma(900 + oid), entrega_dias_habiles=entrega,
                                            cliente_domicilio=DOMICILIOS_DEMO[dom % 2], momento=cuando)

    def acepta(pid: int, oid: int, cuando: datetime, trabajos: list[int] | None = None) -> None:
        presupuesto_taller.aceptar(conn, pid, recep, firma(950 + oid), nombre(oid), momento=cuando,
                                   trabajos=trabajos)

    # 1. Entregado hace unas semanas: aceptó las pastillas y no las escobillas. Vuelve ayer a la revisión.
    c1, cuando = coches[0], momento(18, 9, 15)
    oid = abre(c1, cuando, "Pitan los frenos", 3)
    pastillas = trabajo(oid, cuando, "Cambio de pastillas de freno (un eje)")
    juego = trabajo(oid, cuando, pieza_nombre="Pastillas de freno delanteras (juego)")
    trabajo(oid, cuando, pieza_nombre="Escobillas limpiaparabrisas (par)")
    acepta(presupuesta(oid, cuando + timedelta(minutes=20), 0), oid, cuando + timedelta(minutes=30),
           [pastillas, juego])
    lleva(oid, mecanico, cuando + timedelta(minutes=35))
    mecanico_taller.empezar(conn, pastillas, mecanico, momento=cuando + timedelta(minutes=40))
    mecanico_taller.terminar(conn, pastillas, mecanico, momento=cuando + timedelta(hours=1, minutes=55))
    orden_taller.cambiar_estado(conn, oid, "listo", mecanico, momento=cuando + timedelta(hours=5))
    orden_taller.entregar(conn, oid, recep, nombre(oid), firma(970 + oid), momento=cuando + timedelta(hours=8))
    primera = oid
    cuando = momento(1, 16, 40)
    oid = abre(c1, cuando, "Revisión de mantenimiento", 2)
    trabajo(oid, cuando, "Revisión de mantenimiento")
    trabajo(oid, cuando, pieza_nombre="Filtro de aire")
    garantia_taller.anadir_en_garantia(conn, oid, primera, recep, "Revisar las pastillas cambiadas",
                                       "Vuelve a pitar el freno delantero", mano_obra_decimas=5, momento=cuando)
    presupuesto_taller.emitir_resguardo(conn, oid, recep, "presupuesto",
                                        presupuesto_taller.sumar_habiles(conn, cuando.date(), 1).isoformat(),
                                        firma(900 + oid), DOMICILIOS_DEMO[0], momento=cuando + timedelta(minutes=10))
    presupuesta(oid, cuando + timedelta(minutes=50), 0)
    garantia_taller.avisar(conn, oid, "decidir", recep, "telefono", "Le explico el presupuesto y lo piensa",
                           momento=min(cuando + timedelta(hours=1), ahora))

    # 2. Aceptado y esperando piezas desde hace días: la entrega prevista ya ha pasado (retraso en el tablero, T6).
    c2, cuando = coches[1], momento(6, 8, 45)
    oid = abre(c2, cuando, "Se calienta y pierde agua", 2)
    diagnosis = trabajo(oid, cuando, "Diagnosis con máquina")
    distribucion = trabajo(oid, cuando, "Cambio de kit de distribución")
    kit = escrita(oid, cuando, "Kit de distribución con bomba de agua", 24900)
    liquido = escrita(oid, cuando, "Anticongelante orgánico (5 l)", 2490, 2)
    acepta(presupuesta(oid, cuando + timedelta(minutes=40), 1, entrega=1), oid, cuando + timedelta(hours=2))
    lleva(oid, otro, cuando + timedelta(hours=2, minutes=10))
    mecanico_taller.empezar(conn, diagnosis, otro, momento=cuando + timedelta(hours=2, minutes=15))
    mecanico_taller.terminar(conn, diagnosis, otro, momento=cuando + timedelta(hours=2, minutes=40))
    mecanico_taller.empezar(conn, distribucion, otro, momento=cuando + timedelta(hours=2, minutes=50))
    foto(oid, 1, "Fuga en la bomba de agua, junto a la correa", otro, cuando + timedelta(hours=3))
    oculta = ocultas_taller.detectar(conn, oid, otro, "Manguito inferior del radiador agrietado", 3480, tipo="pieza",
                                     momento=cuando + timedelta(hours=3, minutes=5))
    ocultas_taller.avisar(conn, oculta, recep, "telefono", momento=cuando + timedelta(hours=3, minutes=15))
    ocultas_taller.responder(conn, oculta, recep, True, nombre(oid), "telefono", "Dice que sí, que lo cambiemos",
                             momento=cuando + timedelta(hours=3, minutes=25))
    primero = recambios_taller.pedir(conn, kit, sur, recep, "KD-0000-EJ",
                                     momento=cuando + timedelta(hours=3, minutes=20))
    recambios_taller.anular(conn, primero, recep, "El proveedor no lo tiene hasta la semana que viene",
                            momento=cuando + timedelta(hours=3, minutes=40))
    recambios_taller.pedir(conn, liquido, sur, recep, "AC-5L-EJ", momento=cuando + timedelta(hours=3, minutes=45))
    recambios_taller.pedir(conn, kit, norte, jefe, "KD-0000-EJ", (cuando + timedelta(days=2)).date().isoformat(),
                           esperar=True, momento=cuando + timedelta(hours=4))
    recambios_taller.recibir(conn, recambios_taller.vivo(conn, liquido)["id"], recep, "FS-EJ-0001",
                             (cuando + timedelta(days=1)).date().isoformat(), 1150,
                             momento=cuando + timedelta(days=1, hours=1))

    # 3. Aceptado en parte (no quiere los neumáticos), en el taller.
    c3, cuando = coches[2], momento(2, 9, 30)
    oid = abre(c3, cuando, "Revisión antes de la ITV", 1)
    itv = trabajo(oid, cuando, "Revisión antes de la ITV")
    trabajo(oid, cuando, "Cambio de cuatro neumáticos con equilibrado")
    bat = trabajo(oid, cuando, pieza_nombre="Batería 60 Ah")
    bombillas = escrita(oid, cuando, "Bombilla H7 (par)", 1890)
    tapon = escrita(oid, cuando, "Tapón del depósito del líquido de frenos", 950)
    acepta(presupuesta(oid, cuando + timedelta(minutes=25), 0, entrega=2), oid, cuando + timedelta(minutes=45),
           [itv, bat, bombillas, tapon])
    # T10: la batería trae más garantía que la reparación; para ella vale la suya (RD 1457/1986, art. 16.2).
    garantia_taller.apuntar_pieza(conn, bat, recep, meses=24, nota="Garantía del fabricante (ejemplo inventado)",
                                  momento=cuando + timedelta(minutes=50))
    pedido = recambios_taller.pedir(conn, bombillas, norte, recep, "H7-EJ",
                                    (cuando + timedelta(days=1)).date().isoformat(),
                                    momento=cuando + timedelta(hours=1))
    recambios_taller.recibir(conn, pedido, recep, "FN-EJ-0002",
                             min(cuando + timedelta(days=1), ahora).date().isoformat(), 720,
                             momento=min(cuando + timedelta(days=1, hours=1), ahora))
    lleva(oid, mecanico, cuando + timedelta(minutes=50))
    mecanico_taller.empezar(conn, itv, mecanico, momento=cuando + timedelta(hours=1))
    mecanico_taller.parar(conn, mecanico, mecanico, momento=cuando + timedelta(hours=1, minutes=30))
    foto(oid, 2, "Batería vieja: bornes con sulfato", mecanico, cuando + timedelta(hours=2))
    oculta = ocultas_taller.detectar(conn, oid, mecanico, "Rótula de dirección con holgura", 8900,
                                     mano_obra_decimas=8, momento=cuando + timedelta(hours=2, minutes=10))
    ocultas_taller.avisar(conn, oculta, recep, "en_persona", momento=cuando + timedelta(hours=3))
    ocultas_taller.responder(conn, oculta, recep, False, nombre(oid), "en_persona", "Lo hará después de la ITV",
                             firma(990 + oid), momento=cuando + timedelta(hours=3, minutes=5))
    ocultas_taller.detectar(conn, oid, mecanico, "Fuga de aceite por la tapa de balancines", 12400,
                            mano_obra_decimas=12, momento=max(ahora - timedelta(hours=3), cuando + timedelta(hours=4)))
    mecanico_taller.empezar(conn, itv, mecanico, momento=max(ahora - timedelta(minutes=35),
                                                              cuando + timedelta(hours=2, minutes=5)))

    # 4. Listo para entregar.
    c4, cuando = coches[3], momento(1, 9, 0)
    oid = abre(c4, cuando, "Cambio de aceite", 2)
    aceite = trabajo(oid, cuando, "Cambio de aceite y filtro")
    trabajo(oid, cuando, pieza_nombre="Aceite de motor 5W-30 (5 l)")
    trabajo(oid, cuando, pieza_nombre="Filtro de aceite")
    acepta(presupuesta(oid, cuando + timedelta(minutes=15), 1), oid, cuando + timedelta(minutes=20))
    lleva(oid, otro, cuando + timedelta(minutes=25))
    mecanico_taller.empezar(conn, aceite, otro, momento=cuando + timedelta(minutes=30))
    mecanico_taller.terminar(conn, aceite, otro, momento=cuando + timedelta(hours=1, minutes=10))
    foto(oid, 3, "Filtro nuevo puesto y nivel de aceite bien", otro, min(cuando + timedelta(hours=25), ahora))
    orden_taller.cambiar_estado(conn, oid, "listo", mecanico, momento=min(cuando + timedelta(hours=26), ahora))
    garantia_taller.avisar(conn, oid, "recoger", recep, "mensaje", "Le digo que ya lo puede recoger",
                           momento=min(cuando + timedelta(hours=26, minutes=5), ahora))

    # 5. No acepta el presupuesto: se devuelve sin reparar a quien ha perdido el resguardo (art. 14.4 y 14.7.3).
    c5, cuando = coches[4], momento(9, 10, 0)
    oid = abre(c5, cuando, "Ruido en el embrague", 2)
    trabajo(oid, cuando, "Cambio de embrague")
    presupuesto_taller.emitir_resguardo(conn, oid, recep, "presupuesto",
                                        presupuesto_taller.sumar_habiles(conn, cuando.date(), 1).isoformat(),
                                        firma(900 + oid), DOMICILIOS_DEMO[1], momento=cuando + timedelta(minutes=5))
    pid = presupuesta(oid, cuando + timedelta(hours=20), 1, entrega=3)
    presupuesto_taller.rechazar(conn, pid, recep, "Lo hará más adelante", momento=cuando + timedelta(days=1, hours=2))
    # T9: se le avisa para que se lo lleve y tarda: la estancia que pasa del plazo del taller se propone, no se cobra.
    garantia_taller.avisar(conn, oid, "recoger", recep, "telefono", "Le digo que puede pasar a por él",
                           momento=cuando + timedelta(days=1, hours=2, minutes=30))
    orden_taller.entregar(conn, oid, recep, nombre(oid), firma(970 + oid), acredita="identificacion",
                          identificacion="Ha perdido el resguardo; enseña su documento y coincide con la ficha",
                          momento=cuando + timedelta(days=8, hours=3))

    # 6. Renuncia al presupuesto con su resguardo para la reparación; ya entregado.
    c6, cuando = coches[5], momento(6, 11, 0)
    oid = abre(c6, cuando, "Cambiar la batería, que no arranca", 1)
    presupuesto_taller.renunciar(conn, oid, recep, "Cambiar la batería", nombre(oid), firma(950 + oid),
                                 momento=cuando + timedelta(minutes=5))
    presupuesto_taller.emitir_resguardo(conn, oid, recep, "reparacion", cuando.date().isoformat(), firma(900 + oid),
                                        DOMICILIOS_DEMO[0], momento=cuando + timedelta(minutes=6))
    lleva(oid, jefe, cuando + timedelta(minutes=8))
    orden_taller.cambiar_estado(conn, oid, "listo", mecanico, momento=cuando + timedelta(hours=2))
    orden_taller.entregar(conn, oid, recep, nombre(oid), firma(970 + oid), momento=cuando + timedelta(hours=6))

    # T12: dos siniestros con su aseguradora (inventadas). El 3 (en el taller) espera todavía la valoración;
    # el 7 es un golpe de chapa listo con la valoración del perito y la franquicia. Cómo se factura queda «sin decidir»
    # (lo dice el asesor fiscal): el reparto se ve y la factura espera.
    from . import siniestro_taller

    uno = siniestro_taller.crear_aseguradora(conn, "Seguros Inventados Uno", jefe, nif="A00000033",
                                             direccion="Calle Ficticia 30, 28000 Ciudad Demo", telefono="600000301",
                                             email="siniestros@seguros-uno.invalid",
                                             nota="Aseguradora de ejemplo (inventada)", momento=momento(30, 9))
    dos = siniestro_taller.crear_aseguradora(conn, "Aseguradora Ficticia Dos", jefe, nif="A00000044",
                                             direccion="Avenida Inventada 4, 28000 Ciudad Demo",
                                             nota="Aseguradora de ejemplo (inventada)", momento=momento(30, 9))
    tercera = conn.execute("SELECT o.id, o.entrada FROM orden o WHERE o.vehiculo_id = ? ORDER BY o.id DESC",
                           (coches[2],)).fetchone()
    siniestro_taller.abrir(conn, tercera["id"], recep, dos, "AFD-2026-00417", poliza="POL-INV-2210",
                           perito_nombre="Perito Ejemplo Dos", perito_empresa="Peritaciones Inventadas",
                           nota="El perito pasa a verlo", momento=datetime.fromisoformat(tercera["entrada"])
                           + timedelta(minutes=40))
    if len(coches) > 6:
        c7, cuando = coches[6], momento(3, 9, 30)
        oid = abre(c7, cuando, "Golpe en la puerta trasera al aparcar", 2)
        siniestro_taller.abrir(conn, oid, recep, uno, "SIU-26-118204", poliza="POL-INV-0091",
                               fecha_siniestro=(cuando.date() - timedelta(days=2)).isoformat(),
                               perito_nombre="Perito Ejemplo Uno", perito_empresa="Peritaciones Inventadas",
                               perito_telefono="600000302", perito_email="perito-uno@peritaciones.invalid",
                               momento=cuando + timedelta(minutes=10))
        chapa = presupuesto_taller.anadir_trabajo(conn, oid, recep, descripcion="Desmontar, reparar y pintar la puerta"
                                                  " trasera", mano_obra_decimas=60, precio_unit_cent=27000,
                                                  momento=cuando + timedelta(minutes=15))
        moldura = escrita(oid, cuando + timedelta(minutes=15), "Moldura de la puerta trasera", 4890)
        acepta(presupuesta(oid, cuando + timedelta(minutes=20), 2, entrega=3), oid, cuando + timedelta(minutes=30),
               [chapa, moldura])
        siniestro_taller.valorar(conn, oid, recep, 28500, 15000, fecha=(cuando + timedelta(days=1)).date().isoformat(),
                                 referencia="INF-PI-5521", nota="Valoración por fotos; la moldura no la cubre entera",
                                 momento=cuando + timedelta(days=1, hours=1))
        lleva(oid, otro, cuando + timedelta(days=1, hours=2))
        mecanico_taller.empezar(conn, chapa, otro, momento=cuando + timedelta(days=1, hours=2, minutes=10))
        mecanico_taller.terminar(conn, chapa, otro, momento=cuando + timedelta(days=1, hours=8))
        orden_taller.cambiar_estado(conn, oid, "listo", mecanico, momento=min(cuando + timedelta(days=2), ahora))


def _demo_veterinaria(conn: sqlite3.Connection, rnd, ahora: datetime) -> None:
    """Clínica veterinaria creíble: cada cliente con uno o dos animales (sobre todo perros y gatos), su peso a lo
    largo del año, la cartilla con vacunas y desparasitaciones (unas al día, otras que tocan este mes y alguna
    vencida, una ya avisada), alergias, historia de unos cuantos y un animal de baja. Cada cita es de uno de los
    animales de su dueño. Los chips empiezan por 999, el código que la norma ISO reserva para pruebas."""
    from . import animales, historia

    hoy = ahora.date()
    profesionales = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    recepcion = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()["id"]
    pautas = {p["nombre"]: p for p in animales.pautas(conn)}
    clientes = [f["id"] for f in conn.execute("SELECT id FROM cliente ORDER BY id")]
    usados: set[str] = set()
    por_cliente: dict[int, list[int]] = {}
    n_animal = 0
    for i, cl in enumerate(clientes):
        for _ in range(2 if i % 4 == 1 else 1):
            n_animal += 1
            especie = ("perro" if n_animal % 20 in (1, 2, 4, 6, 7, 9, 11, 12, 14, 16, 17)
                       else "gato" if n_animal % 20 not in (3, 13, 19) else ("conejo", "huron", "ave")[n_animal % 3])
            nombres, razas, (pmin, pmax) = ANIMALES_DEMO[especie]
            nombre = next((x for x in rnd.sample(nombres, len(nombres)) if x not in usados), rnd.choice(nombres))
            usados.add(nombre)
            if len(usados) >= sum(len(v[0]) for v in ANIMALES_DEMO.values()):
                usados.clear()
            joven = n_animal % 9 == 5  # algún cachorro o gatito que todavía crece
            nacio = hoy - timedelta(days=rnd.randint(70, 150) if joven else rnd.randint(400, 4800))
            aid = animales.crear(conn, cl, {
                "nombre": nombre, "especie": especie, "raza": rnd.choice(razas),
                "sexo": SEXO_DEMO.get(nombre, rnd.choice(("macho", "hembra"))),  # el nombre manda si lo dice
                "esterilizado": not joven and rnd.random() < .6, "fecha_nacimiento": nacio.isoformat(),
                "nacimiento_aprox": n_animal % 7 == 3,
                "chip": f"999{n_animal:012d}" if especie in ("perro", "gato", "huron") else None,
                "color": rnd.choice(("Negro", "Canela", "Blanco y negro", "Atigrado", "Gris", "Tricolor")),
                "alergias": "Amoxicilina" if n_animal in (2, 15) else "Pollo (picor)" if n_animal == 8 else None,
            }, momento=ahora)
            por_cliente.setdefault(cl, []).append(aid)
            # Peso: cuatro o cinco pesadas en el último año; el joven crece, el adulto varía poco.
            adulto = round(rnd.uniform(pmin, pmax), 2)
            for j, dias in enumerate(sorted(rnd.sample(range(5, 360), rnd.randint(3, 5)), reverse=True)):
                dia = hoy - timedelta(days=dias)
                if dia < nacio + timedelta(days=50):
                    continue
                if joven:
                    peso = adulto * min(1, (dia - nacio).days / 300) * .9 + adulto * .05
                else:
                    peso = adulto * (1 + rnd.uniform(-.06, .06) + (.03 if j > 2 and n_animal % 5 == 0 else 0))
                animales.pesar(conn, aid, profesionales[(n_animal + j) % len(profesionales)],
                               round(max(peso, .02), 2 if peso < 10 else 1), fecha=dia.isoformat(),
                               momento=ahora - timedelta(days=dias))
            # Cartilla: la última dosis de cada vacuna y desparasitación. Unas tocan este mes y alguna está vencida.
            vet = profesionales[n_animal % len(profesionales)]
            if joven and especie in PRIMOVACUNA_DEMO:
                # Cachorro o gatito a mitad de la primovacunación: primera dosis hace tres semanas y la segunda a
                # las cuatro, que sale en «Vacunas de este mes». Sin `rnd`, para no cambiar el resto de la demo.
                puesta = max(hoy - timedelta(days=17 + n_animal % 4 * 2), nacio + timedelta(days=56))
                animales.aplicar(conn, aid, pautas[PRIMOVACUNA_DEMO[especie]]["id"], vet, fecha=puesta.isoformat(),
                                 lote=f"DEMO-{1000 + n_animal}", proxima=(puesta + timedelta(days=28)).isoformat(),
                                 nota="Primovacunación: 1.ª dosis", momento=ahora)
            for v, nombre_pauta in enumerate(VACUNAS_DEMO[especie]):
                if joven:
                    continue
                desfase = (n_animal * 7 + v * 11) % 40 - 12  # entre 12 días vencida y 27 por venir
                dia = hoy - timedelta(days=365 - desfase) if (n_animal + v) % 3 == 0 else \
                    hoy - timedelta(days=rnd.randint(60, 300))
                animales.aplicar(conn, aid, pautas[nombre_pauta]["id"], vet, fecha=dia.isoformat(),
                                 lote=f"DEMO-{rnd.randint(1000, 9999)}", momento=ahora)
            if especie != "ave":
                # Nunca antes de que nazca: a un cachorro se le desparasita desde las dos o tres semanas.
                dia = max(hoy - timedelta(days=(n_animal * 13) % 100 + 1), nacio + timedelta(days=21))
                animales.aplicar(conn, aid, pautas["Desparasitación interna"]["id"], vet, fecha=dia.isoformat(),
                                 momento=ahora)
            if especie == "perro" and n_animal % 3 == 1:
                dia = max(hoy - timedelta(days=(n_animal * 5) % 40 + 1), nacio + timedelta(days=56))
                animales.aplicar(conn, aid, pautas["Desparasitación externa mensual"]["id"], vet,
                                 fecha=dia.isoformat(), producto="Pipeta (marca inventada)", momento=ahora)
            if n_animal % 6 == 2:
                # Un cachorro no tiene «otitis el invierno pasado»: su historia es la de la primera visita.
                datos_h = dict(HISTORIA_CACHORRO_DEMO if joven else
                               HISTORIAS_VET_DEMO[n_animal % len(HISTORIAS_VET_DEMO)])
                alergia = conn.execute("SELECT alergias FROM animal WHERE id = ?", (aid,)).fetchone()[0]
                datos_h["alergias"] = alergia or datos_h.get("alergias")  # la historia dice lo mismo que la ficha
                historia.guardar(conn, aid, vet, datos_h, momento=ahora - timedelta(days=30), animal=True)
    # Una dosis de este mes ya avisada por recepción, y un animal de baja (su historia se queda).
    lista = animales.del_mes(conn, hoy)
    if lista:
        animales.marcar_avisado(conn, lista[0]["dosis_id"], recepcion, momento=ahora - timedelta(days=2))
    # De un dueño con dos animales (D6): así sus citas son del otro y el de baja no tiene citas ni cirugías
    # después de su baja (antes era el único animal del último cliente y se quedaba con todas sus citas).
    ultimo = next(v for v in reversed(por_cliente.values()) if len(v) > 1)[-1]
    animales.cambiar(conn, ultimo, {"baja": "fallecido"}, hoy - timedelta(days=40))
    # Cada cita es de un animal de su dueño (con dos animales, se alternan).
    for f in conn.execute("SELECT id, cliente_id FROM cita ORDER BY id").fetchall():
        suyos = [a for a in por_cliente.get(f["cliente_id"], []) if a != ultimo] or por_cliente.get(f["cliente_id"])
        if suyos:
            conn.execute("UPDATE cita SET animal_id = ? WHERE id = ?", (suyos[f["id"] % len(suyos)], f["id"]))
    # Y cada apunte de la lista de espera (repaso del 07/12: así «Dar la cita» la da al animal apuntado).
    for f in conn.execute("SELECT id, cliente_id FROM espera ORDER BY id").fetchall():
        suyos = [a for a in por_cliente.get(f["cliente_id"], []) if a != ultimo]
        if suyos:
            conn.execute("UPDATE espera SET animal_id = ? WHERE id = ?", (suyos[0], f["id"]))
    _cirugia_de_hoy(conn, ahora, profesionales, recepcion, ultimo)
    # Autorización de cirugía y anestesia (VE3) firmada antes de cada intervención, menos la próxima cirugía (para
    # que se vea el aviso «Falta firmar» en la agenda y en «Hoy»).
    from . import consentimientos

    ahora_txt = agenda.a_texto(ahora)
    cirugias = conn.execute(
        "SELECT ci.id, ci.cliente_id, ci.persona_id, ci.inicio, se.consentimiento FROM cita ci"
        " JOIN servicio se ON se.id = ci.servicio_id WHERE se.quirofano = 1 AND se.consentimiento IS NOT NULL"
        " AND ci.estado IN ('pendiente', 'hecha') ORDER BY ci.inicio").fetchall()
    proxima = next((c["id"] for c in cirugias if c["inicio"] > ahora_txt), None)
    nombres = perfiles.cargar("veterinaria").consentimientos
    for k, c in enumerate(cirugias):
        if c["id"] == proxima or (c["inicio"] > ahora_txt and k % 3 == 2):
            continue  # la próxima, y alguna más adelante, todavía sin firmar
        cuando = min(datetime.fromisoformat(c["inicio"]) - timedelta(minutes=20), ahora - timedelta(minutes=5))
        consentimientos.firmar(conn, c["cliente_id"], c["consentimiento"], _b64(firma_demo(200 + k)),
                               c["persona_id"], nombres, explicacion=EXPLICACIONES_DEMO["veterinaria"],
                               momento=cuando, cita_id=c["id"])


def _cirugia_de_hoy(conn: sqlite3.Connection, ahora: datetime, profesionales: list[int], recepcion: int,
                    de_baja: int) -> int | None:
    """Una esterilización en el quirófano el día de la demo (V3), si el azar no ha puesto ya una cirugía ese día:
    así la agenda «Consultas y quirófano» y «Hoy» la enseñan siempre. Va en el primer hueco que quede desde ahora
    (pendiente, con la autorización sin firmar si es la próxima); si el día ya ha pasado, por la mañana, atendida
    y cobrada. La paciente es una perra o gata sin esterilizar de la demo."""
    from . import caja

    dia = siguiente_dia_abierto(conn, ahora.date())
    if conn.execute("SELECT 1 FROM cita ci JOIN servicio se ON se.id = ci.servicio_id WHERE se.quirofano = 1"
                    " AND ci.estado != 'anulada' AND substr(ci.inicio, 1, 10) = ?", (dia.isoformat(),)).fetchone():
        return None
    srv = conn.execute("SELECT id, precio_cent FROM servicio WHERE nombre = 'Esterilización' AND activo = 1"
                       ).fetchone()
    paciente = conn.execute(
        "SELECT id, cliente_id FROM animal WHERE especie IN ('perro', 'gato') AND sexo = 'hembra'"
        " AND esterilizado = 0 AND baja IS NULL AND id != ? AND fecha_nacimiento <= ? ORDER BY id",
        (de_baja, (dia - timedelta(days=365)).isoformat())).fetchone()
    if not srv or not paciente:
        return None
    siguiente = ahora + timedelta(minutes=-ahora.minute % 15)
    desde_ahora = max(f"{dia.isoformat()}T09:00", agenda.a_texto(siguiente))

    def primero(desde: str):
        huecos = [h for p in profesionales
                  if (h := agenda.primer_hueco(conn, srv["id"], desde, persona_id=p, dias=1))
                  and h.inicio[:10] == dia.isoformat()]
        return min(huecos, key=lambda h: h.inicio) if huecos else None

    hueco = primero(desde_ahora) or primero(f"{dia.isoformat()}T09:00")
    if not hueco:
        return None
    cid = agenda.crear_cita(conn, paciente["cliente_id"], hueco.persona_id, srv["id"], hueco.inicio,
                            sala_id=hueco.sala_id, animal_id=paciente["id"],
                            notas="En ayunas desde las 22:00 de ayer (demo)")
    ini, fin = datetime.fromisoformat(hueco.inicio), datetime.fromisoformat(hueco.fin)
    if ini <= ahora:
        agenda.marcar_llegada(conn, cid, hueco.inicio)
    if fin <= ahora:
        caja.cobrar(conn, hueco.fin, recepcion,
                    [caja.Linea("servicio", srv["id"], persona_id=hueco.persona_id, cita_id=cid)],
                    [caja.Pago("tarjeta", srv["precio_cent"])], cliente_id=paciente["cliente_id"])
    return cid


# --- Fit (F1): horario de clases de un estudio de pilates, yoga y entrenamiento ---
# (tipo, días de la semana, hora, sala 0/1, monitor 0/1/2, plazas o None para las del tipo). Inventado.
HORARIO_FIT = [
    ("Ciclo indoor", (0, 1, 2, 3, 4), "07:30", 1, 1, None),
    ("Pilates suelo", (0, 2, 4), "09:00", 0, 0, None),
    ("Pilates máquina", (1, 3), "10:00", 0, 0, None),
    ("Entrenamiento funcional", (1, 3), "10:00", 1, 2, None),
    ("Pilates máquina", (0, 1, 2, 3), "18:00", 0, 0, None),
    ("Entrenamiento funcional", (0, 2), "18:00", 1, 1, None),
    ("Yoga", (0, 1, 2, 3), "19:15", 0, 2, None),
    ("Ciclo indoor", (1, 3), "19:15", 1, 1, None),
    ("Estiramientos", (4,), "18:30", 0, 2, None),
    ("Yoga", (5,), "10:00", 0, 2, None),
]
SOCIO_DEMO_PIN = "246810"  # inventado; la demo lo enseña al arrancar para probar la página de los socios


def _demo_fit_horario(conn: sqlite3.Connection, ahora: datetime) -> None:
    """El horario de clases y sus clases desde hace tres semanas hasta dentro de dos (antes que las citas: así los
    entrenamientos personales de la agenda caen fuera de las clases de cada monitor, F3)."""
    from . import clases

    hoy = ahora.date()
    desde = hoy - timedelta(days=21 + hoy.weekday())
    monitores = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE rol = 'profesional' ORDER BY id")]
    salas = [f["id"] for f in conn.execute("SELECT id FROM sala ORDER BY id")]
    tipos = {t["nombre"]: t["id"] for t in clases.tipos(conn)}
    momento = datetime.combine(desde, datetime.min.time())
    for tipo, dias, hora, sala, monitor, plazas in HORARIO_FIT:
        for d in dias:
            clases.crear_horario(conn, tipos[tipo], d, hora, salas[sala], monitores[monitor], desde, plazas=plazas,
                                 momento=momento)
    clases.asegurar(conn, desde, hoy + timedelta(days=13), desde)


BONO_CLASES_DEMO = (10, 8000)  # bono de 10 clases por 80 € (inventado)


def _demo_fit(conn: sqlite3.Connection, rnd, ahora: datetime, clientes: list[int]) -> dict:
    """Tres semanas de clases con asistencia, la de hoy en marcha y la que viene con clases llenas y lista de
    espera (una con alguien que acaba de subir y está sin avisar). Tres socios sin cuota van con bono de clases, que
    se gasta al pasar lista, y uno sin cuota ni bono paga la clase suelta (F3). Devuelve el socio con acceso."""
    from . import caja, clases
    from .seguridad import hash_pin

    hoy = ahora.date()
    monitores = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE rol = 'profesional' ORDER BY id")]
    recepcion = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion'").fetchone()["id"]
    suelta = conn.execute("SELECT id FROM servicio WHERE solo_caja = 1 ORDER BY id").fetchone()["id"]
    sesiones, precio = BONO_CLASES_DEMO
    for k, cl in enumerate(clientes[32:35]):  # bono de clases comprado hace unos días, en la caja
        vendido = (ahora - timedelta(days=4 - k)).strftime("%Y-%m-%dT07:00")
        caja.cobrar(conn, vendido, recepcion, [caja.Linea("bono", suelta, sesiones=sesiones, precio_unit_cent=precio,
                                                          caduca=(hoy + timedelta(days=60)).isoformat())],
                    [caja.Pago("tarjeta", precio)], cliente_id=cl)
    habituales = clientes[:36]
    llenas = set()
    for c in conn.execute("SELECT id, inicio, fin, plazas FROM clase ORDER BY inicio").fetchall():
        inicio = datetime.fromisoformat(c["inicio"])
        futura = inicio > ahora
        semana_que_viene = (inicio.date() - hoy).days >= 7
        # Las de la tarde de martes y jueves (pilates máquina, yoga) se llenan; el resto, entre medias y casi llenas.
        llena = inicio.weekday() in (1, 3) and c["inicio"][11:16] in ("18:00", "19:15") and not semana_que_viene
        quiere = c["plazas"] + rnd.randint(1, 3) if llena else rnd.randint(c["plazas"] // 3, c["plazas"])
        if semana_que_viene and not llena:
            quiere = quiere // 2  # la semana que viene aún se está llenando
        for cl in rnd.sample(habituales, min(quiere, len(habituales))):
            reservada = inicio - timedelta(days=rnd.randint(1, 5), hours=rnd.randint(0, 8))
            if conn.execute("SELECT 1 FROM cita WHERE cliente_id = ? AND estado != 'anulada' AND inicio < ?"
                            " AND fin > ?", (cl, c["fin"], c["inicio"])).fetchone():
                continue  # tiene un entrenamiento personal a esa hora
            try:
                clases.reservar(conn, c["id"], cl, reservada, origen=rnd.choice(("socio", "socio", "centro")))
            except Exception:  # noqa: BLE001 (ya tiene otra clase a esa hora: se salta)
                continue
        if llena and futura:
            llenas.add(c["id"])
        if not futura:  # asistencia de las clases que ya han empezado
            for r in conn.execute("SELECT id FROM reserva_clase WHERE clase_id = ? AND estado = 'reservada'",
                                  (c["id"],)).fetchall():
                if inicio.date() == hoy and datetime.fromisoformat(c["fin"]) > ahora and rnd.random() < .5:
                    continue  # la de ahora mismo: el monitor está pasando lista
                conn.execute("UPDATE reserva_clase SET asistencia = ?, asistencia_en = ? WHERE id = ?",
                             ("vino" if rnd.random() < .88 else "no_vino", c["inicio"], r["id"]))
            conn.execute("UPDATE reserva_clase SET estado = 'anulada', anulada_por = 'socio', anulada_en = ?"
                         " WHERE clase_id = ? AND estado = 'espera'", (c["inicio"], c["id"]))
            for r in conn.execute("SELECT id FROM reserva_clase WHERE clase_id = ? AND asistencia = 'vino'",
                                  (c["id"],)).fetchall():
                clases.gastar_bono(conn, r["id"])  # los del bono de clases gastan una sesión
    # Alguien anula en una clase llena de esta semana: sube el primero de la lista y queda por avisar.
    # Una que empiece dentro de más de una hora y 40 minutos: a menos de una hora la lista ya no sube sola (G1).
    llenas = {i for i in llenas if datetime.fromisoformat(conn.execute("SELECT inicio FROM clase WHERE id = ?", (i,))
                                                           .fetchone()["inicio"]) > ahora + clases.CORTE_ESPERA
              + timedelta(minutes=40)}
    if llenas:
        primera = min(llenas)
        r = conn.execute("SELECT id FROM reserva_clase WHERE clase_id = ? AND estado = 'reservada' ORDER BY id"
                         " LIMIT 1", (primera,)).fetchone()
        clases.anular_reserva(conn, r["id"], ahora - timedelta(minutes=40), por="socio")
    # Una clase de la semana que viene anulada (monitora de formación), con sus socios por avisar.
    otra = conn.execute("SELECT id FROM clase WHERE substr(inicio, 1, 10) >= ? AND substr(inicio, 12, 5) = '09:00'"
                        " ORDER BY inicio LIMIT 1", ((hoy + timedelta(days=7)).isoformat(),)).fetchone()
    if otra:
        clases.anular_clase(conn, otra["id"], "La monitora está de formación", monitores[0], ahora - timedelta(hours=2))
    # Acceso a la página de reservas: la mitad de los socios, y uno con un PIN conocido para probarla.
    for cl in habituales[1:18]:
        clases.dar_acceso(conn, cl)
    socio = habituales[0]
    conn.execute("UPDATE cliente SET socio_codigo = '100001', socio_pin_hash = ? WHERE id = ?",
                 (hash_pin(SOCIO_DEMO_PIN), socio))
    nombre = conn.execute("SELECT nombre || ' ' || apellidos FROM cliente WHERE id = ?", (socio,)).fetchone()[0]
    return {"nombre": nombre, "codigo": "100001", "pin": SOCIO_DEMO_PIN}


TARIFAS_DEMO = [("Ilimitada", 4900), ("2 días por semana", 3500), ("Mañanas", 2950)]  # precios inventados


def _demo_cuotas(conn: sqlite3.Connection, rnd, ahora: datetime, clientes: list[int]) -> None:
    """Cuotas de la demo (F2, FT3): tres tarifas, socios con mandato y cuota, el mes pasado remesado y ya cargado,
    este mes generado y pendiente de remesar (con socios nuevos que irán como primer adeudo) y un socio que retiró la
    domiciliación. IBAN de una entidad inventada (9999) e identificador de acreedor calculado del NIF inventado."""
    from . import cuotas

    admin = conn.execute("SELECT id FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()["id"]
    hoy = ahora.date()
    este = hoy.replace(day=1)
    pasado = (este - timedelta(days=1)).replace(day=1)
    cuotas.guardar_acreedor(conn, cuotas.identificador_acreedor(EMISOR_DEMO[0]),
                            cuotas.iban_con_control("ES", "99990001000000000001"))
    tarifas = [cuotas.crear_tarifa(conn, n, c) for n, c in TARIFAS_DEMO]
    nombres = {f["id"]: f"{f['nombre']} {f['apellidos'] or ''}".strip()
               for f in conn.execute("SELECT id, nombre, apellidos FROM cliente")}
    antiguos, nuevos = clientes[:26], clientes[26:32]
    for k, cl in enumerate(antiguos):
        firma = pasado - timedelta(days=rnd.randint(20, 400))
        cuotas.crear_mandato(conn, cl, nombres[cl], cuotas.iban_con_control("ES", f"99990002{cl:012d}"),
                             firma.isoformat(), admin, pasado)
        especial = (3900, "Familiar de otro socio (inventado)") if k == 6 else (None, None)  # tarifa especial (F3)
        cuotas.alta_cuota(conn, cl, tarifas[k % 3], (pasado - timedelta(days=60)).isoformat(), admin,
                          pasado - timedelta(days=60), importe_cent=especial[0], motivo_especial=especial[1])
    cuotas.generar_mes(conn, pasado.strftime("%Y-%m"), admin, pasado)
    cuotas.crear_remesa(conn, (pasado + timedelta(days=4)).isoformat(), admin,
                        datetime.combine(pasado, datetime.min.time()) + timedelta(hours=10))
    for k, cl in enumerate(nuevos):
        cuotas.crear_mandato(conn, cl, nombres[cl], cuotas.iban_con_control("ES", f"99990003{cl:012d}"),
                             (este + timedelta(days=min(k, max(hoy.day - 1, 0)))).isoformat()
                             if hoy.day > 1 else este.isoformat(), admin, hoy)
        cuotas.alta_cuota(conn, cl, tarifas[k % 2], este.isoformat(), admin, hoy)
    # Recibos devueltos del mes pasado (F3, FT4): uno sin saldo y otro de una cuenta cancelada, sin cobrar todavía;
    # y uno que el socio pidió devolver a su banco y ya pagó en recepción.
    recibo_de = {f["cliente_id"]: f["id"] for f in conn.execute("SELECT id, cliente_id FROM recibo WHERE periodo = ?",
                                                                 (pasado.strftime("%Y-%m"),))}
    devuelto = datetime.combine(pasado + timedelta(days=9), datetime.min.time()) + timedelta(hours=10)
    cuotas.marcar_devuelto(conn, recibo_de[antiguos[3]], "AM04", admin, devuelto)
    cuotas.marcar_devuelto(conn, recibo_de[antiguos[11]], "AC04", admin, devuelto, nota="Ha cambiado de banco")
    cuotas.marcar_devuelto(conn, recibo_de[antiguos[7]], "MD06", admin, devuelto + timedelta(days=3))
    cobro = max(devuelto + timedelta(days=6), ahora - timedelta(days=3))
    if cobro < ahora:
        cuotas.cobrar_deuda(conn, recibo_de[antiguos[7]], "efectivo", admin, cobro)
    cuotas.revocar_mandato(conn, antiguos[-1], admin, ahora - timedelta(days=2))
    cuotas.generar_mes(conn, este.strftime("%Y-%m"), admin, hoy)
