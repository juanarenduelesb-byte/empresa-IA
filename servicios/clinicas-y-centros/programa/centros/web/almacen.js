// Hostelería: compras y almacén (HO8, HO9 y HO11). Usa las ayudas de app.js, coches.js y hosteleria.js. El equipo recibe,
// cuenta y apunta lo que se tira; los precios, los mínimos y lo que «tendría» que haber no se los manda la API.
"use strict";

const SUB_ALMACEN = [["hay", "Lo que hay", false], ["pedidos", "Pedidos", true], ["recibir", "Recibir", false], ["contar", "Contar", false], ["mermas", "Lo que se tira", false], ["ventas", "Ventas y coste", true]];
async function pintaAlmacen() {
  const visibles = SUB_ALMACEN.filter(([, , g]) => !g || esGestion());
  if (!visibles.some(([k]) => k === estado.subAlmacen)) estado.subAlmacen = esGestion() ? "hay" : "recibir";
  const barra = pestanasHosteleria(visibles, "subAlmacen", pintaAlmacen, "Almacén");
  await { hay: pintaExistencias, pedidos: pintaPedidosCompra, recibir: pintaRecibir, contar: pintaContar, mermas: pintaMermas, ventas: pintaVentasTPV }[estado.subAlmacen](barra);
}
function vaAAlmacen(sub) { return () => { estado.subAlmacen = sub; muestra("almacen"); }; }

// Se escribe en kilos y litros, que es como se pesa y se compra; por dentro van décimas de gramo o de mililitro.
const UNIDAD_GRANDE = { g: "kg", ml: "l", ud: "ud", racion: "raciones" };
const VECES = { g: 10000, ml: 10000, ud: 10, racion: 10 };
function leeCantidadAlmacen(t, u, que) {
  const d = u === "ud" || u === "racion" ? leeGramos(t) : null;  // «1.500» huevos son mil quinientos; «1.500» kg, uno y medio
  const n = d === null ? Number(String(t).trim().replace(",", ".")) : d / 10;
  if (String(t).trim() === "" || !Number.isFinite(n) || n < 0) throw new Error(`${que}: escribe una cantidad en ${UNIDAD_GRANDE[u]}, por ejemplo ${u === "ud" || u === "racion" ? "12" : "2,5"}.`);
  return Math.round(n * VECES[u]);
}
function enGrande(d, u) { return String(Math.round(d / VECES[u] * 1000) / 1000).replace(".", ","); }
function campoCantidad(u, etiqueta, inicial, extra = {}) {
  const input = h("input", { inputmode: "decimal", autocomplete: "off", "aria-label": etiqueta, value: inicial === null || inicial === undefined ? "" : enGrande(inicial, u), ...extra });
  return { input, caja: h("span", { class: "campo-cantidad" }, input, h("i", {}, UNIDAD_GRANDE[u])) };
}
// «2 × Caja de 6 kg»; lo que se compra al peso, «5 kg».
function cuantoPedido(x) { return /^por /i.test(x.formato) ? cantidadUnidad(x.envases * x.cantidad_d, x.unidad) : `${x.envases} × ${x.formato}`; }
const kpiFijo = (t, v, d, clase) => h("div", { class: `kpi estatico ${clase || ""}` }, h("span", { class: "tenue" }, t), h("strong", {}, v), h("span", { class: "detalle" }, d));
const ESTADO_ALMACEN = { bien: ["Bien", "ok"], bajo: ["Bajo mínimos", "aviso"], recontar: ["Hay que contarlo", "mal"], sin_contar: ["Sin contar", "gris"] };
function cuandoCaduca(p) {
  const que = p.fecha_tipo === "preferente" ? "Consumo preferente" : "Caduca";
  return p.dias < 0 ? `${p.fecha_tipo === "preferente" ? "Pasó su fecha" : "Caducó"} hace ${plural(-p.dias, "día", "días")}` : p.dias === 0 ? `${que} hoy` : p.dias === 1 ? `${que} mañana` : `${que} en ${p.dias} días`;
}

