import { Escena, V, quieto, lim } from './escena.js';
import { mundoPistas } from './pistas.js';
import { mundoGolf, EJE, alto } from './campo.js';
import { CLUBES, Club, DIAS, HOYOS, MINUTOS, BAR, demanda, hhmm, eur } from './datos.js';
const $ = s => document.querySelector(s), esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const E = new Escena($('#lienzo')), clubes = {}, mundos = {}; let C, M, t, vel = 1, sel = null, ficha = 'hoy', chat = null, sucio = true, ultMin = -1, pide = {};
const golf = () => C.def.deporte === 'golf', plural = (n, a, b) => n + ' ' + (n === 1 ? a : b), nom = x => x.jug.length > 2 ? x.jug[0] + ' y ' + (x.jug.length - 1) + ' más' : x.jug.join(' y '), pila = n => n.split(' ')[0], gnom = g => pila(g.jug[0].n) + ' ' + g.jug[0].n.split(' ')[1] + (g.jug.length > 1 ? ' y ' + (g.jug.length - 1) + ' más' : '');
const html = (el, h) => { if (el._h !== h) { el._h = h; el.innerHTML = h } };

// ---------- avisos y WhatsApp simulado
function aviso(tit, txt, bots = [], dura = 9000) {
  const a = document.createElement('div'); a.className = 'aviso'; a.innerHTML = `<b>${esc(tit)}</b><span>${esc(txt)}</span>`;
  if (bots.length) { const d = document.createElement('div'); d.className = 'acc'; bots.forEach(([n, f, pri], i) => { const b = document.createElement('button'); b.type = 'button'; b.className = 'bot peq' + (pri ?? !i ? ' pri' : ''); b.textContent = n; b.onclick = () => { a.remove(); f() }; d.append(b) }); a.append(d) }
  const L = $('#avisos'); L.prepend(a); while (L.children.length > 2) L.lastChild.remove(); setTimeout(() => a.remove(), bots.length ? dura * 2.2 : dura);
}
const manda = (quien, txt, op) => { C.escribe(quien, 'club', txt, t, op); sucio = true };
function contesta(club, quien, txt, luego, ms = 2600) { setTimeout(() => { const T = C === club ? t : club.def.t0; club.escribe(quien, 'cliente', txt, T); luego?.(T); sucio = true }, ms) }
function avisaSiguiente(x, s) { s.avisado = true; const q = s.jug[0]; manda(q, `Hola, ${pila(q)}. La pista ${s.pista} se queda libre a las ${hhmm(s.ini)}. Ya podéis ir calentando.`); aviso('WhatsApp enviado', `${q}: su pista ${s.pista} se libera a las ${hhmm(s.ini)}.`); contesta(C, q, 'Perfecto, vamos para allá.') }
function cae(x, motivo) {
  x.cancel = true; C.canceladas++; sucio = true; const club = C, p = C.pista(x.pista); if (motivo) { C.escribe(x.jug[0], 'cliente', motivo, t); manda(x.jug[0], `Anulada la pista ${x.pista} de las ${hhmm(x.ini)}. Gracias por avisar.`) }
  aviso('Se ha caído una reserva', `Pista ${x.pista}, ${hhmm(x.ini)} a ${hhmm(x.fin)}. Hay ${plural(C.espera.length, 'persona', 'personas')} en lista de espera.`, C.espera.length ? [['Ofrecer a la lista', () => ofrece(club, x)], ['Dejarla libre', () => { }]] : []);
}
function ofrece(club, x) {
  const c = club.espera[0]; if (!c) return; manda(c.n, `Hola, ${pila(c.n)}. Se ha quedado libre la pista ${x.pista} a las ${hhmm(x.ini)}. ¿La quieres? Contesta SÍ y es tuya.`); aviso('Ofrecida a ' + c.n, 'Es la primera de la lista de espera.');
  contesta(club, c.n, 'SÍ', T => { if (!club.libre(x.pista, x.ini, x.fin)) return; club.espera.shift(); const n = club.nueva({ pista: x.pista, ini: x.ini, fin: x.fin, jug: [c.n, ...x.jug.slice(1).map(() => club.persona())] }); club.recuperadas++; club.escribe(c.n, 'club', `Hecho. Pista ${x.pista}, ${hhmm(x.ini)} a ${hhmm(x.fin)}. Os esperamos.`, T); if (club === C) { aviso('Pista recuperada', `${c.n} se queda la pista ${n.pista} a las ${hhmm(n.ini)}.`); elige(n.pista) } }, 3200);
}
function minuto() {       // solo cuando el reloj avanza, no al arrastrar la hora
  if (golf()) {
    for (const g of C.grupos) if (!g.cancel && !g.av && g.ini - t <= 10 && g.ini - t > 0) { g.av = true; if (C.auto) { manda(g.jug[0].n, `Hola, ${pila(g.jug[0].n)}. Salís del tee del 1 a las ${hhmm(g.s[0])}. Os esperamos en el putting green.`) } }
    const l = C.campo(t).find(c => c.e === 'lenta' && !c.g.visto); if (l) { l.g.visto = true; const de = C.campo(t).filter(c => c.g.ini > l.g.ini && c.retraso > 5).length; aviso(`La partida de las ${hhmm(l.g.ini)} va ${l.retraso} min tarde`, `Está en el hoyo ${l.d.h + 1}${de ? ' y frena a ' + plural(de, 'partida', 'partidas') : ''}.`, [['Pedir que aceleren', () => acelera(l.g)], ['Verla', () => elige(l.g.id)]]) }
    return;
  }
  for (const p of C.def.pistas) { const x = C.activa(p.n, t); if (!x || x.fin - t > 10 || x.vista) continue; const s = C.siguiente(p.n, t); if (s && s.ini - x.fin <= 15 && !s.avisado) { x.vista = true; C.auto ? avisaSiguiente(x, s) : aviso(`Pista ${p.n}: quedan ${Math.ceil(x.fin - t)} minutos`, `Después entra ${nom(s)}.`, [['Avisar por WhatsApp', () => avisaSiguiente(x, s)]]) } }
  if (C.caera && !C.caera.cancel && t >= C.def.t0 + 3 && t < C.caera.ini) { const x = C.caera; C.caera = null; cae(x, `Hola, al final no podemos ir a las ${hhmm(x.ini)}. ¿Me la anulas?`) }
}
function acelera(g) { manda(g.jug[0].n, `Hola, ${pila(g.jug[0].n)}. Vais algo por detrás y hay partidas esperando. ¿Podéis acelerar un poco? Si no, dejad pasar a los de atrás. Gracias.`); const club = C; aviso('WhatsApp enviado', `${g.jug[0].n}, partida de las ${hhmm(g.ini)}.`); contesta(C, g.jug[0].n, 'Sí, perdona. Vamos más ligeros.', () => { const d = club.donde(g, t); if (d.h < 17) { const s = g.s[d.h + 1]; g.ritmo = .95; club.simular(); sucio = true } }) }

