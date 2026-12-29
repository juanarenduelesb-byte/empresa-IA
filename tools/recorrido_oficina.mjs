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
// Lo que no se lee (R12): contraste por debajo de 4,5 (3 si es grande; WCAG 2.1, 1.4.3) y casillas sin nombre para quien
// usa un lector de pantalla. No mira lo que va encima de una foto o de un degradado.
const lee = () => {
  for (const a of document.getAnimations()) try { a.finish(); } catch { /* las que no acaban */ }
  const o = new Map(), lienzo = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), W = innerWidth;
  const rgba = c => { lienzo.clearRect(0, 0, 1, 1); lienzo.fillStyle = c; lienzo.fillRect(0, 0, 1, 1); const d = lienzo.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const sobre = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1), luz = c => { const [r, g, b] = c.map(x => (x /= 255) <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
  const capas = ['#drawer.on', '#mNew.on', '#full.on'].map(s => document.querySelector(s)).filter(Boolean), raiz = capas.length ? [capas[0], document.querySelector('.top')] : [document.body];
  const nombre = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\s+/).join('.') : '');
  for (const r of raiz) if (r) for (const e of r.querySelectorAll('*')) {
    const b = e.getBoundingClientRect(); if (!b.width || !b.height || b.right < 0 || b.left > W || e.closest('svg,canvas,[aria-hidden=true]')) continue;
    const s = getComputedStyle(e); if (s.visibility === 'hidden') continue;
    if (/^(INPUT|SELECT|TEXTAREA)$/.test(e.tagName) && e.type !== 'hidden' && !(e.labels && e.labels.length) && !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby') && !e.title) o.set('casilla sin nombre: ' + nombre(e) + ' ' + (e.placeholder || '').slice(0, 40), 1);
    const caja = /^(INPUT|TEXTAREA)$/.test(e.tagName) && e.placeholder && !e.value, t = caja ? e.placeholder : [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.data).join('').trim(); if (!t || e.disabled) continue;
    let fondo = [], opaco = false, foto = false, ve = 1; for (let c = e; c; c = c.parentElement) { const v = getComputedStyle(c); ve *= +v.opacity; if (opaco) continue; if (v.backgroundImage !== 'none') { foto = true; break; } const k = rgba(v.backgroundColor); if (k[3]) fondo.push(k); if (k[3] === 1) opaco = true; }
    if (foto || ve < .05) continue;
    const bg = fondo.reverse().reduce((a, c) => sobre(c, a), [255, 255, 255, 1]), tinta = rgba(caja ? getComputedStyle(e, '::placeholder').color : s.color); tinta[3] *= ve;
    const x = luz(sobre(tinta, bg)), y = luz(bg), n = (Math.max(x, y) + .05) / (Math.min(x, y) + .05), px = parseFloat(s.fontSize), pide = px >= 24 || (px >= 18.66 && +s.fontWeight >= 700) ? 3 : 4.5;
    if (n < pide - .05) o.set('se lee mal (' + n.toFixed(1) + '): ' + nombre(e).slice(0, 70) + ' «' + t.slice(0, 24) + '»', 1);
  }
  return [...o.keys()].slice(0, 25);
};
for (const [ancho, alto] of [[1440, 900], [820, 1100], [390, 844]]) for (const tema of ['light', 'dark']) {
  if (SOLO && SOLO !== `${ancho}-${tema}`) continue;
  const o = new Oficina(); o.base = JSON.parse(JSON.stringify(datos)); o.cerebro = process.env.CEREBRO; o.ahora = process.env.AHORA && new Date(process.env.AHORA);
  const p = await o.abre('juan', { ancho, alto }), foto = async n => { await p.clock.runFor(700); await pausa(350); for (const x of [...await p.evaluate(mira), ...await p.evaluate(lee)]) apunta(`${n} ${ancho} ${tema}`, x); if (FOTOS) await p.screenshot({ path: path.join(FOTOS, `${n}-${ancho}-${tema}.png`) }); };
  await p.evaluate(t => document.documentElement.setAttribute('data-theme', t), tema);
  const clic = s => p.evaluate(s => { const b = document.querySelector(s); if (b) b.click(); return !!b; }, s);
  for (const b of SECCIONES) { await clic('#' + b); await foto(b); }
  await clic('#bBoard'); if (await clic('#full [data-v=lista]')) await foto('bBoard-lista');
  for (const [id, t] of Object.entries(o.col('tasks')).filter(([, t]) => !t.piece).filter(([, t], i, L) => L.findIndex(([, u]) => u.status === t.status && !!u.ext === !!t.ext && !!u.deliv === !!t.deliv) === i)) {
    await clic('#bBoard'); if (await clic(`#full [data-t="${id}"]`)) { await foto(`encargo-${t.status}${t.ext ? '-ext' : ''}${t.deliv ? '-archivo' : ''}`); await clic('#cx'); } }
  await clic('#bProj'); if (await clic('#full [data-pj]')) await foto('proyecto');
  for (const [i, m] of [['bNewP', 'nuevo-proyecto'], ['bMeet', 'reunion']]) if (await clic('#' + i)) await foto(m);
  await clic('#bEq'); await foto('agentes'); if (await clic('#full [data-a], #full [data-ag], #full .ag2 button, #full [data-ea]')) await foto('agente');
  await clic('#cx'); if (await clic('#bNuevo')) { await foto('nuevo-encargo'); await p.keyboard.press('Escape'); }
  for (const [d, L] of [['com', ['inicio', 'redes', 'youtube', 'estadisticas', 'trabajo', 'equipo', 'archivos', 'decisiones']], ['dir', ['inicio']]]) for (const v of L) { await clic('#bProj'); await clic(`#full [data-ce="${d}"]`); if (await clic(`#full [data-cs="${v}"]`)) await foto(`centro-${d}-${v}`); }
  await clic('#cx'); await clic('#bProj'); await clic('#full [data-ce="dir"]'); await clic('#full [data-cs="equipo"]');
  if (await clic('#full [data-ag="pmo"]')) for (const v of ['chat', 'ficha', 'aprende', 'encargos']) if (await clic(`#drawer [data-tab="${v}"]`)) await foto(`agente-${v}`);
  if (o.errores.length) apunta(`${ancho} ${tema}`, 'errores: ' + [...new Set(o.errores)].join(' | '));
  await p.context().close(); console.log('visto', ancho, tema);
}
await cierra(); for (const [q, d] of avisos) console.log('-', q, '·', d.slice(0, 6).join(', ') + (d.length > 6 ? ` y ${d.length - 6} más` : ''));
process.exit(avisos.size ? 1 : 0);
