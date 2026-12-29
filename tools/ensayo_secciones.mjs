// Ensaya lo que ensayo_oficina.mjs no pulsa: proyectos y su plan, rutinas, agenda, decisiones, reglas, chat, memoria y
// documentos, con un Claude simulado (R6). Lo que se está escribiendo no se pierde y nadie te cambia de pantalla.
//   node tools/ensayo_secciones.mjs [texto del ensayo que se quiere pasar]
import { fileURLToPath } from 'url'; import { Oficina, INICIO, cierra, pausa } from './oficina_simulada.mjs';
const CEREBRO = process.env.CEREBRO || fileURLToPath(new URL('../oficina/brain.json', import.meta.url));
const SOLO = process.argv[2], pide = (ok, m) => { if (!ok) throw new Error(m); };
const PLAN = { resumen: 'Plan inventado', fases: [{ nombre: 'Uno', objetivo: 'a' }, { nombre: 'Dos', objetivo: 'b' }], preguntas: [], riesgos: [],
  encargos: [['Primero', 'pmo', 'Uno'], ['Segundo', 'bib', 'Uno'], ['Tercero', 'pmo', 'Dos']].map(([titulo, agente, fase]) => ({ titulo, encargo: `Haz el informe ${titulo} inventado`, agente, formato: 'docx', fase })) };
class Secciones extends Oficina {
  // `responde` contesta lo que el Claude simulado de siempre no conoce.
  async claude(p, quien) { const r = this.responde && await this.responde(p, quien); return r === undefined ? super.claude(p, quien) : { v: r }; }
}
const clic = (p, s) => p.evaluate(s => { const b = document.querySelector(s); if (!b) throw new Error('no hay ' + s); b.click(); }, s);
const pon = (p, s, v) => p.evaluate(([s, v]) => { const e = document.querySelector(s); if (!e) throw new Error('no hay ' + s); e.value = v; for (const t of ['input', 'change']) e.dispatchEvent(new Event(t, { bubbles: true })); }, [s, v]);
const vale = (p, s) => p.evaluate(s => { const e = document.querySelector(s); return e && (e.type === 'checkbox' ? e.checked : e.value); }, s);
const suelta = p => p.evaluate(() => document.activeElement && document.activeElement.blur()); // sin el cursor dentro, la página se repinta
const proyecto = async (p, plan) => { await clic(p, '#bNewP'); await pon(p, '#nN', 'Proyecto inventado'); await pon(p, '#nO', 'Conseguir algo inventado'); await clic(p, '#nOk'); await clic(p, plan ? '#nPlan' : '#nSave'); await pausa(300); };
const agente = async (p, id, tab) => { await clic(p, '#bEq'); await p.evaluate(id => { const b = document.querySelector(`#full [data-a="${id}"], #full [data-ag="${id}"], #full [data-ea="${id}"]`); if (!b) throw new Error('no está ' + id); b.click(); }, id); if (tab) await clic(p, `#drawer [data-tab="${tab}"]`); };
const propias = o => Object.values(o.col('routines')).filter(r => r.custom);

