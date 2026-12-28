// Presupuestos para autónomos (perfil `autonomo`, D-057). Usa las utilidades de app.js (h, api, pinta, euros…).
// El titular y administración; el colaborador no entra aquí (la API tampoco le deja).

NOMBRE_PESTANA_SECTOR.autonomo = "Presupuestos";
const PASTILLA_PRES = { borrador: "gris", presentado: "conf", caducado: "aviso", aceptado: "ok", rechazado: "mal", anulado: "mal", sustituido: "gris" };

function pctBp(bp) { return `${(bp / 100).toLocaleString("es-ES", { maximumFractionDigits: 2 })} %`; }
function leePct(texto, nombre) {
  const t = String(texto || "").replace("%", "").trim();
  if (!t) return 0;
  const c = aCent(t);
  if (!Number.isInteger(c) || c < 0 || c > 10000) throw new Error(`${nombre}: escribe un porcentaje de 0 a 100.`);
  return c;
}
function leeCantidad(texto) {
  const n = aMil(texto);
  if (!Number.isInteger(n) || n <= 0) throw new Error("Cantidad: escribe un número (por ejemplo, 2,5).");
  return n;
}
function numCampo(c) { return c === null || c === undefined ? "" : (c / 100).toLocaleString("es-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: false }); }
function milCampo(m) { return m === null || m === undefined ? "" : (m / 1000).toLocaleString("es-ES", { maximumFractionDigits: 3, useGrouping: false }); }
function selectOpciones(nombre, opciones, elegido, vacio, attrs = {}) {
  const pares = Object.entries(opciones).sort((a, b) => (Number.isFinite(Number(a[0])) ? Number(b[0]) - Number(a[0]) : 0));
  return h("select", { name: nombre, ...attrs }, vacio ? h("option", { value: "" }, vacio) : null, pares.map(([v, t]) => h("option", { value: v, selected: String(elegido) === v && elegido !== null && elegido !== undefined }, t)));
}
function pastillaPres(e, texto) { return h("span", { class: `pastilla ${PASTILLA_PRES[e] || "gris"}` }, texto); }

// ---------- lista, tarifas y mis datos ----------
async function pintaPresupuestos() {
  if (!esGestion()) return muestra("agenda");
  if (soloFacturas()) return pintaFacturasSuelto();
  if (estado.presAbierto) return pintaPresupuesto(estado.presAbierto);
  estado.subPres ||= "lista";
  const barra = h("div", { class: "pestanas", role: "tablist", "aria-label": "Presupuestos, tarifas o mis datos" }, [["lista", "Presupuestos"], ...(tieneModulo("gestion") ? [["facturas", "Facturas"], ...(tieneModulo("facturas") ? [["recibidas", "Por revisar"]] : []), ["gastos", "Gastos"], ["cuentas", "Cobros y pagos"]] : []), ["seguimiento", "Seguimiento"], ["como", "Cómo van"], ["tarifas", "Tarifas"], ["datos", "Mis datos"]].map(([clave, texto]) =>
    h("button", { type: "button", role: "tab", class: estado.subPres === clave ? "activa" : "", "aria-selected": String(estado.subPres === clave), onclick: () => { estado.subPres = clave; pintaPresupuestos().catch((e) => avisa(e.message, true)); } }, texto)));
  return { lista: pintaListaPres, facturas: pintaFacturasGestion, recibidas: pintaRecibidas, gastos: pintaGastosGestion, cuentas: pintaCuentasGestion, seguimiento: pintaSeguimiento, como: pintaComoVan, tarifas: pintaTarifas, datos: pintaMisDatos }[estado.subPres](barra);
}

function abrePresupuesto(id) { estado.presAbierto = id; if (document.getElementById("dialogo").open) cierraDialogo(); muestra("presupuestos"); }

async function pintaListaPres(barra) {
  const f = estado.filtroPres || (estado.filtroPres = { estado: "", q: "" });
  const pide = () => api("GET", `/api/presupuestos?estado=${f.estado}&q=${encodeURIComponent(f.q)}`);
  let r = await pide();
  const cuerpo = h("div", {}), chips = h("div", { class: "chips", role: "group", "aria-label": "Filtrar por estado" });
  const recarga = async () => { r = await pide(); if (estado.vista === "presupuestos" && !estado.presAbierto) dibuja(); };
  const dibuja = () => {
    const total = Object.values(r.recuento).reduce((a, b) => a + b, 0);
    chips.replaceChildren(...[["", "Todos", total], ...Object.entries(r.estados).filter(([k]) => k in r.recuento).map(([k, t]) => [k, t, r.recuento[k]])].map(([k, t, n]) =>
      h("button", { type: "button", class: `chip${f.estado === k ? " activa" : ""}`, "aria-pressed": String(f.estado === k), onclick: intenta(async () => { f.estado = k; await recarga(); }) }, `${t} · ${n}`)));
    cuerpo.replaceChildren(...[r.presupuestos.length ? h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-pres" },
      h("thead", {}, h("tr", {}, h("th", {}, "Número"), h("th", {}, "Trabajo"), h("th", {}, "Cliente"), h("th", {}, "Estado"), h("th", {}, "Válido hasta"), h("th", { class: "num" }, "Total con IVA"))),
      h("tbody", {}, r.presupuestos.map((p) => h("tr", { tabindex: 0, onclick: () => abrePresupuesto(p.id), onkeydown: (ev) => { if (ev.key === "Enter" && ev.target === ev.currentTarget) abrePresupuesto(p.id); } },
        h("td", { class: "codigo" }, p.numero ? p.numero + (p.version > 1 ? ` v${p.version}` : "") : "—"), h("td", {}, h("strong", {}, p.titulo)), h("td", {}, p.cliente),
        h("td", {}, pastillaPres(p.estado, p.estado_texto), p.motivo_texto ? h("span", { class: "tenue pequeno" }, ` ${p.motivo_texto}`) : null),
        h("td", {}, ["presentado", "caducado"].includes(p.estado) ? fecha(p.valido_hasta) : "—"), h("td", { class: "num" }, h("strong", {}, euros(p.total_cent)))))))))
      : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, f.q || f.estado ? "Ningún presupuesto con ese filtro" : "Todavía no hay presupuestos"),
        h("span", {}, f.q || f.estado ? "Prueba con otro estado o con menos letras." : "Elige un cliente, añade líneas de tus tarifas y preséntalo."),
        f.q || f.estado ? null : h("button", { type: "button", onclick: () => dialogoNuevoPres(null) }, "Nuevo presupuesto")),
    r.presupuestos.length >= 500 ? h("p", { class: "tenue pequeno" }, "Salen los 500 últimos. Busca por número, trabajo o cliente para llegar a los demás.") : null].filter(Boolean));
  };
  dibuja();
  let espera = null;
  const buscador = h("input", { type: "search", value: f.q, placeholder: "Buscar por número, trabajo o cliente", "aria-label": "Buscar presupuestos", oninput: (ev) => { clearTimeout(espera); espera = setTimeout(() => { f.q = ev.target.value; recarga().catch((e) => avisa(e.message, true)); }, 250); } });
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Presupuestos"), h("p", { class: "tenue" }, "Los que preparas, los que esperan respuesta y cómo acabaron.")),
    h("div", { class: "acciones-cabecera" }, h("button", { type: "button", onclick: () => dialogoNuevoPres(null) }, "Nuevo presupuesto"))),
  barra, h("div", { class: "filtros-obras" }, chips, buscador), cuerpo);
}

function dialogoNuevoPres(cliente) {
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, "Nuevo presupuesto"),
    cliente ? h("p", {}, `Cliente: ${cliente.nombre}`) : selectorCliente(null),
    h("label", {}, "Para qué es", h("input", { name: "titulo", required: true, maxlength: 120, autocomplete: "off", placeholder: "Por ejemplo: cambiar el cuadro eléctrico" })),
    h("label", {}, "Dónde (si hace falta)", h("input", { name: "lugar", maxlength: 200, autocomplete: "off", placeholder: "Dirección del trabajo" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Empezar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const id = cliente ? cliente.id : Number(valor(form, "cliente_id"));
    if (!id) throw new Error("Elige el cliente o pulsa «Cliente nuevo» con su nombre escrito.");
    const r = await api("POST", "/api/presupuestos", { cliente_id: id, titulo: valor(form, "titulo"), lugar: valor(form, "lugar") || null });
    abrePresupuesto(r.id);
  }));
  abreDialogo(form);
  (cliente ? form.elements.titulo : form.querySelector("input:not([type=hidden])")).focus();
}

