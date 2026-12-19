"""Demo de Alojamientos (A4, 15/12/2026; AP3 de `servicios/oficios/TERMINADO.md`). **Todo inventado**: el alojamiento,
su NIF, las direcciones, los huéspedes, sus documentos y el calendario de la plataforma no existen.

Lo que deja: un alojamiento profesional con seis unidades (cinco apartamentos y una casa rural); unos dos meses de
reservas de todos los orígenes (un mes atrás y otro adelante); hoy, en el Ático, una salida y una llegada; una reserva
anulada; un .ics de Booking.com importado con un solape; partes en todos los estados (comunicado, falta un dato,
vencido sin comunicar; los pasados, firmados en la tablet salvo el vencido, AL11); las limpiezas de días pasados
hechas, una de hoy a medias y las de los próximos días asignadas; las estancias de la última semana de hasta 400 €
facturadas (menos la última, A9); y la petición de reseña encendida con las de las salidas de ayer preparadas (no sale
nada).

La llama `demo.crear_demo_completa` cuando el perfil tiene el módulo «reservas» (el perfil `alojamientos`, activo
desde A1 el 16/12: `python3 -m centros --demo --sector alojamientos`). La prueba `test_alojamientos_a4.py` la llama
directamente.
"""

from __future__ import annotations

import base64
import sqlite3
from datetime import datetime, timedelta

from . import alojamientos as al
from . import alojamientos_calendario as ac
from . import alojamientos_factura as af
from . import alojamientos_firma as afi
from . import alojamientos_parte as ap
from . import alojamientos_salida as sal
from .demo import firma_demo

ENLACE_RESENA = "https://resenas.ejemplo.invalid/apartamentos-demo"  # inventado: no lleva a ningún sitio
ALOJAMIENTO = {"profesional": True, "titular": "Apartamentos Ejemplo SL (inventada)", "nif": "B00000000",
               "municipio": "Villaejemplo", "provincia": "Provincia Demo", "telefono": "600000900",
               "correo": "reservas@ejemplo.invalid", "web": "https://apartamentos.ejemplo.invalid",
               "url_anuncio": "https://apartamentos.ejemplo.invalid/anuncio", "tipo_establecimiento": "Apartamentos"
               " turísticos", "denominacion": "Apartamentos Ejemplo", "direccion": "Calle Inventada 10",
               "codigo_postal": "00000", "localidad": "Villaejemplo", "provincia_establecimiento": "Provincia Demo"}
# (nombre, tipo, plazas, habitaciones, dirección)
UNIDADES = [("Ático", "apartamento", 4, 2, "Calle Inventada 10, 4.º"), ("Bajo A", "apartamento", 2, 1,
            "Calle Inventada 10, bajo A"), ("Bajo B", "apartamento", 3, 1, "Calle Inventada 10, bajo B"),
            ("Primero", "apartamento", 5, 2, "Calle Inventada 10, 1.º"), ("Estudio", "apartamento", 2, 1,
            "Calle Inventada 12, estudio"), ("Casa rural La Era", "casa", 8, 4, "Camino Inventado s/n")]
ORIGENES = ("directa", "airbnb", "booking", "directa", "vrbo", "otra", "booking", "airbnb")
NOMBRES = [("Lucía", "García", "Prieto"), ("Marco", "Rossi", None), ("Ana", "López", "Ruiz"),
           ("Emma", "Schmidt", None), ("Pablo", "Martín", "Sanz"), ("Claire", "Dubois", None)]


def _viajero(i: int, nombre: tuple, completo: bool = True) -> dict:
    n, a1, a2 = nombre
    d = {"nombre": n, "apellido1": a1}
    if completo:
        d.update({"apellido2": a2, "sexo": "mujer" if i % 2 == 0 else "hombre", "documento": f"DEMO{i:05d}",
                  "soporte": f"SOP{i:06d}", "tipo_documento": "pasaporte" if a2 is None else "dni",
                  "nacionalidad": "España" if a2 else "Otro país (inventado)",
                  "fecha_nacimiento": f"{1960 + i % 40}-0{1 + i % 9}-1{i % 9}",
                  "residencia_direccion": f"Calle Inventada {20 + i}", "residencia_localidad": "Villaejemplo",
                  "residencia_pais": "España", "telefono_movil": f"6000009{i:02d}",
                  "correo": f"viajero{i}@ejemplo.invalid", "no_consta": ["telefono_fijo"]})
        if a2 is None:
            d["no_consta"].append("apellido2")
    return d


HOMBRES = {"Javier", "Pablo", "Álvaro", "Hugo", "Daniel", "Sergio", "Iván", "Rubén", "Marcos", "Adrián"}