const ENSAYOS = {
  'el plan llega mientras estás en otra pantalla: ni te cambia ni borra lo escrito': async o => {
    let da; o.responde = q => /Diseña el plan de trabajo/.test(q) ? new Promise(s => { da = () => s(PLAN); }) : undefined;
    const p = await o.abre(); await proyecto(p, true); pide(await p.evaluate(() => document.getElementById('pjPlan').disabled), 'deja pedir otro plan mientras se hace uno');
    await clic(p, '#bDec'); await pon(p, '#dTxt', 'Lo que estoy escribiendo'); await suelta(p); da(); await pausa(400);
    pide(await vale(p, '#dTxt') === 'Lo que estoy escribiendo', 'te saca de Decisiones o borra el texto'); pide(Object.values(o.col('projects'))[0].plan.encargos.length === 3, 'sin plan');
    await clic(p, '#bProj'); await clic(p, '#full [data-pj]'); await clic(p, '#pjAuto'); await o.pasa(4); pide(o.tareas().length === 3 && o.tareas().every(t => t.status === 'hecha' && t.deliv), 'el plan no termina'); pide(/Plan terminado/.test(await p.innerText('#full')), 'no lo dice');
  },
  'el plan llega con el proyecto delante: se ve y conserva lo escrito': async o => {
    let da; o.responde = q => /Diseña el plan de trabajo/.test(q) ? new Promise(s => { da = () => s(PLAN); }) : undefined;
    const p = await o.abre(); await proyecto(p, true); await p.focus('#pjTxt'); await p.fill('#pjTxt', 'Medio encargo'); da(); await pausa(400);
    pide(/Plan inventado/.test(await p.innerText('#full')), 'no se ve'); pide(await vale(p, '#pjTxt') === 'Medio encargo', 'borra el texto');
  },
  'un plan vacío no se da por bueno': async o => { o.responde = q => /Diseña el plan de trabajo/.test(q) ? { resumen: 'x', encargos: [] } : undefined; const p = await o.abre(); await proyecto(p, true); pide(!Object.values(o.col('projects'))[0].plan, 'plan sin encargos'); pide(/no ha podido/.test(await p.innerText('#toast')), 'no se dice'); },
  'el caso Atalaya se hace entero solo': async o => {
    o.responde = q => /Recibes un encargo de un socio/.test(q) ? { titulo: 'Encargo inventado', agente: 'pmo', decision: 'CONTINUAR', riesgo: 'bajo', formato: 'docx' } : undefined;
    const p = await o.abre(); await clic(p, '#bProj'); await clic(p, '#pjCase'); await pausa(500); await clic(p, '#pjAuto'); await o.pasa(12);
    pide(o.tareas().length === 13 && o.tareas().every(t => t.status === 'hecha'), JSON.stringify(o.tareas().map(t => [t.agent, t.status]))); pide(Object.values(o.col('projects'))[0].plan.terminado, 'no se da por terminado'); pide(new Set(o.tareas().map(t => t.agent)).size > 8, 'no trabaja cada uno en lo suyo');
  },
  'rutina: no se pierde si se cierra antes de que conteste el CEO': async o => {
    o.responde = q => /Recibes un encargo de un socio/.test(q) ? new Promise(() => {}) : undefined; const p = await o.abre(); await o.encarga(p, 'cada martes a las 5 de la tarde, haz un informe inventado'); await o.cierra(p);
    const [r] = propias(o); pide(r && r.h === '17:00' && r.task === 'haz un informe inventado' && r.active, JSON.stringify(r)); o.responde = null; await o.abre(); await o.pasa(1); pide(!o.tareas().length, 'sale antes de hora');
  },
  'rutina: crear, sale a su hora, pausar, hacer ya y borrar': async o => {
    const p = await o.abre(); await o.encarga(p, 'cada martes a las 10:05, haz un informe inventado'); await o.pasa(8); pide(o.tareas().length === 1 && o.tareas()[0].status === 'hecha', 'no sale'); const id = propias(o)[0].id; pide(propias(o)[0].name === 'Informe inventado', 'no recoge el nombre del CEO');
    await clic(p, '#bCal'); await clic(p, `#full [data-rtog="${id}"]`); await pausa(80); pide(o.col('routines')[id].active === false, 'no se pausa'); await clic(p, `#full [data-run="${id}"]`); await o.pasa(1); pide(o.tareas().length === 2 && o.col('routines')[id].active === false, 'hacer ya');
    await clic(p, `#full [data-rdel="${id}"]`); await suelta(p); await o.reparte('tasks'); await pausa(80); await clic(p, `#full [data-rdel="${id}"]`); await pausa(80); pide(o.col('routines')[id].deleted, 'si la agenda se repinta, el segundo toque no borra');
  },
  'rutina sin hora: avisa de que se hace una sola vez': async o => { const p = await o.abre(); await pon(p, '#tTxt', 'cada lunes prepara un informe'); pide(/una sola vez/.test(await p.evaluate(() => document.getElementById('tHint').textContent)), 'no avisa'); },
  'rutinas por chat: «borra» con dos que se llaman parecido no borra ninguna': async o => {
    for (const i of [1, 2]) o.col('routines')['u' + i] = { id: 'u' + i, custom: true, name: 'Resumen inventado ' + i, ag: 'ceo', days: [1], h: '09:00', task: 'x', active: true, last: '', created: INICIO.toISOString() };
    const p = await o.abre(); await agente(p, 'ceo', 'chat'); for (const [t, q] of [['borra resumen', 0], ['borra resumen inventado 2', 1]]) { await pon(p, '#cin', t); await clic(p, '#csend'); await pausa(200); const b = propias(o).filter(r => r.deleted); pide(b.length === q && b.every(r => r.id === 'u2'), t + ': ' + JSON.stringify(b.map(r => r.name))); }
  },
  // R17: «borra resumen» no se podía cumplir si existía también «Resumen semanal»: no hay más palabras que decir.
  'rutinas por chat: el nombre exacto basta aunque otra empiece igual': async o => {
    for (const [i, name] of [[1, 'Resumen'], [2, 'Resumen semanal']]) o.col('routines')['u' + i] = { id: 'u' + i, custom: true, name, ag: 'ceo', days: [1], h: '09:00', task: 'x', active: true, last: '', created: INICIO.toISOString() };
    const p = await o.abre(); await agente(p, 'ceo', 'chat'); await pon(p, '#cin', 'borra resumen'); await clic(p, '#csend'); await pausa(200);
    pide(o.col('routines').u1.deleted && !o.col('routines').u2.deleted, 'no borra la que se ha dicho');
  },
  'sin el cerebro cargado no se inventa el número de una decisión': async o => {
    o.cerebro = ''; o.responde = q => /Redacta una entrada para DECISIONS/.test(q) ? { titulo: 'Algo', decision: 'd', motivo: 'm', impacto: 'i' } : undefined; const p = await o.abre(); await clic(p, '#bDec'); await pon(p, '#dTxt', 'Una'); await clic(p, '#dAdd'); await pausa(400);
    pide(!o.col('decisions')['D-001'], 'la llama D-001, que ya existe'); pide(o.col('decisions')['D-PEND-1'], 'no la guarda');
  },
  'desde un centro se abre la decisión elegida, y la lista no vuelve arriba': async o => {
    o.cerebro = CEREBRO; const p = await o.abre(); await pausa(500); await clic(p, '#bProj'); await clic(p, '#full [data-ce=ing]'); await clic(p, '#full [data-cs=decisiones]'); await clic(p, '#full [data-dd]');
    pide(await p.evaluate(() => !!document.querySelector('.decrow.on') && !!document.getElementById('full').querySelector('.decside h3')), 'no se abre ninguna');
    const [a, b] = await p.evaluate(() => { const y = () => document.querySelector('.declist').scrollTop, L = [...document.querySelectorAll('.decrow')]; L[L.length - 5].scrollIntoView(); const a = y(); L[L.length - 5].click(); return [a, y()]; }); pide(a > 200 && Math.abs(a - b) < 5, `salta de ${a} a ${b}`);
  },
  'mientras un agente trabaja, lo que se está leyendo no vuelve arriba': async o => {
    for (let i = 0; i < 40; i++) o.col('tasks')['t' + i] = { id: 't' + i, de: 'juan', agent: 'pmo', project: 'py', title: 'Encargo inventado ' + i, text: 'x', status: 'hecha', created: INICIO.toISOString(), done: INICIO.toISOString(), result: 'Hecho', log: [] };
    for (let i = 0; i < 30; i++) o.col('projects')['p' + i] = { id: 'p' + i, name: 'Proyecto ' + i, client: 'Cliente inventado ' + i, objective: 'x', status: 'abierto', risk: 'bajo', created: INICIO.toISOString() };
    o.col('projects').py = { id: 'py', name: 'Inventado', client: 'Nadie', objective: 'x', status: 'abierto', risk: 'bajo', created: INICIO.toISOString() };
    const p = await o.abre(), mira = async (n, s) => { await p.evaluate(s => { document.querySelector(s).scrollTop = 150; }, s); await o.reparte('tasks'); await pausa(60); const y = await p.evaluate(s => document.querySelector(s).scrollTop, s); pide(y === 150, n + ' salta a ' + y); };
    await clic(p, '#bCli'); await mira('Clientes', '#full .clg'); await clic(p, '#bProj'); await mira('Proyectos', '#full .db'); await clic(p, '#full [data-pj=py]'); await p.evaluate(() => [...document.querySelectorAll('#full button')].find(b => /^Encargos/.test(b.textContent)).click()); await mira('Un proyecto', '#full .db');
  },
  'agenda: la hora elegida no vuelve sola a las 9': async o => {
    const p = await o.abre(); await clic(p, '#bCal'); await clic(p, '[data-day="2027-01-13"]'); await pon(p, '#sT', 'Haz un informe inventado'); await pon(p, '#sH', '17:30'); await suelta(p); await o.reparte('tasks'); await pausa(100);
    pide(await vale(p, '#sH') === '17:30', 'vuelve a ' + await vale(p, '#sH')); await clic(p, '#sAdd'); await o.pasa(1); const [t] = o.tareas(); pide(t.status === 'prog' && t.when === '2027-01-13T16:30:00.000Z', t.when);
  },
  'decisiones: números sin repetir y sin perder lo escrito': async o => {
    o.responde = q => /Redacta una entrada para DECISIONS/.test(q) ? { titulo: 'Algo', decision: 'd', motivo: 'm', impacto: 'i' } : undefined; const p = await o.abre(); await clic(p, '#bDec');
    for (const t of ['Una', 'Dos']) { await pon(p, '#dTxt', t); await clic(p, '#dAdd'); } await pausa(400); const D = Object.keys(o.col('decisions')); pide(D.length === 2, 'una pisa a la otra: ' + D);
    await pon(p, '#dTxt', 'Tercera'); await suelta(p); await o.reparte('tasks'); await pausa(100); pide(await vale(p, '#dTxt') === 'Tercera', 'borra el texto'); await clic(p, '#dOk'); await pausa(100); pide(Object.values(o.col('decisions')).filter(d => d.estado === 'aceptada').length === 1, 'no se acepta');
  },
  'reglas y habilidades: añadir una no borra la otra a medio escribir, y llegan al agente': async o => {
    const p = await o.abre(); await agente(p, 'pmo', 'aprende'); await pon(p, '#kN', 'mi-habilidad'); await pon(p, '#kB', 'Paso inventado'); await pon(p, '#nRule', 'Todo cabe en una página'); await clic(p, '#aRule'); await pausa(150);
    pide(await vale(p, '#kB') === 'Paso inventado' && !await vale(p, '#nRule'), 'borra lo escrito'); await clic(p, '#kSave'); await pausa(150); pide(!await vale(p, '#kB'), 'no limpia'); await clic(p, '#cx'); await o.encarga(p, 'Haz un informe inventado'); await o.pasa(1);
    const q = o.llamadas.find(x => x.clase === 'trabajo').p; pide(/Todo cabe en una página/.test(q) && /Paso inventado/.test(q), 'no le llega');
  },
  'chat: la respuesta no borra lo que escribes ni te saca de otra pestaña': async o => {
    let da; o.responde = q => /object Object|Vas a conversar/.test(q) ? new Promise(s => { da = () => s('Respuesta inventada'); }) : undefined; const p = await o.abre(); await agente(p, 'pmo', 'chat');
    await pon(p, '#cin', 'Hola'); await clic(p, '#csend'); await pausa(150); await pon(p, '#cin', 'Y otra cosa'); da(); await pausa(200); pide(/Respuesta inventada/.test(await p.innerText('#drawer')) && await vale(p, '#cin') === 'Y otra cosa', 'borra lo escrito');
    await clic(p, '#csend'); await pausa(150); await clic(p, '#drawer [data-tab=ficha]'); await pon(p, '#fD', 'Lo que cambio'); da(); await pausa(200); pide(await vale(p, '#fD') === 'Lo que cambio', 'te saca de la ficha');
  },
  'versión nueva de un archivo: no te trae de vuelta': async o => {
    let da; const p = await o.abre(); await o.encarga(p, 'Haz un informe inventado'); await o.pasa(1); o.responde = q => /pide este cambio en un entregable/.test(q) ? new Promise(s => { da = () => s({ titulo: 'Con cambio', resumen: 'Más corto.', secciones: [{ titulo: 'Uno', bloques: [{ tipo: 'parrafo', texto: 'Texto inventado, completo y más corto.' }] }], fuentes: [] }); }) : undefined;
    const id = Object.keys(o.col('deliverables'))[0]; await clic(p, '#bBoard'); await clic(p, `#full [data-t="${o.tareas()[0].id}"]`); await clic(p, `#drawer [data-dv="${id}"]`); await pon(p, '#dvRev', 'Más corto'); await clic(p, '#dvGo'); await pausa(100); await clic(p, '#bDec'); da(); await pausa(300);
    pide(await p.evaluate(() => !!document.getElementById('dTxt')), 'cambia de pantalla'); pide(Object.values(o.col('deliverables')).some(d => d.version === 2), 'no la guarda');
  },
  'cambio en un archivo: si se cierra la página o falla, sale en Parados y se termina': async o => {
    let p = await o.abre(); await o.encarga(p, 'Haz un informe inventado'); await o.pasa(1); const id = Object.keys(o.col('deliverables'))[0]; let modo = 'cuelga';
    o.responde = q => !/pide este cambio en un entregable/.test(q) ? undefined : modo === 'cuelga' ? new Promise(() => {}) : modo === 'mal' ? 'esto no es un archivo' : { titulo: 'Con cambio', resumen: 'Más corto.', secciones: [{ titulo: 'Uno', bloques: [{ tipo: 'parrafo', texto: 'Texto inventado, completo y más corto.' }] }], fuentes: [] };
    const abre = async () => { await clic(p, '#bApr'); await clic(p, `#full [data-dv="${id}"]`); }, inicio = async () => { await clic(p, '#bApr'); return p.innerText('#full'); };
    await clic(p, '#bBoard'); await clic(p, `#full [data-t="${o.tareas()[0].id}"]`); await clic(p, `#drawer [data-dv="${id}"]`); await pon(p, '#dvRev', 'Más corto, por favor'); await clic(p, '#dvGo'); await pausa(150); pide(!/Más corto/.test(await inicio()), 'lo da por parado mientras se hace'); await o.cierra(p);
    p = await o.abre(); pide(/Más corto, por favor/.test(await inicio()) && /1 encargo parado/.test(await p.innerText('#full')), 'no sale en Parados'); await abre(); pide(await vale(p, '#dvRev') === 'Más corto, por favor', 'no conserva lo pedido'); modo = 'mal'; await clic(p, '#dvGo'); await pausa(200); pide(/Más corto/.test(await inicio()), 'si falla, se pierde');
    modo = 'bien'; await abre(); await clic(p, '#dvGo'); await pausa(300); pide(Object.values(o.col('deliverables')).filter(d => d.version === 2 && /Más corto/.test(d.change)).length === 1, 'no se hace'); pide(!/Parados/.test(await inicio()), 'sigue en Parados'); pide(!o.col('deliverables')[id].pide, 'queda apuntado');
  },
  'cambio en un archivo: se puede olvidar, y lo de otra persona espera': async o => {
    const p = await o.abre(); await o.encarga(p, 'Haz un informe inventado'); await o.pasa(1); const id = Object.keys(o.col('deliverables'))[0], ahora = await p.evaluate(() => new Date().toISOString()); Object.assign(o.col('deliverables')[id], { pide: 'Otra cosa', pideT: ahora, pideDe: 'alvaro' }); await o.reparte('deliverables'); await clic(p, '#bApr'); pide(!/Otra cosa/.test(await p.innerText('#full')), 'lo está haciendo otra persona'); await o.pasa(7); await clic(p, '#bApr'); pide(/Otra cosa/.test(await p.innerText('#full')), 'no sale nunca');
    await clic(p, `#full [data-dv="${id}"]`); await clic(p, '#dvNo'); await pausa(150); pide(!o.col('deliverables')[id].pide && !await vale(p, '#dvRev'), 'no se olvida');
  },
  'móvil: con la memoria abierta, «Nuevo encargo» sigue abriendo su hoja': async o => {
    const p = await o.abre('juan', { ancho: 390, alto: 844 }); await p.keyboard.press('m'); await pausa(100); pide(/Memoria de la oficina/.test(await p.innerText('#full')), 'no abre la memoria'); await clic(p, '#mtNew'); await pausa(100);
    pide(await p.evaluate(() => document.querySelector('.msheet#mNew').classList.contains('on')), 'el botón no hace nada');
  },
  'reunión: un acta con lo que dijo cada uno, aunque se corte': async o => {
    let n = 0; o.responde = q => /Estás en una reunión con/.test(q) ? (++n === 2 ? new Promise(() => {}) : 'Mi punto de vista') : /Redacta el acta/.test(q) ? 'Acta inventada.\n\nUsado del cerebro: nada\nNecesita aprobación: nada' : undefined;
    const p = await o.abre(); await clic(p, '#bMeet'); await pon(p, '#mT', 'Un tema inventado'); await clic(p, '#mGo'); await o.pasa(1); await o.cierra(p); await o.abre(); await o.pasa(5); const [t] = o.tareas(); pide(t.status === 'hecha' && /Acta inventada/.test(t.result) && /Lo que dijo cada uno/.test(t.result), t.status);
  },
  'cerebro: el ratón encima del mapa no borra la búsqueda y el clic abre el documento': async o => {
    o.cerebro = CEREBRO; const p = await o.abre(); await clic(p, '#bBrain'); await pausa(300); await p.evaluate(() => { window.VECES = 0; new MutationObserver(() => window.VECES++).observe(document.getElementById('full'), { childList: true }); }); await p.fill('#bq', 'registro');
    const [x, y] = await p.evaluate(() => { const r = document.querySelectorAll('#full [data-n]')[40].lastElementChild.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }); await p.mouse.move(x - 50, y - 50); await p.mouse.move(x, y); await pausa(500);
    pide(await p.evaluate(() => window.VECES) === 0 && await vale(p, '#bq') === 'registro', 'se repinta solo'); pide(await p.evaluate(() => document.querySelector('#full .cartel').childNodes.length > 0), 'no dice cuál es'); await p.mouse.down(); await pausa(60); await p.mouse.up(); await pausa(150); pide(await p.evaluate(() => !!document.getElementById('bBack')), 'el clic no abre');
  },
  'teclado: al cerrar una ficha se vuelve a donde se estaba': async o => { const p = await o.abre(); await clic(p, '#bEq'); await p.focus('#full [data-a="pmo"]'); await p.keyboard.press('Enter'); await pausa(100); pide(await p.evaluate(() => document.getElementById('drawer').classList.contains('on')), 'no abre'); await p.keyboard.press('Escape'); await pausa(100); pide(await p.evaluate(() => document.activeElement.dataset.a) === 'pmo', 'se pierde el sitio'); },
  'lo que leyó un encargo sigue siendo lo mismo con un cerebro nuevo': async o => {
    const { readFileSync, writeFileSync, mkdtempSync, rmSync } = await import('fs'), { tmpdir } = await import('os'), { join } = await import('path'), dir = mkdtempSync(join(tmpdir(), 'cerebro-'));
    try {
      o.cerebro = CEREBRO; const p = await o.abre(); await o.encarga(p, 'Haz un informe inventado sobre DORA'); await o.pasa(1); const [t] = o.tareas(); pide(t.status === 'hecha' && t.leido.length > 2 && / › /.test(t.leido[0]), 'no guarda los nombres'); await o.cierra(p);
      const b = JSON.parse(readFileSync(CEREBRO, 'utf8')); b.chunks.unshift({ d: b.docs[0].id, h: 'Sección nueva', t: 'Inventada' }); writeFileSync(join(dir, 'b.json'), JSON.stringify(b)); o.cerebro = join(dir, 'b.json');
      o.col('tasks').viejo = { ...t, id: 'viejo', leido: undefined }; const q = await o.abre(); await clic(q, '#bBoard'); await clic(q, `#full [data-t="${t.id}"]`); const T = await q.$$eval('#drawer [data-ref], #drawer span.tag', L => L.map(x => x.textContent)); pide(T.slice(0, t.leido.length).join() === t.leido.join(), 'cambian: ' + T.slice(0, 3));
      await clic(q, '#drawer [data-ref]'); await pausa(200); const abierta = await q.innerText('#full details[open] summary'); pide(t.leido.some(n => n.endsWith(abierta.trim())), 'abre otra: ' + abierta);
      await clic(q, '#bBoard'); await clic(q, '#full [data-t="viejo"]'); pide(/No se guardó cuáles eran/.test(await q.innerText('#drawer')), 'se inventa las de los antiguos');
    } finally { rmSync(dir, { recursive: true }); }
  },
};
let mal = 0;
for (const [n, f] of Object.entries(ENSAYOS)) {
  if (SOLO && !n.includes(SOLO)) continue;
  const o = new Secciones(); for (const r of ['r1', 'r2', 'r3', 'r4']) o.col('routines')[r] = { id: r, last: INICIO.toISOString() };
  try { await f(o); if (o.errores.length) throw new Error('errores en la página: ' + o.errores.slice(0, 3).join(' | ')); console.log('bien  ' + n); }
  catch (e) { mal++; console.log('MAL   ' + n + '\n      ' + String(e.message).slice(0, 700)); }
  for (const c of new Set(o.paginas.map(p => p.context()))) await c.close().catch(() => {});
}
await cierra(); console.log(mal ? mal + ' ensayos mal' : 'Todos bien'); process.exit(mal ? 1 : 0);
