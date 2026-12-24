// Gestión para autónomos (perfil `gestion`, D-062 en propuesta): la factura sale del presupuesto aceptado (GT1).
// Usa las utilidades de app.js y presupuestos.js. Solo el titular y administración; la API tampoco deja a los demás.

NOMBRE_PESTANA_SECTOR.gestion = "Presupuestos y facturas";

function avisoDemoGestion(texto) { return h("p", { class: "alerta suave" }, texto); }

// ---------- lista ----------
async function pintaFacturasGestion(barra) {
  const r = await api("GET", "/api/facturas-gestion");
  if (estado.vista !== "presupuestos" || estado.subPres !== "facturas") return;
  const abre = (id) => intenta(() => verFacturaGestion(id));
  const estadoDe = (f) => (f.rectifica ? pastillaPres("borrador", `Rectifica ${f.rectifica}`) : f.rectificada_por ? pastillaPres("rechazado", `Rectificada por ${f.rectificada_por}`) : pastillaPres("aceptado", "Vigente"));
  const pendientes = r.por_facturar.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Aceptados y sin facturar"),
    h("ul", { class: "lista-versiones" }, r.por_facturar.map((p) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: () => abrePresupuesto(p.pres_id) }, `${p.numero} · ${p.titulo}`),
      h("span", { class: "tenue pequeno" }, ` ${p.cliente} · aceptado el ${fecha(p.aceptado_el)} · ${euros(p.total_cent)} `),
      h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoFacturar(p.version_id)) }, "Hacer factura"))))) : null;
  const lista = r.facturas.length ? h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-pres" },
    h("thead", {}, h("tr", {}, h("th", {}, "Número"), h("th", {}, "Fecha"), h("th", {}, "Cliente"), h("th", {}, "Estado"), h("th", {}, "Vence"), h("th", { class: "num" }, "Total"), h("th", { class: "num" }, "A cobrar"))),
    h("tbody", {}, r.facturas.map((f) => h("tr", { tabindex: 0, onclick: abre(f.id), onkeydown: (ev) => { if (ev.key === "Enter") abre(f.id)(ev); } },
      h("td", { class: "codigo" }, f.codigo), h("td", {}, fecha(f.fecha)), h("td", {}, f.cliente), h("td", {}, estadoDe(f)), h("td", {}, f.vencimiento ? fecha(f.vencimiento) : "—"),
      h("td", { class: "num" }, h("strong", {}, euros(f.total_cent))), h("td", { class: "num" }, euros(f.a_cobrar_cent))))))))
    : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Todavía no hay facturas"), h("span", {}, r.por_facturar.length ? "Haz la primera desde un presupuesto aceptado." : "Salen de los presupuestos aceptados: cuando un cliente acepte uno, aparecerá aquí para facturarlo."));
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Facturas"), h("p", { class: "tenue" }, "Salen de lo que aceptó el cliente, sin volver a escribirlo."))), barra, avisoDemoGestion(r.aviso), pendientes, lista);
}

// Lo que se añade a la pantalla de un presupuesto aceptado.
function bloqueFacturasPres(v, r) {
  if (!["aceptado", "anulado"].includes(v.estado) || (!r.facturas.length && v.estado === "anulado")) return null;
  const pendiente = r.por_facturar.find((p) => p.pres_id === v.id);
  return h("section", { class: "tarjeta" }, h("h2", {}, "Factura"),
    r.facturas.length ? h("ul", { class: "lista-versiones" }, r.facturas.map((f) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: intenta(() => verFacturaGestion(f.id)) }, f.codigo),
      h("span", { class: "tenue pequeno" }, ` ${fecha(f.fecha)} · ${euros(f.total_cent)}${f.rectifica ? ` · rectifica ${f.rectifica}` : f.rectificada_por ? ` · rectificada por ${f.rectificada_por}` : ""}`)))) : h("p", { class: "tenue" }, "Cuando acabes el trabajo, haz la factura: lleva lo mismo que aceptó el cliente."),
    pendiente ? h("div", { class: "acciones" }, h("button", { type: "button", onclick: intenta(() => dialogoFacturar(pendiente.version_id)) }, "Hacer factura")) : null);
}

