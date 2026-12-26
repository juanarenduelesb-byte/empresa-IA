// Gestión para autónomos (perfil `gestion`, D-062 en propuesta): la factura sale del presupuesto aceptado (GT1).
// Usa las utilidades de app.js y presupuestos.js. Solo el titular y administración; la API tampoco deja a los demás.

NOMBRE_PESTANA_SECTOR.gestion = "Presupuestos y facturas";

function avisoDemoGestion(texto) { return h("p", { class: "alerta suave" }, texto); }

// ---------- lista ----------
async function pintaFacturasGestion(barra) {
  const r = await api("GET", "/api/facturas-gestion");
  if (estado.vista !== "presupuestos" || estado.subPres !== "facturas") return;
  const abre = (id) => intenta(() => verFacturaGestion(id));
  const estadoDe = (f) => ({ rectifica: () => pastillaPres("borrador", `Rectifica ${f.rectifica}`), rectificada: () => pastillaPres("borrador", `Rectificada por ${f.rectificada_por}`), cobrada: () => pastillaPres("aceptado", "Cobrada"),
    vencida: () => pastillaPres("rechazado", "Vencida"), a_medias: () => pastillaPres("caducado", "Cobrada a medias"), pendiente: () => pastillaPres("presentado", "Por cobrar") }[f.estado]());
  const pendientes = r.por_facturar.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Aceptados y por facturar"),
    h("ul", { class: "lista-versiones" }, r.por_facturar.map((p) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: () => abrePresupuesto(p.pres_id) }, `${p.numero} · ${p.titulo}`),
      h("span", { class: "tenue pequeno" }, ` ${p.cliente} · aceptado el ${fecha(p.aceptado_el)} · ${p.facturado_cent ? `quedan ${euros(p.queda_cent)} de ${euros(p.total_cent)}` : euros(p.total_cent)} `),
      h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoFacturar(p.version_id)) }, p.facturado_cent ? "Facturar el resto" : "Hacer factura"))))) : null;
  const lista = r.facturas.length ? h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-pres tabla-facturas-gestion" },
    h("thead", {}, h("tr", {}, h("th", {}, "Número"), h("th", {}, "Fecha"), h("th", {}, "Cliente"), h("th", {}, "Estado"), h("th", {}, "Vence"), h("th", { class: "num" }, "Total"), h("th", { class: "num" }, "Pendiente"))),
    h("tbody", {}, r.facturas.map((f) => h("tr", { tabindex: 0, onclick: abre(f.id), onkeydown: (ev) => { if (ev.key === "Enter" && ev.target === ev.currentTarget) abre(f.id)(ev); } },
      h("td", { class: "codigo" }, f.codigo), h("td", {}, fecha(f.fecha)), h("td", {}, f.cliente, f.clase ? h("span", { class: "tenue pequeno bloque" }, f.periodo ? `Cuota desde el ${fecha(f.periodo)}` : CLASES_FACTURA[f.clase]) : null), h("td", {}, estadoDe(f)), h("td", {}, f.vencimiento && f.clase !== "senal" ? fecha(f.vencimiento) : "—"),
      h("td", { class: "num" }, h("strong", {}, euros(f.total_cent))), h("td", { class: "num" }, f.pendiente_cent === undefined ? "—" : euros(f.pendiente_cent))))))))
    : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Todavía no hay facturas"), h("span", {}, r.por_facturar.length ? "Haz la primera desde un presupuesto aceptado." : "Salen de los presupuestos aceptados: cuando un cliente acepte uno, aparecerá aquí para facturarlo."));
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Facturas"), h("p", { class: "tenue" }, "Salen de lo que aceptó el cliente, sin volver a escribirlo."))), barra, avisoDemoGestion(r.aviso), cuotasPreparadas(r.cuotas), pendientes, cuotasEnMarcha(r.cuotas), lista);
}

// Lo que se añade a la pantalla de un presupuesto aceptado.
function bloqueFacturasPres(v, r) {
  if (!["aceptado", "anulado"].includes(v.estado) || (!r.facturas.length && v.estado === "anulado")) return null;
  const pendiente = r.por_facturar.find((p) => p.pres_id === v.id);
  const deCuotas = [r.cuotas.por_empezar, r.cuotas.cuotas].some((l) => l.some((x) => x.pres_id === v.id));
  if (deCuotas) return bloqueCuotasPres(v, r);
  return h("section", { class: "tarjeta" }, h("h2", {}, "Factura"),
    r.facturas.length ? h("ul", { class: "lista-versiones" }, r.facturas.map((f) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: intenta(() => verFacturaGestion(f.id)) }, f.codigo),
      h("span", { class: "tenue pequeno" }, ` ${f.clase ? `${CLASES_FACTURA[f.clase]} · ` : ""}${fecha(f.fecha)} · ${euros(f.total_cent)}${f.rectifica ? ` · rectifica ${f.rectifica}` : f.rectificada_por ? ` · rectificada por ${f.rectificada_por}` : ""}`)))) : h("p", { class: "tenue" }, "Cuando acabes el trabajo, haz la factura: lleva lo mismo que aceptó el cliente. Si te pagan una señal antes, también lleva la suya."),
    pendiente && pendiente.facturado_cent ? h("p", {}, `Facturado ${euros(pendiente.facturado_cent)} de ${euros(pendiente.total_cent)}. `, h("strong", {}, `Quedan ${euros(pendiente.queda_cent)}.`)) : null,
    pendiente ? h("div", { class: "acciones" }, h("button", { type: "button", onclick: intenta(() => dialogoFacturar(pendiente.version_id)) }, pendiente.facturado_cent ? "Facturar el resto" : "Hacer factura")) : null);
}

// ---------- hacer la factura ----------
const CLASES_FACTURA = { senal: "Señal", parte: "Parte del trabajo", final: "Factura final", cuota: "Cuota" };

