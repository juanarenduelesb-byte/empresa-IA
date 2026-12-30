// La oficina servida por la API, con el motor que retoma encargos (R9). Lo lanza `python3 tools/ensayo_api.py`, que
// arranca PostgreSQL y la API. El navegador guarda en su almacén, como en http://localhost:8000/oficina/.
import { Oficina, nav, cierra, pausa } from './oficina_simulada.mjs';
const { url, pases } = JSON.parse(process.env.ENSAYO), SOLO = process.argv[2] && new RegExp(process.argv[2]);
const pide = (ok, m) => { if (!ok) throw new Error(m); };
const api = async (quien, ruta, cuerpo) => { const r = await fetch(url + ruta, { method: cuerpo ? 'POST' : 'GET', headers: { authorization: 'Bearer ' + pases[quien], 'content-type': 'application/json' }, body: cuerpo && JSON.stringify(cuerpo) }); if (!r.ok) throw new Error(ruta + ' ' + r.status + ' ' + await r.text()); return r.json(); };
const tareas = p => p.evaluate(() => Object.values(window.__ops.tareas()).filter(t => !t.piece));
const mia = async p => (await tareas(p)).find(t => !t.apiLectura);
const ficha = async (p, id) => { await p.evaluate(() => document.getElementById('bBoard').click()); await p.click(`#full [data-t="${id}"]`); };
// Una página de una persona, con su sesión puesta y las rutinas al día para que no salgan solas.
const abre = async (o, quien, contexto) => {
  o.url = `${url}/oficina/#token=${pases[quien]}`; o.ahora ||= new Date();
  if (!contexto) {
    contexto = await nav.newContext({ viewport: { width: 1440, height: 900 }, serviceWorkers: 'block' }); await contexto.clock.install({ time: o.ahora });
    await contexto.addInitScript(() => {
      if (!localStorage.getItem('varios-oficina-v1')) localStorage.setItem('varios-oficina-v1', JSON.stringify({ routines: Object.fromEntries(['r1', 'r2', 'r3', 'r4'].map(id => [id, { id, last: new Date().toISOString() }])) }));
      let v; Object.defineProperty(window, 'VariosAPI', { get: () => v, set: x => { const f = x.iniciar; x.iniciar = ops => { window.__ops = ops; return f(ops); }; v = x; } });
    });
  }
  const p = await o.abre(quien, { conBase: false, contexto }); await o.pasa(.2); return p;
};
const enApi = async p => { const t = await mia(p); return (await api('tramitadora', '/encargos')).find(e => t && t.api && e.id === t.api.id); };
const TXT = 'Haz un informe inventado de prueba';