// ---------- lo que hay ----------
function tarjetaPartidas(ps) {
  if (!ps.length) return null;
  const linea = (p) => h("div", { class: "aviso-hoy partida" }, h("span", { class: `punto ${p.dias < 0 ? "rojo" : "ambar"}` }),
    h("div", {}, h("strong", {}, p.nombre), h("span", { class: "tenue" }, [cuandoCaduca(p), `llegaron ${cantidadUnidad(p.cantidad_d, p.unidad)} el ${fecha(p.momento).slice(0, 5)}`, p.lote ? `lote ${p.lote}` : null].filter(Boolean).join(" · "))),
    h("span", { class: "botones-partida" }, h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await api("POST", `/api/almacen/partidas/${p.id}/cerrar`, {}); avisa(`${p.nombre}: apuntado que ya se gastó.`); await pintaAlmacen(); }) }, "Ya se gastó"),
      h("button", { type: "button", class: "secundario", onclick: () => tiraPartida(p) }, "Tirar lo que queda")));
  const deAhora = ps.filter((p) => !p.antigua), antiguas = ps.filter((p) => p.antigua);
  const titulo = `${plural(antiguas.length, "partida caducada", "partidas caducadas")} hace más de una semana`;
  const cierra = intenta(async () => {
    if (!await confirma("Ya no queda nada de estas partidas", [`${titulo}. Se apuntan como gastadas y dejan de salir.`, "Mira antes la cámara y la despensa: si queda algo, está caducado. Usa «Tirar lo que queda» en esa partida."], "Ya no queda nada")) return;
    const r = await api("POST", `/api/almacen/partidas/${antiguas[0].id}/cerrar`, { antiguas: antiguas.map((p) => p.id) }); avisa(`Apuntado: ${plural(r.cerradas, "partida gastada", "partidas gastadas")}.`); await pintaAlmacen();
  });
  return h("section", { class: "tarjeta" }, h("h2", {}, "Fechas que mirar"), h("p", { class: "tenue pequeno" }, "Lo recibido que caduca pronto. Deja de salir cuando alguien dice que ya no queda."),
    deAhora.length ? h("div", { class: "lista-hoy" }, deAhora.map(linea)) : null,
    antiguas.length ? h("details", { class: "bloque-plegable", open: !deAhora.length && antiguas.length < 6 || null }, h("summary", {}, titulo),
      h("p", { class: "tenue pequeno" }, "Casi siempre se gastaron y nadie lo apuntó."), h("div", { class: "lista-hoy" }, antiguas.slice(0, 50).map(linea)),
      antiguas.length > 50 ? h("p", { class: "tenue pequeno" }, `Y ${antiguas.length - 50} más.`) : null,
      esGestion() ? h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierra }, "Ya no queda nada de estas")) : null) : null);
}
function tiraPartida(p) {
  const c = campoCantidad(p.unidad, "Cuánto se tira", null, { name: "cuanto", required: true });
  ventana(`Tirar ${p.nombre.toLowerCase()}`, p.lote ? `Lote ${p.lote}` : null, [h("label", {}, "Cuánto queda y se tira", c.caja)], "Apuntar que se tira", async () => {
    await api("POST", `/api/almacen/partidas/${p.id}/cerrar`, { tirado_d: leeCantidadAlmacen(c.input.value, p.unidad, "Lo que se tira") }); cierraDialogo(); avisa("Apuntado."); await pintaAlmacen();
  });
}
async function pintaExistencias(barra) {
  const r = await api("GET", "/api/almacen"), g = esGestion(), l = r.ingredientes;
  const bajos = l.filter((i) => i.estado === "bajo"), dudas = l.filter((i) => ["sin_contar", "recontar"].includes(i.estado)), sinFicha = l.filter((i) => !i.conservacion);
  const f = estado.filtroAlmacen || (estado.filtroAlmacen = { ver: "todos", q: "" });
  const filtros = { todos: ["Todo", () => true], bajo: ["Bajo mínimos", (i) => i.estado === "bajo"], contar: ["Por contar", (i) => ["sin_contar", "recontar"].includes(i.estado)], ficha: ["Sin decir cómo se guarda", (i) => !i.conservacion] };
  if (!l.some(filtros[f.ver][1])) f.ver = "todos";
  const cuerpo = h("div", { class: "tarjeta" });
  const pastilla = (i) => h("span", { class: `pastilla ${ESTADO_ALMACEN[i.estado][1]}` }, ESTADO_ALMACEN[i.estado][0]);
  const dibuja = () => {
    const ver = l.filter(filtros[f.ver][1]).filter((i) => i.nombre.toLowerCase().includes(f.q.toLowerCase()));
    if (!ver.length) return cuerpo.replaceChildren(h("div", { class: "vacio-grande" }, h("strong", {}, l.length ? "Nada con ese filtro" : "Todavía no hay ingredientes"), l.length ? null : h("span", {}, "Se ponen en Carta › Ingredientes, con sus alérgenos y su precio.")));
    const nombre = (i) => h("td", {}, h("strong", {}, i.nombre), h("span", { class: "tenue pequeno bloque" }, i.conservacion ? `${r.conservacion[i.conservacion].split(",")[0]}${i.limite ? ` · ${i.limite}` : ""}` : "Falta decir cómo se guarda"));
    const fila = (i) => g ? filaClicable({}, () => dialogoFichaAlmacen(i, r), nombre(i),
      h("td", { class: "num" }, i.hay_d === null ? pastilla(i) : [h("strong", {}, i.hay_d < 0 ? "—" : cantidadUnidad(i.hay_d, i.unidad)), i.estado === "bien" ? null : h("span", { class: "bloque" }, pastilla(i))]),
      h("td", { class: "num" }, i.minimo_d === null ? h("span", { class: "tenue" }, "Sin poner") : cantidadUnidad(i.minimo_d, i.unidad)),
      h("td", { class: "num" }, i.uso_dia_d === null ? h("span", { class: "tenue pequeno" }, "Faltan recuentos") : [cantidadUnidad(i.uso_dia_d, i.unidad), i.quedan_dias === null ? null : h("span", { class: "tenue pequeno bloque" }, i.quedan_dias === 0 ? "no llega a un día" : `da para ${plural(i.quedan_dias, "día", "días")}`)]),
      h("td", { class: "num" }, i.en_camino_d ? cantidadUnidad(i.en_camino_d, i.unidad) : ""),
      h("td", { class: "num" }, i.valor_cent === null ? "" : euros(i.valor_cent))) : h("tr", {}, nombre(i), h("td", {}, i.contado_en ? fecha(i.contado_en).slice(0, 5) : ""), h("td", { class: "num" }, pastilla(i)));
    cuerpo.replaceChildren(h("div", { class: "tabla-desliza" }, h("table", { class: g ? "tabla-tickets tabla-almacen" : null }, h("thead", {}, h("tr", {}, h("th", {}, "Ingrediente"), g ? [h("th", { class: "num" }, "Hay"), h("th", { class: "num" }, "Mínimo"), h("th", { class: "num" }, "Sale al día"), h("th", { class: "num" }, "En camino"), h("th", { class: "num" }, "Vale")] : [h("th", {}, "Contado"), h("th", { class: "num" }, "Cómo está")])), h("tbody", {}, ver.map(fila)))));
  };
  dibuja();
  const valor = g ? l.reduce((a, i) => a + (i.valor_cent || 0), 0) : 0;
  pinta(cabeceraHosteleria("Lo que hay", g ? "Lo contado, más lo que ha entrado y menos lo que se ha tirado. Lo que gasta la cocina sale de las ventas que traigas o del siguiente recuento." : "Qué queda bien y qué está bajo mínimos.",
    h("button", { type: "button", class: g ? "secundario" : null, onclick: vaAAlmacen("contar") }, "Contar"), g ? h("button", { type: "button", onclick: vaAAlmacen("pedidos") }, "Qué pedir") : null), barra,
  h("div", { class: "kpis" }, kpiFijo("Bajo mínimos", String(bajos.length), bajos.length ? bajos.slice(0, 2).map((i) => i.nombre.toLowerCase()).join(", ") + (bajos.length > 2 ? ` y ${bajos.length - 2} más` : "") : "Ninguno", bajos.length ? "kpi-aviso" : ""),
    g ? kpiFijo("En el almacén", euros(valor), "Sin IVA, a la última compra") : null, kpiFijo("Fechas que mirar", String(r.partidas.length), r.partidas.length ? (r.partidas[0].antigua ? "Caducadas sin cerrar" : cuandoCaduca(r.partidas[0])) : "Nada caduca pronto", r.partidas.length ? "kpi-aviso" : ""), kpiFijo("Por contar", String(dudas.length), dudas.length ? "No se sabe cuánto hay" : "Todo contado")),
  g && sinFicha.length ? h("div", { class: "alerta" }, `${plural(sinFicha.length, "ingrediente no dice", "ingredientes no dicen")} cómo se guarda${sinFicha.length === 1 ? "" : "n"}: al recibirlo${sinFicha.length === 1 ? "" : "s"}, el programa no puede avisar de su temperatura.`) : null,
  tarjetaPartidas(r.partidas),
  h("div", { class: "filtros-obras" }, h("div", { class: "chips", role: "group", "aria-label": "Qué ver" }, Object.entries(filtros).filter(([k, [, c]]) => k === "todos" || l.some(c)).map(([k, [t, c]]) => h("button", { type: "button", class: `chip${f.ver === k ? " activa" : ""}`, "aria-pressed": String(f.ver === k), onclick: () => { f.ver = k; pintaAlmacen(); } }, t, h("span", { class: "cuenta" }, String(l.filter(c).length))))),
    h("input", { type: "search", placeholder: "Buscar un ingrediente", "aria-label": "Buscar un ingrediente", value: f.q, oninput: (ev) => { f.q = ev.target.value; dibuja(); } })), cuerpo);
}
function dialogoFichaAlmacen(i, r) {
  const como = h("select", { name: "como", onchange: () => pone() }, h("option", { value: "" }, "Sin decir"), Object.entries(r.conservacion).map(([k, t]) => h("option", { value: k, selected: i.conservacion === k }, t)));
  const frio = h("label", {}, "Máximo que dice la etiqueta (°C)", h("input", { name: "frio", inputmode: "text", value: i.frio_max_d === null ? "" : String(i.frio_max_d / 10).replace(".", ",") }));
  const nota = h("p", { class: "tenue pequeno" }), pone = () => { frio.hidden = como.value !== "frio"; nota.textContent = { "": "Mientras no se diga, al recibirlo no avisa de la temperatura.", ambiente: "No pide temperatura al recibirlo.", frio: "Pide la temperatura al recibirlo y avisa si pasa de la de la etiqueta." }[como.value] || "Pide la temperatura al recibirlo. El límite es el del RD 1021/2022, art. 4.1."; };
  const min = campoCantidad(i.unidad, "Mínimo", i.minimo_d, { name: "minimo" });
  pone();
  ventana(i.nombre, i.precio ? `${i.precio.proveedor} · ${i.precio.formato}` : "Sin precio de compra", [h("label", {}, "Cómo se guarda", como), frio, nota, h("label", {}, "No bajar de", min.caja), h("p", { class: "tenue pequeno" }, i.uso_dia_d ? `Salen unos ${cantidadUnidad(i.uso_dia_d, i.unidad)} al día, según los dos últimos recuentos. Vacío: no se propone pedirlo.` : "Vacío: no se propone pedirlo.")], "Guardar", async (form) => {
    let f = null;
    if (como.value === "frio") { f = aDecimas(valor(form, "frio")); if (f === null) throw new Error("Pon la temperatura máxima que dice su etiqueta."); }
    await api("PUT", `/api/almacen/ingredientes/${i.id}`, { conservacion: como.value || null, frio_max_d: f, minimo_d: valor(form, "minimo") ? leeCantidadAlmacen(valor(form, "minimo"), i.unidad, "El mínimo") : null });
    cierraDialogo(); avisa(`${i.nombre}: guardado.`); await pintaAlmacen();
  });
}

