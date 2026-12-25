"""GT4 (24/12/2026): la demo de Gestión enseña algo en cada tarjeta y sus cuentas cuadran (GEP3). Todo inventado."""

from datetime import datetime

import pytest
from centros import db, demo, gestion_factura, gestion_gasto
from centros import gestion_cuentas as gc


@pytest.mark.parametrize("ahora", [datetime(2027, 1, 20, 9), datetime(2026, 12, 24, 9), datetime(2027, 3, 1, 9)])
def test_la_demo_tiene_de_todo_y_cuadra(con_gestion, tmp_path, ahora):
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "gestion", ahora=ahora, carpeta_archivos=tmp_path)
    hoy = ahora.date()
    h = gc.hoy(c, hoy)
    assert len(h["por_facturar"]) == 2 and h["vencidas"] and h["pagos_semana"] and h["sin_completar"] >= 2
    estados = {f["estado"] for f in gc.facturas(c, hoy)}
    assert {"cobrada", "vencida", "rectificada", "rectifica"} <= estados
    for f in gestion_factura.lista(c):
        assert gestion_factura.verificar(c, f["id"])
        assert f["fecha"] <= hoy.isoformat()
    assert any(x["pagado_cent"] for x in gc.por_pagar(c, hoy))
    gastos = gestion_gasto.lista(c, "2026-01-01", hoy.isoformat())["gastos"]
    assert {g["falta"] == [] for g in gastos} == {True, False}
    c.close()


@pytest.mark.parametrize("ahora", [datetime(2027, 1, 20, 9), datetime(2026, 12, 24, 9), datetime(2027, 3, 1, 9)])
def test_la_demo_factura_cada_cosa_en_su_dia(con_gestion, tmp_path, ahora):
    """Repaso del 25/12: las cuotas de la demo salían todas hoy, y al abrirlas avisaban de que iban tarde."""
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "gestion", ahora=ahora, carpeta_archivos=tmp_path)
    for f in gestion_factura.lista(c):
        assert gestion_factura.ver(c, f["id"])["aviso_plazo"] is None, f["codigo"]
    c.close()