const ENSAYOS = {
  'se entrega y en la API queda pendiente del OK de otra persona, que lo da': async o => {
    const p = await abre(o, 'tramitadora'); await o.encarga(p, TXT); await o.pasa(1); await pausa(500); const e = await enApi(p); pide((await mia(p)).status === 'hecha' && e.estado === 'PENDIENTE_APROBACION', e && e.estado);
    const g = await abre(o, 'gerente'), t = (await tareas(g)).find(t => t.api.id === e.id); pide(t && t.status === 'aprob', 'el gerente no lo ve'); await ficha(g, t.id); await g.click('#bOk'); await pausa(600); await o.pasa(2); pide((await enApi(p)).estado === 'ENTREGADO' && (await mia(p)).status === 'hecha', (await enApi(p)).estado);
  },
  'se cierra a mitad y sigue sin dar de alta otro': async o => {
    o.modo = c => c === 'trabajo' && o.cuenta('trabajo') === 1 ? 'cuelga' : null; const p = await abre(o, 'tramitadora'), n = (await api('tramitadora', '/encargos')).length; await o.encarga(p, TXT); await o.pasa(1); const c = p.context(); await o.cierra(p);
    const q = await abre(o, 'tramitadora', c); await o.pasa(4); await pausa(500); pide((await mia(q)).status === 'hecha', (await mia(q)).status); pide((await api('tramitadora', '/encargos')).length === n + 1, 'repetido');
  },
  'parar y borrar lo cancela y no vuelve': async o => {
    o.modo = c => c === 'trabajo' ? 'cuelga' : null; const p = await abre(o, 'tramitadora'); await o.encarga(p, TXT); await o.pasa(1); const e = await enApi(p); await ficha(p, (await mia(p)).id); await p.click('#bDel'); await p.click('#bDel'); await pausa(500); await o.pasa(2);
    pide((await api('tramitadora', '/encargos')).find(x => x.id === e.id).estado === 'CANCELADO', 'no se cancela'); pide(!(await tareas(p)).some(t => t.api && t.api.id === e.id), 'ha vuelto');
  },
  'la API se cae y al volver se guarda': async o => {
    const p = await abre(o, 'tramitadora'); let caida = true; await p.route(/\/(encargos|aprobaciones)/, r => caida ? r.abort() : r.continue()); await o.encarga(p, TXT); await o.pasa(1); pide(!(await mia(p)).api, 'se guardó'); caida = false; await o.pasa(2); await pausa(500); pide((await enApi(p))?.estado === 'PENDIENTE_APROBACION', 'no se guarda');
  },
  'contestar uno de fuera lo coge esta oficina': async o => {
    const e = await api('tramitadora', '/encargos', { titulo: 'Informe inventado de otra persona', riesgo: 'bajo' }), g = await abre(o, 'gerente'); await o.pasa(1); await ficha(g, 'api-' + e.id); await g.fill('#ans', 'Para el lunes'); await g.click('#bAns'); await o.pasa(3); await pausa(500);
    const t = (await tareas(g)).find(t => t.api && t.api.id === e.id); pide(t.status === 'hecha', t.status); pide((await api('gerente', '/encargos')).find(x => x.id === e.id).estado === 'PENDIENTE_APROBACION', 'no avanza en la API');
  },
  'un siniestro, solo en su bandeja: lo revisa una persona y lo aprueba otra': async o => {
    const ids = (await api('gerente', '/siniestros')).siniestros.map(s => s.id); pide(ids.length > 5, 'sin siniestros');
    for (const [quien, boton] of [['tramitadora', 'Aceptar los hechos'], ['gerente', 'Aprobar la apertura']]) {
      const p = await abre(o, quien); pide(!(await tareas(p)).some(t => t.api && ids.includes(t.api.id)), 'sale también como encargo'); await p.evaluate(() => document.getElementById('bApr').click()); pide(/siniestros esperan en su bandeja/.test(await p.innerText('#full')), 'Inicio no lo dice');
      await p.evaluate(() => document.getElementById('bSin').click()); await o.pasa(.1); await p.click('.sn-i'); await p.waitForSelector(`.sn-de .btn:has-text("${boton}")`); await p.locator('.sn-de textarea:visible').first().fill('Bien (ensayo)'); await p.click(`.sn-de .btn:has-text("${boton}")`); await pausa(1500);
    }
    pide((await api('gerente', '/siniestros')).siniestros.filter(s => !s.espera).length === 1, 'no termina');
  },
  'conocimiento: buscar con cita, abrir el original, añadir un documento y que otra persona lo acepte': async o => {
    for (const ancho of [1440, 820]) {
      const p = await abre(o, 'tramitadora'), foto = async n => process.env.FOTOS && p.screenshot({ path: `${process.env.FOTOS}/con-${ancho}-${n}.png` }); await p.setViewportSize({ width: ancho, height: 900 });
      await p.click('#bCon'); await p.waitForSelector('.cno-l .sn-i'); await foto(1); pide(!/Notas de dirección/.test(await p.innerText('.cno')), 've lo reservado');
      const busca = async (q, t) => { await q.fill('#knQ', t); await q.press('#knQ', 'Enter'); await q.waitForSelector(`.cno h3:has-text("«${t}»")`); return q.innerText('.cno section'); };
      let r = await busca(p, 'daños por agua'); await foto(2); pide(/Manual de apertura/.test(r) && /líneas \d+ a \d+/.test(r) && !/señuelo/i.test(r) && !/tres quejas/.test(r), r);
      await p.locator('.cno-r', { hasText: 'Manual de apertura' }).first().locator('button').click(); await p.waitForSelector('.cno-si'); await pausa(200); await foto(3); pide((await p.locator('.cno-v').boundingBox()).height < 60, 'la pantalla está descolocada'); pide(/agua/i.test(await p.innerText('.cno-si >> nth=0')), 'no señala el sitio');
      pide(!await p.locator('button:has-text("Retirarlo")').count(), 'quien tramita puede retirar'); await p.click('.cno-v'); pide(/Nada con/.test(await busca(p, 'zzzinventado')), 'no dice que no hay'); pide(/llevan alguna/.test(await busca(p, 'qué hago si se rompe el cristal')), 'con una frase no encuentra nada'); await foto(4);
      const marca = 'gotera' + ancho; await p.click('button:has-text("Añadir un documento")'); await p.click('button:has-text("Guardar")'); pide(/Falta el texto/.test(await p.innerText('.sn-top')), 'no avisa');
      await p.setInputFiles('#knA', { name: 'nota de peritos.txt', mimeType: 'text/plain', buffer: Buffer.from(`Peritos (inventado)\r\n\r\nLa ${marca} la mira el perito por la ma\xf1ana.`, 'latin1') }); await pausa(200); pide(/mañana/.test(await p.inputValue('#knT')), 'no lee un .txt de Windows'); await foto(5);
      await p.click('button:has-text("Guardar")'); await p.waitForSelector('.cno h2:has-text("Por revisar")'); await foto(6); await p.click('.cno-v'); pide(/Nada con/.test(await busca(p, marca)), 'se encuentra sin aceptar');
      const g = await abre(o, 'gerente'); await g.setViewportSize({ width: ancho, height: 900 }); await pausa(300); pide(+(await g.innerText('#nCon')) >= 2, 'no le avisa'); await g.click('#bCon'); await g.click('.sn-i:has-text("nota de peritos")'); await g.click('button:has-text("Aceptarlo")'); pide(/Escribe por qué/.test(await g.innerText('.sn-top')), 'acepta sin motivo');
      await g.fill('#knM', 'Leído (ensayo)'); if (process.env.FOTOS) await g.screenshot({ path: `${process.env.FOTOS}/con-${ancho}-7.png` }); await g.click('button:has-text("Aceptarlo")'); await g.waitForSelector('.cno h2:has-text("Se puede buscar")'); await g.click('.cno-v'); pide(/tres quejas/.test(await busca(g, 'quejas')), 'quien aprueba no ve lo reservado');
      if (process.env.FOTOS) { await g.click('.sn-i:has-text("Correo de un taller")'); await g.waitForSelector('.sn-err'); await g.screenshot({ path: `${process.env.FOTOS}/con-${ancho}-8.png` }); }
      pide(new RegExp(marca).test(await busca(p, marca)), 'aceptado, no se encuentra'); pide(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'se sale por los lados');
    }
  },
  'quien revisó no lo tiene como pendiente, y a quien aprueba se le avisa antes de revisar': async o => {
    const p = await abre(o, 'tramitadora'); await p.evaluate(() => document.getElementById('bSin').click()); await o.pasa(.1);
    const cuenta = async q => +(await q.innerText('.sn-f .chip')).match(/\d+/)[0], n = await cuenta(p);
    await p.locator('.sn-i', { hasText: 'Abrir el parte' }).first().click(); await p.waitForSelector('.sn-de .btn:has-text("Aceptar los hechos")'); await p.fill('#sn-m-rev', 'Bien (ensayo)'); await p.click('.sn-de .btn:has-text("Aceptar los hechos")'); await pausa(1500);
    pide(/Ahora lo aprueba otra persona/.test(await p.innerText('body')), 'no dice quién sigue');
    pide(await cuenta(p) === n - 1, 'le sigue esperando lo que aprueba otra persona'); await p.locator('.sn-f .chip').nth(1).click(); pide(/Lo aprueba otra persona/.test(await p.innerText('.sn-l')), 'no dice quién lo tiene');
    const g = await abre(o, 'gerente'); await g.evaluate(() => document.getElementById('bApr').click()); await g.click('[data-sin]'); await o.pasa(.1);
    pide(/Aprobar la apertura/.test(await g.locator('.sn-i').first().innerText()), 'lo que solo falta aprobar no va primero');
    await g.locator('.sn-i', { hasText: 'Revisar' }).filter({ hasText: 'Abrir el parte' }).first().click(); await g.waitForSelector('.sn-de .btn:has-text("Revisarlo yo")'); pide(!await g.locator('.sn-de .btn:has-text("Aceptar los hechos")').count(), 'deja revisar sin avisar');
    await g.click('.sn-de .btn:has-text("Revisarlo yo")'); await g.waitForSelector('.sn-de .btn:has-text("Aceptar los hechos")');
  },
};
let mal = 0;
for (const [n, f] of Object.entries(ENSAYOS)) {
  if (SOLO && !SOLO.test(n)) continue;
  const o = new Oficina();
  try { await f(o); if (o.errores.length) throw new Error('errores en la página: ' + o.errores.slice(0, 3).join(' | ')); console.log('bien  ' + n); }
  catch (e) { mal++; console.log('MAL   ' + n + '\n      ' + String(e.message).slice(0, 700)); }
  for (const c of new Set(o.paginas.map(p => p.context()))) await c.close().catch(() => {});
}
await cierra(); console.log(mal ? mal + ' ensayos mal' : 'Todos bien'); process.exit(mal ? 1 : 0);
