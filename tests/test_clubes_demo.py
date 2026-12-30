"""Demo de clubes: que la simulación no se contradiga y que la demo se monte con lo que hay en el repositorio."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
DEMO = RAIZ / "servicios" / "clubes" / "demo"

GUION = """
import { CLUBES, Club, HOYOS, MINUTOS } from '%s';
const r = {};
r.par = HOYOS.reduce((s, h) => s + h.par, 0); r.vuelta = HOYOS.reduce((s, h) => s + MINUTOS[h.par], 0);
r.pisadas = 0; r.negativas = 0;
for (const id of ['padel', 'tenis', 'mixto']) {
  const c = new Club(CLUBES[id]);
  for (const a of c.res) for (const b of c.res)
    if (a !== b && a.pista === b.pista && a.ini < b.fin && a.fin > b.ini) r.pisadas++;
  for (let t = 500; t < 1420; t += 7) {
    const k = c.caja(t); if (k.pista < 0 || k.bar < 0 || k.debe < 0) r.negativas++;
  }
}
const g = new Club(CLUBES.golf); const v = g.grupos;
const seguidas = () => v.every((x, i) => !i || x.s.every((s, h) => s > v[i - 1].s[h]));
r.seguidas = seguidas(); r.llenas = v.every(x => x.jug.length <= 4);
const x = v.find(q => q.ini === 560), t = 703;
x.fijo[11] = t - 3; g.simular(); r.hoyo = g.donde(x, t).h;
console.log(JSON.stringify(r));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="hace falta node")
def test_la_simulacion_no_se_contradice(tmp_path):
    (tmp_path / "datos.mjs").write_text((DEMO / "datos.js").read_text(encoding="utf-8"), encoding="utf-8")
    guion = tmp_path / "g.mjs"
    guion.write_text(GUION % "./datos.mjs", encoding="utf-8")
    r = json.loads(subprocess.run(["node", str(guion)], capture_output=True, text=True, check=True).stdout)
    assert (r["par"], r["vuelta"]) == (72, 270)
    assert r["pisadas"] == 0, "dos reservas en la misma pista a la vez"
    assert r["negativas"] == 0
    assert r["seguidas"], "una partida adelanta a la de delante sin que nadie la deje pasar"
    assert r["llenas"]
    assert r["hoyo"] == 11, "el marshal la recoloca y no va donde ha dicho"


def test_la_demo_se_monta_con_lo_que_hay(tmp_path):
    subprocess.run(["bash", str(DEMO / "montar.sh"), str(tmp_path)], check=True)
    for f in ("index.html", "app.js", "foto.js", "fotos/golf.webp",
              "vendor/three.module.js", "vendor/BufferGeometryUtils.js"):
        assert (tmp_path / f).stat().st_size > 500
    portada = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "de ejemplo" in portada and "Foto hecha con IA" in portada
