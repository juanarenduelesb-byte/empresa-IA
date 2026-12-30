// Datos inventados y reglas de la demo de clubes. Todo es función de la hora `t` (minutos desde las 00:00),
// así que arrastrar la hora hacia delante o hacia atrás da siempre lo mismo.
export const azar = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 };
export const hhmm = t => { t = Math.round(t); return Math.floor(t / 60) % 24 + ':' + String((t % 60 + 60) % 60).padStart(2, '0') };
export const eur = n => n.toLocaleString('es-ES', { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 }) + ' €';
const NOM = 'Lucía,Marcos,Carmen,Diego,Elena,Pablo,Marta,Hugo,Irene,Álex,Nuria,Sergio,Paula,Javier,Clara,Andrés,Sara,Rubén,Teresa,Iván,Beatriz,Óscar,Julia,Tomás,Alba,Raúl,Inés,Gonzalo,Rocío,Víctor'.split(',');
const APE = 'Soler,Vidal,Rueda,Peña,Cano,Lara,Mora,Gil,Pastor,Nieto,Reyes,Arias,Cuesta,Prado,Vega,Campos,Rivas,Luna,Marín,Sáez,Roldán,Bravo,Ibáñez,Otero'.split(',');
const BAR = [['Agua', 1.5], ['Refresco', 2.5], ['Cerveza', 2.8], ['Café', 1.6], ['Tostada', 3.5], ['Bote de bolas', 6], ['Alquiler de pala', 4]];
export { BAR };

export const CLUBES = {
  padel: { id: 'padel', pestana: 'Pádel', nombre: 'Mirador Pádel', deporte: 'raqueta', abre: 540, cierra: 1380, t0: 1239, semilla: 11, dia: 'Jueves',
    pistas: [0, 1, 2, 3, 4, 5, 6, 7].map(i => ({ n: i + 1, tipo: 'padel', color: i === 2 ? 'verde' : i === 5 ? 'terracota' : 'azul', x: -25.5 + (i % 4) * 17, z: i < 4 ? -14.5 : 14.5, central: i === 5, nombre: i === 5 ? 'Central' : '' })) },
  tenis: { id: 'tenis', pestana: 'Tenis', nombre: 'Tenis Olivar', deporte: 'raqueta', abre: 540, cierra: 1320, t0: 1102, semilla: 23, dia: 'Sábado',
    pistas: [0, 1, 2, 3, 4, 5].map(i => ({ n: i + 1, tipo: 'tenis', color: i === 2 || i === 5 ? 'dura' : 'tierra', x: -21 + (i % 3) * 21, z: i < 3 ? -20 : 20, nombre: i === 2 || i === 5 ? 'Dura' : 'Tierra' })) },
  mixto: { id: 'mixto', pestana: 'Pádel y tenis', nombre: 'Club Ribera', deporte: 'raqueta', abre: 540, cierra: 1380, t0: 703, semilla: 37, dia: 'Domingo',
    pistas: [...[0, 1, 2].map(i => ({ n: i + 1, tipo: 'tenis', color: i === 1 ? 'dura' : 'tierra', x: -38 + i * 20.5, z: 0, nombre: 'Tenis' })),
      ...[0, 1, 2, 3].map(i => ({ n: i + 4, tipo: 'padel', color: i % 3 ? 'verde' : 'azul', x: 23 + (i % 2) * 16, z: i < 2 ? -13.5 : 13.5, nombre: 'Pádel' }))] },
  golf: { id: 'golf', pestana: 'Golf', nombre: 'Golf Encinar Alto', deporte: 'golf', abre: 510, cierra: 1230, t0: 703, semilla: 51, dia: 'Sábado', intervalo: 10, ultima: 960 }
};

