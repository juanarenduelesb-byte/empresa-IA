// Hostelería: carta con alérgenos, coste por plato y registros de cocina. Usa las ayudas de app.js (h, api, euros,
// fecha, abreDialogo…) y de coches.js (ventana, campoImporte, desplegable, campoDia, botonesDialogo). Los permisos los
// pone la API: aquí solo se deja de pintar lo que el equipo no recibe (recetas y costes).
"use strict";

const NOTA_TEMP = "Escribe la temperatura en grados, por ejemplo 3,2.";
function grados(d) { return `${(d / 10).toLocaleString("es-ES", { minimumFractionDigits: 1, maximumFractionDigits: 1 }).replace("-", "−")} °C`; }
function aDecimas(t) {
  const n = Number(String(t).trim().replace(/[−–]/g, "-").replace(",", "."));
  if (String(t).trim() === "" || !Number.isFinite(n)) return null;
  return Math.round(n * 10);
}
// Gramos y mililitros se escriben en miles: «6.000» son seis kilos, no seis gramos (una caja salía mil veces más cara).
function leeGramos(t) { const s = String(t).replace(/\s/g, ""); return aDecimas(/^[1-9]\d{0,2}(\.\d{3})+(,\d+)?$/.test(s) ? s.replace(/\./g, "") : s); }
function leeTemp(input, congela = false) {
  let d = aDecimas(input.value);
  if (d === null) throw new Error(NOTA_TEMP);
  if (congela && d > 0 && input.dataset.signo === "-") d = -d;
  return d;
}
function cantidad(d) { return (d / 10).toLocaleString("es-ES", { maximumFractionDigits: 1 }); }
function cantidadUnidad(d, u) {
  if (u === "racion") return plural(d / 10, "ración", "raciones");
  if (d >= 10000 && u !== "ud") return `${(d / 10000).toLocaleString("es-ES", { maximumFractionDigits: 2 })} ${u === "g" ? "kg" : "l"}`;
  return `${cantidad(d)} ${u}`;
}
function porciento(bp) { return `${(bp / 100).toLocaleString("es-ES", { maximumFractionDigits: 1 })} %`; }
function horaDe(iso) { return iso.slice(11, 16); }
function nombreAlergeno(a) { return a.cuales && a.cuales.length ? `${a.nombre} (${a.cuales.join(", ")})` : a.nombre; }
function chipsAlergenos(a) {
  const c = [...a.lleva.map((x) => h("span", { class: "alergeno", title: x.de ? `Por: ${x.de.join(", ")}` : null }, nombreAlergeno(x))),
    ...a.puede.map((x) => h("span", { class: "alergeno puede", title: x.motivos.join(". ") }, `Puede contener: ${x.nombre.toLowerCase()}`)),
    a.sin_revisar.length ? h("span", { class: "alergeno falta", title: a.sin_revisar.join(", ") }, `Sin revisar: ${a.sin_revisar.join(", ").toLowerCase()}`) : null].filter(Boolean);
  return c.length ? h("span", { class: "alergenos" }, c) : h("span", { class: "tenue pequeno" }, "Ninguno de los 14");
}
function pestanasHosteleria(lista, clave, pintar, nombre) {
  return h("div", { class: "pestanas", role: "tablist", "aria-label": nombre }, lista.map(([k, t]) =>
    h("button", { type: "button", role: "tab", class: estado[clave] === k ? "activa" : "", "aria-selected": String(estado[clave] === k), onclick: intenta(async () => { estado[clave] = k; await pintar(); }) }, t)));
}
function cabeceraHosteleria(titulo, texto, ...botones) {
  return h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, titulo), h("p", { class: "tenue" }, texto)), botones.filter(Boolean).length ? h("div", { class: "acciones-cabecera" }, botones) : null);
}

// ---------- la carta ----------
const SUB_CARTA = [["mesa", "Para una mesa", false], ["carta", "La carta", false], ["platos", "Platos y costes", true], ["ingredientes", "Ingredientes", true], ["versiones", "Cambios", false]];
async function pintaCarta() {
  const visibles = SUB_CARTA.filter(([, , g]) => !g || esGestion());
  if (!visibles.some(([k]) => k === estado.subCarta)) estado.subCarta = esGestion() ? "platos" : "mesa";
  const barra = pestanasHosteleria(visibles, "subCarta", pintaCarta, "Carta");
  await { mesa: pintaMesaCarta, carta: pintaCartaSala, platos: pintaPlatos, ingredientes: pintaIngredientes, versiones: pintaVersiones }[estado.subCarta](barra);
}
function vaACarta(sub) { return () => { estado.subCarta = sub; muestra("carta"); }; }

const ESTADO_MESA = { lleva: ["Lo lleva", "mal"], preguntar: ["Preguntar en cocina", "aviso"], puede: ["Puede llevar trazas", "aviso"], no_lleva: ["No lo lleva", "ok"] };
async function pintaMesaCarta(barra) {
  const r = await api("GET", "/api/carta");
  const marcadas = estado.alergiasMesa || (estado.alergiasMesa = new Set());
  const cuerpo = h("div", {});
  const pide = async () => {
    if (!marcadas.size) {
      cuerpo.replaceChildren(h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Marca lo que no puede tomar alguien de la mesa"), h("span", {}, "Sale la carta entera, plato por plato, con lo que lleva cada uno.")));
      return;
    }
    const q = await api("GET", `/api/carta/consulta?alergias=${[...marcadas].join(",")}`);
    const grupos = ["no_lleva", "puede", "preguntar", "lleva"].map((e) => [e, q.platos.filter((p) => p.estado === e)]).filter(([, l]) => l.length);
    const caja = ([e, l]) => h("section", { class: `tarjeta grupo-mesa ${e}` },
      h("div", { class: "titulo-bloque" }, h("h2", {}, ESTADO_MESA[e][0]), h("span", { class: `pastilla ${ESTADO_MESA[e][1]}` }, String(l.length))),
      h("ul", { class: "lista-mesa" }, l.map((p) => h("li", {}, h("strong", {}, p.nombre),
        e === "lleva" ? h("span", { class: "tenue pequeno" }, p.lleva.map((a) => `${nombreAlergeno(a)}: ${a.de.join(", ").toLowerCase()}`).join(" · ")) : null,
        e === "puede" ? h("span", { class: "tenue pequeno" }, p.puede.map((a) => `${a.nombre}. ${a.motivos.join(". ")}`).join(" · ")) : null,
        e === "preguntar" ? h("span", { class: "tenue pequeno" }, `Sin revisar: ${p.sin_revisar.join(", ").toLowerCase()}`) : null))));
    const limpios = grupos.filter(([e]) => e === "no_lleva"), resto = grupos.filter(([e]) => e !== "no_lleva").reverse();
    cuerpo.replaceChildren(h("div", { class: "columnas mesa-carta" }, resto.length ? h("div", { class: "pila" }, resto.map(caja)) : null, limpios.map(caja)),
    h("p", { class: "tenue pequeno" }, `Sale de la versión ${q.version} de la carta. Con una alergia grave, confírmalo siempre con cocina: en una cocina puede haber contacto entre alimentos.`));
  };
  const chips = h("div", { class: "chips alergias", role: "group", "aria-label": "Alergias de la mesa" }, r.alergenos.map((a) => h("button", { type: "button", class: `chip${marcadas.has(a.codigo) ? " activa" : ""}`, "aria-pressed": String(marcadas.has(a.codigo)),
    onclick: intenta(async (ev) => { const b = ev.currentTarget, on = !marcadas.has(a.codigo); if (on) marcadas.add(a.codigo); else marcadas.delete(a.codigo); b.classList.toggle("activa", on); b.setAttribute("aria-pressed", String(on)); limpiar.hidden = !marcadas.size; await pide(); }) }, a.nombre)));
  const limpiar = h("button", { type: "button", class: "secundario", hidden: !marcadas.size, onclick: intenta(async () => { marcadas.clear(); await pintaCarta(); }) }, "Otra mesa");
  await pide();
  pinta(cabeceraHosteleria("Alergias de una mesa", "Marca las alergias y mira qué lleva cada plato.", limpiar), barra, chips, cuerpo);
}

function documentoCarta(v, avisos) {
  const cats = [...new Set(v.platos.map((p) => p.categoria))];
  return h("article", { class: "documento-factura documento-carta" },
    h("div", { class: "cabecera-doc" }, h("div", { class: "emisor" }, h("strong", {}, estado.cat.centro.nombre), h("span", {}, "Carta y alérgenos")),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, `Versión ${v.numero}`), h("span", {}, fecha(v.momento)))),
    cats.map((c) => h("section", {}, h("h3", {}, c), h("table", {}, h("tbody", {}, v.platos.filter((p) => p.categoria === c).map((p) => h("tr", {},
      h("td", {}, h("strong", {}, p.nombre), p.descripcion ? h("span", { class: "bloque pequeno" }, p.descripcion) : null, h("span", { class: "bloque pequeno alergenos-doc" },
        [p.lleva.length ? `Contiene: ${p.lleva.map(nombreAlergeno).join(", ").toLowerCase()}.` : null, p.puede.length ? `Puede contener: ${p.puede.map((a) => a.nombre).join(", ").toLowerCase()}.` : null, p.sin_revisar.length ? "Pregunta al personal por sus alérgenos." : null, !p.lleva.length && !p.puede.length && !p.sin_revisar.length ? "No lleva ninguno de los 14 alérgenos." : null].filter(Boolean).join(" "))),
      h("td", { class: "num" }, euros(p.precio_cent)))))))),
    h("p", { class: "aviso-doc" }, avisos.alergenos), h("p", { class: "aviso-doc" }, avisos.llevar));
}
function imprimeDocumento(doc, extra) {
  abreDialogo(h("div", { class: "dialogo-ancho" }, doc, h("div", { class: "acciones no-imprimir" }, extra || null, h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"), h("button", { type: "button", onclick: cierraDialogo }, "Cerrar"))));
  document.getElementById("dialogo").scrollTop = 0;  // el navegador baja hasta el primer botón, que está al final
}
function cartelSala(avisos) {
  imprimeDocumento(h("article", { class: "cartel-sala" }, h("strong", {}, "¿Tienes alguna alergia o intolerancia?"), h("p", {}, avisos.alergenos), h("hr", {}), h("strong", {}, "¿Te ha sobrado comida?"), h("p", {}, avisos.llevar), h("span", { class: "tenue" }, estado.cat.centro.nombre)));
}
async function pintaCartaSala(barra) {
  const r = await api("GET", "/api/carta"), v = r.version;
  if (!v || !v.platos.length) {
    return pinta(cabeceraHosteleria("La carta", "Lo que se sirve hoy, con los alérgenos de cada plato."), barra, h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Todavía no hay platos en la carta"), h("span", {}, "Pon los ingredientes con sus alérgenos, monta la receta y marca el plato «En la carta»."), esGestion() ? h("button", { type: "button", onclick: vaACarta("ingredientes") }, "Empezar por los ingredientes") : null));
  }
  const cats = [...new Set(v.platos.map((p) => p.categoria))], dudas = v.platos.filter((p) => p.sin_revisar.length);
  pinta(cabeceraHosteleria("La carta", `Versión ${v.numero}, del ${fecha(v.momento)} · ${v.que} (${v.persona})`,
    h("button", { type: "button", class: "secundario", onclick: () => cartelSala(r.avisos) }, "Cartel de sala"),
    h("button", { type: "button", onclick: () => imprimeDocumento(documentoCarta(v, r.avisos)) }, "Imprimir la carta")), barra,
  dudas.length ? h("div", { class: "alerta" }, `${plural(dudas.length, "plato tiene", "platos tienen")} un ingrediente sin revisar: ${dudas.map((p) => p.nombre).join(", ")}. Hasta que se revise, pregunta en cocina.`) : null,
  h("div", { class: "columnas carta-sala" }, cats.map((c) => h("section", { class: "tarjeta" }, h("h2", {}, c), h("ul", { class: "lista-carta" }, v.platos.filter((p) => p.categoria === c).map((p) => h("li", {},
    h("div", { class: "linea-carta" }, h("strong", {}, p.nombre), h("span", { class: "precio-carta" }, euros(p.precio_cent))), p.descripcion ? h("span", { class: "tenue pequeno" }, p.descripcion) : null, chipsAlergenos(p))))))));
}

async function pintaVersiones(barra) {
  const [r, c] = await Promise.all([api("GET", "/api/carta/versiones"), api("GET", "/api/carta")]);
  pinta(cabeceraHosteleria("Cambios de la carta", "Cada cambio que se ve en la carta queda guardado, con quién lo hizo y cuándo."), barra,
    r.versiones.length ? h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "Versión"), h("th", {}, "Cuándo"), h("th", {}, "Qué cambió"), h("th", {}, "Quién"))),
      h("tbody", {}, r.versiones.map((v) => filaClicable({}, intenta(async () => { const d = await api("GET", `/api/carta/versiones/${v.numero}`); imprimeDocumento(documentoCarta(d, c.avisos), h("span", { class: `huella ${d.integra ? "integra" : "rota"}` }, d.integra ? "✓ Es la misma que se guardó" : "⚠ Esta versión se ha tocado fuera del programa")); }),
        h("td", {}, String(v.numero)), h("td", {}, fecha(v.momento)), h("td", {}, h("strong", {}, v.que)), h("td", {}, v.persona))))))) : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Todavía no hay ninguna versión")));
}

