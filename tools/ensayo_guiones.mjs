// Ensaya los guiones de venta (negocio/comercial/guiones-y-materiales/) en la demo: hace cada paso y comprueba que se ve
// lo que promete el guion. Si un paso falla, el guion o la demo han cambiado y hay que arreglar uno de los dos.
//   1. Con el repositorio esclusa.eu al lado: git worktree add --detach ../pub-ver origin/publicado   (lo publicado, tal cual)
//   2. node web/src/servicios/probar.mjs ../pub-ver 8790
//   3. WEB=../esclusa.eu SAL=<ruta completa de pub-ver> node tools/ensayo_guiones.mjs [ancho] [carpeta para capturas] [bar|taller|peluqueria]
import { createRequire } from 'module'; import path from 'path'; import { pathToFileURL } from 'url'; import { execSync } from 'child_process';
const WEB = path.resolve(process.env.WEB || '../esclusa.eu'), ANCHO = +(process.argv[2] || 1440), FOTOS = process.argv[3], SOLO = process.argv[4];
const { chromium } = createRequire(path.join(execSync('npm root -g').toString().trim(), 'x.js'))('playwright');
const { abre } = await import(pathToFileURL(path.join(WEB, 'web/pruebas/abre.mjs')).href);

const GUIONES = {
  bar: ['hosteleria', async g => {
    await g.paso('0 · Hoy, como Laura', async () => { await g.quien('Laura Méndez'); await g.ve('Cámara de pescado a 6,1 °C', 'Comida: 63 personas'); });
    await g.paso('1 · Ana mira las alergias de una mesa', async () => { await g.quien('Ana Vidal'); await g.pulsa('Alergias de una mesa'); await g.pulsa('Cereales con gluten'); await g.pulsa(/^Leche$/);
      await g.ve('Lo lleva', 'Croquetas de jamón', 'No lo lleva', 'Preguntar en cocina', 'Patatas bravas', 'Sin revisar: salsa brava', 'Puede llevar trazas', 'Se fríe en la misma freidora'); await g.enTrazas('Patatas con alioli', 'Huevos rotos con jamón'); });
    await g.paso('2a · Diego dice qué hizo con la cámara', async () => { await g.quien('Diego Soler'); await g.pulsa('Resolver'); await g.ve('¿Qué has hecho?'); await g.pulsa('Cerrar bien la puerta y repetir en 30 minutos'); await g.ve('Fuera, con medida'); });
    await g.paso('2b · Laura enseña la carpeta de la inspección', async () => { await g.quien('Laura Méndez'); await g.menu('Cocina'); await g.pestana('Inspección'); await g.ve('Sin medida apuntada'); await g.pulsa('Ver e imprimir la carpeta'); await g.ve('Registros de cocina', 'del 01/12 al 23/12/2026'); await g.foto(); await g.pulsa(/^Cerrar$/); });
    await g.paso('3 · Ventas y coste', async () => { await g.menu('Almacén'); await g.pestana('Ventas y coste'); await g.ve('Sin explicar', '153,85 €', 'Gambas', '39,74 €', 'Jamón ibérico', '36,17 €', 'El programa no sabe cuál'); });
    await g.paso('Si sobra tiempo · La semana que viene', async () => { await g.menu('Turnos'); await g.pulsa('›'); await g.ve('descansa 11 h 30 min'); });
  }],
  taller: ['taller', async g => {
    await g.paso('0 · Hoy, como Sara', async () => { await g.quien('Sara Pons'); await g.ve('Coches dentro', '3 listos para recoger'); });
    await g.paso('1 · El tablero', async () => { await g.menu('Taller'); await g.ve('Esperando piezas', '0411OAA', 'Kit de distribución con bomba de agua', 'Con retraso'); });
    await g.paso('2a · La avería oculta: avisar y apuntar el sí', async () => { await g.pulsa('0685AEA'); await g.ve('Fuga de aceite por la tapa de balancines', 'Sin avisar'); await g.pulsa('Apuntar que se le ha avisado'); await g.ve('Esperando respuesta'); await g.foto(); await g.pulsa('Da su conformidad'); await g.ve('Avería oculta: Fuga de aceite por la tapa de balancines'); });
    await g.paso('2b · Marta, la mecánica, ya la tiene', async () => { await g.quien('Marta Ruiz'); await g.menu('Taller'); await g.ve('Avería oculta: Fuga de aceite', 'Sin nadie'); await g.noVe('Ana Iglesias', '€'); await g.empieza('Avería oculta: Fuga de aceite'); await g.ve('0 min', 'en total 0 min de 1 h 12 min previstos'); });
    await g.paso('3 · La factura del Golf', async () => { await g.quien('Sara Pons'); await g.pulsa('0959IEA'); await g.ve('Lista para facturar'); await g.pulsa('Se le entregan', 'label'); await g.firma(); await g.pulsa('Emitir la factura'); await g.ve('Factura simplificada', 'Operaciones y horas de trabajo', '76,80 €', 'Las piezas sustituidas se han presentado y entregado'); await g.foto(); await g.pulsa(/^Cerrar$/); });
    await g.paso('Si sobra tiempo · Las horas, como Laura', async () => { await g.quien('Laura Méndez'); await g.menu('Taller'); await g.pestana('Horas'); await g.ve('Marta Ruiz', 'Diego Soler', 'Irene Calvo'); });
  }],
  peluqueria: ['peluqueria', async g => {
    await g.paso('0 · Hoy, como Sara', async () => { await g.quien('Sara Pons'); await g.ve('Citas de hoy', 'Por cobrar'); });
    await g.paso('1 · La fórmula de Teresa', async () => { await g.quien('Marta Ruiz'); await g.f().fill('#buscador', 'Teresa Castro'); await g.espera(); await g.pulsa('Teresa Castro León'); await g.pestana('Color y documentos'); await g.ve('Irene Calvo', 'Comparar visitas', 'Un punto más cálido, como pidió', 'Lo que cambia respecto a la más reciente'); await g.foto('comparar'); await g.pulsa('Repetir'); await g.ve('copiada: ajusta lo que cambie'); });
    await g.paso('1b · Que busque a Carmen y compare', async () => { await g.f().fill('#buscador', 'Carmen Romero'); await g.espera(); await g.pulsa('Carmen Romero Lago'); await g.pestana('Color y documentos'); await g.ve('Comparar visitas', 'Lo que cambia respecto a la más reciente'); });
    await g.paso('2 · Se cae una cita y sale quién espera', async () => { await g.quien('Sara Pons'); await g.menu('Agenda'); await g.cita(/^12:15 Elena Iglesias/); await g.pulsa('Anular cita'); await g.pulsa(/^Anular la cita$/); await g.ve('Hueco libre', 'Javier Castro León', 'Avisar por WhatsApp'); await g.foto(); await g.pulsa('Dar la cita'); await g.ve('Cita para Javier Castro León'); });
    await g.paso('3a · Cobrar', async () => { await g.menu('Caja'); await g.pulsa(/^Corte de pelo/); await g.pulsa(/^Mascarilla/); await g.elige('Marta Ruiz'); await g.pulsa(/^Tarjeta$/); await g.ve('34,00 €'); await g.foto('ticket'); await g.pulsa(/^Cobrar 34,00/); await g.ve('Mascarilla reparadora', 'Total 34,00 €'); await g.pulsa(/^Cerrar$/); await g.ve('111,00 €'); });
    await g.paso('3b · Comisiones, como Laura', async () => { await g.quien('Laura Méndez'); await g.menu('Gestión'); await g.pestana('Comisiones'); await g.ve('Marta Ruiz', 'Diego Soler', 'Irene Calvo', '288,00 € en servicios y bonos cobrados sin decir quién'); await g.noVe('Sara Pons'); });
  }],
};

