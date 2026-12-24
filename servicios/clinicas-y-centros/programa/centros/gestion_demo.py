"""Demo de Gestión (perfil `gestion`): sigue donde acaba la de Presupuestos y le añade facturas, cobros, gastos y pagos.

Tiene algo en cada tarjeta de «Hoy»: aceptados sin facturar, una factura vencida, otra cobrada a medias, otra
rectificada y vuelta a hacer, gastos por pagar y gastos a los que les falta algo. Todo inventado; los NIF no son
válidos a propósito.
"""

from __future__ import annotations

import base64
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from . import gestion_cuentas, gestion_factura, gestion_gasto, pdf_sencillo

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


def _facturas(conn: sqlite3.Connection, persona: int, ahora: datetime) -> None:
    pendientes = gestion_factura.por_facturar(conn)
    for i, p in enumerate(pendientes[:-SIN_FACTURAR]):
        cliente = conn.execute("SELECT c.* FROM cliente c JOIN pres x ON x.cliente_id = c.id WHERE x.id = ?",
                               (p["pres_id"],)).fetchone()
        if not cliente["fiscal_nif"]:  # un particular da su NIF cuando se le pide la factura
            conn.execute("UPDATE cliente SET fiscal_nif = ?, fiscal_direccion = ? WHERE id = ?",
                         (f"0000{cliente['id']:04d}X", f"Calle Inventada {cliente['id']} · 28000 Ciudad"
                                                       " Demo", cliente["id"]))
        cuando = min(datetime.fromisoformat(f"{p['aceptado_el']}T18:00") + timedelta(days=6), ahora)
        retencion = 100 if i == 1 else 0  # quien está en módulos (RD 439/2007, art. 95.6)
        dia = (cuando - timedelta(days=1)).date().isoformat()
        propuesta = gestion_factura.propuesta(conn, p["version_id"], cuando.date())
        fid = gestion_factura.facturar(conn, p["version_id"], persona, dia, momento=cuando,
                                       retencion_bp=retencion if str(retencion) in propuesta["retenciones"] else 0)
        if i == 3:  # la dirección estaba mal: rectificativa y otra
            gestion_factura.rectificar(conn, fid, "La dirección del cliente estaba mal", persona, momento=cuando)
            gestion_factura.facturar(conn, p["version_id"], persona, dia, momento=cuando)
        queda = gestion_cuentas.cuenta(conn, p["version_id"])["pendiente_cent"]
        cobra = {1: 0, 4: queda // 2}.get(i, queda)  # la segunda, vencida; la quinta, a medias
        if cobra:
            dia_cobro = min(cuando + timedelta(days=5), ahora).date().isoformat()
            gestion_cuentas.cobrar(conn, p["version_id"], persona, dia_cobro,
                                   cobra, "transferencia", momento=ahora)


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


def completar(conn: sqlite3.Connection, ahora: datetime, carpeta: Path | None = None) -> None:
    persona = conn.execute("SELECT id FROM persona WHERE rol = 'admin' ORDER BY id").fetchone()[0]
    _facturas(conn, persona, ahora)
    _gastos(conn, persona, ahora, carpeta)
