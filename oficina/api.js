/* Adaptador de la oficina con la API de Varios (N3b, M-041, D-028).
 *
 * - Solo se activa si la oficina se sirve desde la propia API (http://localhost:8000/oficina/) y /health responde.
 *   Como artefacto de Claude o abierta como archivo no hace nada: la oficina funciona como siempre (D-025).
 * - La oficina sigue guardando en su almacén (artefacto o navegador). Además, cada encargo se escribe en la API:
 *   alta, cambios de estado según encargo.json (camino más corto), petición de aprobación y decisión.
 * - El token va en sessionStorage (se borra al cerrar la pestaña). Es solo para desarrollo con datos inventados.
 * - Si la API rechaza algo (por ejemplo, aprobar lo que has pedido tú), la oficina lo avisa y no se fuerza nada.
 * - N3c: con la API, posponer, caducar y las piezas (tareas) se guardan en PostgreSQL. La caducidad la decide la API
 *   (la oficina no caduca por su cuenta lo que está en la API) y la oficina la lee cada minuto. Lo que llega de la API
 *   se puede decidir desde esta oficina si espera el OK, salvo que lo pidiera quien está conectado.
 * - S3b: «Entrar» usa el flujo de código de autorización con PKCE (RFC 7636, S256) contra el proveedor simulado de la
 *   API (`/idp-simulado`, solo en local) y después lee `/yo` para enseñar quién ha entrado. «Salir» borra el token.
 *   Con el proveedor real (D-033) cambian solo las direcciones de `ENTRADA`.
 * - R9 (29/12/2026), con el motor que retoma encargos (OF1): borrar un encargo lo cancela en la API y ya no vuelve como
 *   «Llega de la API»; un reintento no apunta en la auditoría pasos que nadie dio; lo que no se pudo guardar por un corte
 *   o porque caducó la entrada se apunta (`falta`) y se guarda solo al volver.
 */
