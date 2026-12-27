// Concesionario (K1 a K5): stock, ficha del coche, mesa de compra, venta y lotes. Usa las ayudas de app.js (h, api,
// euros, fecha, abreDialogo…), que se carga antes. Los permisos los pone la API: aquí solo se deja de pintar lo que
// el comercial no recibe (compra, gastos y margen).
"use strict";

const TONO_COCHE = { en_camino: "gris", preparacion: "aviso", a_la_venta: "conf", reservado: "en", vendido: "ok", baja: "mal" };
function pastillaCoche(c) { return h("span", { class: `pastilla ${TONO_COCHE[c.estado]}` }, c.estado_texto); }
function kms(n) { return n === null || n === undefined ? "" : `${String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ".")} km`; }
function dato(titulo, contenido, clase) { return h("div", { class: clase || null }, h("dt", {}, titulo), h("dd", {}, contenido)); }
function textoAnio(a) {
  if (a.dias < 0) return `Hace ${plural(-a.dias, "día", "días")} que pasó el año (${fecha(a.limite)})`;
  return a.dias === 0 ? "El año se cumple hoy" : `${plural(a.dias, "día", "días")} para cumplir el año (${fecha(a.limite)})`;
}
function importe(form, nombre, que, obligatorio = true) {
  const t = valor(form, nombre);
  if (!t && !obligatorio) return null;
  const c = aCent(t);
  if (!Number.isFinite(c) || c < 0) throw new Error(`${que}: escribe un importe, por ejemplo 8.450,00.`);
  return c;
}
function campoImporte(nombre, texto, inicial, extra = {}) {
  return h("label", {}, texto, h("input", { name: nombre, inputmode: "decimal", autocomplete: "off", value: inicial === null || inicial === undefined ? "" : euros(inicial).replace(/\u00a0€/, ""), placeholder: "0,00", ...extra }));
}
function desplegable(nombre, texto, tabla, elegido, extra = {}) {
  return h("label", {}, texto, h("select", { name: nombre, ...extra }, extra.vacio ? h("option", { value: "" }, extra.vacio) : null,
    Object.entries(tabla).map(([k, t]) => h("option", { value: k, selected: k === elegido }, t))));
}
function campoDia(nombre, texto, inicial, op = {}) {
  return h("div", { class: "campo campo-dia" }, h("span", { class: "etiqueta-campo" }, texto), campoFecha(nombre, inicial, { etiqueta: texto, ...op }));
}
function botonesDialogo(texto) {
  return h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, texto));
}
// Ventana con un formulario: `enviar(form)` hace la llamada y, si va bien, se cierra y se repinta.
function ventana(titulo, sub, campos, boton, enviar) {
  const form = h("form", { class: "form-animal" }, h("div", { class: "cabecera-dialogo" }, h("div", {}, sub ? h("span", { class: "tenue pequeno" }, sub) : null, h("h2", {}, titulo))), campos, botonesDialogo(boton));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await enviar(form); }));
  abreDialogo(form);
  const primero = form.querySelector("input:not([type=hidden]), select, textarea");
  if (primero) primero.focus();
  return form;
}
function pideMotivo(titulo, texto, boton, hacer) {
  return ventana(titulo, null, [h("p", { class: "tenue" }, texto), h("label", {}, "Motivo", h("input", { name: "motivo", required: true, minlength: 5, maxlength: 300 }))], boton,
    async (form) => { await hacer(valor(form, "motivo")); cierraDialogo(); });
}

// ---------- la vista ----------
// Tocar «Coches» en la barra vuelve siempre a la lista; salir, también (el siguiente no hereda la ficha abierta).
for (const q of ['#pestanas button[data-vista="coches"]', "#salir"]) document.querySelector(q).addEventListener("click", () => { estado.cocheId = estado.loteId = null; }, true);

const SUB_COCHES = [["stock", "Stock", false], ["mesa", "Mesa de compra", true], ["ventas", "Ventas", true]];
const PINTA_COCHES = { stock: (barra) => pintaStock(barra), mesa: (barra) => pintaMesa(barra), ventas: (barra) => pintaVentasCoches(barra) };

async function pintaCoches() {
  if (estado.cocheId) return pintaFichaCoche(estado.cocheId);
  if (estado.loteId && esGestion()) return pintaLote(estado.loteId);
  const visibles = SUB_COCHES.filter(([, , soloGestion]) => !soloGestion || esGestion());
  if (!visibles.some(([k]) => k === estado.subCoches)) estado.subCoches = "stock";
  const barra = visibles.length > 1 ? h("div", { class: "pestanas", role: "tablist", "aria-label": "Coches" }, visibles.map(([k, t]) =>
    h("button", { type: "button", role: "tab", class: estado.subCoches === k ? "activa" : "", "aria-selected": String(estado.subCoches === k), onclick: intenta(async () => { estado.subCoches = k; await pintaCoches(); }) }, t))) : null;
  return PINTA_COCHES[estado.subCoches](barra);
}
function abreCoche(id) { estado.loteId = null; estado.cocheId = id; muestra("coches"); window.scrollTo(0, 0); }

async function pintaStock(barra) {
  const f = estado.filtroCoches || (estado.filtroCoches = { filtro: "stock", q: "" });
  const pide = () => api("GET", `/api/coches?filtro=${encodeURIComponent(f.filtro)}&q=${encodeURIComponent(f.q)}`);
  let r = await pide();
  const cuerpo = h("div", {}), kpis = h("div", {});
  const filtros = [["stock", "En stock"], ...Object.entries(r.estados), ["todos", "Todos"]];
  const chips = h("div", { class: "chips", role: "group", "aria-label": "Filtrar por estado" }, filtros.map(([k, t]) =>
    h("button", { type: "button", class: `chip${f.filtro === k ? " activa" : ""}`, "aria-pressed": String(f.filtro === k), onclick: intenta(async () => { f.filtro = k; await pintaCoches(); }) }, t)));
  let espera = null;
  const buscador = h("input", { type: "search", value: f.q, placeholder: "Matrícula, bastidor, marca o modelo", "aria-label": "Buscar coches",
    oninput: (ev) => { clearTimeout(espera); espera = setTimeout(intenta(async () => { f.q = ev.target.value; r = await pide(); dibuja(); }), 250); } });
  const dibuja = () => {
    const s = r.resumen;
    kpis.replaceChildren(...(s && f.filtro === "stock" && s.coches ? [h("div", { class: "kpis" },
      h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Coches en stock"), h("strong", {}, String(s.coches)), h("span", { class: "detalle" }, `${s.dias_medios} días de media`)),
      h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Dinero metido"), h("strong", {}, euros(s.coste_cent)), h("span", { class: "detalle" }, "Compra y gastos, sin el IVA que se deduce")),
      h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Dejarían al precio de hoy"), h("strong", {}, euros(s.margen_cent)), h("span", { class: "detalle" }, s.sin_precio ? `Sin contar ${plural(s.sin_precio, "coche sin precio", "coches sin precio")}` : "Quitados IVA, compra y gastos")),
      h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Parados"), h("strong", {}, String(s.parados)), h("span", { class: "detalle" }, "Más de 90 días en casa")))] : []));
    if (!r.coches.length) {
      cuerpo.replaceChildren(h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, f.q || f.filtro !== "stock" ? "Ningún coche con ese filtro" : "Todavía no hay coches"),
        h("span", {}, esGestion() ? "Da de alta el primero con su factura o contrato de compra delante." : "Cuando administración dé de alta un coche, sale aquí."),
        esGestion() ? h("button", { type: "button", onclick: () => dialogoCoche(r) }, "Nuevo coche") : null));
      return;
    }
    const g = esGestion();
    cuerpo.replaceChildren(h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-coches" },
      h("thead", {}, h("tr", {}, h("th", {}, "Coche"), h("th", {}, "Estado"), h("th", { class: "num" }, "Días"), h("th", { class: "num" }, "Precio"), g ? h("th", { class: "num" }, "Coste") : null, g ? h("th", { class: "num" }, "Deja") : null, h("th", {}, "Avisos"))),
      h("tbody", {}, r.coches.map((c) => h("tr", { tabindex: 0, onclick: () => abreCoche(c.id), onkeydown: (ev) => { if (ev.key === "Enter" && ev.target === ev.currentTarget) abreCoche(c.id); } },
        h("td", {}, h("strong", {}, `${c.marca} ${c.modelo}`), h("span", { class: "tenue pequeno bloque" }, [c.matricula || c.bastidor, c.matriculado ? c.matriculado.slice(0, 4) : null, kms(c.km), c.combustible_texto].filter(Boolean).join(" · "))),
        h("td", {}, pastillaCoche(c)),
        h("td", { class: "num" }, c.dias_en_stock === null ? "" : String(c.dias_en_stock)),
        h("td", { class: "num importe" }, c.precio_cent === null ? h("span", { class: "tenue" }, "Sin precio") : euros(c.precio_cent)),
        g ? h("td", { class: "num" }, euros(c.coste_cent)) : null,
        g ? h("td", { class: "num" }, c.resultado ? h("span", { class: c.resultado.margen_neto_cent < 0 ? "error" : null }, euros(c.resultado.margen_neto_cent)) : "") : null,
        h("td", {}, avisosCoche(c)))))))));
  };
  dibuja();
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Coches"), h("p", { class: "tenue" }, esGestion() ? "Lo que hay en casa, lo que costó y lo que deja al precio de hoy." : "Los coches de la casa y su precio.")),
    esGestion() ? h("button", { type: "button", onclick: () => dialogoCoche(r) }, "Nuevo coche") : null),
  barra, kpis, h("div", { class: "filtros-obras" }, chips, buscador), cuerpo);
}
function avisosCoche(c) {
  if (["vendido", "baja"].includes(c.estado)) return null;
  const faltan = c.papeles.faltan;
  return h("span", { class: "avisos-coche" },
    c.anio && c.anio.estado !== "bien" ? h("span", { class: `pastilla ${c.anio.estado === "pasado" ? "mal" : "aviso"}`, title: textoAnio(c.anio) }, c.anio.estado === "pasado" ? "Pasó el año" : `Año: ${plural(c.anio.dias, "día", "días")}`) : null,
    c.parado ? h("span", { class: "pastilla aviso" }, "Parado") : null,
    faltan.length ? h("span", { class: "pastilla gris", title: `Falta: ${faltan.join(", ")}` }, `${plural(faltan.length, "papel", "papeles")} por traer`) : null);
}

// ---------- alta y cambios ----------
function tablasCoches() { return api("GET", "/api/coches/tablas"); }
function camposCoche(t, c) {
  const hayMas = ["version", "combustible", "cambio", "color", "matriculado"].some((k) => c[k]);
  return [
    h("div", { class: "fila" },
      h("label", {}, "Matrícula", h("input", { name: "matricula", maxlength: 15, value: c.matricula || "", autocomplete: "off" })),
      h("label", {}, "Bastidor", h("input", { name: "bastidor", maxlength: 25, value: c.bastidor || "", autocomplete: "off" }))),
    h("div", { class: "fila" },
      h("label", {}, "Marca", h("input", { name: "marca", required: true, maxlength: 40, value: c.marca || "" })),
      h("label", {}, "Modelo", h("input", { name: "modelo", required: true, maxlength: 60, value: c.modelo || "" })),
      h("label", {}, "Kilómetros", h("input", { name: "km", inputmode: "numeric", value: c.km === null || c.km === undefined ? "" : String(c.km) }))),
    h("details", { class: "mas-datos", open: hayMas }, h("summary", {}, "Versión, motor, color y matriculación"),
      h("div", { class: "fila" },
        h("label", {}, "Versión", h("input", { name: "version", maxlength: 60, value: c.version || "" })),
        h("label", {}, "Color", h("input", { name: "color", maxlength: 40, value: c.color || "" }))),
      h("div", { class: "fila" },
        desplegable("combustible", "Combustible", t.combustibles, c.combustible, { vacio: "Sin decir" }),
        desplegable("cambio", "Cambio", t.cambios, c.cambio, { vacio: "Sin decir" })),
      campoDia("matriculado", "Primera matriculación", c.matriculado || "", { vacia: true, desde: "1980", hasta: hoyISO() })),
  ];
}
function leeCoche(form) {
  const d = {};
  for (const k of ["matricula", "bastidor", "marca", "modelo", "version", "combustible", "cambio", "color", "matriculado"]) d[k] = valor(form, k) || null;
  const km = valor(form, "km").replace(/[.\s]/g, "");
  if (km && !/^\d+$/.test(km)) throw new Error("Kilómetros: escribe un número entero (por ejemplo, 125.400).");
  d.km = km ? Number(km) : null;
  return d;
}
function camposCompra(t, x) {
  const aviso = h("p", { class: "tenue pequeno" });
  const iva = campoImporte("iva", "IVA que lleva dentro", x.iva_cent || null);
  const trib = desplegable("tributacion", "Cómo tributó la compra", t.tributaciones, x.tributacion || "rebu", {});
  const cambia = () => {
    const v = trib.querySelector("select").value;
    iva.hidden = v !== "iva";
    aviso.textContent = v === "iva" ? "La venta irá en régimen general, y el IVA de esta factura se deduce." : v === "fuera" ? "El programa no puede facturar este coche: sus reglas de IVA no están hechas. Sí lleva su stock y sus gastos." : "La venta podrá ir en REBU: el IVA se paga solo por el margen (Ley 37/1992, arts. 135 y 137).";
  };
  trib.querySelector("select").addEventListener("change", cambia);
  cambia();
  return [
    h("div", { class: "fila" }, desplegable("canal", "Dónde se compró", t.canales, x.canal || "subasta"), campoDia("fecha", "Fecha de compra", x.fecha || hoyISO(), { hasta: hoyISO(), desde: "2015" })),
    trib, aviso,
    h("div", { class: "fila" }, campoImporte("precio_compra", "Precio pagado, con todo dentro", x.precio_cent, { required: true }), iva),
    h("div", { class: "fila" }, h("label", {}, "Quién lo vendió", h("input", { name: "vendedor_nombre", required: true, maxlength: 120, value: x.vendedor_nombre || "" })),
      h("label", {}, "NIF", h("input", { name: "vendedor_nif", maxlength: 20, value: x.vendedor_nif || "" })),
      h("label", {}, "N.º de factura o contrato", h("input", { name: "documento_numero", required: true, maxlength: 60, value: x.documento_numero || "" }))),
  ];
}
function leeCompra(form) {
  const d = { precio_cent: importe(form, "precio_compra", "Precio de compra") };
  for (const k of ["fecha", "canal", "tributacion", "vendedor_nombre", "documento_numero"]) d[k] = valor(form, k);
  d.vendedor_nif = valor(form, "vendedor_nif") || null;
  if (d.tributacion === "iva") d.iva_cent = importe(form, "iva", "IVA de la compra");
  return d;
}
function dialogoCoche(t, previo = {}, alGuardar = null) {
  ventana("Nuevo coche", "Con la factura o el contrato de compra delante", [
    h("h3", {}, "El coche"), camposCoche(t, previo),
    h("h3", {}, "La compra"), camposCompra(t, previo.compra || {}),
    h("h3", {}, "La venta"),
    h("div", { class: "fila" }, desplegable("estado", "Dónde está", Object.fromEntries(Object.entries(t.estados).slice(0, 3)), "en_camino"), campoImporte("precio", "Precio de venta (si ya se sabe)", previo.precio_cent)),
  ], "Dar de alta", async (form) => {
    const d = { ...leeCoche(form), estado: valor(form, "estado"), precio_cent: importe(form, "precio", "Precio de venta", false) || null, compra: leeCompra(form) };
    const r = alGuardar ? await alGuardar(d) : await api("POST", "/api/coches", d);
    cierraDialogo(); avisa(`${r.referencia} dado de alta.`); abreCoche(r.id);
  });
}

