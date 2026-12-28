// Recorre la oficina como una persona: cada sección y cada ficha, en 1440, 820 y 390, en claro y en oscuro, con un Claude
// simulado. Avisa de errores, de lo que se sale de la pantalla y de textos cortados o vacíos.
//   node tools/recorrido_oficina.mjs [carpeta para capturas]
//   DATOS=<copia.json> (colección → id → documento) y CEREBRO=<brain.json> para hacerlo con una copia de los datos de verdad.
//   La copia no se guarda en el repositorio.
import fs from 'fs'; import path from 'path';
import { Oficina, cierra, pausa } from './oficina_simulada.mjs';
const FOTOS = process.argv[2], SOLO = process.env.SOLO; if (FOTOS) fs.mkdirSync(FOTOS, { recursive: true });
const datos = process.env.DATOS ? JSON.parse(fs.readFileSync(process.env.DATOS, 'utf8')) : {};
const SECCIONES = ['bApr', 'bAg', 'bBoard', 'bCal', 'bProj', 'bCli', 'bEq', 'bOrg', 'bBrain', 'bDec'];
const avisos = new Map(), apunta = (donde, que) => avisos.set(que, [...(avisos.get(que) || []), donde]);
// Lo que se sale por la derecha o queda cortado sin remedio dentro de lo que se ve.
const mira = () => {
  const o = [], W = innerWidth, capa = document.querySelector('#drawer.on') || document.querySelector('#full.on') || document.body;
  if (document.documentElement.scrollWidth > W + 1) o.push('la página se desplaza a los lados');
  for (const e of capa.querySelectorAll('button,a,h1,h2,h3,h4,p,b,small,span,td,label,input,select')) {
    const r = e.getBoundingClientRect(); if (!r.width || !r.height || r.top > innerHeight || r.bottom < 0) continue;
    const s = getComputedStyle(e); if (s.visibility === 'hidden' || s.opacity === '0') continue;
    let c = e.parentElement, corre = false; while (c && c !== capa) { const v = getComputedStyle(c).overflowX; if (/auto|scroll|hidden/.test(v)) { corre = true; break; } c = c.parentElement; }
    const t = (e.innerText || e.value || '').trim().replace(/\s+/g, ' ').slice(0, 60);
    if (!corre && r.right > W + 2) o.push('se sale: ' + e.tagName + ' «' + t + '»');
    if (e.tagName === 'BUTTON' && !t && !e.getAttribute('aria-label') && !e.title) o.push('botón sin nombre: ' + e.outerHTML.slice(0, 90));
    if (/undefined|\bNaN\b|\[object|\bnull\b/.test(t)) o.push('texto roto: «' + t + '»');
  }
  return [...new Set(o)].slice(0, 12);
};
for (const [ancho, alto] of [[1440, 900], [820, 1100], [390, 844]]) for (const tema of ['light', 'dark']) {
  if (SOLO && SOLO !== `${ancho}-${tema}`) continue;
  const o = new Oficina(); o.base = JSON.parse(JSON.stringify(datos)); o.cerebro = process.env.CEREBRO; o.ahora = process.env.AHORA && new Date(process.env.AHORA);
  const p = await o.abre('juan', { ancho, alto }), foto = async n => { await p.clock.runFor(700); await pausa(350); for (const x of await p.evaluate(mira)) apunta(`${n} ${ancho} ${tema}`, x); if (FOTOS) await p.screenshot({ path: path.join(FOTOS, `${n}-${ancho}-${tema}.png`) }); };
  await p.evaluate(t => document.documentElement.setAttribute('data-theme', t), tema);
  const clic = s => p.evaluate(s => { const b = document.querySelector(s); if (b) b.click(); return !!b; }, s);
  for (const b of SECCIONES) { await clic('#' + b); await foto(b); }
  await clic('#bBoard'); if (await clic('#full [data-v=lista]')) await foto('bBoard-lista');
  for (const [id, t] of Object.entries(o.col('tasks')).filter(([, t]) => !t.piece).filter(([, t], i, L) => L.findIndex(([, u]) => u.status === t.status && !!u.ext === !!t.ext && !!u.deliv === !!t.deliv) === i)) {
    await clic('#bBoard'); if (await clic(`#full [data-t="${id}"]`)) { await foto(`encargo-${t.status}${t.ext ? '-ext' : ''}${t.deliv ? '-archivo' : ''}`); await clic('#cx'); } }
  await clic('#bProj'); if (await clic('#full [data-pj]')) await foto('proyecto');
  for (const [i, m] of [['bNewP', 'nuevo-proyecto'], ['bMeet', 'reunion']]) if (await clic('#' + i)) await foto(m);
  await clic('#bEq'); await foto('agentes'); if (await clic('#full [data-a], #full [data-ag], #full .ag2 button, #full [data-ea]')) await foto('agente');
  if (o.errores.length) apunta(`${ancho} ${tema}`, 'errores: ' + [...new Set(o.errores)].join(' | '));
  await p.context().close(); console.log('visto', ancho, tema);
}
await cierra(); for (const [q, d] of avisos) console.log('-', q, '·', d.slice(0, 6).join(', ') + (d.length > 6 ? ` y ${d.length - 6} más` : ''));
process.exit(avisos.size ? 1 : 0);