// ---------- platos y costes ----------
function pastillaMargen(c) {
  if (c.margen_bp === null) return h("span", { class: "tenue pequeno" }, c.sin_precio.length ? "Falta un precio de compra" : "");
  return h("span", { class: `pastilla ${c.margen_bajo ? "aviso" : "ok"}` }, porciento(c.margen_bp));
}
async function pintaPlatos(barra) {
  const r = await api("GET", "/api/carta/platos");
  const f = estado.filtroPlatos || (estado.filtroPlatos = { ver: "carta", q: "" });
  const deCarta = r.platos.filter((p) => p.en_carta), medidos = deCarta.filter((p) => p.cuentas.margen_bp !== null);
  const media = medidos.length ? Math.round(medidos.reduce((a, p) => a + p.cuentas.margen_bp, 0) / medidos.length) : null;
  const bajos = deCarta.filter((p) => p.cuentas.margen_bajo), dudas = deCarta.filter((p) => p.alergenos.sin_revisar.length);
  const cuerpo = h("div", { class: "tarjeta" });
  const filtros = { carta: ["En la carta", (p) => p.en_carta], bajo: ["Dejan poco", (p) => p.cuentas.margen_bajo && p.en_carta], elaboracion: ["Elaboraciones", (p) => p.tipo === "elaboracion" && p.activo], fuera: ["Fuera de la carta", (p) => p.tipo === "plato" && !p.en_carta] };
  const dibuja = () => {
    const l = r.platos.filter(filtros[f.ver][1]).filter((p) => p.nombre.toLowerCase().includes(f.q.toLowerCase()));
    const elab = f.ver === "elaboracion";
    cuerpo.replaceChildren(l.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-platos" },
      h("thead", {}, h("tr", {}, h("th", {}, elab ? "Elaboración" : "Plato"), h("th", {}, "Alérgenos"), elab ? h("th", { class: "num" }, "Cuesta") : [h("th", { class: "num" }, "Precio"), h("th", { class: "num" }, "Cuesta"), h("th", { class: "num" }, "Deja"), h("th", { class: "num" }, "Margen")])),
      h("tbody", {}, l.map((p) => filaClicable({}, intenta(() => dialogoPlato(p.id, r)), h("td", {}, h("strong", {}, p.nombre), h("span", { class: "tenue pequeno bloque" }, elab ? `Salen ${cantidadUnidad(p.rinde_d, p.unidad)}` : p.categoria || "Sin apartado")),
        h("td", {}, p.alergenos.vacio ? h("span", { class: "alergeno falta" }, "Sin receta") : chipsAlergenos(p.alergenos)),
        elab ? h("td", { class: "num" }, `${euros(p.cuentas.coste_kilo_cent)} / ${{ g: "kg", ml: "l", ud: "ud" }[p.unidad]}`) : [h("td", { class: "num importe" }, p.precio_cent === null ? "" : euros(p.precio_cent)), h("td", { class: "num" }, euros(p.cuentas.coste_cent)), h("td", { class: "num" }, p.cuentas.deja_cent === null ? "" : euros(p.cuentas.deja_cent)), h("td", { class: "num" }, pastillaMargen(p.cuentas))])))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, f.q ? "Ningún plato con ese nombre" : "Aquí no hay nada"), f.q ? null : h("button", { type: "button", onclick: intenta(() => dialogoPlato(null, r)) }, "Nuevo plato")));
  };
  dibuja();
  const kpi = (t, v, d, clase) => h("div", { class: `kpi estatico ${clase || ""}` }, h("span", { class: "tenue" }, t), h("strong", {}, v), h("span", { class: "detalle" }, d));
  pinta(cabeceraHosteleria("Platos y costes", "Cada receta da los alérgenos del plato y lo que cuesta hacerlo.",
    esDireccion() ? h("button", { type: "button", class: "secundario", onclick: () => dialogoAjustesCarta(r.ajustes) }, "IVA y margen") : null, h("button", { type: "button", onclick: intenta(() => dialogoPlato(null, r)) }, "Nuevo plato")), barra,
  r.ajustes.iva_bp === null ? h("div", { class: "alerta" }, "Falta decir qué IVA llevan los precios de la carta: sin eso no sale el margen. ", esDireccion() ? h("button", { type: "button", class: "enlace", onclick: () => dialogoAjustesCarta(r.ajustes) }, "Ponerlo ahora") : "Lo pone el dueño.") : null,
  h("div", { class: "kpis" }, kpi("Platos en la carta", String(deCarta.length), `${r.platos.filter((p) => p.tipo === "elaboracion").length} elaboraciones de base`), kpi("Margen medio", media === null ? "—" : porciento(media), "Precio sin IVA menos ingredientes"),
    kpi("Dejan poco", String(bajos.length), r.ajustes.margen_min_bp === null ? "Sin margen mínimo puesto" : `Menos del ${porciento(r.ajustes.margen_min_bp)}`, bajos.length ? "kpi-aviso" : ""), kpi("Alérgenos sin revisar", String(dudas.length), dudas.length ? dudas.map((p) => p.nombre).join(", ") : "Todo revisado", dudas.length ? "kpi-aviso" : "")),
  h("div", { class: "filtros-obras" }, h("div", { class: "chips", role: "group", "aria-label": "Qué platos ver" }, Object.entries(filtros).map(([k, [t, cumple]]) => h("button", { type: "button", class: `chip${f.ver === k ? " activa" : ""}`, "aria-pressed": String(f.ver === k), onclick: () => { f.ver = k; pintaCarta(); } }, t, h("span", { class: "cuenta" }, String(r.platos.filter(cumple).length))))),
    h("input", { type: "search", placeholder: "Buscar un plato", "aria-label": "Buscar un plato", value: f.q, oninput: (ev) => { f.q = ev.target.value; dibuja(); } })), cuerpo);
}
function aPuntos(t, que) {
  if (!t) return null;
  const n = Number(t.replace(",", ".").replace("%", ""));
  if (!Number.isFinite(n) || n < 0 || n > 99) throw new Error(`${que}: escribe un porcentaje, por ejemplo 10.`);
  return Math.round(n * 100);
}
function dialogoAjustesCarta(a) {
  ventana("IVA y margen", null, [h("label", {}, "IVA que llevan los precios de la carta (%)", h("input", { name: "iva", inputmode: "decimal", value: a.iva_bp === null ? "" : String(a.iva_bp / 100).replace(".", ",") })),
    h("p", { class: "tenue pequeno" }, "El margen se calcula sin IVA. Confirma el tipo con tu asesor: el programa no propone ninguno."),
    h("label", {}, "Avisarme si un plato deja menos del (%)", h("input", { name: "margen", inputmode: "decimal", value: a.margen_min_bp === null ? "" : String(a.margen_min_bp / 100).replace(".", ",") }))], "Guardar", async (form) => {
    await api("PUT", "/api/carta/ajustes", { iva_bp: aPuntos(valor(form, "iva"), "IVA"), margen_min_bp: aPuntos(valor(form, "margen"), "Margen") });
    cierraDialogo(); await pintaCarta();
  });
}
// La receta entera en una ventana: abajo, lo que cuesta y los alérgenos que hereda, con lo último guardado.
async function dialogoPlato(id, lista) {
  const [ing, p] = await Promise.all([api("GET", "/api/carta/ingredientes"), id ? api("GET", `/api/carta/platos/${id}`) : null]);
  const opciones = [...ing.ingredientes.filter((i) => i.activo).map((i) => [`i${i.id}`, i.nombre, i.unidad]), ...lista.platos.filter((x) => x.tipo === "elaboracion" && x.activo && x.id !== id).map((x) => [`e${x.id}`, `${x.nombre} (elaboración)`, x.unidad])].sort((a, b) => a[1].localeCompare(b[1], "es"));
  if (!opciones.length) return abreDialogo(h("div", { class: "vacio-grande" }, h("strong", {}, "Primero, los ingredientes"), h("span", {}, "La receta se monta con ellos y de ahí salen los alérgenos."), h("button", { type: "button", onclick: () => { cierraDialogo(); vaACarta("ingredientes")(); } }, "Ir a los ingredientes")));
  const cajaLineas = h("div", { class: "lineas-receta" }), cajaPuede = h("div", {});
  const nuevaLinea = (ln) => {
    const clave = ln ? (ln.ingrediente_id ? `i${ln.ingrediente_id}` : `e${ln.elaboracion_id}`) : "";
    const unidad = h("span", { class: "unidad-receta" }, (opciones.find((o) => o[0] === clave) || [])[2] || "");
    const sel = h("select", { "aria-label": "Ingrediente", required: true, onchange: () => { unidad.textContent = (opciones.find((o) => o[0] === sel.value) || [])[2] || ""; } }, h("option", { value: "" }, "Elige…"), opciones.map((o) => h("option", { value: o[0], selected: o[0] === clave }, o[1])));
    const fila = h("div", { class: "linea-receta" }, sel, h("span", { class: "cantidad-receta" }, h("input", { inputmode: "decimal", "aria-label": "Cantidad limpia", placeholder: "Cantidad", required: true, value: ln ? cantidad(ln.cantidad_d).replace(/\./g, "") : "" }), unidad),
      h("span", { class: "cantidad-receta" }, h("input", { inputmode: "decimal", "aria-label": "Merma en %", placeholder: "Merma", value: ln && ln.merma_bp ? String(ln.merma_bp / 100).replace(".", ",") : "" }), "%"),
      h("span", { class: "coste-receta" }, ln ? (ln.sin_precio ? "Sin precio" : euros(ln.coste_cent)) : ""), h("button", { type: "button", class: "enlace", "aria-label": "Quitar esta línea", onclick: () => fila.remove() }, "Quitar"));
    cajaLineas.append(fila);
  };
  const nuevoPuede = (x) => {
    const fila = h("div", { class: "linea-puede" }, h("select", { "aria-label": "Puede contener" }, ing.alergenos.map((a) => h("option", { value: a.codigo, selected: x && x.codigo === a.codigo }, a.nombre))), h("input", { "aria-label": "Por qué", placeholder: "Por qué: se hace en la misma mesa que…", minlength: 5, maxlength: 200, required: true, value: x ? x.motivo : "" }), h("button", { type: "button", class: "enlace", onclick: () => fila.remove() }, "Quitar"));
    cajaPuede.append(fila);
  };
  (p ? p.lineas : [null]).forEach(nuevaLinea);
  (p ? p.puede : []).forEach(nuevoPuede);
  const cats = [...new Set(lista.platos.map((x) => x.categoria).filter(Boolean))];
  const tipo = h("select", { name: "tipo", disabled: !!p, onchange: () => pone() }, h("option", { value: "plato" }, "Un plato de la carta"), h("option", { value: "elaboracion", selected: p && p.tipo === "elaboracion" }, "Una elaboración (salsa, masa, caldo…)"));
  const soloPlato = h("div", {}, h("div", { class: "fila" }, h("label", {}, "Apartado de la carta", h("input", { name: "categoria", list: "apartados-carta", maxlength: 40, value: p && p.categoria || "" }), h("datalist", { id: "apartados-carta" }, cats.map((c) => h("option", { value: c })))),
    campoImporte("precio", "Precio en la carta, con IVA", p ? p.precio_cent : null)), h("label", {}, "Descripción (opcional)", h("input", { name: "descripcion", maxlength: 300, value: p && p.descripcion || "" })));
  const soloElab = h("label", {}, "En qué se mide", h("select", { name: "unidad" }, [["g", "Gramos"], ["ml", "Mililitros"], ["ud", "Unidades"]].map(([k, t]) => h("option", { value: k, selected: p && p.unidad === k }, t))));
  const textoRinde = h("span", {}, "Raciones que salen");
  const enCarta = interruptor("En la carta", p ? p.en_carta : true, null, { name: "en_carta" });
  const pone = () => { const e = tipo.value === "elaboracion"; soloPlato.hidden = e; soloElab.hidden = !e; enCarta.hidden = e; textoRinde.textContent = e ? "Cuánto sale" : "Raciones que salen"; };
  const form = h("form", { class: "form-animal dialogo-ancho" }, h("div", { class: "cabecera-dialogo" }, h("h2", {}, p ? p.nombre : "Nuevo plato")),
    p ? h("div", { class: "resumen-plato" }, p.tipo === "plato" ? [h("div", {}, h("span", { class: "tenue" }, "Cuesta la ración"), h("strong", {}, euros(p.cuentas.coste_cent))), h("div", {}, h("span", { class: "tenue" }, "Deja, sin IVA"), h("strong", {}, p.cuentas.deja_cent === null ? "—" : euros(p.cuentas.deja_cent))), h("div", {}, h("span", { class: "tenue" }, "Margen"), h("strong", { class: p.cuentas.margen_bajo ? "texto-aviso" : null }, p.cuentas.margen_bp === null ? "—" : porciento(p.cuentas.margen_bp)))] : h("div", {}, h("span", { class: "tenue" }, `Cuesta el ${{ g: "kilo", ml: "litro", ud: "unidad" }[p.unidad]}`), h("strong", {}, euros(p.cuentas.coste_kilo_cent))),
      h("div", { class: "ancho" }, h("span", { class: "tenue" }, "Alérgenos que hereda"), chipsAlergenos(p.alergenos))) : null,
    h("div", { class: "fila" }, h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 80, value: p ? p.nombre : "" })), p ? null : h("label", {}, "Qué es", tipo)), soloPlato,
    h("div", { class: "fila" }, h("label", {}, textoRinde, h("input", { name: "rinde", inputmode: "decimal", required: true, value: p ? cantidad(p.rinde_d).replace(/\./g, "") : "1" })), soloElab),
    h("h3", {}, "Receta"), h("p", { class: "tenue pequeno" }, "Cantidades ya limpias, para todo lo que sale. La merma es lo que se tira al prepararlo."), cajaLineas, h("button", { type: "button", class: "secundario", onclick: () => nuevaLinea(null) }, "Añadir ingrediente"),
    h("h3", {}, "Puede contener"), h("p", { class: "tenue pequeno" }, "Para el contacto entre alimentos: misma freidora, misma mesa. Lo que lleva de verdad sale solo de los ingredientes y no se quita aquí."), cajaPuede, h("button", { type: "button", class: "secundario", onclick: () => nuevoPuede(null) }, "Añadir aviso"),
    h("div", { class: "fila-interruptores" }, enCarta), botonesDialogo("Guardar"));
  pone();
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const dec = (t, que) => { const d = leeGramos(t); if (d === null || d < 1) throw new Error(`${que}: escribe una cantidad, por ejemplo 200.`); return d; };
    const plato = tipo.value === "plato", precio = plato ? importe(form, "precio", "El precio", false) : null;
    const datos = { nombre: valor(form, "nombre"), tipo: tipo.value, categoria: plato ? valor(form, "categoria") || null : null, descripcion: plato ? valor(form, "descripcion") || null : null, rinde_d: dec(valor(form, "rinde"), "Lo que sale"), unidad: plato ? null : valor(form, "unidad"), precio_cent: precio, en_carta: plato && form.elements.en_carta.checked, activo: true,
      lineas: [...cajaLineas.children].map((f) => { const s = f.querySelector("select"), [c, m] = f.querySelectorAll("input"); if (!s.value) throw new Error("Elige el ingrediente de cada línea o quítala."); return { [s.value[0] === "i" ? "ingrediente_id" : "elaboracion_id"]: Number(s.value.slice(1)), cantidad_d: dec(c.value, "La cantidad"), merma_bp: aPuntos(m.value, "La merma") || 0 }; }),
      puede: [...cajaPuede.children].map((f) => ({ codigo: Number(f.querySelector("select").value), motivo: f.querySelector("input").value })), huella_vista: p ? p.huella : null };
    await api(p ? "PUT" : "POST", p ? `/api/carta/platos/${p.id}` : "/api/carta/platos", datos);
    cierraDialogo(); avisa(`${datos.nombre}: guardado.`); await pintaCarta();
  }));
  abreDialogo(form);
}

