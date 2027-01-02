"""Lo que el asistente guarda en la zona privada: solo lo que falta en la oficina, y nunca en el repositorio."""
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
import faro_privado as fp  # noqa: E402


def cerebro(*trozos):
    docs = {p: {"id": p, "p": p, "t": p} for p, _ in trozos}
    return {"docs": list(docs.values()), "chunks": [{"d": p, "h": "", "t": x} for p, x in trozos]}


def test_solo_lo_que_falta_o_ha_cambiado():
    examen = ("processes/examenes-puestos/x.md", "respuesta")
    todo = cerebro(("docs/10-plan.md", "nuevo"), ("docs/a.md", "igual"), examen)
    puesto = cerebro(("docs/10-plan.md", "viejo"), ("docs/a.md", "igual"))
    assert [(c["p"], c["x"]) for c in fp.faltan(todo, puesto)] == [("docs/10-plan.md", "nuevo")]


def test_reparte_sin_perder_ni_pasarse():
    lista = [{"p": "a", "t": "", "h": "", "x": "ñ" * 300} for _ in range(20)]
    partes = fp.reparte(lista, tope=2000)
    assert sum(partes, []) == lista and len(partes) > 1


def test_no_escribe_dentro_del_repositorio():
    with pytest.raises(SystemExit):
        fp.main("da-igual.json", str(RAIZ / "salida"))
