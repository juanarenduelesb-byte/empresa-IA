"""«Varios» pasa a «Esclusa» en las instrucciones, sin tocar lo que reciben hoy los agentes (W14, docs/40)."""

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "tools"))

import nombre_esclusa as N  # noqa: E402
from org_data import agentes as datos  # noqa: E402

from varios.agentes.versiones import CARPETA, Historial, agentes_actuales, huella, instrucciones_de  # noqa: E402


def test_solo_cambia_el_nombre_de_la_empresa():
    assert N.con_esclusa("La voz de Varios.") == "La voz de Esclusa."
    for igual in ("src/varios/calidad", "marca-varios", "VARIOS-001-1", "varios clientes", "window.VariosAPI",
                  "Varios agentes pueden compartir la misma"):
        assert N.con_esclusa(igual) == igual
    assert N.con_esclusa({"a": ["Varios", ("x", "de Varios")]}) == {"a": ["Esclusa", ["x", "de Esclusa"]]}


def test_cada_puesto_que_dice_varios_tiene_guardada_su_version_con_esclusa_sin_activar():
    hoy = agentes_actuales()
    for p in (r.stem for r in CARPETA.glob("*.jsonl")):
        h = Historial.cargar(CARPETA / f"{p}.jsonl")
        nueva = N.con_esclusa(instrucciones_de(hoy[p]))
        v = next((v for v in h.versiones() if h.version(v)["huella_instrucciones"] == huella(nueva)), None)
        assert v is not None, f"{p}: falta su versión con «Esclusa» (python3 tools/nombre_esclusa.py proponer)"
        assert not re.search(r"\bVarios\b", json.dumps(nueva, ensure_ascii=False)), p


def test_proponer_no_repite_ni_cambia_la_ficha_de_hoy(tmp_path):
    for p in N.pendientes():
        (tmp_path / f"{p}.jsonl").write_bytes((CARPETA / f"{p}.jsonl").read_bytes())
    antes = (RAIZ / "tools" / "org_data" / "agentes.py").read_bytes()
    assert N.proponer(tmp_path) == {}
    assert (RAIZ / "tools" / "org_data" / "agentes.py").read_bytes() == antes


def test_aplicar_deja_la_ficha_igual_que_la_version_propuesta(tmp_path):
    for nombre in ("agentes.py", "habilidades.py"):
        (tmp_path / nombre).write_bytes((RAIZ / "tools" / "org_data" / nombre).read_bytes())
    N.aplicar(tmp_path)
    espacio = {"__name__": "org_data.agentes_nuevo", "__package__": "org_data"}
    exec(compile((tmp_path / "agentes.py").read_text(encoding="utf-8"), "agentes.py", "exec"), espacio)
    nuevos = {a["id"]: a for a in json.loads(json.dumps(espacio["A"]))}
    for a in json.loads(json.dumps(datos.A)):
        assert instrucciones_de(nuevos[a["id"]]) == N.con_esclusa(instrucciones_de(a)), a["id"]
    assert not any("Varios" in r for r in espacio["REGLAS_OFICINA"])
    assert N.aplicar(tmp_path) == []