// Cuánta gente suele venir: 0 a 1 por hora y día (0 lunes). Inventado, con la forma que cuentan los clubes.
export function demanda(dep, dia, h) {
  const pico = (c, a, m) => m * Math.exp(-((h - c) ** 2) / (2 * a * a)), finde = dia >= 5;
  if (dep === 'golf') return Math.min(1, finde ? pico(10.2, 1.7, .98) + pico(14.2, 1.3, .5) : pico(10.4, 1.6, .55) + pico(15.2, 1.4, .42));
  return Math.min(.99, finde ? pico(11.3, 1.7, .95) + pico(18.6, 1.7, .72) + .12 : pico(10, 1.2, .3) + pico(14.6, .9, .34) + pico(20, 1.6, .97) + .06 + (dia === 4 ? -pico(20, 1.6, .22) : 0));
}
const DIAS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'];
export { DIAS };

export class Club {
  constructor(def) {
    this.def = def; this.r = azar(def.semilla); this.res = []; this.espera = []; this.chats = new Map(); this.recuperadas = 0; this.canceladas = 0; this.auto = true; this.seq = 1;
    this.diaN = DIAS.indexOf(def.dia);
    def.deporte === 'golf' ? this.sembrarGolf() : this.sembrarPistas();
  }
  persona() { const r = this.r; return NOM[r() * NOM.length | 0] + ' ' + APE[r() * APE.length | 0] }
  tel() { return '6·· ··· ' + String(100 + this.r() * 900 | 0) }
  // ---------- pistas
  precio(tipo, ini, dur) { return tipo === 'padel' ? (ini >= 1080 ? 36 : 26) * dur / 90 : (ini >= 1080 ? 18 : 14) * dur / 60 }
  nueva(o) {
    const n = o.jug.length, r = { id: this.seq++, pagos: o.jug.map(() => null), bar: [], tel: this.tel(), avisado: false, ...o };
    r.precio ??= this.precio(this.pista(r.pista).tipo, r.ini, r.fin - r.ini); this.res.push(r); return r;
  }
  pista(n) { return this.def.pistas.find(p => p.n === n) }
  sembrarPistas() {
    const { def, r } = this;
    for (const p of def.pistas) {
      const dur = p.tipo === 'padel' ? 90 : 60;
      let t = def.abre + (p.tipo === 'padel' ? (p.n % 3) * 30 : 0);
      while (t + dur <= def.cierra) {
        if (r() < demanda('raqueta', this.diaN, (t + dur / 2) / 60) * 1.04) {
          const dob = p.tipo === 'padel' || r() < .35, x = this.nueva({ pista: p.n, ini: t, fin: t + dur, jug: Array.from({ length: dob ? 4 : 2 }, () => this.persona()), clase: r() < .1 });
          x.pagos = x.jug.map(() => t - 5 + r() * 14);
          if (r() < .45) x.bar = [0, 1].slice(0, 1 + r() * 2).map(() => { const b = BAR[r() * BAR.length | 0]; return { n: b[0], p: b[1], q: 1 + r() * 3 | 0, t: t + 15 + r() * 40, pago: t + dur - 4 + r() * 6 } });
          t += dur;
        } else t += 30;
      }
    }
    // La escena con la que se abre: una pista sin cobrar, otra a punto de acabar y una libre.
    const T = def.t0, ahora = n => this.res.find(x => x.pista === n && x.ini <= T && x.fin > T);
    const pon = (n, ini, fin, jug) => { this.res = this.res.filter(x => x.pista !== n || x.fin <= ini || x.ini >= fin); const x = this.nueva({ pista: n, ini, fin, jug }); x.pagos = jug.map((_, i) => ini - 2 + i * 2); return x };
    const N = def.pistas.length, dur = def.pistas[N - 1].tipo === 'padel' ? 90 : 60, base = Math.floor(T / 30) * 30;
    const debe = pon(def.pistas[0].n, base - 30, base - 30 + (def.pistas[0].tipo === 'padel' ? 90 : 60), ['Lucía Soler', 'Marcos Rueda', 'Diego Cano', 'Elena Vega'].slice(0, def.pistas[0].tipo === 'padel' ? 4 : 2));
    debe.pagos[debe.pagos.length - 1] = null; if (debe.pagos.length > 2) debe.pagos[2] = null; debe.bar = [{ n: 'Cerveza', p: 2.8, q: 3, t: T - 12, pago: null }, { n: 'Agua', p: 1.5, q: 2, t: T - 20, pago: null }];
    const p2 = def.pistas[1], d2 = p2.tipo === 'padel' ? 90 : 60, fin2 = Math.ceil((T + 5) / 5) * 5;
    pon(p2.n, fin2 - d2, fin2, ['Nuria Gil', 'Hugo Mora', 'Paula Prado', 'Iván Reyes'].slice(0, p2.tipo === 'padel' ? 4 : 2));
    pon(p2.n, fin2, fin2 + d2, ['Carmen Lara', 'Tomás Luna', 'Alba Otero', 'Raúl Bravo'].slice(0, p2.tipo === 'padel' ? 4 : 2)).bar = [];
    const pl = def.pistas[N - 2], a = ahora(pl.n); this.res = this.res.filter(x => !(x.pista === pl.n && x.fin > T && x.ini < T + 50));
    const cae = def.pistas[N - 1], ci = Math.ceil((T + 40) / 30) * 30; if (ci + dur <= def.cierra) { this.res = this.res.filter(x => x.pista !== cae.n || x.fin <= ci || x.ini >= ci + dur); this.caera = pon(cae.n, ci, ci + dur, ['Teresa Marín', 'Óscar Campos', 'Julia Nieto', 'Gonzalo Pastor'].slice(0, cae.tipo === 'padel' ? 4 : 2)); this.caera.pagos.fill(null) }
    this.espera = [['Beatriz Roldán', 'tarde'], ['Víctor Sáez', 'tarde'], ['Rocío Arias', 'cualquier hora']].map(([n, q]) => ({ n, q, tel: this.tel(), desde: T - 90 }));
  }
  activa(n, t) { return this.res.find(x => !x.cancel && x.pista === n && x.ini <= t && x.fin > t) }
  siguiente(n, t) { return this.res.filter(x => !x.cancel && x.pista === n && x.ini > t).sort((a, b) => a.ini - b.ini)[0] }
  libre(n, ini, fin, menos) { return ini >= this.def.abre && fin <= this.def.cierra && !this.pista(n).cerrada && !this.res.some(x => x !== menos && !x.cancel && x.pista === n && x.ini < fin && x.fin > ini) }
  debe(x, t) { const c = x.precio / x.jug.length; return x.pagos.reduce((s, p) => s + (p === null || p > t ? c : 0), 0) + this.debeBar(x, t) }
  debeBar(x, t) { return x.bar.reduce((s, b) => s + (b.t <= t && (b.pago === null || b.pago > t) ? b.p * b.q : 0), 0) }
  estado(n, t) {
    const p = this.pista(n); if (p.cerrada) return { e: 'cerrada', txt: 'Cerrada' };
    const x = this.activa(n, t), s = this.siguiente(n, t);
    if (!x) return { e: 'libre', sig: s, txt: s ? 'Libre hasta las ' + hhmm(s.ini) : t < this.def.abre || t >= this.def.cierra ? 'Sin abrir' : 'Libre' };
    const q = Math.ceil(x.fin - t), d = t > x.ini + 10 ? x.pagos.some(v => v === null || v > t) : false;
    return { e: d ? 'debe' : q <= 10 ? 'fin' : 'juega', x, sig: s, q, txt: d ? 'Debe ' + eur(this.debe(x, t)) : q <= 10 ? 'Quedan ' + q + ' min' : q + ' min' };
  }
  caja(t) {
    let pista = 0, bar = 0, debe = 0, n = 0; const deudores = [];
    for (const x of this.res) { if (x.cancel || x.ini > t) continue; n++; const c = x.precio / x.jug.length; for (const p of x.pagos) if (p !== null && p <= t) pista += c; for (const b of x.bar) if (b.pago !== null && b.pago <= t) bar += b.p * b.q; const d = this.debe(x, t); if (d > .01 && t > x.ini + 10) { debe += d; deudores.push([x, d]) } }
    return { pista, bar, debe, n, deudores };
  }
  cobrar(x, t, quien) { x.pagos.forEach((p, i) => { if ((quien === undefined || quien === i) && (p === null || p > t)) x.pagos[i] = t }); if (quien === undefined) x.bar.forEach(b => { if (b.pago === null || b.pago > t) b.pago = Math.max(t, b.t) }) }
  ocupacion(t) { if (this.def.deporte === 'golf') return this.campo(t).length; return this.def.pistas.filter(p => this.activa(p.n, t)).length }
  huecos(tipo, dur, desde) { const o = []; for (let t = Math.ceil(Math.max(desde, this.def.abre) / 30) * 30; t + dur <= this.def.cierra; t += 30) { const l = this.def.pistas.filter(p => p.tipo === tipo && this.libre(p.n, t, t + dur)); if (l.length) o.push({ t, l }) } return o }
  // ---------- golf
  sembrarGolf() {
    const { def, r } = this; this.grupos = [];
    for (let t = def.abre; t <= def.ultima; t += def.intervalo) {
      const lleno = r() < demanda('golf', this.diaN, t / 60 + .35) * 1.05 + .06; if (!lleno) continue;
      const k = r() < .6 ? 4 : r() < .5 ? 3 : 2;
      this.grupos.push({ id: this.seq++, ini: t, jug: Array.from({ length: k }, () => ({ n: this.persona(), h: Math.round(r() * 280 + 40) / 10 })), ritmo: .95 + r() * .09, buggy: r() < .3, tel: this.tel(), pago: r() < .95 ? t - 20 : null, fijo: {} });
    }
    const lento = this.grupos.find(g => g.ini >= 560); if (lento) { lento.ritmo = 1.14; lento.jug = lento.jug.concat(Array.from({ length: 4 }, () => ({ n: this.persona(), h: 28.4 }))).slice(0, 4); lento.buggy = false }
    if (!this.grupos.some(g => g.ini === 700)) this.apuntar(700, ['Marta Peña', 'Javier Cuesta', 'Sara Vidal', 'Andrés Ibáñez']);
    if (!this.grupos.some(g => g.ini === 710)) this.apuntar(710, ['Clara Rivas', 'Sergio Pastor', 'Inés Cano']);
    this.simular();
  }
  apuntar(t, nombres, buggy) { const g = { id: this.seq++, ini: t, jug: nombres.map(n => typeof n === 'string' ? { n, h: Math.round(this.r() * 250 + 50) / 10 } : n), ritmo: 1, buggy: !!buggy, tel: this.tel(), pago: t - 20, fijo: {} }; this.grupos.push(g); this.grupos.sort((a, b) => a.ini - b.ini); return g }
  // Cada partida sale a su hora, juega a su ritmo y no puede empezar un hoyo hasta que la de delante lo despeja.
  simular() {
    let ant = null;
    for (const g of this.grupos.filter(x => !x.cancel)) {
      g.s = []; g.f = []; g.espera = [];
      let t = g.ini;
      for (let h = 0; h < 18; h++) {
        const par = HOYOS[h].par, hueco = par === 3 ? 9.6 : 8; let s = t;
        if (ant) s = Math.max(s, ant.s[h] + hueco); if (g.fijo[h] !== undefined) s = g.fijo[h];
        if (g.fijo[h] !== undefined) for (let k = h - 1; k >= 0; k--) { g.s[k] = Math.min(g.s[k], s - (h - k) * 2); g.f[k] = Math.min(g.f[k], k === h - 1 ? s : g.s[k + 1]) }
        g.espera[h] = g.fijo[h] !== undefined ? 0 : Math.max(0, s - t); g.s[h] = s; g.f[h] = t = s + MINUTOS[par] * g.ritmo;
      }
      g.fin = t; ant = g;
    }
  }
  previsto(g, h) { let t = g.ini; for (let i = 0; i < h; i++) t += MINUTOS[HOYOS[i].par]; return t }
  donde(g, t) {
    if (t < g.s[0]) return { fase: 'antes' }; if (t >= g.fin) return { fase: 'acabada' };
    let h = 17; while (h > 0 && g.s[h] > t) h--;
    const u = (t - g.s[h]) / (g.f[h] - g.s[h]);
    if (u >= 1) return { fase: 'espera', h: h + 1, u: 0, desde: g.f[h] };
    return { fase: 'juega', h, u };
  }
  campo(t) {
    const l = []; let ant = null;
    for (const g of this.grupos) {
      if (g.cancel) continue; const d = this.donde(g, t); if (d.fase === 'antes' || d.fase === 'acabada') { continue }
      const retraso = Math.round(d.fase === 'espera' ? t - this.previsto(g, d.h) : g.s[d.h] - this.previsto(g, d.h) + d.u * MINUTOS[HOYOS[d.h].par] * (g.ritmo - 1));
      const aire = ant ? d.h + (d.u || 0) - (ant.d.h + (ant.d.u || 0)) : -9;     // hoyos hasta la de delante
      const lenta = g.ritmo > 1.08 && retraso > 5;
      l.push(ant = { g, d, retraso, aire: -aire, e: d.fase === 'espera' && t - d.desde > 1 ? 'espera' : lenta ? 'lenta' : retraso > 9 ? 'tarde' : 'ritmo' });
    }
    return l;
  }
  tee(t) {
    const v = this.grupos.filter(g => !g.cancel), en = v.find(g => g.s[0] <= t && t < g.s[0] + 4), sig = v.filter(g => g.s[0] > t);
    return { en, sig };
  }
  salidas() { const o = []; for (let t = this.def.abre; t <= this.def.ultima; t += this.def.intervalo) { const g = this.grupos.find(x => !x.cancel && x.ini === t); o.push({ t, g, libres: 4 - (g ? g.jug.length : 0) }) } return o }
  // ---------- mensajes (simulados)
  chat(quien) { let c = this.chats.get(quien); if (!c) this.chats.set(quien, c = { quien, m: [], nuevo: 0 }); return c }
  escribe(quien, de, txt, t, op) { const c = this.chat(quien); c.m.push({ de, txt, t, op }); c.ult = this.seq++; if (de === 'cliente') c.nuevo++; return c }
}