// ---------- ingredientes ----------
async function pintaIngredientes(barra) {
  const r = await api("GET", "/api/carta/ingredientes");
  const f = estado.filtroIng || (estado.filtroIng = { ver: "todos", q: "" }), cuerpo = h("div", { class: "tarjeta" });
  const filtros = { todos: ["Todos", (i) => i.activo], falta: ["Sin revisar", (i) => i.activo && !i.revisado_en], sube: ["Han subido", (i) => i.activo && i.subida_bp > 0], retirados: ["Retirados", (i) => !i.activo] };
  const dibuja = () => {
    const l = r.ingredientes.filter(filtros[f.ver][1]).filter((i) => i.nombre.toLowerCase().includes(f.q.toLowerCase()));
    cuerpo.replaceChildren(l.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "Ingrediente"), h("th", {}, "Alérgenos"), h("th", {}, "Última compra"), h("th", { class: "num" }, "Precio"))),
      h("tbody", {}, l.map((i) => filaClicable({}, () => dialogoIngrediente(i, r), h("td", {}, h("strong", {}, i.nombre), h("span", { class: "tenue pequeno bloque" }, i.en.length ? `En ${plural(i.en.length, "receta", "recetas")}` : "En ninguna receta")),
        h("td", {}, i.revisado_en ? chipsAlergenos({ lleva: i.alergenos.filter((a) => a.tipo === "contiene"), puede: i.alergenos.filter((a) => a.tipo === "puede").map((a) => ({ ...a, motivos: ["Lo dice su etiqueta"] })), sin_revisar: [] }) : h("span", { class: "alergeno falta" }, "Sin revisar")),
        h("td", {}, i.precio ? [i.precio.proveedor, h("span", { class: "tenue pequeno bloque" }, `${i.precio.formato} · ${fecha(i.precio.fecha)}`)] : h("span", { class: "tenue" }, "Sin precio")),
        h("td", { class: "num" }, i.precio ? h("strong", {}, euros(i.precio.precio_cent)) : "", i.subida_bp ? h("span", { class: `pequeno bloque ${i.subida_bp > 0 ? "error" : "texto-ok"}` }, `${i.subida_bp > 0 ? "Sube" : "Baja"} un ${porciento(Math.abs(i.subida_bp))}`) : null))))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, f.q || f.ver !== "todos" ? "Ninguno con ese filtro" : "Todavía no hay ingredientes"), f.ver === "todos" && !f.q ? h("button", { type: "button", onclick: dialogoIngredienteNuevo }, "Añadir el primero") : null));
  };
  dibuja();
  pinta(cabeceraHosteleria("Ingredientes", "Lo que lleva cada uno, mirando su etiqueta, y lo que cuesta.", h("button", { type: "button", onclick: dialogoIngredienteNuevo }, "Nuevo ingrediente")), barra,
    h("div", { class: "filtros-obras" }, h("div", { class: "chips", role: "group", "aria-label": "Qué ingredientes ver" }, Object.entries(filtros).map(([k, [t, cumple]]) => h("button", { type: "button", class: `chip${f.ver === k ? " activa" : ""}`, "aria-pressed": String(f.ver === k), onclick: () => { f.ver = k; pintaCarta(); } }, t, h("span", { class: "cuenta" }, String(r.ingredientes.filter(cumple).length))))),
      h("input", { type: "search", placeholder: "Buscar un ingrediente", "aria-label": "Buscar un ingrediente", value: f.q, oninput: (ev) => { f.q = ev.target.value; dibuja(); } })), cuerpo);
}
function dialogoIngredienteNuevo() {
  ventana("Nuevo ingrediente", null, [h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 80 })), h("label", {}, "Se mide en", h("select", { name: "unidad" }, h("option", { value: "g" }, "Gramos"), h("option", { value: "ml" }, "Mililitros"), h("option", { value: "ud" }, "Unidades"))),
    h("p", { class: "tenue pequeno" }, "Sale «sin revisar» hasta que alguien mire su etiqueta y marque lo que lleva.")], "Añadir", async (form) => {
    const n = await api("POST", "/api/carta/ingredientes", { nombre: valor(form, "nombre"), unidad: valor(form, "unidad") });
    const r = await api("GET", "/api/carta/ingredientes");
    cierraDialogo(); await pintaCarta(); dialogoIngrediente(r.ingredientes.find((i) => i.id === n.id), r);
  });
}
function dialogoIngrediente(i, r) {
  const ya = new Map((i.revisado_en ? i.alergenos : i.antes).map((a) => [a.codigo, a]));
  const filas = r.alergenos.map((a) => {
    const x = ya.get(a.codigo), cuales = a.cuales.length ? h("div", { class: "chips cuales" }, a.cuales.map((c) => h("label", { class: "casilla" }, h("input", { type: "checkbox", value: c, checked: x && x.cuales.includes(c) }), c))) : null;
    const sel = h("select", { "aria-label": a.nombre, onchange: () => { if (cuales) cuales.hidden = !sel.value; fila.classList.toggle("marcado", !!sel.value); } }, h("option", { value: "" }, "No"), h("option", { value: "contiene", selected: x && x.tipo === "contiene" }, "Lo lleva"), h("option", { value: "puede", selected: x && x.tipo === "puede" }, "Puede contenerlo"));
    if (cuales) cuales.hidden = !x;
    const fila = h("div", { class: `fila-alergeno${x ? " marcado" : ""}`, "data-codigo": a.codigo }, h("div", {}, h("strong", {}, a.nombre), a.salvo ? h("span", { class: "tenue pequeno bloque" }, a.salvo) : null), sel, cuales);
    return fila;
  });
  // Quitar un alérgeno con género del anterior todavía en la cámara haría que la carta dijera que no lo lleva.
  const ojo = h("div", { class: "alerta", role: "alert", hidden: true }), guarda = h("button", { type: "button" }, i.revisado_en ? "Guardar alérgenos" : "He mirado la etiqueta: guardar");
  let avisado = "";
  const quitados = (l) => [...ya.values()].filter((a) => { const n = l.find((x) => x.codigo === a.codigo); return !n || (a.tipo === "contiene" && n.tipo !== "contiene") || a.cuales.some((c) => !n.cuales.includes(c)); }).map((a) => a.nombre.toLowerCase());
  const guardaAlergenos = intenta(async () => {
    const alergenos = filas.filter((f) => f.querySelector("select").value).map((f) => ({ codigo: Number(f.dataset.codigo), tipo: f.querySelector("select").value, cuales: [...f.querySelectorAll("input:checked")].map((c) => c.value) }));
    const fuera = quitados(alergenos).join(", ");
    if (fuera && fuera !== avisado) {
      avisado = fuera; ojo.hidden = false; guarda.textContent = "No queda nada del anterior: guardar";
      ojo.textContent = `Quitas: ${fuera}. ¿Queda en la cocina algo del producto de antes? Si queda, déjalo marcado hasta que se acabe: la carta diría que no lo lleva y se serviría igual.`;
      return ojo.scrollIntoView({ block: "nearest" });
    }
    await api("PUT", `/api/carta/ingredientes/${i.id}/alergenos`, { alergenos, huella_vista: i.huella });
    cierraDialogo(); avisa(`${i.nombre}: alérgenos revisados. La carta ya está al día.`); await pintaCarta();
  });
  guarda.addEventListener("click", guardaAlergenos);
  const formPrecio = h("form", {}, h("div", { class: "fila" }, h("label", {}, "Proveedor", h("input", { name: "proveedor", required: true, maxlength: 80, value: i.precio ? i.precio.proveedor : "" })), h("label", {}, "Cómo viene", h("input", { name: "formato", required: true, maxlength: 60, placeholder: "Caja de 6 kg", value: i.precio ? i.precio.formato : "" }))),
    h("div", { class: "fila" }, h("label", {}, `Cuánto trae (${i.unidad})`, h("input", { name: "cantidad", required: true, inputmode: "decimal", value: i.precio ? cantidad(i.precio.cantidad_d).replace(/\./g, "") : "" })), campoImporte("precio", "Precio, sin IVA", null, { required: true })), campoDia("fecha", "Fecha del albarán", hoyISO()),
    h("div", { class: "acciones" }, h("button", { type: "submit", class: "secundario" }, "Apuntar el precio")));
  formPrecio.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const d = leeGramos(valor(formPrecio, "cantidad"));
    if (!d || d < 1) throw new Error("Di cuánto trae, por ejemplo 6000.");
    const x = await api("POST", `/api/carta/ingredientes/${i.id}/precios`, { proveedor: valor(formPrecio, "proveedor"), formato: valor(formPrecio, "formato"), cantidad_d: d, precio_cent: importe(formPrecio, "precio", "El precio"), fecha: valor(formPrecio, "fecha") });
    cierraDialogo(); avisa(x.revisar ? `${i.nombre} viene de otro proveedor: mira su etiqueta y revisa los alérgenos.` : "Precio apuntado. Los costes ya están al día.", x.revisar); await pintaCarta();
  }));
  abreDialogo(h("div", { class: "dialogo-ancho" }, h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, i.revisado_en ? `Revisado por ${i.revisado_por} el ${fecha(i.revisado_en)}` : "Sin revisar"), h("h2", {}, i.nombre))),
    !i.revisado_en ? h("div", { class: "alerta" }, i.antes.length || i.precios.length > 1 ? "Cambió de proveedor: es otro producto. Mira su etiqueta antes de guardar; lo marcado es lo que llevaba el anterior." : "Mira su etiqueta o su ficha y marca lo que lleva. Si no lleva ninguno, guarda sin marcar nada.") : null,
    h("h3", {}, "Alérgenos"), h("div", { class: "lista-alergenos" }, filas), ojo, h("div", { class: "acciones" }, guarda),
    h("div", { class: "seccion-dialogo" }, h("h3", {}, "Compras"), i.precios.length ? h("table", {}, h("tbody", {}, i.precios.map((p) => h("tr", {}, h("td", {}, fecha(p.fecha)), h("td", {}, `${p.proveedor} · ${p.formato}`), h("td", { class: "num" }, euros(p.precio_cent)))))) : null, h("details", { class: "mas-datos", open: !i.precios.length }, h("summary", {}, "Apuntar una compra"), formPrecio)),
    h("p", { class: "tenue pequeno" }, i.en.length ? `Está en: ${i.en.join(", ")}.` : "No está en ninguna receta."),
    h("div", { class: "acciones" }, i.activo && !i.en.length ? h("button", { type: "button", class: "secundario peligro-suave", onclick: intenta(async () => { await api("PATCH", `/api/carta/ingredientes/${i.id}`, { activo: false }); cierraDialogo(); await pintaCarta(); }) }, "Retirar") : null,
      !i.activo ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await api("PATCH", `/api/carta/ingredientes/${i.id}`, { activo: true }); cierraDialogo(); await pintaCarta(); }) }, "Volver a usarlo") : null, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"))));
}

