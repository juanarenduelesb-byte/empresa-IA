/* Bandeja de siniestros para quien hace de tramitador (Q7, docs/39). Solo con la API (api.js).
 *
 * - Enseña lo que hay en la API y manda decisiones; las reglas (quién revisa, quién aprueba, qué falta) son de la API.
 *   Si algo no se puede, se enseña su mensaje y no cambia nada.
 * - El texto del mensaje lo ha escrito alguien de fuera: todo se pinta con textContent, nunca como HTML.
 * - Con el modelo y la aseguradora simulados lo dice siempre arriba.
 */
(function () {
  'use strict';
  var O = null, st = {lista: [], nombres: {}, sel: '', d: null, filtro: 'espera', avanzar: false, cifras: null, paradas: [], cambios: {}, texto: {},
    ocupado: false, error: '', turno: 0, leido: false};
  var CAMPOS = [
    ['Quién y qué', [['remitente', 'Quién escribe'], ['poliza_numero', 'Póliza'], ['ramo', 'Ramo'], ['causa', 'Causa'],
      ['fecha_ocurrencia', 'Cuándo ocurrió'], ['fecha_conocimiento', 'Cuándo lo supo'],
      ['hay_descripcion', 'Cuenta lo que pasó'], ['hay_contacto', 'Hay forma de contactar']]],
    ['Lo que cambia el camino', [['danos_personales', 'Hay heridos'],
      ['vulnerable_o_fallecimiento', 'Fallecido o persona vulnerable'],
      ['reclamacion_judicial_o_atestado', 'Juzgado, denuncia o atestado'], ['movimiento_dinero', 'Pide dinero'],
      ['otras_polizas', 'Otra póliza para lo mismo'], ['pide_persona', 'Pide hablar con alguien'], ['queja', 'Se queja'],
      ['incoherencias', 'Datos que no casan']]],
    ['Si es de coche', [['vehiculos', 'Vehículos'], ['colision_directa', 'Colisión directa'],
      ['declaracion_amistosa', 'Declaración amistosa']]]];
  var COCHE = CAMPOS[2];  // solo se enseña si el siniestro es de coche o el modelo sacó algo de esto
  // Los mensajes de la API nombran los campos como en la base: aquí se dicen como en la pantalla.
  function legible(m) {
    CAMPOS.forEach(function (g) { g[1].forEach(function (c) { m = m.replace(new RegExp('\\b' + c[0] + '\\b', 'g'), c[1].toLowerCase()); }); });
    return m;
  }
  var BOOL = {true: 'Sí', false: 'No'};
  var ACCION = {preparar_parte: 'Abrir el parte', pedir_documentacion: 'Pedir documentación',
    trasladar_a_aseguradora: 'Trasladar a la aseguradora', pasar_a_persona: 'Lo lleva una persona'};
  var TAMBIEN = {abrir_reclamacion: 'abrir una reclamación', pedir_declaracion_amistosa: 'pedir la declaración amistosa'};
  var ESPERA = {aprobacion: ['Aprobar la apertura', 'aprob'], paso_humano: ['Revisar', 'preg'],
    tarea_parada: ['Parado', 'rech'], plan_parado: ['Parado', 'rech'], encargo: ['Lo lleva una persona', 'rech'],
    plazo_libro: ['Falta en el libro', 'rech'], carta: ['Carta por aprobar', 'aprob']};
  var CANAL = {correo: 'Correo', telefono: 'Teléfono', whatsapp: 'WhatsApp', formulario: 'Formulario',
    presencial: 'En la oficina'};
  var PASO = {leer: 'Leer', extraer: 'Extraer', reglas: 'Reglas', revisar: 'Revisar', abrir: 'Abrir', registrar: 'Registrar'};

  // ---- pintar -------------------------------------------------------------------------------
  function el(tag, attrs) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      var v = attrs[k];
      if (v === null || v === undefined || v === false) return;
      if (k === 'on') Object.keys(v).forEach(function (e) { n.addEventListener(e, v[e]); });
      else if (k === 'value') n.value = v;
      else n.setAttribute(k, v === true ? '' : v);
    });
    for (var i = 2; i < arguments.length; i++) meter(n, arguments[i]);
    return n;
  }
  function meter(n, x) {
    if (x === null || x === undefined || x === false) return;
    if (Array.isArray(x)) x.forEach(function (y) { meter(n, y); });
    else n.appendChild(x.nodeType ? x : document.createTextNode(String(x)));
  }
  function pill(txt, c) { return el('span', {class: 'pill p-' + c}, txt); }
  function fecha(x) { return x ? x.slice(8, 10) + '/' + x.slice(5, 7) + '/' + x.slice(0, 4) : '—'; }
  function hora(x) {
    return new Date(x).toLocaleString('es-ES', {day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'});
  }
  // Los códigos no llevan tildes; lo que se lee en la pantalla, sí. Las mismas que en seguros/cartas.py.
  var TILDES = {automovil: 'automóvil', colision: 'colisión', danos: 'daños', electricos: 'eléctricos', averia: 'avería', caida: 'caída',
    inundacion: 'inundación', erupcion: 'erupción', volcanica: 'volcánica', ciclonica: 'ciclónica', atipica: 'atípica',
    rebelion: 'rebelión', sedicion: 'sedición', motin: 'motín', actuacion: 'actuación'};
  function bonito(x) { var t = String(x).split('_').map(function (p) { return TILDES[p] || p; }).join(' '); return t.charAt(0).toUpperCase() + t.slice(1); }
  function valor(c, v) {
    if (v === null || v === undefined) return 'No consta';
    if (typeof v === 'boolean') return BOOL[v];
    if (Array.isArray(v)) return v.length ? v.join(' · ') : 'Nada';
    if (/^fecha_/.test(c)) return fecha(v);
    return c === 'poliza_numero' || typeof v === 'number' ? String(v) : bonito(v);
  }
  function seccion(titulo, estado, cuerpo) {
    return el('section', {class: 'sn-s'}, el('h3', {}, titulo, estado), cuerpo);
  }

  // ---- datos --------------------------------------------------------------------------------
  async function leer() {
    var turno = ++st.turno, r = await O.llamar('GET', '/siniestros'), p = await O.llamar('GET', '/paradas');
    var m = st.sel ? st.cifras : await O.llamar('GET', '/siniestros/metricas');
    var d = null;
    if (st.sel && r.siniestros.some(function (x) { return x.id === st.sel; })) d = await O.llamar('GET', '/siniestros/' + st.sel);
    if (turno !== st.turno) return;  // ha empezado otra lectura después: vale la última
    st.leido = true; st.lista = r.siniestros; st.nombres = r.excepciones || {}; st.avanzar = r.se_puede_avanzar; st.d = d; st.cifras = m;
    st.paradas = p.filter(function (x) { return !x.quitada_en; });
    contar();
  }
  // Lo que falta y puede hacer quien mira. Lo que tiene que aprobar otra persona va en «En marcha» (NV4).
  function meEspera(x) { return !!x.espera && x.te_toca !== false; }
  function sigueFuera(estado, espera, accion) { return estado === 'EN_QA' && !espera && accion === 'pasar_a_persona'; }
  function contar() {
    var n = st.lista.filter(meEspera).length, b = document.getElementById('nSin');
    if (b) b.textContent = n || '';
  }
  function quienSigue() {  // tras decidir, quién sigue: la ficha no se mueve de donde estaba y el aviso de arriba no se vería
    var d = st.d, r = d && d.revision; if (!r) return '';
    if (sigueFuera(d.estado, d.espera[0], r.resultado.accion)) return '. Lo que queda lo hace una persona, fuera de aquí';
    var x = st.lista.filter(function (y) { return y.id === d.id; })[0];
    return x && x.espera && !meEspera(x) ? '. Ahora lo aprueba otra persona' : '';
  }
  async function hacer(f, dicho) {
    if (st.ocupado) return;
    st.ocupado = true; st.error = ''; pintar();
    try {
      await f();
      if (st.avanzar) await O.llamar('POST', '/siniestros/avanzar');
      st.cambios = {}; st.texto = {};
    } catch (e) { st.error = legible(e.message); }
    var bien = !st.error;
    try { await leer(); } catch (e) { st.error = st.error || legible(e.message); }
    if (bien && dicho) O.toast(dicho + (st.error ? '' : quienSigue()));
    st.ocupado = false; pintar();
  }
  async function elegir(id) {
    st.sel = id; st.d = null; st.cambios = {}; st.texto = {}; st.error = '';
    pintar();
    try { await leer(); } catch (e) { st.error = legible(e.message); }
    pintar();
    var t = document.getElementById('snTit'); if (t) t.focus();
  }

  // ---- lista --------------------------------------------------------------------------------
  function lista() {
    var F = [['espera', 'Te esperan', meEspera],
      ['marcha', 'En marcha', function (x) { return !meEspera(x) && (x.espera || !/EN_QA|ENTREGADO|CERRADO|RECHAZADO|CANCELADO/.test(x.estado)); }],
      ['hechos', 'Terminados', function (x) { return !x.espera && /EN_QA|ENTREGADO|CERRADO|RECHAZADO|CANCELADO/.test(x.estado); }]];
    var ver = st.lista.filter(F.find(function (f) { return f[0] === st.filtro; })[2]);
    return el('div', {class: 'sn-l'},
      el('div', {class: 'sn-f', role: 'group', 'aria-label': 'Filtrar'}, F.map(function (f) {
        return el('button', {type: 'button', class: 'chip', 'aria-pressed': String(st.filtro === f[0]),
          on: {click: function () { st.filtro = f[0]; pintar(); }}}, f[1] + ' ' + st.lista.filter(f[2]).length);
      })),
      ver.length ? el('ul', {}, ver.map(function (x) {
        var e = ESPERA[x.espera], otra = x.espera && !meEspera(x);
        return el('li', {}, el('button', {type: 'button', class: 'sn-i', 'aria-current': x.id === st.sel ? 'true' : null,
          on: {click: function () { elegir(x.id); }}},
          el('span', {class: 'sn-r'}, el('b', {}, x.poliza || 'Sin póliza'), el('span', {}, (CANAL[x.canal] || x.canal) + ' · ' + fecha(x.recibido_el).slice(0, 5))),
          x.causa || x.ramo ? el('span', {class: 'sn-que'}, [x.causa, x.ramo].filter(Boolean).map(bonito).join(' · ')) : null,
          el('span', {class: 'sn-r'}, otra ? pill('Lo aprueba otra persona', 'cola') : e ? pill(e[0], e[1]) : x.por_abrir ? pill('Aprobado, sin abrir', 'aprob') : pill(sigueFuera(x.estado, x.espera, x.accion) ? 'Sigue fuera de aquí' : x.estado === 'EN_QA' ? 'Terminado' : bonito(x.estado.toLowerCase()), 'hecha'),
            el('small', {}, x.accion ? ACCION[x.accion] : 'Sin leer todavía')),
          x.excepciones.length ? el('small', {}, x.excepciones.map(function (k) { return st.nombres[k] || k; }).join(' · ')) : null,
          x.plazo_libro ? el('small', {class: 'sn-pl'}, x.plazo_libro) : null));
      })) : el('p', {class: 'hint sn-v'}, st.lista.length ? 'Nada en esta lista.' : !st.leido ? (st.error ? '' : 'Leyendo…') :
        'Todavía no ha llegado ningún siniestro. Los de demostración se cargan con «python -m varios.seguros.demo».'));
  }

  function deCoche(d) {
    var v = d.extraccion.valores, r = Object.prototype.hasOwnProperty.call(st.cambios, 'ramo') ? st.cambios.ramo : ((d.revision || {}).valores || v).ramo;
    return r === 'automovil' || COCHE[1].some(function (c) { return v[c[0]] !== null; });
  }
  function noConstan(d) {
    return d.extraccion.desconocidos.filter(function (k) {
      return deCoche(d) || !COCHE[1].some(function (c) { return c[0] === k; });
    }).length;
  }

  // ---- detalle ------------------------------------------------------------------------------
  function control(c, base) {  // `base`: lo que vale antes de tocar nada; si ya se revisó, lo que quedó entonces
    var tocado = Object.prototype.hasOwnProperty.call(st.cambios, c), v = tocado ? st.cambios[c] : base[c];
    function pon(nuevo) {
      if (JSON.stringify(nuevo) === JSON.stringify(base[c])) delete st.cambios[c]; else st.cambios[c] = nuevo;
      pintar(c);
    }
    var op = st.d.opciones[c], id = 'sn-' + c;
    if (c === 'incoherencias') return el('span', {}, valor(c, v));
    if (op || typeof v === 'boolean' || /^(danos|vulnerable|reclamacion|movimiento|otras|pide|queja|hay|colision|declaracion)/.test(c)) {
      var pares = op ? op.map(function (o) { return [o, bonito(o)]; }) : [['true', 'Sí'], ['false', 'No']];
      return el('select', {id: id, value: null, on: {change: function (e) {
        var y = e.target.value; pon(y === '' ? null : op ? y : y === 'true');
      }}}, [['', 'No consta']].concat(pares).map(function (p) {
        return el('option', {value: p[0], selected: String(v === null ? '' : v) === p[0]}, p[1]);
      }));
    }
    var tipo = /^fecha_/.test(c) ? 'date' : c === 'vehiculos' ? 'number' : 'text';
    return el('input', {id: id, type: tipo, value: v === null ? '' : v, placeholder: 'No consta', min: tipo === 'number' ? 0 : null,
      max: tipo === 'number' ? 100 : null, maxlength: 60, on: {change: function (e) {
        var y = e.target.value.trim(); pon(y === '' ? null : tipo === 'number' ? Number(y) : y);
      }}});
  }
  function hechos(d, editar) {
    var grupos = CAMPOS.filter(function (g) { return g !== COCHE || deCoche(d); });
    var x = d.extraccion, porConf = (d.propuesta || {}).por_confirmar || [], corr = (d.revision || {}).correcciones || {};
    var base = (d.revision || {}).valores || x.valores;
    return el('div', {}, grupos.map(function (g) {
      return el('div', {class: 'sn-g'}, el('h4', {}, g[0]), el('div', {class: 'sn-h'}, g[1].map(function (c) {
        var k = c[0], falta = base[k] === null, cambia = editar && Object.prototype.hasOwnProperty.call(st.cambios, k);
        var clase = 'sn-c' + (editar && falta && porConf.indexOf(k) >= 0 && !cambia ? ' falta' : '') + (cambia || corr[k] ? ' cambia' : '');
        return el('div', {class: clase},
          el(editar ? 'label' : 'span', {class: 'sn-k', for: editar ? 'sn-' + k : null}, c[1]),
          editar ? control(k, base) : el('span', {class: 'sn-val' + (falta ? ' nc' : '')}, valor(k, base[k])),
          cambia || corr[k] ? el('small', {}, x.modelo === 'persona/a mano' ? 'Leído a mano' : 'El modelo dijo: ' + valor(k, x.valores[k])) :
            editar && falta && porConf.indexOf(k) >= 0 ? el('small', {}, 'El mensaje no lo dice: confírmalo') : null);
      })));
    }), x.notas.length ? el('p', {class: 'hint'}, 'El código ha quitado: ' + x.notas.map(legible).join('; ') + '.') : null);
  }
  function reglas(r) {
    return el('div', {},
      el('p', {class: 'sn-a'}, el('b', {}, ACCION[r.accion]),
        r.tambien.length ? ' y además ' + r.tambien.map(function (t) { return TAMBIEN[t]; }).join(' y ') + ' (a mano, fuera de aquí)' : ''),
      Object.keys(r.detalle).length ? el('ul', {class: 'sn-e'}, Object.keys(r.detalle).sort().map(function (k) {
        return el('li', {}, el('b', {}, st.nombres[k] || k), ': ' + r.detalle[k] + ' ', el('small', {}, '(' + k + ')'));
      })) : el('p', {class: 'hint'}, 'Ninguna excepción.'));
  }
  function motivo(clave, etiqueta) {
    return el('label', {class: 'sn-m'}, etiqueta, el('textarea', {id: 'sn-m-' + clave, rows: 2, maxlength: 500, value: st.texto[clave] || '',
      on: {input: function (e) { st.texto[clave] = e.target.value; }}}));
  }
  function con(clave, f) {  // toda decisión lleva motivo; lo exige la API, aquí se avisa antes
    return function () {
      var m = (st.texto[clave] || '').trim();
      if (!m) { st.error = 'Escribe el motivo antes de decidir.'; pintar('m-' + clave); return; }
      f(m);
    };
  }
  function boton(txt, clase, f, no) {
    return el('button', {type: 'button', class: 'btn ' + clase, disabled: st.ocupado || no, on: {click: f}}, txt);
  }
  // Quien revisa no aprueba. Si solo puede aprobar una persona y es ella quien revisa, el parte se queda sin salida: se le
  // avisa antes, y decide ella (NV4).
  function sinQuienApruebe(d) {
    return ((O.quien() || {}).roles || []).indexOf('aprobador') >= 0 && !d.otra_aprueba && !st.texto.aun &&
      (d.revision || d.propuesta || {resultado: {}}).resultado.accion !== 'pasar_a_persona';
  }
  function revisar(d) {
    if (sinQuienApruebe(d)) {
      return el('div', {class: 'sn-d'},
        el('p', {class: 'sn-b'}, 'Déjaselo a quien tramita. Quien revisa los datos no puede aprobar después, y nadie más que tú puede aprobar aquí: si lo revisas tú, se queda sin nadie que lo apruebe.'),
        el('div', {class: 'row'}, boton('Revisarlo yo de todas formas', '', function () { st.texto.aun = '1'; pintar('m-rev'); })));
    }
    var n = Object.keys(st.cambios).length;
    function enviar(decision) {
      return con('rev', function (m) {
        hacer(function () {
          return O.llamar('POST', '/encargos/' + d.id + '/revision', {decision: decision, motivo: m,
            correcciones: decision === 'corregida' ? st.cambios : {}});
        }, {aceptada: 'Aceptado', corregida: 'Guardado con tus correcciones', devuelta: 'Devuelto: queda en tus manos'}[decision]);
      });
    }
    return el('div', {class: 'sn-d'},
      el('p', {}, n ? 'Has cambiado ' + n + (n === 1 ? ' dato' : ' datos') + '. Al guardar, las reglas se vuelven a pasar con lo corregido.' :
        'Compara los hechos con el mensaje. Si algo está mal, cámbialo arriba.'),
      d.revision ? el('p', {class: 'hint'}, 'Ya se revisó antes: se parte de lo que quedó entonces.') : null,
      motivo('rev', 'Por qué'),
      (Object.prototype.hasOwnProperty.call(st.cambios, 'danos_personales') ? st.cambios.danos_personales : ((d.revision || {}).valores || d.extraccion.valores).danos_personales) ?
        el('p', {class: 'hint'}, 'Con heridos, lo que escribas aquí no se guarda: no se guardan datos de salud.') : null,
      el('div', {class: 'row'}, n ? boton('Guardar correcciones y seguir', 'p', enviar('corregida')) : boton('Aceptar los hechos', 'p', enviar('aceptada')),
        boton('Devolver', '', enviar('devuelta'))));
  }
  function aprobar(d) {
    var a = d.aprobacion, p = d.parte, yo = (O.quien() || {}).usuario_id;
    function decide(si) {
      return con('ap', function (m) {
        hacer(function () {
          return O.llamar('POST', '/aprobaciones/' + a.id + '/decision', {decision: si ? 'aprobada' : 'rechazada', motivo: m});
        }, si ? 'Aprobado: se abre una vez, con estos datos' : 'Rechazado: no se abre');
      });
    }
    var quien = O.quien() || {}, mia = d.revisores.indexOf(yo) >= 0, sinRol = (quien.roles || []).indexOf('aprobador') < 0;
    var casa = p && p.huella === a.huella_parametros;
    return el('div', {},
      p ? el('dl', {class: 'sn-p'}, [['poliza_numero', 'Póliza'], ['fecha_siniestro', 'Fecha'], ['descripcion', 'Descripción']].map(function (c) {
        return [el('dt', {}, c[1]), el('dd', {}, c[0] === 'fecha_siniestro' ? fecha(p.parametros[c[0]]) : p.parametros[c[0]])];
      })) : null,
      a.decision !== 'pendiente' ? el('p', {}, (a.decision === 'aprobada' ? 'Aprobado' : a.decision === 'caducada' ? 'Caducó sin decidir' : 'Rechazado') +
          (a.decidida_en ? ' el ' + hora(a.decidida_en) : '') + (a.motivo ? ': «' + a.motivo + '»' : '') + '.') :
        !casa ? el('p', {class: 'sn-err'}, 'Lo que se pidió aprobar no es lo que dice ahora la revisión. No lo apruebes.') :
          el('div', {class: 'sn-d'}, el('p', {}, 'Es exactamente lo que se manda a la aseguradora simulada. Se puede decidir hasta el ' + hora(a.caduca_en) + '.'),
            mia ? el('p', {class: 'hint'}, 'Lo revisaste tú, ahora o antes: lo tiene que aprobar otra persona.') :
              sinRol ? el('p', {class: 'hint'}, 'Lo aprueba una persona con permiso para aprobar.') : null,
            mia || sinRol ? null : [motivo('ap', 'Por qué'), el('div', {class: 'row'}, boton('Aprobar la apertura', 'g', decide(true)), boton('Rechazar', '', decide(false)))]),
      d.por_abrir ? sinAbrir(d) : null);
  }
  // Aprobado y todavía sin llamar. Si ya se abrió por otro camino (o la base sale de una copia), aquí se evita abrirlo otra vez.
  function sinAbrir(d) {
    return el('div', {class: 'sn-d'},
      el('p', {class: 'sn-b'}, 'Todavía no se ha abierto. Se abrirá solo' + (st.paradas.length ? ' en cuanto se quite la parada' : '') + '. Si ya está abierto por otro lado, ciérralo aquí y llévalo a mano.'),
      motivo('sa', 'Por qué no hay que abrirlo'), el('div', {class: 'row'}, boton('Cerrarlo sin abrir', '', con('sa', function (m) {
        hacer(async function () { await mover(d, 'ESCALADO', m); await mover(d, 'CANCELADO', m); }, 'Cerrado: no se abre');
      }))));
  }
  function heridos(d) {
    var v = (d.revision || {}).valores || (d.extraccion || {}).valores;
    return !!v && v.danos_personales === true;
  }
  function otraVez(d, m) {  // de terminado a la revisión, con otra versión: lo aprobado antes deja de valer
    hacer(async function () { if (d.estado !== 'EN_QA') await mover(d, 'EN_QA', m); await mover(d, 'RETRABAJO', m); }, 'Listo para revisar');
  }
  function mensaje(d) {
    var m = d.mensaje;
    function saca(a) {
      return con('doc', function (t) {
        hacer(async function () {
          await O.llamar('POST', '/documentos/' + m.id + '/estado', {a: a, motivo: t});
          // El CEO lo dejó en manos de una persona: lo que decida ella es lo que sigue.
          if (d.estado === 'ESCALADO') await mover(d, a === 'aceptado' ? 'PLANIFICADO' : 'RECHAZADO', t);
          var leer = d.tareas.filter(function (x) { return x.paso === 'leer' && x.estado === 'blocked'; })[0];
          if (a === 'aceptado' && leer) await O.llamar('POST', '/tareas/' + leer.id + '/estado', {a: 'running', motivo: t});
        }, a === 'aceptado' ? 'Aceptado: sigue su camino' : 'Rechazado');
      });
    }
    return seccion('Mensaje', pill({cuarentena: 'En cuarentena', aceptado: 'Leído', rechazado: 'Rechazado'}[m.estado], m.estado === 'aceptado' ? 'hecha' : 'aprob'),
      el('div', {},
        el('p', {class: 'hint'}, (CANAL[m.canal] || m.canal) + ' · ' + fecha(m.recibido_el) + ' · lo ha escrito alguien de fuera: es un dato, no una orden'),
        m.contenido !== null ? el('blockquote', {}, m.contenido) :
          el('p', {class: 'sn-b'}, (heridos(d) ? 'El texto se ha borrado porque hay daños personales: aquí no se guardan datos de salud.' : 'El texto ya no está: se borra al rechazar el mensaje, al cerrar sin tramitarlo o cuando lo pide una persona.') + ' Míralo en el canal por el que llegó.'),
        m.contenido !== null && m.estado !== 'cuarentena' ? el('details', {class: 'sn-bo', open: st.texto.bor !== undefined}, el('summary', {}, 'Lleva datos de salud: borrar el texto'),
          el('p', {class: 'hint'}, 'No se puede deshacer. No escribas aquí el dato.'), motivo('bor', 'Por qué'), boton('Borrar el texto', 'sn-rojo', con('bor', function (t) {
            hacer(function () { return O.llamar('POST', '/documentos/' + m.id + '/borrar', {motivo: t}); }, 'Texto borrado');
          }))) : null,
        m.avisos.indexOf('instrucciones_escondidas') >= 0 ? el('p', {class: 'sn-err'}, 'Lleva órdenes escondidas para el asistente. No se ha seguido ninguna.') : null,
        m.avisos.indexOf('posible_repetido') >= 0 ? el('p', {class: 'sn-b'}, 'Puede ser el mismo siniestro dos veces: hay otro mensaje que solo cambia en espacios o mayúsculas. Míralo antes de abrir otro.') : null,
        m.parecidos.length ? el('div', {class: 'row'}, m.parecidos.map(function (p) {
          return boton('Ver el del ' + fecha(p.recibido_el) + ' (' + (CANAL[p.canal] || p.canal).toLowerCase() + ')', '', function () { elegir(p.encargo_id); });
        })) : null,
        m.avisos.length && m.estado === 'cuarentena' ? el('div', {class: 'sn-d'}, motivo('doc', 'Por qué'),
          el('div', {class: 'row'}, boton('Es un siniestro: aceptar el mensaje', 'p', saca('aceptado')), boton('Rechazar el mensaje', '', saca('rechazado')))) : null));
  }
  function mover(d, a, m) { return O.llamar('POST', '/encargos/' + d.id + '/estado', {a: a, motivo: m}); }
  function comprobar(d) {
    function dice(abierto) {
      return con('par2', function (m) {
        var n = (st.texto.num || '').trim();
        if (abierto && !n) { st.error = 'Escribe el número de parte que dio la aseguradora.'; pintar('num'); return; }
        hacer(function () {
          return O.llamar('POST', '/encargos/' + d.id + '/apertura-comprobada', {abierto: abierto, numero_parte: abierto ? n : null, motivo: m});
        }, abierto ? 'Anotado con su número' : 'Hay que aprobarlo otra vez');
      });
    }
    return seccion('¿Se abrió el parte?', null, el('div', {class: 'sn-d'},
      el('p', {}, 'Se llamó a la aseguradora y no consta cómo acabó. No se repite solo, para no abrir dos. Compruébalo y dilo aquí.'),
      el('label', {class: 'sn-m'}, 'Número de parte, si se abrió', el('input', {id: 'sn-num', type: 'text', maxlength: 100, value: st.texto.num || '',
        on: {input: function (e) { st.texto.num = e.target.value; }}})),
      motivo('par2', 'Cómo lo has comprobado'), el('div', {class: 'row'}, boton('Se abrió', 'p', dice(true)), boton('No se abrió', '', dice(false)))));
  }
  // Lo que se ha parado y espera a una persona: seguir, o cerrarlo.
  function parado(d) {
    if (/^(RECHAZADO|CANCELADO)$/.test(d.estado)) return null;  // ya está cerrado: «Que siga» no llevaba a ninguna parte (NV4)
    var t = d.tareas.filter(function (x) { return x.estado === 'blocked'; })[0], a = d.aprobacion;
    // Una aprobación que caducó: la tarea sigue en pausa y hay que volver a pedirla.
    if (!t && a && a.decision === 'caducada') t = d.tareas.filter(function (x) { return x.estado === 'needs_approval'; })[0];
    // Se llamó a la aseguradora y no consta cómo acabó: una persona dice qué pasó.
    if (t && t.paso === 'abrir' && a && a.intentada) return comprobar(d);
    var roto = d.espera.indexOf('plan_parado') >= 0;
    if (d.mensaje.estado === 'cuarentena' && d.mensaje.avisos.length) return null;  // se decide en el mensaje
    var hecho = !t && d.tareas.length && !d.se_puede_revisar_otra_vez && d.espera.indexOf('encargo') >= 0 && /^(PLANIFICADO|EN_EJECUCION|RETRABAJO)$/.test(d.estado);
    if (hecho) {
      return seccion('No queda nada por hacer', null, el('div', {class: 'sn-d'}, motivo('par2', 'Por qué se cierra'),
        el('div', {class: 'row'}, boton('Darlo por terminado', 'p', con('par2', function (m) {
          hacer(async function () { if (d.estado !== 'EN_EJECUCION') await mover(d, 'EN_EJECUCION', m); await mover(d, 'EN_QA', m); }, 'Terminado');
        })))));
    }
    var pregunta = d.estado === 'PENDIENTE_INFO';  // el CEO pregunta: con la respuesta, una persona dice que siga
    // Parado a mano, o reabierto con su plan: una persona dice que siga.
    var salida = d.tareas.length && {BLOQUEADO: ['EN_EJECUCION'], REABIERTO: ['EN_CLASIFICACION', 'PLANIFICADO'], EN_CLASIFICACION: ['PLANIFICADO']}[d.estado];
    if (d.estado !== 'ESCALADO' && !pregunta && !roto && !t && !salida) return null;
    function seguir(m) {
      hacer(async function () {
        if (salida) for (var i = 0; i < salida.length; i++) await mover(d, salida[i], m);
        if (pregunta) await mover(d, 'EN_CLASIFICACION', m);
        if (pregunta || d.estado === 'ESCALADO') await mover(d, 'PLANIFICADO', m);
        if (t) await O.llamar('POST', '/tareas/' + t.id + '/estado', {a: 'running', motivo: m});
      }, 'Sigue donde se quedó');
    }
    return seccion(roto ? 'La apertura se rechazó' : 'Lo tienes tú', null, el('div', {class: 'sn-d'},
      el('p', {}, roto ? 'No se abre el parte. Si hay un dato mal, vuelve a revisarlo y se aprueba otra vez; si no, ciérralo.' : 'No avanza solo. Cuando lo hayas aclarado, que siga; o ciérralo si lo llevas fuera de aquí.'),
      motivo('par2', 'Por qué'), el('div', {class: 'row'}, roto ? boton('Volver a revisarlo', 'p', con('par2', function (m) {
        otraVez(d, m);
      })) : boton('Que siga', 'p', con('par2', seguir)),
        t && t.paso === 'extraer' && !d.extraccion ? boton('Leerlo yo', '', con('par2', function (m) {
          hacer(function () { return O.llamar('POST', '/encargos/' + d.id + '/leer-a-mano', {motivo: m}); }, 'Rellena los datos y revísalo. El motivo no se guarda: aún no consta si hay heridos');
        })) : null,
        salida && d.estado !== 'BLOQUEADO' ? null : boton('Cerrarlo', '', con('par2', function (m) {
          hacer(function () { return mover(d, roto ? 'EN_QA' : 'CANCELADO', m); }, 'Cerrado');
        })))));
  }
  // El plazo del libro se acaba. Si ya estaba terminado (faltaba la póliza), se devuelve para revisarlo con lo que falta.
  function plazo(d) {
    if (!d.plazo_libro) return null;
    return el('div', {class: 'sn-err'}, el('p', {}, d.plazo_libro + '. Se anota al revisarlo, con la póliza y las fechas.'),
      d.estado === 'EN_QA' ? el('div', {class: 'sn-d'}, motivo('pla', 'Por qué'), el('div', {class: 'row'}, boton('Volver a revisarlo', 'p', con('pla', function (m) {
        otraVez(d, m);
      })))) : null);
  }
  // El borrador de carta (Q11): plantilla fija con lo revisado. Se aprueba y se copia; de aquí no sale nada.
  function carta(d) {
    var c = d.carta, yo = O.quien() || {}, mia = d.revision && d.revision.revisado_por === yo.usuario_id;
    var sinRol = (yo.roles || []).indexOf('aprobador') < 0, ap = c.decision && c.decision.decision === 'aprobada';
    function decide(si) {
      return con('car', function (m) {
        hacer(function () {
          return O.llamar('POST', '/encargos/' + d.id + '/carta', {huella: c.huella, decision: si ? 'aprobada' : 'rechazada', motivo: m});
        }, si ? 'Aprobada: cópiala y mándala tú' : 'Rechazada');
      });
    }
    return seccion('Carta', pill(ap ? 'Aprobada' : c.decision ? 'Rechazada' : 'Borrador', ap ? 'hecha' : c.decision ? 'rech' : 'aprob'), el('div', {},
      el('dl', {class: 'sn-p'}, el('dt', {}, 'Para'), el('dd', {}, c.para), el('dt', {}, 'Asunto'), el('dd', {}, c.asunto)),
      el('blockquote', {}, c.cuerpo),
      el('p', {class: 'hint'}, 'No se envía desde aquí. Antes de mandarla, rellena lo que va entre corchetes: ' + c.huecos.join(', ') + '.'),
      c.decision ? el('p', {}, (c.decision.nombre || 'Una persona') + ', ' + hora(c.decision.creado_en) + ': «' + c.decision.motivo + '»') : null,
      ap ? el('div', {class: 'row'}, boton('Copiar el texto', '', function () {
        navigator.clipboard.writeText(c.cuerpo).then(function () { O.toast('Copiado'); }, function () { O.toast('No se ha podido copiar: selecciónalo a mano'); });
      })) : c.decision ? (d.estado === 'EN_QA' ? el('div', {class: 'sn-d'}, el('p', {class: 'hint'}, 'Si los datos están mal, vuelve a revisarlo y saldrá otra carta.'),
        motivo('car', 'Por qué'), el('div', {class: 'row'}, boton('Volver a revisarlo', '', con('car', function (m) { otraVez(d, m); })))) : null) :
        mia ? el('p', {class: 'hint'}, 'Los datos los revisaste tú: la carta la tiene que aprobar otra persona.') :
          sinRol ? el('p', {class: 'hint'}, 'La aprueba una persona con permiso para aprobar.') :
            el('div', {class: 'sn-d'}, motivo('car', 'Por qué'), el('div', {class: 'row'}, boton('Aprobar la carta', 'g', decide(true)), boton('Rechazar', '', decide(false))))));
  }
  function pasos(d) {
    if (!d.tareas.length) return null;
    var orden = Object.keys(PASO);
    return el('ol', {class: 'sn-pasos', 'aria-label': 'Por dónde va'}, d.tareas.slice().sort(function (a, b) {
      return orden.indexOf(a.paso) - orden.indexOf(b.paso);
    }).map(function (t) {
      var e = t.omitida ? ['no hace falta', 'om'] : {succeeded: ['hecho', 'ok'], needs_approval: ['espera aprobación', 'es'], blocked: ['parado', 'no'],
        cancelled: ['cancelado', 'no'], running: ['en marcha', 'es'], queued: ['pendiente', '']}[t.estado] || [t.estado, ''];
      if (/CANCELADO|RECHAZADO/.test(d.estado) && !t.omitida && t.estado !== 'succeeded') e = ['no se hace', 'om'];
      if (t.paso === 'revisar' && d.espera.indexOf('paso_humano') >= 0) e = ['te espera', 'es'];
      return el('li', {class: e[1]}, el('b', {}, PASO[t.paso] || t.paso), el('small', {}, e[0]));
    }));
  }
  function rectificado(x) {  // la anotación no se cambia: se ve lo que se anotó y lo que vale ahora
    var t = Object.keys(x).map(function (k) {
      return k === 'corresponde' ? 'ya no corresponde al libro' : legible(k) + ': ' + valor(k, x[k][1]);
    });
    return 'Tras otra revisión, ' + t.join(' · ');
  }
  function libro(a) {
    return el('dl', {class: 'sn-p'}, [['Número', a.serie + '/' + a.numero], ['Póliza', a.poliza_numero], ['Ocurrió', fecha(a.fecha_ocurrencia)],
      ['Se declaró', fecha(a.fecha_declaracion)], ['Liquidado', a.fecha_liquidacion ? fecha(a.fecha_liquidacion) : 'Todavía no'],
      ['Reclamación', bonito(a.reclamacion)], ['Parte', a.numero_parte ? a.numero_parte + ' (inventado)' : 'Sin abrir']]
      .concat(Object.keys(a.rectificacion).length ? [['Rectificado', rectificado(a.rectificacion)]] : []).map(function (x) {
      return [el('dt', {}, x[0]), el('dd', {}, x[1])];
    }));
  }
  function detalle() {
    var d = st.d;
    if (!st.sel) return el('div', {class: 'sn-x'}, el('p', {class: 'hint sn-el'}, 'Elige un siniestro de la lista.'), cifras());
    if (!d) return el('div', {class: 'sn-x'}, el('p', {class: 'hint sn-v'}, st.error ? '' : 'Leyendo…'));
    var editar = d.espera.indexOf('paso_humano') >= 0 || d.se_puede_revisar_otra_vez, parada = d.tareas.filter(function (t) { return t.error; })[0], r = d.revision;
    // NX1: si no se pudo ni clasificar, el porqué solo estaba en la historia.
    var sinDecidir = !d.tareas.length && !d.decision && d.estado === 'ESCALADO' && d.historia.filter(function (h) { return h.despues === 'ESCALADO'; }).pop();
    // Quien aprueba lo encuentra debajo del mensaje, sin bajar toda la ficha (NV4).
    var yo = O.quien() || {}, primero = d.espera.indexOf('aprobacion') >= 0 && (yo.roles || []).indexOf('aprobador') >= 0 && d.revisores.indexOf(yo.usuario_id) < 0;
    var apertura = d.aprobacion ? seccion('Apertura en la aseguradora', pill('Simulada', 'cola'), aprobar(d)) : null;
    return el('div', {class: 'sn-x'},
      el('h2', {id: 'snTit', tabindex: '-1'}, d.titulo), pasos(d),
      sigueFuera(d.estado, d.espera[0], r && r.resultado.accion) ? el('p', {class: 'sn-b'}, 'El programa ha acabado su parte y no abre nada. Lo que queda lo hace una persona, fuera de aquí. El motivo está en «Reglas».') : null,
      parada ? el('p', {class: 'sn-err'}, 'Parado en «' + (PASO[parada.paso] || parada.paso) + '»: ' + parada.error) : null,
      !d.tareas.length && d.decision && d.decision.decision !== 'CONTINUAR' ? el('p', {class: 'sn-err'}, 'El CEO no lo deja seguir solo: ' + d.decision.motivo + '.') : null,
      sinDecidir ? el('p', {class: 'sn-err'}, 'Parado antes de empezar. ' + sinDecidir.motivo + '.') : null,
      plazo(d), parado(d), mensaje(d),
      primero ? apertura : null,
      d.extraccion ? seccion('Hechos', noConstan(d) ? pill(noConstan(d) + (noConstan(d) === 1 ? ' no consta' : ' no constan'), 'aprob') : null, hechos(d, editar)) : null,
      d.propuesta ? seccion('Reglas', null, reglas(r ? r.resultado : d.propuesta.resultado)) : null,
      editar ? seccion('Tu revisión', null, revisar(d)) : r ? seccion('Revisión', pill(bonito(r.decision), r.decision === 'devuelta' ? 'rech' : 'hecha'),
        el('p', {}, (r.nombre || 'Una persona') + ', ' + hora(r.creado_en) + ': «' + r.motivo + '»')) : null,
      primero ? null : apertura,
      d.carta ? carta(d) : null,
      d.libro ? seccion('Libro de siniestros', null, libro(d.libro)) : null,
      el('details', {class: 'sn-s'}, el('summary', {}, 'Historia (' + d.historia.length + ')'), el('ul', {class: 'sn-e'}, d.historia.map(function (h) {
        return el('li', {}, el('small', {}, hora(h.momento) + ' · ' + h.actor), el('br', {}), h.motivo);
      }))));
  }

  // ---- cifras (Q15) -------------------------------------------------------------------------
  function dura(m) {
    if (m < 1) return 'menos de un minuto';
    if (m < 90) return Math.round(m) + ' min';
    return m < 2880 ? (Math.round(m / 6) / 10).toLocaleString('es-ES') + ' h' : Math.round(m / 1440) + ' días';
  }
  function n(x, uno, varios) { return x + ' ' + (x === 1 ? uno : varios); }
  function cifra(titulo, grande, texto) {
    return el('section', {class: 'sn-q'}, el('h4', {}, titulo), el('p', {class: 'sn-n'}, grande), texto.map(function (t) { return t ? el('p', {}, t) : null; }));
  }
  function tiempo(t) {
    var de = dura(t.menor_min), a = dura(t.mayor_min);
    return t.casos === 1 ? 'Un solo caso.' : 'La mitad de los ' + t.casos + ' casos tardó eso o menos' + (de === a ? '.' : '; entre ' + de + ' y ' + a + '.');
  }
  function cifras() {
    var m = st.cifras; if (!m || !m.siniestros) return null;
    var t = m.tiempo, l = m.lectura, p = m.a_persona, ia = m.ia, eur = {style: 'currency', currency: 'EUR', maximumFractionDigits: 4};
    return el('div', {class: 'sn-cif'}, el('h3', {}, 'Cómo va'),
      !ia.simuladas ? null : el('p', {class: 'sn-b'}, 'Con ' + n(m.siniestros, 'siniestro inventado', 'siniestros inventados') + ' y una IA simulada, que no lee: devuelve lo que ya está anotado. Enseña qué se medirá, no cuánto acierta ni cuánto ahorra.'),
      el('div', {class: 'sn-qs'},
        cifra('De que llega a que se revisa', t.hasta_revisar ? dura(t.hasta_revisar.mediana_min) : 'Sin datos',
          t.hasta_revisar ? [tiempo(t.hasta_revisar), t.hasta_abrir ? 'Hasta abrir el parte: ' + dura(t.hasta_abrir.mediana_min) + ' (' + n(t.hasta_abrir.casos, 'caso', 'casos') + ').' : '',
            m.siniestros > t.hasta_revisar.casos ? n(m.siniestros - t.hasta_revisar.casos, 'no cuenta', 'no cuentan') + ': sin revisar, cerrados antes o devueltos.' : '',
            'Es tiempo de reloj, con las esperas. No es lo que trabaja una persona.'] : ['Todavía no se ha revisado ninguno.']),
        cifra('Leídos bien a la primera', m.revisados ? l.sin_tocar + ' de ' + m.revisados + ' (' + l.por_ciento_sin_tocar + ' %)' : 'Sin datos',
          m.revisados ? [l.completados ? n(l.completados, 'necesitó', 'necesitaron') + ' que una persona dijera algo que no estaba en el mensaje.' : '',
            l.corregidos ? n(l.corregidos, 'tenía', 'tenían') + ' un dato mal, y se corrigió.' : 'Ninguno tenía un dato mal.',
            l.a_mano ? n(l.a_mano, 'se leyó', 'se leyeron') + ' a mano.' : ''] : ['Se sabe cuando una persona los revisa.']),
        cifra('Coste de la IA por siniestro', ia.por_caso_eur === null ? 'No se sabe' : ia.por_caso_eur.toLocaleString('es-ES', eur),
          [ia.por_caso_eur !== null ? 'En total, ' + ia.coste_eur.toLocaleString('es-ES', eur) + ' en ' + n(ia.llamadas, 'lectura', 'lecturas') + '.' :
            ia.simuladas ? 'La IA es simulada y no cuesta nada. Se sabrá al medir con una de verdad.' : ia.llamadas ? 'Falta poner el precio del modelo.' : 'Todavía no ha leído nada.',
            !m.tope_ia ? '' : 'Como mucho, ' + m.tope_ia.eur.toLocaleString('es-ES', {style: 'currency', currency: 'EUR'}) + ' por siniestro' + (m.tope_ia.por_defecto ? ': es el tope que trae el programa, nadie ha puesto otro.' : '.') + ' Si no basta, sigue una persona.']),
        cifra('Los lleva una persona', p.casos + ' de ' + m.siniestros, [p.motivos.length ? el('ul', {class: 'sn-e'}, p.motivos.map(function (x) {
          return el('li', {}, x.motivo + ': ' + x.casos);
        })) : 'Ninguno por ahora.', p.motivos.length > 1 ? 'Un caso puede tener más de un motivo.' : ''])));
  }
  async function volver() {
    st.sel = ''; st.d = null; st.error = ''; pintar();
    try { await leer(); } catch (e) { st.error = legible(e.message); }
    pintar();
  }

  // ---- parada -------------------------------------------------------------------------------
  function parada() {
    var p = st.paradas[0];
    function cambiar(f, dicho) { return con('par', function (m) { hacer(function () { return f(m); }, dicho); }); }
    if (p) {
      var van = p.capacidad && p.capacidad !== 'aseguradora.abrir_parte' ? [] : st.lista.filter(function (x) { return x.por_abrir; });
      return el('div', {class: 'sn-par on', role: 'status'}, el('p', {}, el('b', {}, p.capacidad ? 'Parada: ' + p.capacidad : 'Todo parado'),
        ' desde el ' + hora(p.puesta_en) + ': «' + p.motivo + '». Los agentes no hacen nada' + (p.capacidad ? ' con esto.' : '; las personas sí pueden decidir.')),
        van.length ? el('p', {class: 'sn-b'}, el('b', {}, 'Al quitarla se ' + (van.length === 1 ? 'abre un parte ya aprobado' : 'abren ' + van.length + ' partes ya aprobados') + ': '),
          van.map(function (x) { return x.poliza || 'sin póliza'; }).join(', ') + '. Míralo' + (van.length === 1 ? '' : 's') + ' antes en «En marcha»: si ya está abierto, ciérralo.') : null,
        motivo('par', 'Por qué se quita'), boton('Quitar la parada', '', cambiar(function (m) { return O.llamar('POST', '/paradas/' + p.id + '/quitar', {motivo: m}); }, 'Parada quitada')));
    }
    return el('details', {class: 'sn-par', open: st.texto.par !== undefined}, el('summary', {}, 'Parar todo'),
      el('p', {class: 'hint'}, 'Los agentes dejan de trabajar en los siniestros de esta correduría hasta que una persona con permiso lo quite.'),
      motivo('par', 'Por qué'), boton('Parar todo', 'sn-rojo', cambiar(function (m) { return O.llamar('POST', '/paradas', {motivo: m}); }, 'Todo parado')));
  }

  // ---- vista --------------------------------------------------------------------------------
  var raiz = null;
  function pintar(foco) {
    if (!raiz || !raiz.isConnected) return;
    var l = raiz.querySelector('.sn-l'), x = raiz.querySelector('.sn-x'), cuerpo = raiz.querySelector('.sn');
    var arriba = [l ? l.scrollTop : 0, x ? x.scrollTop : 0, cuerpo ? cuerpo.scrollTop : 0], activo = foco ? 'sn-' + foco : (document.activeElement || {}).id;
    raiz.textContent = '';
    meter(raiz, [
      el('div', {class: 'dh'}, el('div', {}, el('h2', {}, 'Siniestros'), el('small', {}, 'Todo inventado. La inteligencia artificial y la aseguradora son simuladas.')),
        el('div', {class: 'spacer'}), st.ocupado ? el('span', {class: 'hint', role: 'status'}, 'Un momento…') : null,
        el('button', {class: 'btn x', id: 'cx', type: 'button'}, 'Cerrar')),
      st.error ? el('p', {class: 'sn-err sn-top', role: 'alert'}, st.error) : null,
      el('div', {class: 'sn' + (st.sel ? ' con' : '')}, el('div', {class: 'sn-iz'}, lista(), parada()),
        el('div', {class: 'sn-de'}, st.sel ? el('button', {type: 'button', class: 'btn sn-volver', on: {click: volver}}, 'Volver a la lista') : null, detalle()))]);
    [['.sn-l', 0], ['.sn-x', 1], ['.sn', 2]].forEach(function (p) { var n = raiz.querySelector(p[0]); if (n) n.scrollTop = arriba[p[1]]; });
    var f = activo && document.getElementById(activo); if (f && raiz.contains(f)) f.focus({preventScroll: !foco});
  }
  async function abrir() {
    raiz = O.abrir(); st.error = ''; pintar();
    try { await leer(); } catch (e) { st.error = legible(e.message); }
    pintar();
  }
  function montar(o) { O = o; var b = document.getElementById('bSin'); if (b) b.onclick = abrir; }
  function estado(activa) {
    ['bSin', 'mSin'].forEach(function (i) { var b = document.getElementById(i); if (b) b.hidden = !activa; });
    window.dispatchEvent(new Event('resize'));  // la barra puede pasar a dos filas: la vista se coloca debajo
    if (activa && O && !st.lista.length) leer().then(function () { pintar(); }).catch(function () { /* sin permiso o sin siniestros: el botón lo dirá */ });
    if (!activa) { st.leido = false; st.paradas = []; st.lista = []; st.d = null; st.sel = ''; st.cifras = null; contar(); if (raiz && raiz.isConnected && raiz.querySelector('.sn')) document.getElementById('cx').click(); }
  }

  var css = document.createElement('style');
  css.textContent = '.sn{display:grid;grid-template-columns:320px minmax(0,1fr);flex:1;min-height:0}' +
    '.sn-iz{display:flex;flex-direction:column;min-height:0;border-right:1px solid var(--hairline)}.sn-l{flex:1;overflow:auto;padding:12px}' +
    '.sn-f{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px}.sn-l ul{list-style:none;margin:0;padding:0;display:grid;gap:6px}' +
    '.sn-i{width:100%;text-align:left;border:1px solid var(--hairline);background:var(--paper);border-radius:12px;padding:10px 12px;cursor:pointer;display:grid;gap:5px}' +
    '.sn-i:hover{border-color:var(--ink-muted)}.sn-i[aria-current]{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink)}.sn-i small{color:var(--ink-muted);font-size:12.5px}.sn-i small.sn-pl{color:var(--crit)}' +
    '.sn-que{font-size:14px}.sn-r{display:flex;justify-content:space-between;gap:8px;align-items:center;font-size:13.5px}.sn-de{min-width:0;min-height:0;display:flex;flex-direction:column}' +
    '.sn-x{overflow:auto;padding:16px 20px 32px;flex:1}.sn-x>h2{margin:0 0 12px;font-size:19px;outline:none}.sn-v{padding:24px 4px}' +
    '.sn-cif{max-width:900px}.sn-cif h3{margin:14px 0 8px;font-size:17px}.sn-qs{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin-top:12px}.sn-q:last-child{grid-column:1/-1}.sn-q .sn-e{columns:2 260px;column-gap:32px}.sn-q .sn-e li{break-inside:avoid;margin:0 0 4px}' +
    '.sn-q{border:1px solid var(--hairline);background:var(--paper);border-radius:12px;padding:14px 16px;font-size:14px}.sn-q h4{margin:0;font-size:13px;color:var(--ink-muted);font-weight:600}.sn-q p{margin:4px 0}.sn-q .sn-n{font-size:22px;font-weight:600;margin:4px 0 8px;font-variant-numeric:tabular-nums}' +
    '.sn-pasos{list-style:none;margin:0 0 14px;padding:0;display:grid;grid-template-columns:repeat(6,1fr);gap:4px}.sn-pasos li{border-top:4px solid var(--hairline);padding-top:5px;font-size:13px}' +
    '.sn-pasos small{display:block;color:var(--ink-muted);font-size:12px}.sn-pasos .ok{border-color:var(--good)}.sn-pasos .es{border-color:var(--warn)}.sn-pasos .no{border-color:var(--crit)}.sn-pasos .om b{color:var(--ink-muted);font-weight:500}' +
    '.sn-s{border-top:1px solid var(--hairline);padding:14px 0;max-width:900px}.sn-s h3{margin:0 0 8px;font-size:15px;display:flex;gap:8px;align-items:center}.sn-s summary{cursor:pointer;font-weight:600}.sn-s p{margin:4px 0}' +
    '.sn-s blockquote{margin:8px 0;padding:12px 14px;background:var(--card);border:1px solid var(--hairline);border-radius:12px;white-space:pre-wrap;overflow-wrap:anywhere;max-width:70ch}' +
    '.sn-b{background:var(--warn-tint);border-radius:12px;padding:10px 12px}.sn-err{background:var(--crit-tint);color:var(--crit);border-radius:12px;padding:10px 12px;margin:8px 0}.sn-top{margin:10px 16px 0}' +
    '.sn-g h4{margin:12px 0 6px;font-size:13px;color:var(--ink-muted);font-weight:600}.sn-h{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:8px 12px}' +
    '.sn-c{display:flex;flex-direction:column;gap:3px;min-width:0}.sn-k{font-size:12.5px;color:var(--ink-muted)}.sn-c select,.sn-c input{font:inherit;color:var(--ink);background:var(--paper);border:1px solid var(--hairline);width:100%;padding:7px 9px;border-radius:10px;height:38px}.sn-val.nc{color:var(--warn)}' +
    '.sn-c small{font-size:12px;color:var(--ink-muted)}.sn-c.falta select,.sn-c.falta input{border-color:var(--warn);background:var(--warn-tint)}.sn-c.falta small{color:var(--warn)}.sn-c.cambia select,.sn-c.cambia input{border-color:var(--accent)}.sn-c.cambia .sn-val{font-weight:600}' +
    '.sn-a{font-size:15px}.sn-e{margin:6px 0;padding-left:18px;font-size:14px}.sn-e li{margin:4px 0}.sn-e small{color:var(--ink-muted)}.sn-d{display:grid;gap:10px;max-width:620px}.sn-m{display:grid;gap:4px;font-size:13px;color:var(--ink-muted)}.sn-m textarea{min-height:52px}' +
    '.sn-p{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:5px 16px;margin:6px 0 12px;font-size:14px}.sn-p dt{color:var(--ink-muted)}.sn-p dd{margin:0;overflow-wrap:anywhere}' +
    '.sn-par{border-top:1px solid var(--hairline);padding:12px;font-size:13.5px}.sn-par summary{cursor:pointer;font-weight:600}.sn-par .btn{margin-top:8px}.sn-par.on{background:var(--crit-tint)}.sn-par p{margin:4px 0 8px}.btn.sn-rojo{background:var(--crit);color:var(--surface)}' +
    '.sn-bo summary{cursor:pointer;font-size:13px;color:var(--ink-muted)}.sn-bo .btn{margin-top:8px}.sn-volver{display:none;margin:10px 16px 0;align-self:flex-start}' +
    '@media (max-width:900px){.sn{grid-template-columns:1fr}.sn-iz{border-right:0}.sn.con .sn-iz{display:none}.sn:not(.con){display:block;overflow:auto}.sn:not(.con) .sn-l,.sn:not(.con) .sn-x{overflow:visible}.sn:not(.con) .sn-el{display:none}.sn-volver{display:block}}' +
    '@media (max-width:560px){.sn-pasos{grid-template-columns:repeat(3,1fr);gap:8px 4px}.sn-x{padding:12px 14px 28px}}';
  document.head.appendChild(css);
  window.Siniestros = {montar: montar, estado: estado, abrir: abrir, piezas: {el: el, meter: meter, pill: pill, hora: hora, legible: legible}};
})();
