// Pulsa cada botón de cada pantalla de la oficina y avisa de los que no hacen nada o rompen algo (repaso R5).
//   node tools/botones_oficina.mjs [ancho]     DATOS y CEREBRO, como en recorrido_oficina.mjs
// «Nada» es que, al pulsar, no cambia lo que se ve, ni sale un aviso, ni se guarda, se descarga o se copia algo.
import fs from 'fs';
import { Oficina, cierra, pausa } from './oficina_simulada.mjs';
const ancho = +(process.argv[2] || 1440), alto = ancho < 700 ? 844 : 900, datos = process.env.DATOS ? JSON.parse(fs.readFileSync(process.env.DATOS, 'utf8')) : {};
const o = new Oficina(); o.base = JSON.parse(JSON.stringify(datos)); o.cerebro = process.env.CEREBRO; o.ahora = process.env.AHORA && new Date(process.env.AHORA);
for (const r of ['r1', 'r2', 'r3', 'r4']) o.col('routines')[r] = { id: r, last: '2027-01-12T09:00:00Z' };
o.col('projects').py ||= { id: 'py', name: 'Proyecto inventado', objective: 'Probar', status: 'abierto', risk: 'bajo', created: '2027-01-11T08:00:00Z', plan: { created: '2027-01-11T08:00:00Z', resumen: 'Un plan', fases: [{ nombre: 'Uno', objetivo: 'Ver' }], preguntas: ['¿Para quién?'], riesgos: [], encargos: [{ titulo: 'Uno', encargo: 'Haz un informe', agente: 'pmo', formato: 'docx', fase: 'Uno' }] } };
o.col('piezas').pz ||= { id: 'pz', titulo: 'Pieza inventada', estado: 'lista', fecha: '2027-01-13', hora: '10:00', formato: 'Reel', texto: 'Texto inventado', hashtags: '#prueba' };
const p = await o.abre('juan', { ancho, alto }); await o.encarga(p, 'Haz un informe inventado de prueba'); await o.pasa(1);
const t = o.tareas().find(x => x.deliv && !x.ext), limpia = JSON.parse(JSON.stringify(o.base));
const abre = { inicio: '#bApr', edificio: '#bAg', encargos: '#bBoard', agenda: '#bCal', proyectos: '#bProj', clientes: '#bCli', agentes: '#bEq', organigrama: '#bOrg', cerebro: '#bBrain', decisiones: '#bDec', nuevoProyecto: '#bNewP', reunion: '#bMeet' };
const clic = s => p.evaluate(s => { const b = document.querySelector(s); if (b) b.click(); return !!b; }, s);
const PANTALLAS = { ...Object.fromEntries(Object.entries(abre).map(([k, s]) => [k, () => clic(s)])),
  encargo: async () => { await clic('#bBoard'); await clic(`#full [data-t="${t.id}"]`); },
  archivo: async () => { await clic('#bBoard'); await clic(`#full [data-t="${t.id}"]`); await clic('#drawer [data-dv]'); },
  agente: async () => { await clic('#bEq'); await p.evaluate(() => { const b = document.querySelector('#full [data-a]'); if (b) b.click(); }); },
  memoria: async () => { await p.evaluate(() => document.activeElement.blur()); await p.keyboard.press('m'); },
  proyecto: async () => { await clic('#bProj'); await clic('#full [data-pj]'); } };
const centro = (d, s) => async () => { await clic('#bProj'); await clic(`#full [data-ce="${d}"]`); await clic(`#full [data-cs="${s}"]`); };
for (const s of ['inicio', 'redes', 'youtube', 'estadisticas', 'trabajo', 'equipo', 'archivos', 'decisiones']) PANTALLAS['centro-com-' + s] = centro('com', s);
for (const s of ['inicio', 'trabajo', 'equipo', 'archivos', 'decisiones']) PANTALLAS['centro-dir-' + s] = centro('dir', s);
for (const s of ['chat', 'ficha', 'aprende', 'encargos']) PANTALLAS['agente-' + s] = async () => { await centro('dir', 'equipo')(); await clic('#full [data-ag="pmo"]'); await clic(`#drawer [data-tab="${s}"]`); };
PANTALLAS.pieza = async () => { await centro('com', 'redes')(); await clic('#full [data-pz]'); };
if (process.env.SOLO) for (const k of Object.keys(PANTALLAS)) if (!k.includes(process.env.SOLO)) delete PANTALLAS[k];
const capa = () => document.querySelector('dialog[open]') || document.querySelector('#drawer.on') || document.querySelector('#full.on') || document.body;
const foto = () => p.evaluate(`(${capa})().innerHTML.length + '|' + document.body.className + '|' + document.activeElement.outerHTML.slice(0, 200) + '|' + document.documentElement.outerHTML.replace(/<time[^]*?<\\/time>/g, '')`);
const YA = /^Centrar$/; // recién abierto, el edificio ya está centrado
let pulsados = 0; const mudos = [];
for (const [n, f] of Object.entries(PANTALLAS)) {
  const deja = async () => { o.base = JSON.parse(JSON.stringify(limpia)); for (const c of new Set([...Object.keys(limpia), 'decisions', 'projects', 'memory'])) await o.reparte(c); await clic('dialog[open] #pzX'); await clic('.msheet.on .mclose'); await clic('#cx'); await clic('#cx'); await f(); await p.clock.runFor(6000); await o.calma(); };
  await deja();
  const lista = await p.evaluate(`[...(${capa})().querySelectorAll('button,[role=button],summary,a[href="#"]')].map((b, i) => ({ i, t: (b.innerText || b.getAttribute('aria-label') || b.title || b.outerHTML.slice(0, 80)).trim().replace(/\\s+/g, ' ').slice(0, 60), ve: !!b.getClientRects().length && !b.disabled })).filter(b => b.ve)`);
  const vistos = new Set();
  for (const b of lista) {
    const clave = b.t.replace(/\d+/g, '#'); if (vistos.has(clave)) continue; vistos.add(clave); await deja();
    const antes = await foto(), nll = o.llamadas.length, base = JSON.stringify(o.base); let extra = false; const oye = () => { extra = true; }; p.once('filechooser', oye); p.once('download', oye);
    const hay = await p.evaluate(`(() => { const b = [...(${capa})().querySelectorAll('button,[role=button],summary,a[href="#"]')][${b.i}]; if (!b) return false; b.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); return true; })()`);
    await pausa(30); const algo = (await foto()) !== antes; await p.clock.runFor(300); await o.calma(); p.off('filechooser', oye); p.off('download', oye); pulsados++;
    const activo = hay && !algo && await p.evaluate(`[...(${capa})().querySelectorAll('button,[role=button],summary,a[href="#"]')][${b.i}]?.matches('[aria-pressed=true],[aria-current=page],[aria-selected=true]')`);
    if (hay && !YA.test(b.t) && !algo && !extra && !activo && o.llamadas.length === nll && JSON.stringify(o.base) === base && (await foto()) === antes) mudos.push(`${n}: «${b.t}»`);
    if (o.errores.length) { mudos.push(`${n}: «${b.t}» da error: ${o.errores.join(' | ')}`); o.errores.length = 0; }
  }
}
await cierra(); console.log(`${pulsados} botones pulsados a ${ancho}`); for (const m of mudos) console.log('- ' + m); process.exit(mudos.length ? 1 : 0);