// ---------- la ficha ----------
const EXTRA_FICHA_COCHE = [];  // K3 añade aquí la venta
async function pintaFichaCoche(id) {
  const va = pantalla.va;
  const c = await api("GET", `/api/coches/${id}`);
  const g = esGestion();
  const recarga = async () => { if (estado.vista === "coches" && estado.cocheId === id) await pintaFichaCoche(id); };
  const vivo = !["vendido", "baja"].includes(c.estado);
  const cabecera = h("div", { class: "cabecera-vista" }, h("div", {},
    h("button", { type: "button", class: "enlace", onclick: () => { estado.cocheId = null; muestra("coches"); } }, "← Coches"),
    h("h1", {}, `${c.marca} ${c.modelo} `, pastillaCoche(c)),
    h("p", { class: "tenue" }, [c.referencia, c.matricula, c.version, c.matriculado ? `del ${c.matriculado.slice(0, 4)}` : null, kms(c.km), c.combustible_texto, c.cambio_texto, c.color].filter(Boolean).join(" · ")),
    c.otras_veces.length ? h("p", { class: "tenue" }, "El mismo coche, otra vez: ", c.otras_veces.map((x, i) => [i ? ", " : null, h("button", { type: "button", class: "enlace", onclick: () => abreCoche(x.id) }, `${x.referencia} (${x.estado_texto.toLowerCase()})`)])) : null),
  h("div", { class: "acciones-cabecera", id: "acciones-coche" }, g && vivo ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => dialogoCambiarCoche(await tablasCoches(), c, recarga)) }, "Cambiar datos") : null));
  const bloques = [c.estado === "vendido" ? null : bloquePrecio(c, g, vivo, recarga), g ? bloqueResultado(c) : null, bloquePapeles(c, g, vivo, recarga), g ? bloqueCompra(c, vivo, recarga) : null, g ? bloqueGastos(c, recarga) : null, bloqueNotasCoche(c)];
  for (const f of EXTRA_FICHA_COCHE) await f(c, { g, vivo, recarga, cabecera, bloques });
  if (va !== pantalla.va) return;
  pinta(cabecera, c.anio && c.anio.estado !== "bien" ? h("div", { class: "alerta" }, h("strong", {}, textoAnio(c.anio) + ". "), (c.anio.motivos || []).join(" ")) : null,
    c.baja_motivo ? h("div", { class: "alerta" }, `De baja: ${c.baja_motivo}`) : null, h("div", { class: "ficha-coche" }, limpia(bloques)));
}
function bloqueNotasCoche(c) {
  return c.defectos || c.notas ? h("section", { class: "tarjeta" }, h("h2", {}, "Lo que hay que saber"), c.defectos ? h("p", {}, h("strong", {}, "Defectos: "), c.defectos) : null, c.notas ? h("p", { class: "tenue" }, c.notas) : null) : null;
}
function bloquePrecio(c, g, vivo, recarga) {
  const mover = (e, t) => h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => { await api("POST", `/api/coches/${c.id}/estado`, { estado: e }); avisa(t); await recarga(); }) }, t);
  return h("section", { class: "tarjeta" }, h("h2", {}, "Precio de venta"),
    h("p", { class: "precio-coche" }, h("strong", {}, c.precio_cent === null ? "Sin precio" : euros(c.precio_cent)), c.dias_en_stock !== null ? h("span", { class: "tenue" }, `${plural(c.dias_en_stock, "día", "días")} en casa`) : null),
    c.precios.length > 1 ? h("p", { class: "tenue pequeno" }, `Antes: ${c.precios.slice(1, 4).map((p) => `${euros(p.precio_cent)} (hasta el ${fecha(c.precios[c.precios.indexOf(p) - 1].momento.slice(0, 10))})`).join(", ")}`) : null,
    g && vivo ? h("div", { class: "acciones acciones-cita" },
      h("button", { type: "button", class: "secundario pequeno", onclick: () => ventana("Precio de venta", c.descripcion, [campoImporte("precio", "Precio, con todo dentro", c.precio_cent, { required: true })], "Guardar", async (f) => { await api("POST", `/api/coches/${c.id}/precio`, { precio_cent: importe(f, "precio", "Precio de venta") }); cierraDialogo(); await recarga(); }) }, "Cambiar precio"),
      c.estado === "en_camino" ? mover("preparacion", "Ya ha llegado") : null,
      ["en_camino", "preparacion"].includes(c.estado) ? mover("a_la_venta", "Poner a la venta") : null,
      c.estado === "a_la_venta" ? mover("preparacion", "Volver a preparación") : null,
      c.estado !== "reservado" ? h("button", { type: "button", class: "peligro pequeno", onclick: () => pideMotivo("Dar de baja el coche", "Sale del stock sin venderse (devuelto, siniestro, desguace). No se borra.", "Dar de baja", async (motivo) => { await api("POST", `/api/coches/${c.id}/estado`, { estado: "baja", motivo }); await recarga(); }) }, "Dar de baja") : null) : null,
    g && c.estado === "baja" ? h("div", { class: "acciones acciones-cita" }, mover("preparacion", "Volver al stock")) : null);
}
// La cuenta entera, línea a línea. La usan la ficha, la mesa de compra y la venta.
function cuentaCoche(r, titulos = {}) {
  const l = (t, c, clase) => h("div", { class: clase || null }, h("dt", {}, t), h("dd", {}, euros(c)));
  return h("dl", { class: "cuenta-efectivo cuenta-coche" },
    l(titulos.venta || "Precio de venta", r.venta_cent),
    l(r.regimen === "rebu" ? `IVA del margen (${euros(Math.max(r.margen_rebu_cent, 0))} con el 21 % dentro)` : "IVA de la venta (21 % de todo el precio)", -r.iva_venta_cent),
    l(r.iva_compra_deducible_cent ? "Compra, sin el IVA que se deduce" : "Compra", -r.coste_compra_cent),
    l("Gastos, sin IVA", -r.gastos_cent),
    l(titulos.final || "Deja", r.margen_neto_cent, `subtotal${r.margen_neto_cent < 0 ? " error" : ""}`));
}
function bloqueResultado(c) {
  return h("section", { class: "tarjeta" }, h("h2", {}, c.estado === "vendido" ? "Lo que ha dejado" : "Lo que dejaría hoy"),
    c.resultado ? cuentaCoche(c.resultado) : h("p", { class: "tenue" }, c.regimen.regimen ? "Pon el precio de venta para ver la cuenta." : c.regimen.motivo),
    c.resultado ? h("p", { class: "tenue pequeno" }, `${c.regimen.motivo} ${c.regimen.norma}.`) : null,
    c.regimen.avisos.map((a) => h("p", { class: "alerta" }, a)),
    c.previsto && c.resultado ? h("p", { class: c.estado !== "vendido" && c.resultado.gastos_cent < c.previsto.gastos_cent ? "alerta suave" : "tenue" },
      `En la mesa de compra calculaste que dejaría ${euros(c.previsto.margen_cent)}, con ${euros(c.previsto.gastos_cent)} de gastos y vendiéndolo a ${euros(c.previsto.venta_cent)}. ${c.estado === "vendido" ? "" : `De momento hay apuntados ${euros(c.resultado.gastos_cent)}.`}`) : null,
    c.resultado ? h("p", { class: "tenue pequeno" }, "Antes de impuestos sobre beneficios y de los gastos generales de la casa. Lo confirma tu asesor fiscal.") : null);
}
function bloqueCompra(c, vivo, recarga) {
  const x = c.compra;
  return h("section", { class: "tarjeta" }, h("h2", {}, "La compra"), h("dl", { class: "datos-cita" },
    dato("Fecha", fecha(x.fecha)), dato("Dónde", x.canal_texto), dato("A quién", `${x.vendedor_nombre}${x.vendedor_nif ? ` · ${x.vendedor_nif}` : ""}`), dato("Papel", x.documento_numero),
    dato("Pagado", `${euros(x.precio_cent)}${x.iva_cent ? ` (${euros(x.iva_cent)} de IVA)` : ""}`), dato("IVA", x.tributacion_texto)),
  c.compras.length > 1 ? h("details", {}, h("summary", {}, `${plural(c.compras.length - 1, "corrección", "correcciones")}`), h("ul", { class: "efectos" }, c.compras.slice(0, -1).map((y, i) => h("li", {}, `${fecha(y.momento.slice(0, 16))} · ${y.persona}: ${y.motivo} (antes, ${euros(c.compras[i + 1].precio_cent)})`)))) : null,
  vivo ? h("div", { class: "acciones acciones-cita" }, h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => {
    const t = await tablasCoches();
    ventana("Corregir la compra", c.descripcion, [camposCompra(t, x), h("label", {}, "Por qué se corrige", h("input", { name: "motivo", required: true, minlength: 5, maxlength: 300 }))], "Corregir", async (f) => { await api("POST", `/api/coches/${c.id}/compra`, { ...leeCompra(f), motivo: valor(f, "motivo") }); cierraDialogo(); await recarga(); });
  }) }, "Corregir")) : null);
}
function bloqueGastos(c, recarga) {
  const vivos = c.gastos.filter((x) => !x.anulado_por);
  return h("section", { class: "tarjeta" }, h("h2", {}, "Gastos"),
    c.gastos.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "Gasto"), h("th", { class: "num" }, "Sin IVA"), h("th", { class: "num" }, "IVA"), h("th", {}, ""))),
      h("tbody", {}, c.gastos.map((x) => h("tr", { class: x.anulado_por ? "anulado" : null },
        h("td", {}, h("strong", {}, x.concepto), h("span", { class: "tenue pequeno bloque" }, [x.tipo_texto, x.proveedor, fecha(x.fecha), x.nota_anulacion ? `Anulado: ${x.nota_anulacion}` : null].filter(Boolean).join(" · "))),
        h("td", { class: "num importe" }, euros(x.base_cent)), h("td", { class: "num" }, euros(x.iva_cent)),
        h("td", {}, x.anulado_por ? null : h("button", { type: "button", class: "enlace", onclick: () => pideMotivo("Anular el gasto", `${x.concepto}, ${euros(x.base_cent)} sin IVA. Se queda apuntado como anulado.`, "Anular", async (motivo) => { await api("POST", `/api/coches/gastos/${x.id}/anular`, { motivo }); await recarga(); }) }, "Anular"))))),
      h("tfoot", {}, h("tr", {}, h("th", {}, "Total"), h("th", { class: "num" }, euros(vivos.reduce((s, x) => s + x.base_cent, 0))), h("th", { class: "num" }, euros(vivos.reduce((s, x) => s + x.iva_cent, 0))), h("th", {}))))) : h("p", { class: "tenue" }, "Sin gastos todavía: transporte, taller, gestoría…"),
    c.estado !== "baja" ? h("div", { class: "acciones acciones-cita" }, h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => dialogoGastoCoche(await tablasCoches(), c, recarga)) }, "Apuntar un gasto")) : null);
}
function dialogoGastoCoche(t, c, recarga) {
  const f = ventana("Apuntar un gasto", c.descripcion, [
    h("div", { class: "fila" }, desplegable("tipo", "Qué es", t.tipos_gasto, "taller"), campoDia("fecha", "Fecha", hoyISO(), { hasta: hoyISO() })),
    h("label", {}, "Concepto", h("input", { name: "concepto", required: true, minlength: 2, maxlength: 200, placeholder: "Por ejemplo: cuatro neumáticos" })),
    h("div", { class: "fila" }, campoImporte("base", "Importe sin IVA", null, { required: true }), campoImporte("iva", "IVA", null)),
    h("div", { class: "fila" }, h("label", {}, "Proveedor", h("input", { name: "proveedor", maxlength: 120 })), h("label", {}, "N.º de factura", h("input", { name: "factura_numero", maxlength: 60 }))),
    h("p", { class: "tenue pequeno" }, "El IVA se propone al 21 %: cámbialo si la factura dice otra cosa, o pon 0 si no lleva (tasas de Tráfico)."),
  ], "Apuntar", async (form) => {
    await api("POST", `/api/coches/${c.id}/gastos`, { tipo: valor(form, "tipo"), concepto: valor(form, "concepto"), fecha: valor(form, "fecha"), base_cent: importe(form, "base", "Importe sin IVA"), iva_cent: importe(form, "iva", "IVA", false) || 0, proveedor: valor(form, "proveedor") || null, factura_numero: valor(form, "factura_numero") || null });
    cierraDialogo(); await recarga();
  });
  let tocado = false;
  f.elements.iva.addEventListener("input", () => { tocado = true; });
  f.elements.base.addEventListener("input", () => { const b = aCent(f.elements.base.value); if (!tocado) f.elements.iva.value = Number.isFinite(b) ? euros(Math.round(b * 0.21)).replace(/\u00a0€/, "") : ""; });
}
function bloquePapeles(c, g, vivo, recarga) {
  const tono = { bien: "ok", pronto: "aviso", falta: "gris", caducado: "mal" }, nombre = { bien: "Está", pronto: "Caduca pronto", falta: "Falta", caducado: "Caducado" };
  return h("section", { class: "tarjeta" }, h("h2", {}, "Papeles"),
    h("ul", { class: "lista-papeles" }, c.papeles.lista.map((p) => h("li", {}, h("span", {}, p.texto, p.caduca ? h("span", { class: "tenue pequeno" }, ` hasta el ${fecha(p.caduca)}`) : null), h("span", { class: `pastilla ${tono[p.estado]}` }, nombre[p.estado])))),
    g && c.documentos_detalle.length ? h("details", {}, h("summary", {}, `Ver ${plural(c.documentos_detalle.length, "papel apuntado", "papeles apuntados")}`), h("ul", { class: "lista-papeles" }, c.documentos_detalle.map((d) => h("li", {},
      h("span", {}, d.tipo_texto, h("span", { class: "tenue pequeno bloque" }, [fecha(d.fecha), d.nota, d.persona, d.retirado_motivo ? `Retirado: ${d.retirado_motivo}` : null].filter(Boolean).join(" · "))),
      h("span", {}, d.sha256 ? h("button", { type: "button", class: "enlace", onclick: intenta(() => descargaApi(`/api/coches/papeles/${d.id}/archivo`, `${c.referencia}-${d.tipo}.${d.mime === "application/pdf" ? "pdf" : d.mime.split("/")[1]}`)) }, "Descargar") : null,
        d.retirado_por ? null : h("button", { type: "button", class: "enlace", onclick: () => pideMotivo("Retirar el papel", "Deja de contar; se queda en la historia.", "Retirar", async (motivo) => { await api("POST", `/api/coches/papeles/${d.id}/retirar`, { motivo }); await recarga(); }) }, "Retirar")))))) : null,
    g && c.estado !== "baja" ? h("div", { class: "acciones acciones-cita" }, h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => dialogoPapel(await tablasCoches(), c, recarga)) }, "Apuntar un papel")) : null);
}
function dialogoPapel(t, c, recarga) {
  const falta = c.papeles.lista.find((p) => ["falta", "caducado"].includes(p.estado));
  ventana("Apuntar un papel", c.descripcion, [
    desplegable("tipo", "Qué papel es", t.tipos_documento, falta ? falta.tipo : "otro"),
    h("div", { class: "fila" }, campoDia("fecha", "Fecha del papel", hoyISO(), { hasta: hoyISO(), desde: "2010" }), campoDia("caduca", "Vale hasta (la ITV)", "", { vacia: true, hasta: String(Number(hoyISO().slice(0, 4)) + 5) })),
    h("label", {}, "Foto o PDF (si lo tienes)", h("input", { type: "file", name: "archivo", accept: "image/jpeg,image/png,image/webp,application/pdf" })),
    h("label", {}, "Nota", h("input", { name: "nota", maxlength: 300 })),
  ], "Apuntar", async (f) => {
    const archivo = f.elements.archivo.files[0];
    await api("POST", `/api/coches/${c.id}/papeles`, { tipo: valor(f, "tipo"), fecha: valor(f, "fecha"), caduca: valor(f, "caduca") || null, nota: valor(f, "nota") || null, contenido_base64: archivo ? await leeArchivo(archivo) : null });
    cierraDialogo(); await recarga();
  });
}
function dialogoCambiarCoche(t, c, recarga) {
  ventana("Datos del coche", c.referencia, [camposCoche(t, c),
    h("label", {}, "Defectos conocidos", h("textarea", { name: "defectos", rows: 3, maxlength: 2000 }, c.defectos || ""), h("span", { class: "tenue pequeno" }, "Se enseñan al comprador y los acepta aparte antes de firmar (RDLeg 1/2007, art. 115 ter.5).")),
    h("label", {}, "Notas de la casa", h("textarea", { name: "notas", rows: 2, maxlength: 1000 }, c.notas || "")),
    h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "uso_propio", checked: !!c.uso_propio }), "Lo ha usado la casa (cortesía o empresa): deja de caber el REBU"),
  ], "Guardar", async (f) => {
    await api("PATCH", `/api/coches/${c.id}`, { ...leeCoche(f), defectos: valor(f, "defectos") || null, notas: valor(f, "notas") || null, uso_propio: f.elements.uso_propio.checked, huella_vista: c.huella });
    cierraDialogo(); await recarga();
  });
}