// E1: el trabajo entero, una señal ya cobrada, una parte hecha o el resto. El reparto entre tipos de IVA lo hace el servidor.
async function dialogoFacturar(versionId, elegida) {
  const p = await api("GET", `/api/facturas-gestion/propuesta/${versionId}`);
  const quedan = p.queda.total_cent, hayAntes = p.anteriores.length > 0, soloUna = Object.keys(p.retenciones).length === 1;
  let clase = elegida || (hayAntes ? "final" : "total"), trozo = null, espera = null, pedido = 0;
  const enParte = () => clase === "senal" || clase === "parte";
  const retencion = selectOpciones("retencion_bp", p.retenciones, p.retencion_bp);
  const cuentas = h("dl", { class: "totales-factura", "aria-live": "polite" });
  const dibuja = () => {
    const t = enParte() ? trozo : p.queda, bp = Number(retencion.value);
    if (!t) { cuentas.replaceChildren(h("dt", {}, "Queda por facturar"), h("dd", {}, euros(quedan))); return; }
    const ret = Math.round(t.base_cent * bp / 10000);
    cuentas.replaceChildren(...[
      clase === "final" ? [h("dt", {}, "El trabajo entero, con IVA"), h("dd", {}, euros(p.totales.total_cent)), p.anteriores.map((a) => [h("dt", {}, `Ya facturado en ${a.codigo}`), h("dd", {}, euros(-a.total_cent))])] : [],
      t.por_tipo.map((x) => [h("dt", {}, x.iva_bp ? `Base al ${pctBp(x.iva_bp)}` : "Exento de IVA"), h("dd", {}, euros(x.base_cent)), x.iva_bp ? [h("dt", {}, `IVA ${pctBp(x.iva_bp)}`), h("dd", {}, euros(x.cuota_cent))] : []]),
      h("dt", { class: "total" }, { total: "Total, lo que aceptó", senal: "Total de la señal", parte: "Total de esta parte", final: "Total que falta" }[clase]), h("dd", { class: "total" }, euros(t.total_cent)),
      bp ? [h("dt", {}, `Retención de IRPF (${pctBp(bp)})`), h("dd", {}, "−" + euros(ret)), h("dt", {}, clase === "senal" ? "Lo que te han pagado" : "Te pagarán"), h("dd", {}, euros(t.total_cent - ret))] : [],
      enParte() ? [h("dt", {}, "Quedará por facturar"), h("dd", {}, euros(quedan - t.total_cent))] : []].flat(4));
  };
  retencion.addEventListener("change", dibuja);
  const errorImporte = h("p", { class: "alerta", role: "alert", hidden: true });
  const calcula = async () => {
    const c = aCent(importe.value), yo = ++pedido;
    errorImporte.hidden = true; trozo = null;
    if (importe.value.trim() && Number.isInteger(c)) {
      try { const r = await api("GET", `/api/facturas-gestion/propuesta/${versionId}?clase=${clase}&importe_cent=${c}`); if (yo !== pedido) return; trozo = r.trozo; }
      catch (e) { if (yo !== pedido) return; errorImporte.textContent = e.message; errorImporte.hidden = false; }
    }
    dibuja();
  };
  const importe = h("input", { name: "importe", inputmode: "decimal", autocomplete: "off", placeholder: "0,00", oninput: () => { clearTimeout(espera); espera = setTimeout(calcula, 300); } });
  const pon = (cent) => () => { importe.value = numCampo(cent); calcula(); };
  const atajos = () => [30, 50].map((x) => [`${x} % del presupuesto`, Math.round(p.totales.total_cent * x / 100)]).concat(clase === "senal" ? [["Todo", quedan]] : []).filter(([, c]) => c <= quedan && (clase === "senal" || c < quedan))
    .map(([t, c]) => h("button", { type: "button", class: "chip", onclick: pon(c) }, t));
  const cliente = [p.cliente.nombre, p.cliente.nif ? `NIF ${p.cliente.nif}` : null, p.cliente.direccion].filter(Boolean).join(" · ");
  const vence = h("input", { type: "date", name: "vencimiento", required: true, min: p.hoy, value: p.vencimiento });
  const trabajo = h("input", { type: "date", name: "fecha_operacion", required: true, max: p.hoy });
  const concepto = h("input", { name: "concepto", minlength: 5, maxlength: 200, autocomplete: "off", placeholder: "Por ejemplo: instalación del cuadro" });
  const forma = selectOpciones("forma", p.formas, "transferencia", null);
  // Si una señal se rectificó, su dinero sigue apuntado: se pregunta, no se adivina.
  const sueltas = p.senales_sueltas.cobros.map((x) => ({ id: x.id, casilla: h("input", { type: "checkbox" }), texto: `Es la de ${euros(x.importe_cent)} del ${fecha(x.fecha)}, ya apuntada` }));
  const otroPago = h("input", { type: "checkbox" });
  const suelto = sueltas.length ? h("fieldset", { class: "mismo-dinero" }, h("legend", {}, "Tenías apuntado dinero de una señal rectificada. ¿Es este?"), sueltas.map((x) => h("label", { class: "casilla" }, x.casilla, ` ${x.texto}`)), h("label", { class: "casilla" }, otroPago, " Es otro pago nuevo, o lo es la parte que falta")) : null;
  let tocado = false;
  vence.addEventListener("change", () => { tocado = true; });
  // Entre empresas el plazo cuenta desde el trabajo (Ley 3/2004, art. 4.1): se propone otra vez al decir el día.
  trabajo.addEventListener("change", () => { if (p.entre_empresas && !tocado && trabajo.value) { const x = sumarDias(trabajo.value, 30); vence.value = x < p.hoy ? p.hoy : x; } });
  const opcion = (valorOpcion, texto, detalle) => h("label", { class: "opcion-entrega" }, h("input", { type: "radio", name: "clase", value: valorOpcion, checked: valorOpcion === clase, onchange: () => { clase = valorOpcion; campos(); if (enParte()) calcula(); else dibuja(); } }), h("span", {}, h("strong", {}, texto), h("span", { class: "tenue pequeno" }, detalle)));
  const elige = h("fieldset", { class: "elige-factura" }, h("legend", {}, "Qué facturas"),
    hayAntes ? opcion("final", "Lo que queda", `El trabajo está acabado: ${euros(quedan)}, con lo anterior ya descontado`) : opcion("total", "Todo el trabajo", `Está acabado: ${euros(quedan)}`),
    opcion("senal", hayAntes ? "Otra señal" : "Una señal", "Dinero que ya te han pagado antes de hacerlo"), opcion("parte", hayAntes ? "Otra parte" : "Una parte", "Algo que ya está hecho, y el resto más adelante"));
  const zona = h("div", { class: "campos-factura" }), boton = h("button", { type: "submit" });
  const campos = () => {
    importe.required = enParte(); concepto.required = clase === "parte";
    zona.replaceChildren(...[
      enParte() ? [h("label", {}, "Importe, con el IVA incluido", importe), h("div", { class: "chips" }, atajos()), errorImporte] : [],
      clase === "parte" ? h("label", {}, "Qué parte está hecha (sale en la factura)", concepto) : [],
      cuentas,
      clase === "senal" ? [h("div", { class: "fila" }, h("label", {}, "Qué día te la pagaron", trabajo), h("label", {}, "Cómo", forma)), suelto || [],
        h("p", { class: "tenue pequeno" }, "El IVA de una señal cuenta desde que la cobras (Ley 37/1992, art. 75.Dos). Si todavía no te la han pagado, pídesela y haz la factura cuando llegue. El cobro queda apuntado solo.")]
        : [h("div", { class: "fila" }, h("label", {}, clase === "parte" ? "Qué día acabaste esa parte" : "Qué día terminaste el trabajo", trabajo), h("label", {}, "Cuándo vence", vence)),
          h("p", { class: "tenue pequeno" }, p.entre_empresas ? "Entre empresas: 30 días desde el trabajo si no habéis pactado otra cosa, y nunca más de 60 (Ley 3/2004, art. 4)." : "Con un consumidor, el plazo es el que hayáis acordado.")]].flat(3));
    boton.textContent = { senal: "Hacer la factura de la señal", parte: "Hacer la factura de esta parte", final: "Hacer la factura final" }[clase] || "Hacer la factura";
  };
  if (!p.falta.length) campos(); else zona.append(cuentas);
  dibuja();
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, `Factura de ${p.numero}`),
    h("p", {}, h("strong", {}, p.titulo), h("br", {}), h("span", { class: "tenue" }, cliente)),
    p.falta.length ? h("div", { class: "alerta", role: "alert" }, p.falta.map((x) => h("p", {}, x))) : null,
    // GT4: se pide aquí mismo. Mandar a la ficha eran seis toques más y volver a buscar el presupuesto.
    p.falta_cliente ? [h("label", {}, "Nombre o razón social", h("input", { name: "fiscal_nombre", required: true, maxlength: 120, autocomplete: "off", value: p.cliente.nombre || "" })),
      h("div", { class: "fila" }, h("label", {}, "NIF", h("input", { name: "fiscal_nif", required: true, minlength: 5, maxlength: 20, autocomplete: "off", value: p.cliente.nif || "" })), h("label", {}, "Dirección completa", h("input", { name: "fiscal_direccion", required: true, minlength: 5, maxlength: 200, autocomplete: "off", value: p.cliente.direccion || "" })))] : null,
    p.falta.length ? null : elige, zona,
    p.falta.length ? null : [
      soloUna ? null : h("label", {}, "Retención de IRPF", retencion),
      soloUna ? null : h("p", { class: "tenue pequeno" }, "No cambia el total: el cliente te paga menos y lo ingresa por ti. Cuál te toca lo dice tu asesor (RD 439/2007, art. 95)."),
      p.retencion_no ? h("p", { class: "tenue pequeno" }, p.retencion_no) : null,
      h("p", { class: "tenue pequeno" }, "La factura lleva fecha de hoy y ya no se cambia. Si hay un error, se hace una rectificativa.")],
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, p.falta.length ? "Cerrar" : "Cancelar"), p.falta_cliente ? h("button", { type: "submit" }, "Guardar y seguir") : p.falta.length ? null : boton));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (p.falta_cliente) {
      await api("PATCH", `/api/clientes/${p.cliente_id}`, Object.fromEntries(["fiscal_nombre", "fiscal_nif", "fiscal_direccion"].map((k) => [k, valor(form, k)])));
      return dialogoFacturar(versionId);
    }
    const cuerpo = { version_id: versionId, fecha_operacion: trabajo.value, retencion_bp: Number(retencion.value), clase, facturado_cent: p.facturado_cent };
    if (enParte()) { cuerpo.importe_cent = aCent(importe.value); if (!Number.isInteger(cuerpo.importe_cent)) throw new Error("Escribe el importe, por ejemplo 145,20."); }
    if (clase === "senal" && suelto) { cuerpo.cobro_ids = sueltas.filter((x) => x.casilla.checked).map((x) => x.id); cuerpo.cobro_nuevo = otroPago.checked; }
    if (clase === "senal") cuerpo.forma = forma.value; else cuerpo.vencimiento = vence.value;
    if (clase === "parte") cuerpo.concepto = concepto.value;
    const r = await api("POST", "/api/facturas-gestion", cuerpo);
    avisa(clase === "senal" ? `Factura ${r.codigo} hecha, con su cobro.` : `Factura ${r.codigo} hecha.`); pintaFacturaGestion(r); refrescaGestion();
  }));
  abreDialogo(form);
}

function refrescaGestion() { if (estado.vista === "presupuestos") pintaPresupuestos().catch((e) => avisa(e.message, true)); }

// ---------- lo que se repite (E2): el programa prepara y una persona aprueba ----------
function cuotasPreparadas(q) {
  if (!q.preparadas.length) return null;
  const clave = (x) => `${x.version_id}|${x.periodo}`, elegidas = new Set(q.preparadas.map(clave)), boton = h("button", { type: "button" });
  const cuenta = () => { const l = q.preparadas.filter((x) => elegidas.has(clave(x))); boton.disabled = !l.length; boton.textContent = l.length ? `Hacer ${plural(l.length, "factura", "facturas")} · ${euros(l.reduce((n, x) => n + x.total_cent, 0))}` : "Elige alguna"; };
  boton.addEventListener("click", intenta(async () => {
    const r = await api("POST", "/api/cuotas-gestion/facturas", { cuotas: q.preparadas.filter((x) => elegidas.has(clave(x))).map((x) => ({ version_id: x.version_id, periodo: x.periodo })) });
    avisa(`${plural(r.facturas.length, "factura hecha", "facturas hechas")}: ${r.facturas.map((x) => x.codigo).join(", ")}.`); refrescaGestion();
  }));
  cuenta();
  return h("section", { class: "tarjeta" }, h("h2", {}, "Cuotas preparadas"), h("p", { class: "tenue pequeno" }, "Ya tocan. Míralas y apruébalas: hasta que no pulses no hay factura, y el programa no manda nada."),
    h("ul", { class: "lista-versiones" }, q.preparadas.map((x) => h("li", {}, h("label", { class: "casilla casilla-cuota" }, h("input", { type: "checkbox", checked: true, "aria-label": `${x.titulo}, ${x.cliente}, del ${fecha(x.periodo)}`, onchange: (ev) => { if (ev.target.checked) elegidas.add(clave(x)); else elegidas.delete(clave(x)); cuenta(); } }), h("span", {}, h("strong", {}, x.titulo), h("span", { class: "tenue pequeno bloque" }, `${x.cliente} · del ${fecha(x.periodo)} al ${fecha(x.hasta)}`))),
      h("strong", { class: "importe-cuota" }, euros(x.total_cent)), h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoSaltarCuota(x) }, "Saltar")))),
    h("div", { class: "acciones" }, boton));
}

function cuotasEnMarcha(q) {
  if (!q.por_empezar.length && !q.cuotas.length) return null;
  return h("section", { class: "tarjeta" }, h("h2", {}, "Se repiten"), h("ul", { class: "lista-versiones" },
    q.por_empezar.map((x) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: () => abrePresupuesto(x.pres_id) }, `${x.numero} · ${x.titulo}`), h("span", { class: "tenue pequeno" }, `${x.cliente} · ${euros(x.total_cent)} ${x.cada_texto} · falta decir desde cuándo`), h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoEmpezarCuota(x.version_id)) }, "Poner en marcha"))),
    q.cuotas.map((x) => h("li", { class: x.hasta && !x.siguiente && !x.preparadas ? "de-baja" : null }, h("button", { type: "button", class: "enlace", onclick: () => abrePresupuesto(x.pres_id) }, `${x.numero} · ${x.titulo}`), h("span", { class: "tenue pequeno" }, textoCuota(x)),
      x.saltadas.map((y) => h("span", { class: "tenue pequeno" }, `Saltada la del ${fecha(y.periodo)}: ${y.motivo}. `, h("button", { type: "button", class: "enlace pequeno", onclick: cambiaCuota(x, "recuperar", { periodo: y.periodo }, "Vuelve a estar preparada.") }, "Recuperarla"))),
      x.hasta ? h("button", { type: "button", class: "secundario", onclick: cambiaCuota(x, "reanudar", null, "Sin último día.") }, "Quitar el último día") : h("button", { type: "button", class: "secundario", onclick: () => dialogoTerminarCuota(x) }, "Terminar")))));
}
function cambiaCuota(x, que, cuerpo, dice) { return intenta(async () => { await api("POST", `/api/cuotas-gestion/${x.version_id}/${que}`, cuerpo || undefined); avisa(dice); refrescaGestion(); }); }
function textoCuota(x) { return [x.cliente, `${euros(x.total_cent)} ${x.cada_texto}`, plural(x.hechas, "factura", "facturas"), x.hasta ? `termina el ${fecha(x.hasta)}: ${x.fin_motivo}` : null, x.siguiente ? `la siguiente, el ${fecha(x.siguiente)}` : null].filter(Boolean).join(" · "); }