// ---------- panel
const ESTADOS = { libre: 'Libre', juega: 'Jugando', fin: 'Acaba ya', debe: 'Sin cobrar', cerrada: 'Cerrada' }, ESG = { ritmo: 'En ritmo', espera: 'Esperando', tarde: 'Con retraso', lenta: 'Va lenta' };
const signo = n => n > 2 ? '+' + n + ' min' : n < -4 ? '−' + -n + ' min' : 'en hora';
function hoy() {
  if (golf()) {
    const l = C.campo(t), { en, sig } = C.tee(t), p = sig[0], w = p ? Math.ceil(p.s[0] - t) : 0;
    return `<div class="tee"><div class="par"><div><h2>Tee del 1</h2><p>${en ? 'Está saliendo ' + esc(gnom(en)) : 'Ahora está vacío'}</p></div>${p ? `<div class="ho">${hhmm(p.s[0])}</div>` : ''}</div>${p ? `<div>${w <= 1 ? 'Sale ya' : 'Sale en ' + w + ' min'} <b>${esc(gnom(p))}</b>${p.buggy ? ', con buggy' : ''}${sig[1] ? `<br>Después, ${hhmm(sig[1].s[0])}: ${esc(gnom(sig[1]))}` : ''}</div>` : '<div>No quedan salidas hoy.</div>'}<button class="bot peq" data-a="reservar" type="button">Dar una salida</button></div>
    <h3>En el campo: ${plural(l.length, 'partida', 'partidas')}</h3>${l.map(c => `<button type="button" class="fila" data-p="${c.g.id}"><span class="pis ${c.e}">${c.d.h + 1}</span><span><b>${esc(gnom(c.g))}</b><small>Salió a las ${hhmm(c.g.s[0])} · acaba a las ${hhmm(c.g.fin)}</small></span><em class="${c.e}">${c.e === 'espera' ? 'Esperando' : signo(c.retraso)}</em></button>`).join('') || '<p class="suave">Todavía no hay nadie jugando.</p>'}`;
  }
  const pr = C.res.filter(x => !x.cancel && x.ini > t && x.ini <= t + 120).sort((a, b) => a.ini - b.ini);
  return `<h3>Pista por pista</h3>${C.def.pistas.map(p => { const s = C.estado(p.n, t); return `<button type="button" class="fila" data-p="${p.n}"><span class="pis ${s.e}">${p.n}</span><span><b>${s.x ? esc(nom(s.x)) : s.txt}</b><small>${s.x ? hhmm(s.x.ini) + ' a ' + hhmm(s.x.fin) + (s.x.clase ? ' · clase' : '') : s.sig ? 'Después, ' + esc(nom(s.sig)) : 'Sin más reservas hoy'}</small></span><em class="${s.e}">${s.x ? s.txt : ESTADOS[s.e]}</em></button>` }).join('')}
  <div class="acc"><button class="bot pri" data-a="reservar" type="button">Nueva reserva</button></div>
  <h3>Entran en las próximas dos horas</h3>${pr.map(x => `<button type="button" class="fila" data-p="${x.pista}"><span class="pis">${x.pista}</span><span><b>${esc(nom(x))}</b><small>${hhmm(x.ini)} a ${hhmm(x.fin)}</small></span><em class="suave">en ${Math.ceil(x.ini - t)} min</em></button>`).join('') || '<p class="suave">Nadie más por ahora.</p>'}
  <h3>Lista de espera</h3>${C.espera.map((e, i) => `<div class="fila"><span class="pis">${i + 1}</span><span><b>${esc(e.n)}</b><small>Le vale ${esc(e.q)}</small></span></div>`).join('') || '<p class="suave">Vacía.</p>'}`;
}
function detalle() {
  const vol = '<button class="vol" data-a="volver" type="button">← Volver</button>';
  if (golf()) {
    const g = C.grupos.find(x => x.id === sel); if (!g) return vol; const c = C.campo(t).find(x => x.g === g), d = c?.d, tot = MINUTOS, mx = Math.max(...g.s.map((s, h) => (h ? s - g.s[h - 1] : 0)), 20);
    return `${vol}<h2>Partida de las ${hhmm(g.ini)}</h2><p class="suave">${c ? (d.fase === 'espera' ? 'Esperando en el tee del ' : 'Jugando el hoyo ') + (d.h + 1) + ', par ' + HOYOS[d.h].par : t < g.s[0] ? 'Sale en ' + Math.ceil(g.s[0] - t) + ' minutos' : 'Ya ha terminado'}</p>
    <div class="cif"><div><b>${c ? signo(c.retraso) : '·'}</b><span>frente al ritmo del campo</span></div><div><b>${hhmm(g.fin)}</b><span>llega a la casa club</span></div></div>
    ${g.jug.map(j => `<div class="fila"><span class="pis">${j.n.split(' ').map(q => q[0]).join('')}</span><span><b>${esc(j.n)}</b><small>Hándicap ${String(j.h).replace('.', ',')}</small></span></div>`).join('')}
    <p class="suave" style="margin-top:8px">${g.buggy ? 'Van con buggy.' : 'Van andando.'} ${g.pago === null || g.pago > t ? 'Falta cobrar el green fee.' : 'Green fee cobrado.'}</p>
    <h3>Minutos en cada hoyo</h3><div class="hoyos">${HOYOS.map((o, h) => { const m = g.f[h] - g.s[h] + g.espera[h]; return `<i class="${c && h === d.h ? 'a' : g.espera[h] > 3 ? 'm' : ''}" style="height:${m / 30 * 100}%" title="Hoyo ${h + 1}: ${Math.round(m)} min"></i>` }).join('')}</div><div class="ejes">${HOYOS.map(o => `<span>${o.n}</span>`).join('')}</div><p class="suave">En rojo, donde ha esperado o va a esperar más de 3 minutos.</p>
    ${c ? `<div class="acc"><button class="bot pri" data-a="acelera" type="button">Pedir que aceleren</button><button class="bot" data-a="visto" type="button">La he visto en otro hoyo</button></div><p class="suave" style="margin-top:12px">La posición se calcula con la hora de salida y el ritmo. Si el marshal la ve en otro sitio, lo dice y se recoloca.</p>` : ''}`;
  }
  const p = C.pista(sel), s = C.estado(sel, t), x = s.x, cab = `${vol}<h2>Pista ${sel}${p.nombre && !['Pádel', 'Tenis'].includes(p.nombre) ? ', ' + p.nombre.toLowerCase() : ''}</h2>`;
  if (!x) return `${cab}<p class="suave">${s.txt}</p><div class="acc">${s.e === 'libre' ? `<button class="bot pri" data-a="reservar" data-n="${sel}" type="button">Reservar esta pista</button>` : ''}<button class="bot" data-a="cerrar" type="button">${p.cerrada ? 'Volver a abrir' : 'Cerrar por mantenimiento'}</button></div>${s.sig ? `<h3>Después</h3><div class="fila"><span class="pis">${hhmm(s.sig.ini).split(':')[0]}</span><span><b>${esc(nom(s.sig))}</b><small>${hhmm(s.sig.ini)} a ${hhmm(s.sig.fin)}</small></span><button class="bot peq" data-a="anular" data-r="${s.sig.id}" type="button">Anular</button></div>` : ''}`;
  const parte = x.precio / x.jug.length, d = C.debe(x, t), bar = x.bar.filter(b => b.t <= t);
  return `${cab}<p class="suave">${hhmm(x.ini)} a ${hhmm(x.fin)}, ${s.q === 1 ? 'queda 1 minuto' : 'quedan ' + s.q + ' minutos'}</p><div class="bar"><i style="width:${(t - x.ini) / (x.fin - x.ini) * 100}%"></i></div>
  <div class="acc">${d > .01 ? `<button class="bot debe" data-a="cobrar" type="button">Cobrar ${eur(Math.round(d * 100) / 100)}</button>` : ''}<button class="bot" data-a="alargar" type="button" ${C.libre(sel, x.fin, x.fin + 30) ? '' : 'disabled title="La siguiente hora está ocupada"'}>30 min más</button></div>
  <h3>Jugadores</h3>${x.jug.map((j, i) => { const ok = x.pagos[i] !== null && x.pagos[i] <= t; return `<div class="fila"><span class="pis ${ok ? '' : 'debe'}">${j.split(' ').map(q => q[0]).join('')}</span><span><b>${esc(j)}</b><small>${ok ? 'Pagado' : 'Debe ' + eur(parte)}</small></span>${ok ? '' : `<button class="bot peq" data-a="cobra1" data-i="${i}" type="button">Cobrar</button>`}</div>` }).join('')}
  <h3>Del bar</h3>${bar.map(b => `<div class="fila"><span class="num">${b.q}</span><span><b>${b.n}</b></span><em class="num ${b.pago === null || b.pago > t ? 'debe' : 'suave'}">${eur(b.p * b.q)}</em></div>`).join('') || '<p class="suave">Nada todavía.</p>'}
  <div class="acc">${BAR.slice(0, 4).map((b, i) => `<button class="bot peq" data-a="bar" data-i="${i}" type="button">+ ${b[0]}</button>`).join('')}</div>
  ${s.sig ? `<h3>Después, a las ${hhmm(s.sig.ini)}</h3><p>${esc(nom(s.sig))}</p><div class="acc"><button class="bot peq" data-a="avisar" data-r="${s.sig.id}" type="button">Avisar por WhatsApp</button><button class="bot peq" data-a="anular" data-r="${s.sig.id}" type="button">Anular</button></div>` : ''}`;
}
function mensajes() {
  if (chat) { const c = C.chat(chat); c.nuevo = 0; return `<button class="vol" data-a="lista" type="button">← Todos</button><h2>${esc(chat)}</h2><p class="suave">Simulado: no sale ningún mensaje de verdad.</p>${c.m.map(m => `<div class="burb ${m.de}">${esc(m.txt)}<small>${hhmm(m.t)}</small></div>`).join('')}<div class="acc"><button class="bot peq" data-a="responde" type="button">Contestar como cliente</button></div>` }
  const l = [...C.chats.values()].sort((a, b) => b.ult - a.ult);
  return `<label class="interr"><input type="checkbox" id="auto" ${C.auto ? 'checked' : ''}><span>Avisar solo ${golf() ? '10 minutos antes de salir' : 'cuando faltan 10 minutos'}</span></label>${l.map(c => `<button type="button" class="fila" data-chat="${esc(c.quien)}"><span class="pis ${c.nuevo ? 'libre' : ''}">${esc(c.quien.split(' ').map(q => q[0]).join(''))}</span><span><b>${esc(c.quien)}</b><small>${esc(c.m.at(-1).txt.slice(0, 74))}${c.m.at(-1).txt.length > 74 ? '…' : ''}</small></span></button>`).join('') || `<p class="suave">Aún no hay mensajes. ${golf() ? 'Saldrán solos antes de cada salida.' : 'Saldrán solos cuando una pista esté a punto de quedar libre.'}</p>`}<p class="idea">WhatsApp está simulado. Para mandarlos de verdad hace falta la cuenta de empresa del club.</p>`;
}
function cargas() {
  const g = golf(), dep = g ? 'golf' : 'raqueta', h0 = g ? 8 : 9, h1 = g ? 16 : 22, H = Array.from({ length: h1 - h0 + 1 }, (_, i) => h0 + i), v = []; for (const d of [0, 1, 2, 3, 4, 5, 6]) for (const h of H) v.push([demanda(dep, d, h + .5), d, h]);
  const mx = v.reduce((a, b) => a[0] > b[0] ? a : b), fl = v.filter(a => a[2] > 9 && a[2] < (g ? 16 : 21)).reduce((a, b) => a[0] < b[0] ? a : b), pc = x => Math.round(x * 10) + ' de cada 10', hoyh = Math.floor(t / 60);
  let ex = ''; if (g) { const L = C.grupos.filter(q => !q.cancel), e = HOYOS.map((_, h) => L.reduce((s, q) => s + q.espera[h], 0) / L.length), m = Math.max(...e, .1), k = e.indexOf(m); ex = `<h3>Dónde se atasca hoy</h3><div class="hoyos">${e.map((q, h) => `<i class="${h === k ? 'm' : ''}" style="height:${q / m * 100}%" title="Hoyo ${h + 1}: ${q.toFixed(1).replace('.', ',')} min"></i>`).join('')}</div><div class="ejes">${HOYOS.map(o => `<span>${o.n}</span>`).join('')}</div><p class="suave">Espera media por partida. En el hoyo ${k + 1}, ${m.toFixed(1).replace('.', ',')} minutos${HOYOS[k].par === 3 ? ': es un par 3, y hay que esperar a que dejen libre el green' : ''}.</p>` }
  else ex = `<h3>Hoy, pista por pista</h3>${C.def.pistas.map(p => { const m = C.res.filter(x => !x.cancel && x.pista === p.n).reduce((s, x) => s + x.fin - x.ini, 0) / (C.def.cierra - C.def.abre); return `<div class="fila"><span class="pis">${p.n}</span><span><span class="bar" style="display:block;margin:0"><i style="width:${m * 100}%"></i></span></span><em class="num">${Math.round(m * 100)} %</em></div>` }).join('')}`;
  return `<h2>Cuándo se llena</h2><p class="suave">${g ? 'Salidas ocupadas' : 'Pistas ocupadas'} una semana normal. Más oscuro, más gente.</p><div class="calor"><span></span>${['L', 'M', 'X', 'J', 'V', 'S', 'D'].map(d => `<span>${d}</span>`).join('')}${H.map(h => `<span>${h}</span>` + [0, 1, 2, 3, 4, 5, 6].map(d => { const q = demanda(dep, d, h + .5); return `<i class="${d === C.diaN && h === hoyh ? 'hoy' : ''}" style="--v:${q.toFixed(2)}" title="${DIAS[d]}, ${h}:00: ${Math.round(q * 100)} %"></i>` }).join('')).join('')}</div>
  <div class="idea"><b>Lo más lleno:</b> ${DIAS[mx[1]].toLowerCase()} a las ${mx[2]}:00, ${pc(mx[0])}.<br><b>Lo más vacío:</b> ${DIAS[fl[1]].toLowerCase()} a las ${fl[2]}:00, ${pc(fl[0])}. ${g ? 'Buen hueco para clases o salidas de 9 hoyos.' : 'Buen hueco para clases o precio de valle.'}</div>${ex}`;
}
function cuentas() {
  if (golf()) { const l = C.grupos.filter(g => !g.cancel), n = l.filter(g => g.s[0] <= t).reduce((s, g) => s + g.jug.length, 0), GF = 72, tot = l.reduce((s, g) => s + g.jug.length, 0), sin = l.filter(g => g.s[0] <= t && (g.pago === null || g.pago > t)), come = l.filter(g => g.fin > t && g.fin <= t + 90); return `<h2>La caja de hoy</h2><div class="cif"><div><b>${eur(n * GF)}</b><span>en green fees</span></div><div><b>${n} de ${tot}</b><span>jugadores han salido</span></div></div>${sin.length ? '<h3>Han salido sin pagar</h3>' + sin.map(g => `<div class="fila"><span class="pis debe">${g.jug.length}</span><span><b>${esc(gnom(g))}</b><small>Salida de las ${hhmm(g.ini)}</small></span><button class="bot peq debe" data-a="cobrag" data-g="${g.id}" type="button">Cobrar ${eur(g.jug.length * GF)}</button></div>`).join('') : '<p class="suave">Nadie debe nada.</p>'}<h3>Para el restaurante</h3><p>${come.length ? `En la próxima hora y media acaban ${plural(come.length, 'partida', 'partidas')}, ${come.reduce((s, g) => s + g.jug.length, 0)} personas. La primera, a las ${hhmm(come[0].fin)}.` : 'Nadie acaba en la próxima hora y media.'}</p>` }
  const c = C.caja(t); return `<h2>La caja de hoy</h2><div class="cif"><div><b>${eur(Math.round((c.pista + c.bar) * 100) / 100)}</b><span>cobrado</span></div><div><b>${eur(Math.round(c.debe * 100) / 100)}</b><span>por cobrar</span></div><div><b>${eur(Math.round(c.pista * 100) / 100)}</b><span>en pistas</span></div><div><b>${eur(Math.round(c.bar * 100) / 100)}</b><span>en el bar</span></div></div>
  <h3>Quién debe</h3>${c.deudores.map(([x, d]) => `<div class="fila"><span class="pis debe">${x.pista}</span><span><b>${esc(nom(x))}</b><small>${hhmm(x.ini)} a ${hhmm(x.fin)}</small></span><button class="bot peq debe" data-a="cobrar" data-r="${x.id}" type="button">Cobrar ${eur(Math.round(d * 100) / 100)}</button></div>`).join('') || '<p class="suave">Nadie. Todo cobrado.</p>'}
  <h3>Reservas caídas</h3><p>${C.canceladas ? plural(C.canceladas, 'caída', 'caídas') + ', ' + plural(C.recuperadas, 'recuperada', 'recuperadas') + ' con la lista de espera.' : 'Ninguna.'}</p><div class="acc"><button class="bot pri" data-a="cierre" type="button">Cerrar el día</button></div>`;
}
function dibujaPanel() {
  const n = [...C.chats.values()].reduce((s, c) => s + c.nuevo, 0); html($('#fichas'), [['hoy', 'Ahora'], ['wa', 'WhatsApp'], ['cargas', 'Cargas'], ['caja', 'Caja']].map(([k, v]) => `<button type="button" role="tab" data-f="${k}" aria-selected="${ficha === k}">${v}${k === 'wa' && n ? `<i>${n}</i>` : ''}</button>`).join(''));
  html($('#cuerpo'), ficha === 'wa' ? mensajes() : ficha === 'cargas' ? cargas() : ficha === 'caja' ? cuentas() : sel !== null ? detalle() : hoy());
  let r; if (golf()) { const l = C.campo(t), p = l.reduce((s, c) => s + c.g.jug.length, 0), le = l.filter(c => c.retraso > 9).length; r = `${plural(l.length, 'partida', 'partidas')} en el campo, ${p} jugadores. ${le ? plural(le, 'va', 'van') + ' con más de 9 minutos de retraso.' : l.length ? 'Todas en ritmo.' : ''}` }
  else { const s = C.def.pistas.map(p => C.estado(p.n, t)), j = s.filter(x => x.x).length, li = s.filter(x => x.e === 'libre').length, d = C.caja(t).debe; r = `${j} de ${s.length} pistas jugando${li ? ', ' + plural(li, 'libre', 'libres') : ''}. ${d > .01 ? eur(Math.round(d * 100) / 100) + ' por cobrar.' : 'Todo cobrado.'}` }
  $('#resumen h1').textContent = C.def.nombre; $('#resumen p').textContent = r;
}
$('#fichas').onclick = e => { const b = e.target.closest('[data-f]'); if (b) { ficha = b.dataset.f; chat = null; if (ficha === 'hoy') sel = null; $('#cuerpo').scrollTop = 0; sucio = true } };
$('#cuerpo').onchange = e => { if (e.target.id === 'auto') { C.auto = e.target.checked; sucio = true } };
$('#cuerpo').onclick = e => {
  const b = e.target.closest('button'); if (!b) return; const D = b.dataset, x = !golf() && sel !== null ? C.activa(sel, t) : null, r = D.r && C.res.find(q => q.id === +D.r); sucio = true;
  if (D.p) return elige(+D.p); if (D.chat) { chat = D.chat; return }
  ({
    volver() { elige(null) }, lista() { chat = null }, reservar() { reserva(D.n ? +D.n : null) }, cerrar() { const p = C.pista(sel); p.cerrada = !p.cerrada },
    cobra1() { C.cobrar(x, t, +D.i); aviso('Cobrado', `${x.jug[+D.i]}, ${eur(x.precio / x.jug.length)}.`) }, cobrar() { const q = r || x, d = C.debe(q, t); C.cobrar(q, t); aviso('Cobrado', `${eur(Math.round(d * 100) / 100)}, pista ${q.pista}.`) }, cobrag() { C.grupos.find(g => g.id === +D.g).pago = t; aviso('Cobrado', 'Green fee al día.') },
    bar() { const q = BAR[+D.i], y = x.bar.find(z => z.n === q[0] && (z.pago === null) && z.t <= t); y ? y.q++ : x.bar.push({ n: q[0], p: q[1], q: 1, t, pago: null }) },
    alargar() { x.precio += C.precio(C.pista(sel).tipo, x.ini, 30); x.fin += 30; aviso('Media hora más', `Pista ${sel}, hasta las ${hhmm(x.fin)}.`) }, avisar() { avisaSiguiente(x, r) }, anular() { cae(r) }, acelera() { acelera(C.grupos.find(g => g.id === sel)) }, visto() { visto(C.grupos.find(g => g.id === sel)) },
    responde() { C.escribe(chat, 'cliente', 'Vale, gracias.', t) }, cierre
  })[D.a]?.();
};
function elige(id) {
  sel = id; ficha = 'hoy'; sucio = true; $('#cuerpo').scrollTop = 0; if (id === null) return E.volver();
  if (golf()) { const g = C.grupos.find(x => x.id === id), o = M.part.get(id); if (o) E.ve(o.G.position.x, o.G.position.z, 215); else if (g) E.volver() } else { const p = C.pista(id); E.ve(p.x, p.z, p.tipo === 'padel' ? 52 : 76) }
}