// ---------- mesa de compra (K2) ----------
function abreLote(id) { estado.cocheId = null; estado.loteId = id; muestra("coches"); window.scrollTo(0, 0); }
const TONO_LOTE = { estudio: "gris", pujado: "conf", ganado: "ok", perdido: "mal", descartado: "gris" };
function cierraLote(l) {
  if (!l.cierra) return h("span", { class: "tenue" }, "Sin hora");
  return h("span", {}, fecha(l.cierra), l.cerrado && ["estudio", "pujado"].includes(l.estado) ? h("span", { class: "pastilla aviso" }, "Ya ha cerrado") : null);
}
async function pintaMesa(barra) {
  const va = pantalla.va;
  const f = estado.filtroLotes || (estado.filtroLotes = "abiertos");
  const r = await api("GET", `/api/lotes?filtro=${encodeURIComponent(f)}`);
  const dueno = esDireccion();
  const cabecera = h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Mesa de compra"), h("p", { class: "tenue" }, "Hasta cuánto puedes pujar por cada coche sin perder tu margen.")),
    h("div", { class: "acciones-cabecera" }, dueno ? h("button", { type: "button", class: "secundario", onclick: () => dialogoReglas(r.reglas) }, "Mis reglas") : null,
      r.reglas ? h("button", { type: "button", class: "secundario", onclick: () => dialogoArchivoLotes(r) }, "Subir un archivo de lotes") : null,
      r.reglas ? h("button", { type: "button", onclick: () => dialogoLote(r, null, { origen: r.ultimo_origen || "" }) }, "Nuevo lote") : null));
  if (!r.reglas) {
    pinta(cabecera, barra, h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Primero, tus reglas"),
      h("span", {}, dueno ? "Cuánto te cuesta traer y preparar un coche y qué margen quieres como mínimo. El programa no trae números: son los tuyos." : "El dueño tiene que poner lo que cuesta traer y preparar un coche y el margen mínimo."),
      dueno ? h("button", { type: "button", onclick: () => dialogoReglas(null) }, "Poner mis reglas") : null));
    return;
  }
  const chips = h("div", { class: "chips", role: "group", "aria-label": "Filtrar lotes" }, [["abiertos", "Abiertos"], ...Object.entries(r.estados_lote), ["todos", "Todos"]].map(([k, t]) =>
    h("button", { type: "button", class: `chip${f === k ? " activa" : ""}`, "aria-pressed": String(f === k), onclick: intenta(async () => { estado.filtroLotes = k; await pintaCoches(); }) }, t)));
  const [encajan, aprendido] = await Promise.all([api("GET", "/api/lotes/encajan"), api("GET", "/api/lotes/aprendido")]);
  if (va !== pantalla.va) return;
  pinta(cabecera, barra, calculadora(r), bloqueEncajan(encajan, r), h("div", { class: "filtros-obras" }, chips),
    r.lotes.length ? h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-coches" },
      h("thead", {}, h("tr", {}, h("th", {}, "Lote"), h("th", {}, "Cierra"), h("th", { class: "num" }, "Salida"), h("th", { class: "num" }, "Lo venderías a"), h("th", { class: "num" }, "Puja máxima"), h("th", {}, "Estado"))),
      h("tbody", {}, r.lotes.map((l) => h("tr", { tabindex: 0, onclick: () => abreLote(l.id), onkeydown: (ev) => { if (ev.key === "Enter" && ev.target === ev.currentTarget) abreLote(l.id); } },
        h("td", {}, h("strong", {}, `${l.marca} ${l.modelo}`), h("span", { class: "tenue pequeno bloque" }, [l.origen, l.numero ? `lote ${l.numero}` : null, l.matriculado ? l.matriculado.slice(0, 4) : null, kms(l.km)].filter(Boolean).join(" · "))),
        h("td", { class: "pequeno" }, cierraLote(l)),
        h("td", { class: "num" }, l.salida_cent ? euros(l.salida_cent) : ""),
        h("td", { class: "num" }, l.venta_prevista_cent ? euros(l.venta_prevista_cent) : h("span", { class: "tenue" }, "Por poner")),
        h("td", { class: "num importe" }, l.puja_maxima_cent ? euros(l.puja_maxima_cent) : ["estudio", "pujado"].includes(l.estado) && l.venta_prevista_cent ? h("span", { class: "tenue" }, "Ninguna") : l.ultimo_calculo && l.ultimo_calculo.puja_maxima_cent ? euros(l.ultimo_calculo.puja_maxima_cent) : ""),
        h("td", {}, h("span", { class: `pastilla ${TONO_LOTE[l.estado]}` }, l.estado_texto), l.fuera_de_precio ? h("span", { class: "pastilla mal", title: "El precio de salida ya pasa de tu puja máxima" }, "Fuera de precio") : null, l.remate_cent ? h("span", { class: "tenue pequeno bloque" }, `Remate: ${euros(l.remate_cent)}`) : null)))))))
      : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, f === "abiertos" ? "Ningún lote abierto" : "Ningún lote con ese filtro"), h("span", {}, "Haz la cuenta arriba y guarda los que te interesen, o da de alta un lote."), h("button", { type: "button", class: "secundario", onclick: () => dialogoLote(r, null) }, "Nuevo lote")),
    bloqueAprendido(aprendido));
}
const TRIBUTA_CORTO = { rebu: "REBU (sin IVA desglosado)", iva: "Con IVA desglosado", particular: "De un particular" };
// La cuenta en directo: tres datos y la puja máxima. No guarda nada hasta «Guardar como lote».
function calculadora(r) {
  const salida = h("div", { class: "resultado-mesa", "aria-live": "polite" }, h("p", { class: "tenue" }, "Escribe a cuánto lo venderías y sale tu puja máxima."));
  const form = h("form", { class: "calculadora" },
    h("div", { class: "fila" }, campoImporte("venta", "Lo venderías a", null, { required: true }), desplegable("tributacion", "El lote va", TRIBUTA_CORTO, "rebu"),
      campoImporte("puesta", "Puesta a punto", null, { placeholder: euros(r.reglas.puesta_a_punto_cent).replace(/\u00a0€/, "") }), campoImporte("puja", "Si pujas (opcional)", null)));
  let turno = 0, espera = null;
  const lee = () => ({ tributacion: valor(form, "tributacion"), venta_prevista_cent: importe(form, "venta", "Precio de venta", false), puesta_a_punto_cent: importe(form, "puesta", "Puesta a punto", false), puja_cent: importe(form, "puja", "Puja", false) || null });
  const calcula = async () => {
    const mio = ++turno;
    try {
      const d = lee();
      if (!d.venta_prevista_cent) return;
      const c = await api("POST", "/api/mesa/cuenta", d);
      if (mio !== turno) return;
      salida.replaceChildren(...limpia([resumenMesa(c), h("div", { class: "acciones acciones-cita" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoLote(r, null, d) }, "Guardar como lote"))]));
    } catch (e) { if (mio === turno) salida.replaceChildren(h("p", { class: "alerta" }, e.message)); }
  };
  form.addEventListener("input", () => { clearTimeout(espera); espera = setTimeout(calcula, 250); });
  form.addEventListener("submit", (ev) => { ev.preventDefault(); clearTimeout(espera); calcula(); });
  return h("section", { class: "tarjeta" }, h("h2", {}, "La cuenta rápida"), form, salida);
}
function cuentaMesa(c, final) {
  const l = (t, x, clase) => h("div", { class: clase || null }, h("dt", {}, t), h("dd", {}, euros(x)));
  return h("dl", { class: "cuenta-efectivo cuenta-coche" },
    l("Lo vendes a", c.venta_cent),
    l(c.regimen === "rebu" ? `IVA del margen (${euros(Math.max(c.margen_rebu_cent, 0))} con el 21 % dentro)` : "IVA de la venta (21 % de todo el precio)", -c.iva_venta_cent),
    l(c.iva_compra_deducible_cent ? "Compra, sin el IVA que se deduce" : c.comision_en_precio && c.comision_cent ? "Compra, con la comisión" : "Compra", -c.coste_compra_cent),
    c.gastos_detalle.map((g) => l(g.texto, -g.cent)),
    l(final || "Te deja", c.margen_neto_cent, `subtotal${c.cumple ? "" : " error"}`),
    h("div", {}, h("dt", {}, "Tu margen mínimo"), h("dd", {}, euros(c.margen_minimo_cent))));
}
function resumenMesa(c) {
  const m = c.cuenta_maxima;
  return h("div", { class: "columnas" },
    h("div", {}, h("span", { class: "tenue" }, "Puja máxima"),
      h("p", { class: "precio-coche" }, h("strong", { id: "puja-maxima" }, m ? euros(c.puja_maxima_cent) : "Ninguna"), m && m.iva_compra_deducible_cent && m.compra_cent > m.puja_cent ? h("span", { class: "tenue" }, "sin IVA") : null),
      m ? null : h("p", { class: "alerta" }, c.por_que_no),
      h("p", { class: "tenue pequeno" }, c.mas_barato.puja_maxima_cent ? `Si al final lo vendes un 5 % más barato (${euros(c.mas_barato.venta_cent)}), tu máxima era ${euros(c.mas_barato.puja_maxima_cent)}.` : `Si al final lo vendes un 5 % más barato (${euros(c.mas_barato.venta_cent)}), ninguna puja dejaba tu margen.`),
      m ? h("p", { class: "tenue pequeno" }, `${m.motivo_regimen} ${m.norma_regimen}.`) : null,
      m ? m.avisos_regimen.map((a) => h("p", { class: "alerta" }, a)) : null,
      c.otro_regimen ? h("p", { class: "tenue pequeno" }, `En régimen general, con esa misma puja, te dejaría ${euros(c.otro_regimen.cuenta.margen_neto_cent)}${c.otro_regimen.puja_maxima_cent ? ` y la máxima sería ${euros(c.otro_regimen.puja_maxima_cent)}` : ""}.`) : null,
      h("p", { class: "tenue pequeno" }, "El precio de venta lo pones tú: el programa no conoce el mercado. Antes de impuestos sobre beneficios y gastos generales.")),
    h("div", {}, c.cuenta_puja ? [h("h3", {}, `Si pujas ${euros(c.cuenta_puja.puja_cent)}`), cuentaMesa(c.cuenta_puja)] : m ? [h("h3", {}, `Con ${euros(c.puja_maxima_cent)}`), cuentaMesa(m)] : null));
}
// Porcentajes: en pantalla «2,5»; en la API, puntos básicos (250).
function campoPorcentaje(nombre, texto, bp) { return h("label", {}, texto, h("input", { name: nombre, inputmode: "decimal", required: true, value: String(bp / 100).replace(".", ",") })); }
function leePorcentaje(form, nombre, que) {
  const n = Number(valor(form, nombre).replace("%", "").trim().replace(",", "."));
  if (!Number.isFinite(n) || n < 0 || n > 90) throw new Error(`${que}: escribe un porcentaje, por ejemplo 2,5.`);
  return Math.round(n * 100);
}
function dialogoReglas(r) {
  const x = r || {};
  const eur = (k, t) => campoImporte(k, t, x[k] === undefined ? null : x[k], { required: true });
  ventana("Mis reglas de compra", "Todo sin IVA. Valen para cada lote mientras no digas otra cosa en él", [
    h("h3", {}, "Traerlo y prepararlo"), h("div", { class: "fila" }, eur("transporte_cent", "Transporte"), eur("puesta_a_punto_cent", "Puesta a punto")), h("div", { class: "fila" }, eur("gestoria_cent", "Gestoría"), eur("garantia_cent", "Garantía")),
    h("h3", {}, "La subasta"), h("div", { class: "fila" }, eur("comision_fija_cent", "Comisión fija"), campoPorcentaje("comision_bp", "Comisión sobre la puja (%)", x.comision_bp || 0)),
    h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "comision_en_precio", checked: !!x.comision_en_precio }), "La cobra el mismo que vende el coche, en la misma factura"),
    h("p", { class: "tenue pequeno" }, "Si es así, es parte del precio de compra y baja el margen del REBU (Ley 37/1992, art. 78.Dos.1.º). Pregúntalo a tu asesor."),
    h("div", { class: "fila" }, campoPorcentaje("imprevistos_bp", "Imprevistos sobre la puja (%)", x.imprevistos_bp || 0), eur("escalon_cent", "La subasta sube de")),
    h("h3", {}, "Tenerlo en casa"), h("div", { class: "fila" }, eur("coste_dia_cent", "Cada día cuesta"), h("label", {}, "Días hasta venderlo", h("input", { name: "dias_previstos", type: "number", min: 0, max: 365, required: true, value: x.dias_previstos === undefined ? "" : x.dias_previstos }))),
    h("h3", {}, "Tu margen mínimo"), h("div", { class: "fila" }, eur("margen_min_cent", "En euros"), campoPorcentaje("margen_min_bp", "O en % del precio de venta", x.margen_min_bp || 0)),
    h("p", { class: "tenue pequeno" }, "Manda el mayor de los dos."),
  ], "Guardar mis reglas", async (f) => {
    const d = { comision_en_precio: f.elements.comision_en_precio.checked, dias_previstos: Number(valor(f, "dias_previstos")) };
    for (const [k, t] of [["transporte_cent", "Transporte"], ["puesta_a_punto_cent", "Puesta a punto"], ["gestoria_cent", "Gestoría"], ["garantia_cent", "Garantía"], ["comision_fija_cent", "Comisión fija"], ["escalon_cent", "Escalón"], ["coste_dia_cent", "Coste de cada día"], ["margen_min_cent", "Margen mínimo"]]) d[k] = importe(f, k, t);
    for (const [k, t] of [["comision_bp", "Comisión"], ["imprevistos_bp", "Imprevistos"], ["margen_min_bp", "Margen mínimo"]]) d[k] = leePorcentaje(f, k, t);
    await api("PUT", "/api/mesa/reglas", d);
    cierraDialogo(); avisa("Reglas guardadas. Las pujas máximas ya van con ellas."); await pintaCoches();
  });
}
function dialogoLote(t, l, previo = {}) {
  const x = l || previo;
  const g = t.reglas;
  const propio = (k, texto) => campoImporte(k, texto, x[k] === undefined ? null : x[k], { placeholder: euros(g[k]).replace(/\u00a0€/, "") });
  const conIva = h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "puja_con_iva", checked: !!x.puja_con_iva }), "Las pujas ya llevan el IVA dentro");
  const trib = desplegable("tributacion", "Cómo va el IVA del lote", t.tributaciones, x.tributacion || "rebu");
  const cambia = () => { conIva.hidden = trib.querySelector("select").value !== "iva"; };
  trib.querySelector("select").addEventListener("change", cambia); cambia();
  const parecidos = h("p", { class: "tenue pequeno", "aria-live": "polite" });
  const form = ventana(l ? "Cambiar el lote" : "Nuevo lote", l ? `${l.marca} ${l.modelo}` : "Un coche que estás mirando", [
    h("div", { class: "fila" }, h("label", {}, "Subasta o quién lo vende", h("input", { name: "origen", required: true, minlength: 2, maxlength: 80, value: x.origen || "" })), h("label", {}, "N.º de lote", h("input", { name: "numero", maxlength: 40, value: x.numero || "" }))),
    camposCoche(t, x),
    h("div", { class: "fila" }, h("div", { class: "campo campo-dia" }, h("span", { class: "etiqueta-campo" }, "Cierra el"), campoFecha("cierra_dia", (x.cierra || "").slice(0, 10), { etiqueta: "Cierra el", vacia: true })), h("label", {}, "A las", h("input", { name: "cierra_hora", type: "time", value: (x.cierra || "").slice(11, 16) })), campoImporte("salida_cent", "Precio de salida", x.salida_cent)),
    trib, conIva,
    h("div", { class: "fila" }, campoImporte("venta_prevista_cent", "Lo venderías a", x.venta_prevista_cent), propio("puesta_a_punto_cent", "Puesta a punto")), parecidos,
    h("details", { class: "mas-datos", open: ["transporte_cent", "gestoria_cent", "garantia_cent"].some((k) => x[k] !== undefined && x[k] !== null) || !!x.danos || !!x.enlace }, h("summary", {}, "Otros gastos, daños y enlace"),
      h("div", { class: "fila" }, propio("transporte_cent", "Transporte"), propio("gestoria_cent", "Gestoría"), propio("garantia_cent", "Garantía")),
      h("p", { class: "tenue pequeno" }, "En blanco, los de tus reglas."),
      h("label", {}, "Daños que dice el lote", h("textarea", { name: "danos", rows: 2, maxlength: 1000 }, x.danos || "")),
      h("label", {}, "Enlace al lote", h("input", { name: "enlace", maxlength: 500, placeholder: "https://", value: x.enlace || "" }))),
  ], l ? "Guardar" : "Guardar el lote", async (f) => {
    const { color: _color, ...coche } = leeCoche(f);
    const d = { ...coche, origen: valor(f, "origen"), numero: valor(f, "numero") || null, tributacion: valor(f, "tributacion"), puja_con_iva: valor(f, "tributacion") === "iva" && f.elements.puja_con_iva.checked, danos: valor(f, "danos") || null, enlace: valor(f, "enlace") || null };
    const dia = valor(f, "cierra_dia"), hora = valor(f, "cierra_hora");
    if (hora && !dia) throw new Error("Di qué día cierra el lote.");
    d.cierra = dia ? `${dia}T${hora || "23:59"}` : null;
    for (const [k, n] of [["salida_cent", "Precio de salida"], ["venta_prevista_cent", "Precio de venta"], ["puesta_a_punto_cent", "Puesta a punto"], ["transporte_cent", "Transporte"], ["gestoria_cent", "Gestoría"], ["garantia_cent", "Garantía"]]) d[k] = importe(f, k, n, false);
    const r = l ? await api("PATCH", `/api/lotes/${l.id}`, d) : await api("POST", "/api/lotes", d);
    cierraDialogo(); abreLote(r.id);
  });
  // K4: a cuánto se vendió aquí ese mismo modelo. No es el precio de mercado, y se dice.
  const busca = async () => {
    const marca = valor(form, "marca"), modelo = valor(form, "modelo");
    if (!marca || !modelo) return;
    const p = await api("GET", `/api/lotes/parecidos?marca=${encodeURIComponent(marca)}&modelo=${encodeURIComponent(modelo)}`).catch(() => null);
    if (!p || !p.numero) { parecidos.textContent = ""; return; }
    parecidos.replaceChildren(`Aquí has vendido ${plural(p.numero, "igual", "iguales")}: ${p.ventas.slice(0, 3).map((v) => `${euros(v.precio_cent)} (${[v.matriculado ? v.matriculado.slice(0, 4) : null, kms(v.km)].filter(Boolean).join(", ")})`).join("; ")}. `,
      p.propuesta_cent ? h("button", { type: "button", class: "enlace", onclick: () => { form.elements.venta_prevista_cent.value = euros(p.propuesta_cent).replace(/\u00a0€/, ""); } }, `Usar ${euros(p.propuesta_cent)}, el de en medio`) : "");
  };
  for (const k of ["marca", "modelo"]) form.elements[k].addEventListener("change", busca);
  busca();
}
async function pintaLote(id) {
  const [l, t] = await Promise.all([api("GET", `/api/lotes/${id}`), tablasCoches()]);
  t.reglas = l.reglas;
  const abierto = ["estudio", "pujado"].includes(l.estado);
  const decide = async (accion, cuerpo = {}) => { await api("POST", `/api/lotes/${id}/decision`, { accion, ...cuerpo }); cierraDialogo(); await pintaLote(id); };
  const conImporte = (accion, titulo, texto, campo, obligatorio, inicial) => () => ventana(titulo, `${l.marca} ${l.modelo}`, [h("p", { class: "tenue" }, texto), campoImporte("importe", campo, inicial, obligatorio ? { required: true } : {}),
    accion === "pujado" ? h("label", {}, "Motivo, solo si pasa de la máxima (lo decide el dueño)", h("input", { name: "motivo", maxlength: 300 })) : null], "Apuntar",
  async (f) => decide(accion, { importe_cent: importe(f, "importe", campo, obligatorio) || null, motivo: valor(f, "motivo") || null }));
  const maxima = l.calculo && l.calculo.puja_maxima_cent;
  pinta(h("div", { class: "cabecera-vista" }, h("div", {},
    h("button", { type: "button", class: "enlace", onclick: () => { estado.loteId = null; estado.subCoches = "mesa"; muestra("coches"); } }, "← Mesa de compra"),
    h("h1", {}, `${l.marca} ${l.modelo} `, h("span", { class: `pastilla ${TONO_LOTE[l.estado]}` }, l.estado_texto)),
    h("p", { class: "tenue" }, [l.origen, l.numero ? `lote ${l.numero}` : null, l.version, l.matriculado ? `del ${l.matriculado.slice(0, 4)}` : null, kms(l.km), l.combustible_texto, l.matricula].filter(Boolean).join(" · "))),
  h("div", { class: "acciones-cabecera" },
    abierto ? h("button", { type: "button", class: "secundario", onclick: () => dialogoLote(t, l) }, "Cambiar datos") : null,
    abierto ? h("button", { type: "button", class: "secundario", onclick: () => pideMotivo("Descartar el lote", "Deja de salir entre los abiertos. Se puede volver a abrir.", "Descartar", (motivo) => decide("descartado", { motivo })) }, "Descartar") : null,
    abierto ? h("button", { type: "button", class: "secundario", onclick: conImporte("perdido", "Se lo ha llevado otro", "Si sabes en cuánto se quedó, apúntalo: sirve para afinar.", "Remate (si se sabe)", false, null) }, "Perdido") : null,
    abierto && maxima !== undefined ? h("button", { type: "button", class: l.estado === "pujado" ? "secundario" : null, onclick: conImporte("pujado", "Apuntar la puja", "El programa no puja: apunta aquí lo que has puesto en la subasta.", "Tu puja", true, maxima) }, l.estado === "pujado" ? "Cambiar la puja" : "He pujado") : null,
    abierto && maxima !== undefined ? h("button", { type: "button", class: l.estado === "pujado" ? null : "secundario", onclick: conImporte("ganado", "¡Ganado!", "Apunta en cuánto se ha quedado.", "Remate", true, l.ultimo_calculo && l.ultimo_calculo.puja_cent) }, "Ganado") : null,
    l.estado === "ganado" && !l.coche_id ? h("button", { type: "button", onclick: () => dialogoCoche(t, { ...l, matriculado: l.solo_anio ? null : l.matriculado, precio_cent: l.venta_prevista_cent, compra: { canal: "subasta", tributacion: l.tributacion, vendedor_nombre: l.origen, precio_cent: l.tributacion === "iva" ? null : l.remate_cent } }, (d) => api("POST", `/api/lotes/${id}/stock`, d)) }, "Pasar al stock") : null,
    l.coche_id ? h("button", { type: "button", onclick: () => abreCoche(l.coche_id) }, "Ver el coche") : null,
    !abierto && !l.coche_id ? h("button", { type: "button", class: "secundario", onclick: intenta(() => decide("estudio")) }, "Volver a abrirlo") : null)),
  l.fuera_de_precio ? h("div", { class: "alerta" }, `Sale a ${euros(l.salida_cent)} y tu máxima es ${euros(l.puja_maxima_cent)}: fuera de precio.`) : null,
  l.motivo ? h("p", { class: "tenue" }, `Motivo: ${l.motivo}`) : null,
  h("section", { class: "tarjeta" }, h("h2", {}, abierto ? "La cuenta" : "La cuenta con tus reglas de hoy"), l.calculo ? resumenMesa(l.calculo) : h("p", { class: "alerta" }, l.no_calcula)),
  h("section", { class: "tarjeta" }, h("h2", {}, "El lote"), h("dl", { class: "datos-cita" },
    dato("Cierra", cierraLote(l)), dato("Salida", l.salida_cent ? euros(l.salida_cent) : "Sin decir"), l.remate_cent ? dato("Remate", euros(l.remate_cent)) : null, dato("IVA", l.tributacion_texto), l.danos ? dato("Daños", l.danos) : null,
    l.enlace ? dato("Enlace", h("a", { href: l.enlace, target: "_blank", rel: "noopener noreferrer" }, "Abrir en la subasta")) : null)),
  l.decisiones.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Lo que se decidió"), h("ul", { class: "efectos" }, l.decisiones.map((d) => h("li", {}, `${fecha(d.momento.slice(0, 16))} · ${d.persona}: ${d.accion_texto.toLowerCase()} con ${euros(d.puja_cent)}. La máxima era ${d.puja_maxima_cent ? euros(d.puja_maxima_cent) : "ninguna"} y se esperaba que dejara ${euros(d.margen_cent)}.`, d.motivo ? ` ${d.motivo}` : "")))) : null);
}

// ---------- venta (K3): señal, factura, cobros, entrega y garantía, en la ficha del coche ----------
EXTRA_FICHA_COCHE.push((c, { g, recarga, bloques, cabecera }) => {
  const k = c.comercial;
  const acciones = cabecera.querySelector("#acciones-coche");
  if (c.estado === "a_la_venta") acciones.append(h("button", { type: "button", class: g ? "secundario" : null, onclick: () => dialogoSenal(c, recarga) }, "Reservar"));
  if (g && ["a_la_venta", "reservado"].includes(c.estado)) acciones.append(h("button", { type: "button", onclick: () => dialogoVenta(c, recarga) }, "Vender"));
  if (k.venta && !k.venta.entrega) acciones.append(h("button", { type: "button", onclick: () => dialogoEntregaCoche(c, recarga) }, "Entregar"));
  bloques.unshift(k.reserva ? bloqueReserva(c, g, recarga) : null, k.venta ? bloqueVenta(c, g, recarga) : null, k.venta && k.venta.garantia ? bloqueGarantiaCoche(c, g, recarga) : null, k.cobros.length || k.por_devolver.length ? bloqueCobros(c, g, recarga) : null);
});
function nombreConTelefono(x) { return [x.cliente, x.telefono ? h("a", { href: `tel:${x.telefono}`, class: "tenue" }, ` ${tel(x.telefono)}`) : null]; }
function bloqueReserva(c, g, recarga) {
  const r = c.comercial.reserva;
  return h("section", { class: "tarjeta" }, h("h2", {}, "Reservado ", r.vencida ? h("span", { class: "pastilla mal" }, "Se pasó la fecha") : null), h("dl", { class: "datos-cita" },
    dato("Para", nombreConTelefono(r)), dato("Precio", euros(r.precio_cent)), dato("Señal", r.senal_cent ? euros(r.senal_cent) : "Sin señal"), dato("Hasta", fecha(r.hasta)), dato("Si no lo compra", r.condiciones)),
  r.aviso ? h("p", { class: "alerta" }, r.aviso) : null,
  g ? h("div", { class: "acciones acciones-cita" }, h("button", { type: "button", class: "peligro pequeno", onclick: () => ventana("Anular la reserva", c.descripcion, [
    h("p", { class: "tenue" }, `Pactado: ${r.condiciones}`), h("label", {}, "Motivo", h("input", { name: "motivo", required: true, minlength: 5, maxlength: 300 })),
    r.senal_cent ? h("div", { class: "fila" }, campoImporte("devolver", "Se le devuelve", r.senal_cent), desplegable("forma", "Cómo", c.comercial.formas, "transferencia")) : null,
  ], "Anular la reserva", async (f) => {
    await api("POST", `/api/coches/${c.id}/reserva/anular`, { motivo: valor(f, "motivo"), devolver_cent: r.senal_cent ? importe(f, "devolver", "Devolución", false) || 0 : 0, forma: r.senal_cent ? valor(f, "forma") : null });
    cierraDialogo(); await recarga();
  }) }, "Anular la reserva")) : null);
}
function bloqueVenta(c, g, recarga) {
  const v = c.comercial.venta;
  return h("section", { class: "tarjeta" }, h("h2", {}, "Vendido"), h("dl", { class: "datos-cita" },
    dato("A", nombreConTelefono(v)), dato("Precio", euros(v.precio_cent)), dato("Factura", h("button", { type: "button", class: "enlace", onclick: intenta(async () => muestraFactura(await api("GET", `/api/facturas/${v.factura_id}`), recarga)) }, `${v.factura}, del ${fecha(v.fecha)}`)),
    dato("IVA", v.regimen_texto), dato("Cobrado", v.falta_cent ? h("span", { class: "error" }, `Faltan ${euros(v.falta_cent)}`) : "Todo"),
    dato("Entrega", v.entrega ? `${fecha(v.entrega.fecha)}, con ${kms(v.entrega.km)}` : "Sin entregar")),
  h("div", { class: "acciones acciones-cita" },
    g && v.falta_cent ? h("button", { type: "button", class: v.entrega ? null : "secundario", onclick: () => dialogoCobroCoche(c, recarga) }, "Cobrar") : null,
    h("button", { type: "button", class: "secundario", onclick: () => hojaEntrega(c) }, "Hoja de entrega")));
}
function camposForma(c, precio) {
  const nores = h("div", { hidden: true }, h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "no_residente" }), "Ha justificado que no tiene su domicilio fiscal en España"),
    h("p", { class: "alerta" }, "Una venta de 1.000 € o más no se cobra en efectivo, ni la señal ni una parte (Ley 7/2012, art. 7). La multa es del 25 % y la pagan los dos."));
  const forma = desplegable("forma", "Cómo paga", c.comercial.formas, "transferencia");
  forma.querySelector("select").addEventListener("change", (ev) => { nores.hidden = !(ev.target.value === "efectivo" && precio() >= 100000); });
  return [forma, nores];
}
function dialogoCobroCoche(c, recarga) {
  const v = c.comercial.venta;
  const [forma, nores] = camposForma(c, () => v.precio_cent);
  ventana("Cobrar", `${c.descripcion} · faltan ${euros(v.falta_cent)}`, [h("div", { class: "fila" }, campoImporte("importe", "Importe", v.falta_cent, { required: true }), forma), nores, h("label", {}, "Nota o justificante", h("input", { name: "nota", maxlength: 200 }))], "Cobrar", async (f) => {
    await api("POST", `/api/coches/${c.id}/cobros`, { forma: valor(f, "forma"), importe_cent: importe(f, "importe", "Importe"), nota: valor(f, "nota") || null, no_residente: f.elements.no_residente.checked, ya_vista: v.pagado_cent });
    cierraDialogo(); avisa("Cobro apuntado."); await recarga();
  });
}
function bloqueCobros(c, g, recarga) {
  const k = c.comercial, nombre = { senal: "Señal", pago: "Pago", devolucion: "Devolución" };
  return h("section", { class: "tarjeta" }, h("h2", {}, "Cobros"),
    h("ul", { class: "lista-papeles" }, k.cobros.map((x) => h("li", {}, h("span", {}, `${nombre[x.tipo]} · ${x.forma_texto}`, h("span", { class: "tenue pequeno bloque" }, [fecha(x.momento.slice(0, 16)), x.cliente, x.nota].filter(Boolean).join(" · "))), h("strong", {}, euros(x.tipo === "devolucion" ? -x.importe_cent : x.importe_cent))))),
    k.por_devolver.map((x) => h("div", { class: x.retenido_cent === x.importe_cent ? "tenue" : "alerta" }, `${x.cliente} tiene pagados ${euros(x.importe_cent)} y ya no compra el coche. `,
      x.retenido_cent ? `De la señal, la casa se quedó ${euros(x.retenido_cent)} al anular la reserva. ` : null,
      g ? h("button", { type: "button", class: "enlace", onclick: () => ventana("Devolver dinero", x.cliente, [h("div", { class: "fila" }, campoImporte("importe", "Importe", x.importe_cent, { required: true }), desplegable("forma", "Cómo", k.formas, "transferencia")), h("label", {}, "Nota", h("input", { name: "nota", maxlength: 200 }))], "Devolver", async (f) => {
        await api("POST", `/api/coches/${c.id}/devoluciones`, { cliente_id: x.cliente_id, forma: valor(f, "forma"), importe_cent: importe(f, "importe", "Importe"), nota: valor(f, "nota") || null });
        cierraDialogo(); await recarga();
      }) }, "Devolver") : null)));
}
function bloqueGarantiaCoche(c, g, recarga) {
  const v = c.comercial.venta, x = v.garantia;
  const abierto = x.casos.find((y) => !y.devuelto);
  return h("section", { class: "tarjeta" }, h("h2", {}, "Garantía ", h("span", { class: `pastilla ${x.en_arreglo ? "en" : x.vigente ? "ok" : "gris"}` }, x.en_arreglo ? "En arreglo" : x.vigente ? "En vigor" : "Terminada")),
    h("p", {}, `${plural(x.meses, "mes", "meses")}, hasta el ${fecha(x.hasta)}${x.dias_parados ? ` (con ${plural(x.dias_parados, "día", "días")} de arreglo sumados)` : ""}.`),
    h("p", { class: "tenue pequeno" }, v.consumidor ? "El plazo se para mientras el coche está en arreglo, y del mismo fallo se responde un año más (RDLeg 1/2007, art. 122)." : "Entre empresas: lo que hayáis pactado."),
    x.casos.length ? h("ul", { class: "lista-papeles" }, x.casos.map((y) => h("li", {}, h("span", {}, y.aviso, h("span", { class: "tenue pequeno bloque" }, y.devuelto ? `Del ${fecha(y.recibido)} al ${fecha(y.devuelto)}: ${y.solucion}${y.mismo_fallo_hasta ? `. Mismo fallo, hasta el ${fecha(y.mismo_fallo_hasta)}` : ""}` : `Lo dejó el ${fecha(y.recibido)}`))))) : null,
    h("div", { class: "acciones acciones-cita" },
      !abierto ? h("button", { type: "button", class: "secundario pequeno", onclick: () => ventana("Aviso de garantía", c.descripcion, [x.vigente ? null : h("p", { class: "alerta" }, "La garantía ya ha terminado. Puede ser el mismo fallo de antes: compruébalo."), h("label", {}, "Qué le pasa", h("textarea", { name: "aviso", rows: 3, required: true, minlength: 5, maxlength: 500 })), campoDia("recibido", "Lo dejó el", hoyISO(), { hasta: hoyISO() })], "Apuntar", async (f) => { await api("POST", `/api/coches/${c.id}/garantia`, { aviso: valor(f, "aviso"), recibido: valor(f, "recibido") }); cierraDialogo(); await recarga(); }) }, "Lo ha traído por garantía")
        : g ? h("button", { type: "button", class: "secundario pequeno", onclick: () => ventana("Devuelto arreglado", abierto.aviso, [h("label", {}, "Qué se ha hecho", h("textarea", { name: "solucion", rows: 3, required: true, minlength: 5, maxlength: 500 })), campoDia("devuelto", "Se lo llevó el", hoyISO(), { hasta: hoyISO() }), h("p", { class: "tenue pequeno" }, "Lo que haya costado, apúntalo en Gastos como «Garantía»: baja lo que ha dejado el coche.")], "Guardar", async (f) => { await api("POST", `/api/coches/${c.id}/garantia/cerrar`, { solucion: valor(f, "solucion"), devuelto: valor(f, "devuelto") }); cierraDialogo(); await recarga(); }) }, "Devuelto arreglado") : null));
}
function dialogoSenal(c, recarga) {
  let precio = c.precio_cent;
  const [forma, nores] = camposForma(c, () => precio);
  const f0 = ventana("Reservar el coche", c.descripcion, [selectorCliente(null),
    h("div", { class: "fila" }, campoImporte("precio", "Precio acordado", c.precio_cent, { required: true }), campoImporte("senal", "Señal", null)), forma, nores,
    campoDia("hasta", "Se le guarda hasta el", sumarDias(hoyISO(), 7), { desde: hoyISO() }),
    h("label", {}, "Si no lo compra, la señal…", h("textarea", { name: "condiciones", rows: 2, required: true, minlength: 5, maxlength: 500, placeholder: "Escribe lo que habéis pactado" })),
    h("label", {}, "Nota o justificante", h("input", { name: "nota", maxlength: 200 })),
    h("p", { class: "tenue pequeno" }, "La señal es un pago a cuenta: devenga IVA y pide su factura (Ley 37/1992, art. 75.Dos). Esa factura no la hace el programa."),
  ], "Reservar", async (f) => {
    if (!valor(f, "cliente_id")) throw new Error("Elige el cliente.");
    const senal = importe(f, "senal", "Señal", false) || 0;
    await api("POST", `/api/coches/${c.id}/reserva`, { cliente_id: Number(valor(f, "cliente_id")), precio_cent: importe(f, "precio", "Precio acordado"), senal_cent: senal, forma: senal ? valor(f, "forma") : null, hasta: valor(f, "hasta"), condiciones: valor(f, "condiciones"), nota: valor(f, "nota") || null, no_residente: f.elements.no_residente.checked });
    cierraDialogo(); avisa("Coche reservado."); await recarga();
  });
  f0.elements.precio.addEventListener("input", () => { precio = aCent(f0.elements.precio.value) || 0; });
}
function dialogoVenta(c, recarga) {
  const r = c.comercial.reserva, cabe = c.regimen;
  if (!cabe.regimen) { avisa(cabe.motivo, true); return; }
  const cuenta = h("div", { class: "vista-cuenta" });
  const quien = r ? h("div", {}, h("p", {}, "Cliente: ", h("strong", {}, r.cliente)), h("input", { type: "hidden", name: "cliente_id", value: String(r.cliente_id) })) : selectorCliente(null, (id) => rellena(id));
  const fiscales = ["nombre", "nif", "direccion"].map((k, i) => h("label", {}, ["Nombre o razón social", "NIF", "Domicilio"][i], h("input", { name: k, maxlength: k === "nif" ? 20 : k === "nombre" ? 120 : 200, required: true })));
  const tipo = desplegable("consumidor", "Quién compra", { si: "Un particular", no: "Una empresa o autónomo" }, "si");
  const garantia = h("label", {}, "Garantía (meses)", h("input", { name: "garantia_meses", type: "number", min: 0, max: 60, required: true, value: 12 }));
  const pacto = h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "garantia_pactada" }), "El plazo menor de tres años está pactado por escrito");
  const avisoG = h("p", { class: "tenue pequeno" });
  const regimen = esDireccion() && cabe.regimen === "rebu" ? h("details", { class: "mas-datos" }, h("summary", {}, "Facturar en régimen general"), h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "general" }), "Desglosar el IVA de todo el precio (Ley 37/1992, art. 135.Dos)"), h("label", {}, "Motivo", h("input", { name: "motivo", maxlength: 300 }))) : null;
  const form = ventana("Vender el coche", c.descripcion, [quien,
    h("div", { class: "fila" }, campoImporte("precio", "Precio, con todo dentro", r ? r.precio_cent : c.precio_cent, { required: true }), tipo),
    h("div", { class: "fila" }, fiscales[0], fiscales[1]), fiscales[2],
    h("div", { class: "fila" }, garantia), pacto, avisoG,
    c.papeles.faltan.length ? h("p", { class: "alerta" }, `Papeles por traer: ${c.papeles.faltan.join(", ")}.`) : null,
    h("p", { class: "tenue pequeno" }, `${cabe.motivo} ${cabe.norma}.`), regimen, cuenta,
  ], "Emitir la factura", async (f) => {
    if (!valor(f, "cliente_id")) throw new Error("Elige el cliente.");
    const general = !!f.elements.general && f.elements.general.checked;
    const res = await api("POST", `/api/coches/${c.id}/venta`, { cliente_id: Number(valor(f, "cliente_id")), precio_cent: importe(f, "precio", "Precio"), consumidor: valor(f, "consumidor") === "si", garantia_meses: Number(valor(f, "garantia_meses")), garantia_pactada: f.elements.garantia_pactada.checked, regimen: general ? "general" : null, motivo: general ? valor(f, "motivo") : null, destinatario: { nombre: valor(f, "nombre"), nif: valor(f, "nif"), direccion: valor(f, "direccion") } });
    cierraDialogo(); avisa("Vendido, con su factura."); await recarga();
    muestraFactura(await api("GET", `/api/facturas/${res.factura_id}`), recarga);
  });
  const rellena = intenta(async (id) => {
    const cl = (await api("GET", `/api/clientes/${id}`)).cliente;
    form.elements.nombre.value = cl.fiscal_nombre || nombreDeCliente(cl); form.elements.nif.value = cl.fiscal_nif || ""; form.elements.direccion.value = cl.fiscal_direccion || "";
  });
  const cambia = () => {
    const particular = valor(form, "consumidor") === "si", meses = Number(valor(form, "garantia_meses"));
    pacto.hidden = !particular || meses >= 36;
    avisoG.textContent = particular ? "A un particular son tres años si no se pacta menos, y nunca menos de uno (RDLeg 1/2007, art. 120.1)." : "Entre empresas, la que pactéis: puede ser cero.";
  };
  form.addEventListener("input", cambia); cambia();
  if (r) rellena(r.cliente_id);
}
function dialogoEntregaCoche(c, recarga) {
  const v = c.comercial.venta;
  ventana("Entregar el coche", c.descripcion, [
    v.falta_cent ? h("p", { class: "alerta" }, `Faltan ${euros(v.falta_cent)} por cobrar.`) : null,
    h("div", { class: "fila" }, campoDia("fecha", "Se lo lleva el", hoyISO(), { hasta: hoyISO() }), h("label", {}, "Kilómetros", h("input", { name: "km", inputmode: "numeric", required: true, value: c.km === null ? "" : String(c.km) }))),
    v.defectos ? [h("p", {}, h("strong", {}, "Defectos conocidos: "), v.defectos), h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "defectos_aceptados" }), "Los ha aceptado y firmado aparte, en la hoja de entrega")] : null,
    h("label", {}, "Nota (llaves, ruedas, papeles que se lleva…)", h("input", { name: "nota", maxlength: 500 })),
    v.garantia_meses ? h("p", { class: "tenue pequeno" }, `Desde ese día corren ${v.garantia_meses} meses de garantía.`) : null,
  ], "Entregado", async (f) => {
    const km = valor(f, "km").replace(/[.\s]/g, "");
    if (!/^\d+$/.test(km)) throw new Error("Kilómetros: escribe un número entero.");
    await api("POST", `/api/coches/${c.id}/entrega`, { fecha: valor(f, "fecha"), km: Number(km), defectos_aceptados: !!f.elements.defectos_aceptados && f.elements.defectos_aceptados.checked, nota: valor(f, "nota") || null });
    cierraDialogo(); avisa("Entregado."); await recarga();
  });
}
// Hoja para imprimir y firmar: la entrega y la garantía por un lado y, aparte, los defectos (art. 115 ter.5).
function hojaEntrega(c) {
  const v = c.comercial.venta;
  const firma = (t) => h("div", { class: "firma-hoja" }, h("span", {}, t), h("span", { class: "tenue pequeno" }, "Firma y fecha"));
  abreDialogo(h("article", { class: "documento-factura hoja-entrega" },
    h("div", { class: "cabecera-doc" }, h("div", { class: "emisor" }, h("strong", {}, estado.cat.centro.nombre), estado.cat.centro.nif ? h("span", {}, "NIF " + estado.cat.centro.nif) : null), h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, "Hoja de entrega"), h("strong", {}, c.referencia))),
    h("p", {}, h("strong", {}, `${c.marca} ${c.modelo}`), `${c.version ? `, ${c.version}` : ""}. ${[c.matricula ? `Matrícula ${c.matricula}` : null, c.bastidor ? `bastidor ${c.bastidor}` : null, `${v.entrega ? kms(v.entrega.km) : kms(c.km)}`].filter(Boolean).join(", ")}.`),
    h("p", {}, `Comprador: ${v.cliente}. Factura ${v.factura}, del ${fecha(v.fecha)}. Entrega: ${v.entrega ? fecha(v.entrega.fecha) : "____ / ____ / ________"}.`),
    v.garantia_meses ? h("p", {}, `Garantía: ${v.garantia_meses} meses desde la entrega.`, v.garantia_pactada ? " Las partes pactan este plazo, menor que el de tres años y nunca inferior a uno (RDLeg 1/2007, art. 120.1)." : "") : h("p", {}, "Venta entre empresas: sin garantía pactada."),
    h("div", { class: "firmas-hoja" }, firma("El comprador"), firma("La empresa")),
    v.defectos ? h("section", { class: "defectos-hoja" }, h("h3", {}, "Aceptación expresa y por separado de los defectos conocidos"), h("p", {}, "El comprador ha sido informado antes de comprar de que el coche tiene estos defectos, y los acepta de forma expresa (RDLeg 1/2007, art. 115 ter.5):"), h("p", {}, h("strong", {}, v.defectos)), h("div", { class: "firmas-hoja" }, firma("El comprador"))) : null,
    h("p", { class: "nota-factura" }, "Modelo sin revisar por un abogado.")),
  h("div", { class: "acciones no-imprimir" }, h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"), h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

async function pintaVentasCoches(barra) {
  if (!estado.rangoVentasCoches) estado.rangoVentasCoches = { clave: "mes", rango: rangoFacturas("mes") };
  const rg = estado.rangoVentasCoches, [d, a] = rg.rango;
  const [r, libro] = await Promise.all([api("GET", `/api/ventas-coches?desde=${d}&hasta=${a}`), api("GET", `/api/libro-rebu?desde=${d}&hasta=${a}`)]);
  const t = r.totales, kpi = (n, v, x) => h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, n), h("strong", {}, v), h("span", { class: "detalle" }, x));
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Ventas"), h("p", { class: "tenue" }, "Lo vendido, lo que ha dejado de verdad y el libro del REBU para la gestoría.")),
    h("button", { type: "button", class: "secundario", onclick: intenta(() => descargaApi(`/api/libro-rebu.csv?desde=${d}&hasta=${a}`, `libro-rebu-${d}-${a}.csv`, "Libro del REBU descargado.")) }, "Descargar el libro del REBU")),
  barra, h("div", { class: "chips" }, PERIODOS.map(([k, x]) => h("button", { type: "button", class: `chip${rg.clave === k ? " activa" : ""}`, "aria-pressed": String(rg.clave === k), onclick: intenta(async () => { estado.rangoVentasCoches = { clave: k, rango: rangoFacturas(k) }; await pintaCoches(); }) }, x))),
  r.ventas.length ? h("div", { class: "kpis kpis-ventas" }, kpi("Coches vendidos", String(t.numero), `${euros(t.precio_cent)} facturados`), kpi("Han dejado", euros(t.margen_cent), `${euros(t.margen_medio_cent)} por coche`), kpi("Días hasta venderlos", String(t.dias_medios), "De media, desde la compra"), kpi("Por cobrar", euros(t.falta_cent), t.falta_cent ? "De coches ya facturados" : "Todo cobrado")) : null,
  h("section", { class: "tarjeta" }, r.ventas.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-coches" },
    h("thead", {}, h("tr", {}, h("th", {}, "Coche"), h("th", {}, "Vendido"), h("th", { class: "num" }, "Precio"), h("th", { class: "num" }, "Coste"), h("th", { class: "num" }, "IVA"), h("th", { class: "num" }, "Ha dejado"), h("th", {}, ""))),
    h("tbody", {}, r.ventas.map((v) => h("tr", { tabindex: 0, onclick: () => abreCoche(v.coche_id), onkeydown: (ev) => { if (ev.key === "Enter" && ev.target === ev.currentTarget) abreCoche(v.coche_id); } },
      h("td", {}, h("strong", {}, `${v.marca} ${v.modelo}`), h("span", { class: "tenue pequeno bloque" }, `${v.matricula || v.referencia} · ${v.cliente}`)),
      h("td", {}, fecha(v.fecha), h("span", { class: "tenue pequeno bloque" }, `${plural(v.dias, "día", "días")} · ${v.factura}`)),
      h("td", { class: "num importe" }, euros(v.precio_cent)), h("td", { class: "num" }, euros(v.coste_cent)), h("td", { class: "num" }, euros(v.iva_cent), h("span", { class: "tenue pequeno bloque" }, v.regimen === "rebu" ? "REBU" : "General")),
      h("td", { class: "num importe" }, h("span", { class: v.margen_cent < 0 ? "error" : null }, euros(v.margen_cent))),
      h("td", {}, v.falta_cent ? h("span", { class: "pastilla aviso" }, "Por cobrar") : null, v.entregado ? null : h("span", { class: "pastilla en" }, "Sin entregar"))))))) : h("div", { class: "vacio-grande" }, h("strong", {}, "Nada vendido en estas fechas"), h("span", {}, "Cuando vendas un coche desde su ficha, sale aquí con lo que ha dejado."))),
  h("section", { class: "tarjeta" }, h("h2", {}, "Libro del REBU"), h("p", { class: "tenue pequeno" }, "Coches comprados o vendidos en estas fechas que admiten el régimen, con los siete datos del RD 1624/1992, art. 51.a. Los comprados con IVA desglosado no van aquí."),
    libro.apuntes.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "Bien"), h("th", {}, "Compra"), h("th", { class: "num" }, "Precio de compra"), h("th", {}, "Factura"), h("th", { class: "num" }, "Precio de venta"), h("th", { class: "num" }, "IVA"), h("th", {}, ""))),
      h("tbody", {}, libro.apuntes.map((x) => h("tr", {}, h("td", {}, x.descripcion), h("td", {}, x.documento, h("span", { class: "tenue pequeno bloque" }, fecha(x.comprado))), h("td", { class: "num" }, euros(x.compra_cent)), h("td", {}, x.factura || h("span", { class: "tenue" }, "En casa"), x.vendido ? h("span", { class: "tenue pequeno bloque" }, fecha(x.vendido)) : null), h("td", { class: "num" }, x.venta_cent === null ? "" : euros(x.venta_cent)), h("td", { class: "num" }, x.iva_cent === null ? "" : euros(x.iva_cent)), h("td", {}, x.general ? "Régimen general" : "")))))) : h("p", { class: "tenue" }, "Sin apuntes en estas fechas.")));
}