function bloqueCuotasPres(v, r) {
  const x = r.cuotas.cuotas.find((q) => q.pres_id === v.id), falta = r.cuotas.por_empezar.find((q) => q.pres_id === v.id);
  return h("section", { class: "tarjeta" }, h("h2", {}, "Facturas"),
    falta ? [h("p", { class: "tenue" }, `Se cobra ${falta.cada_texto}. Di desde qué día y las facturas saldrán preparadas.`), h("div", { class: "acciones" }, h("button", { type: "button", onclick: intenta(() => dialogoEmpezarCuota(falta.version_id)) }, "Poner en marcha"))] : null,
    x ? h("p", { class: "tenue" }, textoCuota(x)) : null, x && x.preparadas ? h("p", {}, h("strong", {}, plural(x.preparadas, "cuota preparada", "cuotas preparadas")), " en Presupuestos › Facturas.") : null,
    r.facturas.length ? h("ul", { class: "lista-versiones" }, r.facturas.map((f) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: intenta(() => verFacturaGestion(f.id)) }, f.codigo), h("span", { class: "tenue pequeno" }, `${f.periodo ? `Desde el ${fecha(f.periodo)} · ` : ""}${euros(f.total_cent)}${f.rectifica ? ` · rectifica ${f.rectifica}` : f.rectificada_por ? ` · rectificada por ${f.rectificada_por}` : ""}`)))) : null,
    x && !x.hasta ? h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoTerminarCuota(x) }, "Terminar")) : null);
}

async function dialogoEmpezarCuota(versionId) {
  const p = await api("GET", `/api/cuotas-gestion/${versionId}`), soloUna = Object.keys(p.retenciones).length === 1;
  const retencion = selectOpciones("retencion_bp", p.retenciones, p.retencion_bp), cobra = selectOpciones("cobra", p.cobra, "antes", null);
  const plazo = h("input", { type: "number", name: "plazo", min: 0, max: 60, required: true, value: p.plazo_dias });
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, "Poner en marcha"), h("p", {}, h("strong", {}, p.titulo), h("br", {}), h("span", { class: "tenue" }, `${p.cliente} · ${euros(p.total_cent)} ${p.cada_texto}, con impuestos`)),
    h("div", { class: "fila" }, h("label", {}, "Primer día del servicio", h("input", { type: "date", name: "desde", required: true })), h("label", {}, "Cuándo se factura", cobra)),
    h("div", { class: "fila" }, h("label", {}, "Días para pagar", plazo), soloUna ? null : h("label", {}, "Retención de IRPF", retencion)),
    h("p", { class: "tenue pequeno" }, p.entre_empresas ? "Entre empresas: 30 días si no habéis pactado otra cosa, y nunca más de 60 (Ley 3/2004, art. 4)." : "Con un consumidor, el plazo es el que hayáis acordado."),
    h("p", { class: "tenue pequeno" }, "Cuando llegue el día, la factura aparecerá preparada y la apruebas tú. Esto ya no se cambia: si cambia el precio o el plazo, se termina y se hace otro presupuesto."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Poner en marcha")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/cuotas-gestion/${versionId}`, { desde: valor(form, "desde"), cobra: cobra.value, plazo_dias: Number(plazo.value), retencion_bp: Number(retencion.value) });
    cierraDialogo(); avisa("En marcha."); refrescaGestion();
  }));
  abreDialogo(form);
}

function dialogoMotivoCuota(titulo, texto, campo, ejemplo, boton, ruta, cuerpo) {
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, titulo), h("p", { class: "tenue" }, texto), campo, h("label", {}, "Por qué", h("input", { name: "motivo", required: true, minlength: 3, maxlength: 200, autocomplete: "off", placeholder: ejemplo })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, boton)));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await api("POST", ruta, { ...cuerpo(form), motivo: valor(form, "motivo") }); cierraDialogo(); avisa("Guardado."); refrescaGestion(); }));
  abreDialogo(form);
}
function dialogoSaltarCuota(x) { dialogoMotivoCuota("Saltar esta cuota", `${x.titulo}, del ${fecha(x.periodo)} al ${fecha(x.hasta)}. No se factura y no vuelve a salir.`, null, "Por ejemplo: en agosto está cerrado", "No facturarla", `/api/cuotas-gestion/${x.version_id}/saltar`, () => ({ periodo: x.periodo })); }
function dialogoTerminarCuota(x) { dialogoMotivoCuota("Terminar", `${x.titulo}, ${x.cliente}. No se prepara ningún periodo que empiece después del último día. El último va entero: el programa no reparte días sueltos.`, h("label", {}, "Último día del servicio", h("input", { type: "date", name: "hasta", required: true })), "Por ejemplo: cierra el local", "Terminar", `/api/cuotas-gestion/${x.version_id}/terminar`, (f) => ({ hasta: valor(f, "hasta") })); }

// ---------- el documento ----------
async function verFacturaGestion(id) { pintaFacturaGestion(await api("GET", `/api/facturas-gestion/${id}`)); }

function pintaFacturaGestion(f) {
  const d = f.datos, t = d.totales, e = d.emisor, s = d.rectifica ? -1 : 1;
  const fila = (l) => h("tr", {}, h("td", {}, l.descripcion, l.descuento_bp ? h("span", { class: "tenue pequeno" }, ` · descuento del ${pctBp(l.descuento_bp)}`) : null), h("td", { class: "num" }, `${numMil(s * l.cantidad_mil)} ${l.unidad}`), h("td", { class: "num" }, euros(l.precio_cent)), h("td", { class: "num" }, l.iva_bp ? pctBp(l.iva_bp) : "Exento"), h("td", { class: "num" }, euros(s * l.importe_cent)));
  abreDialogo(h("article", { class: "documento-factura documento-presupuesto documento-pres" },
    h("div", { class: "cabecera-doc" }, h("div", { class: "emisor" }, f.logo ? h("img", { class: "logo-doc", src: f.logo, alt: `Logo de ${e.nombre}` }) : null, h("strong", {}, e.nombre), h("span", {}, "NIF " + e.nif), h("span", {}, e.direccion), h("span", {}, [e.telefono, e.correo].filter(Boolean).join(" · "))),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, d.rectifica ? "Factura rectificativa" : "Factura"), h("strong", {}, f.codigo), f.clase ? h("span", {}, CLASES_FACTURA[f.clase]) : null, h("span", {}, "Fecha " + fecha(f.fecha)), h("span", {}, d.periodo ? `Servicio del ${fecha(d.periodo.desde)} al ${fecha(d.periodo.hasta)}` : ({ senal: "Pago recibido el ", parte: "Esta parte, terminada el " }[f.clase] || "Trabajo terminado el ") + fecha(d.fecha_operacion)), f.vencimiento && f.clase !== "senal" ? h("span", {}, "Vence el " + fecha(f.vencimiento)) : null,
        f.rectificada_por ? h("span", { class: "pastilla mal" }, `Rectificada por ${f.rectificada_por.codigo}`) : null)),
    d.rectifica ? h("p", { class: "nota-factura" }, `Rectifica la factura ${d.rectifica.codigo} del ${fecha(d.rectifica.fecha)}: ${d.rectifica.motivo}`) : null,
    h("section", { class: "destinatario" }, h("span", { class: "tenue" }, "Cliente"), h("strong", {}, d.cliente.nombre), h("span", {}, "NIF " + d.cliente.nif), h("span", {}, d.cliente.direccion), h("span", {}, `${d.titulo}${d.lugar ? ` · ${d.lugar}` : ""} (presupuesto ${d.presupuesto})`)),
    h("table", { class: "lineas-factura" }, h("thead", {}, h("tr", {}, h("th", {}, "Trabajo"), h("th", { class: "num" }, "Cantidad"), h("th", { class: "num" }, "Precio sin IVA"), h("th", { class: "num" }, "IVA"), h("th", { class: "num" }, "Importe"))), h("tbody", {}, f.lineas.map(fila))),
    f.clase === "final" ? h("dl", { class: "totales-factura" }, d.completo.descuento_cent ? [h("dt", {}, "Suma"), h("dd", {}, euros(s * d.completo.suma_cent)), h("dt", {}, `Descuento del ${pctBp(d.descuento_bp)}`), h("dd", {}, euros(-s * d.completo.descuento_cent))] : null,
      h("dt", {}, "Trabajo entero, con impuestos"), h("dd", {}, euros(s * d.completo.total_cent)),
      d.deducido.map((a) => [h("dt", {}, `Ya facturado en ${a.codigo} (${CLASES_FACTURA[a.clase].toLowerCase()})`), h("dd", {}, euros(-s * a.por_tipo.reduce((n, x) => n + x.base_cent + x.cuota_cent, 0)))])) : null,
    h("dl", { class: "totales-factura" },
      t.descuento_cent ? [h("dt", {}, "Suma"), h("dd", {}, euros(s * t.suma_cent)), h("dt", {}, `Descuento del ${pctBp(d.descuento_bp)}`), h("dd", {}, euros(-s * t.descuento_cent))] : null,
      t.por_tipo.map((x) => [h("dt", {}, x.iva_bp ? `Base al ${pctBp(x.iva_bp)}` : "Exento de IVA"), h("dd", {}, euros(s * x.base_cent)), x.iva_bp ? [h("dt", {}, `IVA ${pctBp(x.iva_bp)}`), h("dd", {}, euros(s * x.cuota_cent))] : null]),
      h("dt", { class: "total" }, "Total"), h("dd", { class: "total" }, euros(f.total_cent)),
      d.retencion_bp ? [h("dt", {}, `Retención de IRPF (${pctBp(d.retencion_bp)})`), h("dd", {}, euros(-f.retencion_cent)), h("dt", {}, "A pagar"), h("dd", {}, euros(f.total_cent - f.retencion_cent))] : null),
    d.exencion ? h("p", { class: "nota-factura" }, `Exento de IVA: ${d.exencion}`) : null,
    ["senal", "parte"].includes(f.clase) && !d.rectifica ? h("p", { class: "nota-factura" }, `Presupuesto aceptado: ${euros(d.aceptado_cent)} con impuestos. Facturado hasta aquí, con esta: ${euros(d.facturado_antes_cent + t.total_cent)}. Queda por facturar: ${euros(d.aceptado_cent - d.facturado_antes_cent - t.total_cent)}.`) : null,
    h("p", { class: "nota-factura" }, f.demo),
    f.integro ? null : h("p", { class: "alerta" }, "⚠ Esta factura no coincide con lo que se guardó.")),
  f.aviso_plazo ? h("p", { class: "alerta suave no-imprimir" }, f.aviso_plazo) : null,
  h("div", { class: "acciones no-imprimir" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"),
    d.rectifica || f.rectificada_por ? null : h("button", { type: "button", class: "secundario", onclick: () => dialogoRectificarGestion(f) }, "Rectificar"),
    d.rectifica || f.rectificada_por ? null : h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoMovimientos("cobros", f.version_id, `Cobros de ${f.codigo}`, refrescaGestion, f.id)) }, "Cobros"),
    h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir"),
    h("button", { type: "button", onclick: intenta(() => descargaProtegida(`/api/facturas-gestion/${f.id}/pdf`, `factura-${f.codigo}.pdf`)) }, "Descargar PDF")));
}

