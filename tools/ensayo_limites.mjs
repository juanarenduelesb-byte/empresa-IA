// Ensaya la oficina en sus límites (R11): quien solo puede ver, quien entra sin sesión, la base que deja de contestar,
// un documento que no cabe y cientos de encargos. Que diga la verdad, que no gaste Claude para nada y que no pierda lo hecho.
//   node tools/ensayo_limites.mjs [texto del ensayo que se quiere pasar]
import { Oficina, INICIO, cierra, nav, pausa } from './oficina_simulada.mjs';
const SOLO = process.argv[2], pide = (ok, m) => { if (!ok) throw new Error(m); };
// Un contexto que cambia lo que la página recibe de `claude.use`, como lo hace la plataforma: sin permiso, leer da vacío
// y escribir da `invalid_argument` (nunca «permiso denegado»), y quien no ha iniciado sesión no tiene ni base ni Claude.
const contexto = async (o, modo, ancho = 1440, alto = 900) => {
  const c = await nav.newContext({ viewport: { width: ancho, height: alto }, serviceWorkers: 'block' }); await c.clock.install({ time: o.ahora || INICIO });
  await c.addInitScript(modo => {
    let real; const foto = { docs: [], metadata: { fromCache: false } }, no = async () => { window.__negados = (window.__negados || 0) + 1; throw { code: 'invalid_argument' }; };
    const ver = { collection: () => ({ onSnapshot(f) { setTimeout(() => f(foto), 5); return () => {}; }, doc: id => ({ get: async () => ({ id, exists: false, data: () => undefined }), set: no, delete: no, acquire: no }) }) };
    const conecta = modo === 'lenta' && new Promise(s => { window.__conecta = s; });
    const use = async n => {
      if (conecta) await conecta;
      if (modo === 'sin-sesion') return n === 'user' ? { id: async () => null, can: () => false } : null;
      if (modo === 'ver') { if (n === 'db') return ver; if (n === 'user') return { id: async () => 'invitado', can: x => x === 'data.write' ? false : null }; }
      const r = await real.use(n);
      if (n === 'user' && r) return { ...r, can: () => true };
      if (modo === 'muere' && n === 'db') return { collection: c => { const k = r.collection(c); return { ...k, onSnapshot(f, mal) { (window.__matar ||= []).push(() => mal && mal({ code: 'unavailable' })); let vivo = true; window.__matar.push(() => { vivo = false; }); return k.onSnapshot(s => vivo && f(s)); } }; } };
      if (modo === 'tope' && n === 'db') return { collection: c => { const k = r.collection(c); return { ...k, doc: id => { const d = k.doc(id); return { ...d, set: async x => { if (new Blob([JSON.stringify(x)]).size > 262144) return no(); return d.set(x); } }; } }; } };
      return r;
    };
    Object.defineProperty(window, 'claude', { get: () => real && { use }, set: v => { real = v; } });
  }, modo); return c;
};
const texto = (p, s = 'body') => p.evaluate(s => document.querySelector(s).innerText, s);
const clic = (p, s) => p.evaluate(s => { const b = document.querySelector(s); if (!b) throw new Error('no hay ' + s); b.click(); }, s);
const aviso = p => p.evaluate(() => { const e = document.getElementById('aviso'); return !e || e.hidden ? '' : e.firstElementChild.textContent; });
const abre = async (o, modo, op = {}) => o.abre('juan', { contexto: await contexto(o, modo, op.ancho, op.alto), ...op });
const largo = n => 'Cláusula inventada número uno, con acentos y «comillas».\n'.repeat(Math.ceil(n / 57)).slice(0, n);
const hecha = (i, n) => ({ id: 't' + i, de: 'juan', agent: 'pmo', dep: 'dir', project: '', title: 'Encargo inventado ' + i, text: 'Haz el informe ' + i, status: 'hecha', created: new Date(INICIO - i * 36e5).toISOString(), done: new Date(INICIO - i * 36e5 + 6e5).toISOString(), result: largo(n), log: [{ t: INICIO.toISOString(), m: 'Entregado' }], format: 'docx' });