// ---------- ventanas
const D = $('#dlg'), abre = (h, cl = '') => { D.className = cl; D.innerHTML = h; D.onclick = D.onclose = null; if (!D.open) D.showModal() }; D.addEventListener('click', e => { if (e.target === D || e.target.closest('[data-x]')) D.close() });
const horas = (n, dur) => { const o = []; for (let q = Math.ceil(Math.max(t, C.def.abre) / 30) * 30 - (t % 30 < 10 && t % 30 > 0 ? 30 : 0); q + dur <= C.def.cierra; q += 30) if (C.libre(n, Math.max(q, 0), q + dur)) o.push(q); return o };
function reserva(n) {
  if (golf()) return salida(); const P = C.def.pistas.filter(p => !p.cerrada); n ??= P.find(p => C.estado(p.n, t).e === 'libre')?.n ?? P[0].n;
  abre(`<form method="dialog"><h2>Nueva reserva</h2><div class="dos"><label>Pista<select id="r-pista">${P.map(p => `<option value="${p.n}" ${p.n === n ? 'selected' : ''}>${p.n} · ${p.tipo === 'padel' ? 'pádel' : 'tenis'}</option>`).join('')}</select></label><label>Duración<select id="r-dur"><option value="60">1 hora</option><option value="90">1 h 30</option><option value="120">2 horas</option></select></label></div><label>Empieza<select id="r-hora"></select></label><label>A nombre de<input id="r-nom" autocomplete="off" placeholder="Nombre y apellido" maxlength="40"></label><div class="dos"><label>Jugadores<select id="r-jug"><option>2</option><option>4</option></select></label><label>Precio<input id="r-pre" readonly></label></div><p class="error" id="r-err" hidden></p><div class="acc"><button class="bot" data-x type="button">Cancelar</button><button class="bot pri" type="submit">Reservar</button></div></form>`);
  const f = D.querySelector('form'), q = i => D.querySelector('#r-' + i), pinta = () => { const h = horas(+q('pista').value, +q('dur').value), a = q('hora').value; q('hora').innerHTML = h.map(v => `<option value="${v}" ${String(v) === a ? 'selected' : ''}>${hhmm(v)} a ${hhmm(v + +q('dur').value)}</option>`).join('') || '<option value="">Sin huecos hoy</option>'; precio() }, precio = () => { q('pre').value = q('hora').value ? eur(C.precio(C.pista(+q('pista').value).tipo, +q('hora').value, +q('dur').value)) : '' }, tipo = () => { const pa = C.pista(+q('pista').value).tipo === 'padel'; q('dur').value = pa ? 90 : 60; q('jug').value = pa ? 4 : 2; pinta() };
  q('pista').onchange = tipo; q('dur').onchange = pinta; q('hora').onchange = precio; tipo();
  f.onsubmit = e => { e.preventDefault(); const no = q('nom').value.trim(), h = +q('hora').value, er = q('err'); if (!q('hora').value) { er.textContent = 'Esa pista no tiene huecos de esa duración hoy.'; er.hidden = false; return } if (!no) { er.textContent = 'Falta el nombre.'; er.hidden = false; q('nom').focus(); return } const x = apunta(+q('pista').value, h, +q('dur').value, no, +q('jug').value); D.close(); elige(x.pista) };
}
function apunta(pista, ini, dur, no, k) { const x = C.nueva({ pista, ini, fin: ini + dur, jug: [no, ...Array.from({ length: k - 1 }, (_, i) => 'Acompañante ' + (i + 1))] }); manda(no, `Reserva hecha: pista ${pista}, de ${hhmm(ini)} a ${hhmm(ini + dur)}. Total, ${eur(x.precio)}. Te avisamos cuando se quede libre.`); aviso('Reserva hecha', `${no}, pista ${pista} a las ${hhmm(ini)}.`); return x }
function salida() {
  const S = C.salidas().filter(s => s.t > t && s.libres); abre(`<form method="dialog"><h2>Dar una salida</h2><label>Hora<select id="r-hora">${S.map(s => `<option value="${s.t}">${hhmm(s.t)} · ${s.g ? 'se unen a ' + s.g.jug.length : 'vacía'}, ${plural(s.libres, 'plaza', 'plazas')}</option>`).join('')}</select></label><label>A nombre de<input id="r-nom" autocomplete="off" placeholder="Nombre y apellido" maxlength="40"></label><div class="dos"><label>Jugadores<select id="r-jug"></select></label><label>Buggy<select id="r-bug"><option value="">No</option><option value="1">Sí</option></select></label></div><p class="error" id="r-err" hidden></p><div class="acc"><button class="bot" data-x type="button">Cancelar</button><button class="bot pri" type="submit">Dar la salida</button></div></form>`);
  const q = i => D.querySelector('#r-' + i), k = () => { const s = S.find(z => z.t === +q('hora').value); q('jug').innerHTML = Array.from({ length: s?.libres || 0 }, (_, i) => `<option>${i + 1}</option>`).join(''); if (s) q('jug').value = s.libres }; q('hora').onchange = k; k();
  D.querySelector('form').onsubmit = e => { e.preventDefault(); const no = q('nom').value.trim(); if (!no || !q('hora').value) { q('err').textContent = S.length ? 'Falta el nombre.' : 'No quedan salidas hoy.'; q('err').hidden = false; return } sale(+q('hora').value, no, +q('jug').value, !!q('bug').value); D.close() };
}
function sale(h, no, k, bug) { const l = [no, ...Array.from({ length: k - 1 }, (_, i) => 'Acompañante ' + (i + 1))], g = C.grupos.find(x => !x.cancel && x.ini === h); if (g) g.jug.push(...l.map(n => ({ n, h: 20 }))); else C.apuntar(h, l, bug); C.simular(); manda(no, `Salida confirmada: tee del 1 a las ${hhmm(h)}, ${plural(k, 'jugador', 'jugadores')}. Te avisamos 10 minutos antes.`); aviso('Salida dada', `${no}, a las ${hhmm(h)}.`); sucio = true }
function visto(g) { const d = C.donde(g, t); abre(`<form method="dialog"><h2>¿Dónde está la partida de las ${hhmm(g.ini)}?</h2><p class="suave">La recolocamos y se recalculan las de detrás.</p><label>Hoyo<select id="r-h">${HOYOS.map((h, i) => `<option value="${i}" ${i === d.h ? 'selected' : ''}>Hoyo ${h.n}, par ${h.par}</option>`).join('')}</select></label><div class="acc"><button class="bot" data-x type="button">Cancelar</button><button class="bot pri" type="submit">Está ahí</button></div></form>`); D.querySelector('form').onsubmit = e => { e.preventDefault(); const h = +D.querySelector('#r-h').value; for (const k in g.fijo) if (k >= h) delete g.fijo[k]; g.fijo[h] = t - 3; C.simular(); D.close(); sucio = true; aviso('Recolocada', `La partida de las ${hhmm(g.ini)} está en el hoyo ${h + 1}. Acabará a las ${hhmm(g.fin)}.`); setTimeout(() => elige(g.id), 60) } }
function cierre() { const T = C.def.cierra, c = C.caja(T), oc = Array.from({ length: (T - C.def.abre) / 30 }, (_, i) => [C.ocupacion(C.def.abre + i * 30 + 1), C.def.abre + i * 30]), m = oc.reduce((a, b) => b[0] > a[0] ? b : a); abre(`<h2>Así queda el ${C.def.dia.toLowerCase()}</h2><p class="suave">Con lo reservado hasta el cierre, a las ${hhmm(T)}.</p><div class="cif"><div><b>${c.n}</b><span>reservas</span></div><div><b>${eur(Math.round((c.pista + c.bar) * 100) / 100)}</b><span>cobrado</span></div><div><b>${eur(Math.round(c.bar * 100) / 100)}</b><span>del bar</span></div><div><b>${eur(Math.round(c.debe * 100) / 100)}</b><span>por cobrar</span></div></div><p>Lo más lleno, a las ${hhmm(m[1])}: ${m[0]} de ${C.def.pistas.length} pistas.<br>${C.canceladas ? plural(C.canceladas, 'reserva caída', 'reservas caídas') + ', ' + plural(C.recuperadas, 'recuperada', 'recuperadas') + '.' : 'Sin reservas caídas.'}</p><div class="acc"><button class="bot pri" data-x type="button">Seguir</button></div>`) }
$('#jugador').onclick = () => { pide = { tipo: golf() ? 'golf' : C.def.pistas.some(p => p.tipo === 'padel') ? 'padel' : 'tenis', k: golf() ? 2 : 0 }; vistaJugador() };
function vistaJugador() {
  const g = golf(), dos = !g && new Set(C.def.pistas.map(p => p.tipo)).size > 1, dur = pide.tipo === 'padel' ? 90 : 60, l = g ? C.salidas().filter(s => s.t > t && s.libres >= pide.k).slice(0, 12).map(s => [s.t, s.g ? 'con ' + s.g.jug.length + ' más' : 'libre']) : C.huecos(pide.tipo, dur, t).slice(0, 12).map(h => [h.t, eur(C.precio(pide.tipo, h.t, dur)), h.l[0].n]);
  if (pide.ok) { abre(`<div class="cab"><h2>¡Listo, ${esc(pila(pide.nom))}!</h2><p>${esc(C.def.nombre)}</p></div><div class="den"><p>${g ? `Sales del tee del 1 a las <b>${hhmm(pide.h)}</b>.` : `Tienes la <b>pista ${pide.pista}</b> a las <b>${hhmm(pide.h)}</b>.`} Te llega la confirmación por WhatsApp.</p><p class="suave" style="margin-top:8px">El club ya la ve en su pantalla.</p><div class="acc"><button class="bot pri" data-x type="button">Verla en el club</button></div></div>`, 'movil'); if (!g) D.onclose = () => { D.onclose = null; elige(pide.pista) }; return }
  abre(`<div class="cab"><h2>${esc(C.def.nombre)}</h2><p>${g ? 'Reserva tu salida para hoy' : 'Reserva tu pista para hoy'}</p></div><div class="den">${dos ? `<div class="chips">${[['padel', 'Pádel'], ['tenis', 'Tenis']].map(([k, v]) => `<button type="button" data-t="${k}" aria-pressed="${pide.tipo === k}">${v}</button>`).join('')}</div>` : ''}${g ? `<b>¿Cuántos sois?</b><div class="chips">${[1, 2, 3, 4].map(k => `<button type="button" data-k="${k}" aria-pressed="${pide.k === k}">${k}</button>`).join('')}</div>` : ''}<p style="margin-top:16px"><b>${g ? 'Salidas libres' : dur === 90 ? 'Hora y media de pádel' : 'Una hora de tenis'}</b></p><div class="chips">${l.map(([h, s, p]) => `<button type="button" data-h="${h}" data-pi="${p ?? ''}" aria-pressed="${pide.h === h}">${hhmm(h)}<small>${s}</small></button>`).join('') || '<span class="suave">Hoy ya no queda nada.</span>'}</div><label>Tu nombre<input id="j-nom" autocomplete="off" maxlength="40" placeholder="Nombre y apellido" value="${esc(pide.nom || '')}"></label><p class="error" id="j-err" hidden></p><div class="acc"><button class="bot" data-x type="button">Cerrar</button><button class="bot pri" data-ok type="button">Reservar</button></div></div>`, 'movil');
  D.onclick = e => { const b = e.target.closest('button'); if (!b) return; const n = D.querySelector('#j-nom'); if (n) pide.nom = n.value.trim(); if (b.dataset.t) { pide.tipo = b.dataset.t; pide.h = null } else if (b.dataset.k) { pide.k = +b.dataset.k; pide.h = null } else if (b.dataset.h) { pide.h = +b.dataset.h; pide.pista = +b.dataset.pi } else if ('ok' in b.dataset) { const er = D.querySelector('#j-err'); if (!pide.h || !pide.nom) { er.textContent = pide.h ? 'Falta tu nombre.' : 'Elige una hora.'; er.hidden = false; return } if (g) sale(pide.h, pide.nom, pide.k); else apunta(pide.pista, pide.h, dur, pide.nom, pide.tipo === 'padel' ? 4 : 2); pide.ok = true } else return; const y = D.scrollTop; vistaJugador(); D.scrollTop = y };
  
}

