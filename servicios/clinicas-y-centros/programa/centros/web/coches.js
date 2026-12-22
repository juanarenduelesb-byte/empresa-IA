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
for (const q of ['#pestanas button[data-vista="coches"]', "#salir"]) document.querySelector(q).addEventListener("click", () => { estado.cocheId = null; }, true);

const SUB_COCHES = [["stock", "Stock", false]];
const PINTA_COCHES = { stock: (barra) => pintaStock(barra) };

async function pintaCoches() {
  if (estado.cocheId) return pintaFichaCoche(estado.cocheId);
  const visibles = SUB_COCHES.filter(([, , soloGestion]) => !soloGestion || esGestion());
  if (!visibles.some(([k]) => k === estado.subCoches)) estado.subCoches = "stock";
  const barra = visibles.length > 1 ? h("div", { class: "pestanas", role: "tablist", "aria-label": "Coches" }, visibles.map(([k, t]) =>
    h("button", { type: "button", role: "tab", class: estado.subCoches === k ? "activa" : "", "aria-selected": String(estado.subCoches === k), onclick: intenta(async () => { estado.subCoches = k; await pintaCoches(); }) }, t))) : null;
  return PINTA_COCHES[estado.subCoches](barra);
}
function abreCoche(id) { estado.cocheId = id; muestra("coches"); window.scrollTo(0, 0); }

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
      h("tbody", {}, r.coches.map((c) => h("tr", { tabindex: 0, onclick: () => abreCoche(c.id), onkeydown: (ev) => { if (ev.key === "Enter") abreCoche(c.id); } },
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
  const c = await api("GET", `/api/coches/${id}`);
  const g = esGestion();
  const recarga = async () => { if (estado.vista === "coches" && estado.cocheId === id) await pintaFichaCoche(id); };
  const vivo = !["vendido", "baja"].includes(c.estado);
  const cabecera = h("div", { class: "cabecera-vista" }, h("div", {},
    h("button", { type: "button", class: "enlace", onclick: () => { estado.cocheId = null; muestra("coches"); } }, "← Coches"),
    h("h1", {}, `${c.marca} ${c.modelo} `, pastillaCoche(c)),
    h("p", { class: "tenue" }, [c.referencia, c.matricula, c.version, c.matriculado ? `del ${c.matriculado.slice(0, 4)}` : null, kms(c.km), c.combustible_texto, c.cambio_texto, c.color].filter(Boolean).join(" · "))),
  h("div", { class: "acciones-cabecera", id: "acciones-coche" }, g && vivo ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => dialogoCambiarCoche(await tablasCoches(), c, recarga)) }, "Cambiar datos") : null));
  const bloques = [bloquePrecio(c, g, vivo, recarga), g ? bloqueResultado(c) : null, bloquePapeles(c, g, vivo, recarga), g ? bloqueCompra(c, vivo, recarga) : null, g ? bloqueGastos(c, recarga) : null, bloqueNotasCoche(c)];
  for (const f of EXTRA_FICHA_COCHE) await f(c, { g, vivo, recarga, cabecera, bloques });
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
    await api("PATCH", `/api/coches/${c.id}`, { ...leeCoche(f), defectos: valor(f, "defectos") || null, notas: valor(f, "notas") || null, uso_propio: f.elements.uso_propio.checked });
    cierraDialogo(); await recarga();
  });
}