async function pintaMisDatos(barra) {
  const va = pantalla.va;
  const c = estado.cat.centro;
  const form = h("form", { class: "tarjeta form-mis-datos" }, h("h2", {}, "Lo que sale en la cabecera"),
    h("div", { class: "fila" }, h("label", {}, "Nombre o empresa", h("input", { name: "nombre", required: true, maxlength: 120, value: c.nombre || "" })), h("label", {}, "NIF", h("input", { name: "nif", required: true, maxlength: 20, value: c.nif || "" }))),
    h("div", { class: "fila" }, h("label", {}, "Dirección", h("input", { name: "direccion", required: true, maxlength: 300, value: c.direccion || "" })), h("label", {}, "Teléfono", h("input", { name: "telefono", required: true, maxlength: 30, inputmode: "tel", value: c.telefono || "" }))),
    h("p", { class: "tenue pequeno" }, "La ley pide tu nombre, tu dirección completa y tu teléfono antes de que un particular contrate (RDLeg 1/2007, art. 60.2.b). Los presupuestos ya presentados no cambian."),
    h("div", { class: "acciones" }, h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("PUT", "/api/mis-datos", Object.fromEntries(["nombre", "nif", "direccion", "telefono"].map((k) => [k, valor(form, k)])));
    await cargaCatalogo();
    avisa("Guardado. Sale en los próximos presupuestos.");
  }));
  const marco = h("div", { class: "marco-logo" });
  const ponLogo = (src) => marco.replaceChildren(src ? h("img", { src, alt: "Tu logo" }) : h("span", { class: "tenue" }, "Sin logo: sale tu nombre"));
  ponLogo((await api("GET", "/api/mis-datos/logo")).logo);
  const archivo = h("input", { type: "file", accept: "image/png,image/jpeg,image/webp,image/svg+xml", hidden: true, onchange: intenta(async (ev) => {
    const f0 = ev.target.files[0]; ev.target.value = "";
    if (!f0) return;
    ponLogo((await api("PUT", "/api/mis-datos/logo", { jpeg_base64: await logoEnJpeg(f0) })).logo);
    avisa("Logo guardado. Sale en el documento y en el PDF.");
  }) });
  const logo = h("section", { class: "tarjeta" }, h("h2", {}, "Tu logo"), marco, archivo,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(async () => { ponLogo((await api("PUT", "/api/mis-datos/logo", { jpeg_base64: null })).logo); avisa("Logo quitado."); }) }, "Quitar"), h("button", { type: "button", class: "secundario", onclick: () => archivo.click() }, "Elegir imagen")));
  if (va !== pantalla.va) return;
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Mis datos"), h("p", { class: "tenue" }, "Tu nombre, tu NIF, cómo encontrarte y tu logo."))), barra, h("div", { class: "columnas-datos" }, form, logo));
}

// El logo se pasa aquí a JPEG sobre blanco y a un tamaño razonable: el PDF lo mete tal cual.
async function logoEnJpeg(archivo) {
  const url = URL.createObjectURL(archivo);
  try {
    const img = new Image();
    await new Promise((bien, mal) => { img.onload = bien; img.onerror = () => mal(new Error("Esa imagen no se puede leer. Prueba con un PNG o un JPG.")); img.src = url; });
    const w0 = img.naturalWidth || 600, h0 = img.naturalHeight || 300;  // un SVG puede no decir su tamaño
    const k = Math.min(1, 1000 / Math.max(w0, h0));
    const lienzo = h("canvas", { width: Math.max(1, Math.round(w0 * k)), height: Math.max(1, Math.round(h0 * k)) });
    const ctx = lienzo.getContext("2d");
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, lienzo.width, lienzo.height); ctx.drawImage(img, 0, 0, lienzo.width, lienzo.height);
    return lienzo.toDataURL("image/jpeg", 0.9).split(",")[1];
  } finally { URL.revokeObjectURL(url); }
}

async function pintaTarifas(barra) {
  const f = estado.filtroTarifas || (estado.filtroTarifas = { q: "", bajas: false });
  const pide = () => api("GET", `/api/partidas?q=${encodeURIComponent(f.q)}&bajas=${f.bajas}`);
  let r = await pide();
  const cuerpo = h("div", {});
  const recarga = async () => { r = await pide(); if (estado.vista === "presupuestos" && estado.subPres === "tarifas") dibuja(); };
  const dibuja = () => {
    const grupos = [];
    for (const p of r.partidas) { const g = grupos.find((x) => x.cap === p.capitulo); if (g) g.lista.push(p); else grupos.push({ cap: p.capitulo, lista: [p] }); }
    cuerpo.replaceChildren(r.partidas.length ? h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-tarifas" },
      h("thead", {}, h("tr", {}, h("th", {}, "Código"), h("th", {}, "Servicio"), h("th", {}, "Unidad"), h("th", { class: "num" }, "Precio sin IVA"))),
      grupos.map((g) => h("tbody", {}, h("tr", { class: "fila-capitulo" }, h("th", { colspan: 4, scope: "colgroup" }, g.cap || "Sin grupo")), g.lista.map((p) =>
        h("tr", { tabindex: 0, class: p.activa ? null : "de-baja", onclick: () => dialogoTarifaPropia(p, r, recarga), onkeydown: (ev) => { if (ev.key === "Enter" && ev.target === ev.currentTarget) dialogoTarifaPropia(p, r, recarga); } },
          h("td", { class: "codigo" }, p.codigo), h("td", {}, p.descripcion, p.activa ? null : h("span", { class: "pastilla gris" }, "De baja"), p.precio_ejemplo ? h("span", { class: "pastilla gris", title: "Precio inventado: pon el tuyo" }, "Ejemplo") : null),
          h("td", {}, p.unidad), h("td", { class: "num" }, h("strong", {}, euros(p.precio_cent)))))))))) 
      : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, f.q ? "Nada con esas letras" : "Todavía no tienes tarifas"),
        h("span", {}, "Pon lo que más haces con su precio sin IVA. Al presupuestar solo tendrás que elegirlo."), h("button", { type: "button", onclick: () => dialogoTarifaPropia(null, r, recarga) }, "Nueva tarifa")));
  };
  dibuja();
  let espera = null;
  const buscador = h("input", { type: "search", value: f.q, placeholder: "Buscar en tus tarifas", "aria-label": "Buscar tarifas", oninput: (ev) => { clearTimeout(espera); espera = setTimeout(() => { f.q = ev.target.value; recarga().catch((e) => avisa(e.message, true)); }, 250); } });
  const descarga = h("button", { type: "button", class: "secundario", onclick: intenta(() => descargaProtegida("/api/partidas.csv", "tarifas.csv")) }, "Descargar (CSV)");
  const importa = esDireccion() ? h("button", { type: "button", class: "secundario", onclick: () => { estado.pestanaGestion = "importar"; muestra("gestion"); } }, "Importar") : null;
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Tarifas"), h("p", { class: "tenue" }, "Lo que haces y a cuánto, sin IVA. Cambiar un precio aquí no cambia los presupuestos hechos.")),
    h("div", { class: "acciones-cabecera" }, importa, descarga, h("button", { type: "button", onclick: () => dialogoTarifaPropia(null, r, recarga) }, "Nueva tarifa"))),
  barra, h("div", { class: "filtros-obras" }, buscador, interruptor("Ver las de baja", f.bajas, intenta(async (ev) => { f.bajas = ev.target.checked; await recarga(); }))), cuerpo);
}

async function descargaProtegida(ruta, nombre) {
  const resp = await fetch(ruta, { headers: { Authorization: "Bearer " + estado.token } });
  if (!resp.ok) { let d = null; try { d = await resp.json(); } catch { /* sin detalle */ } throw new Error((d && d.detalle) || "No se ha podido descargar."); }
  const url = URL.createObjectURL(await resp.blob());
  const a = h("a", { href: url, download: nombre }); document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

function dialogoTarifaPropia(p, r, alGuardar) {
  const x = p || {};
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, p ? `Tarifa ${x.codigo}` : "Nueva tarifa"),
    h("label", {}, "Qué haces", h("textarea", { name: "descripcion", required: true, rows: 2, maxlength: 500, placeholder: "Por ejemplo: instalar punto de luz con mecanismo" }, x.descripcion || "")),
    h("div", { class: "fila" }, h("label", {}, "Precio sin IVA", h("input", { name: "precio", required: true, inputmode: "decimal", autocomplete: "off", value: numCampo(x.precio_cent), placeholder: "0,00" })),
      h("label", {}, "Unidad", h("input", { name: "unidad", required: true, maxlength: 10, value: x.unidad || "ud", list: "unidades-pres" })),
      h("label", {}, "Grupo", h("input", { name: "capitulo", maxlength: 60, value: x.capitulo || "", list: "grupos-pres", placeholder: "Por ejemplo: Electricidad" }))),
    h("datalist", { id: "unidades-pres" }, r.unidades.map((u) => h("option", { value: u }))), h("datalist", { id: "grupos-pres" }, r.capitulos.map((c) => h("option", { value: c.capitulo }))),
    h("div", { class: "acciones" },
      p ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await api("PATCH", `/api/partidas/${x.id}`, { activa: !x.activa }); cierraDialogo(); avisa(x.activa ? "Dada de baja: ya no sale al presupuestar." : "De alta otra vez."); await alGuardar(); }) }, x.activa ? "Dar de baja" : "Dar de alta") : null,
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const precio = aCent(valor(form, "precio"));
    if (!Number.isInteger(precio) || precio < 0) throw new Error("Precio: escribe un importe (por ejemplo, 45,00).");
    const datos = { descripcion: valor(form, "descripcion"), unidad: valor(form, "unidad"), capitulo: valor(form, "capitulo") || null, precio_cent: precio };
    if (p && precio !== p.precio_cent) for (const k of ["mano_obra_cent", "material_cent", "maquinaria_cent", "subcontrata_cent"]) datos[k] = null;
    if (p) await api("PATCH", `/api/partidas/${x.id}`, { ...datos, huella_vista: x.huella }); else await api("POST", "/api/partidas", datos);
    cierraDialogo(); avisa("Tarifa guardada."); await alGuardar();
  }));
  abreDialogo(form);
  form.elements.descripcion.focus();
}

// ---------- un presupuesto ----------
async function pintaPresupuesto(id) {
  const [v, t, facturas] = await Promise.all([api("GET", `/api/presupuestos/${id}`), api("GET", "/api/partidas"), tieneModulo("gestion") ? api("GET", `/api/facturas-gestion?pres_id=${id}`) : null]);
  estado.facturasPres = facturas;  // GT1: solo en Gestión
  dibujaPresupuesto(v, t.partidas);
}