function dialogoRectificarGestion(f) {
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, `Rectificar ${f.codigo}`),
    h("p", { class: "tenue" }, f.clase ? "Se hace otra factura con los mismos importes en negativo, y ese importe del presupuesto queda por facturar. La primera se conserva." : "Se hace otra factura con los mismos importes en negativo. El presupuesto queda libre para facturarlo otra vez. La primera se conserva."),
    f.clase !== "senal" ? null : h("p", { class: "tenue pequeno" }, "El dinero de la señal sigue apuntado. Si vuelves a hacerla, te preguntará si es el mismo; si no, cuenta para lo demás que te deba, y lo que sobre sale por devolver."),
    h("label", {}, "Qué estaba mal (sale en la rectificativa)", h("input", { name: "motivo", required: true, minlength: 5, maxlength: 300, autocomplete: "off", placeholder: "Por ejemplo: la dirección del cliente" })),
    h("p", { class: "tenue pequeno" }, "Si lo que está mal son los datos del cliente, corrígelos en su ficha antes de volver a facturar."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => pintaFacturaGestion(f) }, "Volver"), h("button", { type: "submit" }, "Hacer la rectificativa")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", `/api/facturas-gestion/${f.id}/rectificar`, { motivo: valor(form, "motivo") });
    avisa(`Rectificativa ${r.codigo} hecha.`); pintaFacturaGestion(r); refrescaGestion();
  }));
  abreDialogo(form);
  form.elements.motivo.focus();
}

// ---------- gastos (GT2) ----------
// Trimestres para elegir: los ocho últimos y los tres últimos años.
function doceMeses() { return `${sumarDias(hoyISO(), -365)}|${hoyISO()}`; }  // lo mismo que cuenta «Hoy»
function periodosGestion() {
  const hoy = hoyISO(), anio = Number(hoy.slice(0, 4)), t0 = Math.ceil(Number(hoy.slice(5, 7)) / 3), lista = [];
  for (let i = 0, a = anio, t = t0; i < 8; i++, t === 1 ? (t = 4, a--) : t--) {
    const fin = new Date(Date.UTC(a, t * 3, 0)).toISOString().slice(0, 10);
    lista.push([`${a}-${String(t * 3 - 2).padStart(2, "0")}-01|${fin}`, `${t}.º trimestre de ${a}`]);
  }
  lista.push([doceMeses(), "Últimos doce meses"]);
  for (let a = anio; a > anio - 3; a--) lista.push([`${a}-01-01|${a}-12-31`, `Todo ${a}`]);
  return lista;
}
function selectorPeriodo(f, recarga) {
  f.periodo ||= periodosGestion()[0][0];
  return h("select", { "aria-label": "Periodo", onchange: intenta(async (ev) => { f.periodo = ev.target.value; await recarga(); }) }, periodosGestion().map(([v, t]) => h("option", { value: v, selected: v === f.periodo }, t)));
}

async function pintaGastosGestion(barra) {
  const f = estado.filtroGastosGestion || (estado.filtroGastosGestion = { q: "", categoria: "", falta: false, anulados: false });
  const cuerpo = h("div", {});
  const recarga = async () => {
    const [desde, hasta] = f.periodo.split("|");
    const r = await api("GET", `/api/gastos-gestion?desde=${desde}&hasta=${hasta}&q=${encodeURIComponent(f.q)}&categoria=${f.categoria}&anulados=${f.anulados}&sin_completar=${f.falta}`);
    if (estado.vista === "presupuestos" && estado.subPres === "gastos") dibuja(r);
  };
  const periodo = selectorPeriodo(f, recarga);
  let espera = null, ultimo = null;
  const buscador = h("input", { type: "search", value: f.q, placeholder: "Buscar por proveedor, número o concepto", "aria-label": "Buscar gastos", oninput: (ev) => { clearTimeout(espera); espera = setTimeout(() => { f.q = ev.target.value; recarga().catch((e) => avisa(e.message, true)); }, 250); } });
  const dibuja = (r) => {
    ultimo = r;
    const abre = (g) => intenta(() => verGastoGestion(g.id, r, recarga));
    const chip = (texto, activo, pulsa) => h("button", { type: "button", class: `chip${activo ? " activa" : ""}`, "aria-pressed": String(activo), onclick: intenta(async () => { pulsa(); await recarga(); }) }, texto);
    const t = r.totales;
    cuerpo.replaceChildren(h("div", { class: "kpis" }, [["Base", euros(t.base_cent)], ["IVA que pone la factura", euros(t.cuota_cent)], ["Total", euros(t.total_cent)], ["Les falta algo", String(t.sin_completar)]].map(([e, v]) => h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, e), h("strong", {}, v)))),
      h("div", { class: "chips", role: "group", "aria-label": "Filtrar gastos" }, chip("Todos", !f.categoria && !f.falta, () => { f.categoria = ""; f.falta = false; }), chip(`Les falta algo · ${t.sin_completar}`, f.falta, () => { f.falta = !f.falta; }),
        r.por_categoria.map((c) => chip(`${c.nombre} · ${euros(c.base_cent)}`, f.categoria === c.categoria, () => { f.categoria = f.categoria === c.categoria ? "" : c.categoria; })), chip("Ver anulados", f.anulados, () => { f.anulados = !f.anulados; })),
      r.gastos.length ? h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-pres tabla-gastos-gestion" },
        h("thead", {}, h("tr", {}, h("th", {}, "Fecha"), h("th", {}, "Proveedor"), h("th", {}, "Categoría"), h("th", {}, "Factura"), h("th", {}, "Estado"), h("th", { class: "num" }, "Base"), h("th", { class: "num" }, "Total"))),
        h("tbody", {}, r.gastos.map((g) => h("tr", { tabindex: 0, class: g.anulado_en ? "de-baja" : null, onclick: abre(g), onkeydown: (ev) => { if (ev.key === "Enter" && ev.target === ev.currentTarget) abre(g)(ev); } },
          h("td", {}, fecha(g.fecha)), h("td", {}, h("strong", {}, g.proveedor_nombre), g.concepto ? h("span", { class: "tenue pequeno bloque" }, g.concepto) : null), h("td", {}, g.categoria_nombre), h("td", { class: "codigo" }, g.numero || "—"),
          h("td", {}, g.anulado_en ? pastillaPres("rechazado", g.motivo === "Corregido" ? "Corregido" : "Anulado") : g.falta.length ? pastillaPres("caducado", `Falta ${g.falta.join(", ")}`) : pastillaPres("aceptado", "Completo")),
          h("td", { class: "num" }, euros(g.base_cent)), h("td", { class: "num" }, h("strong", {}, euros(g.total_cent)))))))))
        : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, t.numero ? "Ningún gasto con ese filtro" : "No hay gastos en estas fechas"), h("span", {}, "Apunta cada factura de tus proveedores con su foto o su PDF."), t.numero ? null : h("button", { type: "button", onclick: () => dialogoGastoGestion(null, r, recarga) }, "Apuntar un gasto")));
  };
  await recarga();
  if (estado.vista !== "presupuestos" || estado.subPres !== "gastos") return;
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Gastos"), h("p", { class: "tenue" }, "Las facturas de tus proveedores, para pagarlas a tiempo y dárselas a tu gestoría.")),
    h("div", { class: "acciones-cabecera" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoProveedoresGestion(ultimo, recarga) }, "Proveedores"), h("button", { type: "button", onclick: () => dialogoGastoGestion(null, ultimo, recarga) }, "Apuntar un gasto"))),
  barra, h("div", { class: "filtros-obras" }, periodo, buscador), cuerpo);
}

async function verGastoGestion(id, r, alCambiar) {
  const g = await api("GET", `/api/gastos-gestion/${id}`);
  const datos = [["Factura", g.numero || "Sin número"], ["Fecha", fecha(g.fecha)], g.fecha_operacion ? ["Servicio o compra", fecha(g.fecha_operacion)] : null, ["NIF", g.proveedor_nif || "—"], ["Categoría", g.categoria_nombre], ["Concepto", g.concepto || "—"],
    ...g.iva.flatMap((x) => (x.tipo_bp ? [[`Base al ${pctBp(x.tipo_bp)}`, euros(x.base_cent)], [`IVA ${pctBp(x.tipo_bp)}`, euros(x.cuota_cent)]] : [["Sin IVA", euros(x.base_cent)]])), ["Total", euros(g.total_cent)],
    ...(g.retencion_bp ? [[`Retención (${pctBp(g.retencion_bp)})`, euros(-g.retencion_cent)], ["A pagar", euros(g.a_pagar_cent)]] : []), ["Vence", fecha(g.vencimiento)], g.anulado_en ? null : ["Pendiente de pagar", euros(g.pendiente_cent)], ["Apuntado", `${fechaHora(g.momento.slice(0, 16))} por ${g.persona}`]].filter(Boolean);
  const nombre = `justificante-${g.recepcion}`;
  abreDialogo(h("h2", {}, g.proveedor_nombre), h("p", { class: "tenue" }, `Gasto ${g.recepcion}`),
    g.anulado_en ? h("p", { class: "alerta" }, g.motivo === "Corregido" ? "Está corregido: vale el que lo sustituye." : `Anulado: ${g.motivo}.`) : g.falta.length ? h("p", { class: "alerta suave" }, `Le falta ${g.falta.join(", ")}. Tu gestoría te lo va a pedir.`) : null,
    h("dl", { class: "cuenta-efectivo datos-gasto" }, datos.map(([k, v]) => h("div", {}, h("dt", {}, k), h("dd", {}, v)))),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"),
      g.tiene_justificante ? h("button", { type: "button", class: "secundario", onclick: intenta(() => descargaProtegida(`/api/gastos-gestion/${g.id}/justificante`, `${nombre}.${{ "application/pdf": "pdf", "image/png": "png", "image/webp": "webp", "application/xml": "xml" }[g.adjunto_mime] || "jpg"}`)) }, "Descargar el justificante") : null,
      g.anulado_en ? null : h("button", { type: "button", class: "secundario", onclick: () => dialogoAnularGasto(g, alCambiar) }, "Anular"),
      g.anulado_en ? null : h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoMovimientos("pagos", g.id, `Pagos de ${g.recepcion}`, alCambiar)) }, "Pagos"),
      g.anulado_en ? null : h("button", { type: "button", onclick: () => dialogoGastoGestion(g, r, alCambiar) }, "Corregir")));
}