// ---------- lotes desde un archivo, búsquedas y lo aprendido (K4) ----------
function dialogoArchivoLotes(t) {
  const ultima = estado.origenLotes || "";
  ventana("Subir un archivo de lotes", "El CSV o Excel que te bajas de la subasta. Aquí no se lee ninguna web ni ningún correo", [
    h("label", {}, "De qué subasta es", h("input", { name: "origen", required: true, minlength: 2, maxlength: 80, value: ultima })),
    h("label", {}, "Archivo (.csv o .xlsx)", h("input", { type: "file", name: "archivo", required: true, accept: ".csv,.txt,.xlsx" })),
    h("p", { class: "tenue pequeno" }, "Luego dices qué columna es cada dato; de cada subasta se te recuerda para la próxima vez."),
  ], "Seguir", async (f) => {
    const a = f.elements.archivo.files[0];
    const archivo = { nombre: a.name, contenido_base64: await leeArchivo(a), origen: valor(f, "origen") };
    estado.origenLotes = archivo.origen;
    dialogoColumnas(t, archivo, await api("POST", "/api/lotes/archivo", archivo));
  });
}
function dialogoColumnas(t, archivo, a) {
  const op = (clave) => [h("option", { value: "" }, "No viene"), ...a.titulos.map((x, i) => h("option", { value: String(i), selected: a.columnas[clave] === i }, `${x || `Columna ${i + 1}`}${a.muestra[0] && a.muestra[0][i] ? ` (${a.muestra[0][i].slice(0, 24)})` : ""}`))];
  const pide = (form, guardar) => {
    const columnas = {};
    for (const c of a.campos) { const v = valor(form, `col_${c.clave}`); if (v !== "") columnas[c.clave] = Number(v); }
    return { ...archivo, hoja: a.hoja, columnas, con_titulos: form.elements.con_titulos.checked, tributacion: valor(form, "tributacion"), guardar };
  };
  const vista = h("div", {});
  const form = h("form", { class: "form-animal" }, h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${archivo.origen} · ${plural(a.filas, "lote", "lotes")}`), h("h2", {}, "Qué es cada columna"))),
    a.recordada ? h("p", { class: "aviso-ok" }, "Como la última vez con esta subasta.") : null,
    h("div", { class: "columnas-lotes" }, a.campos.map((c) => h("label", {}, c.etiqueta + (["marca", "modelo"].includes(c.clave) ? " (hace falta)" : ""), h("select", { name: `col_${c.clave}` }, op(c.clave))))),
    desplegable("tributacion", "Si un lote no dice cómo va el IVA, va…", t.tributaciones, a.tributacion),
    h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "con_titulos", checked: a.con_titulos }), "La primera fila son los títulos"),
    vista, botonesDialogo("Ver qué entraría"));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = pide(form, false), r = await api("POST", "/api/lotes/importar", datos);
    const tono = { entra: "ok", ya_esta: "gris", error: "mal" }, nombre = { entra: "Entra", ya_esta: "Ya está", error: "No entra" };
    abreDialogo(h("h2", {}, `${plural(r.cuantos.entra, "lote nuevo", "lotes nuevos")}`), h("p", { class: "tenue" }, `${r.cuantos.ya_esta} ya estaban y ${r.cuantos.error} no se entienden.`),
      h("div", { class: "vista-lotes" }, h("table", { class: "tabla-tickets" }, h("tbody", {}, r.filas.slice(0, 300).map((x) => h("tr", {}, h("td", { class: "num tenue" }, String(x.fila)), h("td", {}, h("strong", {}, x.texto || "Sin nombre"), h("span", { class: "tenue pequeno bloque" }, x.motivo || (x.puja_maxima_cent ? `Tu máxima: ${euros(x.puja_maxima_cent)}` : x.numero ? `Lote ${x.numero}` : ""))), h("td", {}, h("span", { class: `pastilla ${tono[x.estado]}` }, nombre[x.estado]))))))),
      h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoColumnas(t, archivo, { ...a, columnas: datos.columnas, con_titulos: datos.con_titulos, tributacion: datos.tributacion, recordada: false }) }, "Cambiar columnas"),
        r.cuantos.entra ? h("button", { type: "button", onclick: intenta(async () => { const g = await api("POST", "/api/lotes/importar", { ...datos, guardar: true }); cierraDialogo(); avisa(`${plural(g.cuantos.entra, "lote dado", "lotes dados")} de alta.`); estado.filtroLotes = "abiertos"; await pintaCoches(); }) }, `Dar de alta ${r.cuantos.entra}`) : h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
  }));
  abreDialogo(form);
}
function bloqueEncajan(r, t) {
  return h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Los que buscas"), h("button", { type: "button", class: "enlace", onclick: () => dialogoBusquedas(r.busquedas, t) }, r.busquedas.length ? `${plural(r.busquedas.length, "búsqueda", "búsquedas")}` : "Decir qué busco")),
    r.lotes.length ? h("ul", { class: "lista-papeles" }, r.lotes.map((l) => h("li", {},
      h("button", { type: "button", class: "enlace lote-encaja", onclick: () => abreLote(l.id) }, h("strong", {}, `${l.marca} ${l.modelo}`), h("span", { class: "tenue pequeno bloque" }, `${l.busquedas.map((b) => `${b.nombre}: ${b.motivos.join(", ")}`).join(" · ")}${l.cierra ? ` · cierra el ${fecha(l.cierra)}` : ""}`)),
      h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => { try { await navigator.clipboard.writeText(l.aviso); avisa("Aviso copiado: pégalo donde quieras."); } catch { abreDialogo(h("h2", {}, "Aviso para copiar"), h("textarea", { rows: 5, readonly: true }, l.aviso), h("div", { class: "acciones" }, h("button", { type: "button", onclick: cierraDialogo }, "Cerrar"))); } }) }, "Copiar el aviso"))))
      : h("p", { class: "tenue" }, r.busquedas.length ? "Ninguno de los lotes abiertos encaja ahora con lo que buscas." : "Di qué coches te interesan y aquí salen los lotes que encajan, con su porqué. El programa no manda nada: el aviso se copia."));
}
function dialogoBusquedas(lista, t) {
  const recarga = async () => { cierraDialogo(); await pintaCoches(); };
  abreDialogo(h("h2", {}, "Qué buscas"), lista.length ? h("ul", { class: "lista-papeles" }, lista.map((b) => h("li", {}, h("span", {}, h("strong", {}, b.nombre), b.activa ? null : h("span", { class: "pastilla gris" }, "Parada")),
    h("span", {}, h("button", { type: "button", class: "enlace", onclick: () => dialogoBusqueda(b, t, recarga) }, "Cambiar"), h("button", { type: "button", class: "enlace", onclick: intenta(async () => { await api("DELETE", `/api/lotes/busquedas/${b.id}`); await recarga(); }) }, "Quitar"))))) : h("p", { class: "tenue" }, "Todavía no has dicho nada."),
  h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"), h("button", { type: "button", onclick: () => dialogoBusqueda(null, t, recarga) }, "Nueva búsqueda")));
}
function dialogoBusqueda(b, t, recarga) {
  const x = b || {};
  const entero = (f, k, que) => { const v = valor(f, k).replace(/[.\s]/g, ""); if (v && !/^\d+$/.test(v)) throw new Error(`${que}: escribe un número entero.`); return v ? Number(v) : null; };
  ventana(b ? "Cambiar la búsqueda" : "Nueva búsqueda", "Lo que dejes en blanco no cuenta. Si el lote no trae un dato que pides, no sale", [
    h("label", {}, "Nombre", h("input", { name: "nombre", required: true, minlength: 2, maxlength: 60, value: x.nombre || "", placeholder: "Por ejemplo: urbanos de gasolina" })),
    h("div", { class: "fila" }, h("label", {}, "Marcas, con comas", h("input", { name: "marcas", maxlength: 300, value: x.marcas || "" })), h("label", {}, "Modelos, con comas", h("input", { name: "modelos", maxlength: 300, value: x.modelos || "" }))),
    h("div", { class: "fila" }, desplegable("combustible", "Combustible", t.combustibles, x.combustible, { vacio: "Cualquiera" }), desplegable("cambio", "Cambio", t.cambios, x.cambio, { vacio: "Cualquiera" })),
    h("div", { class: "fila" }, h("label", {}, "Del año", h("input", { name: "anio_min", inputmode: "numeric", maxlength: 4, value: x.anio_min || "" })), h("label", {}, "Kilómetros, como mucho", h("input", { name: "km_max", inputmode: "numeric", value: x.km_max || "" })), campoImporte("salida_max", "Salida, como mucho", x.salida_max_cent)),
    h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "en_precio", checked: !!x.en_precio }), "Solo si la salida cabe en mi puja máxima"),
    b ? h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "activa", checked: !!x.activa }), "En marcha") : null,
  ], "Guardar", async (f) => {
    const d = { nombre: valor(f, "nombre"), marcas: valor(f, "marcas") || null, modelos: valor(f, "modelos") || null, combustible: valor(f, "combustible") || null, cambio: valor(f, "cambio") || null, anio_min: entero(f, "anio_min", "Año"), km_max: entero(f, "km_max", "Kilómetros"), salida_max_cent: importe(f, "salida_max", "Salida", false), en_precio: f.elements.en_precio.checked, activa: b ? f.elements.activa.checked : true };
    await api(b ? "PUT" : "POST", b ? `/api/lotes/busquedas/${b.id}` : "/api/lotes/busquedas", d); await recarga();
  });
}
function bloqueAprendido(r) {
  if (!r.numero) return null;
  const mas = (n, t) => h("span", { class: n > 0 ? "error" : null }, `${n > 0 ? "+" : ""}${t}`);
  return h("section", { class: "tarjeta" }, h("h2", {}, "Lo que esperabas y lo que pasó"),
    r.consejos.map((c) => h("p", { class: "alerta" }, c)),
    r.numero < r.minimo ? h("p", { class: "tenue" }, `${plural(r.numero, "coche de la mesa ya vendido", "coches de la mesa ya vendidos")}. Con ${r.minimo} o más, el programa te dice si tus reglas se quedan cortas: con menos sería adivinar.`) : null,
    h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-coches" }, h("thead", {}, h("tr", {}, h("th", {}, "Coche"), h("th", { class: "num" }, "Esperabas venderlo a"), h("th", { class: "num" }, "Se vendió a"), h("th", { class: "num" }, "Gastos de más"), h("th", { class: "num" }, "Días de más"), h("th", { class: "num" }, "Iba a dejar"), h("th", { class: "num" }, "Ha dejado"))),
      h("tbody", {}, r.coches.map((x) => h("tr", { tabindex: 0, onclick: () => abreCoche(x.coche_id), onkeydown: (ev) => { if (ev.key === "Enter" && ev.target === ev.currentTarget) abreCoche(x.coche_id); } }, h("td", {}, h("strong", {}, x.coche), h("span", { class: "tenue pequeno bloque" }, `${x.referencia} · ${fecha(x.fecha)}`)),
        h("td", { class: "num" }, euros(x.venta_prevista_cent)), h("td", { class: "num" }, euros(x.venta_cent), h("span", { class: "tenue pequeno bloque" }, `${x.venta_pct > 0 ? "+" : ""}${String(x.venta_pct).replace(".", ",")} %`)), h("td", { class: "num" }, mas(x.gastos_de_mas_cent, euros(x.gastos_de_mas_cent))), h("td", { class: "num" }, mas(x.dias_de_mas, String(x.dias_de_mas))),
        h("td", { class: "num" }, euros(x.margen_previsto_cent)), h("td", { class: "num importe" }, h("span", { class: x.margen_cent < 0 ? "error" : null }, euros(x.margen_cent))))))),
    ), h("p", { class: "tenue pequeno" }, "Son cuentas con tus ventas, no una predicción. Lo previsto va sin los días en casa, que no son una factura."));
}

// --- «Hoy» (K5, CP1) ---
// El dueño abre con lo que hay que decidir; administración, con papeles y dinero; el comercial, con sus entregas. Los
// tres ven las mismas tarjetas que les tocan, en distinto orden: el servidor ya no manda al comercial lo que no ve.

function filaCocheHoy(x, detalle, pastillas, op = {}) {
  return h("li", {}, h("button", { type: "button", class: `fila-coche-hoy fila-obra-hoy${op.rojo ? " con-retraso" : ""}`, onclick: op.abre || (() => abreCoche(x.id)) },
    h("span", { class: "datos-coche" }, h("strong", {}, op.titulo || `${x.marca} ${x.modelo}`), h("span", { class: "tenue pequeno" }, detalle)),
    h("span", { class: "avisos-coche" }, pastillas)));
}
function pastillaHoy(tono, texto) { return h("span", { class: `pastilla ${tono}` }, texto); }
function tarjetaCochesHoy(titulo, filas, vacio, pie, enlace) {
  if (!filas.length && !vacio) return null;
  return h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, titulo), enlace || null),
    filas.length ? h("ul", { class: "lista-coches-hoy" }, filas.slice(0, 6)) : h("p", { class: "tenue" }, vacio),
    filas.length > 6 ? h("p", { class: "tenue pequeno" }, `Y ${filas.length - 6} más.`) : null,
    pie && filas.length ? h("p", { class: "tenue pequeno" }, pie) : null);
}
function cuandoCierra(iso, hoy) {
  if (!iso) return "sin hora de cierre";
  const dia = iso.slice(0, 10);
  return `${dia === hoy ? "hoy" : dia === sumarDias(hoy, 1) ? "mañana" : `el ${fecha(dia).slice(0, 5)}`} a las ${iso.slice(11, 16)}`;
}

function pintaHoyCoches(r, filas, avisos, kpi) {
  const t = r.coches, g = t.con_importes, dueno = esDireccion();
  const irA = (sub) => () => { estado.cocheId = estado.loteId = null; estado.subCoches = sub; muestra("coches"); };
  const ref = (x) => [x.referencia, x.matricula].filter(Boolean).join(" · ");
  const lote = (x, cerrado) => filaCocheHoy(x, [x.origen, x.numero && `lote ${x.numero}`, `${cerrado ? "cerró" : "cierra"} ${cuandoCierra(x.cierra, r.dia)}`].filter(Boolean).join(" · "), [
    cerrado ? pastillaHoy("aviso", x.estado === "pujado" ? "¿Lo ganaste?" : "Cerrado") : x.fuera_de_precio ? pastillaHoy("mal", "Sale por encima de tu máxima")
      : x.puja_maxima_cent ? pastillaHoy("conf", `Hasta ${euros(x.puja_maxima_cent)}`) : pastillaHoy("gris", "Falta el precio de venta"),
    x.estado === "pujado" && x.pujado_cent ? pastillaHoy("en", `Pujado ${euros(x.pujado_cent)}`) : null,
    x.encaja && !cerrado ? pastillaHoy("ok", "Encaja en tu búsqueda") : null], { abre: () => abreLote(x.id), rojo: cerrado });
  const lotes = g ? tarjetaCochesHoy("Lotes por decidir", [...t.lotes_sin_resultado.map((x) => lote(x, true)), ...t.lotes_por_decidir.map((x) => lote(x, false))],
    "No hay ningún lote abierto en la mesa de compra.", t.sin_reglas ? "Faltan tus reglas de compra: sin ellas no se puede calcular hasta dónde pujar." : "La puja máxima sale de tus reglas de compra. Pujar o no lo decides tú, en la subasta.",
    h("button", { type: "button", class: "enlace", onclick: irA("mesa") }, "Ir a la mesa")) : null;
  const parados = g ? tarjetaCochesHoy(`Parados ${t.parado_dias} días o más`, t.parados.map((x) => filaCocheHoy(x, `${ref(x)} · ${euros(x.coste_cent)} metidos`, [
    pastillaHoy("aviso", plural(x.dias_en_stock, "día", "días")),
    x.margen_cent === null ? null : pastillaHoy(x.margen_cent < 0 ? "mal" : "gris", `${x.margen_cent < 0 ? "Pierde" : "Deja"} ${euros(Math.abs(x.margen_cent))}`)])), null,
    "Lo que deja es con el precio de hoy, antes de los gastos generales.") : null;
  const anio = g ? tarjetaCochesHoy("Se acerca el año", t.anio.map((x) => filaCocheHoy(x, `${ref(x)} · límite: ${fecha(x.limite)}`,
    pastillaHoy(x.situacion === "pasado" ? "mal" : "aviso", x.dias < 0 ? `Pasado hace ${plural(-x.dias, "día", "días")}` : `Quedan ${plural(x.dias, "día", "días")}`), { rojo: x.situacion === "pasado" })), null,
    "Por qué importa el año, en la ficha de cada coche.") : null;
  const papeles = tarjetaCochesHoy("Papeles que faltan", t.papeles.map((x) => filaCocheHoy(x, [ref(x), x.faltan.length ? `falta: ${x.faltan.join(", ")}` : null, x.caduca ? `la ITV caduca el ${fecha(x.caduca)}` : null].filter(Boolean).join(" · "),
    pastillaCoche(x))), g ? "Los coches preparados, a la venta y reservados tienen todos sus papeles." : null);
  const senales = tarjetaCochesHoy("Reservados", t.senales.map((x) => filaCocheHoy(x, `${ref(x)} · ${x.cliente} · señal de ${euros(x.senal_cent)}`,
    pastillaHoy(x.vencida ? "mal" : "gris", `${x.vencida ? "Venció el" : "Hasta el"} ${fecha(x.hasta).slice(0, 5)}`), { rojo: x.vencida })), "Ningún coche reservado.");
  const entregas = tarjetaCochesHoy("Vendidos sin entregar", t.entregas.map((x) => filaCocheHoy(x, `${ref(x)} · ${x.cliente} · factura del ${fecha(x.fecha).slice(0, 5)}`,
    x.falta_cent > 0 ? pastillaHoy("aviso", `Faltan ${euros(x.falta_cent)}`) : pastillaHoy("ok", "Pagado"))), "No queda ninguna entrega pendiente.");
  const garantias = tarjetaCochesHoy("En arreglo por garantía", t.garantias.map((x) => filaCocheHoy(x, `${x.cliente} · ${x.aviso}`, pastillaHoy("aviso", `Desde el ${fecha(x.recibido).slice(0, 5)}`))), null);
  const dinero = g ? tarjetaCochesHoy("Dinero pendiente", [
    ...t.por_cobrar.map((x) => filaCocheHoy(x, `${x.cliente} · ${x.factura} · ya entregado`, pastillaHoy("mal", `Debe ${euros(x.falta_cent)}`), { rojo: true })),
    ...t.por_devolver.map((x) => filaCocheHoy(x, `${x.cliente} · operación anulada`, pastillaHoy("aviso", `Devolver ${euros(x.importe_cent)}`)))], null) : null;
  const aLaVenta = g ? null : tarjetaCochesHoy("A la venta", t.a_la_venta.map((x) => filaCocheHoy(x, `${ref(x)} · ${plural(x.dias_en_stock, "día", "días")} en casa`, pastillaHoy("gris", x.precio_cent === null ? "Sin precio" : euros(x.precio_cent)))),
    "No hay ningún coche a la venta.", null, h("button", { type: "button", class: "enlace", onclick: irA("stock") }, "Ver el stock"));
  const visitas = h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Visitas de hoy"), h("button", { type: "button", class: "enlace", onclick: () => { estado.dia = r.dia; muestra("agenda"); } }, "Ver la agenda")),
    filas.length ? h("div", { class: "lista-hoy" }, filas) : h("p", { class: "tenue" }, "Hoy no viene nadie a ver ningún coche."));
  const n = (e) => t.por_estado.find((x) => x.estado === e).n;
  const vencidas = t.senales.filter((x) => x.vencida).length, porCobrar = t.entregas.reduce((a, x) => a + Math.max(0, x.falta_cent), 0);
  const cierranHoy = g ? t.lotes_por_decidir.filter((x) => (x.cierra || "").startsWith(r.dia)).length : 0;
  const kEntregas = kpi("Sin entregar", String(t.entregas.length), porCobrar ? `Faltan ${euros(porCobrar)} por cobrar` : t.entregas.length ? "Todo pagado" : "Ninguno", g ? irA("ventas") : null);
  const kpis = g ? [
    kpi("Metido en el stock", euros(t.stock.coste_cent), `${plural(t.stock.coches, "coche", "coches")} · ${plural(t.stock.dias_medios || 0, "día", "días")} de media`, irA("stock")),
    kpi("Lotes abiertos", String(t.lotes_por_decidir.length), t.lotes_sin_resultado.length ? `${plural(t.lotes_sin_resultado.length, "cerrado", "cerrados")} sin apuntar` : cierranHoy ? plural(cierranHoy, "cierra hoy", "cierran hoy") : "Ninguno cierra hoy", irA("mesa")),
    kEntregas,
    kpi("Cobrado hoy", euros(r.caja.cobrado_cent ?? r.caja.total_cent), "Coches y señales", () => muestra("caja")),
  ] : [
    kpi("A la venta", String(n("a_la_venta")), `${n("preparacion")} en preparación · ${n("en_camino")} en camino`, irA("stock")),
    kpi("Reservados", String(t.senales.length), vencidas ? `${plural(vencidas, "vencido", "vencidos")}` : "Ninguno vencido"),
    kEntregas,
    kpi("Visitas de hoy", String(r.total_citas), plural(r.atendidas, "atendida", "atendidas"), () => { estado.dia = r.dia; muestra("agenda"); }),
  ];
  const orden = !g ? [[visitas, entregas, senales], [aLaVenta, garantias, papeles]]
    : dueno ? [[lotes, parados, anio, visitas], [entregas, senales, dinero, garantias, papeles]]
      : [[papeles, entregas, senales, visitas], [dinero, garantias, lotes, anio, parados]];
  pinta(
    h("div", { class: "cabecera-vista" },
      h("div", {}, h("h1", {}, `${saludo()}, ${estado.yo.nombre.split(" ")[0]}`), h("p", { class: "tenue" }, fechaLarga(r.dia))),
      h("div", { class: "acciones-cabecera" }, h("button", { type: "button", onclick: irA(dueno ? "mesa" : "stock") }, dueno ? "Ir a la mesa de compra" : "Ir al stock"))),
    h("div", { class: "kpis" }, kpis),
    h("div", { class: "hoy" }, h("div", { class: "columna-hoy" }, orden[0]),
      h("aside", {}, orden[1], avisos.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Avisos"), avisos) : null)));
}

// --- Arreglos de la auditoría (K7) ---
// F5: los coches de un cliente en su ficha. Lo ven los tres roles: sin compra ni margen.
function bloqueCochesCliente(c) {
  const lista = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/coches`);
    lista.replaceChildren(r.coches.length ? h("ul", { class: "lista-coches-hoy" }, r.coches.map((x) => filaCocheHoy(x,
      [x.matricula || x.referencia, `${x.que} el ${fecha(x.fecha)}`, euros(x.precio_cent), x.que === "reservado" ? `señal de ${euros(x.senal_cent)}` : null].filter(Boolean).join(" · "),
      x.que === "reservado" ? pastillaHoy("aviso", `Reservado hasta el ${fecha(x.hasta).slice(0, 5)}`)
        : [x.falta_cent > 0 ? pastillaHoy("mal", `Debe ${euros(x.falta_cent)}`) : null, !x.entregado ? pastillaHoy("en", "Sin entregar") : null,
          x.garantia_hasta ? pastillaHoy(x.en_garantia ? "ok" : "gris", `Garantía hasta el ${fecha(x.garantia_hasta)}`) : null])))
      : h("p", { class: "tenue" }, "No ha comprado ni reservado ningún coche aquí."));
  })();
  return h("section", { class: "tarjeta" }, h("h2", {}, "Sus coches"), lista);
}