function dibujaPresupuesto(v, tarifas) {
  if (estado.vista !== "presupuestos" || estado.presAbierto !== v.id) return;
  const repinta = (r) => dibujaPresupuesto(r, tarifas);
  const vistos = (datos) => Object.fromEntries(Object.keys(datos).map((k) => [k, v[k]]));
  const guarda = intenta(async (datos) => {
    const ruta = `/api/presupuestos/${v.id}`;
    try { return repinta(await api("PATCH", ruta, { ...datos, vistos: vistos(datos) })); } catch (e) {
      if (!e.cambiado) throw e;
      if (!("condiciones" in datos)) { await pintaPresupuesto(v.id); throw e; }
      // Un texto largo no se pierde: se enseñan los dos y decide quien lo ha escrito.
      const ahora = await api("GET", ruta);
      const mio = await confirma("Otra persona ha cambiado las condiciones", [`Ahora dicen: «${ahora.condiciones || "nada"}»`, `Tú has escrito: «${datos.condiciones || "nada"}»`, "Si vuelves, se quedan las suyas."], "Poner las mías");
      repinta(mio ? await api("PATCH", ruta, { ...datos, vistos: { condiciones: ahora.condiciones } }) : ahora);
    }
  });
  const u = v.versiones[0];
  const abierto = v.editable;
  // La primera acción es la que toca: presentar lo que ha cambiado o ver lo presentado.
  const puedePresentar = abierto && (!u || v.sin_presentar || v.estado !== "presentado");
  const presentar = intenta(async () => {
    let r;
    try { r = await api("POST", `/api/presupuestos/${v.id}/presentar`, { huella_vista: v.huella }); } catch (e) { if (e.cambiado) await pintaPresupuesto(v.id); throw e; }
    avisa(u ? `Versión ${r.versiones[0].version} presentada. La anterior se conserva.` : `Presentado como ${r.numero}.`);
    repinta(r); verVersionPres(r.version_id);
  });
  const acciones = h("div", { class: "acciones-cabecera" },
    h("button", { type: "button", class: "secundario", onclick: () => dialogoMasPres(v, repinta) }, "Más…"),
    u ? h("button", { type: "button", class: puedePresentar ? "secundario" : null, onclick: intenta(() => verVersionPres(u.id)) }, "Ver el documento") : null,
    puedePresentar ? h("button", { type: "button", disabled: v.falta.length > 0, title: v.falta.length ? "Antes, lo que falta" : null, onclick: presentar }, u ? "Presentar otra versión" : "Presentar") : null);
  const filas = v.lineas.map((l) => h("tr", { tabindex: 0, class: l.opcional ? "linea-opcional" : null, onclick: () => abierto && dialogoLineaPres(v, l, repinta), onkeydown: (ev) => { if (ev.key === "Enter" && ev.target === ev.currentTarget && abierto) dialogoLineaPres(v, l, repinta); } },
    h("td", {}, h("strong", {}, l.descripcion), h("div", { class: "etiquetas-linea" },
      l.opcional ? h("span", { class: "pastilla conf" }, "Opcional") : null, l.descuento_bp ? h("span", { class: "pastilla gris" }, `−${pctBp(l.descuento_bp)}`) : null,
      l.iva_propio ? h("span", { class: "pastilla gris" }, l.iva_bp ? `IVA ${pctBp(l.iva_bp)}` : "Sin IVA") : null,
      l.falta ? h("span", { class: "pastilla mal" }, l.falta) : null, l.por_revisar && !l.falta ? h("span", { class: "pastilla aviso" }, "Por revisar") : null,
      abierto && l.tarifa_cent !== null && l.tarifa_cent !== l.precio_cent && l.precio_cent !== null ? h("span", { class: "tenue pequeno" }, `tu tarifa: ${euros(l.tarifa_cent)}`) : null),
      l.por_revisar ? h("p", { class: "tenue pequeno" }, l.por_revisar) : null),
    h("td", { class: "num" }, l.cantidad_mil === null ? "—" : `${numMil(l.cantidad_mil)} ${l.unidad}`), h("td", { class: "num" }, l.precio_cent === null ? "—" : euros(l.precio_cent)), h("td", { class: "num" }, h("strong", {}, l.falta ? "—" : euros(l.importe_cent)))));
  const lineas = h("section", { class: "tarjeta" }, h("h2", {}, "Líneas"),
    v.lineas.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-lineas-pres" }, h("thead", {}, h("tr", {}, h("th", {}, "Trabajo"), h("th", { class: "num" }, "Cantidad"), h("th", { class: "num" }, "Precio sin IVA"), h("th", { class: "num" }, "Importe"))), h("tbody", {}, filas)))
      : h("p", { class: "tenue" }, "Todavía no hay ninguna. Busca abajo en tus tarifas o escríbela a mano."),
    abierto ? buscadorTarifas(v, tarifas, repinta) : null,
    abierto && v.con_ia ? h("button", { type: "button", class: "enlace", onclick: () => dialogoDescribirPres(v, repinta) }, "Describir el trabajo y que se prepare el borrador") : null);
  const t = v.totales;
  const cuentas = h("section", { class: "tarjeta" }, h("h2", {}, "Total"), h("dl", { class: "totales-factura totales-pres" },
    t.descuento_cent ? [h("dt", {}, "Suma"), h("dd", {}, euros(t.suma_cent)), h("dt", {}, `Descuento ${pctBp(v.descuento_bp)}`), h("dd", {}, "−" + euros(t.descuento_cent))] : null,
    t.por_tipo.map((x) => [h("dt", {}, x.iva_bp ? `Base al ${pctBp(x.iva_bp)}` : "Base sin IVA"), h("dd", {}, euros(x.base_cent)), x.iva_bp ? [h("dt", {}, `IVA ${pctBp(x.iva_bp)}`), h("dd", {}, euros(x.cuota_cent))] : null]),
    h("dt", { class: "total" }, v.cada ? `Total con IVA, ${v.opciones.cada[v.cada]}` : "Total con IVA"), h("dd", { class: "total" }, euros(t.total_cent)),
    v.retencion_bp ? [h("dt", {}, `Retención IRPF ${pctBp(v.retencion_bp)}`), h("dd", {}, "−" + euros(t.retencion_cent)), h("dt", {}, "Te pagarán"), h("dd", {}, euros(t.a_cobrar_cent))] : null,
    v.opcionales_cent ? [h("dt", { class: "tenue" }, "Opcionales, sin IVA"), h("dd", { class: "tenue" }, euros(v.opcionales_cent))] : null));
  const sel = (nombre, texto, control) => h("label", {}, texto, control);
  const condiciones = h("textarea", { rows: 4, maxlength: 2000, disabled: !abierto, placeholder: v.cada ? "Cuánto dura, cómo se deja, forma de pago…" : "Plazo, forma de pago, qué no está incluido…", onchange: (ev) => guarda({ condiciones: ev.target.value || null }) }, v.condiciones || "");
  const motivo = h("input", { maxlength: 300, value: v.sin_iva_motivo || "", disabled: !abierto, placeholder: "Por ejemplo: exento, art. 20 de la Ley del IVA", onchange: (ev) => guarda({ sin_iva_motivo: ev.target.value || null }) });
  const opciones = h("section", { class: "tarjeta opciones-pres" }, h("h2", {}, "Cómo se presenta"),
    sel("contrato", "Quién contrata y dónde firma", selectOpciones("contrato", v.opciones.contrato, v.contrato, "Elige…", { disabled: !abierto, onchange: (ev) => { if (ev.target.value) guarda({ contrato: ev.target.value }); } })),
    h("p", { class: "tenue pequeno" }, "Consumidor es quien contrata para algo ajeno a un negocio: un particular, y también una comunidad de vecinos o una asociación (RDLeg 1/2007, art. 3.1)."),
    ["fuera", "visita", "distancia"].includes(v.contrato) ? h("p", { class: "tenue pequeno" }, `El documento le cuenta que tiene ${v.contrato === "visita" ? 30 : 14} días para echarse atrás y lleva el formulario (RDLeg 1/2007, arts. 97 y 102).`) : null,
    h("div", { class: "fila" },
      sel("iva_bp", "IVA", selectOpciones("iva_bp", v.opciones.iva, v.iva_bp, null, { disabled: !abierto, onchange: (ev) => guarda({ iva_bp: Number(ev.target.value) }) })),
      sel("descuento", "Descuento (%)", h("input", { inputmode: "decimal", value: v.descuento_bp ? numCampo(v.descuento_bp).replace(/,00$/, "") : "", placeholder: "0", disabled: !abierto, onchange: intenta(async (ev) => { await guarda({ descuento_bp: leePct(ev.target.value, "Descuento") }); }) }))),
    v.lineas.some((l) => l.iva_bp === 0) || v.iva_bp === 0 ? h("label", {}, "Por qué va sin IVA", motivo) : null,
    h("div", { class: "fila" },
      sel("retencion_bp", "Retención de IRPF", selectOpciones("retencion_bp", v.opciones.retencion, v.retencion_bp, null, { disabled: !abierto, onchange: (ev) => guarda({ retencion_bp: Number(ev.target.value) }) })),
      sel("validez", "Válido (días)", h("input", { type: "number", min: 1, max: 365, value: v.validez_dias, disabled: !abierto, onchange: (ev) => guarda({ validez_dias: Number(ev.target.value) }) }))),
    tieneModulo("gestion") ? sel("cada", "Se cobra", selectOpciones("cada", { "": "Una vez", ...Object.fromEntries(Object.entries(v.opciones.cada).map(([k, t]) => [k, t[0].toUpperCase() + t.slice(1)])) }, v.cada || "", null, { disabled: !abierto, onchange: (ev) => guarda({ cada: ev.target.value || null }) })) : null,
    v.cada ? h("p", { class: "tenue pequeno" }, "El precio es el de cada vez. Cuando lo acepte, dirás desde qué día, y las facturas saldrán preparadas para que las apruebes.") : null,
    v.aviso_retencion ? h("p", { class: "alerta suave" }, "Un particular no te retiene IRPF. Lo hacen las empresas, los profesionales y también las comunidades de propietarios (RD 439/2007, art. 76.1). Si es un particular, quita la retención.") : null,
    v.aviso_validez ? h("p", { class: "tenue pequeno" }, "Si es para reparar un aparato de uso doméstico, el mínimo son 30 días (RD 58/1988, art. 3.1).") : null,
    h("label", {}, "Condiciones", condiciones),
    !v.numero && v.condiciones ? h("p", { class: "tenue pequeno" }, "Un presupuesto nuevo empieza con las condiciones del anterior: mira que no digan nada de otro cliente.") : null,
    h("p", { class: "tenue pequeno" }, "El IVA y la retención los eliges tú: el programa no comprueba si corresponden. Confírmalo con tu asesor."));
  const falta = abierto && v.falta.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Antes de presentarlo"), h("ul", { class: "efectos" }, v.falta.map((x) => h("li", {}, x)))) : null;
  const versiones = v.versiones.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Presentado"), h("ul", { class: "lista-versiones" }, v.versiones.map((x, i) => h("li", {},
    h("button", { type: "button", class: "enlace", onclick: intenta(() => verVersionPres(x.id)) }, `Versión ${x.version}`), h("span", { class: "tenue pequeno" }, ` ${fecha(x.presentado_en.slice(0, 10))} · ${euros(x.total_cent)} `), pastillaPres(x.estado_visible, x.estado_texto),
    v.versiones[i + 1] ? h("button", { type: "button", class: "enlace pequeno", onclick: intenta(() => dialogoCambiosPres(x, v.versiones[i + 1])) }, "Qué cambió") : null)))) : null;
  const contactos = u ? h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Seguimiento"), h("button", { type: "button", class: "enlace", onclick: () => dialogoNotaPres(u.id, repinta) }, "Apuntar una nota")),
    v.contactos.length ? h("ul", { class: "lista-versiones" }, v.contactos.map((c) => h("li", {}, h("strong", {}, c.tipo_texto + (c.medio_texto ? ` · ${c.medio_texto}` : "")), h("span", { class: "tenue pequeno" }, `${fechaHora(c.momento)} · ${c.persona}${v.versiones.length > 1 ? ` · versión ${c.version}` : ""}`), c.texto ? h("p", { class: "texto-contacto" }, c.texto) : null))) : h("p", { class: "tenue" }, "Todavía no consta que se lo hayas mandado."),
    v.estado === "presentado" ? h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoMandarPres(u.id, v.contactos.some((c) => c.tipo === "envio") ? "recordatorio" : "envio", () => pintaPresupuesto(v.id))) }, v.contactos.some((c) => c.tipo === "envio") ? "Recordárselo" : "Enviar")) : null) : null;
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("button", { type: "button", class: "enlace", onclick: () => { estado.presAbierto = null; muestra("presupuestos"); } }, "← Presupuestos"),
    h("h1", {}, v.titulo), h("p", { class: "tenue" }, `${v.numero || "Borrador sin número"} · `, h("button", { type: "button", class: "enlace", onclick: () => abreFicha(v.cliente_id) }, v.cliente.nombre), v.lugar ? ` · ${v.lugar} ` : " ", pastillaPres(v.estado, v.estado_texto))), acciones),
  v.sin_presentar ? h("p", { class: "alerta" }, "Has cambiado cosas que el cliente todavía no ha visto. Preséntalo otra vez para que valgan.") : null,
  h("div", { class: "hoy" }, h("div", { class: "columna-hoy" }, lineas, falta, versiones, estado.facturasPres ? bloqueFacturasPres(v, estado.facturasPres) : null, contactos), h("aside", {}, cuentas, opciones)));
}