// ---------- pedidos ----------
const ESTADO_PEDIDO = { preparado: ["Sin mandar", "aviso"], pedido: ["En camino", "conf"], recibido: ["Recibido", "ok"], anulado: ["Anulado", "gris"] };
async function pintaPedidosCompra(barra) {
  const dias = estado.diasPedido || 3;
  const [r, a] = await Promise.all([api("GET", `/api/almacen/pedidos?dias=${dias}`), api("GET", "/api/almacen")]), s = r.sugerido;
  const abiertos = r.pedidos.filter((p) => ["preparado", "pedido"].includes(p.estado)), viejos = r.pedidos.filter((p) => ["recibido", "anulado"].includes(p.estado));
  const tarjeta = (g) => {
    const filas = g.lineas.map((x) => { const n = h("input", { type: "number", min: 0, max: 10000, value: x.envases, "aria-label": `Envases de ${x.nombre}` });
      return { x, n, nodo: h("li", {}, h("div", {}, h("strong", {}, x.nombre), h("span", { class: "tenue pequeno" }, `Hay ${cantidadUnidad(Math.max(0, x.hay_d), x.unidad)}, mínimo ${cantidadUnidad(x.minimo_d, x.unidad)}${x.previsto_d ? `, en ${dias} días salen ${cantidadUnidad(x.previsto_d, x.unidad)}` : ""}${x.en_camino_d ? `, vienen ${cantidadUnidad(x.en_camino_d, x.unidad)}` : ""}`), x.sin_mandar_d ? h("strong", { class: "aviso-doble pequeno" }, `Ojo: ya hay ${cantidadUnidad(x.sin_mandar_d, x.unidad)} en un pedido sin mandar.`) : null), h("span", { class: "envases" }, n, h("span", {}, `${/^por /i.test(x.formato) ? x.formato.toLowerCase() : `× ${x.formato}`}`))) }; });
    return h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h3", {}, g.proveedor), h("span", { class: "tenue" }, `Unos ${euros(g.total_cent)} sin IVA`)), h("ul", { class: "lista-pedido" }, filas.map((f) => f.nodo)),
      h("button", { type: "button", onclick: intenta(async () => {
        const lineas = filas.map((f) => ({ ingrediente_id: f.x.ingrediente_id, envases: Math.round(Number(f.n.value)) })).filter((x) => x.envases > 0);
        const n = await api("POST", "/api/almacen/pedidos", { proveedor: g.proveedor, lineas, para_dia: null }); await pintaAlmacen(); await abrePedido(n.id);
      }) }, "Preparar este pedido"));
  };
  const fila = (p) => filaClicable({}, intenta(() => abrePedido(p.id)), h("td", {}, h("strong", {}, p.proveedor), h("span", { class: "tenue pequeno bloque" }, p.lineas.map((x) => x.nombre).slice(0, 3).join(", ") + (p.lineas.length > 3 ? ` y ${p.lineas.length - 3} más` : ""))), h("td", {}, h("span", { class: `pastilla ${ESTADO_PEDIDO[p.estado][1]}` }, ESTADO_PEDIDO[p.estado][0])), h("td", {}, p.para_dia ? fecha(p.para_dia) : h("span", { class: "tenue" }, "Sin día")), h("td", { class: "num" }, euros(p.total_cent)));
  const tabla = (l) => h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "Proveedor"), h("th", {}, "Cómo va"), h("th", {}, "Para el"), h("th", { class: "num" }, "Sin IVA"))), h("tbody", {}, l.map(fila))));
  const nuevo = h("button", { type: "button", class: "secundario", onclick: () => dialogoPedido(null, r, a) }, "Pedido a mano");
  pinta(cabeceraHosteleria("Pedidos", "Lo que falta para no bajar del mínimo. El programa lo escribe; lo mandas tú.", h("button", { type: "button", class: "secundario", onclick: () => dialogoProveedores(r.proveedores) }, "Proveedores"), nuevo), barra,
    abiertos.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Abiertos"), tabla(abiertos)) : null,
    h("div", { class: "filtros-obras" }, h("h2", { class: "titulo-ronda" }, "Qué pedir"), h("div", { class: "chips", role: "group", "aria-label": "Para cuántos días" }, [2, 3, 5, 7].map((d) => h("button", { type: "button", class: `chip${dias === d ? " activa" : ""}`, "aria-pressed": String(dias === d), onclick: () => { estado.diasPedido = d; pintaAlmacen(); } }, `Para ${d} días`)))),
    s.sin_precio.length ? h("div", { class: "alerta" }, `Sin precio ni envase, así que no se puede proponer: ${s.sin_precio.join(", ")}. Se ponen en Carta › Ingredientes.`) : null,
    s.sin_contar.length ? h("div", { class: "alerta" }, `Sin contar todavía: ${s.sin_contar.slice(0, 6).join(", ")}${s.sin_contar.length > 6 ? ` y ${s.sin_contar.length - 6} más` : ""}. Cuéntalos y sabremos si faltan.`) : null,
    s.proveedores.length ? h("div", { class: "rejilla-pedidos" }, s.proveedores.map(tarjeta)) : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "No hace falta pedir nada"), h("span", {}, a.ingredientes.some((i) => i.minimo_d !== null) ? `Con lo que hay y lo que viene, llega para ${dias} días sin bajar del mínimo.` : "Pon el mínimo de cada ingrediente en «Lo que hay» y aquí sale qué pedir.")),
    viejos.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Anteriores"), tabla(viejos.slice(0, 15))) : null);
}
async function abrePedido(id) {
  const [r, a] = await Promise.all([api("GET", `/api/almacen/pedidos?dias=${estado.diasPedido || 3}`), api("GET", "/api/almacen")]);
  const p = r.pedidos.find((x) => x.id === id), [t, tono] = ESTADO_PEDIDO[p.estado], prov = r.proveedores.find((x) => x.nombre.toLowerCase() === p.proveedor.toLowerCase());
  const vuelve = async (que) => { cierraDialogo(); avisa(que); await pintaAlmacen(); };
  const cierra = (texto, que) => h("button", { type: "button", class: "secundario peligro-suave", onclick: intenta(async () => { await api("POST", `/api/almacen/pedidos/${p.id}/cerrar`); await vuelve(que); }) }, texto);
  const nada = !p.lineas.some((x) => x.llegado_d);
  abreDialogo(h("div", { class: "dialogo-ancho" }, h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, p.estado === "preparado" ? `Preparado por ${nombreCorto(p.creado_nombre)}` : p.pedido_en ? `Mandado por ${nombreCorto(p.pedido_nombre)} el ${fecha(p.pedido_en)}` : ""), h("h2", {}, `${p.proveedor} `, h("span", { class: `pastilla ${tono}` }, t)))),
    h("table", {}, h("tbody", {}, p.lineas.map((x) => h("tr", {}, h("td", {}, h("strong", {}, x.nombre), x.llegado_d ? h("span", { class: "tenue pequeno bloque" }, `Han llegado ${cantidadUnidad(x.llegado_d, x.unidad)}`) : null), h("td", {}, cuantoPedido(x)), h("td", { class: "num" }, euros(x.envases * x.precio_cent)))))),
    h("p", { class: "tenue pequeno" }, `Unos ${euros(p.total_cent)} sin IVA, con el último precio de cada cosa. El proveedor no ve los precios.`),
    p.estado === "preparado" ? [h("h3", {}, "Lo que se manda"), h("pre", { class: "texto-pedido" }, p.texto), prov && prov.nota ? h("p", { class: "alerta suave" }, prov.nota) : null,
      h("div", { class: "acciones" }, h("a", { class: "boton secundario", href: enlaceWhatsApp(p.telefono || "", p.texto), target: "_blank", rel: "noopener" }, "Abrir en WhatsApp"), h("a", { class: "boton secundario", href: `mailto:?subject=${encodeURIComponent(`Pedido de ${estado.cat.centro.nombre}`)}&body=${encodeURIComponent(p.texto.replace(/\n/g, "\r\n"))}` }, "Por correo"), h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await navigator.clipboard.writeText(p.texto); avisa("Pedido copiado: pégalo donde quieras."); }) }, "Copiar"),
        h("button", { type: "button", onclick: intenta(async () => { await api("POST", `/api/almacen/pedidos/${p.id}/mandado`, { huella_vista: p.huella }); await vuelve("Apuntado: está en camino."); }) }, "Ya lo he mandado")),
      h("p", { class: "tenue pequeno" }, p.telefono ? "El programa no manda nada: WhatsApp o tu correo se abren con el mensaje escrito y lo envías tú." : "Este proveedor no tiene teléfono: WhatsApp te preguntará a quién.")] : null,
    h("div", { class: "acciones" }, p.estado === "preparado" ? [cierra("Anular", "Pedido anulado."), h("button", { type: "button", class: "secundario", onclick: () => dialogoPedido(p, r, a) }, "Cambiar")] : null,
      p.estado === "pedido" ? [cierra(nada ? "Ya no va a venir" : "Lo que falta no viene", "Pedido cerrado."), h("button", { type: "button", onclick: () => dialogoRecibirMercancia(p, a) }, "Ha llegado")] : null, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"))));
}
function dialogoPedido(p, r, a) {
  const conPrecio = a.ingredientes.filter((i) => i.precio), caja = h("div", { class: "lineas-receta" });
  if (!conPrecio.length) return abreDialogo(h("div", { class: "vacio-grande" }, h("strong", {}, "Ningún ingrediente tiene precio"), h("span", {}, "Apunta en Carta › Ingredientes cómo viene cada uno y a cuánto.")));
  const prov = h("input", { name: "proveedor", list: "proveedores-pedido", required: true, maxlength: 80, value: p ? p.proveedor : "" });
  const linea = (x) => {
    const sel = h("select", { "aria-label": "Qué pides", required: true, onchange: () => { const i = conPrecio.find((y) => y.id === Number(sel.value)); formato.textContent = i ? `× ${i.precio.formato}` : ""; if (i && !prov.value) prov.value = i.precio.proveedor; } }, h("option", { value: "" }, "Elige…"), conPrecio.map((i) => h("option", { value: i.id, selected: x && x.ingrediente_id === i.id }, i.nombre)));
    const formato = h("span", { class: "tenue pequeno" }, x ? `× ${x.formato}` : "");
    const fila = h("div", { class: "linea-compra" }, sel, h("input", { type: "number", min: 1, max: 10000, required: true, "aria-label": "Envases", value: x ? x.envases : 1 }), formato, h("button", { type: "button", class: "enlace", onclick: () => fila.remove() }, "Quitar"));
    caja.append(fila);
  };
  (p ? p.lineas : [null]).forEach(linea);
  const dia = campoFecha("para_dia", p ? p.para_dia : null, { etiqueta: "Para el día", vacia: true });
  const form = h("form", { class: "form-animal dialogo-ancho" }, h("div", { class: "cabecera-dialogo" }, h("h2", {}, p ? "Cambiar el pedido" : "Pedido a mano")), h("div", { class: "fila" }, h("label", {}, "Proveedor", prov, h("datalist", { id: "proveedores-pedido" }, r.proveedores.map((x) => h("option", { value: x.nombre })))), h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Para el día (opcional)"), dia)),
    caja, h("button", { type: "button", class: "secundario separado", onclick: () => linea(null) }, "Añadir"), h("label", {}, "Nota para el proveedor (opcional)", h("input", { name: "nota", maxlength: 300, value: p && p.nota || "" })), botonesDialogo("Guardar"));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { proveedor: valor(form, "proveedor"), para_dia: valor(form, "para_dia") || null, nota: valor(form, "nota") || null, lineas: [...caja.children].map((f) => ({ ingrediente_id: Number(f.querySelector("select").value), envases: Number(f.querySelector("input").value) })), huella_vista: p ? p.huella : null };
    const n = await api(p ? "PUT" : "POST", p ? `/api/almacen/pedidos/${p.id}` : "/api/almacen/pedidos", datos);
    await pintaAlmacen(); await abrePedido(n.id);
  }));
  abreDialogo(form);
}
function dialogoProveedores(lista) {
  abreDialogo(h("div", { class: "dialogo-ancho" }, h("div", { class: "cabecera-dialogo" }, h("h2", {}, "Proveedores")), h("p", { class: "tenue pequeno" }, "Salen de tus compras. Con el teléfono, el pedido se abre en su WhatsApp."),
    lista.length ? h("table", { class: "tabla-tickets" }, h("tbody", {}, lista.map((p) => filaClicable({}, () => ventana(p.nombre, null, [h("label", {}, "Teléfono de los pedidos", h("input", { name: "telefono", type: "tel", maxlength: 20, value: p.telefono || "" })), h("label", {}, "Para acordarse", h("input", { name: "nota", maxlength: 200, placeholder: "Pedir antes de las 18:00", value: p.nota || "" }))], "Guardar", async (form) => {
      await api("PUT", "/api/almacen/proveedores", { nombre: p.nombre, telefono: valor(form, "telefono") || null, nota: valor(form, "nota") || null }); cierraDialogo(); avisa("Guardado."); await pintaAlmacen();
    }), h("td", {}, h("strong", {}, p.nombre), p.nota ? h("span", { class: "tenue pequeno bloque" }, p.nota) : null), h("td", { class: "num" }, p.telefono || h("span", { class: "tenue" }, "Sin teléfono")))))) : h("p", { class: "tenue" }, "Todavía no hay ninguno: apunta una compra en Carta › Ingredientes."),
    h("div", { class: "acciones" }, h("button", { type: "button", onclick: cierraDialogo }, "Cerrar"))));
}

