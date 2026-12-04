"""Centro inventado para enseñar el programa (`python -m centros --demo`). Todo es ficticio.

Los PIN de la demo se imprimen en la consola al arrancar: no son secretos porque la base de la demo es de
usar y tirar y solo lleva datos inventados.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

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

NOMBRES_DEMO = {
    "peluqueria": "Peluquería Demo (inventada)",
    "estetica": "Centro de Estética Demo (inventado)",
    "dental": "Clínica Dental Demo (inventada)",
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
                        semilla: int = 7) -> dict:
    """Centro inventado con tres semanas de citas cobradas, el día de hoy en marcha y la semana que viene.

    Todo es ficticio (nombres de una lista, teléfonos 600 000 1xx). Sirve para que la demo se vea como un
    centro de verdad: agenda llena, clientes con historial, caja con tickets, bonos, fórmulas y stock bajo.
    """
    import random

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
    profesionales = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    servicios = [dict(f) for f in conn.execute("SELECT id, duracion_min, precio_cent FROM servicio ORDER BY id")]
    productos = [f["id"] for f in conn.execute("SELECT id FROM producto WHERE stock > 1 ORDER BY id")]
    recepcion = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion'").fetchone()["id"]
    cortos = [s for s in servicios if s["duracion_min"] <= 60] or servicios

    def llenar_dia(dia: date, por_persona: int) -> list[int]:
        hechas = []
        for prof in profesionales:
            desde = f"{dia.isoformat()}T09:00"
            for _ in range(por_persona):
                s = rnd.choice(cortos if rnd.random() < .8 else servicios)
                hueco = agenda.primer_hueco(conn, s["id"], desde, persona_id=prof, dias=1)
                if not hueco or hueco.inicio[:10] != dia.isoformat():
                    break
                cita = agenda.crear_cita(conn, rnd.choice(clientes), prof, s["id"], hueco.inicio,
                                         sala_id=hueco.sala_id)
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

    # Confirmaciones apuntadas por recepción: casi todo lo de hoy y mañana, menos lo de más adelante.
    rnd_conf = random.Random(semilla + 1)
    for c in conn.execute("SELECT id, inicio FROM cita WHERE estado = 'pendiente' AND llego_en IS NULL"
                          " AND inicio >= ? ORDER BY id", (agenda.a_texto(ahora),)).fetchall():
        dias_falta = (date.fromisoformat(c["inicio"][:10]) - hoy).days
        if rnd_conf.random() < (.8 if dias_falta <= 1 else .45 if dias_falta <= 4 else .15):
            agenda.marcar_confirmada(conn, c["id"], (ahora - timedelta(hours=rnd_conf.randint(2, 30))).strftime(
                "%Y-%m-%dT%H:%M"))

    # Bonos vendidos y fórmulas de color (peluquería).
    servicio_bono = next(x for x in servicios if x["precio_cent"] > 0)
    for cl in clientes[:4]:
        caja.cobrar(conn, (ahora - timedelta(days=10)).strftime("%Y-%m-%dT10:00"), recepcion,
                    [caja.Linea("bono", servicio_bono["id"], sesiones=5,
                                precio_unit_cent=servicio_bono["precio_cent"] * 4)],
                    [caja.Pago("tarjeta", servicio_bono["precio_cent"] * 4)], cliente_id=cl)
    _demo_caja(conn, rnd, ahora, clientes, recepcion, servicio_bono["id"], productos)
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
    if "avisos" in perfil.modulos:  # avisos encendidos, con enlace de reseña y correo del centro inventados
        from . import avisos, correo

        for tipo in ("recordatorio", "cumpleanos", "sin_venir", "sin_cobrar"):
            avisos.cambiar_config(conn, tipo, activo=True)
        avisos.cambiar_config(conn, "resena", activo=True, enlace=ENLACE_RESENA_DEMO)
        avisos.cambiar_config(conn, "recordatorio", por_correo=True)
        correo.cambiar_remitente(conn, CORREO_DEMO)
    conn.commit()
    return {"sector": perfil.sector, "dia": dia_hoy.isoformat(), "citas": citas_total, "clientes": len(clientes),
            "equipo": [(p["nombre"], p["rol"], p["pin"]) for p in EQUIPO_COMPLETO]}


ENLACE_RESENA_DEMO = "https://resenas.ejemplo.invalid/centro-demo"  # inventado: no lleva a ningún sitio
CORREO_DEMO = "hola@centro-demo.invalid"  # inventado: el correo está en modo de prueba y no sale
EMISOR_DEMO = ("B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")  # NIF y dirección inventados
FISCALES_DEMO = [("Estudio Creativo Inventado SL", "B11111111", "Avenida Ficticia 8, 2.º B · 28000 Ciudad Demo"),
                 ("Consultoría Ejemplo SL", "B22222222", "Plaza Imaginaria 3 · 28000 Ciudad Demo")]


def _demo_caja(conn, rnd, ahora: datetime, clientes: list[int], recepcion: int, servicio_bono: int,
               productos: list[int]) -> None:
    """Caja de la demo: datos fiscales, facturas emitidas (simplificadas, completas y una rectificativa), una
    venta anulada y sesiones de bono gastadas. Todo inventado."""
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
    for t in conn.execute("SELECT id, cliente_id, fecha FROM ticket WHERE anulado = 0 AND fecha <= ? AND total_cent > 0"
                          " ORDER BY fecha, id", (hasta,)).fetchall():
        if t["cliente_id"] in con_datos:
            c = conn.execute("SELECT * FROM cliente WHERE id = ?", (t["cliente_id"],)).fetchone()
            facturacion.emitir(conn, t["id"], recepcion, "completa", facturacion.Destinatario(
                c["fiscal_nombre"], c["fiscal_nif"], c["fiscal_direccion"]))
        elif rnd.random() < .3 or t["id"] == (anular[0][0] if anular else None):
            facturacion.emitir(conn, t["id"], recepcion)
    for t, motivo, dias in anular:
        caja.anular(conn, t, motivo, recepcion, (ahora - timedelta(days=dias)).strftime("%Y-%m-%dT18:10"))