function buscadorTarifas(v, tarifas, repinta) {
  const lista = h("div", { class: "resultados" });
  const anade = (datos) => intenta(async () => { const r = await api("POST", `/api/presupuestos/${v.id}/lineas`, datos); repinta(r); if (r.lineas.length) dialogoLineaPres(r, r.lineas[r.lineas.length - 1], repinta, true); });
  const limpiaTexto = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const busca = () => {
    const trozos = limpiaTexto(campo.value).split(/\s+/).filter(Boolean);
    if (!trozos.length) return lista.replaceChildren();
    const salen = tarifas.filter((p) => { const t = limpiaTexto(`${p.codigo} ${p.capitulo || ""} ${p.descripcion}`); return trozos.every((x) => t.includes(x)); }).slice(0, 8);
    lista.replaceChildren(...salen.map((p) => h("button", { type: "button", onclick: anade({ partida_id: p.id }) }, h("span", {}, p.descripcion), h("span", { class: "tenue" }, ` · ${euros(p.precio_cent)}/${p.unidad}`))),
      h("button", { type: "button", onclick: anade({ descripcion: campo.value.trim() }) }, `Escribir a mano: «${campo.value.trim()}»`));
  };
  const campo = h("input", { type: "search", placeholder: tarifas.length ? "Busca en tus tarifas o escribe el trabajo" : "Escribe el trabajo (todavía no tienes tarifas)", "aria-label": "Añadir una línea", maxlength: 500, id: "anadir-linea-pres", autocomplete: "off", oninput: busca,
    onkeydown: (ev) => { if (ev.key === "Enter" && lista.firstElementChild) { ev.preventDefault(); lista.firstElementChild.click(); } } });
  return h("div", { class: "anadir-linea" }, h("label", {}, "Añadir una línea", campo), lista);
}

// B4: solo sale si el programa tiene un redactor (hoy, ninguno). Los precios los pone la tarifa, no el modelo.
function dialogoDescribirPres(v, repinta) {
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, "Describe el trabajo"), h("p", { class: "tenue" }, "Cuéntalo como se lo contarías a un compañero, con las cantidades. Se añaden líneas para que las revises: los precios salen de tus tarifas y lo que no esté en ellas queda sin precio."),
    h("label", {}, "Qué hay que hacer", h("textarea", { name: "texto", rows: 7, required: true, minlength: 10, maxlength: 4000, placeholder: "Por ejemplo: poner 6 enchufes en la cocina, uno de 25 A para el horno, y 12 metros de línea nueva" })),
    h("p", { class: "tenue pequeno" }, "No escribas datos del cliente: aquí no hacen falta."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Preparar el borrador")));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); const r = await api("POST", `/api/presupuestos/${v.id}/describir`, { texto: valor(form, "texto") }); cierraDialogo(); repinta(r); avisa(`${plural(r.propuesta.con_tarifa, "línea", "líneas")} con tu tarifa${r.propuesta.sin_tarifa ? ` y ${r.propuesta.sin_tarifa} sin precio` : ""}. Revísalas una a una.`); }));
  abreDialogo(form);
  form.elements.texto.focus();
}

function dialogoLineaPres(v, l, repinta, nueva = false) {
  const ivas = { ...v.opciones.iva };
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, nueva ? "Cuánto" : "Línea"),
    l.por_revisar ? h("p", { class: "alerta" }, l.por_revisar) : null,
    h("label", {}, "Trabajo", h("textarea", { name: "descripcion", rows: 2, required: true, maxlength: 500 }, l.descripcion)),
    h("div", { class: "fila" }, h("label", {}, "Cantidad", h("input", { name: "cantidad", inputmode: "decimal", autocomplete: "off", value: milCampo(l.cantidad_mil) })), h("label", {}, "Unidad", h("input", { name: "unidad", required: true, maxlength: 10, value: l.unidad, list: "unidades-linea" })),
      h("label", {}, "Precio sin IVA", h("input", { name: "precio", inputmode: "decimal", autocomplete: "off", value: numCampo(l.precio_cent) }))),
    h("datalist", { id: "unidades-linea" }, v.opciones.unidades.map((u) => h("option", { value: u }))),
    h("div", { class: "fila" }, h("label", {}, "Descuento (%)", h("input", { name: "descuento", inputmode: "decimal", autocomplete: "off", value: l.descuento_bp ? numCampo(l.descuento_bp).replace(/,00$/, "") : "", placeholder: "0" })),
      h("label", {}, "IVA de esta línea", selectOpciones("iva", ivas, l.iva_propio ? l.iva_bp : null, `El del presupuesto (${v.opciones.iva[String(v.iva_bp)]})`))),
    h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "opcional", checked: l.opcional }), "Opcional: no suma en el total y el cliente la elige al aceptar"),
    h("div", { class: "acciones" },
      nueva ? null : ["arriba", "abajo"].map((d) => h("button", { type: "button", class: "secundario", onclick: intenta(async () => { const r = await api("PATCH", `/api/presupuestos/lineas/${l.id}`, { mover: d }); repinta(r); cierraDialogo(); }) }, d === "arriba" ? "Subir" : "Bajar")),
      h("button", { type: "button", class: "secundario", onclick: intenta(async () => { const r = await api("DELETE", `/api/presupuestos/lineas/${l.id}?huella_vista=${l.huella}`); repinta(r); cierraDialogo(); avisa("Línea quitada."); }) }, "Quitar"),
      h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const cantidad = valor(form, "cantidad") ? leeCantidad(valor(form, "cantidad")) : null;
    const precio = valor(form, "precio") ? aCent(valor(form, "precio")) : null;
    if (precio !== null && (!Number.isInteger(precio) || precio < 0)) throw new Error("Precio: escribe un importe (por ejemplo, 45,00).");
    const r = await api("PATCH", `/api/presupuestos/lineas/${l.id}`, { descripcion: valor(form, "descripcion"), unidad: valor(form, "unidad"), cantidad_mil: cantidad, precio_cent: precio, descuento_bp: leePct(valor(form, "descuento"), "Descuento"), iva_bp: valor(form, "iva") === "" ? null : Number(valor(form, "iva")), opcional: form.elements.opcional.checked, huella_vista: l.huella });
    cierraDialogo(); repinta(r);
    const otro = document.getElementById("anadir-linea-pres"); if (nueva && otro) otro.focus();
  }));
  abreDialogo(form);
  form.elements.cantidad.focus(); form.elements.cantidad.select();
}