// ---------- recibir ----------
function lineaRecibida(x) {
  return h("li", { class: x.aceptado ? null : "devuelto" }, h("div", {}, h("strong", {}, x.nombre), x.sustituto ? h("span", { class: "tenue pequeno" }, `Llegó otro: ${x.sustituto}`) : null, h("span", { class: "tenue pequeno" }, [cantidadUnidad(x.cantidad_d, x.unidad), x.lote ? `lote ${x.lote}` : "sin lote", x.fecha_limite ? `${x.fecha_tipo === "preferente" ? "consumo preferente" : "caduca"} ${fecha(x.fecha_limite)}` : null].filter(Boolean).join(" · ")), x.motivo ? h("span", { class: "pequeno" }, x.motivo) : null),
    h("span", { class: "lado-recibido" }, x.temp_d === null ? null : h("span", { class: x.fuera ? "error" : null }, grados(x.temp_d)), x.aceptado ? x.fuera ? h("span", { class: "pastilla aviso" }, "Aceptado fuera") : null : h("span", { class: "pastilla mal" }, "Devuelto")));
}
async function pintaRecibir(barra) {
  const [a, r] = await Promise.all([api("GET", "/api/almacen"), api("GET", "/api/almacen/recepciones")]);
  const lista = h("div", { class: "rejilla-cocina rejilla-ancha" }), busca = h("input", { type: "search", placeholder: "Lote, producto, proveedor o albarán", "aria-label": "Buscar en lo recibido" });
  const dibuja = (l) => lista.replaceChildren(...(l.length ? l.slice(0, 30).map((c) => h("section", { class: "tarjeta punto-cocina" }, h("div", { class: "titulo-bloque" }, h("h3", {}, c.proveedor), h("span", { class: "tenue pequeno" }, fecha(c.momento))), h("p", { class: "tenue pequeno" }, [`Lo recibió ${nombreCorto(c.persona)}`, c.albaran ? `albarán ${c.albaran}` : null].filter(Boolean).join(" · ")),
    h("ul", { class: "lista-recibida" }, c.lineas.map(lineaRecibida)), c.notas.map((n) => h("p", { class: "pequeno" }, `${n.texto} (${nombreCorto(n.persona)}, ${fecha(n.momento)})`)),
    h("button", { type: "button", class: "enlace", onclick: () => ventana("Añadir una nota", c.proveedor, [h("p", { class: "tenue pequeno" }, "Lo apuntado no se cambia. Si hay un error, escribe aquí lo que es."), h("label", {}, "Nota", h("input", { name: "texto", required: true, minlength: 3, maxlength: 300 }))], "Guardar", async (form) => { await api("POST", `/api/almacen/recepciones/${c.id}/notas`, { texto: valor(form, "texto") }); cierraDialogo(); await pintaAlmacen(); }) }, "Añadir una nota"))) : [h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, busca.value ? "Nada con eso" : "Todavía no ha llegado nada"))]));
  dibuja(r.recepciones);
  let turno = 0;
  busca.addEventListener("input", intenta(async () => { const yo = ++turno; await new Promise((s) => setTimeout(s, 250)); if (yo !== turno) return; const q = await api("GET", `/api/almacen/recepciones?busca=${encodeURIComponent(busca.value)}`); if (yo === turno) dibuja(q.recepciones); }));
  pinta(cabeceraHosteleria("Recibir", "Qué llega, a qué temperatura, con qué lote y qué fecha. Va a la carpeta de la inspección.", h("button", { type: "button", class: a.llegan.length ? "secundario" : null, onclick: () => dialogoRecibirMercancia(null, a) }, "Ha llegado algo sin pedido")), barra,
    a.llegan.length ? [h("h2", { class: "titulo-ronda" }, "Tiene que llegar", h("span", { class: "cuenta" }, String(a.llegan.length))), h("div", { class: "rejilla-cocina" }, a.llegan.map((p) => h("section", { class: "tarjeta punto-cocina" }, h("div", { class: "titulo-bloque" }, h("h3", {}, p.proveedor), h("span", { class: `pastilla ${p.para_dia && p.para_dia < a.dia ? "mal" : p.para_dia === a.dia ? "aviso" : "gris"}` }, !p.para_dia ? "Sin día" : p.para_dia === a.dia ? "Hoy" : `El ${fecha(p.para_dia).slice(0, 5)}`)),
      h("ul", { class: "lista-recibida" }, p.lineas.map((x) => h("li", {}, h("strong", {}, x.nombre), h("span", { class: "tenue pequeno" }, cuantoPedido(x))))), h("button", { type: "button", onclick: () => dialogoRecibirMercancia(p, a) }, "Ha llegado"))))] : null,
    h("div", { class: "filtros-obras" }, h("h2", { class: "titulo-ronda" }, "Lo último"), busca), lista);
}
function dialogoRecibirMercancia(p, a) {
  const g = esGestion(), caja = h("div", { class: "lineas-recibir" }), filas = [];
  const linea = (i, pedida, tras = null) => {  // `tras`: lo mismo, de otro lote o con otra fecha
    const c = campoCantidad(i.unidad, `Cuánto ha llegado de ${i.nombre}`, pedida && !tras ? Math.max(0, pedida.envases * pedida.cantidad_d - pedida.llegado_d) || null : null, { required: true });
    const t = i.limite ? campoTemp({ nombre: i.nombre, min_d: i.min_d, max_d: i.max_d }) : null;
    const lote = h("input", { maxlength: 40, "aria-label": `Lote de ${i.nombre}`, autocomplete: "off" }), dia = campoFecha(null, "", { etiqueta: `Fecha de ${i.nombre}`, vacia: true, clase: "compacta", desde: sumarDias(a.dia, -366) });
    const tipo = h("select", { "aria-label": `Qué fecha es la de ${i.nombre}` }, h("option", { value: "caducidad" }, "Fecha de caducidad"), h("option", { value: "preferente", selected: !i.limite }, "Consumo preferente"));
    const motivo = h("input", { maxlength: 200, "aria-label": `Qué has hecho con ${i.nombre}` }), etiquetaMotivo = h("span", {}), cajaMotivo = h("label", { class: "motivo-recibir", hidden: true }, etiquetaMotivo, motivo);
    const otra = h("input", { maxlength: 80, placeholder: "Marca o producto", "aria-label": `Qué ha llegado en lugar de ${i.nombre}` }), cajaOtra = h("label", { hidden: true }, "Qué ha llegado en su lugar", otra);
    const precio = g && i.precio && !tras ? h("input", { inputmode: "decimal", placeholder: euros(i.precio.precio_cent), "aria-label": `Precio de ${i.nombre}` }) : null;
    const mira = () => {
      const d = t ? aDecimas(t.input.value) : null, v = d !== null && t.congela && d > 0 ? -d : d, fuera = v !== null && ((i.max_d !== null && v > i.max_d) || (i.min_d !== null && v < i.min_d)), pasado = dia.valor() && dia.valor() < a.dia;
      cajaMotivo.hidden = !(devuelve.querySelector("input").checked || fuera || pasado); nodo.classList.toggle("falta_medida", fuera || !!pasado);
      etiquetaMotivo.textContent = devuelve.querySelector("input").checked ? "Por qué lo devuelves" : fuera ? "Está fuera de su límite. Devuélvelo o di por qué lo aceptas" : "Ha pasado su fecha. Devuélvelo o di por qué lo aceptas";
    };
    const devuelve = interruptor("Se devuelve", false, () => mira()), cambia = interruptor("Es otra marca", false, (ev) => { cajaOtra.hidden = !ev.target.checked; });
    if (t) { t.input.addEventListener("input", mira); for (const b of t.caja.querySelectorAll("button")) b.addEventListener("click", mira); }
    dia.addEventListener("change", mira);
    const nodo = h("section", { class: "linea-recibir" }, h("div", { class: "titulo-bloque" }, h("h3", {}, i.nombre), tras ? h("span", { class: "tenue pequeno" }, "Otro lote") : pedida ? h("span", { class: "tenue pequeno" }, `Pedido: ${cuantoPedido(pedida)}`) : null, h("button", { type: "button", class: "enlace", onclick: () => { nodo.remove(); filas.splice(filas.indexOf(f), 1); } }, "Quitar")),
      !i.conservacion && !tras ? h("p", { class: "alerta suave" }, "Nadie ha dicho cómo se guarda: el programa no puede avisar de su temperatura.") : null,
      h("div", { class: "rejilla-recibir" }, h("label", {}, "Ha llegado", c.caja), t ? h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, `Temperatura · ${i.limite}`), t.caja) : null, h("label", {}, "Lote", lote), h("div", { class: "campo fecha-recibir" }, h("span", { class: "etiqueta-campo" }, "Fecha que lleva"), dia), h("label", {}, "Qué fecha es", tipo), precio ? h("label", {}, `Precio nuevo · ${pedida ? pedida.formato : i.precio.formato}`, precio) : null),
      h("div", { class: "fila-interruptores" }, devuelve, cambia, h("button", { type: "button", class: "enlace", onclick: () => { linea(i, pedida, nodo); avisa(`${i.nombre}: pon en cada parte cuánto ha llegado.`); } }, "Hay otro lote u otra fecha")), cajaOtra, cajaMotivo);
    const f = { i, lee: () => {
      if (!dia.valor() && [...dia.querySelectorAll("select")].some((x) => x.value)) throw new Error(`${i.nombre}: la fecha está a medias. Pon el día, el mes y el año, o déjala vacía.`);
      const devuelto = devuelve.querySelector("input").checked;
      return { ingrediente_id: i.id, cantidad_d: leeCantidadAlmacen(c.input.value, i.unidad, i.nombre), temp_d: t && t.input.value.trim() ? leeTemp(t.input, t.congela) : null, lote: lote.value.trim() || null, fecha_limite: dia.valor() || null, fecha_tipo: dia.valor() ? tipo.value : null, sustituto: cambia.querySelector("input").checked ? otra.value.trim() || null : null, aceptado: !devuelto, motivo: cajaMotivo.hidden ? null : motivo.value.trim() || null, precio_cent: precio && precio.value.trim() && !devuelto ? leePrecio(precio.value, i.nombre) : null };
    }, otraSinDecir: () => cambia.querySelector("input").checked && !otra.value.trim(), pedida };
    filas.push(f); if (tras) { tras.after(nodo); c.input.focus(); } else caja.append(nodo);
  };
  if (p) for (const x of p.lineas) { const i = a.ingredientes.find((y) => y.id === x.ingrediente_id); if (i && x.llegado_d < x.envases * x.cantidad_d) linea(i, x); }
  const mas = h("select", { "aria-label": "Añadir otra cosa", onchange: () => { const i = a.ingredientes.find((y) => y.id === Number(mas.value)); if (i && !filas.some((f) => f.i.id === i.id)) linea(i, null); mas.value = ""; } }, h("option", { value: "" }, p ? "Añadir algo que no estaba pedido…" : "Elige qué ha llegado…"), a.ingredientes.map((i) => h("option", { value: i.id }, i.nombre)));
  const queda = p ? interruptor("Lo que falte va a venir otro día", false, null, {}) : null;
  const form = h("form", { class: "form-animal dialogo-ancho dialogo-recibir" }, h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, "Ha llegado"), h("h2", {}, p ? p.proveedor : "Sin pedido"))),
    h("div", { class: "fila" }, p ? null : h("label", {}, "Proveedor", h("input", { name: "proveedor", required: true, maxlength: 80, list: "proveedores-recibir" }), h("datalist", { id: "proveedores-recibir" }, a.proveedores.map((x) => h("option", { value: x })))), h("label", {}, "Número del albarán (opcional)", h("input", { name: "albaran", maxlength: 40 }))),
    caja, mas, queda, botonesDialogo("Guardar lo recibido"));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!filas.length) throw new Error("Elige qué ha llegado.");
    const sin = filas.find((f) => f.otraSinDecir());
    if (sin) throw new Error(`${sin.i.nombre}: di qué marca o producto ha llegado.`);
    const r = await api("POST", "/api/almacen/recepciones", { proveedor: p ? p.proveedor : valor(form, "proveedor"), pedido_id: p ? p.id : null, albaran: valor(form, "albaran") || null, queda_abierto: queda ? queda.querySelector("input").checked : false, lineas: filas.map((f) => f.lee()) });
    cierraDialogo(); estado.subAlmacen = "recibir";
    avisa(r.revisar.length ? `Guardado. Es otro producto: hay que mirar los alérgenos de ${r.revisar.join(", ").toLowerCase()}. En sala ya sale «Preguntar en cocina».` : "Guardado. Ya está en el almacén.", r.revisar.length ? "atencion" : false); await pintaAlmacen();
  }));
  abreDialogo(form);
  document.getElementById("dialogo").scrollTop = 0;
}
function leePrecio(t, que) { const c = aCent(t); if (!Number.isFinite(c) || c < 0) throw new Error(`${que}: escribe el precio, por ejemplo 12,50.`); return c; }