// ---------- la cocina ----------
const SUB_COCINA = [["ronda", "Temperaturas"], ["procesos", "Enfriar y calentar"], ["limpieza", "Limpieza"], ["testigos", "Comidas testigo"], ["plan", "Plan del local"], ["carpeta", "Inspección"]];
async function pintaCocina() {
  if (!SUB_COCINA.some(([k]) => k === estado.subCocina)) estado.subCocina = "ronda";
  const barra = pestanasHosteleria(SUB_COCINA, "subCocina", pintaCocina, "Cocina");
  await { ronda: pintaRonda, procesos: pintaProcesos, limpieza: pintaLimpiezaCocina, testigos: pintaTestigos, plan: pintaPlanCocina, carpeta: pintaCarpeta }[estado.subCocina](barra);
}
function vaACocina(sub) { return () => { estado.subCocina = sub; muestra("cocina"); }; }
const ESTADO_PUNTO = { bien: ["Bien", "ok"], fuera: ["Fuera, con medida", "aviso"], falta_medida: ["Fuera de límite", "mal"], tarde: ["Sin apuntar", "mal"], pendiente: ["Pendiente", "gris"] };

function campoTemp(p) {
  const congela = p.max_d !== null && p.max_d < 0;
  const input = h("input", { inputmode: "decimal", autocomplete: "off", "aria-label": `Temperatura de ${p.nombre}`, placeholder: congela ? "−18,0" : "0,0", "data-signo": congela ? "-" : "" });
  const base = p.max_d !== null ? Math.min(p.max_d, congela ? -180 : p.max_d) : p.min_d;
  const suma = (n) => () => { const v = aDecimas(input.value); let d = v === null ? base : (congela && v > 0 ? -v : v) + n; input.value = (d / 10).toFixed(1).replace(".", ",").replace("-", "−"); };
  return { input, congela, caja: h("div", { class: "campo-temp" }, h("button", { type: "button", class: "secundario", "aria-label": "Medio grado menos", onclick: suma(-5) }, "−"), h("span", {}, input, h("i", {}, "°C")), h("button", { type: "button", class: "secundario", "aria-label": "Medio grado más", onclick: suma(5) }, "+")) };
}
// Qué se hizo con una lectura fuera de límite. Vale para la de ahora y para la que se quedó sin decir otro día.
function queHasHecho(id, medidas, aviso) {
  const otra = h("input", { "aria-label": "Otra medida", placeholder: "Otra cosa", maxlength: 300 });
  const pon = (t) => intenta(async () => { await api("POST", `/api/cocina/lecturas/${id}/medida`, { texto: typeof t === "string" ? t : otra.value }); avisa(aviso); await pintaCocina(); });
  return h("div", { class: "que-has-hecho" }, h("strong", {}, "¿Qué has hecho?"), medidas.map((m) => h("button", { type: "button", class: "secundario", onclick: pon(m) }, m)), h("div", { class: "otra-medida" }, otra, h("button", { type: "button", class: "secundario", onclick: pon(null) }, "Guardar")));
}
// Si la medida se escribió otro día, se dice cuándo: en una inspección no puede parecer apuntada en el momento.
const medidaConFecha = (x) => x.medida && x.medida_en && x.medida_en.slice(0, 10) !== x.momento.slice(0, 10) ? `${x.medida} (apuntado después, el ${fecha(x.medida_en)})` : x.medida;
function tarjetaPunto(p, medidas) {
  const u = p.lecturas[p.lecturas.length - 1], [texto, tono] = ESTADO_PUNTO[p.estado];
  const manda = async (t, nota) => {
    const r = await api("POST", "/api/cocina/lecturas", { punto_id: p.punto_id, turno: p.turno, valor_d: leeTemp(t.input, t.congela), nota: nota || null });
    if (!r.fuera) avisa(`${p.nombre}: apuntado.`); else avisa(`${p.nombre} está fuera de su límite. Di qué has hecho.`, true);
    await pintaCocina();
  };
  const formulario = (conNota) => {
    const t = campoTemp(p), nota = conNota ? h("input", { "aria-label": "Por qué la repites", placeholder: "Por qué la repites", maxlength: 200, required: true }) : null;
    const f = h("form", { class: "form-temp" }, t.caja, nota, h("button", { type: "submit", class: p.estado === "pendiente" ? "secundario" : null }, "Apuntar"));
    f.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await manda(t, nota ? nota.value : null); }));
    return f;
  };
  let pie = null;
  if (p.estado === "falta_medida") pie = queHasHecho(p.sin_medida_id, medidas, "Apuntado. Repite la lectura cuando puedas.");
  else if (!u) pie = formulario(false);
  else if (p.estado === "fuera") pie = formulario(false);
  else { const hueco = h("div", {}, h("button", { type: "button", class: "enlace", onclick: () => hueco.replaceChildren(formulario(true)) }, "Repetir la lectura")); pie = hueco; }
  return h("section", { class: `tarjeta punto-cocina ${p.estado}` }, h("div", { class: "titulo-bloque" }, h("h3", {}, p.nombre), h("span", { class: `pastilla ${tono}` }, texto)),
    h("p", { class: "tenue pequeno" }, `${p.limite} · antes de las ${p.tope}`), u ? h("p", { class: "temp-grande" }, grados(u.valor_d)) : null,
    p.lecturas.map((x) => h("p", { class: "tenue pequeno" }, `${horaDe(x.momento)} · ${nombreCorto(x.persona)} · ${grados(x.valor_d)}${x.nota ? ` · ${x.nota}` : ""}${x.medida ? ` · ${x.medida} (${nombreCorto(x.medida_por)})` : ""}`)), pie);
}
async function pintaRonda(barra) {
  const r = await api("GET", "/api/cocina"), hora = r.ahora.slice(11, 16);
  if (!r.rondas.length) {
    return pinta(cabeceraHosteleria("Cocina", fechaLarga(r.dia)), barra, h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Todavía no hay puntos de control"), h("span", {}, "Pon las cámaras, el congelador y el baño maría con su límite, y aquí sale la ronda de cada día."), esGestion() ? h("button", { type: "button", onclick: vaACocina("plan") }, "Hacer el plan") : null));
  }
  const ahora = r.rondas.filter((p) => ["falta_medida", "tarde", "fuera"].includes(p.estado)), siguientes = r.rondas.filter((p) => p.estado === "pendiente"), hechas = r.rondas.filter((p) => p.estado === "bien");
  const bloque = (t, l) => l.length ? [h("h2", { class: "titulo-ronda" }, t, h("span", { class: "cuenta" }, String(l.length))), h("div", { class: "rejilla-cocina" }, l.map((p) => tarjetaPunto(p, r.medidas)))] : null;
  pinta(cabeceraHosteleria("Cocina", `${fechaLarga(r.dia)} · ${r.rondas.filter((p) => p.lecturas.length).length} de ${r.rondas.length} lecturas hechas a las ${hora}`), barra,
    r.sin_medida_antes.length ? [h("h2", { class: "titulo-ronda" }, "De otros días, sin decir qué se hizo", h("span", { class: "cuenta" }, String(r.sin_medida_antes.length))), h("div", { class: "rejilla-cocina" }, r.sin_medida_antes.map((x) => h("section", { class: "tarjeta punto-cocina falta_medida" }, h("div", { class: "titulo-bloque" }, h("h3", {}, x.punto), h("span", { class: "pastilla mal" }, fecha(x.momento).slice(0, 5))),
      h("p", { class: "tenue pequeno" }, `${x.limite} · ${fecha(x.momento)}, ${nombreCorto(x.persona)}`), h("p", { class: "temp-grande" }, grados(x.valor_d)), queHasHecho(x.id, r.medidas, "Apuntado, con la fecha de hoy."))))] : null,
    bloque("Ahora", ahora), bloque(ahora.length ? "Después" : "Lo siguiente", siguientes), bloque("Hechas", hechas));
}

async function pintaProcesos(barra) {
  const r = await api("GET", "/api/cocina"), abiertos = r.procesos.filter((p) => !p.resultado), hechos = r.procesos.filter((p) => p.resultado);
  const empieza = (tipo) => {
    const enfria = tipo === "enfriar", t = campoTemp({ nombre: "ahora", max_d: null, min_d: 700 });
    ventana(enfria ? "Enfriar una comida" : "Recalentar una comida", null, [h("p", { class: "tenue" }, enfria ? "De 60 °C a 10 °C en menos de dos horas (RD 1086/2020, art. 30.6). La cuenta empieza al apuntarla." : "A 74 °C en el centro durante 15 segundos, en la hora siguiente a sacarla de la cámara (RD 1086/2020, art. 30.7)."), h("label", {}, "Qué es", h("input", { name: "nombre", required: true, maxlength: 80, placeholder: enfria ? "Caldo de cocido" : "Carrillera" })), enfria ? h("div", {}, h("span", { class: "etiqueta-campo" }, "Temperatura de ahora"), t.caja) : null], enfria ? "Empezar a enfriar" : "La acabo de sacar", async (form) => {
      await api("POST", "/api/cocina/procesos", { tipo, nombre: valor(form, "nombre"), valor_d: enfria ? leeTemp(t.input) : null }); cierraDialogo(); await pintaCocina();
    });
  };
  const tarjeta = (p) => {
    const enfria = p.tipo === "enfriar", t = campoTemp({ nombre: p.nombre, max_d: enfria ? 100 : null, min_d: enfria ? null : 740 }), quince = enfria ? null : h("label", { class: "casilla" }, h("input", { type: "checkbox" }), "Ha estado 15 segundos a esa temperatura");
    const cuenta = h("p", { class: "temp-grande" }), pone = () => { const m = Math.floor((new Date(p.tope) - (new Date(r.ahora).getTime() + (Date.now() - cargado))) / 60000); cuenta.textContent = m > 0 ? `Quedan ${minutosTexto(m)}` : "Se ha pasado el tiempo"; cuenta.classList.toggle("error", m <= 0); };
    const cargado = Date.now(); pone(); estado.relojesId.push(setInterval(pone, 15000));
    const f = h("form", { class: "form-temp" }, t.caja, quince, h("button", { type: "submit" }, "Apuntar"));
    f.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); const x = await api("POST", `/api/cocina/procesos/${p.id}/lecturas`, { valor_d: leeTemp(t.input), quince: quince ? quince.querySelector("input").checked : false }); avisa(x.terminado ? `${p.nombre}: a tiempo. Terminado.` : x.a_tiempo ? "Apuntado. Sigue hasta llegar a la temperatura." : `${p.nombre} no ha llegado a tiempo: hay que tirarlo.`, !x.a_tiempo); await pintaCocina(); }));
    return h("section", { class: `tarjeta punto-cocina ${p.fuera_de_tiempo ? "falta_medida" : ""}` }, h("div", { class: "titulo-bloque" }, h("h3", {}, p.nombre), h("span", { class: `pastilla ${p.fuera_de_tiempo ? "mal" : "aviso"}` }, enfria ? "Enfriando" : "Recalentando")), h("p", { class: "tenue pequeno" }, `${enfria ? "Hasta 10 °C" : "Hasta 74 °C"} antes de las ${horaDe(p.tope)} · empezó a las ${horaDe(p.inicio)}`), cuenta,
      p.lecturas.length ? h("p", { class: "tenue pequeno" }, p.lecturas.map((l) => `${horaDe(l.momento)}: ${grados(l.valor_d)}`).join(" · ")) : null, p.fuera_de_tiempo ? null : f,
      h("button", { type: "button", class: p.fuera_de_tiempo ? "peligro" : "enlace", onclick: () => ventana(`Tirar ${p.nombre.toLowerCase()}`, null, [h("label", {}, "Por qué", h("input", { name: "motivo", required: true, minlength: 3, maxlength: 300, value: p.fuera_de_tiempo ? "No llegó a la temperatura a tiempo" : "" }))], "Apuntar que se tira", async (form) => { await api("POST", `/api/cocina/procesos/${p.id}/descartar`, { texto: valor(form, "motivo") }); cierraDialogo(); await pintaCocina(); }) }, p.fuera_de_tiempo ? "Tirarlo y apuntarlo" : "Tirarlo"));
  };
  pinta(cabeceraHosteleria("Enfriar y calentar", "Con la cuenta atrás de cada comida y aviso si no llega.", h("button", { type: "button", class: "secundario", onclick: () => empieza("recalentar") }, "Recalentar"), h("button", { type: "button", onclick: () => empieza("enfriar") }, "Enfriar")), barra,
    abiertos.length ? h("div", { class: "rejilla-cocina" }, abiertos.map(tarjeta)) : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Nada en marcha"), h("span", {}, "Cuando saques una olla del fuego para guardarla, empieza aquí la cuenta.")),
    hechos.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Terminados hoy"), h("div", { class: "lista-hoy" }, hechos.map((p) => h("div", { class: "aviso-hoy" }, h("span", { class: `punto ${p.resultado === "bien" ? "verde" : "rojo"}` }), h("div", {}, h("strong", {}, p.nombre), h("span", { class: "tenue" }, p.resultado === "bien" ? `A tiempo, ${horaDe(p.fin)} · ${p.fin_por}` : `Se tiró: ${p.nota} · ${p.fin_por}`)))))) : null);
}

