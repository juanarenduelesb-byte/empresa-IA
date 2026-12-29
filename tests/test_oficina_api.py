# ruff: noqa: E501 (el código de la página, en líneas largas)
"""R9 (29/12/2026): la oficina servida por la API, con el motor que retoma encargos. Prueba `oficina/api.js` de verdad en
Node, con una API de mentira que sigue `encargo.json`. Con navegador, PostgreSQL y la API: `tools/ensayo_api.py`.
Todo inventado."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="hace falta node para el código de la página")

BASE = r"""
const fs = require('fs'), DEF = JSON.parse(fs.readFileSync('processes/definitions/encargo.json', 'utf8'));
const G = {}; DEF.transiciones.forEach(t => { G[t.de] = [...new Set([...(G[t.de] || []), ...t.a])]; });
const almacen = () => { const m = {}; return {getItem: k => k in m ? m[k] : null, setItem: (k, v) => { m[k] = String(v); }, removeItem: k => { delete m[k]; }}; };
const API = {enc: {}, pasos: [], sin: [], modo: null, n: 0};
global.window = {localStorage: almacen(), sessionStorage: almacen()};
global.localStorage = window.localStorage; global.sessionStorage = window.sessionStorage;
global.setInterval = () => 1; global.clearInterval = () => {};
const da = (d, s = 200) => ({ok: s < 400, status: s, json: async () => d});
const mueve = (e, a, quien, motivo) => { API.pasos.push(e.estado + '>' + a); e.ultimo_cambio = {actor: quien, nombre: quien, de: e.estado, a, motivo}; e.estado = a; };
global.fetch = async (ruta, o = {}) => {
  const m = o.method || 'GET', b = o.body ? JSON.parse(o.body) : {}, x = API.modo && API.modo(m, ruta);
  if (x === 'corte') throw new Error('Failed to fetch');
  if (x) return da({detail: 'error ' + x}, x);
  if (ruta === '/definiciones/encargo') return da({transiciones: G});
  if (ruta === '/yo') return da({usuario_id: 'juan', nombre: 'Juan'});
  if (ruta === '/siniestros') return da({siniestros: API.sin});
  if (ruta === '/encargos' && m === 'GET') return da(JSON.parse(JSON.stringify(Object.values(API.enc))));
  if (ruta === '/encargos') { const id = 'e' + ++API.n; API.enc[id] = {id, titulo: b.titulo, estado: 'RECIBIDO', version: 1, riesgo: b.riesgo, autor_id: 'juan', aprobacion: null, tareas: [], ultimo_cambio: {actor: 'juan', a: 'RECIBIDO'}}; return da(API.enc[id], 201); }
  let q = /^\/encargos\/(\w+)\/estado$/.exec(ruta);
  if (q) { const e = API.enc[q[1]]; if (!(G[e.estado] || []).includes(b.a)) return da({detail: 'no se puede'}, 409); mueve(e, b.a, 'juan', b.motivo); return da(e); }
  q = /^\/encargos\/(\w+)\/aprobaciones$/.exec(ruta);
  if (q) { const e = API.enc[q[1]]; mueve(e, 'PENDIENTE_APROBACION', 'juan', b.motivo); e.aprobacion = {id: 'a' + q[1], decision: 'pendiente', solicitada_por: 'juan', caduca_en: '2027-01-15T10:00:00Z', creado_en: '2027-01-12T10:00:00Z'}; return da(e.aprobacion, 201); }
  return da({detail: 'ruta ' + ruta}, 404);
};
const T = {}, dichos = []; let guardados = 0;
const pon = t => { guardados++; T[t.id] = t; V.guardar('tasks', t); };
const copia = x => JSON.parse(JSON.stringify(x));
const quita = id => { const t = T[id]; delete T[id]; V.borrar(t); };
const OPS = {toast: m => dichos.push(m), estado() {}, tareas: () => T, quitar: quita,
  guardarApi(id, api) { if (T[id]) pon({...copia(T[id]), api}); },
  actualizar(id, c) { const x = copia(T[id] || {}); if (!x.id || !Object.keys(c).some(k => c[k] === null ? k in x : JSON.stringify(x[k]) !== JSON.stringify(c[k]))) return;
    for (const k in c) if (c[k] === null) delete x[k]; else x[k] = c[k]; if (x.status !== 'aprob') delete x.caduca; pon(x); },
  importar(e, st) { const id = 'api-' + e.id; if (!T[id]) pon({id, title: e.titulo, status: st, apiLectura: 1, api: {id: e.id, estado: e.estado}}); return id; },
  importarPieza() {}};
