// Mide cuánto tarda la oficina en poder usarse (OF3) y comprueba que el edificio 3D no estorba: sin tarjeta gráfica se queda
// el plano, y si va a tirones se quita solo. El navegador de pruebas dibuja sin tarjeta, que es el peor caso.
//   node tools/medir_oficina.mjs
import { cierra, nav, pausa, URL_ } from './oficina_simulada.mjs';
let mal = 0; const pide = (ok, m) => { console.log((ok ? 'bien  ' : 'MAL   ') + m); if (!ok) mal++; };
async function abre(ancho, alto, freno, tarjeta) {
  const ctx = await nav.newContext({ viewport: { width: ancho, height: alto } }), p = await ctx.newPage(); await (await ctx.newCDPSession(p)).send('Emulation.setCPUThrottlingRate', { rate: freno });
  await p.addInitScript(tarjeta => {
    window.__largas = []; new PerformanceObserver(l => l.getEntries().forEach(e => window.__largas.push(Math.round(e.duration)))).observe({ type: 'longtask', buffered: true });
    // Se hace pasar por un equipo con tarjeta: el edificio se abre y va a tirones.
    if (tarjeta) { const g = WebGL2RenderingContext.prototype, f = g.getParameter; g.getParameter = function (n) { return n === 37446 ? 'Tarjeta de prueba' : f.call(this, n); }; }
  }, tarjeta);
  const t0 = Date.now(); await p.goto(URL_, { waitUntil: 'commit' }); return { ctx, p, t0 };
}
for (const [n, w, h, freno] of [['portátil', 1440, 900, 1], ['móvil (procesador cuatro veces más lento)', 390, 844, 4]]) {
  const { ctx, p, t0 } = await abre(w, h, freno);
  for (;;) { if (await p.evaluate(() => { const b = document.getElementById('bBoard'); if (!b || !b.onclick) return false; b.click(); return !!document.querySelector('#full.on h2'); }).catch(() => false)) break; await pausa(30); }
  const usable = Date.now() - t0; await p.evaluate(() => document.getElementById('bAg').click()); await pausa(9000);
  const L = await p.evaluate(() => window.__largas), max = Math.max(0, ...L);
  pide(usable < 3000 && max < 1000, `${n}: Encargos abre en ${usable} ms; el parón más largo, ${max} ms`);
  pide(await p.evaluate(() => !document.body.classList.contains('v3d') && document.getElementById('world').childElementCount > 5), `${n}: sin tarjeta gráfica, sale el plano`); await ctx.close();
}
{ const { ctx, p } = await abre(1440, 900, 1, true); let vio = false, quitado = false;
  for (let i = 0; i < 240 && !quitado; i++) { const on = await p.evaluate(() => document.body.classList.contains('v3d')); vio ||= on; quitado = vio && !on; await pausa(250); }
  pide(vio && quitado && /muy lento/.test(await p.innerText('#toast')), 'si el edificio va a tirones, se queda el plano y se dice');
  await p.reload(); await pausa(8000); pide(!await p.evaluate(() => document.body.classList.contains('v3d')), 'la vez siguiente no lo intenta');
  await p.evaluate(() => document.querySelector('[data-vista=edificio]').click()); let abre_ = false; for (let i = 0; i < 160 && !abre_; i++) { await pausa(250); abre_ = await p.evaluate(() => document.body.classList.contains('v3d')); } pide(abre_, 'quien pulsa «Edificio» lo abre'); }
await Promise.race([cierra(), pausa(5000)]); process.exit(mal ? 1 : 0);