function dialogoMasPres(v, repinta) {
  const u = v.versiones[0];
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, v.numero || "Borrador"),
    v.editable ? [h("label", {}, "Para qué es", h("input", { name: "titulo", required: true, maxlength: 120, value: v.titulo })), h("label", {}, "Dónde", h("input", { name: "lugar", maxlength: 200, value: v.lugar || "" }))] : h("p", { class: "tenue" }, "Está aceptado: no se cambia. Si hay más trabajo, repítelo y presenta otro."),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => dialogoRepetirPres(v) }, "Repetir"),
      u && u.estado === "presentado" ? h("button", { type: "button", class: "secundario", onclick: () => dialogoPerdidoPres(v, u, repinta) }, "Se ha perdido") : null,
      v.estado === "aceptado" ? h("button", { type: "button", class: "secundario", onclick: () => dialogoAnularPres(v, u) }, "Al final no se hace") : null,
      v.numero ? null : h("button", { type: "button", class: "secundario", onclick: intenta(async () => { if (!await confirma("¿Descartar este borrador?", ["Se borra con sus líneas. No se puede recuperar."], "Descartar", true)) return; await api("DELETE", `/api/presupuestos/${v.id}`); cierraDialogo(); estado.presAbierto = null; avisa("Borrador descartado."); muestra("presupuestos"); }) }, "Descartar"),
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"), v.editable ? h("button", { type: "submit" }, "Guardar") : null));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); const r = await api("PATCH", `/api/presupuestos/${v.id}`, { titulo: valor(form, "titulo"), lugar: valor(form, "lugar") || null, vistos: { titulo: v.titulo, lugar: v.lugar } }); cierraDialogo(); repinta(r); }));
  abreDialogo(form);
}

function dialogoRepetirPres(v) {
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, "Repetir el presupuesto"), h("p", { class: "tenue" }, "Hace otro borrador con las mismas líneas, a los precios de hoy de tus tarifas."),
    selectorCliente(v.cliente), h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Repetir")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", `/api/presupuestos/${v.id}/repetir`, { cliente_id: Number(valor(form, "cliente_id")) });
    abrePresupuesto(r.id);
    avisa(r.precios_cambiados.length ? `Copiado. ${plural(r.precios_cambiados.length, "precio ha cambiado", "precios han cambiado")} desde entonces: ${r.precios_cambiados.slice(0, 2).map((x) => `${x.descripcion} (${euros(x.antes_cent)} → ${euros(x.ahora_cent)})`).join("; ")}.` : "Copiado con los mismos precios.");
  }));
  abreDialogo(form);
}

function dialogoPerdidoPres(v, version, repinta) {
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, "¿Por qué se ha perdido?"), h("p", { class: "tenue" }, "Apuntarlo sirve para ver si pierdes por precio, por plazo o por no insistir."),
    h("div", { class: "opciones-motivo" }, Object.entries(v.opciones.motivos).map(([k, t], i) => h("label", { class: "casilla" }, h("input", { type: "radio", name: "motivo", value: k, required: i === 0 }), t))),
    h("label", {}, "Nota (si quieres)", h("input", { name: "nota", maxlength: 300, autocomplete: "off" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); const r = await api("POST", `/api/presupuestos/versiones/${version.id}/perdido`, { motivo: form.elements.motivo.value, nota: valor(form, "nota") || null }); cierraDialogo(); avisa("Apuntado como perdido."); repinta(r); }));
  abreDialogo(form);
}

// Lo aceptado no cambia: se apunta aparte que ya no se hace, por su derecho a desistir o de acuerdo.
function dialogoAnularPres(v, version) {
  const conPlazo = ["fuera", "visita", "distancia"].includes(v.contrato), desde = version.decidido_en.slice(0, 10);
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, "Al final no se hace"),
    h("p", { class: "tenue" }, "Lo que firmó se conserva como está. Deja de contar como aceptado y no se puede deshacer."),
    h("div", { class: "opciones-motivo" },
      conPlazo ? h("label", { class: "casilla" }, h("input", { type: "radio", name: "motivo", value: "desistimiento", required: true }), `El cliente se ha echado atrás dentro de sus ${v.contrato === "visita" ? 30 : 14} días`) : null,
      h("label", { class: "casilla" }, h("input", { type: "radio", name: "motivo", value: "acuerdo", required: true, checked: !conPlazo }), "Lo habéis dejado de acuerdo")),
    h("label", {}, "Qué día te lo dijo", h("input", { type: "date", name: "dia", required: true, min: desde, max: hoyISO(), value: hoyISO() })),
    conPlazo ? h("p", { class: "tenue pequeno" }, "Si te escribió, cuenta el día en que lo mandó, no el día en que lo leíste.") : null,
    h("label", {}, "Nota (si quieres)", h("input", { name: "nota", maxlength: 300, autocomplete: "off" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Anular el presupuesto")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const doc = await api("POST", `/api/presupuestos/versiones/${version.id}/anular`, { motivo: form.elements.motivo.value, dia: valor(form, "dia"), nota: valor(form, "nota") || null });
    avisa("Apuntado como anulado."); pintaVersionPres(doc);
    if (estado.presAbierto === v.id) await pintaPresupuesto(v.id);
  }));
  abreDialogo(form);
}