const CADA = { 1: "Cada día", 7: "Cada semana", 30: "Cada mes" };
async function pintaLimpiezaCocina(barra) {
  const r = await api("GET", "/api/cocina"), hechas = r.limpieza.filter((z) => z.hecha_hoy).length;
  pinta(cabeceraHosteleria("Limpieza", `${plural(hechas, "zona hecha", "zonas hechas")} hoy · ${plural(r.limpieza.filter((z) => z.pendiente).length, "toca", "tocan")} todavía`), barra,
    r.limpieza.length ? h("div", { class: "rejilla-cocina" }, r.limpieza.map((z) => h("section", { class: `tarjeta punto-cocina ${z.atrasada ? "tarde" : ""}` }, h("div", { class: "titulo-bloque" }, h("h3", {}, z.nombre), h("span", { class: `pastilla ${z.hecha_hoy ? "ok" : z.atrasada ? "mal" : z.pendiente ? "aviso" : "gris"}` }, z.hecha_hoy ? "Hecha" : z.atrasada ? "Atrasada" : z.pendiente ? "Toca hoy" : `El ${fecha(z.toca).slice(0, 5)}`)),
      h("p", { class: "pequeno" }, z.como), h("p", { class: "tenue pequeno" }, [CADA[z.cada_dias], z.ultima ? `última: ${fecha(z.ultima.momento)}, ${nombreCorto(z.ultima.persona)}` : "todavía ninguna"].join(" · ")),
      z.hecha_hoy ? null : h("button", { type: "button", class: z.pendiente ? null : "secundario", onclick: intenta(async () => { await api("POST", "/api/cocina/limpieza", { zona_id: z.id }); avisa(`${z.nombre}: hecha por ${estado.yo.nombre.split(" ")[0]}.`); await pintaCocina(); }) }, "La he limpiado yo")))) : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "El plan no tiene zonas de limpieza"), esGestion() ? h("button", { type: "button", onclick: vaACocina("plan") }, "Ponerlas") : null));
}

