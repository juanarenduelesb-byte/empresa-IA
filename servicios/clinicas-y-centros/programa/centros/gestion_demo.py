"""Demo de Gestión (perfil `gestion`): sigue donde acaba la de Presupuestos y le añade facturas, cobros, gastos y pagos.

Tiene algo en cada tarjeta de «Hoy»: aceptados por facturar (uno, con su señal ya facturada y cobrada), una factura
vencida, otra cobrada a medias, otra en dos veces, otra de cada mes con su
cuota preparada, otra rectificada y vuelta a hacer, gastos por pagar y gastos a los
que les falta algo. Todo inventado; los NIF no son válidos a propósito.
"""

from __future__ import annotations

import base64
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from . import facturas_recibidas, gestion_cuentas, gestion_cuotas, gestion_factura, gestion_gasto, pdf_sencillo
from . import presupuestos as pr
from . import presupuestos_firma as pf

CON_SENAL = 2  # la tercera se cobró en dos veces: señal y factura final
SIN_FACTURAR = 2  # los últimos aceptados se dejan para enseñar cómo se factura

# (días atrás, proveedor, NIF, número, categoría, concepto, [(IVA, base)], retención, días hasta vencer, justificante,
#  cuánto está pagado: todo, la mitad o nada)
GASTOS = [
    (84, "Almacén Eléctrico Inventado", "B10000001", "A-1041", "material", "Cable, tubo y cajas",
     [(2100, 41230)], 0, 30, True, 1),
    (71, "Seguros Ficticios", "A10000002", "P-77812", "seguros", "Responsabilidad civil", [(0, 28400)], 0, 0, True, 1),
    (58, "Gestoría Ejemplo", "00000001R", "2026/118", "gestoria", "Trimestre", [(2100, 18000)], 1500, 15, True, 1),
    (45, "Taller Inventado", "B10000003", "T-552", "vehiculo", "Cambio de aceite y pastillas",
     [(2100, 16850)], 0, 0, True, 1),
    (33, "Almacén Eléctrico Inventado", "B10000001", "A-1187", "material", "Cuadro y diferenciales",
     [(2100, 63875)], 0, 30, True, 0.5),
    (24, "Telefonía Inventada", "A10000004", "F-99213", "suministros", "Móvil e internet",
     [(2100, 4120)], 0, 0, False, 1),
    (16, "Gasolinera Ficticia", None, "0098812", "vehiculo", "Gasóleo", [(2100, 5785)], 0, 0, True, 1),
    (9, "Herramientas de Ejemplo", "B10000005", "H-310", "herramienta", "Taladro y manual de uso",
     [(2100, 15900), (400, 1200)], 0, 15, True, 0),
    (6, "Pintor Inventado", "00000002W", "12", "subcontratas", "Repaso de pintura del salón",
     [(2100, 12000)], 0, 9, False, 0),
    (3, "Almacén Eléctrico Inventado", "B10000001", "A-1290", "material", "Focos y luminarias",
     [(2100, 22640)], 0, 30, True, 0),
    (2, "Parking del centro", None, None, "vehiculo", None, [(2100, 992)], 0, 0, False, 1),
]


def _papel(proveedor: str, numero: str | None) -> str:
    p = pdf_sencillo.Pdf("Justificante inventado")
    p.pagina()
    p.texto(50, 70, proveedor, 16, negrita=True)
    p.texto(50, 95, f"Factura {numero or 'sin número'} · documento inventado para la demo", 10)
    return base64.b64encode(p.bytes()).decode("ascii")


def _con_nif(conn: sqlite3.Connection, pres_id: int) -> None:
    """Un particular da su NIF cuando se le pide la factura."""
    cliente = conn.execute("SELECT c.id, c.fiscal_nif FROM cliente c JOIN pres x ON x.cliente_id = c.id WHERE x.id = ?",
                           (pres_id,)).fetchone()
    if not cliente["fiscal_nif"]:
        conn.execute("UPDATE cliente SET fiscal_nif = ?, fiscal_direccion = ? WHERE id = ?",
                     (f"0000{cliente['id']:04d}X", f"Calle Inventada {cliente['id']} · 28000 Ciudad Demo",
                      cliente["id"]))