async function dialogoCambiosPres(nueva, vieja) {
  const c = await api("GET", `/api/presupuestos/versiones/${nueva.id}/cambios?anterior=${vieja.id}`);
  const que = { cantidad_mil: (x) => numMil(x.cantidad_mil), precio_cent: (x) => euros(x.precio_cent), descuento_bp: (x) => `${pctBp(x.descuento_bp)} de descuento`, iva_bp: (x) => (x.iva_bp ? `IVA ${pctBp(x.iva_bp)}` : "sin IVA"), opcional: (x) => (x.opcional ? "opcional" : "incluida") };
  const puntos = [...c.puestas.map((x) => `Se añade: ${x.descripcion} (${euros(x.importe_cent)})`), ...c.quitadas.map((x) => `Se quita: ${x.descripcion} (${euros(x.importe_cent)})`),
    ...c.cambiadas.map((x) => `${x.ahora.descripcion}: ${x.campos.filter((k) => que[k]).map((k) => `${que[k](x.antes)} → ${que[k](x.ahora)}`).join("; ")}`)];
  abreDialogo(h("h2", {}, `De la versión ${c.antes} a la ${c.ahora}`), puntos.length ? h("ul", { class: "efectos" }, puntos.map((x) => h("li", {}, x))) : h("p", { class: "tenue" }, "Las líneas son las mismas. Cambian el descuento general, las condiciones o la validez."),
    h("p", {}, "Total: ", h("strong", {}, `${euros(c.total_antes_cent)} → ${euros(c.total_ahora_cent)}`)), h("div", { class: "acciones" }, h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

// ---------- el documento ----------
async function verVersionPres(versionId) { pintaVersionPres(await api("GET", `/api/presupuestos/versiones/${versionId}`)); }

const CADA_PRES = { mes: "cada mes", trimestre: "cada tres meses", semestre: "cada seis meses", anio: "cada año" };
function pintaVersionPres(doc) {
  const d = doc.datos, t = d.totales, e = d.emisor;
  const fila = (l) => h("tr", {}, h("td", {}, l.descripcion, l.descuento_bp ? h("span", { class: "tenue pequeno" }, ` · descuento del ${pctBp(l.descuento_bp)}`) : null), h("td", { class: "num" }, `${numMil(l.cantidad_mil)} ${l.unidad}`), h("td", { class: "num" }, euros(l.precio_cent)), h("td", { class: "num" }, l.iva_bp ? pctBp(l.iva_bp) : "Sin IVA"), h("td", { class: "num" }, euros(l.importe_cent)));
  const opcionales = doc.lineas.filter((l) => l.opcional);
  const totales = h("dl", { class: "totales-factura" },
    t.descuento_cent ? [h("dt", {}, "Suma"), h("dd", {}, euros(t.suma_cent)), h("dt", {}, `Descuento del ${pctBp(d.descuento_bp)}`), h("dd", {}, "−" + euros(t.descuento_cent))] : null,
    t.por_tipo.map((x) => [h("dt", {}, x.iva_bp ? `Base al ${pctBp(x.iva_bp)}` : "Base sin IVA"), h("dd", {}, euros(x.base_cent)), x.iva_bp ? [h("dt", {}, `IVA ${pctBp(x.iva_bp)}`), h("dd", {}, euros(x.cuota_cent))] : null]),
    h("dt", { class: "total" }, d.cada ? `Total con impuestos, ${CADA_PRES[d.cada]}` : "Total con impuestos"), h("dd", { class: "total" }, euros(t.total_cent)),
    d.retencion_bp ? [h("dt", {}, `Retención de IRPF prevista (${pctBp(d.retencion_bp)})`), h("dd", {}, "−" + euros(t.retencion_cent)), h("dt", {}, "A pagar"), h("dd", {}, euros(t.a_cobrar_cent))] : null);
  abreDialogo(h("article", { class: "documento-factura documento-presupuesto documento-pres" },
    h("div", { class: "cabecera-doc" }, h("div", { class: "emisor" }, doc.logo ? h("img", { class: "logo-doc", src: doc.logo, alt: `Logo de ${e.nombre}` }) : null, h("strong", {}, e.nombre), h("span", {}, "NIF " + e.nif), h("span", {}, e.direccion), h("span", {}, [e.telefono, e.correo].filter(Boolean).join(" · "))),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, d.version > 1 ? `Presupuesto · versión ${d.version}` : "Presupuesto"), h("strong", {}, d.numero), h("span", {}, "Fecha " + fecha(d.presentado_en.slice(0, 10))), h("span", {}, `Válido hasta el ${fecha(d.valido_hasta)}`), doc.anulacion ? h("span", { class: "pastilla mal" }, "Anulado") : doc.estado_visible === "caducado" ? h("span", { class: "pastilla mal" }, "Caducado") : doc.estado === "sustituido" ? h("span", { class: "pastilla gris" }, "Sustituido por otra versión") : null)),
    doc.anulacion ? h("p", { class: "alerta" }, `Anulado el ${fecha(doc.anulacion.dia)}. ${doc.anulacion.motivo_texto}.${doc.anulacion.nota ? ` ${doc.anulacion.nota}.` : ""}${doc.anulacion.devolver_hasta ? ` Si te había pagado algo, la información que firmó dice que se lo devuelves como muy tarde el ${fecha(doc.anulacion.devolver_hasta)}.` : ""}`) : null,
    h("section", { class: "destinatario" }, h("span", { class: "tenue" }, "Cliente"), h("strong", {}, d.cliente.nombre), d.cliente.nif ? h("span", {}, "NIF " + d.cliente.nif) : null, d.cliente.direccion ? h("span", {}, d.cliente.direccion) : null, h("span", {}, d.titulo + (d.lugar ? ` · ${d.lugar}` : ""))),
    h("table", { class: "lineas-factura" }, h("thead", {}, h("tr", {}, h("th", {}, "Trabajo"), h("th", { class: "num" }, "Cantidad"), h("th", { class: "num" }, "Precio sin IVA"), h("th", { class: "num" }, "IVA"), h("th", { class: "num" }, "Importe"))),
      h("tbody", {}, doc.lineas.filter((l) => !l.opcional).map(fila), opcionales.length ? [h("tr", { class: "fila-fase" }, h("th", { colspan: 5 }, "Opcional: no está en el total, se elige al aceptar")), opcionales.map(fila)] : null)),
    totales,
    d.sin_iva_motivo ? h("p", { class: "nota-factura" }, `Sin IVA: ${d.sin_iva_motivo}`) : null,
    d.condiciones ? h("section", { class: "condiciones-doc" }, h("h3", {}, "Condiciones"), d.condiciones.split("\n").map((x) => h("p", {}, x))) : null,
    h("p", { class: "nota-factura" }, "Es un presupuesto, no una factura. Si no hay respuesta, no se entiende aceptado."),
    doc.estado === "aceptado" ? h("section", { class: "firma-doc" }, doc.aceptacion.split("\n").map((x, i) => (x ? h("p", { class: i === 0 ? "titulo-desistimiento" : null }, x) : null)),
      doc.firma ? h("img", { src: doc.firma, alt: "Firma de quien acepta" }) : null, doc.integro ? h("p", { class: "aviso-ok" }, "✓ Comprobado: el presupuesto, la aceptación y la firma son los que se guardaron.") : null) : null,
    doc.desistimiento.length ? h("section", { class: "desistimiento-doc" }, doc.desistimiento.map((x, i) => h("p", { class: i === 0 || x.startsWith("MODELO") ? "titulo-desistimiento" : null }, x))) : null,
    doc.integro ? null : h("p", { class: "alerta" }, "⚠ Este documento no coincide con lo que se presentó.")),
  h("div", { class: "acciones no-imprimir" }, accionesVersionPres(doc)));
}

function accionesVersionPres(doc) {
  const abierto = doc.estado === "presentado";
  const recarga = () => { if (estado.presAbierto === doc.pres_id) pintaPresupuesto(doc.pres_id).catch((e) => avisa(e.message, true)); };
  return [h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"),
    h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir"),
    h("button", { type: "button", class: abierto ? "secundario" : null, onclick: intenta(() => descargaProtegida(`/api/presupuestos/versiones/${doc.id}/pdf`, `presupuesto-${doc.numero}${doc.version > 1 ? `-v${doc.version}` : ""}.pdf`)) }, "Descargar PDF"),
    abierto && doc.estado_visible !== "caducado" ? h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoMandarPres(doc.id, "envio", recarga)) }, "Enviar") : null,
    abierto ? h("button", { type: "button", onclick: () => dialogoAceptarPres(doc, recarga) }, "Aceptar y firmar") : null];
}

// El cliente elige las opcionales, dice si quiere que se empiece ya (si puede desistir) y firma; o se apunta un papel.
function dialogoAceptarPres(doc, recarga) {
  const d = doc.datos, opcionales = doc.lineas.filter((l) => l.opcional), elegidas = new Set();
  const caducado = doc.estado_visible === "caducado";
  const total = h("strong", {});
  const ponTotal = () => {  // la misma cuenta que el servidor, que es la que vale
    const porTipo = {};
    for (const l of doc.lineas) if (!l.opcional || elegidas.has(l.numero)) porTipo[l.iva_bp] = (porTipo[l.iva_bp] || 0) + l.importe_cent;
    total.textContent = euros(Object.entries(porTipo).reduce((s, [iva, bruta]) => { const base = bruta - Math.round(bruta * d.descuento_bp / 10000); return s + base + Math.round(base * Number(iva) / 10000); }, 0));
  };
  ponTotal();
  const zona = lienzoFirma();
  const papel = h("div", { hidden: true }, h("label", {}, "Qué día lo firmó", h("input", { type: "date", name: "fecha_papel", min: doc.presentado_en.slice(0, 10), max: hoyISO() < doc.valido_hasta ? hoyISO() : doc.valido_hasta, value: hoyISO() <= doc.valido_hasta ? hoyISO() : "" })), h("p", { class: "tenue pequeno" }, "Guarda tú el papel firmado."));
  const pantalla = h("div", {}, zona, h("button", { type: "button", class: "enlace", onclick: () => zona.lienzo.borrar() }, "Borrar la firma"));
  const enPapel = h("input", { type: "checkbox", checked: caducado, onchange: () => { papel.hidden = !enPapel.checked; pantalla.hidden = enPapel.checked; } });
  papel.hidden = !caducado; pantalla.hidden = caducado;
  // El plazo cuenta desde que se contrata: hoy, o el día del papel.
  const plazo = Math.round((new Date(`${doc.desistir_hasta || hoyISO()}T12:00`) - new Date(`${hoyISO()}T12:00`)) / 86400000);
  const textoPlazo = h("p", { class: "tenue pequeno" });
  const ponPlazo = () => {
    const dia = papel.querySelector("input").value || hoyISO();
    textoPlazo.textContent = enPapel.checked ? `Contrató el ${fecha(dia)}: puede echarse atrás hasta el ${fecha(sumarDias(dia, plazo))}. Marca que sí solo si lo pide en el papel que firmó (RDLeg 1/2007, art. 99.3).`
      : `Si contrata hoy, puede echarse atrás hasta el ${fecha(doc.desistir_hasta)}. Para empezar antes tiene que pedirlo él: queda escrito en lo que firma (RDLeg 1/2007, art. 99.3).`;
  };
  if (doc.desistir_hasta) { ponPlazo(); enPapel.addEventListener("change", ponPlazo); papel.querySelector("input").addEventListener("change", ponPlazo); }
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, `Aceptar ${doc.numero}`),
    opcionales.length ? [h("p", { class: "tenue" }, "Marca lo opcional que quiere el cliente."), h("div", { class: "lista-aceptar" }, opcionales.map((l) => h("label", { class: "casilla linea-aceptar" }, h("input", { type: "checkbox", onchange: (ev) => { if (ev.target.checked) elegidas.add(l.numero); else elegidas.delete(l.numero); ponTotal(); } }), h("span", {}, l.descripcion), h("span", { class: "num" }, `+ ${euros(l.importe_cent)} sin IVA`))))] : null,
    h("p", { class: "total-aceptar" }, "Acepta ", total, d.cada ? ` con impuestos, ${CADA_PRES[d.cada]}` : " con impuestos"),
    doc.desistir_hasta ? h("fieldset", { class: "pregunta-empezar" }, h("legend", {}, "¿Quiere que empieces ya?"),
      textoPlazo,
      h("label", { class: "casilla" }, h("input", { type: "radio", name: "empezar", value: "si", required: true }), "Sí, pide que se empiece antes y sabe que al terminar pierde ese derecho"), h("label", { class: "casilla" }, h("input", { type: "radio", name: "empezar", value: "no" }), "No, se espera")) : null,
    h("label", {}, "Quién acepta", h("input", { name: "firmante", required: true, maxlength: 120, autocomplete: "off", value: d.cliente.nif ? "" : d.cliente.nombre })),
    h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "autorizado", checked: !!d.cliente.nif }), `Lo hace en nombre de ${d.cliente.nombre}`),
    h("label", { class: "casilla" }, enPapel, "Ya lo firmó en papel"), papel, pantalla,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => pintaVersionPres(doc) }, "Volver"), h("button", { type: "submit" }, "Guardar aceptado")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!enPapel.checked && zona.lienzo.trazos < 5) throw new Error("Falta la firma.");
    if (enPapel.checked && !valor(form, "fecha_papel")) throw new Error("Di qué día lo firmó en papel.");
    const r = await api("POST", `/api/presupuestos/versiones/${doc.id}/aceptar`, { firmante_nombre: valor(form, "firmante"), autorizado: form.elements.autorizado.checked, opcionales: [...elegidas], medio: enPapel.checked ? "papel" : "firma",
      firma_png_base64: enPapel.checked ? null : zona.lienzo.toDataURL("image/png"), fecha_papel: enPapel.checked ? valor(form, "fecha_papel") : null, empezar_antes: doc.desistir_hasta ? form.elements.empezar.value === "si" : null });
    avisa("Aceptado. Dale su copia: descárgala en PDF o imprímela."); pintaVersionPres(r); recarga();
  }));
  abreDialogo(form);
}

