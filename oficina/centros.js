// Centros de mando por departamento, dentro de Proyectos (D-064). Solo enseña datos reales de la base de la oficina.
// Comercial tiene además Redes (calendario de piezas), YouTube y Estadísticas. El modelo es el centro de control de Banderín.
(function () {
"use strict";
window.Centros = function (X) {
  var S = X.S, esc = X.esc, q = X.q, wk = 0, mes = 0, vista = 'semana', busca = '', abierto = 0;
  var DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo'], MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  var EST = { planificada: 'Planificada', produccion: 'Montándose', lista: 'Lista para subir', programada: 'Programada', publicada: 'Publicada', descartada: 'Descartada' };
  var BASE = [['inicio', 'Inicio'], ['trabajo', 'Trabajo'], ['equipo', 'Equipo'], ['archivos', 'Archivos'], ['decisiones', 'Decisiones']];
  var COM = [['inicio', 'Inicio'], ['redes', 'Redes'], ['youtube', 'YouTube'], ['estadisticas', 'Estadísticas'], ['trabajo', 'Trabajo'], ['equipo', 'Equipo'], ['archivos', 'Archivos'], ['decisiones', 'Decisiones']];
  // Palabras de DECISIONS.md que tocan a cada departamento, para enseñar solo las suyas.
  var DECW = { dir: /plan|ceo|socios|oficina|prioridad/i, com: /marca|comercial|client|precio|web|oferta|prospec|nombre|instagram|servicios/i, pro: /proceso|siniestro|flujo|autonom/i, ing: /base de datos|motor|api|postgres|código|stack|despliegue|técnic/i, cal: /calidad|segurid|legal|rgpd|permiso|examen/i, adm: /factura|precio|coste|contab|financ|verifactu|sepa|proveedor/i, sect: /sector|seguros|clínica|taller|reformas|hostel|aloja|concesion/i };
  var list = function (c) { return Object.keys(S[c] || {}).map(function (id) { return Object.assign({ id: id }, S[c][id]) }).filter(function (x) { return !x.deleted }) };
  var url = function (u) { u = String(u || ''); return /^https:\/\//.test(u) || /^\/_blob\//.test(u) ? u : '' };
  var ymd = function (d) { return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0') };
  var pd = function (s) { var p = String(s).split('-').map(Number); return new Date(p[0], (p[1] || 1) - 1, p[2] || 1) };
  var lunes = function (o) { var d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() - (d.getDay() + 6) % 7 + 7 * o); return d };
  var num = function (n) { return typeof n === 'number' ? Math.round(n).toLocaleString('es-ES') : esc(n == null ? '—' : n) };
  var may = function (s) { return s.charAt(0).toUpperCase() + s.slice(1) };
  var largo = function (p) { var d = pd(p.fecha); return may(DIAS[(d.getDay() + 6) % 7]) + ' ' + d.getDate() + ' de ' + MESES[d.getMonth()] + (p.hora ? ', a las ' + p.hora : '') };
  var falta = function (p) { var n = Math.round((pd(p.fecha) - new Date(new Date().toDateString())) / 864e5); return n === 0 ? 'hoy' : n === 1 ? 'mañana' : n > 1 ? 'en ' + n + ' días' : n === -1 ? 'ayer' : 'hace ' + (-n) + ' días' };
  var piezas = function () { return list('piezas').filter(function (p) { return p.fecha && p.estado !== 'descartada' }) };
  var orden = function (a, b) { return (a.fecha + (a.hora || '')).localeCompare(b.fecha + (b.hora || '')) };
  var proximas = function () { var h = ymd(new Date()); return piezas().filter(function (p) { return p.fecha >= h && p.estado !== 'publicada' }).sort(orden) };
  var st = function (e) { return '<span class="ce-st es-' + esc(e) + '"><i></i>' + esc(EST[e] || e) + '</span>' };
  var agentes = function (d) { return X.A.filter(function (a) { return a.dep === d && X.asignable(a.id) }) };
  var tareas = function (d) { return Object.values(S.tasks).filter(function (t) { var a = t.agent && X.ag(t.agent); return !t.piece && ((a && a.dep === d) || (!a && t.dep === d)) }) };
  var vacio = function (t, s, b) { return '<div class="ce-vac"><b>' + t + '</b><p>' + s + '</p>' + (b || '') + '</div>' };
  var sec = function (t, s, h, r) { return '<section class="ce-s"><header><div><h3>' + t + '</h3>' + (s ? '<p>' + s + '</p>' : '') + '</div>' + (r || '') + '</header>' + h + '</section>' };

  // ---------- Tarjetas de los centros en Proyectos ----------
  function resumen(d) {
    if (d === 'com') { var n = proximas()[0]; if (n) return 'Próxima pieza: «' + esc(X.clipT(n.titulo, 44)) + '», ' + falta(n) }
    var T = tareas(d), m = T.filter(X.enCurso).length, par = T.filter(X.parado).length, h = T.filter(function (t) { return t.status === 'hecha' }).length;
    return m ? X.plural(m, 'trabajo en marcha', 'trabajos en marcha') : par ? X.plural(par, 'trabajo parado', 'trabajos parados') : h ? X.plural(h, 'trabajo entregado', 'trabajos entregados') : 'Sin trabajo todavía';
  }
  function tarjetas() {
    return '<p class="sec" style="margin-top:0">Centros de mando</p><div class="ce-g">' + X.DEP.map(function (d) {
      var A = agentes(d.id);
      return '<button type="button" class="ce-c" data-ce="' + d.id + '" style="--c:' + d.c + '"><span class="ca">' + A.slice(0, 5).map(function (a) { return X.cara(a.id, 34) }).join('') + (A.length > 5 ? '<em>+' + (A.length - 5) + '</em>' : '') + '</span><b>' + esc(d.n) + '</b><small>' + resumen(d.id) + '</small></button>' }).join('') + '</div>';
  }

  // ---------- Página de un centro ----------
  function abrir(dep, s) {
    var d = X.DEP.find(function (x) { return x.id === dep }), menu = dep === 'com' ? COM : BASE; if (!d) return X.openProjects();
    if (!menu.some(function (m) { return m[0] === s })) s = 'inicio';
    if (s === 'redes' && !abierto) { abierto = 1; var n0 = proximas()[0]; if (n0 && pd(n0.fecha) >= lunes(1)) wk = Math.floor((pd(n0.fecha) - lunes(0) + 36e5) / 6048e5) }
    var draw = function () {
      var f = q('full'), viejo = f.querySelector('.ce-b'), y = viejo && viejo.dataset.k === dep + s ? viejo.scrollTop : 0, foco = document.activeElement && document.activeElement.id === 'ceQ';
      f.innerHTML = '<div class="dh"><button class="btn sm" type="button" id="ceBack">Proyectos</button><div><h2>' + esc(d.n) + '</h2><small>' + esc(d.d) + '</small></div><div class="spacer"></div><button class="btn x" type="button" id="cx">Cerrar</button></div>' +
        '<nav class="ce-m" aria-label="Secciones de ' + esc(d.n) + '">' + menu.map(function (m) { return '<button type="button" data-cs="' + m[0] + '"' + (m[0] === s ? ' aria-current="page"' : '') + '>' + m[1] + '</button>' }).join('') + '</nav>' +
        '<div class="ce-b" data-k="' + dep + s + '" style="--c:' + d.c + '">' + ({ inicio: vInicio, redes: vRedes, youtube: vYT, estadisticas: vEst, trabajo: vTrabajo, equipo: vEquipo, archivos: vArch, decisiones: vDec })[s](d) + '</div>';
      var b = f.querySelector('.ce-b'); b.scrollTop = y;
      var on = f.querySelector('.ce-m [aria-current]'); if (on && on.parentNode.scrollWidth > on.parentNode.clientWidth) on.parentNode.scrollLeft = on.offsetLeft - 24;
      q('ceBack').onclick = X.openProjects;
      f.querySelectorAll('[data-cs]').forEach(function (n) { n.onclick = function () { abrir(dep, n.dataset.cs) } });
      f.querySelectorAll('[data-pz]').forEach(function (n) { n.onclick = function () { pieza(n.dataset.pz) } });
      f.querySelectorAll('[data-t]').forEach(function (n) { n.onclick = function () { X.openTask(n.dataset.t) } });
      f.querySelectorAll('[data-ag]').forEach(function (n) { n.onclick = function () { X.openAgent(n.dataset.ag) } });
      f.querySelectorAll('[data-pj]').forEach(function (n) { n.onclick = function () { X.openProject(n.dataset.pj) } });
      f.querySelectorAll('[data-wk]').forEach(function (n) { n.onclick = function () { var k = +n.dataset.wk; if (vista === 'mes') mes = k ? mes + k : 0; else wk = k ? wk + k : 0; draw() } });
      f.querySelectorAll('[data-vi]').forEach(function (n) { n.onclick = function () { vista = n.dataset.vi; draw() } });
      f.querySelectorAll('[data-dd]').forEach(function (n) { n.onclick = function () { X.openDecisions(n.dataset.dd) } });
      var W = f.querySelector('.ce-w'); if (W && W.scrollWidth > W.clientWidth) { var H = W.querySelector('.hoy') || W.querySelector('.d:not(.nil)'); if (H) W.scrollLeft = H.offsetLeft - W.offsetLeft - 16 }
      if (q('ceQ')) { q('ceQ').oninput = function () { busca = this.value; draw() }; if (foco) { q('ceQ').focus(); q('ceQ').setSelectionRange(busca.length, busca.length) } }
      if (q('ceForm')) q('ceForm').onsubmit = function (e) { e.preventDefault(); var v = q('ceTxt').value.trim(); if (!v) return; q('ceTxt').value = ''; X.addTask(v, { dep: dep }); X.toast('Encargado. Lo verás en Trabajo.') };
      X.bindDv(f);
    };
    X.openFull('', draw); draw(); X.setNav('bProj');
  }
  var pedir = function (ph) { return '<form class="ce-p" id="ceForm"><input id="ceTxt" type="text" autocomplete="off" placeholder="' + esc(ph) + '" aria-label="Encargo"><button class="btn p" type="submit">Encargar</button></form>' };
  var filaT = function (t) { return '<button type="button" data-t="' + esc(t.id) + '">' + X.cara(t.agent || 'ceo', 36) + '<span class="x1"><b>' + esc(X.clipT(t.title || t.text, 120)) + '</b><small>' + esc(t.agent ? X.firma(X.ag(t.agent)) : 'El CEO lo está leyendo') + '</small></span><span class="x2">' + (t.status === 'hecha' ? esc(X.dia(t.done || t.created)) : X.pill(t.status)) + '</span></button>' };
  var recientes = function (T) { return T.filter(function (t) { return t.status === 'hecha' }).sort(function (a, b) { return String(b.done || b.created).localeCompare(String(a.done || a.created)) }) };

  function vInicio(d) {
    var T = tareas(d.id), ab = T.filter(X.enCurso), pa = T.filter(X.parado), es = T.filter(function (t) { return /^(aprob|preg)$/.test(t.status) }), h = recientes(T).slice(0, 6), o = '';
    o += pedir(d.id === 'com' ? 'Pide algo a Comercial: tres reels para la semana que viene…' : 'Pide algo a ' + d.n + '…');
    if (d.id === 'com') { var P = proximas(), n = P[0];
      if (n) o += sec('Lo próximo que sale', '', '<div class="ce-n"><button type="button" class="ce-xpt" data-pz="' + esc(n.id) + '" aria-label="Ver ' + esc(n.titulo) + '">' + portada(n) + '</button><div>' + st(n.estado) + '<h4>' + esc(n.titulo) + '</h4><p>' + esc(largo(n)) + ' · ' + falta(n) + '</p><button class="btn p" type="button" data-pz="' + esc(n.id) + '">Ver y descargar</button>' + (P.length > 1 ? '<div class="fil">' + P.slice(1, 5).map(filaP).join('') + '</div>' : '') + '</div></div>', '<button class="btn sm" type="button" data-cs="redes">Abrir el calendario</button>') }
    if (es.length) o += sec('Te esperan', '', '<div class="fil">' + es.map(filaT).join('') + '</div>');
    if (pa.length) o += sec('Parados', '', '<div class="fil">' + pa.slice(0, 6).map(filaT).join('') + '</div>');
    o += '<div class="ce-2">' + sec('En marcha', '', ab.length ? '<div class="fil">' + ab.slice(0, 6).map(filaT).join('') + '</div>' : '<p class="nada">Nadie está trabajando ahora en este departamento.</p>') + sec('Últimas entregas', '', h.length ? '<div class="fil">' + h.map(filaT).join('') + '</div>' : '<p class="nada">Todavía no hay entregas.</p>') + '</div>';
    return o;
  }
  function vTrabajo(d) {
    var T = tareas(d.id), g = function (n, re) { var L = T.filter(typeof re === 'function' ? re : function (t) { return re.test(t.status) }).sort(function (a, b) { return String(b.done || b.created).localeCompare(String(a.done || a.created)) }); return L.length ? sec(n + ' <small>' + L.length + '</small>', '', '<div class="fil">' + L.map(filaT).join('') + '</div>') : '' };
    var P = X.projList().filter(function (p) { return Object.values(S.tasks).some(function (t) { var a = t.agent && X.ag(t.agent); return t.project === p.id && a && a.dep === d.id }) });
    return pedir('Encarga algo a ' + d.n + '…') + (T.length ? g('Te esperan', /^(aprob|preg)$/) + g('Parados', X.parado) + g('En marcha', X.enCurso) + g('Con fecha', /^prog$/) + g('Hecho', /^hecha$/) : vacio('Este departamento todavía no ha hecho nada.', 'Escribe arriba lo que necesitas y se pone con ello.')) +
      (P.length ? sec('Proyectos en los que trabaja', '', '<div class="fil">' + P.map(function (p) { return '<button type="button" data-pj="' + esc(p.id) + '"><span class="x1"><b>' + esc(p.name) + '</b><small>' + esc(X.clipT(p.objective, 110)) + '</small></span></button>' }).join('') + '</div>') : '');
  }
  function vEquipo(d) {
    return sec(X.plural(agentes(d.id).length, 'agente', 'agentes'), 'Pulsa en alguien para hablar con él o encargarle algo.', '<div class="ce-eq">' + agentes(d.id).map(function (a) { var t = X.curTask(a.id), h = recientes(tareas(d.id)).filter(function (x) { return x.agent === a.id });
      return '<button type="button" data-ag="' + esc(a.id) + '">' + X.retrato(a) + '<span><b>' + esc(a.p || a.n) + '</b><small>' + esc(X.puesto(a)) + '</small><em>' + (t ? esc(t.label) : h[0] ? 'Lo último: ' + esc(X.clipT(h[0].title, 50)) : 'Libre') + '</em></span></button>' }).join('') + '</div>');
  }
  function ficheros(d) {
    var F = [];
    X.series().forEach(function (v) { var a = X.ag(v.agent); if (a && a.dep === d.id) F.push({ n: v.title, t: X.tipoDv(v), f: v.created, a: 'data-dv=\"' + esc(v.id) + '"' }) });
    tareas(d.id).forEach(function (t) { if (t.status === 'hecha' && t.result && !t.deliv) F.push({ n: t.title, t: 'Texto', f: t.done || t.created, a: 'data-t=\"' + esc(t.id) + '"' }) });
    if (d.id === 'com') list('piezas').forEach(function (p) { if (url(p.video) || url(p.portada)) F.push({ n: p.titulo, t: p.formato || 'Pieza', f: p.fecha, a: 'data-pz="' + esc(p.id) + '"' }) });
    list('archivo').forEach(function (x) { if ((x.dep || 'com') === d.id && url(x.url)) F.push({ n: x.nombre, t: x.tipo || 'Documento', f: x.fecha, u: url(x.url) }) });
    return F.sort(function (a, b) { return String(b.f).localeCompare(String(a.f)) });
  }
  // El archivo se ordena por clase: primero lo construido, luego los documentos y al final los textos sueltos.
  var CLASES = [[/automatiz|programa|aplicaci|herramienta|web/i, 'Automatizaciones y programas'], [/reel|v[ií]deo|carrusel|imagen/i, 'Vídeos e imágenes'], [/hoja|excel/i, 'Excel'], [/presentaci/i, 'Presentaciones'], [/diagrama/i, 'Diagramas'], [/^texto$/i, 'Textos'], [/./, 'Documentos']];
  function grupos(L) { var G = {}; L.forEach(function (x) { for (var i = 0; i < CLASES.length; i++) if (CLASES[i][0].test(x.t || 'Documento')) { (G[i] = G[i] || []).push(x); return } }); return [0, 2, 6, 3, 4, 1, 5].filter(function (i) { return G[i] }).map(function (i) { return [CLASES[i][1], G[i]] }) }
  function vArch(d) {
    var F = ficheros(d), n = X.norm(busca), L = F.filter(function (x) { return !n || X.norm(x.n + ' ' + x.t).indexOf(n) >= 0 });
    if (!F.length) return vacio('El archivo está vacío.', 'Aquí se guarda todo lo que entregue este departamento: documentos, tablas, vídeos y textos.');
    return '<input class="ce-q" id="ceQ" type="search" placeholder="Buscar en el archivo" aria-label="Buscar en el archivo" value="' + esc(busca) + '">' + (L.length ? grupos(L).map(function (G) { return sec(G[0], '', '<div class="fil ce-f">' + G[1].map(function (x) { var i = '<span class="x1"><b>' + esc(x.n) + '</b><small>' + esc(x.t) + '</small></span><span class="x2">' + esc(X.dia(x.f)) + '</span>'; return x.u ? '<a href="' + esc(x.u) + '" target="_blank" rel="noopener">' + i + '</a>' : '<button type="button" ' + x.a + '>' + i + '</button>' }).join('') + '</div>') }).join('') : '<p class="nada">Nada con «' + esc(busca) + '».</p>');
  }
  function vDec(d) {
    var es = tareas(d.id).filter(function (t) { return /^(aprob|preg)$/.test(t.status) }), H = list('esperan').filter(function (x) { return (x.dep || 'com') === d.id && x.estado !== 'hecha' }), D = X.decAll().filter(function (x) { return DECW[d.id].test(x.t) }).sort(function (a, b) { return String(b.id).localeCompare(String(a.id), 'es', { numeric: true }) });
    var o = sec('Te esperan', 'Lo que solo podéis hacer vosotros.', es.length || H.length ? '<div class="fil">' + H.map(function (x) { return '<div><span class="x1"><b>' + esc(x.titulo) + '</b><small>' + esc(x.detalle || '') + '</small></span>' + (url(x.enlace) ? '<a class="btn sm" href="' + esc(url(x.enlace)) + '" target="_blank" rel="noopener">Abrir</a>' : '') + '<button class="btn sm g" type="button" data-eh="' + esc(x.id) + '">Hecho</button></div>' }).join('') + es.map(filaT).join('') + '</div>' : '<p class="nada">Nada pendiente.</p>');
    return o + (D.length ? sec('Decisiones que le afectan <small>' + D.length + '</small>', '', '<div class="fil">' + D.map(function (x) { return '<button type="button" data-dd="' + esc(x.id) + '"><span class="x1"><b>' + esc(x.t) + '</b><small>' + esc(/^\s*- /.test(x.decision) ? '' : X.clipT(String(x.decision).replace(/\*\*/g, ''), 150)) + '</small></span><span class="x2">' + esc(x.src === 'repo' ? x.id : 'Propuesta') + '</span></button>' }).join('') + '</div>') : '');
  }
  document.addEventListener('click', function (e) { var b = e.target.closest && e.target.closest('[data-eh]'); if (!b) return; var x = S.esperan[b.dataset.eh]; if (x) { X.put('esperan', b.dataset.eh, Object.assign({}, x, { estado: 'hecha', hecho: new Date().toISOString() })); X.toast('Apuntado como hecho') } });

  // ---------- Redes ----------
  function portada(p) { return url(p.portada) ? '<img src="' + esc(url(p.portada)) + '" alt="" loading="lazy">' + (url(p.video) ? '<i class="ce-xpl"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg></i>' : '') : '<span class="ce-xsp">' + esc(p.formato || 'Pieza') + '</span>' }
  var filaP = function (p) { return '<button type="button" data-pz="' + esc(p.id) + '"><span class="ce-xmi">' + portada(p) + '</span><span class="x1"><b>' + esc(p.titulo) + '</b><small>' + esc(largo(p)) + '</small></span><span class="x2">' + st(p.estado) + '</span></button>' };
  function vRedes() {
    var P = piezas().sort(orden), hoy = ymd(new Date()), N = proximas(), h = '', lab;
    if (!P.length) return vacio('El calendario está vacío.', 'Pide los reels de la semana desde Inicio y aparecerán aquí con su vídeo, su texto y su hora.');
    if (vista === 'semana') {
      var m0 = lunes(wk), m6 = new Date(m0); m6.setDate(m6.getDate() + 6);
      lab = (wk === 0 ? 'Esta semana' : wk === 1 ? 'La semana que viene' : wk === -1 ? 'La semana pasada' : 'Semana') + ' <small>' + m0.getDate() + (m0.getMonth() !== m6.getMonth() ? ' ' + MESES[m0.getMonth()].slice(0, 3) : '') + ' a ' + m6.getDate() + ' ' + MESES[m6.getMonth()].slice(0, 3) + '</small>';
      h = '<div class="ce-w">' + DIAS.map(function (n, i) { var x = new Date(m0); x.setDate(x.getDate() + i); var k = ymd(x), L = P.filter(function (p) { return p.fecha === k });
        return '<div class="d' + (k === hoy ? ' hoy' : '') + (k < hoy ? ' pas' : '') + (L.length ? '' : ' nil') + '"><div class="n"><b>' + x.getDate() + '</b>' + n + '</div>' + L.map(function (p) { return '<button type="button" class="ce-xpz" data-pz="' + esc(p.id) + '"><span class="ce-xpt">' + portada(p) + '</span><span class="tx">' + st(p.estado) + '<b>' + esc(p.titulo) + '</b><small>' + esc(p.formato || '') + '</small>' + (p.hora ? '<strong>' + (p.estado === 'publicada' ? '' : 'Subir a las ') + esc(p.hora) + '</strong>' : '') + '</span></button>' }).join('') + '</div>' }).join('') + '</div>';
      var sm = P.filter(function (p) { var f = pd(p.fecha); return f >= m0 && f <= m6 });
      h += '<div class="ce-pi">' + [['planificada', 'Planificadas'], ['produccion', 'Montándose'], ['lista', 'Listas para subir'], ['programada', 'Programadas'], ['publicada', 'Publicadas']].filter(function (x) { return x[0] !== 'programada' || sm.some(function (p) { return p.estado === 'programada' }) }).map(function (x) { return '<div><b>' + sm.filter(function (p) { return p.estado === x[0] }).length + '</b><span>' + x[1] + '</span></div>' }).join('') + '</div>';
    } else {
      var a = new Date(); a = new Date(a.getFullYear(), a.getMonth() + mes, 1); var ini = new Date(a); ini.setDate(1 - (a.getDay() + 6) % 7); lab = may(MESES[a.getMonth()]) + ' <small>' + a.getFullYear() + '</small>';
      var fin = new Date(a.getFullYear(), a.getMonth() + 1, 0), sem = Math.ceil(((a.getDay() + 6) % 7 + fin.getDate()) / 7);
      h = '<div class="ce-me"><div class="h">' + DIAS.map(function (n) { return '<span>' + n.slice(0, 3) + '</span>' }).join('') + '</div>'; for (var i = 0; i < sem * 7; i++) { var x = new Date(ini); x.setDate(x.getDate() + i); var k = ymd(x), L = P.filter(function (p) { return p.fecha === k });
        h += '<div class="d' + (k === hoy ? ' hoy' : '') + (x.getMonth() !== a.getMonth() ? ' ot' : '') + '"><em>' + x.getDate() + '</em>' + L.map(function (p) { return '<button type="button" data-pz="' + esc(p.id) + '" title="' + esc(p.titulo) + '"><span class="ce-xmi">' + portada(p) + '</span><span>' + (p.hora ? '<strong>' + esc(p.hora) + '</strong> ' : '') + esc(p.titulo) + '</span></button>' }).join('') + '</div>' } h += '</div>';
    }
    var o = '<div class="ce-bar"><h3>' + lab + '</h3><div class="seg"><button type="button" data-vi="semana" aria-pressed="' + (vista === 'semana') + '">Semana</button><button type="button" data-vi="mes" aria-pressed="' + (vista === 'mes') + '">Mes</button></div><div class="ce-fl"><button class="btn sm" type="button" data-wk="-1" aria-label="Anterior">←</button><button class="btn sm" type="button" data-wk="0">Hoy</button><button class="btn sm" type="button" data-wk="1" aria-label="Siguiente">→</button></div></div>' + h;
    o += sec('Agenda de publicación', N.length ? 'Qué toca subir, qué día y a qué hora. Pulsa una pieza para ver el vídeo, copiar el texto y descargarla.' : '', N.length ? '<div class="fil ce-ag">' + N.map(filaP).join('') + '</div>' : '<p class="nada">No queda nada por subir. Pide las piezas de la próxima semana desde Inicio.</p>');
    var V = P.filter(function (p) { return !N.some(function (n) { return n.id === p.id }) }).reverse(); if (V.length) o += sec('Anteriores <small>' + V.length + '</small>', '', '<div class="fil ce-ag">' + V.map(filaP).join('') + '</div>');
    return o;
  }
  async function baja(u, nombre) {
    try { X.toast('Descargando…'); var r = await fetch(u); if (!r.ok) throw 0; var b = await r.blob(); if (S.dl) { await S.dl.save({ filename: nombre, data: b }); return X.toast('Descargado') }
      var o = URL.createObjectURL(b), l = document.createElement('a'); l.href = o; l.download = nombre; document.body.appendChild(l); l.click(); l.remove(); setTimeout(function () { URL.revokeObjectURL(o) }, 2000)
    } catch (e) { if (e && e.code === 'cancelled') return; X.toast('No se ha podido descargar. Prueba con el menú del propio vídeo.') }
  }
  function pieza(id) {
    var p = S.piezas[id]; if (!p) return; var v = url(p.video), c = url(p.portada), base = p.fecha + '-' + X.norm(p.titulo).replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 50), pie = [p.texto, p.hashtags].filter(Boolean).join('\n\n');
    var d = q('ceD'), cierra = function () { d.close() };
    if (!d) { d = document.createElement('dialog'); d.id = 'ceD'; document.body.appendChild(d); d.addEventListener('close', function () { document.body.appendChild(q('toast')); d.innerHTML = '' }); d.addEventListener('click', function (e) { if (e.target === d) d.close() }); d.addEventListener('keydown', function (e) { e.stopPropagation() }) }
    else if (q('toast').parentNode === d) document.body.appendChild(q('toast'));
    d.innerHTML = '<div class="ce-d"><div class="vi">' + (v ? '<video src="' + esc(v) + '"' + (c ? ' poster="' + esc(c) + '"' : '') + ' controls playsinline preload="metadata"></video>' : c ? '<img src="' + esc(c) + '" alt="Portada de la pieza">' : '<p>El vídeo aparece aquí en cuanto esté montado.</p>') + '</div><div class="tx">' +
      '<div class="ca">' + st(p.estado) + '<button class="btn sm" type="button" id="pzX">Cerrar</button></div><h2>' + esc(p.titulo) + '</h2><p class="cu"><b>' + esc(largo(p)) + '</b> · ' + falta(p) + '<br>' + esc([p.red || 'Instagram', p.formato].filter(Boolean).join(' · ')) + '</p>' +
      '<div class="row">' + (v ? '<button class="btn p" type="button" id="pzV">Descargar vídeo</button>' : '') + (pie ? '<button class="btn" type="button" id="pzT">Copiar texto</button>' : '') + (c ? '<button class="btn" type="button" id="pzC">Portada</button>' : '') + (url(p.url) ? '<a class="btn" href="' + esc(url(p.url)) + '" target="_blank" rel="noopener">Verla en Instagram</a>' : '') + '</div>' +
      (pie ? '<h4>Texto de la publicación</h4><div class="pie">' + esc(pie) + '</div>' : '') + (p.nota ? '<h4>Al subirlo</h4><p>' + esc(p.nota) + '</p>' : '') + (p.idea ? '<h4>La idea</h4><p>' + esc(p.idea) + '</p>' : '') + (p.fuente ? '<h4>De dónde sale el dato</h4><p>' + esc(p.fuente) + '</p>' : '') +
      '<h4>Cambiar cuándo sale</h4><div class="row ce-cu"><input type="date" id="pzF" value="' + esc(p.fecha) + '" aria-label="Día"><input type="time" id="pzH" value="' + esc(p.hora || '') + '" aria-label="Hora"><button class="btn" type="button" id="pzG">Guardar</button></div>' +
      (p.estado !== 'publicada' ? '<div class="row fi"><button class="btn g" type="button" id="pzS">Ya la he subido</button><button class="btn q" type="button" id="pzD">Descartar</button></div>' : '') + '</div></div>';
    d.appendChild(q('toast')); if (!d.open) d.showModal(); q('pzX').onclick = cierra;
    var gu = function (o, m) { X.put('piezas', id, Object.assign({}, S.piezas[id], o)); X.toast(m) };
    if (q('pzV')) q('pzV').onclick = function () { baja(v, base + '.mp4') };
    if (q('pzC')) q('pzC').onclick = function () { baja(c, base + '-portada.jpg') };
    if (q('pzT')) q('pzT').onclick = function () { navigator.clipboard.writeText(pie).then(function () { X.toast('Texto copiado') }, function () { X.toast('Selecciona el texto y cópialo') }) };
    q('pzG').onclick = function () { if (!q('pzF').value) return X.toast('Elige un día'); gu({ fecha: q('pzF').value, hora: q('pzH').value }, 'Fecha cambiada'); pieza(id) };
    if (q('pzS')) q('pzS').onclick = function () { gu({ estado: 'publicada', publicada: new Date().toISOString() }, 'Apuntada como publicada'); cierra() };
    if (q('pzD')) q('pzD').onclick = function () { if (X.confirmInline(this, '¿Descartar? Pulsa otra vez')) { gu({ estado: 'descartada' }, 'Descartada'); cierra() } };
  }

  // ---------- YouTube y estadísticas ----------
  function vYT() {
    var Y = list('youtube').filter(function (x) { return x.titulo }).sort(function (a, b) { return (a.n || 0) - (b.n || 0) });
    if (!Y.length) return vacio('Esclusa todavía no tiene canal de YouTube.', 'Cuando lo decidáis, aquí sale cada vídeo con su guion, su día de grabación y sus resultados. De momento, el esfuerzo va a Instagram.');
    return sec('Vídeos', '', '<div class="fil">' + Y.map(function (y) { return '<div><span class="x1"><b>' + esc(y.titulo) + '</b><small>' + esc([y.formato, y.fecha && largo(y)].filter(Boolean).join(' · ')) + '</small></span>' + (y.estado ? '<span class="x2">' + esc(may(y.estado)) + '</span>' : '') + '</div>' }).join('') + '</div>');
  }
  function barras(V, L) { var W = 640, H = 190, n = V.length || 1, mx = Math.max.apply(null, [1].concat(V)), w = W / n;
    return '<svg class="ce-gr" viewBox="0 0 ' + W + ' ' + (H + 22) + '" role="img" aria-label="Personas alcanzadas cada día">' + [.5, 1].map(function (k) { var y = 16 + (H - 16) * (1 - k); return '<line x1="0" x2="' + W + '" y1="' + y + '" y2="' + y + '"/><text x="0" y="' + (y - 4) + '">' + num(mx * k) + '</text>' }).join('') + V.map(function (v, i) { var h = v ? Math.max(2, (H - 16) * v / mx) : 0; return '<rect x="' + (i * w + w * .16) + '" y="' + (H - h) + '" width="' + w * .68 + '" height="' + h + '" rx="3"><title>' + esc(X.dia(L[i]) + ': ' + num(v)) + '</title></rect>' }).join('') + [0, Math.floor(n / 2), n - 1].map(function (i, k) { return L[i] ? '<text x="' + [0, W / 2, W][k] + '" y="' + (H + 18) + '" text-anchor="' + ['start', 'middle', 'end'][k] + '">' + esc(X.dia(L[i])) + '</text>' : '' }).join('') + '</svg>' }
  function vEst() {
    var g = (S.estadisticas || {}).instagram, su = function (a, k) { return a.reduce(function (s, x) { return s + (+x[k] || 0) }, 0) };
    if (!g || !g.actualizado) return vacio('El Instagram de Esclusa todavía no está conectado.', 'Las cifras se leen de Instagram una vez por semana y aparecen aquí: personas alcanzadas, qué temas funcionan y la clasificación de reels.');
    var s = (g.serie || []).slice(-30), R = (g.reels || []).slice().sort(function (a, b) { return (b.alcance || 0) - (a.alcance || 0) }), F = (g.formatos || []), rk = function (L, n, v, sub) { var m = Math.max.apply(null, [1].concat(L.map(function (x) { return x[v] || 0 }))); return '<div class="ce-rk">' + L.map(function (x) { var i = '<span class="t"><b>' + esc(x[n]) + '</b><small>' + sub(x) + '</small></span><span class="v">' + num(x[v]) + '</span><i style="width:' + Math.round(100 * (x[v] || 0) / m) + '%"></i>'; return url(x.url) ? '<a href="' + esc(url(x.url)) + '" target="_blank" rel="noopener">' + i + '</a>' : '<div>' + i + '</div>' }).join('') + '</div>' };
    return '<p class="hint" style="margin:0 0 14px">Instagram' + (g.total ? '. Las cifras grandes son de los últimos 30 días; la clasificación, de todos los reels' : ', últimos 30 días') + '. Actualizado ' + esc(X.dia(g.actualizado)) + '.</p><div class="ce-k">' + (g.total ? [[g.seguidores, 'Seguidores'], [g.total.alcance, 'Personas alcanzadas'], [g.total.vistas, 'Visualizaciones'], [g.total.interacciones, 'Interacciones']] : [[g.seguidores, 'Seguidores'], [su(s, 'alcance'), 'Personas alcanzadas'], [su(s, 'vistas'), 'Visualizaciones'], [su(s, 'interacciones'), 'Interacciones']]).filter(function (x) { return x[0] != null }).map(function (x) { return '<div><b>' + num(x[0]) + '</b><span>' + x[1] + '</span></div>' }).join('') + '</div>' +
      (g.lectura ? sec('Qué nos dicen', '', String(g.lectura).split('\n').filter(Boolean).map(function (l) { return '<p class="ce-l">' + esc(l) + '</p>' }).join('')) : '') + (s.length ? sec('Alcance por día', '', barras(s.map(function (x) { return x.alcance || 0 }), s.map(function (x) { return x.d }))) : '') +
      '<div class="ce-2">' + (F.length ? sec(g.por || 'Qué formato funciona', 'Personas alcanzadas por pieza, de media', rk(F, 'formato', 'alcance_medio', function (x) { return X.plural(x.reels, 'pieza', 'piezas') + (x.guardados != null ? ' · ' + num(x.guardados) + ' guardados' : '') })) : '') + (R.length ? sec('Reels, por alcance', 'Pulsa para verlo en Instagram', rk(R, 'titulo', 'alcance', function (x) { return esc(X.dia(x.fecha)) + ' · ' + num(x.vistas) + ' vistas' })) : '') + '</div>';
  }
  return { tarjetas: tarjetas, abrir: abrir, pieza: pieza, atar: function (f) { f.querySelectorAll('[data-ce]').forEach(function (b) { b.onclick = function () { abrir(b.dataset.ce) } }) } };
};
})();
