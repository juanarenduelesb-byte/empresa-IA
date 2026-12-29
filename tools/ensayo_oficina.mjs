// Ensaya la oficina con un Claude simulado que se corta, falla y llega al límite, y una base compartida entre páginas.
// Comprueba que ningún encargo se queda colgado (OF1). Todo inventado; no llama a nadie.
//   node tools/ensayo_oficina.mjs [texto del ensayo que se quiere pasar]
//   FOTOS=<carpeta> guarda además lo que se ve en 1440, 820 y 390, en claro y en oscuro.
import { Oficina, INICIO, cierra, pausa } from './oficina_simulada.mjs';
const SOLO = process.argv[2] && new RegExp(process.argv[2]);
const pide = (ok, m) => { if (!ok) throw new Error(m); };
const TXT = 'Haz un informe inventado de prueba';
const PREGUNTA = { titulo: 'Con pregunta', objetivo: '', confirmado: [], inferido: [], desconocido: [], proceso: '', riesgo: 'bajo', decision: 'PREGUNTAR', motivo: 'Falta un dato', pregunta: '¿Para quién es?', agente: 'pmo', criterio: '', formato: 'docx', sector: '', reutiliza: '' };
const abreFicha = async (p, id) => { await p.evaluate(() => document.getElementById('bBoard').click()); await p.click(`#full [data-t="${id}"]`); };
const plan = () => ({ id: 'py', name: 'Proyecto inventado', objective: 'Probar', status: 'abierto', risk: 'bajo', created: '2027-01-12T08:00:00Z', plan: { auto: true, created: '2027-01-12T08:00:00Z', resumen: '', fases: [], preguntas: [], riesgos: [], encargos: [{ titulo: 'Uno', encargo: 'Haz un informe primero', agente: 'pmo', formato: 'docx', depende: [], prioridad: 1 }, { titulo: 'Dos', encargo: 'Haz un informe después', agente: 'bib', formato: 'docx', depende: [0], prioridad: 2 }] } });
const abreAgente = async (p, id) => { await p.evaluate(() => { document.getElementById('bProj').click(); }); await p.click('#full [data-ce=dir]'); await p.click('#full [data-cs=equipo]'); await p.click(`#full [data-ag="${id}"]`); };
const rutinasHechas = o => { for (const r of ['r1', 'r2', 'r3', 'r4']) o.col('routines')[r] = { id: r, last: INICIO.toISOString() }; };