// ---------- contar ----------
const SITIOS = [["En frío", ["frio", "pescado", "picada", "preparados"]], ["Congelador", ["congelado"]], ["Despensa", ["ambiente"]], ["Sin decir dónde va", [null]]];
async function pintaContar(barra) {
  const [a, r] = await Promise.all([api("GET", "/api/almacen"), esGestion() ? api("GET", "/api/almacen/recuentos") : null]);
  const puesto = estado.recuento || (estado.recuento = new Map());  // lo escrito no se pierde al cambiar de pestaña
  const boton = h("button", { type: "button" }), pone = () => { const n = [...puesto.values()].filter(Boolean).length; boton.textContent = n ? `Guardar ${plural(n, "recuento", "recuentos")}` : "Guardar"; boton.disabled = !n; };
  boton.addEventListener("click", intenta(async () => {
    const lineas = a.ingredientes.filter((i) => puesto.get(i.id)).map((i) => ({ ingrediente_id: i.id, contado_d: leeCantidadAlmacen(puesto.get(i.id), i.unidad, i.nombre) }));
    await api("POST", "/api/almacen/recuentos", { lineas }); puesto.clear(); avisa(`${plural(lineas.length, "ingrediente contado", "ingredientes contados")}.`); await pintaAlmacen();
  }));
  pone();
  const caja = ([t, claves]) => {
    const l = a.ingredientes.filter((i) => claves.includes(i.conservacion));
    return l.length ? h("section", { class: "tarjeta" }, h("h2", {}, t), h("div", { class: "lista-contar" }, l.map((i) => { const c = campoCantidad(i.unidad, `Cuánto hay de ${i.nombre}`, null); c.input.value = puesto.get(i.id) || ""; c.input.addEventListener("input", () => { puesto.set(i.id, c.input.value.trim()); pone(); }); return h("label", {}, h("span", {}, h("strong", {}, i.nombre), h("span", { class: "tenue pequeno bloque" }, i.contado_en ? `Contado el ${fecha(i.contado_en).slice(0, 5)}` : "Sin contar todavía")), c.caja); }))) : null;
  };
  pinta(cabeceraHosteleria("Contar", "Escribe lo que hay de verdad. Lo que dejes en blanco no se toca; si no queda, pon 0."), barra,
    a.ingredientes.length ? [SITIOS.map(caja), h("div", { class: "pie-contar" }, boton)] : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Todavía no hay ingredientes")),
    r && r.recuentos.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Recuentos anteriores"), h("p", { class: "tenue pequeno" }, "Lo que salió entre un recuento y otro: lo que gastó la cocina más lo que falta sin explicación. Con las ventas del TPV, en «Ventas y coste» se ve por separado."), h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "Cuándo"), h("th", {}, "Quién"), h("th", { class: "num" }, "Contados"), h("th", { class: "num" }, "Salió"))),
      h("tbody", {}, r.recuentos.map((x) => filaClicable({}, () => verRecuento(x), h("td", {}, fecha(x.momento)), h("td", {}, x.persona), h("td", { class: "num" }, String(x.lineas.length)), h("td", { class: "num" }, x.primero ? h("span", { class: "tenue" }, "El primero") : euros(-x.diferencia_cent)))))))) : null);
}
function verRecuento(x) {
  abreDialogo(h("div", { class: "dialogo-ancho" }, h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, x.persona), h("h2", {}, `Recuento del ${fecha(x.momento)}`))), h("div", { class: "tabla-desliza" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Ingrediente"), h("th", { class: "num" }, "Había, con lo entrado"), h("th", { class: "num" }, "Contado"), h("th", { class: "num" }, "Salió"), h("th", { class: "num" }, "Vale"))),
    h("tbody", {}, x.lineas.map((l) => h("tr", {}, h("td", {}, h("strong", {}, l.nombre)), h("td", { class: "num" }, l.teorico_d === null ? "" : cantidadUnidad(l.teorico_d, l.unidad)), h("td", { class: "num" }, cantidadUnidad(l.contado_d, l.unidad)), h("td", { class: "num" }, l.diferencia_d === null ? h("span", { class: "tenue" }, "Primera vez") : l.diferencia_d > 0 ? h("span", { class: "pastilla aviso" }, `Sobran ${cantidadUnidad(l.diferencia_d, l.unidad)}`) : cantidadUnidad(-l.diferencia_d, l.unidad)), h("td", { class: "num" }, l.coste_cent === null ? "" : euros(-l.coste_cent))))))),
  x.lineas.some((l) => l.diferencia_d > 0) ? h("p", { class: "tenue pequeno" }, "Si sobra algo, es que entró sin apuntar o se contó mal la vez anterior.") : null, h("div", { class: "acciones" }, h("button", { type: "button", onclick: cierraDialogo }, "Cerrar"))));
  document.getElementById("dialogo").scrollTop = 0;
}