// ---------- en la ficha del cliente ----------
function bloquePresupuestosCliente(c) {
  const nombre = `${c.nombre} ${c.apellidos || ""}`.trim();
  const lista = h("div", {}, h("p", { class: "tenue" }, "Cargando…"));
  api("GET", `/api/presupuestos?cliente_id=${c.id}`).then((r) => lista.replaceChildren(r.presupuestos.length ? h("ul", { class: "lista-versiones" }, r.presupuestos.map((p) => h("li", {},
    h("button", { type: "button", class: "enlace", onclick: () => abrePresupuesto(p.id) }, `${p.numero || "Borrador"} · ${p.titulo}`), h("span", { class: "tenue pequeno" }, ` ${euros(p.total_cent)} `), pastillaPres(p.estado, p.estado_texto)))) : h("p", { class: "tenue" }, "Todavía no le has hecho ninguno."))).catch((e) => avisa(e.message, true));
  return h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Presupuestos"), h("button", { type: "button", class: "secundario", onclick: () => dialogoNuevoPres({ id: c.id, nombre }) }, "Nuevo presupuesto")), lista);
}

// ---------- seguimiento (B3) ----------
function ventanaPres(p) {
  if (p.estado === "caducado") return `caducó hace ${plural(-p.quedan_dias, "día", "días")}`;
  return p.quedan_dias === 0 ? "caduca hoy" : p.quedan_dias === 1 ? "caduca mañana" : `quedan ${p.quedan_dias} días`;
}
function filaSeguimiento(p, recarga, conBoton = true) {
  const espera = p.dias_esperando === 0 ? "presentado hoy" : `espera desde hace ${plural(p.dias_esperando, "día", "días")}`;
  return h("li", { class: "fila-seguir" },
    h("button", { type: "button", class: "quien", onclick: () => abrePresupuesto(p.id) }, h("strong", {}, p.titulo), h("span", { class: "tenue pequeno" }, `${p.cliente} · ${p.numero} · ${espera}${p.recordatorios ? ` · recordado ${plural(p.recordatorios, "vez", "veces")}` : ""}`)),
    h("span", { class: "cifras-seguir" }, h("strong", {}, euros(p.total_cent)), h("span", { class: `pastilla ${p.estado === "caducado" ? "aviso" : p.quedan_dias <= 2 ? "mal" : p.caduca_pronto ? "aviso" : "gris"}` }, ventanaPres(p))),
    !conBoton ? null : p.estado === "caducado" ? h("button", { type: "button", class: "secundario pequeno", onclick: () => abrePresupuesto(p.id) }, "Abrir")
      : h("button", { type: "button", class: `pequeno${p.toca || !p.enviado ? "" : " secundario"}`, onclick: intenta(() => dialogoMandarPres(p.version_id, p.enviado ? "recordatorio" : "envio", recarga)) }, p.enviado ? "Recordar" : "Enviar"));
}

async function pintaSeguimiento(barra) {
  let r = await api("GET", "/api/presupuestos/seguimiento");
  const cuerpo = h("div", {});
  const recarga = async () => { r = await api("GET", "/api/presupuestos/seguimiento"); if (estado.vista === "presupuestos" && estado.subPres === "seguimiento" && !estado.presAbierto) dibuja(); };
  const bloque = (titulo, lista, vacio) => h("section", { class: "tarjeta" }, h("h2", {}, titulo), lista.length ? h("ul", { class: "lista-seguir" }, lista.map((p) => filaSeguimiento(p, recarga))) : h("p", { class: "tenue" }, vacio));
  const dibuja = () => {
    const toca = r.esperan.filter((p) => p.toca), resto = r.esperan.filter((p) => !p.toca);
    cuerpo.replaceChildren(h("p", { class: "tenue" }, r.esperan.length ? `${plural(r.esperan.length, "espera", "esperan")} respuesta: ${euros(r.esperan_cent)} con IVA.` : "Nada en el aire ahora mismo."),
      bloque("Toca recordar", toca, `Nadie lleva ${plural(r.dias_recordatorio, "día", "días")} sin noticias tuyas.`), bloque("Esperan respuesta", resto, "Ninguno más."), bloque("Caducados sin respuesta", r.caducados, "Ninguno."),
      r.caducados.length ? h("p", { class: "tenue pequeno" }, "Un presupuesto caducado no está aceptado aunque el cliente no diga nada (RDLeg 1/2007, art. 101.1). Ábrelo para presentarlo otra vez o apuntar por qué se perdió.") : null);
  };
  dibuja();
  const dias = h("input", { type: "number", min: 1, max: 60, value: r.dias_recordatorio, class: "corto", "aria-label": "Días sin noticias para recordar", onchange: intenta(async (ev) => { r = await api("PUT", "/api/presupuestos/ajustes", { dias_recordatorio: Number(ev.target.value) }); dibuja(); avisa("Guardado."); }) });
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Seguimiento"), h("p", { class: "tenue" }, "A quién le toca un recordatorio. El mensaje sale escrito; lo mandas tú."))), barra,
    h("label", { class: "dias-recordar" }, "Recordar si pasan ", dias, " días sin noticias"), cuerpo);
}

// El mensaje preparado: se puede retocar, y al pulsar se abre WhatsApp, el correo o el teléfono y queda apuntado.
async function dialogoMandarPres(versionId, tipo, alAcabar) {
  const m = await api("GET", `/api/presupuestos/versiones/${versionId}/mensajes`);
  const texto = h("textarea", { rows: 7, maxlength: 1500 }, m[tipo]);
  const apunta = (medio) => { api("POST", `/api/presupuestos/versiones/${versionId}/contactos`, { tipo, medio }).then(() => { cierraDialogo(); avisa(`Apuntado: ${tipo === "envio" ? "enviado" : "recordado"}.`); return alAcabar(); }).catch((e) => avisa(e.message, true)); };
  const abre = (medio, hacer) => () => { const url = hacer(); if (medio === "whatsapp") window.open(url, "_blank", "noopener"); else window.location.href = url; apunta(medio); };
  abreDialogo(h("div", { class: "dialogo-plan" }, h("h2", {}, tipo === "envio" ? `Enviar ${m.numero}` : `Recordar ${m.numero}`), h("label", {}, "Mensaje", texto),
    tipo === "envio" ? h("p", { class: "tenue pequeno" }, "El PDF no se adjunta solo. ", h("button", { type: "button", class: "enlace", onclick: intenta(() => descargaProtegida(`/api/presupuestos/versiones/${versionId}/pdf`, `presupuesto-${m.numero}.pdf`)) }, "Descárgalo"), " y añádelo al mensaje.") : null,
    m.telefono || m.email ? null : h("p", { class: "alerta" }, "Este cliente no tiene teléfono ni correo en su ficha."),
    h("div", { class: "botones-mandar" },
      m.telefono ? h("button", { type: "button", onclick: abre("whatsapp", () => enlaceWhatsApp(m.telefono, texto.value)) }, "Abrir WhatsApp") : null,
      m.email ? h("button", { type: "button", class: m.telefono ? "secundario" : null, onclick: abre("correo", () => `mailto:${encodeURIComponent(m.email)}?subject=${encodeURIComponent(m.asunto)}&body=${encodeURIComponent(texto.value)}`) }, "Abrir el correo") : null,
      m.telefono ? h("button", { type: "button", class: "secundario", onclick: abre("telefono", () => `tel:${m.telefono}`) }, "Llamar") : null,
      tipo === "envio" ? h("button", { type: "button", class: "secundario", onclick: () => apunta("en_mano") }, "Se lo di en mano") : null),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"))));
}

function dialogoNotaPres(versionId, repinta) {
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, "Apuntar una nota"), h("label", {}, "Qué te ha dicho", h("textarea", { name: "texto", rows: 3, required: true, maxlength: 1000 })), h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); const r = await api("POST", `/api/presupuestos/versiones/${versionId}/contactos`, { tipo: "nota", texto: valor(form, "texto") }); cierraDialogo(); repinta(r); }));
  abreDialogo(form);
  form.elements.texto.focus();
}