// ---------- hacer la factura ----------
async function dialogoFacturar(versionId) {
  const p = await api("GET", `/api/facturas-gestion/propuesta/${versionId}`);
  const t = p.totales, soloUna = Object.keys(p.retenciones).length === 1;
  const retencion = selectOpciones("retencion_bp", p.retenciones, p.retencion_bp);
  const cuentas = h("dl", { class: "totales-factura" });
  const dibuja = () => {
    const bp = Number(retencion.value), ret = Math.round(t.base_cent * bp / 10000);
    cuentas.replaceChildren(...[t.por_tipo.map((x) => [h("dt", {}, x.iva_bp ? `Base al ${pctBp(x.iva_bp)}` : "Exento de IVA"), h("dd", {}, euros(x.base_cent)), x.iva_bp ? [h("dt", {}, `IVA ${pctBp(x.iva_bp)}`), h("dd", {}, euros(x.cuota_cent))] : []]),
      h("dt", { class: "total" }, "Total, lo que aceptó"), h("dd", { class: "total" }, euros(t.total_cent)),
      bp ? [h("dt", {}, `Retención de IRPF (${pctBp(bp)})`), h("dd", {}, "−" + euros(ret)), h("dt", {}, "Te pagarán"), h("dd", {}, euros(t.total_cent - ret))] : []].flat(4));
  };
  retencion.addEventListener("change", dibuja);
  dibuja();
  const cliente = [p.cliente.nombre, p.cliente.nif ? `NIF ${p.cliente.nif}` : null, p.cliente.direccion].filter(Boolean).join(" · ");
  const vence = h("input", { type: "date", name: "vencimiento", required: true, min: p.hoy, value: p.vencimiento });
  const trabajo = h("input", { type: "date", name: "fecha_operacion", required: true, max: p.hoy });
  let tocado = false;
  vence.addEventListener("change", () => { tocado = true; });
  // Entre empresas el plazo cuenta desde el trabajo (Ley 3/2004, art. 4.1): se propone otra vez al decir el día.
  trabajo.addEventListener("change", () => { if (p.entre_empresas && !tocado && trabajo.value) { const x = sumarDias(trabajo.value, 30); vence.value = x < p.hoy ? p.hoy : x; } });
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, `Factura de ${p.numero}`),
    h("p", {}, h("strong", {}, p.titulo), h("br", {}), h("span", { class: "tenue" }, cliente)),
    p.falta.length ? h("div", { class: "alerta", role: "alert" }, p.falta.map((x) => h("p", {}, x))) : null, cuentas,
    p.falta.length ? null : [h("div", { class: "fila" }, h("label", {}, "Qué día terminaste el trabajo", trabajo), h("label", {}, "Cuándo vence", vence)),
      h("p", { class: "tenue pequeno" }, p.entre_empresas ? "Entre empresas: 30 días desde el trabajo si no habéis pactado otra cosa, y nunca más de 60 (Ley 3/2004, art. 4)." : "Con un consumidor, el plazo es el que hayáis acordado."),
      soloUna ? null : h("label", {}, "Retención de IRPF", retencion),
      soloUna ? null : h("p", { class: "tenue pequeno" }, "No cambia el total: el cliente te paga menos y lo ingresa por ti. Cuál te toca lo dice tu asesor (RD 439/2007, art. 95)."),
      p.retencion_no ? h("p", { class: "tenue pequeno" }, p.retencion_no) : null,
      h("p", { class: "tenue pequeno" }, "La factura lleva fecha de hoy y ya no se cambia. Si hay un error, se hace una rectificativa.")],
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, p.falta.length ? "Cerrar" : "Cancelar"), p.falta.length ? h("button", { type: "button", onclick: () => { cierraDialogo(); abreFicha(p.cliente_id); } }, "Abrir la ficha del cliente") : h("button", { type: "submit" }, "Hacer la factura")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", "/api/facturas-gestion", { version_id: versionId, fecha_operacion: trabajo.value, vencimiento: vence.value, retencion_bp: Number(retencion.value) });
    avisa(`Factura ${r.codigo} hecha.`); pintaFacturaGestion(r); refrescaGestion();
  }));
  abreDialogo(form);
}

function refrescaGestion() { if (estado.vista === "presupuestos") pintaPresupuestos().catch((e) => avisa(e.message, true)); }

// ---------- el documento ----------
async function verFacturaGestion(id) { pintaFacturaGestion(await api("GET", `/api/facturas-gestion/${id}`)); }

