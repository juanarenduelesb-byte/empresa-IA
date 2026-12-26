"""Lo que salió al ensayar los guiones de venta en la demo (V1, 26/12/2026). Todo inventado."""

from datetime import datetime
from pathlib import Path

from centros import db, demo

APP_JS = Path(db.__file__).parent / "web" / "app.js"


def test_en_la_demo_nadie_le_arregla_la_barba_a_una_mujer():
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "peluqueria", ahora=datetime(2026, 12, 23, 11, 20))
    nombres = {f["nombre"] for f in conn.execute(
        "SELECT cl.nombre FROM cita ci JOIN cliente cl ON cl.id = ci.cliente_id"
        " JOIN servicio s ON s.id = ci.servicio_id WHERE s.nombre = 'Arreglo de barba'")}
    mujeres = set(demo.NOMBRES[:demo.NOMBRES.index("Javier")])
    assert nombres and not nombres & mujeres


def test_la_ficha_dice_la_cita_mas_cercana():
    """El servidor manda las citas de la más lejana a la más cercana: con dos por venir salía la segunda."""
    fuente = APP_JS.read_text(encoding="utf-8")
    linea = next(x for x in fuente.splitlines() if x.lstrip().startswith("const proxima = d.citas"))
    assert ".find(" not in linea and ".pop()" in linea