def _titular(conn: sqlite3.Connection, r: dict, i: int, completo: bool) -> dict:
    """A11 (F10 de la auditoría A10): en la demo, el titular de la reserva viaja y es el primer viajero del parte, con
    su nombre, sus apellidos y su fecha de nacimiento de la ficha (antes era otra persona y confundía en «Hoy»)."""
    c = conn.execute("SELECT nombre, apellidos, fecha_nacimiento FROM cliente WHERE id = ?",
                     (r["cliente_id"],)).fetchone()
    apellidos = (c["apellidos"] or "").split(" ", 1)
    d = _viajero(i, (c["nombre"], apellidos[0], apellidos[1] if len(apellidos) > 1 else "Demo"), completo)
    if completo:
        d["sexo"] = "hombre" if c["nombre"] in HOMBRES else "mujer"
        if c["fecha_nacimiento"]:
            d["fecha_nacimiento"] = c["fecha_nacimiento"]
    return d


def _parte(conn: sqlite3.Connection, rid: int, persona: int, momento: datetime, i: int, completo: bool) -> None:
    r = al.reserva(conn, rid)
    for k in range(r["viajeros"] if completo else 1):
        datos = _titular(conn, r, i, completo) if k == 0 else _viajero(i + k, NOMBRES[(i + k) % len(NOMBRES)], completo)
        vid = ap.guardar_viajero(conn, rid, datos, persona, momento=momento)
        if completo:
            ap.documento_visto(conn, vid, persona, momento)
    if completo:
        ap.guardar_pago(conn, rid, {"tipo": "transferencia", "medio": "Banco inventado", "titular": r["titular"],
                                    "fecha": r["fecha_contrato"]}, persona, momento)


