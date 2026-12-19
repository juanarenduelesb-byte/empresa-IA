"""P3: catálogo de capacidades (processes/capacidades.json) y validación de parámetros, sin base de datos."""

import pytest

from varios.procesos.capacidades import (
    REDACTADO,
    ParametrosNoValidos,
    catalogo,
    redactar,
    validar_catalogo,
    validar_parametros,
)


def test_el_catalogo_es_valido_y_todo_es_simulado():
    assert validar_catalogo() == []
    assert set(catalogo()) == {"documento.leer", "modelo.extraer_hechos", "aseguradora.abrir_parte"}
    assert all(c["simulada"] for c in catalogo().values())


def test_una_accion_externa_sin_aprobacion_no_pasa():
    malo = {"x": dict(catalogo()["aseguradora.abrir_parte"], id="x", requiere_aprobacion=False)}
    assert any("aprobación" in e for e in validar_catalogo(malo))
    real = {"y": dict(catalogo()["documento.leer"], id="y", simulada=False)}
    assert any("simuladas" in e for e in validar_catalogo(real))


def test_parametros_exactos_con_tipo_y_largo():
    cap = catalogo()["aseguradora.abrir_parte"]
    bien = {"poliza_numero": "P-1", "fecha_siniestro": "2027-01-10", "descripcion": "Agua"}
    assert validar_parametros(cap, bien) == bien
    for malo in ({**bien, "extra": "x"}, {"poliza_numero": "P-1"}, {**bien, "fecha_siniestro": "ayer"},
                 {**bien, "descripcion": "x" * 2001}, {**bien, "descripcion": "  "}, {**bien, "poliza_numero": 7},
                 ["no", "es", "un", "objeto"]):
        with pytest.raises(ParametrosNoValidos):
            validar_parametros(cap, malo)


def test_redactar_oculta_lo_marcado_y_corta_lo_largo():
    cap = catalogo()["aseguradora.abrir_parte"]
    r = redactar(cap, {"poliza_numero": "P" * 500, "descripcion": "Lucía García", "fecha_siniestro": "2027-01-10"})
    assert r["descripcion"] == REDACTADO and len(r["poliza_numero"]) == 200
    assert redactar(None, {"a": "secreto"}) == {"a": REDACTADO}
    assert redactar(cap, "texto suelto") == {"_tipo": "str"}