export const MINUTOS = { 3: 13, 4: 15, 5: 17 };       // 4 h 30 en total: 15 minutos por hoyo de media
// Recorrido inventado, visto desde arriba (unidades del plano: 1000 x 620).
export const HOYOS = [
  [4, [[440, 540], [330, 536], [225, 518]]], [4, [[195, 498], [135, 415], [72, 330]]], [3, [[55, 297], [70, 205]]],
  [5, [[60, 165], [108, 82], [210, 52], [320, 58]]], [4, [[352, 78], [425, 115], [446, 232]]], [4, [[414, 262], [320, 218], [205, 182]]],
  [3, [[172, 205], [132, 285]]], [5, [[166, 318], [265, 292], [368, 300], [442, 335]]], [4, [[428, 368], [322, 404], [432, 476]]],
  [4, [[560, 540], [670, 532], [772, 506]]], [3, [[800, 482], [882, 440]]], [5, [[916, 410], [944, 300], [912, 200], [930, 112]]],
  [4, [[904, 76], [800, 58], [700, 76]]], [4, [[668, 58], [580, 92], [538, 182]]], [3, [[552, 216], [632, 252]]],
  [4, [[660, 234], [750, 190], [850, 164]]], [5, [[862, 206], [822, 300], [722, 348], [640, 330]]], [4, [[624, 366], [712, 424], [572, 480]]]
].map(([par, pts], i) => ({ n: i + 1, par, pts }));
