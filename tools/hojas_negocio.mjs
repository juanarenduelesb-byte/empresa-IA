// Hojas A4 para dejar en mano (negocio/comercial/guiones-y-materiales/hojas/): capturas de la demo y PDF. Marca: docs/40.
//   node tools/hojas_negocio.mjs              solo los PDF, con las capturas que hay
//   WEB=../esclusa.eu SAL=<pub-ver> node tools/hojas_negocio.mjs capturas      antes, capturas nuevas (ver ensayo_guiones.mjs)
import { createRequire } from 'module'; import fs from 'fs'; import path from 'path'; import { pathToFileURL, fileURLToPath } from 'url'; import { execSync } from 'child_process';
const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), DIR = path.join(RAIZ, 'negocio/comercial/guiones-y-materiales/hojas'), CAP = path.join(DIR, 'capturas');
const { chromium } = createRequire(path.join(execSync('npm root -g').toString().trim(), 'x.js'))('playwright');
const nav = await chromium.launch(), pausa = t => new Promise(r => setTimeout(r, t));

const HOJAS = {
  bar: {
    para: 'Para bares y restaurantes con cocina', titulo: 'Qué lleva cada plato, qué pasa en la cocina y adónde se va el género.',
    entrada: 'Se pone al lado de tu TPV, que sigue siendo el que cobra.',
    fotos: [['bar-1', 'Una mesa avisa de dos alergias: qué platos lo llevan y por culpa de qué ingrediente.'], ['bar-2', 'Lo que has comprado, lo que has vendido y lo que no cuadra.']],
    hace: ['Alérgenos de cada plato, sacados de su receta. Si algo está sin revisar, manda a preguntar en cocina.', 'Temperaturas, limpieza y recepción desde la tablet, y la carpeta del mes lista para una inspección.', 'Coste de cada plato y diferencia entre lo vendido y lo que ha salido del almacén.', 'Turnos, con aviso si alguien no descansa 12 horas, y reservas por teléfono.'],
    no: ['No se conecta solo a tu TPV: las ventas entran desde el archivo del cierre.', 'Las recetas y los ingredientes se meten a mano.', 'No hay reservas por internet ni nóminas.', 'El plan de cocina lo firma el responsable del local; el registro de jornada lo tiene que revisar tu asesor laboral.'],
  },
  taller: {
    para: 'Para talleres mecánicos', titulo: 'Cada coche en su sitio y ninguna reparación sin el sí del cliente.',
    entrada: 'Desde que entra el coche hasta que se lo llevan, con lo que aceptó el cliente apuntado.',
    fotos: [['taller-1', 'El tablero: dónde está cada coche, quién lo lleva y qué lo frena.'], ['taller-2', 'Aparece una avería a mitad: no pasa al mecánico hasta que el cliente dice que sí.']],
    hace: ['Recepción en la tablet, con fotos, kilómetros y firma.', 'Presupuesto por partes: el cliente acepta unas cosas y otras no, y queda escrito.', 'Trabajos del mecánico con su reloj. No ve clientes ni importes.', 'Recambios pedidos desde la orden, garantía de cada reparación y factura con piezas y horas.'],
    no: ['Todavía no sirve para facturar de verdad: falta el envío a Hacienda (VERI*FACTU).', 'No saca los datos del coche por la matrícula.', 'No va conectado a catálogos de recambios, peritos ni la DGT.', 'Los textos legales están pendientes de que los revise un abogado.'],
  },
  peluqueria: {
    para: 'Para peluquerías y barberías', titulo: 'El color de cada clienta, la agenda llena y la caja clara.',
    entrada: 'La fórmula se queda en la peluquería, aunque hoy no esté quien la hizo.',
    fotos: [['peluqueria-2', 'Se cae una cita y sale quién de la lista de espera cabe en ese hueco.'], ['peluqueria-1', 'Cada visita, con marca, tono y minutos. Marca dos y ves qué cambió.']],
    hace: ['Fórmula de color de cada visita, comparable con las anteriores y lista para repetir.', 'Agenda sin citas dobles, lista de espera y recordatorios ya escritos.', 'Caja con servicios, productos y bonos, y aviso cuando un producto se acaba.', 'Comisiones de cada persona, ticket a ticket.'],
    no: ['Todavía no sirve para facturar de verdad: falta el envío a Hacienda (VERI*FACTU).', 'Tus clientas no pueden pedir cita por internet.', 'El WhatsApp sale escrito, pero lo mandas tú. El correo aún no se envía.', 'No cobra con tarjeta: el datáfono es el tuyo.'],
  },
};