async function pintaTestigos(barra) {
  const r = await api("GET", "/api/cocina");
  const nueva = () => ventana("Guardar comida testigo", null, [h("label", {}, "Plato", h("input", { name: "plato", required: true, maxlength: 80 })), h("label", {}, "Para qué servicio", h("input", { name: "motivo", required: true, maxlength: 120, placeholder: "Boda, 80 personas" })), h("div", { class: "fila" }, h("label", {}, "Gramos (100 como mínimo)", h("input", { name: "gramos", type: "number", min: 100, max: 5000, value: 150, required: true })), desplegable("donde", "Dónde se guarda", { nevera: "Nevera, 4 °C o menos", congelador: "Congelador, −18 °C" }, "nevera"))], "Guardar siete días", async (form) => {
    await api("POST", "/api/cocina/testigos", { plato: valor(form, "plato"), motivo: valor(form, "motivo"), gramos: Number(valor(form, "gramos")), donde: valor(form, "donde") }); cierraDialogo(); await pintaCocina();
  });
  pinta(cabeceraHosteleria("Comidas testigo", "Una ración de cada plato, guardada siete días por si alguien enferma.", h("button", { type: "button", onclick: nueva }, "Guardar una")), barra,
    h("div", { class: "alerta suave" }, "Solo hacen falta en comedores colectivos, colectividades, caterings y encargos para más de 40 personas (RD 1086/2020, art. 30.8 a 30.10). En el servicio normal, no."),
    r.testigos.length ? h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Plato"), h("th", {}, "Del día"), h("th", {}, "Dónde"), h("th", {}, "Guardar hasta"), h("th", {}))), h("tbody", {}, r.testigos.map((t) => h("tr", {}, h("td", {}, h("strong", {}, t.plato), h("span", { class: "tenue pequeno bloque" }, `${t.motivo} · ${t.gramos} g`)), h("td", {}, fecha(t.fecha)), h("td", {}, t.donde === "nevera" ? "Nevera" : "Congelador"), h("td", {}, fecha(t.guardar_hasta)),
      h("td", { class: "num" }, t.se_puede_tirar ? h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => { await api("POST", `/api/cocina/testigos/${t.id}/tirar`); avisa("Apuntada como tirada."); await pintaCocina(); }) }, "Ya se puede tirar") : h("span", { class: "pastilla gris" }, "Guardada")))))))) : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "No hay ninguna guardada")));
}

async function pintaPlanCocina(barra) {
  const r = await api("GET", "/api/cocina/plan"), g = esGestion();
  const punto = (p) => {
    const regla = h("select", { name: "regla", onchange: () => pone() }, r.reglas.map((x) => h("option", { value: x.clave, selected: p && p.regla === x.clave }, x.limite ? `${x.texto}: ${x.limite[0].toLowerCase()}${x.limite.slice(1)}` : x.texto)));
    const nota = h("p", { class: "tenue pequeno" }), num = (d) => d === null || d === undefined ? "" : String(d / 10).replace(".", ",");
    const min = h("input", { name: "min", inputmode: "text", value: p ? num(p.min_d) : "" }), max = h("input", { name: "max", inputmode: "text", value: p ? num(p.max_d) : "" });
    const pone = (primera) => { const x = r.reglas.find((y) => y.clave === regla.value); nota.textContent = x.norma ? `${x.norma}. Puedes poner un límite más estricto, no más flojo.` : "El límite lo decide el plan de tu local."; if (!primera) { min.value = num(x.min_d); max.value = num(x.max_d); } };
    pone(!!p);
    ventana(p ? p.nombre : "Nuevo punto de control", null, [h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 60, placeholder: "Cámara de pescado", value: p ? p.nombre : "" })), h("label", {}, "Qué se guarda", regla), nota, h("div", { class: "fila" }, h("label", {}, "Mínimo (°C)", min), h("label", {}, "Máximo (°C)", max)), h("div", { class: "fila" }, h("label", {}, "Primera lectura, antes de las", h("input", { name: "hora_1", type: "time", required: true, value: p ? p.hora_1 : "10:00" })), h("label", {}, "Segunda (opcional)", h("input", { name: "hora_2", type: "time", value: p ? p.hora_2 || "" : "" }))), p ? interruptor("En el plan", !!p.activo, null, { name: "activo" }) : null], "Guardar", async (form) => {
      const lee = (n) => { const t = valor(form, n); if (!t) return null; const d = aDecimas(t); if (d === null) throw new Error(NOTA_TEMP); return d; };
      await api(p ? "PUT" : "POST", p ? `/api/cocina/plan/puntos/${p.id}` : "/api/cocina/plan/puntos", { nombre: valor(form, "nombre"), regla: regla.value, min_d: lee("min"), max_d: lee("max"), hora_1: valor(form, "hora_1"), hora_2: valor(form, "hora_2") || null, activo: p ? form.elements.activo.checked : true }); cierraDialogo(); await pintaCocina();
    });
  };
  const zona = (z) => ventana(z ? z.nombre : "Nueva zona de limpieza", null, [h("label", {}, "Qué se limpia", h("input", { name: "nombre", required: true, maxlength: 60, value: z ? z.nombre : "" })), h("label", {}, "Cómo", h("textarea", { name: "como", required: true, maxlength: 300, rows: 3 }, z ? z.como : "")), desplegable("cada", "Cada cuánto", CADA, z ? String(z.cada_dias) : "1"), z ? interruptor("En el plan", !!z.activo, null, { name: "activo" }) : null], "Guardar", async (form) => {
    await api(z ? "PUT" : "POST", z ? `/api/cocina/plan/zonas/${z.id}` : "/api/cocina/plan/zonas", { nombre: valor(form, "nombre"), como: valor(form, "como"), cada_dias: Number(valor(form, "cada")), activo: z ? form.elements.activo.checked : true }); cierraDialogo(); await pintaCocina();
  });
  const firma = () => ventana("Firmar el plan", null, [h("p", { class: "tenue" }, "Queda una copia de los puntos, los límites y la limpieza tal como están ahora, con tu nombre y la hora."), h("label", {}, "Persona responsable del plan", h("input", { name: "responsable", required: true, maxlength: 80, value: r.firma ? r.firma.responsable : estado.yo.nombre }))], "Firmar", async (form) => { await api("POST", "/api/cocina/plan/firma", { responsable: valor(form, "responsable") }); cierraDialogo(); avisa("Plan firmado."); await pintaCocina(); });
  const f = r.firma;
  pinta(cabeceraHosteleria("Plan del local", "Qué se mide, con qué límite y qué se limpia. El plan es tuyo: el programa no dice si cumples.", g ? h("button", { type: "button", class: f && f.al_dia ? "secundario" : null, onclick: firma }, f ? "Volver a firmar" : "Firmar el plan") : null), barra,
    h("div", { class: `alerta ${f && f.al_dia ? "ok" : ""}` }, !f ? "Todavía no lo ha firmado nadie." : f.al_dia ? `Firmado por ${f.responsable} el ${fecha(f.momento)}.` : `Ha cambiado desde que lo firmó ${f.responsable} el ${fecha(f.momento)}: hay que volver a firmarlo.`),
    h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Temperaturas"), g ? h("button", { type: "button", class: "secundario", onclick: () => punto(null) }, "Añadir") : null), h("div", { class: "tabla-desliza" }, h("table", { class: g ? "tabla-tickets" : null }, h("thead", {}, h("tr", {}, h("th", {}, "Punto"), h("th", {}, "Límite"), h("th", {}, "Cuándo"), h("th", {}, "De dónde sale"))), h("tbody", {}, r.puntos.map((p) => (g ? filaClicable : (a, b, ...c) => h("tr", a, ...c))({ class: p.activo ? null : "de-baja" }, () => punto(p), h("td", {}, h("strong", {}, p.nombre), h("span", { class: "tenue pequeno bloque" }, p.activo ? p.que : "Fuera del plan")), h("td", {}, p.limite), h("td", {}, [p.hora_1, p.hora_2].filter(Boolean).join(" y ")), h("td", {}, p.norma || "Plan del local"))))))),
    h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Limpieza"), g ? h("button", { type: "button", class: "secundario", onclick: () => zona(null) }, "Añadir") : null), h("div", { class: "tabla-desliza" }, h("table", { class: g ? "tabla-tickets" : null }, h("thead", {}, h("tr", {}, h("th", {}, "Zona"), h("th", {}, "Cómo"), h("th", {}, "Cada cuánto"))), h("tbody", {}, r.zonas.map((z) => (g ? filaClicable : (a, b, ...c) => h("tr", a, ...c))({ class: z.activo ? null : "de-baja" }, () => zona(z), h("td", {}, h("strong", {}, z.nombre)), h("td", {}, z.como), h("td", {}, z.activo ? CADA[z.cada_dias] : "Fuera del plan")))))))); 
}