const nav = await chromium.launch(); let mal = 0;
for (const [nombre, [sector, guion]] of Object.entries(GUIONES)) {
  if (SOLO && SOLO !== nombre) continue;
  const t0 = Date.now(), d = await abre(nav, sector, { ancho: ANCHO, alto: ANCHO < 900 ? 1100 : 900 }); let n = 0, toques = 0, actual = '';
  console.log(`\n${nombre} · ${ANCHO} px · abierta en ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  const toca = async l => { await l.click({ timeout: 6000 }); toques++; await d.p.waitForTimeout(700); };
  const zona = () => d.f.evaluate(() => [document.querySelector('#dialogo')?.open ? document.querySelector('#dialogo') : document.querySelector('#principal'), document.querySelector('#aviso')].map(x => x?.innerText || '').join('\n').replace(/\s+/g, ' '));
  const dentro = async () => (await d.f.evaluate(() => document.querySelector('#dialogo')?.open)) ? '#dialogo ' : '#principal ';
  const g = {
    f: () => d.f, espera: () => d.p.waitForTimeout(900),
    quien: async q => { d.f = await d.persona(q); toques++; await d.p.waitForTimeout(400); },
    menu: t => toca(d.f.locator('#pestanas button').filter({ hasText: t }).filter({ visible: true }).first()),
    pestana: t => toca(d.f.locator('#principal [role=tab]').filter({ hasText: t }).first()),
    pulsa: async (t, sel = 'button, a, summary') => { const z = /^(Teresa Castro León|Carmen Romero Lago)$/.test(t) ? '.resultados-globales ' : await dentro(); await toca(d.f.locator(z + ':is(' + sel + ')').filter({ hasText: t }).filter({ visible: true }).first()); },
    cita: async t => toca(d.f.locator('#principal *').filter({ hasText: t }).filter({ visible: true }).last()),
    empieza: async t => toca(d.f.locator('#principal *').filter({ hasText: t }).filter({ has: d.f.locator('button', { hasText: 'Empezar' }) }).last().locator('button', { hasText: 'Empezar' }).last()),
    elige: async t => { const s = d.f.locator('#principal .quien-lo-hizo select'); await s.selectOption({ label: t }); toques++; },
    firma: async () => { const c = d.f.locator('#dialogo canvas').filter({ visible: true }).first(); await c.scrollIntoViewIfNeeded(); const b = await c.boundingBox(); await d.p.mouse.move(b.x + 40, b.y + 60); await d.p.mouse.down(); for (let i = 1; i < 20; i++) await d.p.mouse.move(b.x + 40 + i * 9, b.y + 60 + 22 * Math.sin(i)); await d.p.mouse.up(); toques++; },
    ve: async (...l) => { const t = await zona(), falta = l.filter(x => !t.includes(x)); if (falta.length) throw new Error('no se ve: ' + falta.join(' | ')); },
    noVe: async (...l) => { const t = await zona(), sobra = l.filter(x => t.includes(x)); if (sobra.length) throw new Error('no debería verse: ' + sobra.join(' | ')); },
    enTrazas: async (...l) => { const t = await zona(), z = t.slice(t.indexOf('Puede llevar trazas'), t.indexOf('No lo lleva')), falta = l.filter(x => !z.includes(x)); if (falta.length) throw new Error('no sale en trazas: ' + falta.join(' | ')); },
    foto: async x => { if (FOTOS) await d.p.screenshot({ path: path.join(FOTOS, `${nombre}-${ANCHO}-${++n}${x ? '-' + x : ''}.png`) }); },
    paso: async (t, fn) => { actual = t; const a = toques; try { await fn(); await g.foto(); console.log('  bien ', t, `(${toques - a} toques)`); } catch (e) { mal++; await g.foto('FALLA'); console.log('  FALLA', t, '·', e.message.split('\n')[0]); await d.f.evaluate(() => document.querySelector('#dialogo')?.open && document.querySelector('#dialogo').close()).catch(() => {}); } },
  };
  await guion(g);
  if (d.fallos.length) { mal++; console.log('  FALLOS de la página:', d.fallos, 'último paso:', actual); }
  console.log(`  ${toques} toques en total`); await d.cierra();
}
await nav.close(); console.log(mal ? `\n${mal} pasos fallan` : '\nTodo como dicen los guiones'); process.exit(mal ? 1 : 0);