async function capturas() {
  process.env.SAL = path.resolve(process.env.SAL);
  const { abre } = await import(pathToFileURL(path.resolve(process.env.WEB || '../esclusa.eu', 'web/pruebas/abre.mjs')).href); fs.mkdirSync(CAP, { recursive: true });
  const abrir = async (sector, ancho) => { const d = await abre(nav, sector, { ancho, alto: 1000, escala: 2 });
    return Object.assign(d, {
      quien: async n => { d.f = await d.persona(n); }, menu: async v => { await d.f.click(`#pestanas button[data-vista="${v}"]`); await pausa(900); },
      pulsa: async (t, sel = 'button, a') => { await d.f.locator(sel).filter({ hasText: t }).filter({ visible: true }).first().click(); await pausa(900); },
      foto: async (n, l, { alto = 9e3, ancho: a = 9e3, desde = 0, x = 0 } = {}) => { await d.f.evaluate(() => { document.getElementById('aviso').hidden = true; document.activeElement?.blur(); }); await d.p.mouse.move(2, 2);
        await l.evaluate((x, b) => x.scrollIntoView({ block: b }), desde < 0 ? 'center' : 'start'); await pausa(400); const m = await (await d.p.$('#dm-f')).boundingBox(), e = await l.evaluate(x => { const r = x.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; });
        await d.p.screenshot({ path: path.join(CAP, n + '.jpg'), type: 'jpeg', quality: 84, clip: { x: m.x + e[0] + x, y: m.y + e[1] + desde, width: Math.min(a, e[2] - 2 * x), height: Math.min(alto, e[3] - desde) } }); },
    }); };
  let d = await abrir('hosteleria', 1100); await d.quien('Ana Vidal'); await d.pulsa('Alergias de una mesa'); await d.pulsa('Cereales con gluten'); await d.pulsa(/^Leche$/); await d.foto('bar-1', d.f.locator('#principal'), { desde: 160, alto: 320 });
  await d.quien('Laura Méndez'); await d.menu('almacen'); await d.pulsa('Ventas y coste', '[role=tab]'); await d.foto('bar-2', d.f.locator('#principal .tarjeta').first(), { alto: 348 }); await d.cierra();
  d = await abrir('taller', 1240); await d.quien('Sara Pons'); await d.menu('taller'); await d.foto('taller-1', d.f.locator('#principal'), { desde: 252, alto: 405, ancho: 962 }); await d.cierra();
  d = await abrir('taller', 820); await d.quien('Sara Pons'); await d.pulsa('0685AEA'); await d.pulsa('Apuntar que se le ha avisado');
  await d.foto('taller-2', d.f.locator('#dialogo *').filter({ hasText: /^Fuga de aceite/ }).filter({ hasText: 'Da su conformidad' }).last(), { x: -14, desde: -10 }); await d.cierra();
  d = await abrir('peluqueria', 1440); await d.quien('Marta Ruiz'); await d.f.fill('#buscador', 'Teresa Castro'); await pausa(900); await d.pulsa('Teresa Castro León', '.resultados-globales *'); await d.pulsa('Color y documentos', '[role=tab]');
  await d.foto('peluqueria-1', d.f.locator('#principal .tarjeta').filter({ hasText: /^Fórmula de color/ }).last(), { alto: 356 });
  await d.quien('Sara Pons'); await d.menu('agenda'); await d.f.locator('#principal *').filter({ hasText: /^12:15 Elena Iglesias/ }).filter({ visible: true }).last().click(); await pausa(700); await d.pulsa('Anular cita'); await d.pulsa(/^Anular la cita$/);
  await d.foto('peluqueria-2', d.f.locator('#dialogo'), { x: 16, desde: 52, alto: 208 }); await d.cierra();
}
if (process.argv[2] === 'capturas') await capturas();

