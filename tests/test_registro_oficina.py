"""El volcado de la oficina al repositorio (D-017): lo confidencial no entra y nadie elige la ruta."""

import importlib.util
import json
from pathlib import Path

import pytest

RUTA = Path(__file__).resolve().parents[1] / "tools" / "registro_oficina.py"


@pytest.fixture()
def volcado(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("registro_oficina", RUTA)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    monkeypatch.setattr(m, "DATOS", str(tmp_path / "repo" / "datos"))
    monkeypatch.setattr(m, "MD", str(tmp_path / "repo" / "a" / "precedents"))
    noche = iter(range(9))

    def volcar(**colecciones):
        entrada = tmp_path / f"noche{next(noche)}"
        entrada.mkdir()
        for c, d in colecciones.items():
            filas = [{"id": k, "data": v} for k, v in d.items()]
            (entrada / f"{c}.json").write_text(json.dumps(filas), encoding="utf-8")
        db, _ = m.fusionar(str(entrada))
        m.render(db)
        return db

    volcar.raiz = tmp_path / "repo"
    return volcar


def _todo(raiz: Path) -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in raiz.rglob("*") if p.is_file())


def test_de_un_proyecto_confidencial_no_queda_nada(volcado):
    volcado(projects={"p1": {"name": "SECRETO nombre", "confidencial": True}, "p2": {"name": "Normal"}},
            tasks={"t1": {"title": "SECRETO", "project": "p1", "created": "2026-12-24"},
                   "z1": {"text": "SECRETO pieza", "piece": 1, "parent": "t1", "created": "2026-12-24"},
                   "t2": {"title": "Encargo normal", "project": "p2", "created": "2026-12-24"}},
            chats={"comj": {"list": [{"role": "assistant", "content": "SECRETO chat", "task": "t1", "t": "1"},
                                     {"role": "user", "content": "chat normal", "task": "t2", "t": "2"}]}},
            rules={"comj": {"list": ["regla"], "once": [{"task": "t1", "txt": "SECRETO"},
                                                        {"task": "t2", "txt": "vale"}]}},
            decisions={"D-900": {"t": "SECRETO", "task": "t1"}})
    todo = _todo(volcado.raiz)
    assert "SECRETO" not in todo and "Encargo normal" in todo and "chat normal" in todo and "vale" in todo


def test_la_noche_siguiente_tampoco_aunque_el_proyecto_no_venga(volcado):
    """El volcado solo trae lo que ha cambiado: el proyecto se marcó otro día."""
    volcado(projects={"p1": {"name": "x", "confidencial": True}},
            tasks={"t1": {"title": "SECRETO", "project": "p1"}})
    volcado(tasks={"t9": {"title": "SECRETO nuevo", "project": "p1"}},
            chats={"comj": {"list": [{"role": "assistant", "content": "SECRETO", "task": "t1", "t": "5"}]}})
    assert "SECRETO" not in _todo(volcado.raiz)
    volcado(projects={"p1": {"name": "Ya no", "confidencial": False}},
            tasks={"t10": {"title": "Abierto", "project": "p1"}})
    assert "Abierto" in _todo(volcado.raiz)


def test_nadie_elige_donde_se_escribe(volcado):
    volcado(tasks={"t1": {"title": "x", "created": "../../fuera"}, "a/../b": {"title": "y", "created": "../.."}},
            convs={"c/../": {"from": "../x", "to": "ceo", "startedIso": "../../../..", "lines": []}})
    dentro = volcado.raiz / "a" / "precedents"
    escritos = [p for p in volcado.raiz.rglob("*.md")]
    assert escritos and all(dentro in p.parents for p in escritos)