const ENSAYOS = {
  'quien solo puede ver: se le dice, no gasta Claude y no pierde lo que escribe': async o => {
    const p = await abre(o, 'ver'); await o.pasa(20); await clic(p, '#bApr'); await pausa(100); const t = await texto(p, '#full');
    pide(/solo ver/.test(await aviso(p)) && /solo ver/.test(t), 'no lo dice'); pide(!/No tienes nada pendiente|no salió/.test(t), 'da la oficina por parada'); pide(/Solo mirar/.test(await p.evaluate(() => document.getElementById('status').textContent)), 'dice «en vivo»');
    await o.encarga(p, 'Haz un informe inventado'); await o.pasa(2); pide(await p.evaluate(() => document.getElementById('tTxt').value) === 'Haz un informe inventado', 'pierde el texto'); pide(!o.llamadas.length, 'gasta Claude'); pide(!await p.evaluate(() => window.__negados), 'intenta guardar');
    await o.foto(p, 'limites-ver'); await clic(p, '#aviso button:last-child'); pide(!await aviso(p), 'no se puede cerrar');
  },
  'sin sesión o sin base: nada de trabajo de demostración ni guardado a escondidas': async o => {
    const p = await abre(o, 'sin-sesion'); await o.encarga(p, 'Haz un informe inventado'); await o.pasa(2);
    pide(/No se ha podido abrir/.test(await aviso(p)), 'no lo dice'); pide(!/ha entregado/.test(await texto(p, '#toast')) && !/Modo demostración/.test(await texto(p)), 'entrega de mentira'); pide(await p.evaluate(() => document.getElementById('tTxt').value) === 'Haz un informe inventado', 'pierde el texto');
    pide(!await p.evaluate(() => Object.keys(localStorage).some(k => /Haz un informe/.test(localStorage.getItem(k)))), 'lo guarda solo en este navegador');
  },
  'con permiso, todo igual y sin avisos': async o => { const p = await abre(o, 'normal'); await o.encarga(p, 'Haz un informe inventado'); await o.pasa(2); pide(!await aviso(p), await aviso(p)); pide(o.tareas()[0].status === 'hecha', o.tareas()[0].status); },
  'lo que se pide mientras la oficina se conecta no desaparece': async o => {
    const p = await abre(o, 'lenta'); await o.encarga(p, 'Haz un informe inventado'); pide(!o.tareas().length, 'el ensayo no llega a tiempo'); await p.evaluate(() => window.__conecta()); await o.pasa(2); pide(o.tareas().length === 1 && o.tareas()[0].status === 'hecha', 'se pierde');
  },
  'si la base deja de mandar cambios, lo dice y no hace nada solo': async o => {
    o.col('routines').r9 = { id: 'r9', custom: true, name: 'Inventada', ag: 'pmo', days: [0, 1, 2, 3, 4, 5, 6], h: '10:01', task: 'Haz algo inventado', active: true, last: '', created: INICIO.toISOString() };
    const p = await abre(o, 'muere'); await p.evaluate(() => window.__matar.forEach(f => f())); await pausa(50); pide(/dejado de recibir/.test(await aviso(p)), 'se calla'); await o.pasa(5); pide(!o.tareas().length && !o.llamadas.length, 'trabaja con una lista vieja');
  },
  'un encargo que no cabe se dice y vuelve a la caja': async o => {
    const p = await abre(o, 'tope'), v = largo(27e4).trim(); await o.encarga(p, v); await pausa(200); pide(/demasiado largo/.test(await texto(p, '#toast')), await texto(p, '#toast')); pide(await p.evaluate(() => document.getElementById('tTxt').value.length) === v.length, 'pierde el texto'); await o.pasa(1); pide(!o.tareas().length && !o.llamadas.length, 'sigue como si estuviera'); pide(!/Encargo recibido|En cola/.test(await texto(p, '#feed').catch(() => '')), 'sale en la lista');
  },
  'el chat de un agente que entrega mucho no deja de guardarse': async o => {
    o.col('chats').pmo = { list: Array.from({ length: 30 }, (_, i) => ({ role: 'assistant', content: largo(8000).replace(/inventada/g, '1.200 € —'), task: 't' + i, t: INICIO.toISOString() })) };
    const p = await abre(o, 'tope'); await o.encarga(p, 'Haz un informe inventado'); await o.pasa(2); const L = o.col('chats').pmo.list; pide(/Entrega: Informe inventado/.test(L[L.length - 1].content), 'la última entrega no llega'); pide(L.length > 20, 'borra de más: ' + L.length);
  },
  'una entrega que no cabe llega cortada y lo dice, sin repetirse tres veces': async o => {
    o.modo = c => c === 'trabajo' ? { v: largo(3e5) + '\n\nUsado del cerebro: nada\nNecesita aprobación: nada' } : null; const p = await abre(o, 'tope'); await o.encarga(p, 'Haz un informe inventado'); await o.pasa(3);
    const [t] = o.tareas(); pide(t.status === 'hecha', t.status + ' ' + (t.fallo || '')); pide(/no cabía entera/.test(t.result) && t.result.length > 15e4, 'no lo dice'); pide(o.cuenta('trabajo') === 1, 'la repite ' + o.cuenta('trabajo'));
  },
  'una entrega larga llega entera al archivo, a Calidad y a la corrección': async o => {
    const N = 30, apartado = i => `## Apartado ${i}\n\n${`Texto inventado del apartado ${i}. `.repeat(60)}\n\nMARCA-${i}.\n`, marcas = x => new Set([...String(x).matchAll(/MARCA-(\d+)\./g)].map(m => +m[1])).size, ult = c => o.llamadas.filter(x => x.clase === c).pop().p;
    o.modo = (c, n, q) => c === 'trabajo' ? { v: Array.from({ length: N }, (_, i) => apartado(i + 1)).join('\n') + '\nUsado del cerebro: nada\nNecesita aprobación: nada' }
      : c !== 'archivo' ? null : /Un socio pide este cambio/.test(q) ? { v: { resumen: 'Resumen cambiado por el socio.', cambian: [{ n: 2, seccion: { titulo: 'Tercero, cambiado', bloques: [{ tipo: 'parrafo', texto: 'Nuevo texto inventado.' }] } }] } }
        : { v: { titulo: 'Informe inventado', resumen: 'Está hecho y se puede usar.', secciones: [...q.split('ENTREGA EN TEXTO:')[1].matchAll(/## (.+)\n\n([\s\S]*?MARCA-\d+\.)/g)].map(m => ({ titulo: m[1], bloques: [{ tipo: 'parrafo', texto: m[2] }] })), fuentes: ['Norma inventada'] } };
    const claude = o.claude.bind(o); o.claude = async (q, quien) => /Un socio pide este cambio en un documento largo/.test(q) ? o.modo('archivo', 0, q) : claude(q, quien);
    const p = await abre(o, 'tope'); await o.encarga(p, 'Haz un informe inventado'); await o.pasa(3); const [t] = o.tareas(), D = () => Object.values(o.col('deliverables')).sort((a, b) => b.version - a.version)[0];
    pide(t.status === 'hecha' && marcas(t.result) === N, t.status); pide(marcas(ult('calidad')) === N, 'Calidad lee ' + marcas(ult('calidad'))); pide(marcas(JSON.stringify(D().spec)) === N, 'al archivo llegan ' + marcas(JSON.stringify(D().spec))); pide(D().spec.fuentes.length === 1, 'repite las fuentes');
    const id = D().id; await clic(p, '#bBoard'); await clic(p, `#full [data-t="${t.id}"]`); await clic(p, `#drawer [data-dv="${id}"]`); await p.fill('#dvRev', 'Cambia el tercero'); await clic(p, '#dvGo'); await pausa(400);
    pide(D().version === 2 && D().spec.secciones.length === N && D().spec.secciones[2].titulo === 'Tercero, cambiado' && marcas(JSON.stringify(D().spec)) === N - 1, 'el cambio pierde lo demás'); pide(/cambiado por el socio/.test(D().spec.resumen), 'no cambia el resumen');
    await clic(p, '#bBoard'); await clic(p, `#full [data-t="${t.id}"]`); await p.fill('#rev', 'Más directo'); await clic(p, '#bRev'); await o.pasa(3); pide(marcas(ult('trabajo')) === N, 'para corregir se lee ' + marcas(ult('trabajo')));
  },
  'si la base deja de mandar cambios, vuelve sola al volver la conexión': async o => {
    const p = await abre(o, 'muere'); await p.evaluate(() => window.__matar.forEach(f => f())); await pausa(50); pide(/dejado de recibir/.test(await aviso(p)), 'se calla');
    await p.evaluate(() => window.dispatchEvent(new Event('online'))); await pausa(200); pide(!await aviso(p), 'sigue el aviso'); await o.encarga(await abre(o, 'normal'), 'Haz un informe inventado'); await o.pasa(1);
    await clic(p, '#bBoard'); pide(/Informe inventado/.test(await texto(p, '#full')), 'no recibe lo de otra página');
  },
  // R14: un solo reintento al segundo no bastaba. En un corte de medio minuto el cambio se deshacía sin decirlo.
  'un corte de medio minuto no deshace lo que se acaba de cambiar, y se dice': async o => {
    o.col('decisions')['D-900'] = { id: 'D-900', t: 'Decisión inventada', fecha: '2027-01-12', decision: 'd', motivo: 'm', impacto: 'i', estado: 'propuesta', src: 'oficina' };
    const p = await abre(o, 'normal'); await clic(p, '#bDec'); await clic(p, '[data-d="D-900"]'); o.fallaGuardar = () => true; await clic(p, '#dOk'); await o.pasa(.2); await o.reparte('decisions'); await pausa(100);
    pide(/no está guardado/.test(await aviso(p)), 'no lo dice: ' + await aviso(p)); pide(/Aceptada/.test(await texto(p, '#full')), 'el aviso de la base deshace el cambio');
    o.fallaGuardar = null; await o.pasa(1); pide(o.col('decisions')['D-900'].estado === 'aceptada', 'no se guarda al volver'); pide(!await aviso(p), 'el aviso se queda: ' + await aviso(p));
  },
  // R17: al volver la conexión se escribía el documento entero tal como estaba antes del corte, encima de lo que otro hubiera guardado.
  'lo que se quedó sin guardar en un corte no pisa lo que otra persona guardó entretanto': async o => {
    const d = o.col('decisions')['D-900'] = { id: 'D-900', t: 'Decisión inventada', fecha: '2027-01-12', decision: 'd', motivo: 'm', impacto: 'i', estado: 'propuesta', src: 'oficina', _ts: INICIO.toISOString() };
    const p = await abre(o, 'normal'); await p.evaluate(() => { window.__dichos = []; new MutationObserver(() => window.__dichos.push(document.getElementById('toast').textContent)).observe(document.getElementById('toast'), { childList: true, characterData: true, subtree: true }); });
    await clic(p, '#bDec'); await clic(p, '[data-d="D-900"]'); o.fallaGuardar = () => true; await clic(p, '#dOk'); await o.pasa(.2);
    // Lo de la otra persona ya está en la base, pero el aviso aún no ha llegado aquí: es lo normal al despertar un equipo.
    o.col('decisions')['D-900'] = { ...d, motivo: 'Motivo de la otra persona', _ts: new Date(+INICIO + 36e5).toISOString() }; o.fallaGuardar = null; await o.pasa(1.5);
    pide(o.col('decisions')['D-900'].motivo === 'Motivo de la otra persona', 'pisa lo de la otra persona'); pide(/Motivo de la otra persona/.test(await texto(p, '#full')), 'no enseña lo que hay guardado');
    pide((await p.evaluate(() => window.__dichos)).some(x => /Alguien ha cambiado lo mismo/.test(x)), 'no lo dice'); pide(!await aviso(p), 'el aviso se queda');
  },
  'si el corte no acaba, se dice que no se ha guardado': async o => {
    const p = await abre(o, 'normal'); await p.evaluate(() => { window.__dichos = []; new MutationObserver(() => window.__dichos.push(document.getElementById('toast').textContent)).observe(document.getElementById('toast'), { childList: true, characterData: true, subtree: true }); });
    o.fallaGuardar = () => true; await o.encarga(p, 'Haz un informe inventado'); await o.pasa(2); pide((await p.evaluate(() => window.__dichos)).some(x => /No se ha podido guardar/.test(x)), 'se calla'); pide(await p.evaluate(() => document.getElementById('tTxt').value) === 'Haz un informe inventado', 'pierde el texto'); pide(!o.tareas().length && !o.cuenta('trabajo'), 'trabaja sin haberlo guardado');
  },
  'borrar con la base cortada: se borra al volver, y si no puede lo dice y no lo quita': async o => {
    for (const i of [1, 2]) o.col('tasks')['t' + i] = { ...hecha(i, 200), status: 'rech' }; const p = await abre(o, 'normal'), borra = async id => { await clic(p, '#bBoard'); await clic(p, `#full [data-t="${id}"]`); await clic(p, '#drawer #bDel'); await clic(p, '#drawer #bDel'); };
    o.fallaGuardar = () => true; await borra('t1'); await o.pasa(.2); o.fallaGuardar = null; await o.pasa(1); pide(!o.col('tasks').t1, 'vuelve');
    o.fallaGuardar = () => true; await borra('t2'); await o.pasa(2); await clic(p, '#bBoard'); pide(o.col('tasks').t2 && await p.evaluate(() => !!document.querySelector('#full [data-t="t2"]')), 'lo da por borrado');
  },
  'un documento largo que acaba en las fuentes, o con un apartado vacío, llega igual al archivo': async o => {
    const relleno = i => `## Apartado ${i}\n\n${`Texto inventado del apartado ${i}. `.repeat(60)}\n\nMARCA-${i}.\n`, marcas = x => new Set([...String(x).matchAll(/MARCA-(\d+)\./g)].map(m => +m[1])).size, tabla = '## Inventario\n\n| Código | Dato |\n|---|---|\n' + Array.from({ length: 500 }, (_, i) => `| F${i} | ${'dato '.repeat(8)}fin${i} |`).join('\n') + '\n\n';
    const partes = [], maqueta = q => {
      const e = q.split('ENTREGA EN TEXTO:\n"""')[1].split('"""\n\nResponde')[0]; partes.push(e);
      const S = e.split(/\n(?=## )/).filter(x => !/^## Fuentes/.test(x)).map(x => { const m = x.match(/^## (.+)\n?([\s\S]*)$/), c = (m ? m[2] : x).trim(); return { titulo: m ? m[1] : (q.match(/continúa el apartado «(.+?)»/) || [])[1] || 'Sin título', bloques: /^\|/.test(c) ? [{ tipo: 'tabla', cabecera: ['Código', 'Dato'], filas: c.split('\n').filter(l => /fin\d/.test(l)).map(l => l.split('|').slice(1, 3).map(y => y.trim())) }] : c ? [{ tipo: 'parrafo', texto: c }] : [] }; });
      return { titulo: 'Informe inventado', resumen: 'Está hecho y se puede usar.', secciones: S, fuentes: /Norma inventada/.test(e) ? ['Norma inventada'] : [] };
    };
    o.modo = (c, n, q) => c === 'trabajo' ? { v: [1, 2, 3, 4, 5, 6].map(relleno).join('\n') + '\n' + tabla + '## Hueco\n\n' + [7, 8, 9, 10, 11, 12, 13].map(relleno).join('\n') + '\n## Fuentes\n\n- Norma inventada\n' + '- [Sin nombre]\n'.repeat(200) + '\nUsado del cerebro: nada\nNecesita aprobación: nada' }
      : c !== 'archivo' ? null : !/han salido fallos/.test(q) ? { v: maqueta(q) }
        : { v: /archivo COMPLETO/.test(q) ? { titulo: 'Informe inventado', resumen: 'Acortado.', secciones: [{ titulo: 'Todo', bloques: [{ tipo: 'parrafo', texto: 'Acortado.' }] }], fuentes: [] } : { cambian: [...q.matchAll(/"n":(\d+),"titulo":"Hueco"/g)].map(m => ({ n: +m[1], seccion: null })) } };
    const claude = o.claude.bind(o); o.claude = async (q, quien) => /han salido fallos/.test(q) ? o.modo('archivo', 0, q) : claude(q, quien);
    const p = await abre(o, 'tope'); await o.encarga(p, 'Haz un informe inventado'); await o.pasa(20); const [t] = o.tareas(), [d] = Object.values(o.col('deliverables')), j = JSON.stringify(d && d.spec);
    pide(t.status === 'hecha' && d, 'no hay archivo: ' + t.status + ' ' + JSON.stringify(t.log.slice(-2))); pide(marcas(j) === 13 && (j.match(/fin\d+/g) || []).length === 500, 'apartados que llegan: ' + marcas(j) + ', filas: ' + (j.match(/fin\d+/g) || []).length); pide(d.spec.fuentes.length === 1, 'sin fuentes');
    pide(!d.spec.secciones.some(x => x.titulo === 'Hueco' || x.titulo === 'Sin título') && d.spec.secciones.filter(x => x.titulo === 'Inventario').length === 1, 'títulos: ' + d.spec.secciones.map(x => x.titulo));
    pide(partes.filter(x => /fin\d/.test(x)).every(x => /\| Código \| Dato \|\n\|---/.test(x)) && partes.every(x => x.split('\n').every(l => !/fin\d/.test(l) || /^\| F\d+ .*\|$/.test(l))), 'parte una fila o deja la tabla sin cabecera');
  },
  'corregir una entrega muy larga no corta la que ya estaba': async o => {
    const L = largo(17e4); o.col('tasks').t1 = { ...hecha(1, 10), result: L, format: 'texto', version: 1 }; o.modo = c => c === 'trabajo' ? 'cuelga' : null;
    const p = await abre(o, 'tope'); await clic(p, '#bBoard'); await clic(p, '#full [data-t="t1"]'); await p.fill('#rev', 'Más directo'); await clic(p, '#bRev'); await o.pasa(1); const t = o.col('tasks').t1;
    pide(t.status === 'marcha' && /Más directo/.test(t.extra), 'no guarda la corrección'); pide(t.result === L, 'corta la entrega que ya estaba bien: ' + t.result.length);
  },
  'con 1.500 encargos se puede trabajar': async o => {
    for (let i = 0; i < 1500; i++) o.col('tasks')['t' + i] = hecha(i, 6000);
    const p = await abre(o, 'normal'), mide = f => p.evaluate(async f => { const t = performance.now(); eval(f); document.body.offsetHeight; return performance.now() - t; }, f); const T = {};
    for (const [n, f] of [['Inicio', "document.getElementById('bApr').click()"], ['Encargos', "document.getElementById('bBoard').click()"], ['Agenda', "document.getElementById('bCal').click()"], ['Agentes', "document.getElementById('bEq').click()"], ['un cambio de otro', "window.__llega('tasks', window.__D ||= [])"]]) {
      if (n === 'un cambio de otro') { await clic(p, '#bBoard'); await p.evaluate(async () => { window.__D = await window.__lee('tasks'); }); } T[n] = Math.round(await mide(f)); }
    console.log('      milisegundos: ' + JSON.stringify(T)); pide(Math.max(...Object.values(T)) < 1500, 'demasiado lento');
  },
};
let mal = 0;
for (const [n, f] of Object.entries(ENSAYOS)) {
  if (SOLO && !n.includes(SOLO)) continue;
  const o = new Oficina(); for (const r of ['r1', 'r2', 'r3', 'r4']) o.col('routines')[r] = { id: r, last: INICIO.toISOString() };
  try { await f(o); if (o.errores.length) throw new Error('errores en la página: ' + o.errores.slice(0, 3).join(' | ')); console.log('bien  ' + n); }
  catch (e) { mal++; console.log('MAL   ' + n + '\n      ' + String(e.message).slice(0, 700)); }
  for (const c of new Set(o.paginas.map(p => p.context()))) await c.close().catch(() => {});
}
await cierra(); console.log(mal ? mal + ' ensayos mal' : 'Todos bien'); process.exit(mal ? 1 : 0);