// ---------- lo que se tira ----------
async function pintaMermas(barra) {
  const g = esGestion(), hoyDia = hoyISO(), desde = sumarDias(hoyDia, -29);
  const [a, r] = await Promise.all([api("GET", "/api/almacen"), g ? api("GET", `/api/almacen/mermas?desde=${desde}&hasta=${hoyDia}`) : null]);
  const que = h("select", { required: true, "aria-label": "Qué se tira", onchange: () => pone() }, h("option", { value: "" }, "Elige…"), h("optgroup", { label: "Ingredientes" }, a.ingredientes.map((i) => h("option", { value: `i${i.id}` }, i.nombre))), h("optgroup", { label: "Platos y elaboraciones" }, a.platos.map((p) => h("option", { value: `p${p.id}` }, p.nombre))));
  const elegido = () => (que.value[0] === "i" ? a.ingredientes : a.platos).find((x) => x.id === Number(que.value.slice(1)));
  const cuanto = h("input", { inputmode: "decimal", required: true, autocomplete: "off", "aria-label": "Cuánto" }), unidad = h("i", {}, ""), pone = () => { const x = que.value ? elegido() : null; unidad.textContent = x ? UNIDAD_GRANDE[x.unidad] : ""; };
  let motivo = null;
  const chips = h("div", { class: "chips motivos", role: "group", "aria-label": "Por qué" }, Object.entries(a.motivos).map(([k, t]) => h("button", { type: "button", class: "chip", "aria-pressed": "false", onclick: (ev) => { motivo = k; for (const b of chips.children) { const on = b === ev.currentTarget; b.classList.toggle("activa", on); b.setAttribute("aria-pressed", String(on)); } nota.required = k === "otro"; } }, t)));
  const nota = h("input", { maxlength: 200, placeholder: "Opcional, salvo si es otra cosa", "aria-label": "Nota" });
  const form = h("form", { class: "tarjeta form-merma" }, h("h2", {}, "Apuntar lo que se tira"), h("div", { class: "fila" }, h("label", {}, "Qué", que), h("label", {}, "Cuánto", h("span", { class: "campo-cantidad" }, cuanto, unidad))), h("span", { class: "etiqueta-campo" }, "Por qué"), chips, h("label", {}, "Nota", nota), h("button", { type: "submit" }, "Apuntar"));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!motivo) throw new Error("Di por qué se tira.");
    const x = elegido();
    await api("POST", "/api/almacen/mermas", { [que.value[0] === "i" ? "ingrediente_id" : "plato_id"]: x.id, cantidad_d: leeCantidadAlmacen(cuanto.value, x.unidad, x.nombre), motivo, nota: nota.value.trim() || null });
    avisa(`${x.nombre}: apuntado.`); await pintaAlmacen();
  }));
  const mayor = r && r.por_motivo[0];
  pinta(cabeceraHosteleria("Lo que se tira", "Un plato devuelto descuenta sus ingredientes por su receta."), barra,
    g ? h("div", { class: "kpis" }, kpiFijo("Tirado en 30 días", euros(r.total_cent), r.sin_coste ? `Sin contar ${plural(r.sin_coste, "apunte", "apuntes")} sin precio o sin receta` : "Lo que costaron los ingredientes"), kpiFijo("Lo que más", mayor ? mayor.motivo : "—", mayor ? euros(mayor.coste_cent) : "Nada apuntado"), kpiFijo("Apuntes", String(r.mermas.filter((m) => !m.anulada).length), "Desde el " + fecha(desde).slice(0, 5))) : null,
    h("div", { class: g ? "columnas mermas" : null }, form, g ? h("section", { class: "tarjeta" }, h("h2", {}, "Últimos 30 días"), r.mermas.length ? h("div", { class: "lista-hoy" }, r.mermas.map((m) => h("div", { class: `aviso-hoy${m.anulada ? " anulada" : ""}` }, h("div", {}, h("strong", {}, `${m.que}, ${cantidadUnidad(m.cantidad_d, m.unidad)}`), h("span", { class: "tenue" }, [m.motivo_texto, fecha(m.momento), nombreCorto(m.persona), m.nota].filter(Boolean).join(" · ")), m.anulada ? h("span", { class: "pequeno" }, `Anulado por ${nombreCorto(m.anulada_por)}: ${m.anulada}`) : h("button", { type: "button", class: "enlace", onclick: () => ventana("Anular este apunte", m.que, [h("label", {}, "Por qué", h("input", { name: "motivo", required: true, minlength: 3, maxlength: 200 }))], "Anular", async (f) => { await api("POST", `/api/almacen/mermas/${m.id}/anular`, { texto: valor(f, "motivo") }); cierraDialogo(); await pintaAlmacen(); }) }, "Anular")), h("span", { class: "empuja importe" }, m.coste_cent === null ? "Sin coste" : euros(m.coste_cent)))))
      : h("p", { class: "tenue" }, "Nada apuntado.")) : null));
}