async function pintaComoVan(barra) {
  const f = estado.comoVan || (estado.comoVan = { dias: 90 });
  const r = await api("GET", `/api/presupuestos/como-van?desde=${sumarDias(hoyISO(), -f.dias)}&hasta=${hoyISO()}`);
  const kpi = (t, cifra, detalle) => h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, t), h("strong", {}, cifra), h("span", { class: "detalle" }, detalle));
  const g = r.grupos, maximo = Math.max(1, ...r.motivos.map((m) => m.n));
  const periodos = h("div", { class: "chips", role: "group", "aria-label": "Periodo" }, [[30, "30 días"], [90, "90 días"], [365, "Un año"]].map(([n, t]) => h("button", { type: "button", class: `chip${f.dias === n ? " activa" : ""}`, "aria-pressed": String(f.dias === n), onclick: () => { f.dias = n; pintaComoVan(barra).catch((e) => avisa(e.message, true)); } }, t)));
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Cómo van"), h("p", { class: "tenue" }, "De lo que has presentado, qué se acepta y por qué se pierde lo demás."))), barra, h("div", { class: "filtros-obras" }, periodos),
    r.presentados ? [h("div", { class: "kpis" }, kpi("Presentados", String(r.presentados), euros(r.presentados_cent)),
      kpi("Se aceptan", r.aceptados_pct === null ? "—" : `${r.aceptados_pct} %`, r.decididos ? `${g.aceptado.n} de ${plural(r.decididos, "decidido", "decididos")}` : "Ninguno decidido todavía"),
      kpi("En dinero", r.aceptados_dinero_pct === null ? "—" : `${r.aceptados_dinero_pct} %`, `${euros(g.aceptado.cent)} aceptados`), kpi("Tardan en decir que sí", r.dias_en_aceptar === null ? "—" : plural(r.dias_en_aceptar, "día", "días"), "La mitad, menos que eso")),
    h("section", { class: "tarjeta" }, h("h2", {}, "Por qué se pierden"), r.motivos.length ? h("ul", { class: "lista-motivos" }, r.motivos.map((m) => h("li", {}, h("span", {}, m.texto), h("span", { class: "barra-motivo", "aria-hidden": "true" }, h("span", { style: `width:${Math.round(100 * m.n / maximo)}%` })), h("span", { class: "num" }, `${m.n} · ${euros(m.cent)}`)))) : h("p", { class: "tenue" }, "Ninguno apuntado como perdido."),
      g.caducado.n ? h("p", { class: "tenue pequeno" }, `Además, ${plural(g.caducado.n, "caducado", "caducados")} sin respuesta (${euros(g.caducado.cent)}) que no cuentan en el porcentaje. Apunta por qué se perdieron y la cifra será de verdad.`) : null,
      g.anulado.n ? h("p", { class: "tenue pequeno" }, `${plural(g.anulado.n, "aceptado se anuló", "aceptados se anularon")} después (${euros(g.anulado.cent)}): cuentan como decididos, no como aceptados.`) : null,
      r.decididos && r.decididos < 10 ? h("p", { class: "tenue pequeno" }, `Son pocos (${r.decididos}) para sacar conclusiones.`) : null)] : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Nada presentado en este periodo"), h("span", {}, "Elige uno más largo.")));
}

// ---------- «Hoy» ----------
function pintaHoyPres(r) {
  const filas = r.citas.map((c) => h("div", { class: `fila-hoy${c.estado === "hecha" || c.estado === "no_vino" ? " pasada" : ""}`, style: colorPersona(c.persona_id) }, h("span", { class: "hora" }, c.inicio.slice(11, 16)),
    esGestion() ? h("button", { type: "button", class: "quien", onclick: () => abreFicha(c.cliente_id) }, h("strong", {}, c.cliente), h("span", { class: "tenue" }, `${c.servicio} · ${c.persona}`)) : h("div", { class: "quien" }, h("strong", {}, c.cliente), h("span", { class: "tenue" }, c.servicio)),
    c.telefono ? h("a", { class: "boton secundario pequeno", href: `tel:${c.telefono}` }, "Llamar") : null));
  const agenda = h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, esGestion() ? "Agenda de hoy" : "Tus visitas y trabajos de hoy"), h("button", { type: "button", class: "enlace", onclick: () => { estado.dia = r.dia; muestra("agenda"); } }, "Ver la agenda")),
    filas.length ? h("div", { class: "lista-hoy" }, filas) : h("p", { class: "tenue" }, "Hoy no hay nada en la agenda."));
  const cabecera = h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, `${saludo()}, ${estado.yo.nombre.split(" ")[0]}`), h("p", { class: "tenue" }, fechaLarga(r.dia))),
    esGestion() ? h("div", { class: "acciones-cabecera" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoCita({ inicio: `${r.dia}T10:00` }) }, "Nueva cita"), h("button", { type: "button", onclick: () => dialogoNuevoPres(null) }, "Nuevo presupuesto")) : null);
  const p = r.presupuestos;
  if (!p) return pinta(cabecera, agenda);
  const ve = (sub) => () => { estado.presAbierto = null; estado.subPres = sub; muestra("presupuestos"); };
  const kpi = (t, cifra, detalle, accion, aviso) => h("button", { type: "button", class: `kpi${aviso ? " kpi-aviso" : ""}`, onclick: accion }, h("span", { class: "tenue" }, t), h("strong", {}, cifra), h("span", { class: "detalle" }, detalle));
  const recarga = () => { if (estado.vista === "hoy") return pintaHoy(); };
  const aceptadosCent = p.aceptados.reduce((s, x) => s + x.total_cent, 0);
  const recordar = h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Toca recordar"), h("button", { type: "button", class: "enlace", onclick: ve("seguimiento") }, "Ver el seguimiento")),
    p.recordar.length ? h("ul", { class: "lista-seguir" }, p.recordar.slice(0, 6).map((x) => filaSeguimiento(x, recarga))) : h("p", { class: "tenue" }, `Nadie lleva ${plural(p.dias_recordatorio, "día", "días")} sin noticias tuyas.`), p.recordar.length > 6 ? h("p", { class: "tenue pequeno" }, `Y ${p.recordar.length - 6} más.`) : null);
  const aceptados = h("section", { class: "tarjeta" }, h("h2", {}, "Aceptados este mes"), p.aceptados.length ? h("ul", { class: "lista-versiones" }, p.aceptados.map((x) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: () => abrePresupuesto(x.id) }, x.titulo), h("span", { class: "tenue pequeno" }, `${x.cliente} · ${euros(x.total_cent)}`),
    x.esperar_hasta ? h("span", { class: "pastilla aviso", title: "El cliente no ha pedido que empieces antes de que acabe su plazo para desistir (RDLeg 1/2007, art. 99.3)" }, `No empieces hasta después del ${fecha(x.esperar_hasta).slice(0, 5)}`) : null,
    x.proxima_cita ? h("span", { class: `pastilla ${x.esperar_hasta && x.proxima_cita.slice(0, 10) <= x.esperar_hasta ? "aviso" : "ok"}` }, `Cita el ${fechaCorta(x.proxima_cita)}`) : h("button", { type: "button", class: "enlace pequeno", onclick: () => dialogoCita({ inicio: `${x.esperar_hasta ? sumarDias(x.esperar_hasta, 1) : sumarDias(r.dia, 1)}T10:00`, cliente: { id: x.cliente_id, nombre: x.cliente } }) }, "Dar cita")))) : h("p", { class: "tenue" }, "Ninguno en los últimos 30 días."));
  const caducados = p.caducados.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Han caducado"), h("ul", { class: "lista-seguir" }, p.caducados.slice(0, 4).map((x) => filaSeguimiento(x, recarga, false)))) : null;
  const borradores = p.borradores.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Sin terminar"), h("ul", { class: "lista-versiones" }, p.borradores.map((x) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: () => abrePresupuesto(x.id) }, x.titulo), h("span", { class: "tenue pequeno" }, x.cliente))))) : null;
  const copias = r.copias && r.copias.aviso ? h("section", { class: "tarjeta" }, h("h2", {}, "Copia de seguridad"), h("p", { class: "tenue" }, r.copias.ultima ? `La última es de ${haceCuanto(r.copias.dias)}.` : "Todavía no hay ninguna."), esDireccion() ? h("button", { type: "button", class: "enlace", onclick: () => { estado.pestanaGestion = "copias"; muestra("gestion"); } }, "Hacer una copia ahora") : null) : null;
  pinta(cabecera, h("div", { class: "kpis" }, kpi("Esperan respuesta", String(p.esperan), euros(p.esperan_cent), ve("seguimiento")), kpi("Toca recordar", String(p.recordar.length), p.recordar.length ? "El mensaje ya está escrito" : "Al día", ve("seguimiento")),
    kpi("Caducan en 7 días", String(p.caducan.length), p.caducan.length ? euros(p.caducan.reduce((s, x) => s + x.total_cent, 0)) : "Ninguno", ve("seguimiento"), p.caducan.length > 0), kpi("Aceptado en 30 días", euros(aceptadosCent), plural(p.aceptados.length, "presupuesto", "presupuestos"), ve("como"))),
  r.gestion ? tarjetasHoyGestion(r.gestion) : null,
  h("div", { class: "hoy" }, h("div", { class: "columna-hoy" }, recordar, agenda), h("aside", {}, aceptados, caducados, borradores, copias)));
}

// El colaborador ve su cita y puede llamar; no la mueve, no la anula ni abre la ficha del cliente.
function detalleCitaColaborador(c) {
  const suya = c.persona_id === estado.yo.id;
  abreDialogo(h("h2", {}, suya ? c.cliente : "Cita de otra persona"), h("p", {}, `${fechaLarga(c.inicio.slice(0, 10))}, de ${c.inicio.slice(11, 16)} a ${c.fin.slice(11, 16)} · ${c.servicio}`), c.notas ? h("p", { class: "alerta suave" }, c.notas) : null,
    h("div", { class: "acciones" }, suya && c.telefono ? h("a", { class: "boton secundario", href: `tel:${c.telefono}` }, `Llamar al ${tel(c.telefono)}`) : null, h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}