function dialogoAnularGasto(g, alCambiar) {
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, `Anular ${g.recepcion}`), h("p", { class: "tenue" }, "Deja de contar en las sumas y en los libros. Se conserva con el motivo."),
    h("label", {}, "Por qué", h("input", { name: "motivo", required: true, minlength: 3, maxlength: 200, autocomplete: "off", placeholder: "Por ejemplo: apuntado dos veces" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Anular el gasto")));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await api("POST", `/api/gastos-gestion/${g.id}/anular`, { motivo: valor(form, "motivo") }); cierraDialogo(); avisa("Gasto anulado."); await alCambiar(); }));
  abreDialogo(form);
}

// `rec` (E3): el documento de la bandeja que se está revisando. El mismo formulario, con el papel al lado y su total.
function dialogoGastoGestion(g, r, alGuardar, rec) {
  const lee0 = (rec && rec.lectura) || {};
  const iva = g ? g.iva : lee0.lineas && lee0.lineas.length ? lee0.lineas : [{ tipo_bp: 2100, base_cent: null, cuota_cent: null }];
  const filas = h("div", { class: "lineas-iva-gasto" }), cuenta = h("p", { class: "total-aceptar", "aria-live": "polite" });
  const retencion = h("input", { name: "retencion", inputmode: "decimal", autocomplete: "off", value: (g || lee0).retencion_bp ? numCampo((g || lee0).retencion_bp).replace(/,00$/, "") : "", placeholder: "0", oninput: () => suma() });
  const cuadra = h("span", { class: "pastilla", role: "status" }), totalPapel = h("input", { inputmode: "decimal", required: true, autocomplete: "off", placeholder: "0,00", value: numCampo(lee0.total_cent), oninput: () => suma() });
  const lee = (x) => (x.value.trim() ? aCent(x.value) : null);
  const suma = () => {
    let base = 0, total = 0;
    for (const f of filas.children) { const b = lee(f.base), c = lee(f.cuota); if (Number.isFinite(b)) { base += b; total += b + (Number.isFinite(c) ? c : 0); } }
    let bp = 0; try { bp = leePct(retencion.value, "Retención"); } catch { /* se dice al guardar */ }
    const ret = Math.round(base * bp / 10000), papel = rec ? lee(totalPapel) : null;
    if (rec) { const bien = Number.isFinite(papel) && (papel === total || (ret > 0 && Math.abs(papel - (total - ret)) <= 1)), falta = Math.min(Math.abs(total - papel), ret ? Math.abs(total - ret - papel) : Infinity); cuadra.className = `pastilla ${bien ? "ok" : "aviso"}`; cuadra.textContent = !Number.isFinite(papel) ? "Escribe el total del papel" : bien ? "Cuadra" : `No cuadra: ${euros(falta)} de diferencia`; }
    cuenta.replaceChildren("Total ", h("strong", {}, euros(total)), ...(ret ? [` · a pagar ${euros(total - ret)}`] : []));
  };
  const pon = (x) => {
    const tipo = h("select", { "aria-label": "Tipo de IVA" }, Object.entries(r.tipos_iva).sort((a, b) => b[0] - a[0]).map(([v, t]) => h("option", { value: v, selected: Number(v) === x.tipo_bp }, t)));
    const base = h("input", { inputmode: "decimal", autocomplete: "off", placeholder: "0,00", "aria-label": "Base", value: numCampo(x.base_cent) }), cuota = h("input", { inputmode: "decimal", autocomplete: "off", placeholder: "0,00", "aria-label": "Cuota de IVA", value: numCampo(x.cuota_cent) });
    const pone = () => { const b = lee(base); cuota.value = Number.isFinite(b) ? numCampo(Math.round(b * Number(tipo.value) / 10000)) : ""; suma(); };
    tipo.addEventListener("change", pone); base.addEventListener("input", pone); cuota.addEventListener("input", suma);
    const fila = h("div", { class: "fila-iva-gasto" }, h("label", {}, "IVA", tipo), h("label", {}, "Base", base), h("label", {}, "Cuota", cuota));
    Object.assign(fila, { tipo, base, cuota });
    filas.append(fila);
  };
  iva.forEach(pon); suma();
  const cat = selectOpciones("categoria", r.categorias, g ? g.categoria : null, "Elige…", { required: true });
  const nif = h("input", { name: "nif", maxlength: 20, autocomplete: "off", value: g ? (r.proveedores.find((x) => x.id === g.proveedor_id) || {}).nif || g.proveedor_nif || "" : lee0.nif || "" });  // el de hoy: pudo corregirse en Proveedores
  const prov = h("input", { name: "proveedor", required: true, minlength: 2, maxlength: 120, list: "proveedores-gestion", autocomplete: "off", value: g ? g.proveedor_nombre : lee0.proveedor || "", onchange: () => {  // si ya le compraste algo, su NIF y su categoría
    const p = r.proveedores.find((x) => x.nombre.toLowerCase() === prov.value.trim().toLowerCase());
    if (p) { if (p.nif) nif.value = p.nif; if (!cat.value && p.categoria) cat.value = p.categoria; }
  } });
  const archivo = h("input", { type: "file", accept: "application/pdf,image/jpeg,image/png,image/webp" });
  const otra = h("label", { class: "casilla", hidden: true }, h("input", { type: "checkbox", name: "es_otra" }), "Es otra factura, no la misma");
  const error = h("p", { class: "alerta", role: "alert", hidden: true });
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, rec ? "Revisar y apuntar" : g ? `Corregir ${g.recepcion}` : "Apuntar un gasto"),
    rec ? avisoLectura(rec) : null,
    g ? h("p", { class: "tenue pequeno" }, "Se apunta otra vez con el mismo número y el de antes queda guardado como corregido.") : null,
    h("div", { class: "fila" }, h("label", {}, "Proveedor", prov, h("datalist", { id: "proveedores-gestion" }, r.proveedores.map((p) => h("option", { value: p.nombre })))), h("label", {}, "NIF", nif)),
    h("div", { class: "fila" }, h("label", {}, "Número de factura", h("input", { name: "numero", maxlength: 40, autocomplete: "off", value: g ? g.numero || "" : lee0.numero || "" })), h("label", {}, "Fecha de la factura", h("input", { type: "date", name: "fecha", required: true, max: hoyISO(), value: g ? g.fecha : rec ? lee0.fecha || "" : hoyISO() }))),
    h("div", { class: "fila" }, h("label", {}, "Categoría", cat), h("label", {}, "Vence el", h("input", { type: "date", name: "vencimiento", value: g ? g.vencimiento : lee0.vencimiento || "" }))),
    filas, h("button", { type: "button", class: "enlace", onclick: () => { const usados = [...filas.children].map((f) => Number(f.tipo.value)), libre = [2100, 1000, 400, 0].find((x) => !usados.includes(x)); if (libre === undefined) return avisa("Ya están los cuatro.", true); pon({ tipo_bp: libre, base_cent: null, cuota_cent: null }); } }, "Lleva otro tipo de IVA"),
    h("details", { class: "bloque-plegable", open: !!((g || lee0).retencion_bp || (g || lee0).concepto || (g || lee0).fecha_operacion) || null }, h("summary", {}, "Concepto, retención y día de la compra"),
      h("label", {}, "Concepto", h("input", { name: "concepto", maxlength: 200, autocomplete: "off", value: g ? g.concepto || "" : lee0.concepto || "" })),
      h("div", { class: "fila" }, h("label", {}, "Retención de IRPF que pone la factura (%)", retencion), h("label", {}, "Día del servicio o la compra, si es otro", h("input", { type: "date", name: "fecha_operacion", max: hoyISO(), value: g ? g.fecha_operacion || "" : lee0.fecha_operacion || "" })))),
    rec ? h("div", { class: "fila" }, h("label", {}, "Total que pone la factura", totalPapel), h("div", { class: "cuadra" }, cuadra)) : null,
    rec ? null : r.puede_adjuntar ? h("label", {}, g && g.tiene_justificante ? "Justificante (si no eliges otro, se queda el que tenía)" : "Justificante: PDF o foto", archivo) : h("p", { class: "tenue pequeno" }, "Para guardar justificantes, el programa necesita su carpeta de archivos."),
    cuenta, error, otra,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), rec ? h("button", { type: "button", class: "secundario", onclick: () => dialogoDescartarRecibida(rec, alGuardar) }, "Descartar") : null, h("button", { type: "submit" }, g ? "Guardar la corrección" : rec ? "Está bien: apuntarla" : "Apuntar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const lineas = [...filas.children].filter((f) => f.base.value.trim()).map((f) => ({ tipo_bp: Number(f.tipo.value), base_cent: aCent(f.base.value), cuota_cent: f.cuota.value.trim() ? aCent(f.cuota.value) : null }));
    if (!lineas.length || lineas.some((x) => !Number.isInteger(x.base_cent) || (x.cuota_cent !== null && !Number.isInteger(x.cuota_cent)))) throw new Error("Escribe la base y la cuota como en la factura, por ejemplo 145,20.");
    const fich = archivo.files && archivo.files[0];
    if (fich && fich.size > 8 * 1024 * 1024) throw new Error("El justificante pasa de 8 MB: haz la foto más pequeña o guarda el PDF de nuevo.");
    const cuerpo = { proveedor: prov.value, nif: nif.value || null, numero: valor(form, "numero") || null, fecha: valor(form, "fecha"), fecha_operacion: valor(form, "fecha_operacion") || null, categoria: cat.value, concepto: valor(form, "concepto") || null, lineas,
      retencion_bp: leePct(retencion.value, "Retención"), vencimiento: valor(form, "vencimiento") || null, adjunto_base64: fich ? await leeArchivo(fich) : null, es_otra: form.elements.es_otra.checked };
    try {
      const x = rec ? await api("POST", `/api/facturas-recibidas/${rec.id}/apuntar`, { total_cent: aCent(totalPapel.value), gasto: cuerpo }) : await api("POST", g ? `/api/gastos-gestion/${g.id}/corregir` : "/api/gastos-gestion", cuerpo);
      cierraDialogo(); avisa(g ? "Gasto corregido." : `Gasto ${x.recepcion} apuntado: ${euros(x.total_cent)}.`); await alGuardar();
    } catch (e) {  // el aviso se queda en el formulario; si parece repetido, se puede decir que es otra
      error.textContent = e.message; error.hidden = false; if (/parece el mismo/.test(e.message)) otra.hidden = false;
      error.scrollIntoView({ block: "center" });
    }
  }));
  if (rec) abreDialogo(h("div", { class: "revisa-factura" }, rec.papel, form)); else abreDialogo(form);
  if (!g) prov.focus();
}

// ---------- la bandeja de facturas de proveedores (E3) ----------
function avisoLectura(rec) {
  if (!rec.lectura) return h("p", { class: "tenue pequeno" }, "Copia los datos del documento. Antes de apuntarla se comprueba que cuadra con su total.", rec.hay_lector ? h("button", { type: "button", class: "enlace", onclick: intenta(async () => { await api("POST", `/api/facturas-recibidas/${rec.id}/leer`); await revisaRecibida(rec.id); }) }, "Leerla") : null);
  if (rec.electronica && !rec.lectura.dudas.length) return h("p", { class: "tenue pequeno" }, "Leída del propio archivo, sin IA. Mira que sea tuya y elige la categoría.");
  return h("div", { class: "alerta suave" }, h("p", {}, rec.electronica ? "Leída del propio archivo, sin IA. Antes de apuntarla, mira esto:" : `Rellenado por: ${rec.lectura_de}. Compruébalo todo con el papel.`), rec.lectura.dudas.length ? h("ul", { class: "efectos" }, rec.lectura.dudas.map((x) => h("li", {}, x))) : null);
}

