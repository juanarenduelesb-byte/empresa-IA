// La oficina con un Claude simulado y una base compartida entre páginas, para ensayarla sin llamar a nadie. La usan
// ensayo_oficina.mjs (que nada se quede colgado) y recorrido_oficina.mjs (cada pantalla). Todo inventado.
import { createRequire } from 'module'; import path from 'path'; import fs from 'fs'; import http from 'http'; import { execSync } from 'child_process'; import { fileURLToPath } from 'url';
const { chromium } = createRequire(path.join(execSync('npm root -g').toString().trim(), 'x.js'))('playwright');
const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../oficina');
const TIPOS = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp' };
const web = http.createServer((q, r) => {
  const f = path.join(RAIZ, decodeURIComponent(new URL(q.url, 'http://x').pathname).replace(/\/$/, '/index.html'));
  if (!f.startsWith(RAIZ) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': TIPOS[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
});
await new Promise(s => web.listen(0, '127.0.0.1', s)); export const URL_ = `http://127.0.0.1:${web.address().port}/`;
export const INICIO = new Date('2027-01-12T10:00:00+01:00'); // un martes
export const nav = await chromium.launch();
export const pausa = ms => new Promise(s => setTimeout(s, ms));

export class Oficina {
  constructor() { this.base = {}; this.turnos = {}; this.paginas = []; this.llamadas = []; this.modo = () => null; this.errores = []; this.vuelo = 0; }
  col(c) { return this.base[c] ||= {}; }
  async reparte(c) { const d = Object.entries(this.col(c)); for (const p of this.paginas) if (!p.isClosed()) await p.evaluate(([c, d]) => window.__llega && window.__llega(c, d), [c, d]).catch(() => {}); }
  // Qué contesta el Claude simulado. `modo` puede devolver un código de error, 'cuelga' o { v: otra respuesta }.
  async claude(p, quien) {
    const clase = /Recibes un encargo de un socio/.test(p) ? 'ceo' : /Revisas la entrega para MEJORARLA/.test(p) ? 'calidad' : /convertir tu entrega en el archivo|Has preparado este archivo/.test(p) ? 'archivo'
      : /bibliotecario/.test(p) ? 'leccion' : /Reparte este encargo/.test(p) ? 'reparto' : /Une estas piezas/.test(p) ? 'une' : /corrección puntual de esta entrega/.test(p) ? 'tipo' : 'trabajo';
    const n = this.llamadas.push({ clase, quien, p }), m = await this.modo(clase, n, p, quien);
    if (m === 'cuelga') return new Promise(() => {});
    if (m && m.v) return m;
    if (m) return { error: m };
    if (clase === 'ceo') return { v: { titulo: 'Informe inventado', objetivo: 'Tenerlo', confirmado: [], inferido: [], desconocido: [], proceso: '', riesgo: 'bajo', decision: 'CONTINUAR', motivo: 'Encaja', pregunta: '', agente: 'pmo', criterio: 'Que esté', formato: 'docx', sector: '', reutiliza: '' } };
    if (clase === 'calidad') return { v: { puntos: { criterio: 5, completo: 5, veracidad: 5, coherencia: 5, nivel: 5, forma: 5 }, problemas: [], nota: 'Bien' } };
    if (clase === 'archivo') return { v: { titulo: 'Informe inventado', subtitulo: 'Prueba', resumen: 'Está hecho y se puede usar tal cual.', secciones: [{ titulo: 'Conclusión', bloques: [{ tipo: 'parrafo', texto: 'Está hecho y se puede usar.' }, { tipo: 'lista', items: ['Uno', 'Dos'] }] }], fuentes: [] } };
    if (clase === 'leccion') return { v: { leccion: 'Una lección', reutilizable: '', evitar: '' } };
    if (clase === 'tipo') return { v: { tipo: 'puntual' } };
    if (clase === 'reparto') return { v: { piezas: [{ agente: 'pmo', encargo: 'Pieza uno' }, { agente: 'bib', encargo: 'Pieza dos' }] } };
    return { v: '## Entrega\n\nTexto inventado de la entrega, completo.\n\nUsado del cerebro: nada\nNecesita aprobación: nada' };
  }
  async abre(persona = 'juan', { claude = true, conBase = true, contexto, ancho = 1440, alto = 900 } = {}) {
    const ctx = contexto || await nav.newContext({ viewport: { width: ancho, height: alto }, serviceWorkers: 'block' });
    if (!contexto) await ctx.clock.install({ time: this.ahora || INICIO });
    const p = await ctx.newPage(); p.on('pageerror', e => this.errores.push(e.message));
    await p.route(this.con3d ? /nada-que-cortar/ : /viva\.js|vendor\/three/, r => r.abort());
    await p.route(/brain\.json/, r => this.cerebro ? r.fulfill({ path: this.cerebro, contentType: 'application/json' }) : r.abort());
    const O = this, cuenta = f => async (...a) => { O.vuelo++; try { return await f(...a); } finally { O.vuelo--; } };
    await p.exposeFunction('__claude', q => O.claude(q, persona));
    await p.exposeFunction('__lee', cuenta(c => Object.entries(O.col(c))));
    await p.exposeFunction('__pon', cuenta(async (c, id, d) => { if (O.tarda) await pausa(O.tarda); if (O.fallaGuardar && O.fallaGuardar(c, id)) return false; if (d === null) delete O.col(c)[id]; else O.col(c)[id] = d; await O.reparte(c); return true; }));
    await p.exposeFunction('__turno', cuenta((id, h, ttl, ahora) => { const t = O.turnos[id]; if (t && t.h !== h && t.hasta > ahora) return { acquired: false }; O.turnos[id] = { h, hasta: ahora + ttl }; return { acquired: true }; }));
    await p.addInitScript(([persona, conClaude, conBase]) => {
      const oyen = {}, doc = ([id, d]) => ({ id, exists: true, data: () => d }), foto = d => ({ docs: d.map(doc), metadata: { fromCache: false } });
      window.__llega = (c, d) => (oyen[c] || []).forEach(f => f(foto(d)));
      const pide = async q => { const r = await window.__claude(String(q)); if (r.error) throw { code: r.error, message: r.error }; return r.v; };
      const sample = async q => ({ text: await pide(q) }); sample.json = pide;
      const db = { collection: c => ({ onSnapshot(f) { (oyen[c] ||= []).push(f); window.__lee(c).then(d => f(foto(d))); },
        doc: id => ({ get: async () => { const x = (await window.__lee(c)).find(x => x[0] === id); return x ? doc(x) : { id, exists: false, data: () => undefined }; },
          set: async d => { if (!await window.__pon(c, id, d)) throw { code: 'unavailable' }; }, delete: async () => { if (!await window.__pon(c, id, null)) throw { code: 'unavailable' }; },
          acquire: o => window.__turno(c + '/' + id, o.holder, o.ttlMs, Date.now()) }) }) };
      window.claude = { use: async n => n === 'db' ? (conBase ? db : null) : n === 'user' ? { id: async () => persona } : n === 'sample' && conClaude ? sample : null };
    }, [persona, claude, conBase]);
    this.paginas.push(p); await p.goto(this.url || URL_); await p.clock.runFor(1000); await pausa(300); await p.clock.runFor(6000); await pausa(300); return p;
  }
  // Pasa el tiempo en todas las páginas abiertas, a saltos, dejando que contesten las llamadas.
  async calma() { for (let q = 0, i = 0; q < 3 && i < 400; i++) { await pausa(8); q = this.vuelo ? 0 : q + 1; } }
  async pasa(min) { for (let i = 0; i < min * 12; i++) { for (const c of new Set(this.paginas.filter(p => !p.isClosed()).map(p => p.context()))) await c.clock.runFor(5e3); await this.calma(); } await pausa(150); const v = this.paginas.find(p => !p.isClosed()); if (v) this.ahora = new Date(await v.evaluate(() => Date.now())); }
  async cierra(p) { this.ahora = new Date(await p.evaluate(() => Date.now())); await p.close({ runBeforeUnload: false }); }
  async encarga(p, texto, equipo) { await p.evaluate(([v, e]) => { const b = document.getElementById('tTeam'); if (e) b.click(); const t = document.getElementById('tTxt'); t.value = v; document.getElementById('tAdd').click(); }, [texto, equipo]); await pausa(200); }
  async foto(p, nombre) {
    if (!process.env.FOTOS) return; fs.mkdirSync(process.env.FOTOS, { recursive: true });
    for (const [w, h] of [[1440, 900], [820, 1100], [390, 844]]) for (const tema of ['light', 'dark']) { await p.setViewportSize({ width: w, height: h }); await p.evaluate(t => document.documentElement.setAttribute('data-theme', t), tema); await p.clock.runFor(600); await pausa(700); await p.screenshot({ path: path.join(process.env.FOTOS, `${nombre}-${w}-${tema}.png`) }); }
    await p.setViewportSize({ width: 1440, height: 900 });
  }
  tareas() { return Object.values(this.col('tasks')).filter(t => !t.piece); }
  cuenta(c) { return this.llamadas.filter(x => x.clase === c).length; }
}
export const cierra = async () => { await nav.close(); web.close(); };