// ---------- la línea del día
const sv = $('#graf svg'), mv = $('#mover');
function linea() {
  const w = sv.clientWidth, h = sv.clientHeight, a = C.def.abre - 30, b = C.def.cierra + 30, N = golf() ? 20 : C.def.pistas.length, X = q => (q - a) / (b - a) * w, B = h - 20, Y = v => B - v / N * (B - 6); if (!w) return;
  let mx = 0, p = ''; for (let q = a; q <= b; q += 10) { const v = C.ocupacion(q); mx = Math.max(mx, v); p += (p ? 'L' : 'M') + X(q).toFixed(1) + ' ' + Y(Math.min(N, v)).toFixed(1) }
  let n = ''; for (let q = a; q <= b; q += 10) { let v; if (golf()) { v = 0; for (let k = 0; k < 27; k++) { const s = q - k * 10; if (s >= C.def.abre && s <= C.def.ultima) v += demanda('golf', C.diaN, s / 60) * .82 } } else v = q < C.def.abre || q > C.def.cierra ? 0 : demanda('raqueta', C.diaN, q / 60) * N * .92; n += (n ? 'L' : 'M') + X(q).toFixed(1) + ' ' + Y(Math.min(N, v)).toFixed(1) }
  const pas = w < 520 ? 180 : 60, H = []; for (let q = Math.ceil(a / pas) * pas; q <= b; q += pas) H.push(`<text x="${X(q)}" y="${h - 2}" text-anchor="middle">${q / 60}</text>`);
  html(sv, `<defs><linearGradient id="lg" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--ac)" stop-opacity=".55"/><stop offset="1" stop-color="var(--ac)" stop-opacity=".12"/></linearGradient></defs><path d="${p}L${w} ${B}L0 ${B}Z" fill="url(#lg)"/><path d="${p}" fill="none" stroke="var(--ac)" stroke-width="2.2"/><path d="${n}" fill="none" stroke="var(--gris)" stroke-width="1.6" stroke-dasharray="4 5"/>${H.join('')}<g id="aguja"><line y1="0" y2="${B}" stroke="var(--tin)" stroke-width="2.5"/><circle cy="0" r="7" fill="var(--tin)"/></g>`);
  mv.min = a; mv.max = b; aguja();
}
const aguja = () => { const g = sv.querySelector('#aguja'); if (g) g.setAttribute('transform', `translate(${(t - mv.min) / (mv.max - mv.min) * sv.clientWidth} 0)`) };
mv.oninput = () => { t = +mv.value; sucio = true; ultMin = Math.floor(t) };