const b64 = f => fs.readFileSync(f).toString('base64'), letra = b64(path.join(RAIZ, 'web/varios/fuentes/instrument-sans-latin-wght-normal.woff2'));
const SIMBOLO = '<svg viewBox="0 0 24 24" width="26" height="26"><path d="M3 7c3 0 3 3 6 3s3-3 6-3 3 3 6 3" fill="none" stroke="#0A6B76" stroke-width="2.4" stroke-linecap="round"/><path d="M3 14c3 0 3 3 6 3s3-3 6-3 3 3 6 3" fill="none" stroke="#0C1416" stroke-opacity=".55" stroke-width="2.4" stroke-linecap="round"/></svg>';
const CSS = `@font-face{font-family:IS;src:url(data:font/woff2;base64,${letra});font-weight:400 700}@page{size:A4;margin:0}*{box-sizing:border-box;margin:0;padding:0}
body{font:400 10.6pt/1.42 IS,Arial;color:#0C1416;width:210mm;height:297mm;padding:14mm 17mm 11mm;display:flex;flex-direction:column;-webkit-print-color-adjust:exact}
header{display:flex;align-items:center;gap:2mm;font-weight:700;font-size:15pt;letter-spacing:-.03em}header span{margin-left:auto;font-size:10.6pt;font-weight:400;letter-spacing:0;color:#56646A}
h1{font-size:24pt;line-height:1.08;letter-spacing:-.035em;font-weight:600;margin:7mm 0 2.5mm;text-wrap:balance}.e{font-size:12.5pt;color:#56646A;margin-bottom:5mm}
figure img{display:block;width:100%;border:.3mm solid #DDE3E4;border-radius:4mm}figcaption{font-size:10pt;color:#56646A;margin-top:1.6mm}
.d{display:grid;grid-template-columns:1fr 1fr;gap:7mm;margin-top:5.5mm}h2{font-size:12.5pt;font-weight:600;letter-spacing:-.015em;margin-bottom:1.8mm}ul{list-style:none}li{padding:1.3mm 0;border-top:.25mm solid #DDE3E4}li:first-child{border-top:0;padding-top:0}
.no{background:#EDF2F3;border-radius:5mm;padding:4.5mm 5mm}.no li{border-color:#d3dcde}.s{padding-top:4.5mm}.r{display:block;border-bottom:.3mm solid #56646A;height:10mm;color:#56646A;font-size:10pt;padding-top:5mm}
footer{margin-top:auto;padding-top:3mm;font-size:9pt;color:#56646A;line-height:1.35}`;
const li = l => `<ul>${l.map(x => `<li>${x}</li>`).join('')}</ul>`;
for (const [n, h] of Object.entries(HOJAS)) {
  const fig = ([f, t], c = '') => `<figure class="${c}"><img src="data:image/jpeg;base64,${b64(path.join(CAP, f + '.jpg'))}" alt=""><figcaption>${t}</figcaption></figure>`;
  const html = `<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Esclusa · ${h.para}</title><style>${CSS}</style></head><body><header>${SIMBOLO}esclusa<span>${h.para}</span></header>
<h1>${h.titulo}</h1><p class="e">${h.entrada}</p>${fig(h.fotos[0])}<div class="d">${fig(h.fotos[1])}<section><h2>Lo que hace</h2>${li(h.hace)}</section></div>
<div class="d"><section class="no"><h2>Lo que todavía no</h2>${li(h.no)}</section><section class="s"><h2>Cómo seguir</h2><p>Ningún negocio lo usa todavía y buscamos a los primeros. Si te encaja, volvemos otro día a ver cómo trabajas. Sin compromiso.</p><span class="r">Te lo ha enseñado</span><span class="r">Teléfono</span></section></div>
<footer>Las capturas son del programa, con un negocio, unas personas y unos importes inventados. Tus datos se quedan en un ordenador de tu local. esclusa.eu</footer></body></html>`;
  const p = await nav.newPage({ viewport: { width: 794, height: 1123 } }); await p.setContent(html); await p.evaluate(() => document.fonts.ready);
  const sobra = await p.evaluate(() => document.body.scrollHeight - document.body.clientHeight); if (sobra > 1) { console.error(`${n}: no cabe en una página, sobran ${sobra} px`); process.exitCode = 1; }
  await p.pdf({ path: path.join(DIR, `hoja-${n}.pdf`), preferCSSPageSize: true, printBackground: true, tagged: true }); await p.close(); console.log(`hoja-${n}.pdf`);
}
// La hoja de la visita (hoja-de-la-visita.md), para rellenar a mano
const PREGUNTAS = [['Qué usa hoy, y qué paga', 'Papel, Excel, WhatsApp o un programa. Al mes o al año', 2], ['Qué le cuesta tiempo', 'Con su frase, tal cual. ¿Lo sacó él?', 2, 'Lo sacó él', 'Se lo pregunté'], ['Cuándo le pasó por última vez', 'Un día concreto. Si no recuerda, «ninguno»', 1], ['Qué pulsó él solo', 'Sin que se lo pidieras', 1], ['Dónde se perdió', 'La pantalla, y qué buscaba', 1], ['Qué pidió que no hay', 'Y para qué lo quería', 2], ['Qué dejaría de pagar para tenerlo', 'La cifra que diga él, si dice alguna. Tú, ninguna', 1], ['A qué se ha comprometido', 'Con día', 1, 'Otra cita', 'Ver una mañana', 'Presentarme a otro', 'Nada']];
{ const caja = t => `<label><i></i>${t}</label>`, p = await nav.newPage({ viewport: { width: 794, height: 1123 } });
  await p.setContent(`<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Esclusa · Hoja de la visita</title><style>${CSS}
h1{margin:5mm 0 2mm}.e{margin-bottom:3mm}ol{list-style:none;counter-reset:n}ol li{border:0;padding:0 0 3mm;counter-increment:n}ol b{font-weight:600;font-size:11.5pt}ol b:before{content:counter(n) ". ";color:#0A6B76}ol small{font-size:9.5pt;color:#56646A;margin-left:2mm}
.l{border-bottom:.25mm solid #93A2A7;height:7.6mm}label{margin-right:6mm;white-space:nowrap}i{display:inline-block;width:3.6mm;height:3.6mm;border:.3mm solid #0C1416;border-radius:1mm;margin-right:1.6mm;vertical-align:-.5mm}.c{display:flex;gap:5mm;margin-bottom:4mm;font-size:10pt;color:#56646A}.c div{flex:1;border-bottom:.25mm solid #93A2A7;padding-top:5mm;white-space:nowrap}.no{margin-top:2mm;padding:3.5mm 5mm}.o{padding-top:1.6mm}</style></head><body>
<header>${SIMBOLO}esclusa<span>Hoja de la visita</span></header><h1>Cinco minutos, antes de arrancar el coche.</h1><p class="e">Sin nombres, teléfonos ni datos de sus clientes: solo el código.</p>
<div class="c"><div>Código V-</div><div>Fecha</div><div>Hablé con</div><div>Cuántos trabajan</div></div><p style="margin-bottom:4mm">${['Bar o restaurante', 'Taller', 'Peluquería'].map(caja).join('')}</p>
<ol>${PREGUNTAS.map(([t, a, n, ...o]) => `<li><b>${t}</b><small>${a}</small>${o.length ? `<p class="o">${o.map(caja).join('')}</p>` : ''}${'<div class="l"></div>'.repeat(n)}</li>`).join('')}</ol>
<div class="no"><p>${caja('<b>Fuerte:</b> caso con fecha (3) y compromiso con día (8)')}</p><p class="o">${caja('<b>Tibia:</b> una de las dos')}${caja('<b>Fría:</b> ninguna')}</p></div>
<footer>Con tres visitas al mismo tipo de negocio se aplica la regla acordada antes de la primera. «Qué chulo» y «yo lo pagaría» no cuentan.</footer></body></html>`);
  await p.evaluate(() => document.fonts.ready); const sobra = await p.evaluate(() => document.body.scrollHeight - document.body.clientHeight); if (sobra > 1) { console.error(`visita: sobran ${sobra} px`); process.exitCode = 1; }
  await p.pdf({ path: path.join(DIR, 'hoja-visita.pdf'), preferCSSPageSize: true, printBackground: true, tagged: true }); console.log('hoja-visita.pdf'); }
await nav.close();
