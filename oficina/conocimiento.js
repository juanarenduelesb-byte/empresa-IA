/* Conocimiento del cliente (NX2): buscar con su cita, y añadir y decidir documentos. Solo con la API (api.js).
 *
 * - Quién puede leer, decidir o buscar qué lo decide la API; aquí se enseña lo que devuelve.
 * - El texto de un documento lo ha escrito cualquiera: se pinta con textContent, nunca como HTML.
 * - Usa las piezas y los estilos de la bandeja de siniestros (siniestros.js).
 */
(function () {
  'use strict';
  if (!window.Siniestros) return;
  var P = window.Siniestros.piezas, el = P.el, pill = P.pill, O = null, raiz = null;
  var LIMPIO = {docs: [], q: '', hecho: null, vista: '', d: null, marca: null, error: '', ocupado: false, motivo: '', nombre: '', texto: '', quien: 'todos', turno: 0};
  var st = Object.assign({}, LIMPIO);
  var ESTADO = {cuarentena: ['Por revisar', 'preg'], aceptado: ['Se puede buscar', 'hecha'], retirado: ['Retirado', 'cola'], rechazado: ['Rechazado y borrado', 'rech']};
  var AVISO = {instrucciones_escondidas: 'Lleva frases que parecen órdenes para una inteligencia artificial, o letras invisibles.',
    posibles_datos_personales: 'Parece llevar datos de personas: un DNI, un teléfono, un correo o una cuenta.'};
  var MAXIMO = 200000;

  function boton(txt, clase, f, no) { return el('button', {type: 'button', class: 'btn ' + clase, disabled: st.ocupado || no, on: {click: f}}, txt); }
  function lectores(d) { return !d.lectores.length ? 'Toda la empresa' : d.lectores.indexOf('operador') < 0 ? 'Solo quien aprueba' : 'Quien tramita y quien aprueba'; }
  async function hacer(f) {
    if (st.ocupado) return;
    st.ocupado = true; st.error = ''; pintar();
    try { await f(); } catch (e) { st.error = typeof e.message === 'string' && !/\[object/.test(e.message) ? e.message : 'No se ha podido hacer. Mira lo que has escrito.'; }
    st.ocupado = false; pintar();
  }
  async function leer() {
    var turno = ++st.turno, r = await O.llamar('GET', '/conocimiento/documentos');
    if (turno !== st.turno) return;
    st.docs = r.documentos; contar();
  }
  function porDecidir(d) { return d.estado === 'cuarentena' && d.puedes_decidir; }
  function contar() { var b = document.getElementById('nCon'), n = st.docs.filter(porDecidir).length; if (b) b.textContent = n || ''; }
  function ir(vista) { st.vista = vista; st.error = ''; st.motivo = ''; pintar(); var x = raiz && raiz.querySelector('.cno'); if (x) x.scrollTop = 0; var h = document.getElementById('knTit'); if (h) h.focus({preventScroll: true}); }
  function abrirDoc(id, marca) {
    return hacer(async function () { st.d = await O.llamar('GET', '/conocimiento/documentos/' + id); st.marca = marca || null; ir('doc'); }).then(function () {
      var m = raiz && raiz.querySelector('.cno-si'); if (m) m.scrollIntoView({block: 'center'});
    });
  }

  // ---- buscar -------------------------------------------------------------------------------
  function buscar(e) {
    e.preventDefault(); var q = st.q.trim(); if (!q) return;
    hacer(async function () { var r = await O.llamar('POST', '/conocimiento/buscar', {texto: q}); st.hecho = {q: q, r: r.resultados, alguna: r.solo_alguna}; });
  }
  function rango(cita) { var m = /líneas? (\d+)(?: a (\d+))?$/i.exec(cita || ''); return m ? [+m[1], +(m[2] || m[1])] : null; }
  function enlace(f) { return /^https:\/\//.test(f.url || '') ? el('a', {href: f.url, target: '_blank', rel: 'noopener noreferrer'}, f.titulo) : f.titulo; }
  function resultado(x) {
    var o = x.fuentes.filter(function (f) { return f.original; })[0];
    return el('li', {class: 'cno-r'},
      el('p', {class: 'cno-t'}, el('b', {}, o ? o.titulo : x.titulo), o ? null : pill('Común · sin validar', 'cola')),
      el('p', {class: 'cno-f'}, x.fragmento.map(function (t) { return t.marca ? el('mark', {}, t.texto) : t.texto; })),
      el('p', {class: 'cno-c'}, el('span', {}, 'De dónde sale: '), o ? o.cita : x.fuentes.map(function (f, i) { return [i ? ' · ' : '', enlace(f)]; })),
      o ? boton('Verlo en el documento', '', function () { abrirDoc(o.original, rango(o.cita)); }) : null);
  }
  function resultados() {
    if (!st.hecho) return null;
    var n = st.hecho.r.length;
    return el('section', {class: 'sn-s', 'aria-live': 'polite'},
      el('h3', {}, n ? (n === 1 ? 'Un resultado' : n === 20 ? 'Los 20 mejores resultados' : n + ' resultados') + ' de «' + st.hecho.q + '»' : 'Nada con «' + st.hecho.q + '»'),
      n && st.hecho.alguna ? el('p', {}, 'Ningún trozo lleva todas las palabras. Estos llevan alguna.') : null,
      n ? el('ul', {class: 'cno-l'}, st.hecho.r.map(resultado)) :
        el('p', {}, 'No sale en lo que tú puedes leer. Prueba con menos palabras. Si el documento está sin revisar o retirado, tampoco sale.'));
  }

  // ---- documentos ---------------------------------------------------------------------------
  function fila(d) {
    return el('li', {}, el('button', {type: 'button', class: 'sn-i', on: {click: function () { abrirDoc(d.id); }}},
      el('span', {class: 'sn-r'}, el('b', {}, d.titulo), pill(ESTADO[d.estado][0], ESTADO[d.estado][1])),
      el('small', {}, d.nombre + ' · ' + lectores(d) + ' · lo subió ' + (d.subido_por || 'alguien') + ' el ' + P.hora(d.creado_en))));
  }
  function inicio() {
    var orden = {cuarentena: 0, aceptado: 1, retirado: 2, rechazado: 3};
    var docs = st.docs.slice().sort(function (a, b) { return orden[a.estado] - orden[b.estado]; });
    return [
      el('form', {class: 'cno-b', role: 'search', on: {submit: buscar}},
        el('label', {for: 'knQ'}, 'Qué quieres saber'),
        el('div', {class: 'cno-bb'}, el('input', {id: 'knQ', type: 'search', maxlength: 300, value: st.q, autocomplete: 'off', placeholder: 'Por ejemplo: daños por agua', on: {input: function (e) { st.q = e.target.value; }}}),
          el('button', {type: 'submit', class: 'btn p', disabled: st.ocupado}, 'Buscar')),
        el('p', {class: 'hint'}, 'Busca palabras, no contesta preguntas. Enseña el texto tal como está escrito y de dónde sale.')),
      resultados(),
      el('section', {class: 'sn-s'}, el('h3', {}, 'Documentos', el('span', {class: 'spacer'}), boton('Añadir un documento', '', function () { ir('nuevo'); })),
        docs.length ? el('ul', {class: 'cno-l'}, docs.map(fila)) : el('p', {}, 'Todavía no hay ninguno. Añade el primero y, cuando alguien lo acepte, se podrá buscar.'))];
  }

  // ---- añadir -------------------------------------------------------------------------------
  // Un .txt de Windows no suele venir en UTF-8: si no lo es, se lee como Windows-1252.
  async function elegir(e) {
    var f = e.target.files[0]; if (!f) return;
    st.error = '';
    if (!/\.(txt|md)$/i.test(f.name)) { st.error = 'De momento solo vale texto: .txt o .md. De un Word o un PDF, copia el texto y pégalo abajo.'; return pintar(); }
    if (f.size > 4 * MAXIMO) { st.error = 'Es demasiado largo: pártelo en varios.'; return pintar(); }
    var b = await f.arrayBuffer();
    try { st.texto = new TextDecoder('utf-8', {fatal: true}).decode(b); } catch (x) { st.texto = new TextDecoder('windows-1252').decode(b); }
    st.nombre = f.name; pintar();
  }
  function guardar() {
    var nombre = st.nombre.trim();
    if (!nombre || !st.texto.trim()) { st.error = !st.texto.trim() ? 'Falta el texto del documento.' : 'Ponle un nombre al documento.'; return pintar(); }
    if (st.texto.length > MAXIMO) { st.error = 'Es demasiado largo: pártelo en varios.'; return pintar(); }
    if (!/\.(txt|md)$/i.test(nombre)) nombre += '.txt';
    hacer(async function () {
      var d = await O.llamar('POST', '/conocimiento/documentos', {nombre: nombre, texto: st.texto, lectores: st.quien === 'todos' ? [] : ['aprobador']});
      st.nombre = st.texto = ''; st.quien = 'todos'; await leer(); st.d = await O.llamar('GET', '/conocimiento/documentos/' + d.id); st.marca = null; ir('doc');
      O.toast('Guardado. Todavía no se puede buscar: falta que lo acepte quien aprueba');
    });
  }
  function opcion(v, txt, sub) {
    return el('label', {class: 'cno-o'}, el('input', {type: 'radio', name: 'knW', value: v, checked: st.quien === v, on: {change: function () { st.quien = v; }}}), el('span', {}, txt, el('small', {}, sub)));
  }
  function nuevo() {
    return el('div', {class: 'sn-d'}, el('h2', {id: 'knTit', tabindex: '-1'}, 'Añadir un documento'),
      el('p', {class: 'sn-b'}, 'Solo documentos inventados. Todavía no se puede meter nada de un cliente de verdad ni datos de personas.'),
      el('label', {class: 'sn-m'}, 'Elige un archivo de texto (.txt o .md)', el('input', {type: 'file', id: 'knA', accept: '.txt,.md,text/plain,text/markdown', on: {change: elegir}})),
      el('label', {class: 'sn-m'}, 'O pega el texto', el('textarea', {id: 'knT', rows: 10, value: st.texto, on: {input: function (e) { st.texto = e.target.value; }}})),
      el('label', {class: 'sn-m'}, 'Nombre', el('input', {id: 'knN', type: 'text', maxlength: 190, value: st.nombre, on: {input: function (e) { st.nombre = e.target.value; }}})),
      el('fieldset', {class: 'cno-w'}, el('legend', {}, 'Quién puede leerlo'), opcion('todos', 'Toda la empresa', 'Le saldrá a cualquiera que busque'), opcion('aprueba', 'Solo quien aprueba', 'Tú también lo ves, porque lo subes')),
      el('div', {class: 'row'}, boton('Guardar', 'p', guardar), boton('Cancelar', '', function () { ir(''); })));
  }

  // ---- un documento -------------------------------------------------------------------------
  function decision(d) {
    if (!d.puedes_decidir) {
      return d.estado === 'cuarentena' ? el('p', {class: 'sn-b'}, d.avisos.length ? 'Falta que lo mire alguien que apruebe y que no sea quien lo subió.' : 'Falta que lo acepte quien aprueba. Hasta entonces no sale al buscar.') : null;
    }
    function a(estado, dicho) {
      return function () {
        if (!st.motivo.trim()) { st.error = 'Escribe por qué.'; pintar(); var t = document.getElementById('knM'); if (t) t.focus(); return; }
        hacer(async function () { await O.llamar('POST', '/conocimiento/documentos/' + d.id + '/decision', {a: estado, motivo: st.motivo}); st.motivo = ''; st.hecho = null; st.d = await O.llamar('GET', '/conocimiento/documentos/' + d.id); await leer(); O.toast(dicho); });
      };
    }
    var borrar = el('details', {class: 'sn-bo'}, el('summary', {}, 'Rechazarlo y borrar el texto'), el('p', {class: 'hint'}, 'No se puede deshacer. Queda apuntado que existió, quién lo borró y por qué.'), boton('Borrarlo', 'sn-rojo', a('rechazado', 'Rechazado y borrado')));
    return el('section', {class: 'sn-s'}, el('h3', {}, {cuarentena: '¿Se puede usar?', aceptado: '¿Ya no vale?', retirado: '¿Vuelve a valer?'}[d.estado]),
      el('div', {class: 'sn-d'}, el('p', {}, {cuarentena: 'Léelo antes de aceptarlo: desde ese momento sale al buscar.', aceptado: 'Si lo retiras deja de salir al buscar. El texto se conserva.', retirado: 'No sale al buscar. Si lo aceptas otra vez, vuelve a salir.'}[d.estado]),
        el('label', {class: 'sn-m'}, 'Por qué', el('textarea', {id: 'knM', rows: 2, maxlength: 1000, value: st.motivo, on: {input: function (e) { st.motivo = e.target.value; }}})),
        el('div', {class: 'row'}, d.estado === 'aceptado' ? boton('Retirarlo', '', a('retirado', 'Retirado: ya no sale al buscar')) : boton('Aceptarlo', 'p', a('aceptado', 'Aceptado: ya se puede buscar'))),
        d.estado === 'aceptado' ? null : borrar));
  }
  function doc() {
    var d = st.d, m = st.marca;
    return [el('h2', {id: 'knTit', tabindex: '-1'}, d.titulo, ' ', pill(ESTADO[d.estado][0], ESTADO[d.estado][1])),
      d.avisos.length && d.estado !== 'rechazado' ? el('div', {class: 'sn-err'}, el('b', {}, 'Míralo con calma'), el('ul', {class: 'sn-e'}, d.avisos.map(function (a) { return el('li', {}, AVISO[a] || a); }))) : null,
      el('dl', {class: 'sn-p'}, el('dt', {}, 'Archivo'), el('dd', {}, d.nombre), el('dt', {}, 'Quién puede leerlo'), el('dd', {}, lectores(d)),
        el('dt', {}, 'Lo subió'), el('dd', {}, (d.subido_por || 'Alguien') + ', ' + P.hora(d.creado_en)),
        d.motivo ? [el('dt', {}, 'Última decisión'), el('dd', {}, (d.decidido_por || 'Alguien') + ', ' + P.hora(d.decidido_en) + ': «' + d.motivo + '»')] : null),
      m ? null : decision(d),
      d.contenido === null ? el('p', {}, 'El texto se borró al rechazarlo.') : el('section', {class: 'sn-s'}, el('h3', {}, 'Texto original'),
        el('ol', {class: 'cno-x'}, d.contenido.split('\n').map(function (l, i) { return el('li', {class: m && i + 1 >= m[0] && i + 1 <= m[1] ? 'cno-si' : null}, l || '\u00a0'); }))),
      m ? decision(d) : null,
      el('details', {class: 'sn-s'}, el('summary', {}, 'Huella del texto'), el('p', {class: 'hint'}, 'Si alguien cambiara una letra, esta huella sería otra.'), el('code', {class: 'cno-h'}, d.huella))];
  }

  // ---- vista --------------------------------------------------------------------------------
  function pintar() {
    if (!raiz || !raiz.isConnected) return;
    var antes = raiz.querySelector('.cno'), arriba = antes ? antes.scrollTop : 0, activo = (document.activeElement || {}).id;
    raiz.textContent = '';
    P.meter(raiz, [
      el('div', {class: 'dh'}, el('div', {}, el('h2', {}, 'Conocimiento'), el('small', {}, 'Vuestros documentos, y de dónde sale cada cosa. Todo inventado.')),
        el('div', {class: 'spacer'}), st.ocupado ? el('span', {class: 'hint', role: 'status'}, 'Un momento…') : null,
        el('button', {class: 'btn x', id: 'cx', type: 'button'}, 'Cerrar')),
      st.error ? el('p', {class: 'sn-err sn-top', role: 'alert'}, st.error) : null,
      el('div', {class: 'cno'}, st.vista ? el('button', {type: 'button', class: 'btn cno-v', on: {click: function () { ir(''); }}}, 'Volver') : null,
        st.vista === 'nuevo' ? nuevo() : st.vista === 'doc' && st.d ? doc() : inicio())]);
    raiz.querySelector('.cno').scrollTop = arriba;
    var f = activo && document.getElementById(activo); if (f && raiz.contains(f)) f.focus({preventScroll: true});
  }
  async function abrir() { raiz = O.abrir(); st.vista = ''; st.error = ''; pintar(); await hacer(leer); }
  function montar(o) { O = o; var b = document.getElementById('bCon'); if (b) b.onclick = abrir; }
  function estado(activa) {
    ['bCon', 'mCon'].forEach(function (i) { var b = document.getElementById(i); if (b) b.hidden = !activa; });
    if (activa && O && !st.leido) { st.leido = true; leer().then(pintar).catch(function () { st.leido = false; }); }
    if (!activa) {  // al salir no queda nada de esa persona en la pantalla
      var turno = st.turno + 1; st = Object.assign({}, LIMPIO, {turno: turno}); contar();
      if (raiz && raiz.isConnected && raiz.querySelector('.cno')) document.getElementById('cx').click();
    }
  }

  var css = document.createElement('style');
  css.textContent = '.cno{flex:1;min-height:0;overflow:auto;padding:4px 32px 40px}.cno>*{max-width:820px}.cno>h2{font-size:22px;margin:14px 0 10px;outline:none;display:flex;flex-wrap:wrap;gap:10px;align-items:center}.cno .sn-d>h2{font-size:22px;margin:14px 0 0;outline:none}' +
    '.cno-b{padding:6px 0 14px}.cno-b label{font-weight:600;display:block;margin-bottom:6px}.cno-bb{display:flex;gap:8px}.cno-bb input,.cno .sn-m input[type=text],.cno .sn-m textarea{font:inherit;font-weight:400;font-size:15px;color:var(--ink);background:var(--paper);border:1px solid var(--hairline);border-radius:12px;padding:10px 13px;min-width:0;width:100%}.cno-bb input{flex:1;min-height:44px}.cno-bb .btn{min-height:44px}.cno-b .hint{margin:8px 0 0}' +
    '.cno .sn-m{font-size:14px;color:var(--ink);font-weight:600}.cno-l{list-style:none;margin:0;padding:0;display:grid;gap:10px}.cno-r{border:1px solid var(--hairline);background:var(--paper);border-radius:14px;padding:14px 16px}.cno-r p{margin:0 0 8px}.cno-t{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.cno-f{white-space:pre-line;overflow-wrap:anywhere;line-height:1.5}' +
    '.cno mark{background:var(--warn-tint);color:inherit;border-radius:4px;padding:0 2px;font-weight:600}.cno-c{font-size:13.5px;overflow-wrap:anywhere}.cno-c span{color:var(--ink-muted)}.cno h3 .btn{font-size:14px}.cno h3 .spacer{flex:1}' +
    '.cno-v{margin-top:4px}.cno-w{border:0;margin:0;padding:0;display:grid;gap:8px}.cno-w legend{font-weight:600;font-size:14px;margin-bottom:6px;padding:0}.cno-o{display:flex;gap:10px;align-items:flex-start;padding:10px 12px;border:1px solid var(--hairline);border-radius:12px;background:var(--paper);cursor:pointer}.cno-o input{margin-top:3px}.cno-o small{display:block;color:var(--ink-muted);font-size:13px}' +
    '.cno-x{margin:0;padding:12px 0;border:1px solid var(--hairline);border-radius:12px;background:var(--paper);font-size:14.5px;line-height:1.55;list-style-position:outside}.cno-x li{margin:0 0 0 46px;padding:1px 14px 1px 6px;white-space:pre-wrap;overflow-wrap:anywhere}.cno-x li::marker{color:var(--ink-muted);font-size:12px;font-variant-numeric:tabular-nums}.cno-x .cno-si{background:var(--warn-tint)}.cno-h{font-size:12.5px;overflow-wrap:anywhere}' +
    '@media (max-width:700px){.cno{padding:4px 16px 28px}}';
  document.head.appendChild(css);
  window.Conocimiento = {montar: montar, estado: estado, abrir: abrir};
})();