async function pintaRecibidas(barra) {
  const vistaAqui = () => estado.vista === "presupuestos" && estado.subPres === "recibidas";
  let r = await api("POST", "/api/facturas-recibidas/mirar");
  if (!vistaAqui()) return;
  const cuerpo = h("div", {});
  const recarga = async () => { r = await api("GET", "/api/facturas-recibidas"); if (vistaAqui()) dibuja(); };
  const sube = async (archivos) => {
    const mal = []; let bien = 0;
    for (const f of archivos) {
      try { if (f.size > 8 * 1024 * 1024) throw new Error("pasa de 8 MB"); await api("POST", "/api/facturas-recibidas", { nombre: f.name, archivo_base64: await leeArchivo(f) }); bien++; } catch (e) { mal.push(`${f.name}: ${e.message}`); }
    }
    await recarga();
    if (mal.length) avisa(mal.join(" · "), true); else avisa(`${plural(bien, "factura", "facturas")} en la bandeja.`);
  };
  const elige = h("input", { type: "file", multiple: true, accept: "application/pdf,image/jpeg,image/png,image/webp,.xml,.xsig,text/xml,application/xml", onchange: intenta(async (ev) => { await sube([...ev.target.files]); ev.target.value = ""; }) });
  const zona = h("label", { class: "zona-soltar", ondragover: (ev) => { ev.preventDefault(); zona.classList.add("encima"); }, ondragleave: () => zona.classList.remove("encima"), ondrop: intenta(async (ev) => { ev.preventDefault(); zona.classList.remove("encima"); await sube([...ev.dataTransfer.files]); }) },
    h("strong", {}, "Suelta aquí las facturas, o elígelas"), h("span", { class: "tenue pequeno" }, "PDF, foto o factura electrónica (XML), varias a la vez. La electrónica se rellena sola."), elige);
  const dibuja = () => cuerpo.replaceChildren(...[
    r.aviso ? h("p", { class: "alerta suave" }, r.aviso) : null,
    r.tiene_nif ? null : h("p", { class: "alerta suave" }, "Falta el NIF de tu negocio: con él, el programa avisa si una factura electrónica va a nombre de otro. ", h("button", { type: "button", class: "enlace", onclick: () => { estado.subPres = "datos"; pintaPresupuestos().catch((e) => avisa(e.message, true)); } }, "Ponerlo")),
    r.sin_leer && r.sin_leer.length ? h("p", { class: "alerta suave" }, `De la carpeta no se ha podido traer: ${r.sin_leer.join(", ")}. Entran PDF, fotos y facturas electrónicas (Facturae y UBL) de hasta 8 MB.`) : null,
    r.pendientes.length ? h("section", { class: "tarjeta" }, h("h2", {}, `Por revisar · ${r.pendientes.length}`), h("ul", { class: "lista-versiones" }, r.pendientes.map((x) => h("li", {},
      h("button", { type: "button", class: "enlace", onclick: intenta(() => revisaRecibida(x.id, recarga)) }, x.lectura && x.lectura.proveedor ? x.lectura.proveedor : x.nombre), h("span", { class: "tenue pequeno" }, [x.lectura && x.lectura.proveedor ? x.nombre : null, `${x.origen === "carpeta" ? "de la carpeta" : "subida"} el ${fechaHora(x.llegada.slice(0, 16))}`, x.lectura && x.lectura.total_cent ? euros(x.lectura.total_cent) : null].filter(Boolean).join(" · ")),
      x.lectura ? h("span", { class: `pastilla ${x.lectura.dudas.length ? "aviso" : "ok"}` }, x.lectura.dudas.length ? plural(x.lectura.dudas.length, "duda", "dudas") : "Cuadra") : null, h("button", { type: "button", class: "secundario", onclick: intenta(() => revisaRecibida(x.id, recarga)) }, "Revisar")))))
      : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "No hay nada por revisar"), h("span", {}, "Las facturas que sueltes aquí o guardes en la carpeta esperan a que las mires.")),
    r.decididas.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Lo último"), h("ul", { class: "lista-versiones" }, r.decididas.map((x) => h("li", { class: x.estado === "descartada" ? "de-baja" : null }, h("span", {}, x.nombre), h("span", { class: "tenue pequeno" }, x.estado === "apuntada" ? `${x.recepcion} · ${x.proveedor_nombre}${x.gasto_id ? "" : " · gasto anulado"}` : `Descartada: ${x.motivo}`),
      x.gasto_id ? h("button", { type: "button", class: "enlace", onclick: intenta(async () => verGastoGestion(x.gasto_id, await listaGastosDialogo(), recarga)) }, "Ver el gasto") : h("button", { type: "button", class: "enlace", onclick: intenta(async () => { await api("POST", `/api/facturas-recibidas/${x.id}/recuperar`); avisa("Vuelve a estar por revisar."); await recarga(); }) }, "Recuperar"))))) : null].filter(Boolean));
  dibuja();
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Facturas por revisar"), h("p", { class: "tenue" }, "Las de tus proveedores. Nada se apunta hasta que lo miras y cuadra."))), barra, zona,
    r.carpeta ? h("p", { class: "tenue pequeno" }, "O guárdalas en esta carpeta del ordenador y aparecerán aquí al abrir: ", h("code", {}, r.carpeta), ". El programa no borra ni mueve nada de ella.") : h("p", { class: "alerta suave" }, "Para guardar documentos, el programa necesita su carpeta de archivos."), cuerpo);
  if (r.nuevas) avisa(`${plural(r.nuevas, "factura nueva", "facturas nuevas")} de la carpeta.`);
}

// El detalle de un gasto necesita las categorías y los proveedores de la lista.
async function listaGastosDialogo() { return api("GET", `/api/gastos-gestion?desde=${hoyISO()}&hasta=${hoyISO()}`); }

async function revisaRecibida(id, alAcabar) {
  const r = await api("GET", `/api/facturas-recibidas/${id}`);
  let url = null;
  if (!r.electronica) {  // la electrónica se enseña con lo que trae dentro: el archivo solo se baja
    const resp = await fetch(`/api/facturas-recibidas/${id}/documento`, { headers: { Authorization: "Bearer " + estado.token } });
    if (!resp.ok) throw new Error("No se puede abrir el documento.");
    url = URL.createObjectURL(await resp.blob());
  }
  const papel = r.electronica ? papelElectronico(r) : h("div", { class: "papel" }, h("p", { class: "tenue pequeno" }, r.nombre), r.mime.startsWith("image/") ? h("img", { src: url, alt: `Documento ${r.nombre}` }) : null,
    h("button", { type: "button", class: "secundario", onclick: () => window.open(url, "_blank", "noopener") }, r.mime.startsWith("image/") ? "Ver en grande" : "Abrir el PDF al lado"));
  dialogoGastoGestion(null, r, alAcabar || (async () => { if (estado.vista === "presupuestos") await pintaPresupuestos(); }), { ...r, papel });
}

// Lo que dice una factura electrónica, puesto como una factura: es «el papel» de un archivo que nadie puede leer a ojo.
function papelElectronico(r) {
  const e = r.electronica, dinero = (c) => (c === null || c === undefined ? "—" : e.moneda === "EUR" ? euros(c) : `${numCampo(c)} ${e.moneda}`);
  const parte = (t, x) => h("div", {}, h("span", { class: "tenue pequeno" }, t), h("strong", { class: "bloque" }, x.nombre), h("span", { class: "tenue pequeno" }, x.nif ? `NIF ${x.nif}` : "Sin NIF"));
  return h("div", { class: "papel" }, h("article", { class: "papel-electronico" },
    h("p", { class: "tenue pequeno" }, `${r.nombre} · ${e.formato}`),
    h("div", { class: "partes-factura" }, parte("De", e.emisor), parte("Para", e.cliente)),
    h("p", {}, h("strong", {}, `Factura ${e.numero}`), ` del ${fecha(e.fecha)}${e.vencimiento ? `, vence el ${fecha(e.vencimiento)}` : ""}`),
    e.lineas.length ? h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "Qué es"), h("th", { class: "num" }, "Cant."), h("th", { class: "num" }, "Importe"))),
      h("tbody", {}, e.lineas.map((x) => h("tr", {}, h("td", {}, x.texto), h("td", { class: "num" }, x.cantidad || "—"), h("td", { class: "num" }, dinero(x.importe_cent)))))) : null,
    e.mas_lineas ? h("p", { class: "tenue pequeno" }, `Y ${plural(e.mas_lineas, "línea más", "líneas más")}: están en el archivo.`) : null,
    h("dl", { class: "cuenta-efectivo datos-gasto" }, e.ajustes.map((x) => h("div", {}, h("dt", {}, x.nombre), h("dd", {}, dinero(x.importe_cent)))), e.impuestos.map((x) => h("div", {}, h("dt", {}, [x.nombre, x.tipo, x.base_cent === null ? null : `de ${dinero(x.base_cent)}`].filter(Boolean).join(" ")), h("dd", {}, dinero(x.cuota_cent)))),
      h("div", { class: "subtotal" }, h("dt", {}, "Total"), h("dd", {}, dinero(e.total_cent))), e.a_pagar_cent !== null && e.a_pagar_cent !== e.total_cent ? h("div", {}, h("dt", {}, "Pide pagar"), h("dd", {}, dinero(e.a_pagar_cent))) : null),
    e.notas.length ? h("div", {}, h("strong", { class: "pequeno" }, "Lo que añade"), e.notas.map((x) => h("p", { class: "tenue pequeno" }, x))) : null,
    h("p", { class: "tenue pequeno" }, e.firmada ? "Lleva firma electrónica. El programa no comprueba si es válida." : "No lleva firma electrónica.")),
    h("button", { type: "button", class: "secundario", onclick: intenta(() => descargaProtegida(`/api/facturas-recibidas/${r.id}/documento`, `${r.nombre.replace(/\.(xml|xsig)$/i, "")}.xml`)) }, "Bajar el archivo"));
}