def _senal(conn: sqlite3.Connection, persona: int, p: dict, cuando: datetime) -> None:
    """La mitad al empezar, como dicen las condiciones de estos presupuestos."""
    _con_nif(conn, p["pres_id"])
    gestion_factura.facturar(conn, p["version_id"], persona, cuando.date().isoformat(), momento=cuando, clase="senal",
                             importe_cent=p["total_cent"] // 2, forma="transferencia")


def _facturas(conn: sqlite3.Connection, persona: int, ahora: datetime, cuota: int) -> None:
    """`cuota`: el presupuesto de cada mes; sus facturas salen en su día, entre las demás, que van numeradas por
    fecha."""
    pendientes = gestion_factura.por_facturar(conn)
    ultima = datetime.min
    for i, p in enumerate(pendientes[:-SIN_FACTURAR]):
        _con_nif(conn, p["pres_id"])
        aceptado = datetime.fromisoformat(f"{p['aceptado_el']}T18:00")
        cuando = min(aceptado + timedelta(days=6), ahora)
        retencion = 100 if i == 1 else 0  # quien está en módulos (RD 439/2007, art. 95.6)
        dia = cuando.date().isoformat()  # el mismo día, como pide un particular (RD 1619/2012, art. 11.1)
        clase = "final" if i == CON_SENAL else "total"
        if i == CON_SENAL:  # señal al empezar y factura final al acabar
            senal = min(max(aceptado + timedelta(days=1), ultima), cuando)
            _cuotas_hasta(conn, persona, cuota, senal)
            _senal(conn, persona, p, senal)
        _cuotas_hasta(conn, persona, cuota, cuando)
        propuesta = gestion_factura.propuesta(conn, p["version_id"], cuando.date())
        fid = gestion_factura.facturar(conn, p["version_id"], persona, dia, momento=cuando, clase=clase,
                                       retencion_bp=retencion if str(retencion) in propuesta["retenciones"] else 0)
        if i == 3:  # la dirección estaba mal: rectificativa y otra
            gestion_factura.rectificar(conn, fid, "La dirección del cliente estaba mal", persona, momento=cuando)
            gestion_factura.facturar(conn, p["version_id"], persona, dia, momento=cuando)
        ultima = cuando
        queda = gestion_cuentas.cuenta(conn, p["version_id"])["pendiente_cent"]
        cobra = {1: 0, 4: queda // 2}.get(i, queda)  # la segunda, vencida; la quinta, a medias
        if cobra:
            dia_cobro = min(cuando + timedelta(days=5), ahora).date().isoformat()
            gestion_cuentas.cobrar(conn, p["version_id"], persona, dia_cobro,
                                   cobra, "transferencia", momento=ahora)
    # De los dos que están por facturar, el primero ya ha pagado la mitad: enseña «lo que queda».
    p = pendientes[-SIN_FACTURAR]
    senal = min(max(datetime.fromisoformat(f"{p['aceptado_el']}T18:00") + timedelta(days=1), ultima), ahora)
    _cuotas_hasta(conn, persona, cuota, senal)
    _senal(conn, persona, p, senal)
    _cuotas_hasta(conn, persona, cuota, ahora, menos=1)  # la última queda preparada, para enseñar cómo se aprueba


def _cuotas_hasta(conn: sqlite3.Connection, persona: int, vid: int, cuando: datetime, menos: int = 0) -> None:
    """Hace y cobra las cuotas que ya tocaban ese día, cada una en el suyo."""
    preparadas = gestion_cuotas.situacion(conn, vid, cuando.date())["preparadas"]
    for x in preparadas[:len(preparadas) - menos]:
        dia = datetime.fromisoformat(f"{x['toca']}T09:00")
        fid = gestion_cuotas.facturar(conn, [(vid, x["periodo"])], persona, dia)[0]
        gestion_cuentas.cobrar(conn, vid, persona, x["toca"], gestion_factura.ver(conn, fid)["total_cent"],
                               "domiciliacion", momento=dia, factura_id=fid)


def _cuota(conn: sqlite3.Connection, persona: int, ahora: datetime) -> int:
    """La revisión de cada mes de una empresa: dos cuotas hechas y cobradas, y la tercera preparada para aprobarla."""
    empezo = ahora - timedelta(days=80)
    cliente = conn.execute("SELECT id FROM cliente WHERE fiscal_nif GLOB 'B*' ORDER BY id LIMIT 1").fetchone()[0]
    pid = pr.crear(conn, cliente, {"titulo": "Revisión eléctrica del local", "contrato": "empresa", "cada": "mes",
                                   "condiciones": "Una visita al mes. Dura un año y se deja avisando con un mes."},
                   persona, empezo)
    for texto, precio in (("Visita de revisión", 6500), ("Prueba de los diferenciales", 1800)):
        pr.anadir_linea(conn, pid, {"descripcion": texto, "cantidad_mil": 1000, "precio_cent": precio}, empezo)
    vid = pr.presentar(conn, pid, persona, empezo)
    pf.aceptar(conn, vid, persona, "Ana Inventada", medio="papel", fecha_papel=empezo.date().isoformat(),
               autorizado=True, momento=empezo)
    gestion_cuotas.empezar(conn, vid, persona, empezo.date().isoformat(), plazo_dias=15, momento=empezo)
    return vid


def _gastos(conn: sqlite3.Connection, persona: int, ahora: datetime, carpeta: Path | None) -> None:
    for dias, proveedor, nif, numero, categoria, concepto, iva, retencion, plazo, papel, pagado in GASTOS:
        dia = (ahora - timedelta(days=dias)).date()
        gid = gestion_gasto.apuntar(
            conn, persona, proveedor, dia.isoformat(), categoria, [{"tipo_bp": t, "base_cent": b} for t, b in iva],
            nif=nif, numero=numero, concepto=concepto, retencion_bp=retencion,
            vencimiento=(dia + timedelta(days=plazo)).isoformat(),
            adjunto_base64=_papel(proveedor, numero) if papel and carpeta else None, carpeta=carpeta,
            momento=ahora - timedelta(days=dias))
        if pagado:
            total = gestion_gasto.ver(conn, gid)["a_pagar_cent"]
            gestion_cuentas.pagar(conn, gid, persona, dia.isoformat(), round(total * pagado),
                                  "tarjeta" if plazo == 0 else "transferencia", momento=ahora - timedelta(days=dias))


def _recibidas(conn: sqlite3.Connection, persona: int, ahora: datetime, carpeta: Path | None) -> None:
    """Tres facturas por revisar: una leída y que cuadra, otra con dudas y un PDF sin leer. **La lectura está escrita
    a mano:** el programa no trae lector, y la pantalla lo dice."""
    if carpeta is None:
        return
    aqui, ids = Path(__file__).parent, []
    for archivo, nombre in (("demo_recibida_1.png", "almacen-cable.png"),
                            ("demo_recibida_2.png", "foto-ferreteria.png")):
        contenido = base64.b64encode((aqui / archivo).read_bytes()).decode("ascii")
        ids.append(facturas_recibidas.subir(conn, carpeta, contenido, nombre, persona, ahora))
    facturas_recibidas.subir(conn, carpeta, _papel("Imprenta Inventada", "I-88"), "imprenta-tarjetas.pdf", persona,
                             ahora)
    for fid, datos in zip(ids, (
            {"proveedor": "Almacén Eléctrico Inventado", "nif": "B10000001", "numero": "A-1312",
             "fecha": ahora.date().replace(day=1), "iva": [{"tipo": "21", "base": "216.40", "cuota": "45.44"}],
             "total": "261.84"},
            # La fecha está borrosa y el total, mal leído (109,91 en vez de 100,91): lo ve quien lo mira.
            {"proveedor": "Ferretería de Ejemplo", "nif": "B10000006", "numero": "2026-0457",
             "iva": [{"tipo": "21", "base": "83.40", "cuota": "17.51"}], "total": "109.91"}), strict=True):
        facturas_recibidas.guardar_lectura(conn, fid, facturas_recibidas.Lectura.model_validate(datos),
                                           "una lectura escrita a mano para la demo", ahora.date())


def completar(conn: sqlite3.Connection, ahora: datetime, carpeta: Path | None = None) -> None:
    persona = conn.execute("SELECT id FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()[0]
    _facturas(conn, persona, ahora, _cuota(conn, persona, ahora))
    _gastos(conn, persona, ahora, carpeta)
    _recibidas(conn, persona, ahora, carpeta)