const ENSAYOS = {
  'la pregunta de una tarea de fuera no se contesta aquí: ni se pierde ni se queda colgada': async o => {
    const p = await o.abre(), q = (id, ext) => ({ id, ext, status: 'preg', question: '¿Se puede?', title: 'De fuera', text: TXT, agent: 'pmo', dep: 'dir', created: '2027-01-12T08:00:00Z', lat: '2027-01-12T08:00:00Z', log: [], hist: [] });
    o.col('tasks').fuera = q('fuera', 'programada'); o.col('tasks').taller = q('taller', 'produccion'); await o.reparte('tasks');
    await p.evaluate(() => document.getElementById('bApr').click()); pide(await p.evaluate(() => document.querySelector('[data-ht=fuera]').textContent) === 'Ver', 'Inicio ofrece responder');
    await abreFicha(p, 'fuera'); pide(!await p.$('#ans') && /pídelo en el chat/.test(await p.innerText('#drawer')), 'deja contestar aquí, y nadie lo leería');
    pide(o.col('tasks').fuera.question, 'pierde la pregunta');
    await p.evaluate(() => document.getElementById('cx') && document.getElementById('cx').click()); await abreFicha(p, 'taller'); await p.fill('#ans', 'Para el gestor'); await p.click('#bAns'); await o.pasa(1); const t = o.col('tasks').taller;
    pide(t.status === 'cola' && /Para el gestor/.test(t.text) && !o.llamadas.length, 'no vuelve a la cola del taller: ' + t.status);
  },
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
  // Repaso R5 (29/12): lo que se cruza entre pedir, preguntar, corregir y borrar.
  'corregir y cerrar enseguida no pierde la corrección': async o => {
    const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); o.modo = c => c === 'tipo' && o.cuenta('tipo') === 1 ? 'cuelga' : null; await abreFicha(p, o.tareas()[0].id); await p.fill('#rev', 'Ponlo más corto, por favor'); await p.click('#bRev'); await pausa(300); await o.cierra(p);
    await o.abre(); await o.pasa(5); const [t] = o.tareas(); pide(t.status === 'hecha' && t.version === 2, 'versión ' + t.version); pide(/más corto/.test(o.llamadas.filter(x => x.clase === 'trabajo').at(-1).p), 'perdió la corrección');
  },
  'contestar al CEO: lo programado espera a su hora': async o => {
    o.modo = c => c === 'ceo' ? { v: PREGUNTA } : null; const p = await o.abre(); await p.evaluate(() => 0); o.col('tasks').luego = { id: 'luego', de: 'juan', status: 'preg', question: '¿Para quién?', decision: 'PREGUNTAR', when: '2027-01-12T12:00:00Z', title: 'Luego', text: TXT, agent: 'pmo', format: 'docx', created: '2027-01-12T08:00:00Z', log: [] }; await o.reparte('tasks');
    await abreFicha(p, 'luego'); await p.fill('#ans', 'Para el gestor'); await p.click('#bAns'); await o.pasa(2); const t = o.col('tasks').luego; pide(t.status === 'prog' && !o.cuenta('trabajo'), t.status + ' ' + o.cuenta('trabajo'));
  },
  'contestar al CEO: un vídeo sigue siendo un vídeo': async o => {
    o.modo = c => c === 'ceo' ? { v: PREGUNTA } : null; const p = await o.abre(); await o.encarga(p, 'Hazme un vídeo inventado para la web'); await o.pasa(1); pide(o.tareas()[0].status === 'preg', o.tareas()[0].status);
    await abreFicha(p, o.tareas()[0].id); await p.fill('#ans', 'De un minuto'); await p.click('#bAns'); await o.pasa(1); const [t] = o.tareas(); pide(t.ext === 'produccion' && t.tipo === 'media' && t.status === 'cola' && !o.cuenta('trabajo'), JSON.stringify([t.ext, t.status, t.log, o.errores]));
  },
  'contestar al CEO: se hace con la respuesta': async o => {
    o.modo = c => c === 'ceo' ? { v: PREGUNTA } : null; const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); await abreFicha(p, o.tareas()[0].id); await p.fill('#ans', 'Para el gestor'); await p.click('#bAns'); await o.pasa(1); const [t] = o.tareas();
    pide(t.status === 'hecha' && t.deliv && /Para el gestor/.test(o.llamadas.find(x => x.clase === 'trabajo').p), t.status);
  },
  'contestar al CEO cuando lo tiene otra página: la respuesta sigue escrita': async o => {
    o.modo = c => c === 'ceo' ? { v: PREGUNTA } : null; const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); const id = o.tareas()[0].id; o.turnos['turnos/' + id] = { h: 'otra', hasta: +o.ahora + 18e4 };
    await abreFicha(p, id); await p.fill('#ans', 'Para el gestor'); await p.click('#bAns'); await o.pasa(1); pide(o.tareas()[0].status === 'preg' && await p.inputValue('#ans') === 'Para el gestor', 'se pierde lo escrito'); await o.pasa(3); await p.click('#bAns'); await o.pasa(1); const [t] = o.tareas(); pide(t.status === 'hecha' && /Para el gestor/.test(o.llamadas.find(x => x.clase === 'trabajo').p), t.status + ' «' + t.question + '»');
  },
  ...Object.fromEntries(['ceo', 'calidad', 'archivo'].map(f => ['borrar mientras trabaja (' + f + ') no lo resucita', async o => {
    let suelta; o.modo = c => c === f ? new Promise(s => { suelta = () => s(null); }) : null; const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); pide(suelta, 'no llegó'); delete o.col('tasks')[o.tareas()[0].id]; await o.reparte('tasks'); suelta(); await o.pasa(2);
    pide(!o.tareas().length, 'ha vuelto: ' + JSON.stringify(o.tareas()).slice(0, 300)); pide(!Object.keys(o.col('deliverables')).length, 'deja un archivo');
  }])),
  'borrar un encargo en equipo no deja restos': async o => {
    let suelta; o.modo = (c, n, p) => c === 'trabajo' && /Pieza dos/.test(p) ? new Promise(s => { suelta = () => s(null); }) : null; const p = await o.abre(); await o.encarga(p, TXT, true); await o.pasa(1); await abreFicha(p, o.tareas()[0].id); await o.foto(p, 'encargo-en-marcha'); await p.click('#bDel'); pide(o.tareas().length === 1, 'borra sin preguntar'); await p.click('#bDel'); await o.calma(); suelta(); await o.pasa(2);
    pide(!Object.keys(o.col('tasks')).length, 'quedan: ' + JSON.stringify(o.col('tasks')).slice(0, 300));
  },
  'un equipo que se para no deja a nadie «trabajando»': async o => {
    o.modo = (c, n, p) => c === 'trabajo' && /Pieza dos/.test(p) ? 'unavailable' : null; const p = await o.abre(); await o.encarga(p, TXT, true); await o.pasa(16); pide(o.tareas()[0].status === 'preg', o.tareas()[0].status);
    await p.evaluate(() => document.getElementById('bEq').click()); await o.pasa(1); const v = await p.innerText('#full'); pide(!/Trabajando/i.test(v), v.match(/.{0,80}Trabajando.{0,80}/is)?.[0]);
  },
  'plan de un proyecto: si se corrige el primero, el segundo se pone al día una vez': async o => {
    let suelta; o.modo = (c, n, p) => c === 'trabajo' && o.cuenta('trabajo') === 2 ? new Promise(s => { suelta = () => s(null); }) : null; o.col('projects').py = plan(); const p = await o.abre(); await o.pasa(2);
    const de = x => o.tareas().find(t => t.text.includes(x)); pide(de('primero').status === 'hecha' && de('después').status === 'marcha', JSON.stringify(o.tareas().map(t => t.status)));
    await abreFicha(p, de('primero').id); await p.fill('#rev', 'Más corto'); await p.click('#bRev'); await o.pasa(1); pide(de('primero').version === 2, 'no se corrige'); suelta(); await o.pasa(4);
    pide(de('después').version === 2 && de('después').status === 'hecha', JSON.stringify(o.tareas().map(t => [t.version, t.status]))); pide(o.cuenta('trabajo') === 4, 'veces: ' + o.cuenta('trabajo')); pide(o.col('projects').py.plan.terminado, 'no se cierra');
  },
  'plan de un proyecto: cortado a mitad, sigue y no repite': async o => {
    o.col('projects').py = plan(); o.modo = (c, n, p) => c === 'trabajo' && o.cuenta('trabajo') === 2 ? 'cuelga' : null; const p = await o.abre(); await o.pasa(2); await o.cierra(p); await o.abre(); await o.abre(); await o.pasa(6);
    pide(o.tareas().length === 2 && o.tareas().every(t => t.status === 'hecha'), JSON.stringify(o.tareas().map(t => t.status))); pide(o.cuenta('trabajo') === 3, 'veces: ' + o.cuenta('trabajo')); pide(o.col('projects').py.plan.terminado, 'el plan no se cierra');
  },
  'reunión cortada: se retoma y deja el acta': async o => {
    o.modo = c => c === 'trabajo' && o.cuenta('trabajo') === 2 ? 'cuelga' : null; const p = await o.abre(); await p.evaluate(() => { document.getElementById('bMeet').click(); document.getElementById('mT').value = 'Tema inventado'; document.getElementById('mGo').click(); }); await o.pasa(1); await o.cierra(p); await o.abre(); await o.pasa(5);
    const [t] = o.tareas(); pide(o.tareas().length === 1 && t.status === 'hecha' && /Lo que dijo cada uno/.test(t.result), t && t.status);
  },
  'dos correcciones seguidas desde dos páginas: no se pierde ninguna entrega': async o => {
    const a = await o.abre(), b = await o.abre('alvaro'); await o.encarga(a, TXT); await o.pasa(1); const id = o.tareas()[0].id; await abreFicha(a, id); await abreFicha(b, id); await a.fill('#rev', 'Más corto'); await b.fill('#rev', 'Con una tabla'); await a.click('#bRev'); await b.click('#bRev'); await o.pasa(2); pide(o.tareas()[0].version === 2 && await b.inputValue('#rev') === 'Con una tabla', 'se pierde lo escrito'); await b.click('#bRev'); await o.pasa(2);
    const [t] = o.tareas(); pide(t.status === 'hecha' && t.version === 3, JSON.stringify([t.status, t.version])); const T = o.llamadas.filter(x => x.clase === 'trabajo').map(x => x.p).join(); pide(/Más corto/.test(T) && /Con una tabla/.test(T), 'se pierde una: ' + JSON.stringify(t.log.map(l => l.m)));
  },
  'pedir un cambio mientras se guarda la lección no lo deshace': async o => {
    let suelta; o.modo = c => c === 'leccion' && !suelta ? new Promise(s => { suelta = () => s(null); }) : c === 'trabajo' && suelta ? 'cuelga' : null; const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); const id = o.tareas()[0].id; await abreFicha(p, id); await p.fill('#rev', 'Más corto'); await p.click('#bRev'); await o.pasa(1); suelta(); await o.pasa(1);
    pide(o.tareas()[0].status === 'marcha', 'vuelve a ' + o.tareas()[0].status); await o.cierra(p); o.modo = () => null; await o.abre(); await o.pasa(5); pide(o.tareas()[0].version === 2 && o.tareas()[0].status === 'hecha', JSON.stringify([o.tareas()[0].version, o.tareas()[0].status]));
  },
  'borrar mientras se guarda la lección no lo resucita': async o => {
    let suelta; o.modo = c => c === 'leccion' ? new Promise(s => { suelta = () => s(null); }) : null; const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); delete o.col('tasks')[o.tareas()[0].id]; await o.reparte('tasks'); suelta(); await o.pasa(1); pide(!o.tareas().length, 'ha vuelto');
  },
  'cambiar un archivo: ni una respuesta rota lo sustituye ni te cambia de pantalla': async o => {
    let suelta; const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); const D = () => Object.values(o.col('deliverables')), id = D()[0].id, bueno = { v: { titulo: 'Informe cambiado', resumen: 'Está hecho y se puede usar tal cual.', secciones: [{ titulo: 'Conclusión', bloques: [{ tipo: 'parrafo', texto: 'Está hecho y se puede usar.' }] }], fuentes: [] } };
    const ficha = async () => { await abreFicha(p, o.tareas()[0].id); await p.click('#drawer [data-dv]'); await p.fill('#dvRev', 'Más corto'); await p.click('#dvGo'); };
    for (const v of ['no es un archivo', {}, null]) { o.modo = c => c === 'trabajo' ? { v } : null; await ficha(); await o.pasa(1); pide(D().length === 1 && o.tareas()[0].deliv === id, 'guarda una versión rota: ' + JSON.stringify(v)); pide(await p.inputValue('#dvRev') === 'Más corto', 'pierde lo escrito'); }
    o.modo = c => c === 'trabajo' ? new Promise(s => { suelta = () => s(bueno); }) : null; await ficha(); await o.calma(); await p.evaluate(() => document.getElementById('bCal').click()); suelta(); await o.pasa(1); pide(D().length === 2 && o.tareas()[0].deliv !== id, 'no guarda la buena'); pide(/Agenda/.test(await p.innerText('#full')), 'cambia de pantalla');
  },
  'dos decisiones propuestas a la vez no se llevan el mismo número': async o => {
    const p = await o.abre(); await o.encarga(p, TXT); await o.pasa(1); const S = []; o.modo = c => c === 'trabajo' ? new Promise(s => S.push(() => s({ v: { titulo: 'Propuesta ' + S.length, decision: 'x', motivo: 'y', impacto: 'z' } }))) : null;
    for (let i = 0; i < 2; i++) { await abreFicha(p, o.tareas()[0].id); await p.click('#drawer button:has-text("Proponer como decisión")'); await o.calma(); } S.forEach(f => f()); await o.pasa(1); const n = Object.keys(o.col('decisions')).length; pide(n === 2, 'quedan ' + n); await p.evaluate(() => document.getElementById('bDec').click()); await o.calma(); pide(/^Decisiones/.test((await p.innerText('#full')).trim()) && Object.keys(o.col('decisions')).length === 2, 'el menú no abre Decisiones');
  },
  'un apunte en la memoria se guarda': async o => {
    const p = await o.abre(); await p.evaluate(() => document.activeElement.blur()); await p.keyboard.press('m'); await p.click('#full summary:has-text("Añadir un apunte")'); await p.fill('#full details textarea', 'El precio, siempre aparte'); await o.foto(p, 'memoria-apunte'); await p.click('#mAdd'); await o.calma();
    pide(Object.values(o.col('memory')).some(m => m.kind === 'manual' && /aparte/.test(m.text)), 'no se guarda'); pide(/siempre aparte/.test(await p.innerText('#full')), 'no se ve');
  },
  // Repaso R7 (29/12): los centros de mando y la conversación con los agentes.
  'hablar con un agente: la respuesta no te cambia de pestaña ni borra lo que escribes': async o => {
    let suelta; const p = await o.abre(), habla = async v => { await p.fill('#cin', v); await p.click('#csend'); await o.calma(); }; o.modo = c => c === 'trabajo' ? new Promise(s => { suelta = () => s(null); }) : null; await abreAgente(p, 'pmo'); await habla('¿Qué toca?'); pide(/Escribiendo/.test(await p.innerText('#drawer')), 'no dice que escribe');
    await p.click('[data-tab=ficha]'); await p.fill('#fB', 'Nota a medias'); suelta(); await o.pasa(1); pide(await p.locator('#fB').count() && await p.inputValue('#fB') === 'Nota a medias', 'te saca de la ficha');
    await p.click('[data-tab=chat]'); pide(/Texto inventado/.test(await p.innerText('#drawer')), 'no está la respuesta'); await habla('¿Y mañana?'); await p.fill('#cin', 'Estoy escribiendo'); suelta(); await o.pasa(1); pide(await p.inputValue('#cin') === 'Estoy escribiendo', 'borra lo escrito');
  },
  '«revisa:» a un agente no toca lo hecho fuera de la oficina': async o => {
    const v = { id: 'ext-9', ext: 'programada', status: 'hecha', title: 'De fuera', text: 'x', result: 'Hecho', agent: 'pmo', created: '2027-01-12T08:00:00Z', done: '2027-01-12T08:30:00Z', log: [] }; o.col('tasks')['ext-9'] = { ...v }; const p = await o.abre(); await abreAgente(p, 'pmo'); await p.fill('#cin', 'revisa: más corto'); await p.click('#csend'); await o.pasa(1);
    pide(JSON.stringify(o.col('tasks')['ext-9']) === JSON.stringify(v), 'lo cambia: ' + JSON.stringify(o.col('tasks')['ext-9'])); pide(/No tengo ninguna entrega/.test(await p.innerText('#drawer')), 'no lo dice: ' + (await p.innerText('#drawer')).slice(-300));
  },
  'un aviso de la base no deshace lo que aún se está guardando': async o => {
    let suelta; o.modo = c => c === 'trabajo' && !suelta ? new Promise(s => { suelta = () => s(null); }) : null; const p = await o.abre(); await abreAgente(p, 'pmo'); o.tarda = 900; await p.fill('#cin', 'Mi pregunta'); await p.click('#csend'); await pausa(200); await o.reparte('chats'); suelta(); await pausa(2500); await o.calma();
    const L = o.col('chats').pmo.list.map(m => m.content).join(' | '); pide(/Mi pregunta/.test(L) && /Texto inventado/.test(L), 'queda: ' + L);
    await p.evaluate(() => document.getElementById('bBoard').click()); o.tarda = 0; await o.encarga(p, TXT); await o.pasa(1); const id = o.tareas()[0].id; o.tarda = 600; await abreFicha(p, id); await p.fill('#rev', 'Más corto'); await p.click('#bRev'); await pausa(100); await o.reparte('tasks'); await pausa(1500); await o.pasa(1); await pausa(3000); await o.pasa(1); await pausa(3000); await o.pasa(1);
    pide(o.tareas()[0].version === 2 && o.tareas()[0].log.some(l => /Más corto/.test(l.m)), JSON.stringify([o.tareas()[0].version, o.tareas()[0].status]));
  },
  'entrevista: si Claude falla, las respuestas no se pierden': async o => {
    const p = await o.abre(), habla = async v => { await p.fill('#cin', v); await p.click('#csend'); await o.pasa(.1); }; o.modo = c => c === 'trabajo' ? 'unavailable' : null; await abreAgente(p, 'ceo'); await p.click('#cSet'); await o.pasa(.1); for (let i = 1; i <= 5; i++) await habla('Respuesta ' + i);
    pide(/respuestas siguen aquí/.test(await p.innerText('#drawer')), 'no lo dice'); o.modo = c => c === 'trabajo' ? { v: { briefs: [{ id: 'pmo', brief: 'Corto y claro' }], skill: { nombre: 'como', cuando: 'x', cuerpo: 'Pasos' }, prueba: '' } } : null; await habla('listo'); pide(/Respuesta 5/.test(o.llamadas.at(-1).p), 'pierde respuestas'); pide(o.col('agents').pmo?.brief === 'Corto y claro' && Object.keys(o.col('skills')).length === 1, 'no lo escribe');
  },
  'lo que estás escribiendo no se borra cuando llega algo de fuera': async o => {
    const p = await o.abre(); await p.evaluate(() => document.getElementById('bProj').click()); await p.click('#full [data-ce=com]'); await p.fill('#ceTxt', 'Tres ideas para'); await p.evaluate(() => document.activeElement.blur()); await o.reparte('tasks'); await o.calma(); pide(await p.inputValue('#ceTxt') === 'Tres ideas para', 'se borra');
    await p.click('#ceForm button'); await o.pasa(1); pide(o.tareas().length === 1 && /ideas para/.test(o.tareas()[0].text), 'no se encarga'); pide(await p.inputValue('#ceTxt') === '', 'no se vacía');
  },
};
let mal = 0;
for (const [n, f] of Object.entries(ENSAYOS)) {
  if (SOLO && !SOLO.test(n)) continue;
  const o = new Oficina(); if (!/rutina|programado/.test(n)) rutinasHechas(o);
  try { await f(o); if (o.errores.length) throw new Error('errores en la página: ' + o.errores.slice(0, 3).join(' | ')); console.log('bien  ' + n); }
  catch (e) { mal++; console.log('MAL   ' + n + '\n      ' + String(e.message).slice(0, 900)); }
  for (const c of new Set(o.paginas.map(p => p.context()))) await c.close().catch(() => {});
}
await cierra(); console.log(mal ? mal + ' ensayos mal' : 'Todos bien'); process.exit(mal ? 1 : 0);