// ---------- ventas del TPV y coste de verdad ----------
async function pintaVentasTPV(barra) {
  const r = await api("GET", "/api/almacen/ventas"), v = r.archivos.filter((a) => !a.deshecho_en), p = r.periodos[0];
  const barraCoste = (x) => { const t = Math.max(x.salio_cent, x.receta_cent + x.tirado_cent, 1), trozo = (c, n, clase) => c > 0 ? h("span", { class: clase, style: `flex-grow: ${c / t}`, title: `${n}: ${euros(c)}` }) : null; return h("div", { class: "barra-coste", role: "img", "aria-label": `De ${euros(x.salio_cent)}, ${euros(x.receta_cent)} de receta, ${euros(x.tirado_cent)} tirados y ${euros(x.resto_cent)} sin explicar` }, trozo(x.receta_cent, "Recetas de lo vendido", "receta"), trozo(x.tirado_cent, "Tirado", "tirado"), trozo(x.resto_cent, "Sin explicar", "resto")); };
  const nota = (x) => x.dias_sin_ventas.length ? `Faltan las ventas de ${plural(x.dias_sin_ventas.length, "día", "días")}: ${x.dias_sin_ventas.slice(0, 5).map((d) => fecha(d).slice(0, 5)).join(", ")}${x.dias_sin_ventas.length > 5 ? "…" : ""}. Si esos días se cerró, no falta nada.` : null;
  const unos = (l) => `${l.slice(0, 5).join(", ")}${l.length > 5 ? ` y ${l.length - 5} más` : ""}`;
  const sinPorciento = (x) => [x.sin_comparar.length ? `No se han contado al principio y al final: ${unos(x.sin_comparar)}.` : x.distintos ? "Cada cosa se contó la vez anterior en un día distinto." : null, x.sin_comparar.length || x.distintos || x.sin_precio.length ? "Por eso no sale el porcentaje: cuenta todo lo que se vende el mismo día y ponle precio." : null, x.sin_receta.length ? `Vendido sin receta, o con ella a medias: ${unos(x.sin_receta)}. Falta en lo que dicen las recetas.` : null].filter(Boolean).join(" ");
  pinta(cabeceraHosteleria("Ventas y coste", "Trae el cierre de tu TPV y mira lo que cuesta de verdad la cocina.", h("button", { type: "button", onclick: () => dialogoTraerVentas() }, "Traer ventas")), barra,
    !r.periodos.length ? h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Todavía no hay dos recuentos que comparar"), h("span", {}, "Cuenta el almacén, trae las ventas y vuelve a contar la semana que viene: aquí sale cuánto se fue y por qué."), h("button", { type: "button", onclick: vaAAlmacen("contar") }, "Contar")) : [
      h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, `Del ${fecha(p.desde).slice(0, 5)} al ${fecha(p.hasta).slice(0, 5)}`), h("span", { class: "tenue" }, "Entre los dos últimos recuentos")),
        h("div", { class: "kpis" }, kpiFijo("Coste de verdad", p.real_bp === null ? euros(p.salio_cent) : porciento(p.real_bp), p.real_bp === null ? "Lo que salió del almacén" : `${euros(p.salio_cent)} de ${euros(p.ventas_cent)} en platos, sin IVA`), kpiFijo("Según las recetas", p.receta_bp === null ? p.hay_ventas ? euros(p.receta_cent) : "—" : porciento(p.receta_bp), p.hay_ventas ? `${euros(p.receta_cent)} en ingredientes` : "Trae las ventas de esos días"), kpiFijo("Se tiró", euros(p.tirado_cent), "Lo apuntado en «Lo que se tira»"), kpiFijo("Sin explicar", p.hay_ventas ? euros(p.resto_cent) : "—", p.hay_ventas ? "Ni vendido ni apuntado como tirado" : "Hacen falta las ventas", p.hay_ventas && p.resto_cent > p.salio_cent * 0.05 ? "kpi-aviso" : "")),
        p.hay_ventas ? [barraCoste(p), h("p", { class: "leyenda-coste tenue pequeno" }, h("i", { class: "receta" }), " Recetas de lo vendido ", h("i", { class: "tirado" }), " Tirado ", h("i", { class: "resto" }), " Sin explicar")] : null, nota(p) ? h("div", { class: "alerta" }, nota(p)) : null, p.sin_precio.length ? h("p", { class: "tenue pequeno" }, `Sin precio, así que no cuentan: ${p.sin_precio.join(", ")}.`) : null, sinPorciento(p) ? h("div", { class: "alerta" }, sinPorciento(p)) : null,
        p.hay_ventas ? [h("h3", {}, "Dónde se va"), h("div", { class: "tabla-desliza" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Ingrediente"), h("th", { class: "num" }, "Salió"), h("th", { class: "num" }, "Según recetas"), h("th", { class: "num" }, "Tirado"), h("th", { class: "num" }, "Sin explicar"))), h("tbody", {}, p.lineas.slice(0, 8).map((x) => h("tr", {}, h("td", {}, h("strong", {}, x.nombre)), h("td", { class: "num sin-partir" }, cantidadUnidad(x.salio_d, x.unidad)), h("td", { class: "num sin-partir" }, cantidadUnidad(x.receta_d, x.unidad)), h("td", { class: "num sin-partir" }, x.tirado_d ? cantidadUnidad(x.tirado_d, x.unidad) : ""), h("td", { class: "num sin-partir" }, h("strong", {}, euros(x.resto_cent)), h("span", { class: "tenue pequeno bloque" }, x.resto_d < 0 ? `sobran ${cantidadUnidad(-x.resto_d, x.unidad)}` : cantidadUnidad(x.resto_d, x.unidad)))))))), h("p", { class: "tenue pequeno" }, "Puede ser una receta con menos cantidad de la que se sirve, algo tirado sin apuntar, un recuento a ojo o género que falta. El programa no sabe cuál.")] : null),
      r.periodos.length > 1 ? h("section", { class: "tarjeta" }, h("h2", {}, "Antes"), h("div", { class: "tabla-desliza" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Entre recuentos"), h("th", { class: "num" }, "Platos, sin IVA"), h("th", { class: "num" }, "Coste de verdad"), h("th", { class: "num" }, "Según recetas"), h("th", { class: "num" }, "Sin explicar"))), h("tbody", {}, r.periodos.slice(1).map((x) => h("tr", {}, h("td", {}, `${fecha(x.desde).slice(0, 5)} a ${fecha(x.hasta).slice(0, 5)}`), h("td", { class: "num" }, x.ventas_cent === null ? "—" : euros(x.ventas_cent)), h("td", { class: "num" }, x.real_bp === null ? euros(x.salio_cent) : porciento(x.real_bp)), h("td", { class: "num" }, x.receta_bp === null ? "—" : porciento(x.receta_bp)), h("td", { class: "num" }, x.hay_ventas ? euros(x.resto_cent) : "—"))))))) : null],
    r.archivos.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Archivos traídos"), h("div", { class: "lista-hoy" }, r.archivos.slice(0, 12).map((a) => h("div", { class: `aviso-hoy${a.deshecho_en ? " anulada" : ""}` }, h("div", {}, h("strong", {}, a.nombre), h("span", { class: "tenue" }, [rangoFechas(a.desde, a.hasta), plural(Math.round(a.unidades_d / 10), "unidad", "unidades"), a.importe_cent ? euros(a.importe_cent) : null, nombreCorto(a.persona)].filter(Boolean).join(" · "))), a.deshecho_en ? h("span", { class: "pastilla gris empuja" }, "Deshecho") : h("button", { type: "button", class: "enlace empuja", onclick: () => ventana("Deshacer este archivo", a.nombre, [h("p", {}, "Sus ventas dejan de descontar y podrás traer esos días otra vez.")], "Deshacer", async () => { await api("POST", `/api/almacen/ventas/${a.id}/deshacer`); cierraDialogo(); avisa("Deshecho."); await pintaAlmacen(); }) }, "Deshacer"))))) : null,
    h("p", { class: "tenue pequeno" }, `${v.length ? "" : "No se conecta con tu TPV: tú sacas el archivo y lo eliges aquí. "}De un día solo se sabe el total. Un recuento de antes de las 16:00 cuenta como hecho antes de vender ese día; uno de después, como hecho después. Mejor contar antes de abrir.`));
}
function dialogoTraerVentas() {
  const e = { nombre: "", b64: "", a: null, columnas: {}, conTitulos: true, dia: sumarDias(hoyISO(), -1) }, caja = h("div", { class: "dialogo-ancho" });
  const cuerpo = () => ({ nombre: e.nombre, contenido_base64: e.b64, hoja: e.a.hoja, columnas: e.columnas, con_titulos: e.conTitulos, dia: "fecha" in e.columnas ? null : e.dia });
  const titulo = (n, t) => [h("ol", { class: "pasos-importar", "aria-label": "Pasos" }, ["Archivo", "Columnas", "Revisar"].map((x, i) => h("li", { class: i + 1 === n ? "activo" : i + 1 < n ? "hecho" : null, "aria-current": i + 1 === n ? "step" : null }, h("span", {}, i + 1), x))), h("h2", {}, t)];
  const analiza = async (hoja) => { e.a = await api("POST", "/api/almacen/ventas/analizar", { nombre: e.nombre, contenido_base64: e.b64, hoja: hoja || null }); e.columnas = { ...e.a.columnas }; paso2v(); };
  const paso1v = () => {
    const entrada = h("input", { type: "file", accept: ".csv,.xlsx,.xlsm,.txt", id: "archivo-ventas", class: "solo-lector" });
    entrada.addEventListener("change", intenta(async () => { const f = entrada.files[0]; if (!f) return; e.nombre = f.name; e.b64 = await leeArchivo(f); await analiza(); }));
    caja.replaceChildren(...limpia([titulo(1, "Traer ventas del TPV"), h("p", { class: "tenue" }, "Saca de tu TPV el listado de platos vendidos, de un día o de varios, en Excel o CSV. Hacen falta el nombre del plato y cuántos; el día y el importe, si vienen, mejor."), h("label", { class: "zona-archivo", for: "archivo-ventas" }, h("strong", {}, "Elige el archivo"), h("span", { class: "tenue" }, "Excel (.xlsx) o CSV. Hasta 5 MB."), entrada), h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"))]));
  };
  const paso2v = () => {
    const a = e.a, de = (i) => Object.keys(e.columnas).find((k) => e.columnas[k] === i) || "", faltan = a.campos.filter((c) => c.obligatorio && !(c.clave in e.columnas)).map((c) => c.etiqueta.toLowerCase());
    const hoja = a.hojas.length > 1 ? h("label", {}, "Hoja del Excel", h("select", { onchange: intenta((ev) => analiza(ev.target.value)) }, a.hojas.map((n) => h("option", { value: n, selected: n === a.hoja }, n)))) : null;
    caja.replaceChildren(...limpia([titulo(2, `«${e.nombre}»`), hoja, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-columnas" }, h("thead", {}, h("tr", {}, h("th", {}, "Columna"), h("th", {}, "Lo que trae"), h("th", {}, "Qué es"))), h("tbody", {}, a.titulos.map((t, i) => h("tr", {}, h("td", {}, h("strong", {}, t || `Columna ${i + 1}`)), h("td", { class: "tenue" }, a.muestra.map((f) => f[i]).filter(Boolean).slice(0, 3).join(" · ") || "(vacía)"), h("td", {}, h("select", { "aria-label": `Columna «${t || i + 1}»`, onchange: (ev) => { for (const k of Object.keys(e.columnas)) if (e.columnas[k] === i) delete e.columnas[k]; if (ev.target.value) e.columnas[ev.target.value] = i; paso2v(); } }, h("option", { value: "" }, "No hace falta"), a.campos.map((c) => h("option", { value: c.clave, selected: de(i) === c.clave }, c.etiqueta))))))))),
      interruptor("La primera fila son los títulos", e.conTitulos, (ev) => { e.conTitulos = ev.target.checked; }), "fecha" in e.columnas ? null : h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "El archivo no trae el día. ¿De cuándo es?"), campoFecha("dia", e.dia, { etiqueta: "Día de las ventas", alCambiar: (v) => { e.dia = v; } })),
      faltan.length ? h("p", { class: "aviso-linea" }, `Falta decir qué columna es: ${faltan.join(" y ")}.`) : null, h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: paso1v }, "Otro archivo"), h("button", { type: "button", disabled: !!faltan.length, onclick: intenta(async () => paso3v(await api("POST", "/api/almacen/ventas/vista", cuerpo()))) }, "Seguir"))]));
  };
  const paso3v = (v) => {
    const sin = v.nombres.filter((n) => !n.sabido), filas = v.nombres.map((n) => { const s = h("select", { "aria-label": `Qué es «${n.nombre}»`, onchange: () => { fila.classList.toggle("falta-decir", s.value === ""); cuenta(); } }, n.sabido ? null : h("option", { value: "" }, "Di qué es…"), h("option", { value: "no", selected: n.sabido && n.plato_id === null }, "No es de cocina: no descuenta"), v.platos.map((p) => h("option", { value: p.id, selected: n.plato_id === p.id }, n.sabido || n.plato_id !== p.id ? p.nombre : `¿${p.nombre}?`)));
      const fila = h("tr", { class: s.value === "" ? "falta-decir" : null }, h("td", {}, h("strong", {}, n.nombre), n.sin_receta ? h("span", { class: "tenue pequeno bloque" }, "Le falta la receta, o parte de ella: no lo descuenta todo") : null), h("td", { class: "num" }, (n.unidades_d / 10).toLocaleString("es-ES")), h("td", {}, s)); return { n, s, fila }; });
    const tabla = (l) => h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-columnas" }, h("thead", {}, h("tr", {}, h("th", {}, "En el TPV"), h("th", { class: "num" }, "Unidades"), h("th", {}, "En tu carta"))), h("tbody", {}, l.map((x) => x.fila))));
    const mal = v.n_errores || v.dias_ya.length, boton = h("button", { type: "button", onclick: intenta(async () => {
      const nombres = Object.fromEntries(filas.filter((x) => x.s.value !== "").map((x) => [x.n.clave, x.s.value === "no" ? null : Number(x.s.value)]));
      const x = await api("POST", "/api/almacen/ventas", { ...cuerpo(), nombres }); cierraDialogo(); avisa(`Ventas de ${plural(x.dias, "día", "días")} traídas.${x.sin_receta.length ? ` No descuentan todo, porque les falta receta: ${x.sin_receta.join(", ")}.` : ""}`, x.sin_receta.length ? "atencion" : false); await pintaAlmacen();
    }) }, "Traer estas ventas"), aviso = h("p", { class: "aviso-linea" }), cuenta = () => { const f = filas.filter((x) => x.s.value === "").length; aviso.textContent = f ? `Falta decir qué ${f === 1 ? "es 1 nombre" : `son ${f} nombres`}. Solo hay que hacerlo una vez.` : ""; aviso.hidden = !f; boton.disabled = !!(f || mal); };
    const sabidos = filas.filter((x) => x.n.sabido), nuevos = filas.filter((x) => !x.n.sabido);
    caja.replaceChildren(...limpia([titulo(3, v.dias.length ? `Ventas ${v.dias.length === 1 ? `del ${fecha(v.dias[0])}` : rangoFechas(v.dias[0], v.dias[v.dias.length - 1])}` : "Ninguna venta"), h("p", { class: "tenue" }, [plural(Math.round(v.raciones_d / 10), "unidad", "unidades"), v.importe_cent === null ? "sin importes" : euros(v.importe_cent), v.totales ? `${plural(v.totales, "fila de total", "filas de total")} que no se suma` : null].filter(Boolean).join(" · ")),
      v.n_sin_datos ? h("p", { class: "tenue pequeno" }, `Sin unidades ni importe, no cuentan (suelen ser los títulos de las familias): ${v.sin_datos.join(", ")}${v.n_sin_datos > v.sin_datos.length ? "…" : ""}.`) : null,
      v.dias_ya.length ? h("div", { class: "alerta" }, `Ya tienes las ventas del ${v.dias_ya.slice(0, 5).map((d) => fecha(d).slice(0, 5)).join(", ")}${v.dias_ya.length > 5 ? "…" : ""}. Deshaz antes ese archivo o quita esos días de este.`) : null,
      v.n_errores ? h("div", { class: "alerta" }, h("strong", {}, `${plural(v.n_errores, "fila no se entiende", "filas no se entienden")}: arréglalas en el archivo.`), h("ul", { class: "efectos" }, v.errores.slice(0, 6).map((x) => h("li", {}, `${x.fila ? `Fila ${x.fila}. ` : ""}${x.texto}`)))) : null,
      sin.length ? [h("h3", {}, "Di qué es cada uno"), tabla(nuevos)] : null, sabidos.length ? h("details", { class: "mas-datos", open: !sin.length }, h("summary", {}, `Reconocidos (${sabidos.length})`), tabla(sabidos)) : null, aviso, h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: paso2v }, "Atrás"), boton)]));
    cuenta(); document.getElementById("dialogo").scrollTop = 0;
  };
  paso1v(); abreDialogo(caja);
}
