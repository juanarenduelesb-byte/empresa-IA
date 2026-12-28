// Ensaya la oficina con un Claude simulado que se corta, falla y llega al límite, y una base compartida entre páginas.
// Comprueba que ningún encargo se queda colgado (OF1). Todo inventado; no llama a nadie.
//   node tools/ensayo_oficina.mjs [texto del ensayo que se quiere pasar]
//   FOTOS=<carpeta> guarda además lo que se ve en 1440, 820 y 390, en claro y en oscuro.
import { Oficina, INICIO, cierra } from './oficina_simulada.mjs';
const SOLO = process.argv[2];
const pide = (ok, m) => { if (!ok) throw new Error(m); };
const TXT = 'Haz un informe inventado de prueba';
const rutinasHechas = o => { for (const r of ['r1', 'r2', 'r3', 'r4']) o.col('routines')[r] = { id: r, last: INICIO.toISOString() }; };

const ENSAYOS = {
  'lo normal: se entrega con su archivo a la primera': async o => {
    const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); const [t] = o.tareas();
    pide(t.status === 'hecha' && t.deliv && !t.avance && !t.extra && t.intentos === 0, JSON.stringify(t)); pide(o.cuenta('trabajo') === 1, 'más de una llamada');
  },
  'se cierra a mitad y sigue al volver a abrir': async o => {
    o.modo = c => c === 'trabajo' && o.cuenta('trabajo') === 1 ? 'cuelga' : null;
    const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); pide(o.tareas()[0].status === 'marcha', 'no llegó a empezar'); await o.cierra(p);
    await o.abre(); await o.pasa(5); const [t] = o.tareas(); pide(t.status === 'hecha' && t.deliv, t.status); pide(o.tareas().length === 1 && o.cuenta('ceo') === 1, 'repite de más');
    pide(t.log.some(l => /Se retoma solo/.test(l.m)), 'no lo cuenta');
  },
  'se cierra mientras el CEO elige y no se pierde': async o => {
    o.modo = c => c === 'ceo' && o.cuenta('ceo') === 1 ? 'cuelga' : null;
    const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); await o.cierra(p); await o.abre(); await o.pasa(5); pide(o.tareas()[0].status === 'hecha', o.tareas()[0].status);
  },
  'cerrada en Calidad, no vuelve a escribir lo escrito': async o => {
    o.modo = c => c === 'calidad' && o.cuenta('calidad') === 1 ? 'cuelga' : null;
    const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); await o.cierra(p); await o.abre(); await o.pasa(5); pide(o.tareas()[0].status === 'hecha' && o.cuenta('trabajo') === 1, 'trabajo: ' + o.cuenta('trabajo'));
  },
  'dos páginas abiertas: lo hace una sola': async o => {
    o.modo = c => c === 'trabajo' && o.cuenta('trabajo') === 1 ? 'cuelga' : null;
    const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); await o.cierra(p);
    const a = await o.abre(); await o.abre('juan', { contexto: a.context() }); await o.abre(); await o.pasa(6);
    pide(o.tareas()[0].status === 'hecha' && o.cuenta('trabajo') === 2, 'veces: ' + o.cuenta('trabajo')); pide(Object.keys(o.col('deliverables')).length === 1, 'archivos repetidos: ' + JSON.stringify([Object.values(o.col('deliverables')).map(d => d.created), o.tareas()[0].log, o.llamadas.map(x => x.clase)]));
  },
  'un trabajo largo no se lo quita otra página': async o => {
    let suelta; o.modo = c => c === 'trabajo' && o.cuenta('trabajo') === 1 ? new Promise(s => { suelta = () => s(null); }) : null;
    const p = await o.abre(); await o.encarga(p, TXT); await o.abre(); await o.pasa(12); pide(o.cuenta('trabajo') === 1, 'lo empezó otra'); suelta(); await o.pasa(1); pide(o.tareas()[0].status === 'hecha', o.tareas()[0].status);
  },
  'falla siempre: tres intentos, cada vez más tarde, y se para con el motivo': async o => {
    o.modo = c => c === 'trabajo' ? 'unavailable' : null; const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); let [t] = o.tareas();
    pide(t.status === 'cola' && t.intentos === 1 && t.reintento, JSON.stringify(t)); await o.pasa(3); pide(o.cuenta('trabajo') === 2, 'segundo: ' + o.cuenta('trabajo')); await o.pasa(5); pide(o.cuenta('trabajo') === 2, 'se adelantó'); await o.pasa(7); [t] = o.tareas();
    pide(t.status === 'preg' && /no ha contestado/.test(t.parado) && o.cuenta('trabajo') === 3, JSON.stringify(t)); await o.pasa(30); pide(o.cuenta('trabajo') === 3, 'no para');
    await p.evaluate(() => document.getElementById('bApr').click()); pide(/No se ha podido terminar después de 3 intentos/.test(await p.innerText('#full')), 'Inicio no lo dice'); await o.foto(p, 'inicio-parado');
    o.modo = () => null; await p.click('#full [data-ht]'); await o.foto(p, 'encargo-parado'); await p.click('#bRetoma'); await o.pasa(1); pide(o.tareas()[0].status === 'hecha' && !o.tareas()[0].parado, 'el botón no lo retoma');
  },
  'límite de uso: espera media hora y termina': async o => {
    o.modo = c => c === 'trabajo' && o.cuenta('trabajo') === 1 ? 'rate_limited' : null; const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(20); pide(o.cuenta('trabajo') === 1, 'insiste antes de tiempo');
    pide(/límite de uso/.test(o.tareas()[0].fallo), 'sin motivo'); await o.pasa(12); pide(o.tareas()[0].status === 'hecha', o.tareas()[0].status);
  },
  'límite al hacer el archivo: no se entrega a medias': async o => {
    o.modo = c => c === 'archivo' && o.cuenta('archivo') === 1 ? 'rate_limited' : null; const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); pide(o.tareas()[0].status === 'cola', o.tareas()[0].status);
    await o.pasa(32); const [t] = o.tareas(); pide(t.status === 'hecha' && t.deliv && o.cuenta('trabajo') === 1 && o.cuenta('calidad') === 1, JSON.stringify([t.status, t.deliv, o.cuenta('trabajo')]));
  },
  'sin permiso para Claude: queda guardado, no se da por hecho': async o => {
    o.modo = c => 'not_granted'; const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(2); let [t] = o.tareas(); pide(t.status === 'cola' && /permiso/.test(t.fallo), JSON.stringify(t));
    await o.cierra(p); o.modo = () => null; const v = await o.abre('juan', { claude: false }); await o.pasa(3); pide(o.tareas()[0].status === 'cola', 'sin Claude lo da por hecho'); await o.cierra(v); await o.abre(); await o.pasa(3); pide(o.tareas()[0].status === 'hecha', o.tareas()[0].status);
  },
  'lo de otra persona no se retoma solo, pero se puede': async o => {
    o.modo = c => c === 'trabajo' && o.cuenta('trabajo') === 1 ? 'cuelga' : null; const p = await o.abre('invitada'); await o.encarga(p, TXT); await o.pasa(1); await o.cierra(p);
    const j = await o.abre('juan'); await o.pasa(6); pide(o.cuenta('trabajo') === 1, 'gastó el Claude de otro'); await j.evaluate(() => document.getElementById('bApr').click()); pide(/Parados/.test(await j.innerText('#full')), 'Inicio no lo enseña'); await o.foto(j, 'inicio-otra-persona');
    await j.click('#full .fil [data-ht]'); await o.foto(j, 'encargo-a-medias'); await j.click('#bRetoma'); await o.pasa(1); pide(o.tareas()[0].status === 'hecha', o.tareas()[0].status);
  },
  'lo que está haciendo otra persona no sale parado': async o => {
    let suelta; o.modo = c => c === 'trabajo' ? new Promise(s => { suelta = () => s(null); }) : null; const p = await o.abre('invitada'), j = await o.abre('juan'); await o.encarga(p, TXT); await o.pasa(3);
    await j.evaluate(() => document.getElementById('bApr').click()); const v = await j.innerText('#full'); pide(/1 en marcha/.test(v) && !/Parados|parado/.test(v), v.slice(0, 200)); suelta(); await o.pasa(1); pide(o.tareas()[0].status === 'hecha', o.tareas()[0].status);
  },
  'si la base falla una vez al guardar lo terminado, no se pierde': async o => {
    let n = 0; const p = await o.abre(); o.fallaGuardar = (c, id) => c === 'tasks' && !o.col('tasks')[id]?.parent && o.col('tasks')[id]?.deliv === undefined && Object.keys(o.col('deliverables')).length === 1 && ++n === 1 && !!o.reparte('tasks'); // y justo entonces llega un aviso de otra página
    await o.encarga(p, TXT); await o.pasa(1); const [t] = o.tareas(); pide(n > 0, 'no ha fallado'); pide(t.status === 'hecha' && t.deliv, t.status); pide(o.cuenta('trabajo') === 1 && o.cuenta('archivo') === 1, 'se repite');
  },
  'los de fuera (ext) no se tocan': async o => {
    const v = { id: 'ext-1', ext: 'programada', status: 'marcha', title: 'De fuera', text: 'x', agent: 'calj', de: 'juan', created: '2027-01-12T06:00:00Z', lat: '2027-01-12T06:00:00Z', log: [] }; o.col('tasks')['ext-1'] = { ...v };
    await o.abre(); await o.pasa(5); pide(JSON.stringify(o.col('tasks')['ext-1']) === JSON.stringify(v), 'cambiado'); pide(!o.cuenta('trabajo'), 'ejecutado');
  },
  'los antiguos no arrancan solos': async o => {
    o.col('tasks').viejo = { id: 'viejo', status: 'marcha', title: 'De noviembre', text: 'x', agent: 'pmo', created: '2026-11-23T08:00:00Z', log: [] }; const p = await o.abre(); await o.pasa(4); pide(!o.cuenta('trabajo'), 'arrancó'); await p.evaluate(() => document.getElementById('bApr').click()); pide(/Parado desde/.test(await p.innerText('#full')), 'no se enseña');
  },
  'rutina: con dos páginas sale una vez, y si no se guarda no se da por hecha': async o => {
    rutinasHechas(o); o.col('routines').r2.last = '2027-01-05T10:00:00Z'; let malo = true; o.fallaGuardar = c => c === 'tasks' && malo;
    const a = await o.abre(); await o.pasa(1); pide(o.col('routines').r2.last === '2027-01-05T10:00:00Z', 'la da por hecha'); malo = false; await o.abre(); await o.pasa(8);
    const R = o.tareas().filter(t => t.rutina === 'r2'); pide(R.length === 1 && R[0].status === 'hecha', JSON.stringify(R.map(t => t.status))); pide(o.col('routines').r2.last > '2027-01-12', 'no queda apuntada'); pide(!a.isClosed(), '');
  },
  'rutina que se pasó: se dice y no sale sola': async o => {
    rutinasHechas(o); o.col('routines').r3.last = '2027-01-01T16:00:00Z'; const p = await o.abre(); await o.pasa(2); pide(!o.tareas().length, 'salió'); await p.evaluate(() => document.getElementById('bApr').click()); pide(/nadie tenía la oficina abierta/.test(await p.innerText('#full')), 'no se dice'); await o.foto(p, 'rutina-pasada');
    await p.click('#full [data-run=r3]'); await o.pasa(1); pide(o.tareas()[0].status === 'hecha', 'el botón no la hace');
  },
  'programado para hoy: sale una vez aunque haya dos páginas': async o => {
    rutinasHechas(o); o.col('tasks').prog = { id: 'prog', de: 'juan', status: 'prog', when: '2027-01-12T09:10:00Z', title: 'Luego', text: TXT, agent: 'pmo', format: 'docx', created: '2027-01-12T08:00:00Z', log: [] }; await o.abre(); await o.abre(); await o.pasa(5); pide(!o.cuenta('trabajo'), 'antes de hora'); await o.pasa(8); pide(o.col('tasks').prog.status === 'hecha' && o.cuenta('trabajo') === 1, o.col('tasks').prog.status + o.cuenta('trabajo'));
  },
  'en equipo: al retomarlo solo se hace la pieza que falta': async o => {
    let v = 0; o.modo = (c, n, p) => c === 'trabajo' && /Pieza dos/.test(p) && ++v === 1 ? 'cuelga' : null; const p = await o.abre(); await o.encarga(p, TXT, true); await o.pasa(1); await o.cierra(p); await o.abre(); await o.pasa(5);
    pide(o.tareas()[0].status === 'hecha', o.tareas()[0].status); pide(o.cuenta('trabajo') === 3 && o.cuenta('reparto') === 1, 'piezas: ' + o.cuenta('trabajo')); pide(Object.values(o.col('tasks')).every(t => t.status === 'hecha'), 'pieza colgada');
  },
  'una corrección cortada conserva lo que se pidió': async o => {
    const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); o.modo = c => c === 'trabajo' && o.cuenta('trabajo') === 2 ? 'cuelga' : null; const id = o.tareas()[0].id;
    await p.evaluate(() => document.getElementById('bBoard').click()); await p.click(`#full [data-t="${id}"]`); await p.fill('#rev', 'Ponlo más corto, por favor'); await p.click('#bRev'); await o.pasa(1); await o.cierra(p); await o.abre(); await o.pasa(5);
    pide(o.tareas()[0].status === 'hecha' && o.tareas()[0].version === 2, 'versión ' + o.tareas()[0].version); pide(/más corto/.test(o.llamadas.filter(x => x.clase === 'trabajo').at(-1).p), 'perdió la corrección');
  },
  'borrar uno a medias no lo resucita': async o => {
    let suelta; o.modo = c => c === 'trabajo' ? new Promise(s => { suelta = () => s(null); }) : null; const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); delete o.col('tasks')[o.tareas()[0].id]; await o.reparte('tasks'); suelta(); await o.pasa(2); pide(!o.tareas().length, 'ha vuelto');
  },
};
let mal = 0;
for (const [n, f] of Object.entries(ENSAYOS)) {
  if (SOLO && !n.includes(SOLO)) continue;
  const o = new Oficina(); if (!/rutina|programado/.test(n)) rutinasHechas(o);
  try { await f(o); if (o.errores.length) throw new Error('errores en la página: ' + o.errores.slice(0, 3).join(' | ')); console.log('bien  ' + n); }
  catch (e) { mal++; console.log('MAL   ' + n + '\n      ' + String(e.message).slice(0, 900)); }
  for (const c of new Set(o.paginas.map(p => p.context()))) await c.close().catch(() => {});
}
await cierra(); console.log(mal ? mal + ' ensayos mal' : 'Todos bien'); process.exit(mal ? 1 : 0);