def crear(conn: sqlite3.Connection, ahora: datetime, clientes: list[int]) -> dict:
    """Deja el alojamiento inventado de la demo. `clientes`: los de la demo genérica, que hacen de titulares."""
    duena = conn.execute("SELECT id FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()["id"]
    recepcion = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion' ORDER BY id").fetchone()["id"]
    limpieza = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE rol = 'profesional' ORDER BY id")]
    hoy = ahora.date()
    alta = ahora - timedelta(days=60)
    al.guardar_alojamiento(conn, ALOJAMIENTO, duena, alta)
    unidades = [al.crear_unidad(conn, {"nombre": n, "tipo": t, "plazas": p, "habitaciones": h, "direccion": d,
                                       "localidad": "Villaejemplo", "codigo_postal": "00000", "internet": True},
                                alta) for n, t, p, h, d in UNIDADES]
    # A7 (AL16): lo que dice la dueña de cada unidad para el IVA (Ley 37/1992, art. 20.Uno.23.º e'). Los apartamentos,
    # amueblados y sin servicios; la casa rural, con desayuno (servicio propio de la industria hotelera).
    for (_n, t, *_), uid in zip(UNIDADES, unidades, strict=True):
        con_desayuno = t == "casa"
        af.guardar_iva_unidad(conn, uid, {"amueblada": True, "servicios_hoteleros": con_desayuno,
                                          "servicios": "Desayuno y cambio de ropa a mitad de estancia" if con_desayuno
                                          else None, "residencia_dueno": False}, duena, alta)

    # Reservas: un mes atrás y otro adelante, estancias de 2 a 6 noches con algún hueco. El Ático sale y entra hoy.
    reservas: list[int] = []
    n = 0
    for ui, uid in enumerate(unidades):
        plazas = UNIDADES[ui][2]
        dia = hoy - timedelta(days=30 - ui)
        while dia < hoy + timedelta(days=30):
            noches = 2 + (n * 7 + ui) % 5
            if ui == 0 and dia < hoy < dia + timedelta(days=noches):  # el Ático: que una salga hoy
                noches = (hoy - dia).days
            origen = ORIGENES[n % len(ORIGENES)]
            contrato = min(dia - timedelta(days=10 + n % 20), hoy)
            rid = al.crear_reserva(conn, clientes[n % len(clientes)], {
                "unidad_id": uid, "llegada": dia.isoformat(), "salida": (dia + timedelta(days=noches)).isoformat(),
                "viajeros": 1 + n % plazas, "precio_cent": (6000 + 1500 * plazas) * noches, "origen": origen,
                "referencia_origen": None if origen == "directa" else f"DEMO{n:06d}",
                "fecha_contrato": contrato.isoformat()}, recepcion, ahora)
            reservas.append(rid)
            n += 1
            dia += timedelta(days=noches + (0 if ui == 0 or n % 3 else 1 + n % 3))

    # Una anulada (de las de la semana que viene).
    futura = next(r for r in reservas if al.reserva(conn, r)["llegada"] > (hoy + timedelta(days=7)).isoformat())
    # A11 (F8 de la auditoría A10): hace 20 horas, no 24, para que su baja se vea pendiente y no venza al arrancar.
    al.anular_reserva(conn, futura, "El huésped cambia de planes (inventado)", recepcion, ahora - timedelta(hours=20))

    # Partes: los de antes de hoy, comunicados (menos uno); la llegada de hoy, completa sin comunicar; la de mañana, con
    # un solo nombre (falta casi todo); y una en curso con la llegada vencida sin comunicar.
    def de(r: int) -> dict:
        return al.reserva(conn, r)

    # A5 (16/12/2026): antes solo se comunicaban las ocho últimas y la pantalla abría con más de cien plazos vencidos
    # de la demo; ahora todas las pasadas salvo una, y las altas de las futuras que ya se hicieron días atrás.
    pasadas = [r for r in reservas if de(r)["llegada"] < hoy.isoformat() and de(r)["estado"] == "confirmada"]
    vencida = pasadas[-8] if len(pasadas) >= 8 else pasadas[0]
    for i, r in enumerate(pasadas):
        llegada = datetime.fromisoformat(f"{de(r)['llegada']}T{de(r)['hora_llegada']}")
        _parte(conn, r, recepcion, llegada, 10 * i, completo=True)
        ap.registrar_llegada(conn, r, recepcion, llegada)
        if r == vencida:  # esta se quedó sin comunicar (vencida) y sin firmar (AL11)
            continue
        for k, e in enumerate(afi.pendientes(conn, r)):  # A8 (AL11): firmados al llegar (rúbrica inventada)
            afi.firmar(conn, r, e["viajero_id"], base64.b64encode(firma_demo(r * 7 + k)).decode(), recepcion,
                      llegada + timedelta(minutes=5 + k))
        for p in ap.plazos(conn, r, llegada + timedelta(hours=2)):
            if not p["comunicado"]:
                ap.apuntar_comunicado(conn, r, p["version"], recepcion, justificante=f"DEMO-JUST-{r}-{p['version']}",
                                      momento=llegada + timedelta(hours=2))
    for r in reservas:  # las altas de las reservas futuras hechas días atrás, comunicadas en su día
        if de(r)["llegada"] >= hoy.isoformat():
            for p in ap.plazos(conn, r, ahora):
                if p["tipo"] == "alta" and p["estado"] == "vencido":
                    cuando = datetime.fromisoformat(p["desde"]) + timedelta(hours=3)
                    ap.apuntar_comunicado(conn, r, p["version"], recepcion,
                                          justificante=f"DEMO-JUST-{r}-{p['version']}", momento=cuando)
    hoy_llega = next((r for r in reservas if de(r)["llegada"] == hoy.isoformat() and de(r)["unidad_id"] == unidades[0]),
                     None)
    if hoy_llega:
        _parte(conn, hoy_llega, recepcion, ahora, 90, completo=True)
    manana = next((r for r in reservas if de(r)["llegada"] == (hoy + timedelta(days=1)).isoformat()
                   and de(r)["estado"] == "confirmada"), None)
    if manana:
        _parte(conn, manana, recepcion, ahora, 95, completo=False)

    # Calendario de Booking.com en el Bajo A con un bloqueo que pisa una reserva directa (el solape se avisa).
    bajo = unidades[1]
    directa = next(r for r in reservas if de(r)["unidad_id"] == bajo and de(r)["llegada"] > hoy.isoformat()
                   and de(r)["estado"] == "confirmada")
    pisa = datetime.fromisoformat(de(directa)["llegada"]).date()
    libre = hoy + timedelta(days=40)
    cal = ac.crear_calendario(conn, bajo, "booking", duena, momento=ahora - timedelta(days=2))
    ics = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Plataforma inventada//Demo//ES\r\n"
           f"BEGIN:VEVENT\r\nUID:demo-1@plataforma.invalid\r\nDTSTAMP:20270101T000000Z\r\n"
           f"DTSTART;VALUE=DATE:{pisa:%Y%m%d}\r\nDTEND;VALUE=DATE:{pisa + timedelta(days=2):%Y%m%d}\r\n"
           "SUMMARY:CLOSED - Not available\r\nEND:VEVENT\r\n"
           f"BEGIN:VEVENT\r\nUID:demo-2@plataforma.invalid\r\nDTSTAMP:20270101T000000Z\r\n"
           f"DTSTART;VALUE=DATE:{libre:%Y%m%d}\r\nDTEND;VALUE=DATE:{libre + timedelta(days=3):%Y%m%d}\r\n"
           "SUMMARY:CLOSED - Not available\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n").encode()
    ac.importar(conn, cal, ics, duena, archivo="booking-bajo-a.ics", momento=ahora - timedelta(days=1))

    # Limpiezas: las de días pasados, hechas; de hoy, una a medias; las de los próximos días, casi todas asignadas.
    tareas = [dict(f) for f in conn.execute("SELECT id, dia FROM limpieza WHERE estado = 'pendiente' ORDER BY dia, id")]
    de_hoy = [t for t in tareas if t["dia"] == hoy.isoformat()]
    for k, t in enumerate(tareas):
        quien = limpieza[k % len(limpieza)] if limpieza else recepcion
        if t["dia"] < hoy.isoformat():
            cuando = datetime.fromisoformat(f"{t['dia']}T12:00")
            sal.asignar(conn, t["id"], quien, recepcion)
            sal.empezar(conn, t["id"], quien, cuando)
            for p in sal.ficha(conn, t["id"], quien)["puntos"]:
                sal.marcar_punto(conn, t["id"], p["id"], True, quien, cuando + timedelta(minutes=40))
            sal.terminar(conn, t["id"], quien, incidencia="Falta una bombilla en el baño (inventado)" if k == 3
                         else None, momento=cuando + timedelta(minutes=75))
        elif t["dia"] <= (hoy + timedelta(days=3)).isoformat() and k % 4 != 0:
            sal.asignar(conn, t["id"], quien, recepcion)  # las de los próximos días, casi todas asignadas
    if len(de_hoy) >= 2:
        quien = sal.ficha(conn, de_hoy[1]["id"], recepcion)["persona_id"] or recepcion
        sal.empezar(conn, de_hoy[1]["id"], quien, ahora)
        for p in sal.ficha(conn, de_hoy[1]["id"], quien)["puntos"][:4]:
            sal.marcar_punto(conn, de_hoy[1]["id"], p["id"], True, quien, ahora)

    # A9 (AP3): las estancias de la última semana que caben en factura simplificada (hasta 400 € con IVA, RD 1619/2012,
    # art. 4.1.a), facturadas hoy por recepción con el IVA propuesto (AL16), menos la última, que se queda sin factura
    # para que «Hoy» lo recuerde. Las de más de 400 € se quedan sin factura: la completa pide el NIF del huésped.
    desde = (hoy - timedelta(days=7)).isoformat()
    semana = [r for r in reservas if de(r)["estado"] == "confirmada"
              and de(r)["precio_cent"] <= af.MAX_SIMPLIFICADA_CENT and desde < de(r)["salida"] < hoy.isoformat()]
    semana.sort(key=lambda r: (de(r)["salida"], r))
    for r in semana[:-1]:
        regimen = af.propuesta(conn, r)["regimen"]
        if regimen is not None:
            af.emitir(conn, r, recepcion, regimen, momento=ahora)

    _agenda(conn, ahora, reservas)

    # Reseña: encendida con el enlace inventado; se preparan las de las salidas de los últimos días (no sale nada).
    sal.cambiar_resena(conn, duena, activa=True, enlace=ENLACE_RESENA)
    resenas = sal.preparar_resenas(conn, hoy)
    return {"unidades": len(unidades), "reservas": len(reservas), "resenas": len(resenas)}