const calma = async () => { for (let i = 0; i < 60; i++) await new Promise(s => setImmediate(s)); };
const pasa = async (id, ...estados) => { for (const s of estados) { pon({...copia(T[id] || {id, title: 'Informe inventado', risk: 'bajo', log: []}), ...(typeof s === 'string' ? {status: s} : s)}); await calma(); } };
eval(fs.readFileSync('oficina/api.js', 'utf8')); const V = window.VariosAPI;
(async () => {
  global.location = {protocol: 'file:', pathname: '/', hash: '', search: ''}; await V.iniciar(OPS); await V.conectar('x');
  const fin = await (async () => { %s })(); console.log(JSON.stringify(fin));
})().catch(e => { console.error(e); process.exit(1); });
"""


def _node(guion: str):
    r = subprocess.run(["node", "-e", BASE.replace("%s", guion)], capture_output=True, text=True, timeout=60, cwd=RAIZ)
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout)


def test_lo_borrado_se_cancela_y_no_vuelve_como_de_fuera():
    r = _node("""await pasa('t', 'cola', 'marcha'); quita('t'); await calma(); await V.leer(); await V.leer(); await calma();
      return [API.enc.e1.estado, Object.keys(T)];""")
    assert r == ["CANCELADO", []]


def test_lo_borrado_sin_conexion_se_cancela_al_volver():
    r = _node("""await pasa('t', 'cola', 'marcha'); API.modo = () => 'corte'; quita('t'); await calma(); API.modo = null;
      await V.leer(); await calma(); await V.leer(); await calma(); return [API.enc.e1.estado, Object.keys(T)];""")
    assert r == ["CANCELADO", []]


def test_descartar_uno_de_fuera_no_lo_mueve_y_vuelve_si_alguien_lo_cambia():
    r = _node("""API.enc.z = {id: 'z', titulo: 'De otra persona', estado: 'RECIBIDO', autor_id: 'ana', tareas: []};
      await V.leer(); const antes = Object.keys(T); quita('api-z'); await calma(); await V.leer(); const luego = Object.keys(T);
      const pasos = API.pasos.length; mueve(API.enc.z, 'EN_CLASIFICACION', 'ana', 'sigue'); await V.leer();
      return [antes, luego, pasos, Object.keys(T)];""")
    assert r == [["api-z"], [], 0, ["api-z"]]


def test_reintentar_y_maquetar_no_dejan_pasos_que_nadie_dio():
    r = _node("""await pasa('t', 'cola', 'marcha', 'cola', 'marcha', 'revision', 'maqueta', {status: 'cola', avance: 'repasado'},
      'marcha', 'maqueta', {status: 'hecha', avance: ''}); return API.pasos;""")
    assert r == ["RECIBIDO>EN_CLASIFICACION", "EN_CLASIFICACION>PLANIFICADO", "PLANIFICADO>EN_EJECUCION",
                 "EN_EJECUCION>EN_QA", "EN_QA>PENDIENTE_APROBACION"]


def test_parado_tras_tres_intentos_es_escalado():
    r = _node("""await pasa('t', 'cola', 'marcha', {status: 'preg', parado: 'Claude no ha contestado bien'});
      const e = API.enc.e1.estado; await pasa('t', {status: 'cola', parado: ''}, 'marcha'); return [e, API.enc.e1.estado];""")
    assert r == ["ESCALADO", "EN_EJECUCION"]


@pytest.mark.parametrize("fallo", ["'corte'", "500"])
def test_lo_que_no_se_pudo_guardar_se_guarda_al_volver(fallo):
    r = _node(f"""API.modo = m => m === 'POST' ? {fallo} : null; await pasa('t', 'cola', 'marcha', 'hecha'); const n = Object.keys(API.enc).length;
      API.modo = null; await V.leer(); await calma(); await V.leer(); await calma();
      return [n, Object.values(API.enc).map(e => e.estado), T.t.status, Object.keys(T)];""")
    assert r == [0, ["PENDIENTE_APROBACION"], "hecha", ["t"]]


def test_un_paso_propio_a_medias_no_sale_como_cambio_de_otro():
    r = _node("""await pasa('t', 'cola'); let n = 0; API.modo = (m, r) => /estado$/.test(r) && ++n === 1 ? (mueve(API.enc.e1, 'EN_EJECUCION', 'juan', 'x'), 500) : null;
      await pasa('t', 'marcha'); await V.leer(); await calma(); return [T.t.status, T.t.question || '', API.enc.e1.estado];""")
    assert r == ["marcha", "", "EN_EJECUCION"]


def test_si_caduca_la_entrada_se_dice_y_al_volver_se_guarda():
    r = _node("""await pasa('t', 'cola'); API.modo = () => 401; await pasa('t', 'marcha', 'hecha'); const viva = V.activa(), avisos = dichos.length;
      API.modo = null; await V.conectar('y'); await calma(); return [viva, avisos, /caducado/.test(dichos[0]), API.enc.e1.estado];""")
    assert r == [False, 1, True, "PENDIENTE_APROBACION"]


def test_lo_entregado_no_se_reabre_porque_caduque_su_aprobacion():
    r = _node("""await pasa('t', 'cola', 'marcha', 'hecha'); const e = API.enc.e1; e.aprobacion.decision = 'caducada'; mueve(e, 'ESCALADO', 'sistema:caducidad', '');
      const n = API.pasos.length; for (let i = 0; i < 3; i++) { await V.leer(); await calma(); } const g = guardados; await V.leer(); await calma();
      return [T.t.status, e.estado, API.pasos.length - n, guardados - g];""")
    assert r == ["hecha", "ESCALADO", 0, 0]


def test_lo_entregado_que_espera_en_la_api_no_se_reescribe_en_cada_lectura():
    r = _node("""await pasa('t', 'cola', 'marcha', 'hecha'); await V.leer(); await calma(); const g = guardados; await V.leer(); await V.leer(); await calma();
      return guardados - g;""")
    assert r == 0


def test_volver_a_hacer_lo_cancelado_lo_da_de_alta_otra_vez():
    r = _node("""await pasa('t', 'cola', 'marcha'); mueve(API.enc.e1, 'BLOQUEADO', 'ana', ''); mueve(API.enc.e1, 'CANCELADO', 'ana', 'No hace falta');
      await V.leer(); const antes = T.t.status; await pasa('t', 'cola', 'marcha', 'hecha'); await V.leer(); await calma();
      return [antes, API.enc.e1.estado, API.enc.e2.estado, Object.keys(T)];""")
    assert r == ["rech", "CANCELADO", "PENDIENTE_APROBACION", ["t"]]


def test_los_siniestros_solo_salen_en_su_bandeja():
    r = _node("""window.Siniestros = {}; API.enc.s = {id: 's', titulo: 'Siniestro inventado', estado: 'PENDIENTE_APROBACION', autor_id: 'agente', tareas: []};
      await V.leer(); const antes = Object.keys(T); API.sin = [{id: 's', espera: 'aprobacion'}]; await V.leer(); await calma();
      return [antes, Object.keys(T), V.siniestrosEsperan(), API.pasos.length];""")
    assert r == [["api-s"], [], 1, 0]