// F2: el resumen de Informes con lo que mueve una compraventa, en vez de tickets, servicios y ocupación de la agenda.
async function informeCoches(r, rg, filtros, csv) {
  const { ventas, totales: t } = await api("GET", `/api/ventas-coches?desde=${rg.desde}&hasta=${rg.hasta}`);
  const ant = r.anterior.desde === r.anterior.hasta ? `frente al ${fecha(r.anterior.desde)}` : `frente al periodo ${rangoFechas(r.anterior.desde, r.anterior.hasta)}`;
  const cifra = (titulo, valor, detalle) => h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, titulo), h("strong", {}, valor), typeof detalle === "string" ? h("span", { class: "detalle" }, detalle) : detalle);
  const kpis = h("div", { class: "kpis kpis-informe" },
    cifra("Facturado", euros(r.total_cent), variacion(r.variacion_total_pct, ant)),
    cifra("Coches vendidos", String(t.numero), t.numero ? `${euros(Math.round(t.precio_cent / t.numero))} de media` : "En estas fechas"),
    cifra("Lo que han dejado", euros(t.margen_cent), t.numero ? `${euros(t.margen_medio_cent)} por coche, antes de gastos generales` : "Sin ventas"),
    cifra("Días hasta venderlos", t.numero ? String(t.dias_medios) : "—", "De media, desde la compra"));
  const titulo = h("p", { class: "solo-imprimir" }, `${estado.cat.centro.nombre} · Informe ${rangoFechas(r.desde, r.hasta)}`);
  if (!t.numero && r.total_cent === 0) return h("div", {}, filtros, titulo, kpis, h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Nada vendido en estas fechas"), h("span", {}, "Los informes salen de las facturas de los coches y de la caja. Elige otro periodo.")));
  const orden = [...ventas].sort((a, b) => b.margen_cent - a.margen_cent);
  return h("div", { class: "informe" }, filtros, titulo, kpis,
    h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("div", {}, h("h2", {}, r.serie.por === "dia" ? "Facturación por día" : "Facturación por mes"),
      h("span", { class: "tenue" }, `${rangoFechas(r.desde, r.hasta)} · IVA incluido · coches por la fecha de su factura y tickets no anulados`)), csv("dias")), graficaColumnas(r.serie.puntos, r.serie.por)),
    h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Del que más ha dejado al que menos"), h("button", { type: "button", class: "enlace no-imprimir", onclick: () => { estado.cocheId = estado.loteId = null; estado.subCoches = "ventas"; muestra("coches"); } }, "Ver las ventas")),
      ventas.length ? h("ul", { class: "lista-coches-hoy" }, orden.map((v) => filaCocheHoy({ ...v, id: v.coche_id }, `${v.matricula || v.referencia} · vendido el ${fecha(v.fecha).slice(0, 5)} por ${euros(v.precio_cent)} · ${plural(v.dias, "día", "días")} en casa`,
        pastillaHoy(v.margen_cent < 0 ? "mal" : "ok", `${v.margen_cent < 0 ? "Perdió" : "Dejó"} ${euros(Math.abs(v.margen_cent))}`)))) : h("p", { class: "tenue" }, "Ningún coche en estas fechas.")));
}