function pintaFacturaGestion(f) {
  const d = f.datos, t = d.totales, e = d.emisor, s = d.rectifica ? -1 : 1;
  const fila = (l) => h("tr", {}, h("td", {}, l.descripcion, l.descuento_bp ? h("span", { class: "tenue pequeno" }, ` · descuento del ${pctBp(l.descuento_bp)}`) : null), h("td", { class: "num" }, `${numMil(s * l.cantidad_mil)} ${l.unidad}`), h("td", { class: "num" }, euros(l.precio_cent)), h("td", { class: "num" }, l.iva_bp ? pctBp(l.iva_bp) : "Exento"), h("td", { class: "num" }, euros(s * l.importe_cent)));
  abreDialogo(h("article", { class: "documento-factura documento-presupuesto documento-pres" },
    h("div", { class: "cabecera-doc" }, h("div", { class: "emisor" }, f.logo ? h("img", { class: "logo-doc", src: f.logo, alt: `Logo de ${e.nombre}` }) : null, h("strong", {}, e.nombre), h("span", {}, "NIF " + e.nif), h("span", {}, e.direccion), h("span", {}, [e.telefono, e.correo].filter(Boolean).join(" · "))),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, d.rectifica ? "Factura rectificativa" : "Factura"), h("strong", {}, f.codigo), h("span", {}, "Fecha " + fecha(f.fecha)), h("span", {}, "Trabajo terminado el " + fecha(d.fecha_operacion)), f.vencimiento ? h("span", {}, "Vence el " + fecha(f.vencimiento)) : null,
        f.rectificada_por ? h("span", { class: "pastilla mal" }, `Rectificada por ${f.rectificada_por.codigo}`) : null)),
    d.rectifica ? h("p", { class: "nota-factura" }, `Rectifica la factura ${d.rectifica.codigo} del ${fecha(d.rectifica.fecha)}: ${d.rectifica.motivo}`) : null,
    h("section", { class: "destinatario" }, h("span", { class: "tenue" }, "Cliente"), h("strong", {}, d.cliente.nombre), h("span", {}, "NIF " + d.cliente.nif), h("span", {}, d.cliente.direccion), h("span", {}, `${d.titulo}${d.lugar ? ` · ${d.lugar}` : ""} (presupuesto ${d.presupuesto})`)),
    h("table", { class: "lineas-factura" }, h("thead", {}, h("tr", {}, h("th", {}, "Trabajo"), h("th", { class: "num" }, "Cantidad"), h("th", { class: "num" }, "Precio sin IVA"), h("th", { class: "num" }, "IVA"), h("th", { class: "num" }, "Importe"))), h("tbody", {}, f.lineas.map(fila))),
    h("dl", { class: "totales-factura" },
      t.descuento_cent ? [h("dt", {}, "Suma"), h("dd", {}, euros(s * t.suma_cent)), h("dt", {}, `Descuento del ${pctBp(d.descuento_bp)}`), h("dd", {}, euros(-s * t.descuento_cent))] : null,
      t.por_tipo.map((x) => [h("dt", {}, x.iva_bp ? `Base al ${pctBp(x.iva_bp)}` : "Exento de IVA"), h("dd", {}, euros(s * x.base_cent)), x.iva_bp ? [h("dt", {}, `IVA ${pctBp(x.iva_bp)}`), h("dd", {}, euros(s * x.cuota_cent))] : null]),
      h("dt", { class: "total" }, "Total"), h("dd", { class: "total" }, euros(f.total_cent)),
      d.retencion_bp ? [h("dt", {}, `Retención de IRPF (${pctBp(d.retencion_bp)})`), h("dd", {}, euros(-f.retencion_cent)), h("dt", {}, "A pagar"), h("dd", {}, euros(f.total_cent - f.retencion_cent))] : null),
    d.exencion ? h("p", { class: "nota-factura" }, `Exento de IVA: ${d.exencion}`) : null,
    h("p", { class: "nota-factura" }, f.demo),
    f.integro ? null : h("p", { class: "alerta" }, "⚠ Esta factura no coincide con lo que se guardó.")),
  f.aviso_plazo ? h("p", { class: "alerta suave no-imprimir" }, f.aviso_plazo) : null,
  h("div", { class: "acciones no-imprimir" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"),
    d.rectifica || f.rectificada_por ? null : h("button", { type: "button", class: "secundario", onclick: () => dialogoRectificarGestion(f) }, "Rectificar"),
    h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir"),
    h("button", { type: "button", onclick: intenta(() => descargaProtegida(`/api/facturas-gestion/${f.id}/pdf`, `factura-${f.codigo}.pdf`)) }, "Descargar PDF")));
}

function dialogoRectificarGestion(f) {
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, `Rectificar ${f.codigo}`),
    h("p", { class: "tenue" }, "Se hace otra factura con los mismos importes en negativo. El presupuesto queda libre para facturarlo otra vez. La primera se conserva."),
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