// ---------- rótulos sobre la escena
const R = $('#rotulos'), rot = new Map(), aux = V(0, 0, 0);
function rotula() {
  const vis = new Set(), puestos = [], pon = (k, tag, cl, h, v, f, s) => { vis.add(k); let e = rot.get(k); if (!e) { e = document.createElement(tag); if (tag === 'button') { e.type = 'button'; e.onclick = f } R.append(e); rot.set(k, e) } if (e._c !== cl) e.className = e._c = cl; html(e, h); let [x, y, z] = E.proy(v, aux); if (tag === 'button' && golf() && innerWidth > 860) { for (let i = 0; i < 4; i++) { const c = puestos.find(p => Math.abs(p[0] - x) < 62 && Math.abs(p[1] - y) < 25); if (!c) break; y = c[1] - 26 } puestos.push([x, y]) } e.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-100%)`; e.style.zIndex = s ? 5 : tag === 'button' ? 2 : 1; e.style.visibility = z > 1 ? 'hidden' : '' };
  if (golf()) {
    const l = E.dist < 1700; if (l) EJE.forEach((e, i) => pon('h' + i, 'span', '', String(i + 1), V(e[48][0] - 500, alto(...e[48]) + 14, e[48][1] - 310)));
    for (const [id, o] of M.part) { const c = o.c, S = sel === id; pon('p' + id, 'button', 'g ' + c.e + (S ? ' sel' : ''), `<b></b>${c.d.fase === 'putt' ? 'Sale ' + hhmm(c.g.s[0]) : hhmm(c.g.ini)}${S && c.d.h !== undefined ? ' · hoyo ' + (c.d.h + 1) : ''}`, aux2.copy(o.G.position).setY(o.G.position.y + lim(E.dist / 128, 1.5, 8) * 2.2), () => elige(id), S) }
  } else for (const o of M.pistas) { const s = o.s; if (!s) continue; pon('c' + o.p.n, 'button', s.e + (sel === o.p.n ? ' sel' : ''), `<b>${o.p.n}</b>${s.txt}`, aux2.set(o.p.x, o.alto, o.p.z - (o.pad ? 10 : 17)), () => elige(o.p.n), sel === o.p.n) }
  for (const [k, e] of rot) if (!vis.has(k)) { e.remove(); rot.delete(k) }
}
const aux2 = V(0, 0, 0);
E.toca = v => { const h = E.rayo(v).intersectObjects(M.hits, false)[0]; if (h) elige(h.object.userData.pista ?? h.object.userData.partida); else if (sel !== null) elige(null) };
E.encima = v => { if (v.pointerType === 'mouse') E.lienzo.style.cursor = E.rayo(v).intersectObjects(M.hits, false).length ? 'pointer' : '' };
$('#camara').onclick = e => { const c = e.target.closest('button')?.dataset.c; ({ foto() { quiero = !quiero; vista() }, arriba() { E.arriba() }, izq() { E.gira(-.5) }, der() { E.gira(.5) }, mas() { E.zum(.75) }, menos() { E.zum(1.33) }, volver() { elige(null) } })[c]?.() };
const ico = () => { $('#ritmo').innerHTML = vel ? '<svg viewBox="0 0 16 16"><path d="M3 2h4v12H3zM9 2h4v12H9z"/></svg>' : '<svg viewBox="0 0 16 16"><path d="M4 1.5v13l10-6.5z"/></svg>' }; $('#ritmo').onclick = () => { vel = vel ? 0 : 1; ico() };
addEventListener('keydown', e => { if (e.key === 'Escape' && !D.open && sel !== null) elige(null) });

// ---------- arranque y bucle
function margenes() { const m = innerWidth <= 860, a = document.body.clientHeight; E.margen = m ? { i: 0, d: 0, a: 176, b: innerHeight * .34 + 104 } : { i: 0, d: $('#panel').offsetWidth + 16, a: golf() ? 86 : 104, b: 148 } }
let quiero = true, turno = 0;
async function vista() {      // foto real si la hay; si no, el 3D
  const id = C.def.id, n = ++turno, tex = quiero ? await E.cargaFoto(id) : null; if (n !== turno) return; E.ponFoto(id, tex); E.talla(); document.body.classList.toggle('foto', E.foto); $('#camara [data-c=foto]').textContent = E.foto ? 'Verlo en 3D' : 'Ver la foto'; $('#carga').classList.add('ya'); if (sel !== null) elige(sel); sucio = true;
}
function cambia(id) {
  if (!CLUBES[id]) id = 'padel'; if (C) C.t = t; C = clubes[id] ||= new Club(CLUBES[id]); t = C.t ?? C.def.t0; sel = null; chat = null; ficha = 'hoy'; ultMin = Math.floor(t); rot.forEach(e => e.remove()); rot.clear(); $('#avisos').innerHTML = '';
  M = golf() ? mundoGolf(C) : mundoPistas(C); margenes(); E.w = 0; E.talla(); E.pon(M); E.hora(t); M.luz(E.noche);
  $('#clubes').innerHTML = Object.values(CLUBES).map(c => `<button type="button" data-id="${c.id}" aria-current="${c.id === id}">${c.pestana}</button>`).join(''); sucio = true; $('#carga').classList.remove('ya'); vista();
}
$('#clubes').onclick = e => { const b = e.target.closest('[data-id]'); if (b && b.dataset.id !== C.def.id) { location.hash = b.dataset.id } };
addEventListener('hashchange', () => cambia(location.hash.slice(1))); addEventListener('resize', () => { margenes(); sucio = true });
let ant = 0, tUI = 0;
function paso(ms) {
  requestAnimationFrame(paso); const dt = Math.min(.05, (ms - ant) / 1000 || .016); ant = ms; E.talla();
  if (vel && !D.open) { t = Math.min(C.def.cierra + 30, t + dt / 4); const m = Math.floor(t); if (m !== ultMin) { ultMin = m; minuto(); sucio = true } }
  E.hora(t); document.body.classList.toggle('noche', E.noche > .55); M.al(dt, ms / 1000, t, sel, E.dist); if (golf() && sel !== null && M.part.has(sel)) { const p = M.part.get(sel).G.position; if (!E.lienzo.matches(':active')) E.sigue(p, .02) }
  E.pinta(dt); rotula(); $('#reloj').textContent = hhmm(Math.floor(t)); aguja(); mv.value = t;
  if (sucio && ms - tUI > 120) { sucio = false; tUI = ms; $('#dia').textContent = C.def.dia; dibujaPanel(); linea() }
}
ico(); cambia(location.hash.slice(1)); globalThis.__clubes = { get C() { return C }, E, get t() { return t }, set t(v) { t = v; sucio = true }, elige, get M() { return M }, para() { vel = 0; ico() } };
requestAnimationFrame(ms => { ant = ms; paso(ms) });