function dialogoDescartarRecibida(rec, alAcabar) {
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, "Descartar el documento"), h("p", { class: "tenue" }, `${rec.nombre}. No se apunta como gasto. Se conserva y se puede recuperar.`), h("label", {}, "Por qué", h("input", { name: "motivo", required: true, minlength: 3, maxlength: 200, autocomplete: "off", placeholder: "Por ejemplo: es un albarán" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Descartar")));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await api("POST", `/api/facturas-recibidas/${rec.id}/descartar`, { motivo: valor(form, "motivo") }); cierraDialogo(); avisa("Descartada."); await alAcabar(); }));
  abreDialogo(form);
}

function dialogoProveedoresGestion(r, alCambiar) {
  const lista = h("ul", { class: "lista-versiones" });
  const dibuja = (ps) => lista.replaceChildren(...(ps.length ? ps.map((p) => {
    const nif = h("input", { value: p.nif || "", maxlength: 20, "aria-label": `NIF de ${p.nombre}`, placeholder: "NIF" });
    return h("li", {}, h("strong", {}, p.nombre), h("span", { class: "tenue pequeno" }, p.gastos ? `${plural(p.gastos, "gasto", "gastos")} · ${euros(p.total_cent)} · último, ${fecha(p.ultimo)}` : "Sin gastos"), nif,
      h("button", { type: "button", class: "secundario", onclick: intenta(async () => { const x = await api("PUT", `/api/proveedores-gestion/${p.id}/nif`, { nif: nif.value }); avisa("NIF guardado."); dibuja(x.proveedores); await alCambiar(); }) }, "Guardar el NIF"));
  }) : [h("li", {}, "Salen aquí al apuntar el primer gasto.")]));
  dibuja(r.proveedores);
  abreDialogo(h("h2", {}, "Proveedores"), h("p", { class: "tenue" }, "Los gastos ya apuntados conservan el NIF que tenían: si estaba mal, corrígelos uno a uno."), lista,
    h("div", { class: "acciones" }, h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

// ---------- qué me deben y qué debo (GT3) ----------
async function pintaCuentasGestion(barra) {
  const r = await api("GET", "/api/cuentas-gestion");
  if (estado.vista !== "presupuestos" || estado.subPres !== "cuentas") return;
  const solo = soloFacturas(), s = r.sumas, repinta = () => { if (estado.vista === "presupuestos" && estado.subPres === "cuentas") return pintaCuentasGestion(barra); };
  const plazo = (x) => (x.vencida ? pastillaPres("rechazado", `Vencida hace ${plural(x.dias, "día", "días")}`) : x.dias === 0 ? pastillaPres("caducado", "Vence hoy") : pastillaPres("borrador", `Vence el ${fecha(x.vencimiento)}`));
  const medias = (ya) => (ya ? h("span", { class: "tenue pequeno bloque" }, `Ya van ${euros(ya)}`) : null);
  const tabla = (filas, vacio, cabeza, fila) => (filas.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-cuentas" }, h("thead", {}, h("tr", {}, cabeza.map((c, i) => h("th", { class: i === cabeza.length - 2 ? "num" : null }, c)))), h("tbody", {}, filas.map(fila)))) : h("p", { class: "tenue" }, vacio));
  const cobrar = h("section", { class: "tarjeta" }, h("h2", {}, "Te deben"), tabla(r.cobrar, "Nadie te debe nada.", ["Factura", "Plazo", "Pendiente", ""], (x) => h("tr", {},
    h("td", {}, h("button", { type: "button", class: "enlace", onclick: intenta(() => verFacturaGestion(x.id)) }, x.codigo), h("span", { class: "tenue pequeno bloque" }, x.cliente)), h("td", {}, plazo(x)),
    h("td", { class: "num" }, h("strong", {}, euros(x.pendiente_cent)), medias(x.cobrado_cent)),
    h("td", {}, h("div", { class: "acciones-fila" }, h("button", { type: "button", class: "secundario pequeno", onclick: intenta(() => dialogoAvisoCobro(x.id)) }, "Avisar"), h("button", { type: "button", class: "pequeno", onclick: intenta(() => dialogoMovimientos("cobros", x.version_id, `Cobros de ${x.codigo}`, repinta, x.id)) }, "Cobrado"))))));
  const pagar = h("section", { class: "tarjeta" }, h("h2", {}, "Debes"), tabla(r.pagar, "No debes nada a nadie.", ["Gasto", "Plazo", "Pendiente", ""], (x) => h("tr", {},
    h("td", {}, h("strong", {}, x.proveedor_nombre), h("span", { class: "tenue pequeno bloque" }, [x.recepcion, x.numero ? `factura ${x.numero}` : null].filter(Boolean).join(" · "))), h("td", {}, plazo(x)),
    h("td", { class: "num" }, h("strong", {}, euros(x.pendiente_cent)), medias(x.pagado_cent)),
    h("td", {}, h("div", { class: "acciones-fila" }, h("button", { type: "button", class: "pequeno", onclick: intenta(() => dialogoMovimientos("pagos", x.id, `Pagos de ${x.recepcion}`, repinta)) }, "Pagado"))))));
  const devolver = r.devolver.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Tienes que devolver"), h("p", { class: "tenue pequeno" }, "Han pagado más de lo que dice su factura vigente, porque la anterior se rectificó."), h("ul", { class: "lista-versiones" }, r.devolver.map((x) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: () => abrePresupuesto(x.pres_id) }, `${x.numero} · ${x.titulo}`), h("span", { class: "tenue pequeno" }, `${x.cliente} · ${euros(x.por_devolver_cent)}`),
    h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoMovimientos("cobros", x.version_id, `Cobros de ${x.numero}`, repinta)) }, "Devuelto"))))) : null;
  const f = estado.filtroLibros || (estado.filtroLibros = { periodo: periodosGestion()[trimestreDe(hoyISO()).t === Math.ceil(Number(hoyISO().slice(5, 7)) / 3) ? 0 : 1][0] });
  const periodo = selectorPeriodo(f, async () => {});
  const baja = (libro) => intenta(async () => { const [desde, hasta] = f.periodo.split("|"); await descargaProtegida(`/api/libros-gestion/${libro}.csv?desde=${desde}&hasta=${hasta}`, `libro-${libro}-${desde}-${hasta}.csv`); avisa("Libro descargado."); });
  const libros = h("section", { class: "tarjeta" }, h("h2", {}, solo ? "Para tu gestoría" : "Libros para tu gestoría"), h("p", { class: "tenue" }, "Con las columnas de la Orden HAC/773/2019. El concepto del modelo y lo que es gasto en el IRPF van vacíos: los pone tu gestoría. No calcula los modelos 303, 130 ni 111."),
    h("div", { class: "filtros-obras" }, periodo, solo ? null : h("button", { type: "button", class: "secundario", onclick: baja("ingresos") }, "Ingresos (CSV)"), h("button", { type: "button", class: "secundario", onclick: baja("gastos") }, "Gastos (CSV)"),
      h("button", { type: "button", onclick: intenta(async () => { const [desde, hasta] = f.periodo.split("|"); await descargaProtegida(`/api/libros-gestion/gestoria.zip?desde=${desde}&hasta=${hasta}`, `gestoria-${desde}-${hasta}.zip`); avisa(solo ? "Descargado: el libro de gastos y los justificantes. Mándaselo tú." : "Descargado: los libros, tus facturas y los justificantes. Mándaselo tú."); }) }, "Todo en un ZIP")));
  const kpi = (t, cifra, detalle, mal) => h("div", { class: `kpi estatico${mal ? " kpi-aviso" : ""}` }, h("span", { class: "tenue" }, t), h("strong", {}, cifra), h("span", { class: "detalle" }, detalle));
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, solo ? "Pagos y gestoría" : "Cobros y pagos"), h("p", { class: "tenue" }, solo ? "Lo que debes y lo que le mandas a tu gestoría." : "Lo que te deben, lo que debes y los libros."))), barra,
    h("div", { class: `kpis${solo ? " kpis-dos" : ""}` }, solo ? null : [kpi("Te deben", euros(s.cobrar_cent), plural(r.cobrar.length, "factura", "facturas")), kpi("Vencido por cobrar", euros(s.vencido_cent), s.vencido_cent ? "El aviso ya está escrito" : "Al día", s.vencido_cent > 0)], kpi("Debes", euros(s.pagar_cent), plural(r.pagar.length, "gasto", "gastos")), kpi("Vencido por pagar", euros(s.pagar_vencido_cent), s.pagar_vencido_cent ? "Mira los primeros de la lista" : "Al día", s.pagar_vencido_cent > 0)),
    devolver, solo ? null : cobrar, pagar, libros);
  document.querySelector(".pestanas .activa")?.scrollIntoView({ inline: "center", block: "nearest" });  // en el móvil no cabe
}

// Cobros de un presupuesto facturado o pagos de un gasto: lo apuntado y uno más, entero o a medias.
async function dialogoMovimientos(tabla, clave, titulo, alCambiar, facturaId) {
  const ruta = `/api/${tabla}-gestion/${clave}`, cobros = tabla === "cobros";
  const dibuja = (r) => {
    const devolver = cobros && r.por_devolver_cent > 0, deEsta = cobros && r.facturas.length > 1 && r.facturas.find((x) => x.id === facturaId);
    // Con varias facturas (cuotas, señal y final), las cuentas y el cobro son los de la que se ha abierto.
    const de = !devolver && deEsta ? deEsta : r, queda = devolver ? r.por_devolver_cent : de.pendiente_cent;
    const importe = h("input", { name: "importe", inputmode: "decimal", required: true, autocomplete: "off", value: numCampo(queda) });
    const form = queda ? h("form", { class: "dialogo-plan" }, h("div", { class: "fila" }, h("label", {}, devolver ? "Cuánto devuelves" : cobros ? "Cuánto te han pagado" : "Cuánto has pagado", importe), h("label", {}, "Qué día", h("input", { type: "date", name: "fecha", required: true, max: hoyISO(), value: hoyISO() }))),
      h("label", {}, "Cómo", selectOpciones("forma", r.formas, "transferencia", null)), h("label", {}, "Nota (si quieres)", h("input", { name: "nota", maxlength: 200, autocomplete: "off" })),
      h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"), h("button", { type: "submit" }, devolver ? "Apuntar la devolución" : cobros ? "Apuntar el cobro" : "Apuntar el pago"))) : h("div", { class: "acciones" }, h("button", { type: "button", onclick: cierraDialogo }, "Cerrar"));
    if (queda) form.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const c = aCent(importe.value);
      if (!Number.isInteger(c) || c <= 0) throw new Error("Escribe el importe, por ejemplo 145,20.");
      let x;
      try { x = await api("POST", ruta, { importe_cent: c, fecha: valor(form, "fecha"), forma: form.elements.forma.value, nota: valor(form, "nota") || null, ya_vista: cobros ? r.cobrado_cent : r.pagado_cent, ...(devolver ? { tipo: "devolucion" } : deEsta ? { factura_id: deEsta.id } : {}) }); } catch (e) { if (e.cambiado) { dibuja(await api("GET", ruta)); const i = document.querySelector("#dialogo input[name=importe]"); if (i) i.value = ""; } throw e; }  // en blanco: que otro toque no apunte todo lo que queda
      const y = (!devolver && deEsta && x.facturas.find((z) => z.id === deEsta.id)) || x;
      avisa(y.pendiente_cent ? `Apuntado. Quedan ${euros(y.pendiente_cent)}.` : "Apuntado. No queda nada pendiente."); dibuja(x); if (alCambiar) await alCambiar();
    }));
    const total = cobros ? de.a_cobrar_cent : r.a_pagar_cent, ya = cobros ? de.cobrado_cent : r.pagado_cent;
    abreDialogo(h("h2", {}, titulo), h("p", {}, `${euros(ya)} de ${euros(total)}. `, h("strong", {}, devolver ? `Sobran ${euros(r.por_devolver_cent)}` : de.pendiente_cent ? `Quedan ${euros(de.pendiente_cent)}` : "Está todo")),
      cobros && r.facturas.length > 1 ? h("p", { class: "tenue pequeno" }, `En todo el presupuesto, ${euros(r.cobrado_cent)} cobrados de ${euros(r.a_cobrar_cent)}. Debajo, todos sus cobros. `, r.facturas.filter((x) => x.pendiente_cent || !x.periodo).map((x) => `${x.codigo} (${x.periodo ? `cuota del ${fecha(x.periodo)}` : CLASES_FACTURA[x.clase].toLowerCase()}): ${x.pendiente_cent ? `quedan ${euros(x.pendiente_cent)}` : "cobrada"}`).join(" · ")) : null,
      r.movimientos.length ? h("ul", { class: "lista-versiones" }, r.movimientos.map((m) => h("li", { class: m.anulado_en ? "de-baja" : null }, h("strong", {}, `${m.tipo === "devolucion" ? "−" : ""}${euros(m.importe_cent)}`), h("span", { class: "tenue pequeno" }, `${fecha(m.fecha)} · ${m.forma_texto}${m.tipo === "devolucion" ? " · devolución" : ""}${m.factura ? ` · ${m.factura}` : ""}${m.nota ? ` · ${m.nota}` : ""}${m.anulado_en ? ` · anulado: ${m.motivo}` : ""}`),
        m.anulado_en ? null : h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoAnularMovimiento(tabla, m, () => dialogoMovimientos(tabla, clave, titulo, alCambiar, facturaId), alCambiar) }, "Anular")))) : null, form);
  };
  dibuja(await api("GET", ruta));
}