(function () {
  'use strict';
  var CLAVE = 'varios-api-token';
  var CLAVE_PKCE = 'varios-api-pkce';
  var CLAVE_FALTA = 'varios-api-falta';     // encargos por guardar en la API: {id: quién}
  var CLAVE_BORRADOS = 'varios-api-borrados';  // encargos quitados de esta oficina: {id de la API: {estado, propio}}
  var ENTRADA = {autorizar: '/idp-simulado/authorize', token: '/idp-simulado/token', estado: '/idp-simulado/estado',
    cliente: 'oficina'};
  // Estado de la API al que corresponde cada estado de la oficina.
  var DESTINO = {cola: 'PLANIFICADO', prog: 'PLANIFICADO', marcha: 'EN_EJECUCION', maqueta: 'EN_EJECUCION',
    revision: 'EN_QA', preg: 'PENDIENTE_INFO', aprob: 'PENDIENTE_APROBACION', hecha: 'ENTREGADO', rech: 'RECHAZADO'};
  // Y al revés, para los encargos que llegan de la API sin estar en esta oficina.
  var DESDE_API = {RECIBIDO: 'preg', EN_CLASIFICACION: 'preg', PENDIENTE_INFO: 'preg', PLANIFICADO: 'prog',
    EN_EJECUCION: 'prog', BLOQUEADO: 'preg', EN_QA: 'prog', RETRABAJO: 'prog', ESCALADO: 'preg',
    PENDIENTE_APROBACION: 'aprob', ENTREGADO: 'hecha', CERRADO: 'hecha', RECHAZADO: 'rech', CANCELADO: 'rech',
    REABIERTO: 'preg'};
  var RIESGOS = {bajo: 1, medio: 1, alto: 1, critico: 1};
  // Estado de una pieza de la oficina → estado de la tarea en la API (objetos.json; la API valida cada paso).
  var PIEZA = {marcha: 'running', hecha: 'succeeded', rech: 'failed'};
  var DESDE_TAREA = {queued: 'marcha', running: 'marcha', needs_approval: 'preg', blocked: 'preg', succeeded: 'hecha',
    failed: 'rech', cancelled: 'rech'};
  var A = {activa: false, base: '', token: '', grafo: null, colas: {}, ops: null, avisado: {}, apis: {}, yo: '',
    sondeo: null, quien: null, entrada: false, enVuelo: {}, toques: {}, caducada: false, siniestros: null,
    falta: memoria('localStorage', CLAVE_FALTA), ultimoYo: '', borrados: memoria('localStorage', CLAVE_BORRADOS)};
  // N3d: estados en los que un encargo espera a una persona. Si otra persona u otra oficina lo deja en uno de ellos,
  // esta oficina lo enseña como pregunta y no lo mueve hasta que el socio responda.
  var FINALES = {CANCELADO: 'rech', RECHAZADO: 'rech'};
  var EN_MARCHA = {cola: 1, prog: 1, marcha: 1, revision: 1, maqueta: 1};
  var PIEZA_PARA = {blocked: 'está bloqueada', needs_approval: 'espera el OK de una persona', failed: 'ha fallado',
    cancelled: 'se ha cancelado'};

  function memoria(almacen, clave) {
    try { var o = JSON.parse(window[almacen].getItem(clave) || '{}'); return o && typeof o === 'object' && !Array.isArray(o) ? o : {}; } catch (e) { return {}; }
  }
  function recuerda(almacen, clave, o) { try { window[almacen].setItem(clave, JSON.stringify(o)); } catch (e) { /* sin almacén */ } }
  function pendiente(id, si) {
    if (!!A.falta[id] === !!si) return;
    if (si) A.falta[id] = A.ultimoYo || '?'; else delete A.falta[id];
    recuerda('localStorage', CLAVE_FALTA, A.falta);
  }
  // La entrada dura una hora: si caduca, se dice y se vuelve a «Entrar» (antes seguía diciendo «API · PostgreSQL» sin
  // guardar nada). Lo que cambie mientras tanto queda apuntado en `falta`.
  function caducaEntrada() {
    if (!A.activa) return;
    salir();
    A.caducada = true;
    A.ops.toast('Tu entrada ha caducado. Vuelve a entrar: lo que hagas mientras se guardará en la API al volver.');
  }

  function cab() { return {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + A.token}; }
  async function llamar(metodo, ruta, cuerpo) {
    var r = await fetch(A.base + ruta, {method: metodo, headers: cab(), body: cuerpo ? JSON.stringify(cuerpo) : undefined});
    var datos = null;
    try { datos = await r.json(); } catch (e) { datos = null; }
    if (r.status === 401) caducaEntrada();
    if (!r.ok) { var err = new Error((datos && datos.detail) || ('HTTP ' + r.status)); err.status = r.status; throw err; }
    return datos;
  }

  // Camino más corto entre dos estados con las transiciones libres (sin pasar por las que exigen aprobación).
  function camino(de, a) {
    if (de === a) return [];
    var vistos = {}, cola = [[de, []]];
    vistos[de] = 1;
    while (cola.length) {
      var x = cola.shift(), sig = A.grafo[x[0]] || [];
      for (var i = 0; i < sig.length; i++) {
        var s = sig[i];
        if (vistos[s] || s === 'PENDIENTE_APROBACION' || s === 'ENTREGADO') continue;
        var p = x[1].concat([s]);
        if (s === a) return p;
        vistos[s] = 1; cola.push([s, p]);
      }
    }
    return null;
  }

  async function sincronizar(t) {
    // Lo último que se sabe de este encargo en la API (la copia de `t` puede ser anterior a la última respuesta).
    var api = Object.assign({}, A.apis[t.id] || t.api || {}), cambio = false;
    // «Volver a hacerlo» sobre algo ya cerrado en la API: de ahí no se sale, así que se da de alta otra vez.
    if (api.id && FINALES[api.estado] && EN_MARCHA[t.status]) { apuntaBorrado(api.id, api.estado, true); api = {}; }
    if (!api.id) {
      var e = await llamar('POST', '/encargos', {titulo: (t.title || t.text || 'Encargo').slice(0, 300),
        descripcion: t.text || '', riesgo: RIESGOS[t.risk] ? t.risk : 'bajo'});
      api = {id: e.id, estado: e.estado, version: e.version}; cambio = true;
      A.ops.guardarApi(t.id, api);  // enseguida: si la página se cierra ahora, no se da de alta dos veces
    }
    A.apis[t.id] = api;  // cada paso que se da queda sabido aunque el siguiente falle
    // N3d: lo movió otra persona u otra oficina y el socio aún no ha respondido: no se toca hasta que responda.
    // Descartarlo (rech) sí se guarda: es una persona quien lo descarta desde la pregunta.
    if (t.externo && t.externo === api.estado && t.status !== 'rech') {
      A.apis[t.id] = api;
      if (cambio) A.ops.guardarApi(t.id, api);
      return;
    }
    var destino = DESTINO[t.status];
    // Una pregunta es una pregunta: si en la API ya espera a una persona (por ejemplo, ESCALADO tras caducar), no se
    // mueve para que coincida el nombre del estado; eso dejaría en la auditoría pasos que nadie dio.
    // Lo mismo si el estado de la API ya corresponde al de la oficina (por ejemplo, decidido en otra oficina), y una
    // pregunta también vale para un encargo devuelto a RETRABAJO: espera a que una persona decida cómo seguir.
    if (DESDE_API[api.estado] === t.status || (t.status === 'preg' && api.estado === 'RETRABAJO')) destino = api.estado;
    // R9: esperar un reintento, maquetar lo ya revisado o seguir desde Calidad no son pasos nuevos en la API, y lo
    // entregado aquí cuya aprobación caducó sigue entregado: no se vuelve a pedir el OK solo.
    if ((t.status === 'cola' && (api.estado === 'EN_EJECUCION' || api.estado === 'EN_QA')) ||
        (api.estado === 'EN_QA' && (t.status === 'maqueta' || (t.status === 'marcha' && t.avance))) ||
        (t.status === 'hecha' && api.estado === 'ESCALADO')) destino = api.estado;
    // Tres intentos sin terminar: una persona decide cómo seguir. No es que falte un dato.
    if (t.status === 'preg' && t.parado && api.estado === 'EN_EJECUCION') destino = 'ESCALADO';
    if (destino && destino !== api.estado) {
      var antes = api.estado;
      if (destino === 'PENDIENTE_APROBACION' || destino === 'ENTREGADO' || antes === 'PENDIENTE_APROBACION') {
        // Aprobaciones: a QA, pedir, y decidir. De PENDIENTE_APROBACION solo se sale decidiendo (Guía v1.4 §4):
        // rechazar o descartar es una decisión «rechazada» que va a RECHAZADO si la oficina lo da por descartado y,
        // si no, a RETRABAJO y después el camino libre hasta donde esté en la oficina.
        if (antes !== 'PENDIENTE_APROBACION') {
          for (var p of (camino(antes, 'EN_QA') || [])) { api.estado = (await mover(api.id, p, 'Oficina: ' + t.status)).estado; }
          if (api.estado === 'EN_QA') {
            var ap = await llamar('POST', '/encargos/' + api.id + '/aprobaciones', {motivo: 'La oficina pide el OK de un socio'});
            api.aprobacion = ap.id; api.estado = 'PENDIENTE_APROBACION'; api.pedida = new Date().toISOString();
            api.caduca = ap.caduca_en ? new Date(ap.caduca_en).toISOString() : ''; api.solicitadaPor = ap.solicitada_por;
          }
        }
        if (api.estado === 'PENDIENTE_APROBACION' && destino !== 'PENDIENTE_APROBACION' && api.aprobacion) {
          var aprobada = destino === 'ENTREGADO';
          // Solo cuenta como decisión lo que hace un socio en la oficina, no el modo demostración (D-019).
          var ult = (t.log || []).filter(function (l) {
            return (!api.pedida || l.t >= api.pedida) && /^(Aprobado|Rechazado|Descartado) por un socio/.test(l.m || '');
          }).slice(-1)[0];
          if (!ult) {
            aviso(t.id, 'En la API, «' + (t.title || '').slice(0, 40) + '» sigue pendiente del OK de un socio.');
            A.apis[t.id] = api;
            if (cambio || api.estado !== antes) A.ops.guardarApi(t.id, api);
            return;
          }
          if (api.rehusada === api.aprobacion) return;
          try {
            var siRechaza = destino === 'RECHAZADO' ? 'RECHAZADO' : 'RETRABAJO';
            await llamar('POST', '/aprobaciones/' + api.aprobacion + '/decision',
              {decision: aprobada ? 'aprobada' : 'rechazada', motivo: ult.m, si_rechaza: siRechaza});
            api.estado = aprobada ? 'ENTREGADO' : siRechaza; api.aprobacion = ''; api.caduca = '';
            if (!aprobada) for (var q of (camino(api.estado, destino) || [])) { api.estado = (await mover(api.id, q, 'Oficina: ' + t.status)).estado; }
          } catch (err) {
            if (err.status === 403) {
              api.rehusada = api.aprobacion; cambio = true;
              aviso(t.id, 'La API no acepta esta decisión: ' + err.message + '. Queda pendiente del OK de otra persona.');
            }
            else throw err;
          }
        }
      } else {
        var ruta = camino(antes, destino);
        if (ruta) for (var r of ruta) { api.estado = (await mover(api.id, r, 'Oficina: ' + t.status)).estado; }
      }
      cambio = cambio || api.estado !== antes;
    }
    if (await posponer(t, api)) cambio = true;
    A.apis[t.id] = api;
    if (cambio) A.ops.guardarApi(t.id, api);
  }

  // Posponer (N3c): si la oficina lo ha pospuesto y la API aún no lo sabe, se guarda allí. Devuelve si cambió algo.
  async function posponer(t, api) {
    if (!t.pospuesto || !api.id || api.pospuesto === t.pospuesto || new Date(t.pospuesto) <= new Date()) return false;
    try {
      await llamar('POST', '/encargos/' + api.id + '/posponer', {hasta: t.pospuesto, motivo: 'Pospuesto en la oficina'});
      api.pospuesto = t.pospuesto; return true;
    } catch (err) {
      if (err.status === 409 || err.status === 403) {
        api.pospuesto = t.pospuesto;  // no se reintenta en bucle
        aviso(t.id, 'La API no ha guardado el aplazamiento: ' + err.message);
        return true;
      }
      throw err;
    }
  }

  // Lo que llega de la API (otra oficina u otra persona): solo se pospone o se decide, nunca se crea ni se mueve.
  async function sincronizarLectura(t) {
    var api = Object.assign({}, A.apis[t.id] || t.api || {}), cambio = await posponer(t, api);
    if (api.estado === 'PENDIENTE_APROBACION' && api.aprobacion && api.rehusada !== api.aprobacion &&
        (t.status === 'hecha' || t.status === 'rech' || t.status === 'prog')) {
      var ult = (t.log || []).filter(function (l) {
        return (!api.pedida || l.t >= api.pedida) && /^(Aprobado|Rechazado|Descartado) por un socio/.test(l.m || '');
      }).slice(-1)[0];
      if (ult) {
        var aprobada = t.status === 'hecha', siRechaza = t.status === 'rech' ? 'RECHAZADO' : 'RETRABAJO';
        try {
          await llamar('POST', '/aprobaciones/' + api.aprobacion + '/decision',
            {decision: aprobada ? 'aprobada' : 'rechazada', motivo: ult.m, si_rechaza: siRechaza});
          api.estado = aprobada ? 'ENTREGADO' : siRechaza; api.aprobacion = ''; api.caduca = ''; cambio = true;
        } catch (err) {
          if (err.status !== 403) throw err;
          api.rehusada = api.aprobacion;
          A.apis[t.id] = api;
          // Vuelve a como está en la API: la decisión no se ha tomado.
          A.ops.actualizar(t.id, {status: 'aprob', api: api}, 'La API no acepta la decisión: ' + err.message);
          aviso(t.id, 'La API no acepta esta decisión: ' + err.message + '. Sigue pendiente del OK de otra persona.');
          return;
        }
      }
    }
    A.apis[t.id] = api;
    if (cambio) A.ops.guardarApi(t.id, api);
  }

  // Piezas de un encargo en equipo → tareas del encargo en la API (N3c). La clave de idempotencia es el id de la
  // pieza, así que repetir no duplica.
  async function sincronizarPieza(t) {
    var padre = A.ops.tareas()[t.parent], papi = (padre && (A.apis[padre.id] || padre.api)) || {};
    if (!papi.id) return;  // el encargo no está en la API (se creó antes de conectar)
    var api = Object.assign({}, A.apis[t.id] || t.api || {}), cambio = false;
    if (!api.id) {
      var n = await llamar('POST', '/encargos/' + papi.id + '/tareas', {titulo: (t.title || 'Pieza').slice(0, 300),
        responsable: String(t.agent || 'agente').slice(0, 200), clave_idempotencia: 'oficina:' + t.id});
      api = {id: n.id, estado: n.estado, tarea: 1}; cambio = true;
    }
    var destino = PIEZA[t.status];
    if (destino === 'failed' && api.estado === 'queued') destino = 'cancelled';
    // N3d: si la API ya está en un estado que corresponde al de la pieza (lo movió otra oficina), no se mueve.
    if (api.estado !== 'queued' && DESDE_TAREA[api.estado] === t.status) destino = api.estado;
    var pasos = !destino || destino === api.estado ? [] :
      (api.estado === 'queued' && destino !== 'running' && destino !== 'cancelled') ? ['running', destino] : [destino];
    for (var p of pasos) {
      // La clave lleva el número de paso: así, si otra oficina la bloquea y después se reanuda, «running» no reutiliza
      // la clave de la primera vez (que devolvería 422). Un reintento del mismo paso usa la misma clave.
      api.estado = (await llamar('POST', '/tareas/' + api.id + '/estado', {a: p, motivo: 'Oficina: pieza ' + t.status,
        clave_idempotencia: 'oficina:' + t.id + ':' + p + ':' + (api.n || 0)})).estado;
      api.n = (api.n || 0) + 1;
      cambio = true;
    }
    A.apis[t.id] = api;
    if (cambio) A.ops.guardarApi(t.id, api);
  }
  function mover(id, a, motivo) { return llamar('POST', '/encargos/' + id + '/estado', {a: a, motivo: motivo}); }
  function aviso(id, m) { if (A.avisado[id + m]) return; A.avisado[id + m] = 1; A.ops.toast(m); }

  // Cola por encargo: los cambios de un mismo encargo se aplican en orden.
  function guardar(col, t) {
    if (col !== 'tasks' || !t || !t.id || t.ext) return;
    if (t.piece && t.apiLectura) return;  // piezas que llegan de la API: solo se muestran
    if (!A.activa) { if (A.caducada) pendiente(t.id, true); return; }
    // Las piezas van en la cola de su encargo: así la tarea se crea después del encargo y en orden con él.
    var cola = t.piece ? t.parent : t.id;
    if (!cola) return;
    var hacer = t.piece ? sincronizarPieza : t.apiLectura ? sincronizarLectura : sincronizar;
    pendiente(t.id, true);  // hasta que la API conteste: si la página se cierra a mitad, se termina al volver
    return enCola(cola, function () {
      return hacer(t).then(function () { pendiente(t.id, false); }, function (err) {
        // Un corte, un error del servidor, la entrada caducada o un estado que ya había cambiado: se repite al leer.
        if (!err.status || err.status >= 500 || err.status === 401 || err.status === 409) pendiente(t.id, true);
        else pendiente(t.id, false);
        if (err.status === 401) return;  // ya se ha dicho que la entrada ha caducado
        aviso(t.id, 'No se ha podido guardar «' + (t.title || '').slice(0, 40) + '» en la API: ' + err.message +
          (A.falta[t.id] ? '. Se volverá a intentar.' : ''));
      });
    });
  }
  function enCola(cola, hacer) {
    var previa = A.colas[cola] || Promise.resolve();
    A.enVuelo[cola] = (A.enVuelo[cola] || 0) + 1;
    A.toques[cola] = (A.toques[cola] || 0) + 1;
    A.colas[cola] = previa.then(hacer).catch(function () { /* ya avisado; la cola sigue */ })
      .then(function () { A.enVuelo[cola] -= 1; });
    return A.colas[cola];
  }

  // R9: lo que se borra aquí. Lo propio se cancela en la API; lo que llegó de ella solo se quita de esta oficina, y
  // vuelve si alguien lo cambia. Lo que espera un OK no se puede cancelar sin decidirlo: allí caduca solo.
  function apuntaBorrado(id, estado, propio) {
    A.borrados[id] = {estado: estado, propio: propio ? 1 : 0};
    var ids = Object.keys(A.borrados);
    ids.slice(0, Math.max(0, ids.length - 1000)).forEach(function (k) { delete A.borrados[k]; });
    recuerda('localStorage', CLAVE_BORRADOS, A.borrados);
  }
  async function cancelar(id, estado) {
    if (FINALES[estado] || estado === 'PENDIENTE_APROBACION' || estado === 'ENTREGADO' || estado === 'CERRADO') return;
    for (var p of (camino(estado, 'CANCELADO') || [])) await mover(id, p, 'Borrado en la oficina por quien lo pidió');
  }
  function borrar(t) {
    if (!t || !t.id || t.ext) return;
    pendiente(t.id, false);
    if (!A.activa) {  // sin conexión se apunta igual: al volver a leer se cancela
      if (t.api && t.api.id && !t.piece) apuntaBorrado(t.api.id, t.api.estado, !t.apiLectura);
      return;
    }
    if (t.piece && t.apiLectura) return;
    return enCola(t.piece ? t.parent : t.id, async function () {
      pendiente(t.id, false);
      var api = A.apis[t.id] || t.api || {};
      if (!api.id) return;
      if (t.piece) {
        if (api.estado === 'queued' || api.estado === 'running') {
          await llamar('POST', '/tareas/' + api.id + '/estado', {a: 'cancelled', motivo: 'Borrada en la oficina',
            clave_idempotencia: 'oficina:' + t.id + ':cancelled:' + (api.n || 0)});
        }
        return;
      }
      apuntaBorrado(api.id, api.estado, !t.apiLectura);
      if (!t.apiLectura) await cancelar(api.id, api.estado);
    });
  }

  function iso(x) { return x ? new Date(x).toISOString() : ''; }

  // Lo que la oficina tiene que saber de la aprobación y el aplazamiento que guarda la API (N3c).
  function deApi(e, api) {
    var ap = e.aprobacion, pend = ap && ap.decision === 'pendiente';
    return Object.assign({}, api, {id: e.id, estado: e.estado, version: e.version,
      aprobacion: pend ? ap.id : '', caduca: pend ? iso(ap.caduca_en) : '', solicitadaPor: pend ? ap.solicitada_por : '',
      pedida: pend ? iso(ap.creado_en) : (api.pedida || ''), pospuesto: iso(e.pospuesto_hasta)});
  }

  // N3d: quién lo movió, dicho para una persona. El nombre sale de la API (la base), no del token.
  function quienCambio(uc) {
    if (!uc) return 'Otra persona';
    if (uc.actor === A.yo) return 'Tú, desde otra oficina,';
    if (/^sistema:/.test(uc.actor || '')) return 'La API';
    return uc.nombre || 'Otra persona';
  }

  // Un encargo de esta oficina que otra persona u otra oficina ha movido en la API. Se enseña como pregunta (o como
  // rechazado si lo cancelaron) y no se mueve hasta que el socio responda. No se pierde lo que tenía: la pregunta
  // anterior se conserva y el texto, el resultado y las notas no se tocan. Nunca decide ni aprueba nada.
  function cambioAjeno(t, e, previo, c) {
    var uc = e.ultimo_cambio, txt = quienCambio(uc) + ' lo ha pasado de ' + previo + ' a ' + e.estado +
      (uc && uc.motivo ? ': «' + uc.motivo + '»' : '') + '.';
    if (FINALES[e.estado]) {
      Object.assign(c, {status: FINALES[e.estado], caduca: null});
    } else if (e.estado === 'ENTREGADO' || e.estado === 'CERRADO') {
      Object.assign(c, {status: 'hecha', caduca: null});
    } else {
      var antes = t.status === 'preg' && t.question ? '\n\nLo que se preguntaba antes: ' + t.question : '';
      Object.assign(c, {status: 'preg', externo: e.estado, question: txt + ' No se ha aprobado ni enviado nada. ' +
        'Revísalo y responde para seguir; hasta entonces esta oficina no lo mueve.' + antes});
    }
    A.ops.actualizar(t.id, c, 'Cambiado fuera de esta oficina: ' + txt);
    aviso(t.id + e.estado + (uc ? uc.momento : ''), '«' + (t.title || '').slice(0, 40) + '»: ' + txt);
  }

  // Las piezas de un encargo de esta oficina que otra persona u otra oficina ha bloqueado, parado o cancelado.
  function piezasAjenas(t, e, todas) {
    (e.tareas || []).forEach(function (x) {
      var p = Object.values(todas).find(function (y) { return y.piece && y.parent === t.id && y.api && y.api.id === x.id; });
      if (!p) return;
      var conocido = (A.apis[p.id] || p.api || {}).estado;
      if (!conocido || conocido === x.estado) return;
      var papi = Object.assign({}, A.apis[p.id] || p.api, {estado: x.estado});
      A.apis[p.id] = papi;
      A.ops.actualizar(p.id, {status: DESDE_TAREA[x.estado] || 'marcha', api: papi});
      if (!PIEZA_PARA[x.estado]) return;
      var uc = x.ultimo_cambio, txt = 'La pieza «' + (x.titulo || '').slice(0, 60) + '» ' + PIEZA_PARA[x.estado] +
        ' (' + quienCambio(uc).replace(/,$/, '') + (uc && uc.motivo ? ': «' + uc.motivo + '»' : '') + ').';
      var actual = A.ops.tareas()[t.id] || t;
      var antes = actual.status === 'preg' && actual.question ? '\n\nLo que se preguntaba antes: ' + actual.question : '';
      A.ops.actualizar(t.id, {status: 'preg', externo: (A.apis[t.id] || {}).estado || e.estado, question: txt +
        ' No se ha aprobado nada. Revísalo y responde para seguir.' + antes}, 'Pieza cambiada fuera de esta oficina: ' + txt);
      aviso(p.id + x.estado + (uc ? uc.momento : ''), '«' + (t.title || '').slice(0, 40) + '»: ' + txt);
    });
  }

  function volando() { return Object.keys(A.enVuelo).some(function (k) { return A.enVuelo[k] > 0; }); }
  function otrosToques(antes) { return Object.keys(A.toques).some(function (k) { return A.toques[k] !== (antes[k] || 0); }); }

  async function leer() {
    // Repaso del 29/11: lo que esta oficina guarde mientras la lectura va y vuelve no sale en ella. Sin esto, un cambio
    // propio que termina antes de que llegue la respuesta se tomaba por uno ajeno (aviso falso, pregunta y A.apis viejo).
    var toquesAntes = Object.assign({}, A.toques), volandoAntes = volando();
    // R9: los siniestros se llevan en su bandeja, que enseña el mensaje, los datos y el parte. Aquí salían repetidos y se
    // podía dar el OK sin verlos. Si esta lista falla, vale la última.
    if (window.Siniestros) {
      try {
        var sin = {};
        (await llamar('GET', '/siniestros')).siniestros.forEach(function (x) { sin[x.id] = x.te_toca === false ? '' : x.espera || ''; });
        A.siniestros = sin;
      } catch (e) { if (!A.activa) throw e; }
    }
    var enBandeja = A.siniestros || {};
    var lista = await llamar('GET', '/encargos'), todas = A.ops.tareas(), locales = {};
    Object.values(todas).forEach(function (t) { if (t.api && t.api.id && !t.piece) locales[t.api.id] = t; });
    lista.forEach(function (e) {
      var t = locales[e.id], ap = e.aprobacion, caducada = ap && ap.decision === 'caducada' && e.estado === 'ESCALADO';
      var pos = iso(e.pospuesto_hasta);
      // Foto anterior a un cambio de esta oficina: se ignora este encargo y lo pone al día el siguiente sondeo. También
      // los que llegan de la API: si no, una decisión recién enviada volvía un momento a «espera tu OK».
      if (t && (A.toques[t.id] || 0) !== (toquesAntes[t.id] || 0)) return;
      if (e.id in enBandeja && (!t || t.apiLectura)) { if (t) A.ops.quitar(t.id); return; }
      var uc = e.ultimo_cambio, fuera = A.borrados[e.id];
      if (!t && fuera && (fuera.propio || fuera.estado === e.estado)) {
        // Se borró sin conexión o a medias: se termina de cancelar, si nadie más lo ha tocado.
        if (fuera.propio && uc && uc.actor === A.yo && !volando()) cancelar(e.id, e.estado).catch(function () {});
        return;
      }
      if (fuera) { delete A.borrados[e.id]; recuerda('localStorage', CLAVE_BORRADOS, A.borrados); }
      // Un alta propia que aún no se ha apuntado en su encargo no es uno «que llega de la API».
      if (!t && e.autor_id === A.yo && (volandoAntes || volando() || otrosToques(toquesAntes))) return;
      if (t && !t.apiLectura) {
        var previo = (A.apis[t.id] || t.api || {}).estado, ocupado = A.enVuelo[t.id] > 0;
        var api = deApi(e, t.api);
        if (!api.aprobacion && t.api.aprobacion && !caducada) api.aprobacion = t.api.aprobacion;
        A.apis[t.id] = api;
        var c = {api: api};
        if (api.caduca && t.status === 'aprob') c.caduca = api.caduca;  // en lo demás la oficina lo quita: se reescribía cada minuto
        if (pos) c.pospuesto = pos;
        else if (t.pospuesto && t.api.pospuesto === t.pospuesto) c.pospuesto = null;  // la API lo retiró
        var decidida = ap && (ap.decision === 'aprobada' || ap.decision === 'rechazada') && t.status === 'aprob' &&
          e.estado !== 'PENDIENTE_APROBACION' && t.api.aprobacion === ap.id;
        if (decidida) {
          // La decidió otra oficina: esta oficina se pone al día y no la vuelve a pedir ni reabre el encargo.
          api.aprobacion = '';
          var st = ap.decision === 'aprobada' ? 'hecha' : e.estado === 'RECHAZADO' ? 'rech' : 'preg';
          Object.assign(c, {status: st, caduca: null});
          if (st === 'preg') c.question = 'Otra persona lo devolvió para rehacerlo: ' + (ap.motivo || 'sin motivo') + '. Decide cómo seguir.';
          A.ops.actualizar(t.id, c, 'Decidido en la API por otra persona (' + ap.decision + '): ' + (ap.motivo || ''));
        } else if (caducada && t.status === 'aprob') {
          Object.assign(c, {status: 'preg', caducada: iso(ap.decidida_en), caduca: null, question: 'La aprobación ' +
            'caducó sin que nadie la decidiera. No se ha aprobado ni enviado nada. Revísala y decide si sigue.'});
          A.ops.actualizar(t.id, c, 'Caducada la aprobación en la API: no continúa, vuelve a Inicio');
        } else if (caducada && t.status === 'hecha') {
          A.ops.actualizar(t.id, c, 'La aprobación en la API caducó sin que nadie la decidiera. Aquí sigue entregado');
        } else if (!ocupado && A.falta[t.id] === A.yo && uc && uc.actor === A.yo) {
          A.ops.actualizar(t.id, c);  // es el paso propio que se quedó a medias: abajo se termina de guardar
        } else if (!ocupado && previo && e.estado !== previo) {
          cambioAjeno(t, e, previo, c);
        } else if (!ocupado && t.externo && t.externo === e.estado && t.status !== 'preg' &&
            t.status !== 'rech') {
          // Algo de esta oficina (no el socio) lo ha sacado de la pregunta: vuelve a ella hasta que responda una persona.
          c.status = 'preg';
          A.ops.actualizar(t.id, c, 'Sigue cambiado fuera de esta oficina: espera tu respuesta');
        } else A.ops.actualizar(t.id, c);
        if (!ocupado) piezasAjenas(t, e, todas);
        return;
      }
      var st = DESDE_API[e.estado] || 'preg', id = A.ops.importar(e, st), cambios = {status: st, api: deApi(e, (t && t.api) || {}),
        pospuesto: pos || null, caduca: (ap && ap.decision === 'pendiente') ? iso(ap.caduca_en) : null};
      if (caducada) cambios.question = 'La aprobación caducó sin que nadie la decidiera (API). No se ha aprobado nada.';
      A.apis[id] = cambios.api;
      var piezas = (e.tareas || []).map(function (x) {
        var pid = 'api-t-' + x.id;
        A.ops.importarPieza(pid, id, x, DESDE_TAREA[x.estado] || 'marcha');
        return pid;
      });
      if (piezas.length) cambios.pieces = piezas;
      A.ops.actualizar(id, cambios);
    });
    // Lo que no se pudo guardar en su momento, los encargos antes que sus piezas.
    Object.keys(A.falta).filter(function (id) { return A.falta[id] === A.yo; }).map(function (id) { return A.ops.tareas()[id] || {falta: id}; }).sort(function (a, b) {
      return (a.piece ? 1 : 0) - (b.piece ? 1 : 0);
    }).forEach(function (t) {
      if (t.falta) pendiente(t.falta, false); else if (!(A.enVuelo[t.piece ? t.parent : t.id] > 0)) guardar('tasks', t);
    });
    return lista.length;
  }

  async function conectar(token) {
    A.token = token;
    var def = await llamar('GET', '/definiciones/encargo');
    A.grafo = def.transiciones; A.activa = true; A.caducada = false;
    try { sessionStorage.setItem(CLAVE, token); } catch (e) { /* sin almacén: vale para esta visita */ }
    // Quién ha entrado lo dice la API (`/yo`, con nombre y roles de la base), no lo que se lea del token.
    A.quien = await llamar('GET', '/yo');
    A.yo = A.ultimoYo = A.quien.usuario_id || '';
    var n = await leer();
    A.ops.estado();
    // La caducidad la decide la API: se vuelve a leer cada minuto para que la oficina la vea sin recargar.
    if (!A.sondeo) A.sondeo = setInterval(function () { if (A.activa) leer().catch(function () {}); }, 60000);
    return n;
  }

  function b64url(bytes) {
    var t = '';
    for (var i = 0; i < bytes.length; i++) t += String.fromCharCode(bytes[i]);
    return btoa(t).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  function vuelta() { return location.origin + location.pathname; }

  // S3b: «Entrar». PKCE con S256: verificador aleatorio de 43 caracteres y reto = base64url(SHA-256(verificador)).
  async function entrar() {
    var verificador = b64url(crypto.getRandomValues(new Uint8Array(32)));
    var reto = b64url(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verificador))));
    var estado = b64url(crypto.getRandomValues(new Uint8Array(16)));
    sessionStorage.setItem(CLAVE_PKCE, JSON.stringify({v: verificador, s: estado}));
    var q = new URLSearchParams({response_type: 'code', client_id: ENTRADA.cliente, redirect_uri: vuelta(),
      state: estado, code_challenge: reto, code_challenge_method: 'S256'});
    location.assign(A.base + ENTRADA.autorizar + '?' + q.toString());
  }

  // A la vuelta del proveedor: comprueba `state`, canjea el código con el verificador y limpia la dirección.
  async function volverDeEntrar() {
    var q = new URLSearchParams(location.search);
    if (!q.get('code')) return '';
    history.replaceState(null, '', location.pathname + location.hash);
    var guardado = null;
    try { guardado = JSON.parse(sessionStorage.getItem(CLAVE_PKCE) || 'null'); } catch (e) { guardado = null; }
    sessionStorage.removeItem(CLAVE_PKCE);
    if (!guardado || guardado.s !== q.get('state')) throw new Error('la vuelta no corresponde a esta entrada');
    var r = await fetch(A.base + ENTRADA.token, {method: 'POST', body: new URLSearchParams({
      grant_type: 'authorization_code', code: q.get('code'), redirect_uri: vuelta(), client_id: ENTRADA.cliente,
      code_verifier: guardado.v})});
    var d = await r.json().catch(function () { return {}; });
    if (!r.ok || !d.access_token) throw new Error(d.error_description || 'el proveedor no ha dado el token');
    return d.access_token;
  }

  function salir() {
    try { sessionStorage.removeItem(CLAVE); } catch (e) { /* nada guardado */ }
    if (A.sondeo) { clearInterval(A.sondeo); A.sondeo = null; }
    A.token = ''; A.activa = false; A.quien = null; A.yo = ''; A.caducada = false; A.siniestros = null;
    if (A.ops) A.ops.estado();
  }

  async function iniciar(ops) {
    A.ops = ops;
    if (!/^https?:$/.test(location.protocol) || location.pathname.indexOf('/oficina') !== 0) return false;
    A.base = location.origin;
    try { var r = await fetch(A.base + '/health'); if (!r.ok) return false; } catch (e) { return false; }
    try { A.entrada = (await fetch(A.base + ENTRADA.estado)).ok; } catch (e) { A.entrada = false; }
    var token = '';
    try { token = await volverDeEntrar(); A.recien = !!token; } catch (e) { ops.toast('No se ha podido entrar: ' + e.message); }
    var m = /(?:^#|&)token=([^&]+)/.exec(location.hash || '');
    if (m) { token = decodeURIComponent(m[1]); history.replaceState(null, '', location.pathname + location.search); }
    if (!token) { try { token = sessionStorage.getItem(CLAVE) || ''; } catch (e) { token = ''; } }
    A.disponible = true;
    ops.estado();
    if (!token) return false;
    try { await conectar(token); return true; } catch (e) {
      // Un token caducado o rechazado no se queda guardado en la pestaña (repaso del 28/11): se vuelve a «Entrar».
      try { sessionStorage.removeItem(CLAVE); } catch (x) { /* sin almacén */ }
      A.token = ''; A.activa = false; ops.toast('La API no acepta el token: ' + e.message); ops.estado(); return false;
    }
  }

  window.VariosAPI = {
    iniciar: iniciar, guardar: guardar, borrar: borrar, conectar: conectar, leer: leer, entrar: entrar, salir: salir,
    // S3b: quién ha entrado según la API (`/yo`) y si hay un proveedor de entrada en esta dirección.
    quien: function () { return A.quien; }, entradaDisponible: function () { return !!A.entrada; },
    activa: function () { return A.activa; }, disponible: function () { return !!A.disponible; },
    // Quién está conectado (su identificador según `/yo`), solo para avisar en pantalla: quien manda es la API.
    yo: function () { return A.yo; },
    // Si la API guarda la caducidad de este encargo, la oficina no lo caduca por su cuenta.
    caducaEnApi: function (t) { return A.activa && !!(t && t.api && t.api.id && (t.api.aprobacion || t.apiLectura)); },
    // R9: cuántos siniestros esperan a una persona, para que Inicio lo diga.
    siniestrosEsperan: function () { var s = A.siniestros || {}; return Object.keys(s).filter(function (k) { return s[k]; }).length; },
    // NV4: si se acaba de pulsar «Entrar» (no al recargar), la oficina abre lo que le espera a esa persona.
    recienEntrado: function () { return !!A.recien; },
    // Q7: la bandeja de siniestros (siniestros.js) habla con la API por aquí, con el mismo token.
    llamar: llamar,
    _camino: function (de, a, grafo) { var g = A.grafo; A.grafo = grafo; try { return camino(de, a); } finally { A.grafo = g; } }
  };
})();