async function pintaCarpeta(barra) {
  const hoyDia = hoyISO(), p = estado.periodoCarpeta || (estado.periodoCarpeta = { desde: `${hoyDia.slice(0, 8)}01`, hasta: hoyDia });
  const r = await api("GET", `/api/cocina/carpeta?desde=${p.desde}&hasta=${p.hasta}`), s = r.resumen;
  const doc = () => imprimeDocumento(documentoCarpeta(r));
  const cambia = (k) => (v) => { p[k] = v; if (p.desde <= p.hasta) pintaCocina(); };
  const kpi = (t, v, d, clase) => h("div", { class: `kpi estatico ${clase || ""}` }, h("span", { class: "tenue" }, t), h("strong", {}, v), h("span", { class: "detalle" }, d));
  pinta(cabeceraHosteleria("Para la inspección", "Todo lo apuntado en un periodo, listo para enseñar o imprimir.", h("button", { type: "button", onclick: doc }, "Ver e imprimir la carpeta")), barra,
    h("div", { class: "tarjeta" }, h("div", { class: "fila" }, h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Desde"), campoFecha("desde", p.desde, { etiqueta: "Desde", alCambiar: cambia("desde") })), h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Hasta"), campoFecha("hasta", p.hasta, { etiqueta: "Hasta", alCambiar: cambia("hasta") })))),
    h("div", { class: "kpis" }, kpi("Lecturas", String(s.lecturas), `${plural(s.fuera, "fuera de límite", "fuera de límite")}`), kpi("Sin medida apuntada", String(s.sin_medida), "Fuera de límite y sin decir qué se hizo", s.sin_medida ? "kpi-aviso" : ""), kpi("Mercancía recibida", String(s.recibido), `${plural(s.devuelto, "devuelta", "devueltas")}, ${s.recibido_fuera} fuera de límite`), kpi("Limpiezas", String(s.limpiezas), "Firmadas por quien las hizo"), kpi("Días sin lecturas", String(r.dias_sin_lecturas.length), r.dias_sin_lecturas.length ? "Salen en la carpeta" : "Ninguno", r.dias_sin_lecturas.length ? "kpi-aviso" : "")),
    h("section", { class: "tarjeta" }, h("h2", {}, "Fuera de límite"), r.lecturas.some((x) => x.fuera) ? h("div", { class: "tabla-desliza" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Cuándo"), h("th", {}, "Punto"), h("th", { class: "num" }, "Lectura"), h("th", {}, "Qué se hizo"), h("th", {}, "Quién"))), h("tbody", {}, r.lecturas.filter((x) => x.fuera).map((x) => h("tr", {}, h("td", {}, fecha(x.momento)), h("td", {}, h("strong", {}, x.punto), h("span", { class: "tenue pequeno bloque" }, x.limite)), h("td", { class: "num" }, grados(x.valor_d)), h("td", {}, medidaConFecha(x) || h("span", { class: "pastilla mal" }, "Falta")), h("td", {}, x.persona)))))) : h("p", { class: "tenue" }, "Ninguna en este periodo.")));
}
function documentoCarpeta(r) {
  const s = r.resumen, tabla = (cab, filas) => h("div", { class: "tabla-desliza" }, h("table", { class: "lineas-factura" }, h("thead", {}, h("tr", {}, cab.map((c) => h("th", {}, c)))), h("tbody", {}, filas.map((f) => h("tr", {}, f.map((c) => h("td", {}, c)))))));
  return h("article", { class: "documento-factura documento-carpeta" }, h("div", { class: "cabecera-doc" }, h("div", { class: "emisor" }, h("strong", {}, r.centro), h("span", {}, "Registros de cocina")), h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, "Periodo"), h("strong", {}, rangoFechas(r.desde, r.hasta)))),
    h("p", {}, r.firma ? `Plan firmado por ${r.firma.responsable} el ${fecha(r.firma.momento)}${r.firma.al_dia ? "." : ", y cambiado después sin volver a firmarlo."}` : "El plan del local no está firmado.", r.carta ? ` Carta con alérgenos: versión ${r.carta.numero}, del ${fecha(r.carta.momento)}.` : ""),
    h("p", {}, `${plural(s.lecturas, "lectura", "lecturas")} (${s.fuera} fuera de límite, ${s.sin_medida} sin medida apuntada), ${plural(s.limpiezas, "limpieza", "limpiezas")} y ${plural(s.procesos, "enfriado o recalentado", "enfriados y recalentados")}. ${plural(s.recibido, "producto recibido", "productos recibidos")} (${s.devuelto} devueltos, ${s.recibido_fuera} fuera de límite).`),
    r.dias_sin_lecturas.length ? h("p", { class: "alerta" }, `Días sin ninguna lectura: ${r.dias_sin_lecturas.map((d) => fecha(d).slice(0, 5)).join(", ")}.`) : null,
    h("h3", {}, "Temperaturas"), tabla(["Fecha y hora", "Punto", "Límite", "Lectura", "Medida o nota", "Quién"], r.lecturas.map((x) => [fecha(x.momento), x.punto, x.limite, h("strong", { class: x.fuera ? "error" : null }, grados(x.valor_d)), [medidaConFecha(x), x.nota].filter(Boolean).join(". ") || (x.fuera ? "Falta la medida" : ""), x.persona])),
    r.procesos.length ? [h("h3", {}, "Enfriados y recalentados"), tabla(["Empezó", "Qué", "Lecturas", "Cómo acabó", "Quién"], r.procesos.map((p) => [fecha(p.inicio), `${p.tipo === "enfriar" ? "Enfriar" : "Recalentar"}: ${p.nombre}`, p.lecturas.map((l) => `${horaDe(l.momento)}, ${grados(l.valor_d)}`).join("; "), p.resultado === "bien" ? "A tiempo" : p.resultado ? `Se tiró: ${p.nota}` : "En marcha", p.fin_por || p.persona]))] : null,
    r.recepcion.length ? [h("h3", {}, "Mercancía recibida"), tabla(["Fecha y hora", "Proveedor", "Producto", "Lote y fecha", "Temperatura", "Qué se hizo", "Quién"], r.recepcion.map((x) => [fecha(x.momento), [x.proveedor, x.albaran ? `albarán ${x.albaran}` : null].filter(Boolean).join(", "), `${x.nombre}${x.sustituto ? ` (llegó ${x.sustituto})` : ""}, ${cantidadUnidad(x.cantidad_d, x.unidad)}`, [x.lote || "Sin lote", x.fecha_limite ? `${x.fecha_tipo === "preferente" ? "cons. pref." : "cad."} ${fecha(x.fecha_limite)}` : null].filter(Boolean).join(", "), x.temp_d === null ? (x.limite ? "Sin medir" : "") : h("span", {}, h("strong", { class: x.fuera ? "error" : null }, grados(x.temp_d)), x.limite ? ` (${x.limite})` : ""), x.aceptado ? x.motivo ? `Aceptado: ${x.motivo}` : "Aceptado" : `Devuelto: ${x.motivo}`, x.persona])),
      r.recepcion_notas.map((n) => h("p", { class: "pequeno" }, `Nota a lo de ${n.proveedor} del ${fecha(n.recibido)}: ${n.texto} (${n.persona}, ${fecha(n.momento)}).`))] : null,
    r.limpieza.length ? [h("h3", {}, "Limpieza"), tabla(["Fecha y hora", "Zona", "Quién"], r.limpieza.map((z) => [fecha(z.momento), z.zona, z.persona]))] : null,
    r.testigos.length ? [h("h3", {}, "Comidas testigo"), tabla(["Fecha", "Plato", "Para", "Guardar hasta", "Se tiró"], r.testigos.map((t) => [fecha(t.fecha), t.plato, t.motivo, fecha(t.guardar_hasta), t.tirada_en ? fecha(t.tirada_en) : ""]))] : null,
    h("p", { class: "tenue pequeno" }, `Hecha el ${fecha(r.hecha_en)}. Huella de estos datos: ${r.huella}. El programa lleva los registros; el plan y su validez son del responsable del local.`));
}