def _agenda(conn: sqlite3.Connection, ahora: datetime, reservas: list[int]) -> int:
    """A11 (F3 de la auditoría A10): la agenda de la demo sale de las reservas, no de la demo de un centro. Una
    «Entrega de llaves y bienvenida» a la hora de llegada de cada reserva confirmada de hoy a 10 días, con su titular
    y con quien esté libre del equipo. Las limpiezas van en su módulo (A5), no aquí; nada se cobra en caja (la estancia
    se factura desde la reserva). Si la agenda tiene sitio en un alojamiento lo dicen los dueños (AP5)."""
    from . import agenda

    s = conn.execute("SELECT id FROM servicio WHERE nombre = 'Entrega de llaves y bienvenida'").fetchone()
    if s is None:
        return 0
    hoy, hasta = ahora.date().isoformat(), (ahora.date() + timedelta(days=10)).isoformat()
    hechas = 0
    for r in sorted((al.reserva(conn, x) for x in reservas), key=lambda r: (r["llegada"], r["hora_llegada"], r["id"])):
        if r["estado"] != "confirmada" or not hoy <= r["llegada"] <= hasta:
            continue
        inicio = f"{r['llegada']}T{r['hora_llegada']}"
        if inicio < agenda.a_texto(ahora):
            continue
        hueco = agenda.primer_hueco(conn, s["id"], inicio, dias=1)
        if hueco is None or hueco.inicio[:10] != r["llegada"]:
            continue
        agenda.crear_cita(conn, r["cliente_id"], hueco.persona_id, s["id"], hueco.inicio, sala_id=hueco.sala_id)
        hechas += 1
    return hechas
