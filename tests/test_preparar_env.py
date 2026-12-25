"""El `.env` del portátil (24/12/2026): con lo que crea `tools/preparar_env.py` se puede entrar en la oficina."""

import re
from pathlib import Path

import pytest
from preparar_env import EJEMPLOS, main, preparar

EJEMPLO = (Path(__file__).resolve().parent.parent / ".env.example").read_text(encoding="utf-8")


def _valores(texto: str) -> dict[str, str]:
    return dict(re.findall(r"^([A-Z_]+)=(.*)$", texto, re.M))


def test_cambia_todos_los_valores_de_ejemplo_y_casan_entre_si(monkeypatch):
    texto = preparar(EJEMPLO)
    v = _valores(texto)
    assert not [e for e in EJEMPLOS if e in texto] and "cambia-est" not in "".join(v.values())
    assert f":{v['VARIOS_APP_PASSWORD']}@" in v["VARIOS_DATABASE_URL"]
    assert f":{v['POSTGRES_PASSWORD']}@" in v["VARIOS_DATABASE_URL_ADMIN"]
    assert len({v["POSTGRES_PASSWORD"], v["VARIOS_APP_PASSWORD"], v["VARIOS_JWT_SECRETO"]}) == 3
    assert _valores(preparar(EJEMPLO))["VARIOS_JWT_SECRETO"] != v["VARIOS_JWT_SECRETO"]
    # Lo demás se queda igual, también la clave de la IA, vacía.
    assert v["VARIOS_ANTHROPIC_API_KEY"] == "" and _valores(EJEMPLO).keys() == v.keys()

    from varios.api.identidad import emitir

    monkeypatch.setenv("VARIOS_JWT_SECRETO", v["VARIOS_JWT_SECRETO"])
    assert emitir("u", "c")


def test_no_pisa_un_env_que_ya_existe_ni_ensena_los_valores(tmp_path, capsys):
    (tmp_path / ".env.example").write_text(EJEMPLO, encoding="utf-8")
    assert main(tmp_path) == 0
    antes = (tmp_path / ".env").read_text(encoding="utf-8")
    assert (tmp_path / ".env").stat().st_mode & 0o077 == 0
    assert main(tmp_path) == 1
    assert (tmp_path / ".env").read_text(encoding="utf-8") == antes
    salida = capsys.readouterr().out
    assert not [x for x in _valores(antes).values() if len(x) == 64 and x in salida]


def test_si_el_ejemplo_cambia_se_nota():
    with pytest.raises(ValueError, match="preparar_env"):
        preparar(EJEMPLO.replace("cambia-esta-otra", "otra-cosa"))