// ---------- «Hoy» ----------
const ESTADO_HOY_TURNO = { dentro: ["Dentro", "ok"], pausa: ["En pausa", "conf"], falta: ["No ha fichado", "mal"], luego: ["Después", "gris"], hecho: ["Ya salió", "gris"], no_ficho: ["No fichó", "mal"] };
// Una fila por persona aunque el turno sea partido, con lo que más importa de sus tramos. La noche de ayer, aparte.
function genteDeHoy(turnos) {
  const orden = ["falta", "dentro", "pausa", "no_ficho", "luego", "hecho"], por = new Map();
  for (const t of turnos) {
    const clave = `${t.persona_id}|${t.ayer ? 1 : 0}`, x = por.get(clave);
    if (!x) por.set(clave, { ...t, horas: [`${t.ayer ? "Desde ayer, " : ""}${t.inicio}–${t.fin}`] });
    else { x.horas.push(`${t.inicio}–${t.fin}`); if (orden.indexOf(t.estado) < orden.indexOf(x.estado)) x.estado = t.estado; }
  }
  return [...por.values()];
}
function pintaHoyHosteleria(r) {
  const c = r.hosteleria.cocina, a = r.hosteleria.carta, al = r.hosteleria.almacen, tu = r.hosteleria.turnos, sa = r.hosteleria.sala, g = a.margen_bajo !== undefined;
  const caduca = al.caducan.filter((p) => !p.antigua), viejas = al.caducan.length - caduca.length;
  const kpi = (t, v, d, ir, clase) => h("button", { type: "button", class: `kpi ${clase || ""}`, onclick: ir }, h("span", { class: "tenue" }, t), h("strong", {}, v), h("span", { class: "detalle" }, d));
  const fila = (color, titulo, texto, boton, ir) => h("div", { class: "aviso-hoy" }, h("span", { class: `punto ${color}` }), h("div", {}, h("strong", {}, titulo), h("span", { class: "tenue" }, texto), boton ? h("button", { type: "button", class: "enlace", onclick: ir }, boton) : null));
  const atencion = [
    ...c.fuera.map((p) => { const u = p.lecturas[p.lecturas.length - 1]; return fila("rojo", `${p.nombre} a ${grados(u.valor_d)}`, `${p.limite} · ${horaDe(u.momento)}, ${nombreCorto(u.persona)}${p.estado === "falta_medida" ? " · falta decir qué se ha hecho" : " · con medida, falta repetir"}`, "Resolver", vaACocina("ronda")); }),
    ...(c.sin_medida_antes.length ? [fila("rojo", `${plural(c.sin_medida_antes.length, "lectura", "lecturas")} fuera de límite de otros días`, `Falta decir qué se hizo: ${c.sin_medida_antes.slice(0, 3).map((x) => `${x.punto}, ${fecha(x.momento).slice(0, 5)}`).join(" · ")}`, "Decirlo", vaACocina("ronda"))] : []),
    ...c.tarde.map((p) => fila("rojo", `${p.nombre}: sin apuntar`, `Tocaba antes de las ${p.tope}`, "Apuntar", vaACocina("ronda"))),
    ...c.procesos.map((p) => fila(p.fuera_de_tiempo ? "rojo" : "ambar", `${p.nombre}: ${p.fuera_de_tiempo ? "se ha pasado el tiempo" : `quedan ${minutosTexto(p.quedan_min)}`}`, p.tipo === "enfriar" ? "Tiene que bajar a 10 °C" : "Tiene que llegar a 74 °C", "Apuntar", vaACocina("procesos"))),
    ...a.sin_revisar.map((p) => fila("ambar", `${p.nombre}: alérgenos sin revisar`, `Falta mirar: ${p.faltan.join(", ").toLowerCase()}. En sala sale «Preguntar en cocina»`, g ? "Revisar" : null, () => { estado.filtroIng = { ver: "falta", q: "" }; vaACarta("ingredientes")(); })),
    ...(g ? tu.turnos.filter((t) => t.estado === "falta").map((t) => fila("rojo", `${nombreCorto(t.persona)} no ha fichado`, `Entraba ${t.ayer ? "ayer " : ""}a las ${t.inicio} en ${t.puesto.toLowerCase()}`, "Ver la semana", vaATurnos("semana"))) : []),
    ...sa.testigos.map((x) => fila("rojo", `${x.nombre}: ${x.personas} personas por encargo`, x.sin_menu ? "Toca guardar comida testigo y falta decir qué menú toman" : x.faltan ? `Falta la comida testigo de ${plural(x.faltan, "plato", "platos")}` : "Falta la comida testigo", "Ir a la reserva", vaASala("reservas"))),
    ...(sa.con_alergias.length ? [fila("azul", `${plural(sa.con_alergias.length, "mesa avisa", "mesas avisan")} de alergias`, sa.con_alergias.map((x) => `${x.hora}, ${x.nombre}: ${x.alergias.join(" y ").toLowerCase()}`).join(" · "), "Ver las reservas", vaASala("reservas"))] : []),
    ...(sa.por_avisar ? [fila("ambar", `${plural(sa.por_avisar, "reserva", "reservas")} de mañana sin confirmar`, "Se les escribe con un toque", "Escribirles", () => { estado.diaSala = sumarDias(r.dia, 1); vaASala("reservas")(); })] : []),
    ...(tu.mias ? [fila("ambar", `${plural(tu.mias, "corrección", "correcciones")} en tu registro de jornada`, "Di si estás de acuerdo", "Verlo", vaATurnos("mias"))] : []),
    ...(tu.peticiones ? [fila("ambar", `${plural(tu.peticiones, "persona pide", "personas piden")} corregir su registro`, "Falta contestar", "Verlo", vaATurnos("horas"))] : []),
    ...(tu.sin_cerrar && tu.sin_cerrar.length ? [fila("ambar", `${plural(tu.sin_cerrar.length, "jornada", "jornadas")} sin cerrar esta semana`, tu.sin_cerrar.slice(0, 3).map((x) => `${nombreCorto(x.persona)}, ${fecha(x.fecha).slice(0, 5)}: ${x.falta.toLowerCase()}`).join(" · "), "Corregir", vaATurnos("horas"))] : []),
    ...(tu.sin_publicar ? [fila("ambar", "La semana que viene está sin publicar", "El equipo todavía no sabe cuándo trabaja", "Ir al cuadrante", () => { estado.semanaTurnos = tu.sin_publicar; vaATurnos("semana")(); })] : []),
    ...(caduca.length ? [fila(caduca.some((p) => p.dias < 0) ? "rojo" : "ambar", caduca.length === 1 ? `${caduca[0].nombre}: ${cuandoCaduca(caduca[0]).toLowerCase()}` : `${caduca.length} partidas con la fecha encima`, caduca.slice(0, 4).map((p) => `${p.nombre}, ${fecha(p.fecha_limite).slice(0, 5)}`).join(" · ") + (caduca.length > 4 ? ` y ${caduca.length - 4} más` : ""), "Mirar si queda", vaAAlmacen("hay"))] : []),
    ...(viejas ? [fila("ambar", `${plural(viejas, "partida caducada", "partidas caducadas")} hace más de una semana`, "Nadie ha dicho si queda algo", "Mirar si queda", vaAAlmacen("hay"))] : []),
    ...(al.bajo && al.bajo.length ? [fila("ambar", `${plural(al.bajo.length, "ingrediente", "ingredientes")} bajo mínimos`, al.bajo.slice(0, 4).map((i) => i.nombre).join(", ") + (al.bajo.length > 4 ? ` y ${al.bajo.length - 4} más` : ""), "Ver qué pedir", vaAAlmacen("pedidos"))] : []),
    ...(al.sin_ventas ? [fila("ambar", `${plural(al.sin_ventas, "día", "días")} sin traer las ventas del TPV`, "Sin ellas, el almacén dice que hay más de lo que hay", "Traerlas", vaAAlmacen("ventas"))] : []),
    ...(al.preparados ? [fila("ambar", `${plural(al.preparados, "pedido", "pedidos")} sin mandar`, "Está escrito, pero nadie ha dicho que lo haya mandado", "Abrirlo", vaAAlmacen("pedidos"))] : []),
    ...(c.testigos_tirar.length ? [fila("azul", `${plural(c.testigos_tirar.length, "comida testigo", "comidas testigo")} para tirar`, "Ya han pasado los siete días", "Ver", vaACocina("testigos"))] : []),
    ...(c.firma && c.firma.al_dia ? [] : [fila("ambar", c.firma ? "El plan ha cambiado y falta firmarlo" : "El plan del local no está firmado", "Lo firma la persona responsable", g ? "Ir al plan" : null, vaACocina("plan"))]),
    r.copias && r.copias.aviso ? fila("ambar", r.copias.ultima ? `La última copia de seguridad es de ${haceCuanto(r.copias.dias)}` : "Todavía no hay ninguna copia de seguridad", "Si el ordenador se rompe, se pierde lo que no esté copiado.", esDireccion() ? "Hacer una copia ahora" : null, () => { estado.pestanaGestion = "copias"; muestra("gestion"); }) : null].filter(Boolean);
  const urge = (f) => [".punto.rojo", ".punto.ambar"].findIndex((q) => f.querySelector(q));  // lo rojo arriba; lo demás, en su orden
  atencion.sort((x, y) => (urge(x) < 0 ? 2 : urge(x)) - (urge(y) < 0 ? 2 : urge(y)));
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, `${saludo()}, ${estado.yo.nombre.split(" ")[0]}`), h("p", { class: "tenue" }, fechaLarga(r.dia))),
    h("div", { class: "acciones-cabecera" }, h("button", { type: "button", class: "secundario", onclick: vaACarta("mesa") }, "Alergias de una mesa"), h("button", { type: "button", onclick: vaACocina("ronda") }, "Apuntar temperaturas"))),
  h("div", { class: "kpis" }, kpi("Temperaturas", `${c.hechas} de ${c.lecturas}`, c.fuera.length ? `${c.fuera.length} fuera de límite` : c.tarde.length ? `${plural(c.tarde.length, "va", "van")} con retraso` : !c.lecturas ? "Nada en el plan de hoy" : "Ninguna fuera de límite", vaACocina("ronda"), c.fuera.length || c.tarde.length ? "kpi-aviso" : ""),
    kpi("Limpieza", `${c.limpieza_hecha} de ${c.limpieza_hecha + c.limpieza_pendiente.length}`, c.limpieza_pendiente.length ? `Falta: ${c.limpieza_pendiente[0].nombre.toLowerCase()}${c.limpieza_pendiente.length > 1 ? ` y ${c.limpieza_pendiente.length - 1} más` : ""}` : c.limpieza_hecha ? "Todo hecho" : "Nada en el plan de hoy", vaACocina("limpieza")),
    kpi("Platos en la carta", String(a.platos), a.version ? `Versión ${a.version.numero}, del ${fecha(a.version.momento).slice(0, 5)}` : "Sin carta", vaACarta("carta")),
    g ? kpi("Margen medio", a.margen_medio_bp === null ? "—" : porciento(a.margen_medio_bp), a.margen_bajo.length ? `${plural(a.margen_bajo.length, "plato deja", "platos dejan")} poco` : "Ninguno por debajo", vaACarta("platos")) : kpi("En marcha", String(c.procesos.length), "Enfriando o calentando", vaACocina("procesos"))),
  h("div", { class: "columnas" }, h("section", { class: "tarjeta" }, h("h2", {}, "Lo que necesita atención"), atencion.length ? h("div", { class: "lista-hoy" }, atencion) : h("p", { class: "tenue" }, "Nada pendiente. Todo apuntado y dentro de su límite.")),
    h("div", { class: "pila" }, h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Reservas de hoy"), h("button", { type: "button", class: "enlace", onclick: vaASala("reservas") }, "Ver todas")), sa.servicios.length ? h("div", { class: "lista-hoy" }, sa.servicios.map((x) => h("div", { class: "aviso-hoy" }, h("div", {}, h("strong", {}, `${x.nombre}: ${plural(x.personas, "persona", "personas")}`), h("span", { class: "tenue" }, [plural(x.reservas, "reserva", "reservas"), x.sin_mesa ? `${x.sin_mesa} sin mesa` : null, x.espera ? `${x.espera} en espera` : null].filter(Boolean).join(" · "))), h("span", { class: "pastilla gris empuja" }, `Desde las ${x.desde}`)))) : h("p", { class: "tenue" }, "Hoy no se abre.")),
      h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Quién entra hoy"), h("button", { type: "button", class: "enlace", onclick: vaATurnos("fichar") }, "Fichar")), tu.turnos.length ? h("div", { class: "lista-hoy" }, genteDeHoy(tu.turnos).map((t) => h("div", { class: "aviso-hoy" }, h("div", {}, h("strong", {}, nombreCorto(t.persona)), h("span", { class: "tenue" }, `${t.horas.join(" y ")} · ${t.puesto}`)), t.estado ? h("span", { class: `pastilla ${ESTADO_HOY_TURNO[t.estado][1]} empuja` }, ESTADO_HOY_TURNO[t.estado][0]) : null))) : h("p", { class: "tenue" }, tu.publicado ? "Hoy no trabaja nadie según el cuadrante." : "La semana no está publicada.")),
      al.llegan.length ? h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Llega hoy"), h("button", { type: "button", class: "enlace", onclick: vaAAlmacen("recibir") }, "Recibir")), h("div", { class: "lista-hoy" }, al.llegan.map((p) => h("div", { class: "aviso-hoy" }, h("div", {}, h("strong", {}, p.proveedor), h("span", { class: "tenue" }, plural(p.cosas, "producto", "productos"))), h("span", { class: `pastilla ${p.tarde ? "mal" : "gris"} empuja` }, p.tarde ? `Era para el ${fecha(p.para_dia).slice(0, 5)}` : p.para_dia ? "Hoy" : "Sin día"))))) : null,
      g ? h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Platos que dejan poco"), h("button", { type: "button", class: "enlace", onclick: vaACarta("platos") }, "Ver todos")), a.margen_bajo.length ? h("div", { class: "lista-hoy" }, a.margen_bajo.map((p) => h("div", { class: "aviso-hoy" }, h("div", {}, h("strong", {}, p.nombre), h("span", { class: "tenue" }, `Cuesta ${euros(p.coste_cent)} y deja ${euros(p.deja_cent)}`)), h("span", { class: "pastilla aviso empuja" }, porciento(p.margen_bp))))) : h("p", { class: "tenue" }, a.margen_min_bp === null ? "Pon el margen mínimo en Carta para que te avise." : `Todos dejan más del ${porciento(a.margen_min_bp)}.`)) : null,
      h("section", { class: "tarjeta" }, h("h2", {}, "Lo siguiente"), c.siguientes.length ? h("div", { class: "lista-hoy" }, c.siguientes.map((p) => h("div", { class: "aviso-hoy" }, h("div", {}, h("strong", {}, p.nombre), h("span", { class: "tenue" }, p.limite)), h("span", { class: "pastilla gris empuja" }, `Antes de las ${p.tope}`)))) : h("p", { class: "tenue" }, "No queda ninguna lectura hoy.")))));
}