function dialogoAnularMovimiento(tabla, m, volver, alCambiar) {
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, `Anular ${euros(m.importe_cent)} del ${fecha(m.fecha)}`), h("p", { class: "tenue" }, "Vuelve a contar como pendiente. Se conserva con el motivo."),
    h("label", {}, "Por qué", h("input", { name: "motivo", required: true, minlength: 3, maxlength: 200, autocomplete: "off", placeholder: "Por ejemplo: era de otra factura" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(volver) }, "Volver"), h("button", { type: "submit" }, "Anular")));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await api("POST", `/api/${tabla}-gestion/${m.id}/anular`, { motivo: valor(form, "motivo") }); avisa("Anulado."); await volver(); if (alCambiar) await alCambiar(); }));
  abreDialogo(form);
}

async function dialogoAvisoCobro(facturaId) {
  const m = await api("GET", `/api/facturas-gestion/${facturaId}/aviso`);
  const texto = h("textarea", { rows: 8, maxlength: 1500 }, m.texto);
  abreDialogo(h("div", { class: "dialogo-plan" }, h("h2", {}, `Avisar de ${m.codigo}`), h("p", { class: "tenue pequeno" }, "Está escrito; lo mandas tú. El programa no envía nada ni pide intereses."), h("label", {}, "Mensaje", texto),
    m.telefono || m.email ? null : h("p", { class: "alerta" }, "Este cliente no tiene teléfono ni correo en su ficha."),
    h("div", { class: "botones-mandar" }, m.telefono ? h("button", { type: "button", onclick: () => window.open(enlaceWhatsApp(m.telefono, texto.value), "_blank", "noopener") }, "Abrir WhatsApp") : null,
      m.email ? h("button", { type: "button", class: m.telefono ? "secundario" : null, onclick: () => { window.location.href = `mailto:${encodeURIComponent(m.email)}?subject=${encodeURIComponent(m.asunto)}&body=${encodeURIComponent(texto.value)}`; } }, "Abrir el correo") : null,
      m.telefono ? h("a", { class: "boton secundario", href: `tel:${m.telefono}` }, "Llamar") : null),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"))));
}

// Lo que se añade a «Hoy» (GEP1).
function tarjetasHoyGestion(g) {
  const ve = (sub) => () => { estado.presAbierto = null; estado.subPres = sub; muestra("presupuestos"); };
  const kpi = (t, cifra, detalle, accion, aviso) => h("button", { type: "button", class: `kpi${aviso ? " kpi-aviso" : ""}`, onclick: accion }, h("span", { class: "tenue" }, t), h("strong", {}, cifra), h("span", { class: "detalle" }, detalle));
  const semana = g.pagos_semana.reduce((s, x) => s + x.pendiente_cent, 0);
  const sinHacer = g.por_facturar.length + g.cuotas.length + g.cuotas_por_empezar, importe = g.por_facturar.reduce((n, x) => n + x.queda_cent, 0) + g.cuotas.reduce((n, x) => n + x.total_cent, 0);
  return h("div", { class: "kpis" }, kpi("Por facturar", String(sinHacer), sinHacer ? `${euros(importe)}${g.cuotas.length ? ` · ${plural(g.cuotas.length, "cuota preparada", "cuotas preparadas")}` : " ya aceptados"}` : "Al día", ve("facturas")),
    kpi("Te deben", euros(g.cobrar_cent), g.vencidas.length ? `${euros(g.vencido_cent)} ya vencidos` : "Nada vencido", ve("cuentas"), g.vencidas.length > 0),
    kpi("Pagos de la semana", euros(semana), plural(g.pagos_semana.length, "gasto", "gastos"), ve("cuentas")),
    kpi("Gastos incompletos", String(g.sin_completar), g.sin_completar ? "Les falta NIF, número o justificante" : "Al día", () => { estado.filtroGastosGestion = { q: "", categoria: "", falta: true, anulados: false, periodo: doceMeses() }; ve("gastos")(); }));
}

// ---------- Facturas de proveedores suelto (perfil `facturas`, E3; D-066 en propuesta) ----------
async function pintaFacturasSuelto() {
  const pestanas = { recibidas: ["Por revisar", pintaRecibidas], gastos: ["Gastos", pintaGastosGestion], cuentas: ["Pagos y gestoría", pintaCuentasGestion], datos: ["Mi negocio", pintaMiNegocio] };
  if (!(estado.subPres in pestanas)) estado.subPres = "recibidas";
  const barra = h("div", { class: "pestanas", role: "tablist", "aria-label": "Facturas, gastos y pagos" }, Object.entries(pestanas).map(([clave, [texto]]) =>
    h("button", { type: "button", role: "tab", class: estado.subPres === clave ? "activa" : "", "aria-selected": String(estado.subPres === clave), onclick: () => { estado.subPres = clave; pintaFacturasSuelto().catch((e) => avisa(e.message, true)); } }, texto)));
  return pestanas[estado.subPres][1](barra);
}

async function pintaMiNegocio(barra) {
  const c = estado.cat.centro;
  const form = h("form", { class: "tarjeta form-mis-datos" }, h("h2", {}, "A nombre de quién van tus facturas"),
    h("div", { class: "fila" }, h("label", {}, "Nombre o empresa", h("input", { name: "nombre", required: true, minlength: 2, maxlength: 120, value: c.nombre || "" })), h("label", {}, "NIF", h("input", { name: "nif", required: true, maxlength: 20, autocomplete: "off", value: c.nif || "" }))),
    h("p", { class: "tenue pequeno" }, "Con el NIF, el programa avisa si una factura electrónica va a nombre de otro. En un PDF o una foto lo miras tú."),
    h("div", { class: "acciones" }, h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await api("PUT", "/api/mi-negocio", { nombre: valor(form, "nombre"), nif: valor(form, "nif") }); await cargaCatalogo(); avisa("Guardado."); }));
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Mi negocio"), h("p", { class: "tenue" }, "Tu nombre y tu NIF, para comprobar cada factura."))), barra, form);
}

async function pintaHoyFacturas(r) {
  const cabecera = (...x) => h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, `${saludo()}, ${estado.yo.nombre.split(" ")[0]}`), h("p", { class: "tenue" }, fechaLarga(r.dia))), ...x);
  if (!r.facturas) return pinta(cabecera(), h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Las facturas las llevan Dirección y Administración"), h("span", {}, "Si te llega una, dásela a ellos o guárdala en la carpeta de facturas del ordenador.")));
  const ve = (sub) => () => { estado.subPres = sub; muestra("presupuestos"); };
  const m = await api("POST", "/api/facturas-recibidas/mirar");  // lo que haya llegado a la carpeta
  if (m.nuevas) r = await api("GET", "/api/hoy");
  if (estado.vista !== "hoy") return;
  const f = r.facturas, vencidos = f.pagos.filter((x) => x.vencida), suma = f.pagos.reduce((n, x) => n + x.pendiente_cent, 0);
  const kpi = (t, cifra, detalle, accion, aviso) => h("button", { type: "button", class: `kpi${aviso ? " kpi-aviso" : ""}`, onclick: accion }, h("span", { class: "tenue" }, t), h("strong", {}, cifra), h("span", { class: "detalle" }, detalle));
  const revisar = h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Por revisar"), h("button", { type: "button", class: "enlace", onclick: ve("recibidas") }, "Ver todas")),
    f.pendientes.length ? h("ul", { class: "lista-versiones" }, f.pendientes.map((x) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: intenta(() => revisaRecibida(x.id, async () => { if (estado.vista === "hoy") await pintaHoy(); })) }, x.lectura && x.lectura.proveedor ? x.lectura.proveedor : x.nombre),
      x.lectura && x.lectura.total_cent ? h("span", { class: "tenue pequeno" }, euros(x.lectura.total_cent)) : null, x.lectura ? h("span", { class: `pastilla ${x.lectura.dudas.length ? "aviso" : "ok"}` }, x.lectura.dudas.length ? plural(x.lectura.dudas.length, "duda", "dudas") : "Cuadra") : h("span", { class: "pastilla gris" }, "Por copiar")))) : h("p", { class: "tenue" }, "No hay ninguna esperando."));
  const pagos = h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Toca pagar"), h("button", { type: "button", class: "enlace", onclick: ve("cuentas") }, "Ver los pagos")),
    f.pagos.length ? h("ul", { class: "lista-versiones" }, f.pagos.slice(0, 6).map((x) => h("li", {}, h("strong", {}, x.proveedor_nombre), h("span", { class: "tenue pequeno" }, euros(x.pendiente_cent)), h("span", { class: `pastilla ${x.vencida ? "mal" : "gris"}` }, x.vencida ? `Vencida hace ${plural(x.dias, "día", "días")}` : `Vence el ${fecha(x.vencimiento)}`)))) : h("p", { class: "tenue" }, "Nada en los próximos siete días."));
  const copias = r.copias && r.copias.aviso ? h("section", { class: "tarjeta" }, h("h2", {}, "Copia de seguridad"), h("p", { class: "tenue" }, r.copias.ultima ? `La última es de ${haceCuanto(r.copias.dias)}.` : "Todavía no hay ninguna."), esDireccion() ? h("button", { type: "button", class: "enlace", onclick: () => { estado.pestanaGestion = "copias"; muestra("gestion"); } }, "Hacer una copia ahora") : null) : null;
  pinta(cabecera(h("div", { class: "acciones-cabecera" }, h("button", { type: "button", onclick: ve("recibidas") }, "Meter facturas"))),
    h("div", { class: "kpis" }, kpi("Por revisar", String(f.por_revisar), f.con_dudas ? `${f.con_dudas} con dudas` : "Ninguna con dudas", ve("recibidas"), f.por_revisar > 0), kpi("Pagos de la semana", euros(suma), vencidos.length ? plural(vencidos.length, "vencido", "vencidos") : "Nada vencido", ve("cuentas"), vencidos.length > 0),
      kpi("Gastos incompletos", String(f.sin_completar), f.sin_completar ? "Les falta NIF, número o justificante" : "Al día", () => { estado.filtroGastosGestion = { q: "", categoria: "", falta: true, anulados: false, periodo: doceMeses() }; ve("gastos")(); }), kpi("Apuntado este mes", euros(f.mes.total_cent), plural(f.mes.numero, "gasto", "gastos"), ve("gastos"))),
    f.tiene_nif ? null : h("p", { class: "alerta suave" }, "Falta el NIF de tu negocio: con él, el programa avisa si una factura electrónica va a nombre de otro. ", h("button", { type: "button", class: "enlace", onclick: ve("datos") }, "Ponerlo")),
    h("div", { class: "columnas" }, revisar, h("div", { class: "pila" }, pagos, copias)));
}
