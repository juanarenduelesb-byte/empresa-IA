// Cuánto lee Claude en un encargo corriente, paso a paso y trozo a trozo (NV2). Claude simulado, todo inventado. No cuenta las
// rutinas que la página lanza sola al abrirse.
//   CEREBRO=/ruta/invitados.json node tools/medir_encargos.mjs [json]
import { Oficina, cierra } from './oficina_simulada.mjs';
const CASOS = [['comj', '', 'pptx', 'Prepara una presentación de seis diapositivas para explicar a la dueña de un comercio inventado qué puede hacer la IA por su negocio y qué no'],
  ['cfo', '', 'xlsx', 'Prepara la previsión de caja de seis meses de una peluquería inventada, con supuestos que se puedan cambiar'],
  ['proj', '', 'docx', 'Escribe el procedimiento de recepción de mercancía de un almacén inventado que recibe cuatro camiones al día'],
  ['leg', '', 'docx', 'Explica en un informe de dos páginas qué tiene que mirar una clínica inventada antes de usar IA con sus pacientes'],
  ['prop', 'seg', 'docx', 'Escribe una propuesta comercial para una correduría inventada que quiere ordenar la apertura de siniestros'],
  ['pmo', '', 'docx', 'Haz el resumen de la semana del proyecto inventado Atalaya para los socios']];
const TROZOS = [['resumen fijo', /CONTEXTO DE ESCLUSA[\s\S]*?(?=\n\n(?:SECCIONES DEL|ERES:))/], ['secciones del cerebro', /SECCIONES (?:DEL CEREBRO|RELEVANTES)[\s\S]*?(?=\n\nERES:|\nAGENTES \()/],
  ['ficha', /ERES:[\s\S]*?(?=\nHabilidades que aplicas:|\n\nREGLAS DE LA OFICINA)/], ['habilidades', /Habilidades que aplicas:[\s\S]*?(?=\n\nREGLAS DE LA OFICINA)/], ['reglas de la oficina', /REGLAS DE LA OFICINA[^\n]*/],
  ['lista de agentes', /AGENTES \(id[\s\S]*?(?=\n\n)/], ['claves del sector', /CLAVES DEL SECTOR \(del[\s\S]*?(?=\n\nFORMATO|\n\nENCARGO|\n\nRevisas)/], ['catálogo de procesos', /CATÁLOGO DE PROCESOS[^\n]*/]];
const LARGA = '## Entrega\n\n' + 'Texto inventado de la entrega, completo y sin datos reales. '.repeat(70) + '\n\nUsado del cerebro: nada\nNecesita aprobación: nada', sale = [];
for (const [agente, sector, formato, texto] of CASOS) {
  const o = new Oficina(); o.cerebro = process.env.CEREBRO; const p = await o.abre();
  o.modo = c => c === 'ceo' ? { v: { titulo: 'Encargo inventado', objetivo: 'Tenerlo', confirmado: [], inferido: [], desconocido: [], proceso: '', riesgo: 'bajo', decision: 'CONTINUAR', motivo: 'Encaja', pregunta: '', agente, criterio: 'Que esté completo y no invente nada', formato, sector, reutiliza: '' } } : c === 'trabajo' ? { v: LARGA } : null;
  await o.encarga(p, texto); await o.pasa(1); const t = o.tareas()[0]; if (!t || t.status !== 'hecha') console.error('no termina', agente, t && t.status);
  const pasos = o.llamadas.filter(x => x.p.includes(texto)).map(x => ({ paso: x.clase, letras: x.p.length, trozos: Object.fromEntries(TROZOS.map(([n, re]) => [n, (x.p.match(re) || [''])[0].length]).filter(x => x[1])) }));
  sale.push({ agente, total: pasos.reduce((s, x) => s + x.letras, 0), pasos }); await p.close();
}
await cierra();
if (process.argv[2] === 'json') console.log(JSON.stringify(sale));
else for (const e of sale) { console.log(`\n${e.agente}: ${e.total.toLocaleString('es-ES')} letras`); for (const x of e.pasos) console.log(`  ${x.paso.padEnd(9)} ${String(x.letras).padStart(6)}  ${Object.entries(x.trozos).map(([k, v]) => k + ' ' + v).join(' · ')}`); }
process.exit(0);
