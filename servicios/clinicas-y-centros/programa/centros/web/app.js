/* Programa de centros: interfaz sin librerías. Todo el texto se pone con textContent (nunca se mete HTML con datos). */
"use strict";

const PX_5MIN = 14; // igual que --fila en app.css
const PASO = 15; // minutos por franja de la agenda

const NOMBRE_FORMA = { efectivo: "Efectivo", tarjeta: "Tarjeta", bizum: "Bizum", transferencia: "Transferencia" };
const NOMBRE_PESTANA_SECTOR = { peluqueria: "Color y documentos", estetica: "Tratamientos y fotos", dental: "Odontograma y tratamientos" };
const COLORES = ["#4646F0", "#0F9D8A", "#D9480F", "#B5179E", "#2B8A3E", "#1971C2", "#E67700"];
const estado = { token: null, yo: null, cat: null, vista: "hoy", dia: hoyISO(), caja: [] };

// ---------- utilidades ----------
function h(tag, attrs, ...hijos) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (k === "dataset") Object.assign(el.dataset, v);
    else if (k === "style") { for (const d of String(v).split(";")) { const i = d.indexOf(":"); if (i > 0) el.style.setProperty(d.slice(0, i).trim(), d.slice(i + 1).trim()); } } // CSSOM: lo permite la CSP
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  for (const hijo of hijos.flat()) {
    if (hijo === null || hijo === undefined || hijo === false) continue;
    el.append(hijo instanceof Node ? hijo : document.createTextNode(String(hijo)));
  }
  return el;
}
function hoyISO() { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 10); }
function sumarDias(iso, n) { const d = new Date(iso + "T12:00"); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10); }
function euros(c) { return (c / 100).toLocaleString("es-ES", { style: "currency", currency: "EUR" }); }
function aCent(texto) { const n = Number(String(texto).replace(",", ".")); return Number.isFinite(n) ? Math.round(n * 100) : NaN; }
function minutos(hhmm) { const [a, b] = hhmm.split(":").map(Number); return a * 60 + b; }
function hhmm(min) { return `${String(Math.floor(min / 60)).padStart(2, "0")}:${String(min % 60).padStart(2, "0")}`; }
function fechaLarga(iso) { return new Date(iso + "T12:00").toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long", year: "numeric" }); }
function porId(lista, id) { return lista.find((x) => x.id === id); }
function principal() { return document.getElementById("principal"); }
function limpia(nodos) { return nodos.flat().filter((n) => n !== null && n !== undefined && n !== false); }
function pinta(...nodos) { principal().replaceChildren(...limpia(nodos)); }

function avisa(texto, error = false) {
  const el = document.getElementById("aviso");
  el.textContent = texto;
  el.className = error ? "error" : "";
  el.hidden = false;
  clearTimeout(avisa.t);
  avisa.t = setTimeout(() => { el.hidden = true; }, 4000);
}

async function api(metodo, ruta, cuerpo) {
  const cab = { "Content-Type": "application/json" };
  if (estado.token) cab.Authorization = "Bearer " + estado.token;
  const r = await fetch(ruta, { method: metodo, headers: cab, body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo) });
  let datos = null;
  try { datos = await r.json(); } catch { datos = null; }
  if (r.status === 401 && estado.token) { salirSesion(false); throw new Error("La sesión ha caducado. Vuelve a entrar con tu PIN."); }
  if (!r.ok) {
    let msg = (datos && datos.detalle) || `Error ${r.status}`;
    if (Array.isArray(msg)) msg = "Revisa los datos: " + msg.map((e) => e.loc.slice(1).join(".") + " " + e.msg).join("; ");
    throw new Error(msg);
  }
  return datos;
}
function intenta(fn) { return async (ev) => { try { await fn(ev); } catch (e) { avisa(e.message, true); } }; }

function abreDialogo(...nodos) {
  const d = document.getElementById("dialogo");
  document.getElementById("dialogo-cuerpo").replaceChildren(...limpia(nodos));
  if (!d.open) d.showModal();
}
function cierraDialogo() { document.getElementById("dialogo").close(); }
function valor(form, nombre) { const el = form.elements[nombre]; return el ? el.value.trim() : ""; }

// ---------- arranque ----------
async function inicio() {
  try { estado.token = sessionStorage.getItem("centros_token"); } catch { estado.token = null; }
  const est = await api("GET", "/api/estado");
  if (!est.iniciado) return pintaArranque(est);
  document.title = est.centro.nombre;
  if (estado.token) {
    try { await cargaCatalogo(); return muestra(estado.vista); } catch { estado.token = null; }
  }
  pintaEntrar(est);
}

function filaPersona(i) {
  return h("div", { class: "fila persona-alta" },
    h("label", {}, "Nombre", h("input", { name: `nombre${i}`, required: true, maxlength: 120 })),
    h("label", {}, "Rol", h("select", { name: `rol${i}` },
      h("option", { value: "admin" }, "Administración"), h("option", { value: "profesional", selected: i > 0 }, "Profesional"),
      h("option", { value: "recepcion" }, "Recepción"))),
    h("label", {}, "PIN (4 a 8 cifras)", h("input", { name: `pin${i}`, inputmode: "numeric", pattern: "[0-9]{4,8}", required: true, autocomplete: "off" })),
    h("label", { class: "casilla" }, h("input", { type: "checkbox", name: `agenda${i}`, checked: i > 0 }), "Tiene agenda"));
}

function pintaArranque(est) {
  let n = 2;
  const equipo = h("div", {}, filaPersona(0), filaPersona(1));
  const form = h("form", { class: "tarjeta" },
    h("h1", {}, "Primer arranque"),
    h("p", { class: "vacio" }, "Elige el sector, pon el nombre del centro y da de alta al equipo. Cada persona entra con su PIN."),
    h("label", {}, "Sector", h("select", { name: "sector" }, est.sectores.map((s) => h("option", { value: s.sector }, `${s.nombre} (${s.sala})`)))),
    h("label", {}, "Nombre del centro", h("input", { name: "nombre", required: true, maxlength: 120 })),
    h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "ejemplos", checked: true }), "Cargar servicios y productos de ejemplo (precios inventados que luego cambias)"),
    h("h2", {}, "Equipo"), equipo,
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => equipo.append(filaPersona(n++)) }, "Añadir persona"),
      h("button", { type: "submit" }, "Crear el centro")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const personas = [];
    for (let i = 0; i < n; i++) {
      const nombre = valor(form, `nombre${i}`);
      if (!nombre) continue;
      personas.push({ nombre, rol: valor(form, `rol${i}`), pin: valor(form, `pin${i}`), tiene_agenda: form.elements[`agenda${i}`].checked });
    }
    await api("POST", "/api/arranque", { sector: valor(form, "sector"), nombre: valor(form, "nombre"), equipo: personas, con_ejemplos: form.elements.ejemplos.checked });
    avisa("Centro creado. Ya puedes entrar con tu PIN.");
    inicio();
  }));
  pinta(h("div", { class: "centrado" }, form));
}

function pintaEntrar(est) {
  document.getElementById("cabecera").hidden = true;
  let elegida = null;
  let pin = "";
  const puntos = h("div", { class: "puntos", "aria-live": "polite" });
  const botones = est.equipo.map((p) => h("button", { type: "button", onclick: (ev) => {
    elegida = p.id; pin = ""; puntos.textContent = "";
    for (const b of botones) b.classList.remove("elegida");
    ev.currentTarget.classList.add("elegida");
  } }, p.nombre));
  const entrar = intenta(async () => {
    if (!elegida) throw new Error("Elige quién eres.");
    const r = await api("POST", "/api/sesion", { persona_id: elegida, pin });
    estado.token = r.token;
    try { sessionStorage.setItem("centros_token", r.token); } catch { /* sin almacenamiento: vale igual */ }
    await cargaCatalogo();
    muestra("hoy");
  });
  const tecla = (t) => h("button", { type: "button", onclick: () => {
    if (t === "←") pin = pin.slice(0, -1);
    else if (t === "OK") { entrar(); pin = ""; }
    else if (pin.length < 8) pin += t;
    puntos.textContent = "•".repeat(pin.length);
  } }, t);
  const teclado = h("div", { class: "teclado" }, ["1", "2", "3", "4", "5", "6", "7", "8", "9", "←", "0", "OK"].map(tecla));
  document.onkeydown = (ev) => {
    if (estado.token) return;
    if (/^[0-9]$/.test(ev.key) && pin.length < 8) pin += ev.key;
    else if (ev.key === "Backspace") pin = pin.slice(0, -1);
    else if (ev.key === "Enter") { entrar(); pin = ""; }
    puntos.textContent = "•".repeat(pin.length);
  };
  pinta(h("div", { class: "centrado tarjeta" }, h("h1", {}, est.centro.nombre), h("p", { class: "vacio" }, "¿Quién eres?"),
    h("div", { class: "equipo" }, botones), puntos, teclado));
}

async function cargaCatalogo() {
  estado.cat = await api("GET", "/api/catalogo");
  estado.yo = estado.cat.yo;
  document.getElementById("nombre-centro").textContent = estado.cat.centro.nombre;
  document.getElementById("quien").textContent = `${estado.yo.nombre} · ${estado.yo.rol}`;
  document.getElementById("cabecera").hidden = false;
  preparaBuscador();
}

function salirSesion(llamar = true) {
  if (llamar && estado.token) api("DELETE", "/api/sesion").catch(() => {});
  estado.token = null; estado.cat = null; estado.caja = [];
  try { sessionStorage.removeItem("centros_token"); } catch { /* nada */ }
  inicio();
}

function muestra(vista) {
  estado.vista = vista;
  for (const b of document.querySelectorAll("#pestanas button")) b.classList.toggle("activa", b.dataset.vista === vista);
  const f = { hoy: pintaHoy, agenda: pintaAgenda, clientes: pintaClientes, caja: pintaCaja, gestion: pintaGestion }[vista];
  intenta(f)();
}

// ---------- agenda ----------
async function pintaAgenda() {
  const ag = await api("GET", "/api/agenda?dia=" + estado.dia);
  const fecha = h("input", { type: "date", value: estado.dia, onchange: (ev) => { estado.dia = ev.target.value || hoyISO(); pintaAgenda().catch((e) => avisa(e.message, true)); } });
  const ir = (n) => () => { estado.dia = n === 0 ? hoyISO() : sumarDias(estado.dia, n); muestra("agenda"); };
  const barra = h("div", { class: "barra-agenda" },
    h("button", { type: "button", class: "secundario", onclick: ir(-1), "aria-label": "Día anterior" }, "‹"),
    h("button", { type: "button", class: "secundario", onclick: ir(0) }, "Hoy"),
    h("button", { type: "button", class: "secundario", onclick: ir(1), "aria-label": "Día siguiente" }, "›"),
    fecha, h("h2", {}, fechaLarga(ag.dia)),
    h("button", { type: "button", onclick: () => dialogoCita({ inicio: `${ag.dia}T${ag.tramos[0] ? ag.tramos[0].abre : "09:00"}` }) }, "Nueva cita"));
  if (!ag.tramos.length) return pinta(barra, h("p", { class: "tarjeta vacio" }, "El centro está cerrado este día."));
  if (!ag.columnas.length) return pinta(barra, h("p", { class: "tarjeta vacio" }, "No hay nadie con agenda."));

  const ini = Math.min(...ag.tramos.map((t) => minutos(t.abre)));
  const fin = Math.max(...ag.tramos.map((t) => minutos(t.cierra)));
  const abierto = (m) => ag.tramos.some((t) => minutos(t.abre) <= m && m < minutos(t.cierra));
  const horas = h("div", { class: "col-horas" }, h("div", { class: "cab-col" }, ""));
  for (let m = ini; m < fin; m += PASO) horas.append(h("div", { class: "etiqueta-hora" }, m % 60 === 0 ? hhmm(m) : ""));
  const rejilla = h("div", { class: "rejilla" }, horas);
  rejilla.style.gridTemplateColumns = `56px repeat(${ag.columnas.length}, minmax(150px, 1fr))`;
  const clave = ag.columnas_por === "sala" ? "sala_id" : "persona_id";

  for (const col of ag.columnas) {
    const cuerpo = h("div", { class: "cuerpo-col" });
    for (let m = ini; m < fin; m += PASO) {
      const libre = abierto(m);
      const inicio = `${ag.dia}T${hhmm(m)}`;
      const franja = h("div", { class: `franja${m % 60 === 45 ? " hora" : ""} ${libre ? "libre" : "cerrado"}`, dataset: { inicio } });
      if (libre) {
        franja.addEventListener("click", () => dialogoCita({ inicio, [clave]: col.id }));
        franja.addEventListener("dragover", (ev) => { ev.preventDefault(); franja.classList.add("sobre"); });
        franja.addEventListener("dragleave", () => franja.classList.remove("sobre"));
        franja.addEventListener("drop", intenta(async (ev) => {
          ev.preventDefault(); franja.classList.remove("sobre");
          const id = Number(ev.dataTransfer.getData("text/plain"));
          if (!id) return;
          await api("PATCH", `/api/citas/${id}`, { inicio, [clave]: col.id });
          avisa("Cita movida."); pintaAgenda();
        }));
      }
      cuerpo.append(franja);
    }
    for (const c of ag.citas.filter((x) => x[clave] === col.id)) {
      const top = ((minutos(c.inicio.slice(11)) - ini) / 5) * PX_5MIN;
      const alto = ((minutos(c.fin.slice(11)) - minutos(c.inicio.slice(11))) / 5) * PX_5MIN - 2;
      const caja = h("div", { class: `cita ${c.estado}${c.llego_en && c.estado === "pendiente" ? " llego" : ""}`, style: colorPersona(c.persona_id), draggable: c.estado === "pendiente" ? "true" : "false", title: `${c.inicio.slice(11)}–${c.fin.slice(11)} ${c.cliente}` },
        h("strong", {}, `${c.inicio.slice(11)} ${c.cliente}`), c.servicio,
        ag.columnas_por === "persona" && c.sala ? ` · ${c.sala}` : "",
        ag.columnas_por === "sala" ? ` · ${c.persona}` : "",
        c.avisos ? h("div", { class: "aviso-cita" }, "⚠ " + c.avisos) : null,
        (c.alertas || []).map((a) => h("div", { class: "aviso-cita salud" }, "⚠ " + a)),
        c.cobrada ? h("span", { class: "marca-cita ok" }, "Cobrada") : c.llego_en && c.estado === "pendiente" ? h("span", { class: "marca-cita" }, "En el centro") : c.estado === "no_vino" ? h("span", { class: "marca-cita mal" }, "No vino") : null);
      caja.style.top = `${top}px`;
      caja.style.height = `${Math.max(alto, 20)}px`;
      caja.addEventListener("click", (ev) => { ev.stopPropagation(); dialogoDetalleCita(c); });
      caja.addEventListener("dragstart", (ev) => ev.dataTransfer.setData("text/plain", String(c.id)));
      cuerpo.append(caja);
    }
    rejilla.append(h("div", { class: "col" }, h("div", { class: "cab-col", title: col.nombre }, col.nombre), cuerpo));
  }
  pinta(barra, ag.caja_cerrada ? h("p", { class: "alerta" }, "La caja de este día está cerrada.") : null, rejilla);
}

function selectorCliente(inicial) {
  const oculto = h("input", { type: "hidden", name: "cliente_id", value: inicial ? String(inicial.id) : "" });
  const elegido = h("p", {}, inicial ? `Cliente: ${inicial.nombre}` : "Sin cliente elegido");
  const lista = h("div", { class: "resultados" });
  const buscar = intenta(async () => {
    const r = await api("GET", "/api/clientes?q=" + encodeURIComponent(campo.value));
    lista.replaceChildren(...r.clientes.map((c) => h("button", { type: "button", onclick: () => {
      oculto.value = String(c.id); elegido.textContent = `Cliente: ${c.nombre} ${c.apellidos || ""}`; lista.replaceChildren();
    } }, `${c.nombre} ${c.apellidos || ""} ${c.telefono ? "· " + c.telefono : ""}`)));
    if (!r.clientes.length) lista.append(h("p", { class: "vacio" }, " Sin resultados."));
  });
  const campo = h("input", { placeholder: "Buscar por nombre o teléfono", oninput: buscar });
  const nuevo = h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
    const nombre = campo.value.trim();
    if (!nombre) throw new Error("Escribe el nombre del cliente nuevo en el buscador.");
    const partes = nombre.split(/\s+/);
    const r = await api("POST", "/api/clientes", { nombre: partes[0], apellidos: partes.slice(1).join(" ") || null });
    oculto.value = String(r.id); elegido.textContent = `Cliente nuevo: ${nombre}`; lista.replaceChildren();
  }) }, "Cliente nuevo");
  return h("div", {}, h("div", { class: "fila" }, h("label", {}, "Cliente", campo), nuevo), lista, elegido, oculto);
}

function opciones(lista, elegido, vacio) {
  return [vacio ? h("option", { value: "" }, vacio) : null, ...lista.map((x) => h("option", { value: String(x.id), selected: x.id === elegido }, x.nombre))];
}

function dialogoCita(pre) {
  const cat = estado.cat;
  const profesionales = cat.personas.filter((p) => p.tiene_agenda);
  const form = h("form", {},
    h("h2", {}, "Nueva cita"),
    selectorCliente(pre.cliente || null),
    h("label", {}, "Servicio", h("select", { name: "servicio_id", required: true }, opciones(cat.servicios.map((s) => ({ id: s.id, nombre: `${s.nombre} · ${s.duracion_min} min · ${euros(s.precio_cent)}` })), null, "Elige un servicio"))),
    h("div", { class: "fila" },
      h("label", {}, "Profesional", h("select", { name: "persona_id", required: true }, opciones(profesionales, pre.persona_id || null, "Elige"))),
      h("label", {}, cat.perfil.sala.singular, h("select", { name: "sala_id" }, opciones(cat.salas, pre.sala_id || null, "Sin " + cat.perfil.sala.singular)))),
    h("div", { class: "fila" },
      h("label", {}, "Día y hora", h("input", { type: "datetime-local", name: "inicio", value: pre.inicio, step: 300, required: true })),
      h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
        const servicio = valor(form, "servicio_id");
        if (!servicio) throw new Error("Elige primero el servicio.");
        const q = new URLSearchParams({ servicio_id: servicio, desde: valor(form, "inicio") });
        if (valor(form, "persona_id")) q.set("persona_id", valor(form, "persona_id"));
        if (valor(form, "sala_id")) q.set("sala_id", valor(form, "sala_id"));
        const r = await api("GET", "/api/hueco?" + q);
        if (!r.hueco) throw new Error("No hay hueco en los próximos 30 días.");
        form.elements.inicio.value = r.hueco.inicio;
        form.elements.persona_id.value = String(r.hueco.persona_id);
        form.elements.sala_id.value = r.hueco.sala_id ? String(r.hueco.sala_id) : "";
        avisa(`Primer hueco: ${r.hueco.inicio.replace("T", " ")}`);
      }) }, "Primer hueco")),
    h("label", {}, "Notas", h("input", { name: "notas", maxlength: 500 })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar cita")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!valor(form, "cliente_id")) throw new Error("Elige el cliente.");
    await api("POST", "/api/citas", {
      cliente_id: Number(valor(form, "cliente_id")), servicio_id: Number(valor(form, "servicio_id")),
      persona_id: Number(valor(form, "persona_id")), sala_id: valor(form, "sala_id") ? Number(valor(form, "sala_id")) : null,
      inicio: valor(form, "inicio").slice(0, 16), notas: valor(form, "notas") || null,
    });
    cierraDialogo(); avisa("Cita guardada."); estado.dia = valor(form, "inicio").slice(0, 10); muestra("agenda");
  }));
  abreDialogo(form);
}

function dialogoDetalleCita(c) {
  const cat = estado.cat;
  const pendiente = c.estado === "pendiente";
  const form = h("form", {},
    h("label", {}, "Nuevo día y hora", h("input", { type: "datetime-local", name: "inicio", value: c.inicio, step: 300 })),
    h("div", { class: "fila" },
      h("label", {}, "Profesional", h("select", { name: "persona_id" }, opciones(cat.personas.filter((p) => p.tiene_agenda), c.persona_id))),
      h("label", {}, cat.perfil.sala.singular, h("select", { name: "sala_id" }, opciones(cat.salas, c.sala_id, "Sin " + cat.perfil.sala.singular)))),
    h("div", { class: "acciones" }, h("button", { type: "submit", class: "secundario" }, "Mover")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("PATCH", `/api/citas/${c.id}`, { inicio: valor(form, "inicio").slice(0, 16), persona_id: Number(valor(form, "persona_id")), sala_id: valor(form, "sala_id") ? Number(valor(form, "sala_id")) : null });
    cierraDialogo(); avisa("Cita movida."); muestra("agenda");
  }));
  abreDialogo(
    h("h2", {}, `${c.cliente}`),
    c.avisos ? h("p", { class: "alerta" }, "⚠ " + c.avisos) : null,
    (c.alertas || []).map((a) => h("p", { class: "alerta salud" }, "⚠ " + a)),
    h("p", {}, `${c.servicio} · ${c.persona}${c.sala ? " · " + c.sala : ""}`),
    h("p", {}, `${c.inicio.replace("T", " ")} – ${c.fin.slice(11)} · ${c.estado}${c.cobrada ? " · cobrada" : ""}`),
    c.notas ? h("p", { class: "vacio" }, c.notas) : null,
    pendiente ? form : null,
    h("div", { class: "acciones" },
      pendiente && !c.llego_en ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await api("POST", `/api/citas/${c.id}/llegada`); cierraDialogo(); avisa(`${c.cliente} ya está en el centro.`); refrescaVista(); }) }, "Ha llegado") : null,
      pendiente && !c.llego_en ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => { if (!confirm(`¿Marcar que ${c.cliente} no ha venido?`)) return; await api("POST", `/api/citas/${c.id}/no_vino`); cierraDialogo(); avisa("Marcada como «no vino»."); refrescaVista(); }) }, "No vino") : null,
      h("button", { type: "button", class: "secundario", onclick: () => { cierraDialogo(); abreFicha(c.cliente_id); } }, "Ver ficha"),
      pendiente ? h("button", { type: "button", class: "peligro", onclick: intenta(async () => {
        if (!confirm("¿Anular esta cita?")) return;
        await api("POST", `/api/citas/${c.id}/anular`); cierraDialogo(); avisa("Cita anulada."); refrescaVista();
      }) }, "Anular") : null,
      !c.cobrada && c.estado !== "anulada" ? h("button", { type: "button", onclick: () => {
        cierraDialogo();
        estado.caja = [{ tipo: "servicio", ref_id: c.servicio_id, cantidad: 1, cita_id: c.id, descripcion: `${c.servicio} (cita ${c.inicio.slice(11)})`, precio_cent: c.precio_cent }];
        estado.clienteCaja = { id: c.cliente_id, nombre: c.cliente };
        muestra("caja");
      } }, "Cobrar") : null,
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar")));
}

// ---------- clientes ----------
async function pintaClientes() {
  const lista = h("div", { class: "resultados" });
  const buscar = intenta(async () => {
    const r = await api("GET", "/api/clientes?q=" + encodeURIComponent(campo.value));
    lista.replaceChildren(...r.clientes.map((c) => h("button", { type: "button", onclick: () => abreFicha(c.id) }, `${c.nombre} ${c.apellidos || ""} ${c.telefono ? "· " + c.telefono : ""}`)));
    if (!r.clientes.length) lista.append(h("p", { class: "vacio" }, " Sin resultados."));
  });
  const campo = h("input", { placeholder: "Buscar por nombre o teléfono", oninput: buscar });
  pinta(h("div", { class: "tarjeta" }, h("div", { class: "fila" }, h("label", {}, "Buscar cliente", campo),
    h("button", { type: "button", onclick: () => pintaFicha(null) }, "Cliente nuevo")), lista));
  buscar();
}

async function abreFicha(id) {
  estado.vista = "clientes";
  for (const b of document.querySelectorAll("#pestanas button")) b.classList.toggle("activa", b.dataset.vista === "clientes");
  try { pintaFicha(await api("GET", `/api/clientes/${id}`)); } catch (e) { avisa(e.message, true); }
}

function campoFicha(c, valorActual) {
  const nombre = "f_" + c.clave;
  if (c.tipo === "si_no") return h("label", { class: "casilla" }, h("input", { type: "checkbox", name: nombre, checked: valorActual === true }), c.etiqueta);
  if (c.tipo === "opcion") return h("label", {}, c.etiqueta, h("select", { name: nombre }, h("option", { value: "" }, "—"), (c.opciones || []).map((o) => h("option", { value: o, selected: o === valorActual }, o))));
  const tipo = { fecha: "date", numero: "number" }[c.tipo] || "text";
  return h("label", {}, c.etiqueta + (c.sensible ? " (dato sensible)" : ""), h("input", { type: tipo, name: nombre, value: valorActual ?? "", step: c.tipo === "numero" ? "any" : null }));
}

function pintaFicha(d) {
  const c = d ? d.cliente : { ficha: {} };
  const campos = estado.cat.perfil.campos_ficha;
  const form = h("form", { class: "tarjeta" },
    h("h2", {}, d ? "Datos de la ficha" : "Cliente nuevo"),
    h("div", { class: "fila" },
      h("label", {}, "Nombre", h("input", { name: "nombre", value: c.nombre || "", required: true, maxlength: 120 })),
      h("label", {}, "Apellidos", h("input", { name: "apellidos", value: c.apellidos || "", maxlength: 120 }))),
    h("div", { class: "fila" },
      h("label", {}, "Teléfono", h("input", { name: "telefono", value: c.telefono || "", inputmode: "tel", maxlength: 30 })),
      h("label", {}, "Correo", h("input", { name: "email", type: "email", value: c.email || "", maxlength: 120 })),
      h("label", {}, "Fecha de nacimiento", h("input", { name: "fecha_nacimiento", type: "date", value: c.fecha_nacimiento || "" }))),
    h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "acepta_comunicaciones", checked: !!c.acepta_comunicaciones }), "Acepta recibir comunicaciones"),
    h("label", {}, "Avisos (se ven en la agenda: alergias, cuidado con…)", h("input", { name: "avisos", value: c.avisos || "", maxlength: 500 })),
    campos.length ? h("h2", {}, "Ficha de " + estado.cat.perfil.nombre.toLowerCase()) : null,
    campos.map((cf) => campoFicha(cf, c.ficha[cf.clave])),
    h("label", {}, "Notas", h("textarea", { name: "notas", maxlength: 2000 }, c.notas || "")),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => muestra("clientes") }, "Volver"),
      h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const ficha = {};
    for (const cf of campos) {
      const el = form.elements["f_" + cf.clave];
      if (cf.tipo === "si_no") ficha[cf.clave] = el.checked;
      else if (cf.tipo === "numero") { if (el.value !== "") ficha[cf.clave] = Number(el.value); }
      else if (el.value.trim()) ficha[cf.clave] = el.value.trim();
    }
    const datos = { nombre: valor(form, "nombre"), ficha, acepta_comunicaciones: form.elements.acepta_comunicaciones.checked };
    for (const k of ["apellidos", "telefono", "email", "fecha_nacimiento", "avisos", "notas"]) datos[k] = valor(form, k) || null;
    if (d) { await api("PATCH", `/api/clientes/${c.id}`, datos); avisa("Ficha guardada."); abreFicha(c.id); }
    else { const r = await api("POST", "/api/clientes", datos); avisa("Cliente creado."); abreFicha(r.id); }
  }));
  const historial = d ? h("div", { class: "columnas" },
    h("div", { class: "tarjeta" }, h("h2", {}, "Citas"), d.citas.length ? h("table", {}, h("tbody", {}, d.citas.map((x) => h("tr", {}, h("td", {}, x.inicio.replace("T", " ")), h("td", {}, x.servicio), h("td", {}, x.persona), h("td", {}, x.estado))))) : h("p", { class: "vacio" }, "Sin citas.")),
    h("div", { class: "tarjeta" }, h("h2", {}, "Bonos y tickets"),
      d.bonos.map((b) => h("p", {}, `Bono ${b.servicio}: quedan ${b.sesiones_total - b.sesiones_usadas} de ${b.sesiones_total}${b.caduca ? " · caduca " + b.caduca : ""}`)),
      d.tickets.length ? h("table", {}, h("tbody", {}, d.tickets.map((t) => h("tr", {}, h("td", {}, h("button", { type: "button", class: "secundario", onclick: intenta(async () => muestraTicket(await api("GET", `/api/tickets/${t.id}`))) }, t.numero)), h("td", {}, t.fecha.replace("T", " ")), h("td", { class: "num" }, euros(t.total_cent)))))) : h("p", { class: "vacio" }, "Sin tickets."),
      h("div", { class: "acciones" }, h("button", { type: "button", onclick: () => { estado.caja = []; estado.clienteCaja = { id: c.id, nombre: `${c.nombre} ${c.apellidos || ""}` }; muestra("caja"); } }, "Cobrar a este cliente")))) : null;
  if (!d) return pinta(h("div", { class: "cabecera-vista" }, h("h1", {}, "Cliente nuevo")), form);
  const nombre = `${c.nombre} ${c.apellidos || ""}`.trim();
  const modulos = modulosFicha(c);
  const pestanas = [["datos", "Datos", form], ["historial", "Citas y cobros", historial]];
  if (modulos) pestanas.splice(1, 0, ["sector", NOMBRE_PESTANA_SECTOR[estado.cat.centro.sector] || "Ficha del sector", modulos]);
  const contenido = h("div", { class: "contenido-pestana" });
  const barra = h("div", { class: "pestanas", role: "tablist" });
  const elige = (clave) => {
    estado.pestanaFicha = clave;
    for (const b of barra.children) b.classList.toggle("activa", b.dataset.clave === clave);
    contenido.replaceChildren(pestanas.find((x) => x[0] === clave)[2]);
  };
  for (const [clave, titulo] of pestanas) barra.append(h("button", { type: "button", role: "tab", dataset: { clave }, onclick: () => elige(clave) }, titulo));
  const proxima = d.citas.find((x) => x.estado === "pendiente" && x.inicio >= hoyISO());
  const gastado = d.tickets.reduce((s2, t) => s2 + t.total_cent, 0);
  const cabecera = h("div", { class: "cabecera-ficha tarjeta" },
    h("div", { class: "avatar", "aria-hidden": "true" }, (c.nombre[0] || "") + ((c.apellidos || "")[0] || "")),
    h("div", { class: "datos-cabecera" },
      h("h1", {}, nombre),
      h("p", { class: "tenue" }, [c.telefono, c.email].filter(Boolean).join(" · ") || "Sin teléfono ni correo"),
      h("div", { class: "insignias" },
        h("span", { class: "etiqueta gris" }, `${d.citas.filter((x) => x.estado === "hecha").length} visitas`),
        h("span", { class: "etiqueta gris" }, `${euros(gastado)} en total`),
        proxima ? h("span", { class: "etiqueta" }, `Próxima cita: ${fechaCorta(proxima.inicio)}`) : null,
        d.bonos.filter((b) => b.sesiones_usadas < b.sesiones_total).map((b) => h("span", { class: "etiqueta verde" }, `Bono ${b.servicio}: quedan ${b.sesiones_total - b.sesiones_usadas}`))),
      c.avisos ? h("p", { class: "alerta" }, c.avisos) : null),
    h("div", { class: "acciones-cabecera" },
      c.telefono ? h("a", { class: "boton secundario", href: enlaceWhatsApp(c.telefono, `Hola, ${c.nombre}.`), target: "_blank", rel: "noopener" }, "WhatsApp") : null,
      h("button", { type: "button", class: "secundario", onclick: () => { estado.caja = []; estado.clienteCaja = { id: c.id, nombre }; muestra("caja"); } }, "Cobrar"),
      h("button", { type: "button", onclick: () => dialogoCita({ inicio: `${hoyISO()}T10:00`, cliente: { id: c.id, nombre } }) }, "Nueva cita")));
  pinta(cabecera, barra, contenido);
  elige(pestanas.some((x) => x[0] === estado.pestanaFicha) ? estado.pestanaFicha : "datos");
}

// ---------- caja ----------
function lineaDeCatalogo(tipo, id) {
  const cat = estado.cat;
  if (tipo === "producto") { const p = porId(cat.productos, id); return { tipo, ref_id: id, cantidad: 1, descripcion: p.nombre, precio_cent: p.precio_cent }; }
  const s = porId(cat.servicios, id);
  return { tipo: "servicio", ref_id: id, cantidad: 1, descripcion: s.nombre, precio_cent: s.precio_cent };
}

async function pintaCaja() {
  const cat = estado.cat;
  const datosCliente = estado.clienteCaja && estado.clienteCaja.id ? await api("GET", `/api/clientes/${estado.clienteCaja.id}`) : null;
  const bonosCliente = datosCliente ? datosCliente.bonos.filter((b) => b.sesiones_usadas < b.sesiones_total) : [];
  const total = () => estado.caja.reduce((s, l) => s + (l.bono_id ? 0 : l.precio_cent * l.cantidad), 0);
  const totalEl = h("div", { class: "total-ticket" });
  const lineasEl = h("div", { class: "lineas-ticket" });
  const pagosEl = h("div", { class: "pagos" });
  let pagos = [{ forma: "tarjeta", importe_cent: 0 }];
  let pagosTocados = false;

  const pintaPagos = () => {
    const t = total();
    if (!pagosTocados) pagos = [{ forma: pagos[0].forma, importe_cent: t }];
    const suma = pagos.reduce((s, p) => s + (p.importe_cent || 0), 0);
    pagosEl.replaceChildren(
      ...pagos.map((p, i) => h("div", { class: "fila-pago" },
        pagos.length > 1
          ? h("select", { class: "forma", "aria-label": "Forma de pago", onchange: (ev) => { p.forma = ev.target.value; } }, cat.formas_pago.map((f) => h("option", { value: f, selected: p.forma === f }, NOMBRE_FORMA[f] || f)))
          : h("div", { class: "chips" }, cat.formas_pago.map((f) => h("button", { type: "button", class: `chip${p.forma === f ? " activa" : ""}`, onclick: () => { p.forma = f; pintaPagos(); } }, NOMBRE_FORMA[f] || f))),
        pagos.length > 1 ? h("input", { class: "importe", inputmode: "decimal", value: ((p.importe_cent || 0) / 100).toFixed(2).replace(".", ","), "aria-label": "Importe", onchange: (ev) => { const c = aCent(ev.target.value); p.importe_cent = c >= 0 ? c : 0; pagosTocados = true; pintaPagos(); } }) : null,
        pagos.length > 1 ? h("button", { type: "button", class: "icono", "aria-label": "Quitar esta forma de pago", onclick: () => { pagos.splice(i, 1); if (pagos.length === 1) pagosTocados = false; pintaPagos(); } }, "×") : null)),
      t > 0 ? h("div", { class: "pie-pagos" },
        pagos.length < 3 ? h("button", { type: "button", class: "enlace", onclick: () => { pagosTocados = true; if (pagos.length === 1) pagos[0].importe_cent = Math.ceil(t / 2); const resto = Math.max(t - pagos.reduce((x, p) => x + (p.importe_cent || 0), 0), 0); pagos.push({ forma: cat.formas_pago.find((f) => !pagos.some((p) => p.forma === f)) || "efectivo", importe_cent: resto }); pintaPagos(); } }, "+ Repartir entre varias formas de pago") : null,
        pagos.length > 1 ? h("span", { class: suma === t ? "cuadra" : "no-cuadra" }, suma === t ? "Cuadra" : `Faltan ${euros(t - suma)}`) : null) : null);
  };

  const refresca = () => {
    lineasEl.replaceChildren(...(estado.caja.length ? estado.caja.map((l, i) => h("div", { class: "linea-ticket" },
      h("div", { class: "concepto" }, h("strong", {}, l.descripcion), l.bono_id ? h("span", { class: "etiqueta" }, "Con bono") : null,
        l.tipo === "servicio" && !l.bono_id && bonosCliente.some((b) => b.servicio_id === l.ref_id)
          ? h("button", { type: "button", class: "enlace", onclick: () => { l.bono_id = bonosCliente.find((b) => b.servicio_id === l.ref_id).id; refresca(); } }, "Pagar con su bono") : null),
      l.tipo === "producto" ? h("div", { class: "cantidad" },
        h("button", { type: "button", class: "icono", "aria-label": "Uno menos", onclick: () => { l.cantidad = Math.max(1, l.cantidad - 1); refresca(); } }, "−"),
        h("span", {}, String(l.cantidad)),
        h("button", { type: "button", class: "icono", "aria-label": "Uno más", onclick: () => { l.cantidad += 1; refresca(); } }, "+")) : h("div", {}),
      l.bono_id ? h("div", { class: "precio" }, euros(0)) : h("input", { class: "precio", inputmode: "decimal", value: (l.precio_cent / 100).toFixed(2).replace(".", ","), "aria-label": "Precio", onchange: (ev) => { const c = aCent(ev.target.value); if (c >= 0) l.precio_cent = c; refresca(); } }),
      h("button", { type: "button", class: "icono quitar", "aria-label": "Quitar", onclick: () => { estado.caja.splice(i, 1); refresca(); } }, "×")))
      : [h("div", { class: "vacio-ticket" }, h("strong", {}, "Ticket vacío"), h("span", {}, "Toca un servicio o un producto para añadirlo."))]));
    totalEl.replaceChildren(h("span", {}, "Total"), h("strong", {}, euros(total())));
    pintaPagos();
  };
  const anade = (l) => { estado.caja.push(l); refresca(); };

  const fichas = (titulo, lista, crear) => h("section", { class: "bloque-caja" }, h("h3", {}, titulo),
    h("div", { class: "rejilla-fichas" }, lista.map((x) => h("button", { type: "button", class: `ficha-venta${x.agotado ? " agotado" : ""}`, disabled: !!x.agotado, onclick: () => anade(crear(x)) },
      h("span", { class: "nombre" }, x.nombre), h("span", { class: "detalle" }, x.detalle), h("span", { class: "precio" }, euros(x.precio_cent))))));
  const servicios = fichas("Servicios", cat.servicios.map((x) => ({ ...x, detalle: `${x.duracion_min} min` })), (x) => lineaDeCatalogo("servicio", x.id));
  const productos = cat.productos.length ? fichas("Productos", cat.productos.map((x) => ({ ...x, detalle: x.stock > 0 ? `Quedan ${x.stock}` : "Agotado", agotado: x.stock <= 0 })), (x) => lineaDeCatalogo("producto", x.id)) : null;

  const bonoForm = h("form", { class: "fila" },
    h("label", {}, "Servicio", h("select", { name: "servicio" }, opciones(cat.servicios, null, "Elige"))),
    h("label", {}, "Sesiones", h("input", { name: "sesiones", type: "number", min: 1, max: 100, value: 5 })),
    h("label", {}, "Precio del bono (€)", h("input", { name: "precio", inputmode: "decimal" })),
    h("button", { type: "submit", class: "secundario" }, "Añadir bono"));
  bonoForm.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!estado.clienteCaja) throw new Error("Un bono se vende a un cliente: búscalo arriba.");
    const sv = porId(cat.servicios, Number(valor(bonoForm, "servicio")));
    const precio = aCent(valor(bonoForm, "precio"));
    if (!sv || !(precio >= 0)) throw new Error("Elige el servicio y pon el precio del bono.");
    const sesiones = Number(valor(bonoForm, "sesiones"));
    anade({ tipo: "bono", ref_id: sv.id, cantidad: 1, sesiones, descripcion: `Bono de ${sesiones} sesiones · ${sv.nombre}`, precio_cent: precio });
  }));

  // Cliente del ticket: buscador en línea
  const resultados = h("div", { class: "resultados" });
  const buscaCliente = h("input", { placeholder: "Buscar cliente por nombre o teléfono", oninput: intenta(async () => {
    const q = buscaCliente.value.trim();
    if (!q) return resultados.replaceChildren();
    const r = await api("GET", "/api/clientes?q=" + encodeURIComponent(q));
    resultados.replaceChildren(...r.clientes.slice(0, 6).map((c) => h("button", { type: "button", onclick: () => { estado.clienteCaja = { id: c.id, nombre: `${c.nombre} ${c.apellidos || ""}`.trim() }; pintaCaja(); } }, `${c.nombre} ${c.apellidos || ""}`, c.telefono ? h("span", { class: "tenue" }, " · " + c.telefono) : null)));
  }) });
  const cabCliente = estado.clienteCaja
    ? h("div", { class: "cliente-ticket" }, h("div", {}, h("span", { class: "tenue" }, "Cliente"), h("strong", {}, estado.clienteCaja.nombre),
        bonosCliente.length ? h("span", { class: "etiqueta" }, `${bonosCliente.length} bono${bonosCliente.length > 1 ? "s" : ""} activo${bonosCliente.length > 1 ? "s" : ""}`) : null),
      h("button", { type: "button", class: "enlace", onclick: () => { estado.clienteCaja = null; estado.caja = estado.caja.filter((l) => !l.cita_id && l.tipo !== "bono"); pintaCaja(); } }, "Cambiar"))
    : h("div", {}, buscaCliente, resultados, h("p", { class: "tenue pequeno" }, "Sin cliente: venta de mostrador."));

  const cobrar = h("button", { type: "button", class: "grande", onclick: intenta(async () => {
    if (!estado.caja.length) throw new Error("Añade algo al ticket.");
    const t = total();
    const lineas = estado.caja.map((l) => ({ tipo: l.tipo, ref_id: l.ref_id, cantidad: l.cantidad, precio_unit_cent: l.bono_id ? null : l.precio_cent,
      cita_id: l.cita_id || null, bono_id: l.bono_id || null, sesiones: l.sesiones || null }));
    const lista = t > 0 ? pagos.filter((p) => p.importe_cent > 0) : [];
    const suma = lista.reduce((s, p) => s + p.importe_cent, 0);
    if (t > 0 && suma !== t) throw new Error(`Los pagos suman ${euros(suma)} y el total es ${euros(t)}.`);
    const ticket = await api("POST", "/api/cobros", { cliente_id: estado.clienteCaja ? estado.clienteCaja.id : null, lineas, pagos: lista });
    estado.caja = []; estado.clienteCaja = null;
    await cargaCatalogo();
    avisa(`Cobrado: ${euros(t)}.`);
    muestraTicket(ticket);
    pintaCaja();
  }) }, "Cobrar");

  const resumen = await api("GET", "/api/caja?dia=" + hoyISO());
  pinta(
    h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Caja"), h("p", { class: "tenue" }, fechaLarga(hoyISO()))),
      h("div", { class: "cifras-cabecera" }, h("div", {}, h("span", { class: "tenue" }, "Cobrado hoy"), h("strong", {}, euros(resumen.total_cent))), h("div", {}, h("span", { class: "tenue" }, "Tickets"), h("strong", {}, String(resumen.tickets))))),
    resumen.cerrada ? h("p", { class: "alerta" }, "La caja de hoy está cerrada: ya no se puede cobrar en este día.") : null,
    h("div", { class: "caja" },
      h("div", { class: "catalogo-caja" }, servicios, productos,
        h("details", { class: "bloque-caja" }, h("summary", {}, "Vender un bono de sesiones"), bonoForm)),
      h("aside", { class: "tarjeta ticket-vivo" }, h("h2", {}, "Ticket"), cabCliente, lineasEl, totalEl, pagosEl, cobrar)),
    pintaResumenCaja(resumen));
  refresca();
}

function pintaResumenCaja(r) {
  const filas = Object.entries(r.por_forma).map(([f, c]) => h("tr", {}, h("td", {}, NOMBRE_FORMA[f] || f), h("td", { class: "num" }, euros(c))));
  const puedeCerrar = ["admin", "recepcion"].includes(estado.yo.rol);
  const cierre = h("form", {},
    h("h3", {}, "Cierre del día"),
    h("div", { class: "fila" },
      h("label", {}, "Fondo inicial (€)", h("input", { name: "fondo", inputmode: "decimal", value: "0" })),
      h("label", {}, "Efectivo contado (€)", h("input", { name: "contado", inputmode: "decimal", required: true })),
      h("button", { type: "submit" }, "Cerrar caja")));
  cierre.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const contado = aCent(valor(cierre, "contado")); const fondo = aCent(valor(cierre, "fondo") || "0");
    if (!(contado >= 0) || !(fondo >= 0)) throw new Error("Pon el efectivo contado y el fondo en euros.");
    if (!confirm("Después de cerrar no se puede cobrar en este día. ¿Cerrar la caja?")) return;
    const c = await api("POST", "/api/caja/cierre", { dia: r.dia, efectivo_contado_cent: contado, fondo_inicial_cent: fondo });
    avisa(c.diferencia_cent === 0 ? "Caja cerrada y cuadrada." : `Caja cerrada con descuadre de ${euros(c.diferencia_cent)}.`, c.diferencia_cent !== 0);
    pintaCaja();
  }));
  return h("div", { class: "tarjeta" },
    h("h2", {}, "Movimientos y cierre de hoy"),
    r.stock_bajo.length ? h("p", { class: "alerta" }, "Stock bajo: " + r.stock_bajo.map((p) => `${p.nombre} (${p.stock})`).join(", ")) : null,
    h("p", {}, `${r.tickets} tickets · total ${euros(r.total_cent)}`),
    h("table", {}, h("tbody", {}, filas)),
    h("h3", {}, "Tickets"),
    r.tickets_dia.length ? h("table", {}, h("tbody", {}, r.tickets_dia.map((t) => h("tr", {},
      h("td", {}, h("button", { type: "button", class: "enlace", onclick: intenta(async () => muestraTicket(await api("GET", `/api/tickets/${t.id}`))) }, t.numero)),
      h("td", {}, t.fecha.slice(11)), h("td", {}, t.cliente || "—"), h("td", { class: "num" }, euros(t.total_cent)))))) : h("p", { class: "vacio" }, "Todavía no hay tickets."),
    r.cerrada ? h("p", { class: "alerta" }, `Caja cerrada. Efectivo esperado ${euros(r.cierre.efectivo_esperado_cent)}, contado ${euros(r.cierre.efectivo_contado_cent)}, diferencia ${euros(r.cierre.diferencia_cent)}.`)
      : puedeCerrar ? cierre : h("p", { class: "vacio" }, "El cierre lo hace recepción o administración."));
}

function muestraTicket(t) {
  abreDialogo(h("div", { class: "ticket" },
    h("div", { class: "centro" }, h("strong", {}, t.centro.nombre), t.centro.nif ? h("div", {}, "NIF " + t.centro.nif) : null, t.centro.direccion ? h("div", {}, t.centro.direccion) : null),
    h("p", {}, `Ticket ${t.numero}`, h("br"), `${t.fecha.slice(8, 10)}/${t.fecha.slice(5, 7)}/${t.fecha.slice(0, 4)} ${t.fecha.slice(11, 16)}`, h("br"), t.cliente ? `Cliente: ${t.cliente}` : null),
    h("table", {}, h("tbody", {}, t.lineas.map((l) => h("tr", {}, h("td", {}, `${l.cantidad} × ${l.descripcion}${l.bono_id ? " (bono)" : ""}`), h("td", { class: "num" }, euros(l.total_cent)))),
      h("tr", {}, h("th", {}, "Total"), h("th", { class: "num" }, euros(t.total_cent))),
      t.pagos.map((p) => h("tr", {}, h("td", {}, NOMBRE_FORMA[p.forma] || p.forma), h("td", { class: "num" }, euros(p.importe_cent)))))),
    h("p", {}, `Le atendió: ${t.cobrado_por_nombre}`),
    h("p", { class: "vacio" }, t.aviso)),
  h("div", { class: "acciones no-imprimir" }, h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir"), h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

// ---------- módulos del sector en la ficha (C3) ----------
function tieneModulo(m) { return estado.cat.perfil.modulos.includes(m); }
function esGestion() { return ["admin", "recepcion"].includes(estado.yo.rol); }

function modulosFicha(c) {
  const bloques = [];
  if (tieneModulo("formula_color")) bloques.push(bloqueFormulas(c));
  if (tieneModulo("consentimientos")) bloques.push(bloqueConsentimientos(c));
  if (tieneModulo("fotos")) bloques.push(bloqueFotos(c));
  if (tieneModulo("odontograma")) bloques.push(bloqueOdontograma(c));
  if (tieneModulo("plan_tratamiento")) bloques.push(bloquePlanes(c));
  return bloques.length ? h("div", { class: "columnas" }, bloques) : null;
}

function bloqueFormulas(c) {
  const lista = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/formulas`);
    lista.replaceChildren(r.formulas.length ? h("table", {}, h("tbody", {}, r.formulas.map((f) => h("tr", {},
      h("td", {}, f.fecha), h("td", {}, `${f.marca} ${f.tono}${f.oxidante ? " · " + f.oxidante : ""}${f.proporcion ? " · " + f.proporcion : ""}`),
      h("td", {}, f.tiempo_min ? `${f.tiempo_min} min` : ""), h("td", {}, [f.zona, f.resultado].filter(Boolean).join(" · ")))))) : h("p", { class: "vacio" }, "Sin fórmulas todavía."));
  });
  const form = h("form", {},
    h("div", { class: "fila" },
      h("label", {}, "Marca", h("input", { name: "marca", required: true, maxlength: 60 })),
      h("label", {}, "Tono", h("input", { name: "tono", required: true, maxlength: 60 })),
      h("label", {}, "Oxidante", h("input", { name: "oxidante", maxlength: 30, placeholder: "20 vol" }))),
    h("div", { class: "fila" },
      h("label", {}, "Proporción", h("input", { name: "proporcion", maxlength: 30, placeholder: "1:1,5" })),
      h("label", {}, "Tiempo (min)", h("input", { name: "tiempo_min", type: "number", min: 1, max: 240 })),
      h("label", {}, "Zona", h("input", { name: "zona", maxlength: 60, placeholder: "raíz, medios…" }))),
    h("label", {}, "Resultado", h("input", { name: "resultado", maxlength: 500 })),
    h("div", { class: "acciones" }, h("button", { type: "submit" }, "Guardar fórmula")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { marca: valor(form, "marca"), tono: valor(form, "tono") };
    for (const k of ["oxidante", "proporcion", "zona", "resultado"]) if (valor(form, k)) datos[k] = valor(form, k);
    if (valor(form, "tiempo_min")) datos.tiempo_min = Number(valor(form, "tiempo_min"));
    await api("POST", `/api/clientes/${c.id}/formulas`, datos);
    form.reset(); avisa("Fórmula guardada."); carga();
  }));
  carga();
  return h("div", { class: "tarjeta" }, h("h2", {}, "Fórmula de color"), lista, h("h3", {}, "Nueva fórmula"), form);
}

function bloqueConsentimientos(c) {
  const lista = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/consentimientos`);
    lista.replaceChildren(r.consentimientos.length ? h("table", {}, h("tbody", {}, r.consentimientos.map((x) => h("tr", {},
      h("td", {}, h("button", { type: "button", class: "secundario", onclick: intenta(async () => verConsentimiento(await api("GET", `/api/consentimientos/${x.id}`), carga)) }, x.plantilla)),
      h("td", {}, x.firmado_en.replace("T", " ")),
      h("td", {}, x.revocado_en ? h("span", { class: "etiqueta" }, "retirado") : "vigente"))))) : h("p", { class: "vacio" }, "Sin consentimientos firmados."));
  });
  carga();
  return h("div", { class: "tarjeta" }, h("h2", {}, "Consentimientos"), lista,
    h("div", { class: "acciones" }, h("button", { type: "button", onclick: intenta(async () => dialogoFirma(c, (await api("GET", "/api/consentimientos/plantillas")), carga)) }, "Firmar en la tablet")));
}

function lienzoFirma() {
  const lienzo = h("canvas", { class: "firma", width: 600, height: 200 });
  const ctx = lienzo.getContext("2d");
  ctx.lineWidth = 3; ctx.lineCap = "round"; ctx.strokeStyle = "#1f2328";
  let pintando = false; lienzo.trazos = 0;
  const punto = (ev) => { const r = lienzo.getBoundingClientRect(); return [(ev.clientX - r.left) * lienzo.width / r.width, (ev.clientY - r.top) * lienzo.height / r.height]; };
  lienzo.addEventListener("pointerdown", (ev) => { pintando = true; lienzo.setPointerCapture(ev.pointerId); ctx.beginPath(); ctx.moveTo(...punto(ev)); });
  lienzo.addEventListener("pointermove", (ev) => { if (!pintando) return; ctx.lineTo(...punto(ev)); ctx.stroke(); lienzo.trazos += 1; });
  lienzo.addEventListener("pointerup", () => { pintando = false; });
  lienzo.borrar = () => { ctx.clearRect(0, 0, lienzo.width, lienzo.height); lienzo.trazos = 0; };
  return lienzo;
}

function dialogoFirma(c, r, alTerminar) {
  if (!r.plantillas.length) { avisa("Este sector todavía no tiene textos de consentimiento.", true); return; }
  const sel = h("select", {}, r.plantillas.map((p, i) => h("option", { value: i }, p.nombre)));
  const texto = h("div", { class: "documento" });
  const explicacion = h("textarea", { maxlength: 3000, placeholder: "Qué se ha explicado (riesgos, cuidados, alternativas)" });
  const etiquetaExp = h("label", {}, "Explicación del profesional", explicacion);
  const pon = () => {
    const p = r.plantillas[Number(sel.value)];
    texto.replaceChildren(h("p", { class: "alerta" }, r.aviso), ...p.parrafos.map((x) => h("p", {}, x)));
    etiquetaExp.hidden = !p.pide_explicacion;
  };
  sel.addEventListener("change", pon); pon();
  const lienzo = lienzoFirma();
  abreDialogo(h("h2", {}, `Consentimiento de ${c.nombre} ${c.apellidos || ""}`), h("label", {}, "Documento", sel), texto, etiquetaExp,
    h("p", {}, "Firma del cliente:"), lienzo,
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => lienzo.borrar() }, "Borrar firma"),
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"),
      h("button", { type: "button", onclick: intenta(async () => {
        if (lienzo.trazos < 5) throw new Error("Falta la firma del cliente.");
        const p = r.plantillas[Number(sel.value)];
        const datos = { plantilla: p.nombre, firma_png_base64: lienzo.toDataURL("image/png") };
        if (p.pide_explicacion) datos.explicacion = explicacion.value.trim();
        const firmado = await api("POST", `/api/clientes/${c.id}/consentimientos`, datos);
        avisa("Consentimiento firmado y guardado."); verConsentimiento(firmado, alTerminar); alTerminar();
      }) }, "Guardar firmado")));
}

function verConsentimiento(x, alTerminar) {
  abreDialogo(h("h2", {}, x.plantilla),
    h("pre", { class: "documento" }, x.documento),
    h("img", { class: "firma", src: x.firma, alt: "Firma del cliente" }),
    h("p", { class: x.integro ? "vacio huella" : "alerta huella" }, x.integro ? `Huella SHA-256 del documento: ${x.documento_sha256} (comprobada)` : "¡Las huellas no cuadran! El documento o la firma se han cambiado."),
    x.revocado_en ? h("p", { class: "alerta" }, `Retirado el ${x.revocado_en.replace("T", " ")}${x.motivo ? ": " + x.motivo : ""}`) : null,
    h("div", { class: "acciones no-imprimir" },
      !x.revocado_en && esGestion() ? h("button", { type: "button", class: "peligro", onclick: intenta(async () => {
        const motivo = prompt("¿Retirar este consentimiento? Motivo (opcional):");
        if (motivo === null) return;
        await api("POST", `/api/consentimientos/${x.id}/retirar`, { motivo: motivo || null });
        avisa("Consentimiento retirado."); cierraDialogo(); alTerminar();
      }) }, "Retirar") : null,
      h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir"),
      h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

function bloqueFotos(c) {
  const lista = h("div", { class: "fotos" }, h("p", { class: "cargando" }, "Cargando…"));
  const urls = [];
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/archivos`);
    urls.splice(0).forEach((u) => URL.revokeObjectURL(u));
    const nodos = [];
    for (const a of r.archivos) {
      const img = h("img", { alt: a.tipo });
      const resp = await fetch(`/api/archivos/${a.id}`, { headers: { Authorization: "Bearer " + estado.token } });
      if (resp.ok) { const u = URL.createObjectURL(await resp.blob()); urls.push(u); img.src = u; }
      nodos.push(h("figure", {}, a.mime.startsWith("image/") ? img : h("p", {}, "Documento PDF"),
        h("figcaption", {}, `${a.tipo === "foto_antes" ? "Antes" : a.tipo === "foto_despues" ? "Después" : "Documento"}${a.zona ? " · " + a.zona : ""} · ${a.momento.slice(0, 10)}`)));
    }
    lista.replaceChildren(...(nodos.length ? nodos : [h("p", { class: "vacio" }, "Sin fotos.")]));
  });
  const form = h("form", {},
    h("div", { class: "fila" },
      h("label", {}, "Tipo", h("select", { name: "tipo" }, h("option", { value: "foto_antes" }, "Antes"), h("option", { value: "foto_despues" }, "Después"), h("option", { value: "documento" }, "Documento (PDF o imagen)"))),
      h("label", {}, "Zona", h("input", { name: "zona", maxlength: 60, placeholder: "rostro, piernas…" }))),
    h("label", {}, "Archivo", h("input", { name: "archivo", type: "file", accept: "image/jpeg,image/png,image/webp,application/pdf", capture: "environment", required: true })),
    h("div", { class: "acciones" }, h("button", { type: "submit" }, "Guardar foto")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const archivo = form.elements.archivo.files[0];
    if (!archivo) throw new Error("Elige una foto.");
    const contenido = await new Promise((ok, mal) => { const lector = new FileReader(); lector.onload = () => ok(String(lector.result).split(",")[1]); lector.onerror = mal; lector.readAsDataURL(archivo); });
    const datos = { tipo: valor(form, "tipo"), contenido_base64: contenido };
    if (valor(form, "zona")) datos.zona = valor(form, "zona");
    await api("POST", `/api/clientes/${c.id}/archivos`, datos);
    form.reset(); avisa("Foto guardada."); carga();
  }));
  carga();
  return h("div", { class: "tarjeta" }, h("h2", {}, "Fotos antes y después"), lista, form);
}

// ---------- dental: odontograma y plan de tratamiento (C4) ----------
function esClinico() { return ["admin", "profesional"].includes(estado.yo.rol); }
let leyendaOdonto = null;
async function leyenda() { if (!leyendaOdonto) leyendaOdonto = await api("GET", "/api/odontograma/leyenda"); return leyendaOdonto; }

// Filas del odontograma como se ve al paciente de frente: su derecha (cuadrantes 1, 4, 5 y 8) a la izquierda.
const FILAS_PERMANENTES = [[18, 17, 16, 15, 14, 13, 12, 11, 21, 22, 23, 24, 25, 26, 27, 28], [48, 47, 46, 45, 44, 43, 42, 41, 31, 32, 33, 34, 35, 36, 37, 38]];
const FILAS_TEMPORALES = [[55, 54, 53, 52, 51, 61, 62, 63, 64, 65], [85, 84, 83, 82, 81, 71, 72, 73, 74, 75]];

function pieza(n, datos, alPulsar) {
  const d = datos[String(n)] || { estado: null, caras: {} };
  const derecha = [1, 4, 5, 8].includes(Math.floor(n / 10)); // en esas piezas, mesial queda a la derecha
  const superior = [1, 2, 5, 6].includes(Math.floor(n / 10));
  const cara = (c) => h("span", { class: `cara ${d.caras[c] || ""}`, title: c }, "");
  const arriba = superior ? "V" : "L", abajo = superior ? "L" : "V";
  const izq = derecha ? "D" : "M", der = derecha ? "M" : "D";
  return h("button", { type: "button", class: `pieza ${d.estado || ""}`, onclick: () => alPulsar(n), title: `Pieza ${n}${d.estado ? " · " + d.estado : ""}`, "aria-label": `Pieza ${n}${d.estado ? ", " + d.estado : ""}` },
    h("span", { class: "num" }, String(n)),
    h("span", { class: "caras" }, h("span", {}, ""), cara(arriba), h("span", {}, ""), cara(izq), cara("O"), cara(der), h("span", {}, ""), cara(abajo), h("span", {}, "")));
}

function bloqueOdontograma(c) {
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  let temporales = false;
  const carga = intenta(async () => {
    const [ley, r] = await Promise.all([leyenda(), api("GET", `/api/clientes/${c.id}/odontograma`)]);
    const filas = temporales ? FILAS_TEMPORALES : FILAS_PERMANENTES;
    const rejilla = h("div", { class: "odontograma" }, filas.map((fila) => h("div", { class: "arcada" }, fila.map((n) => pieza(n, r.piezas, (x) => dialogoPieza(c, x, ley, r, carga))))));
    const usados = new Set();
    for (const p of Object.values(r.piezas)) { if (p.estado) usados.add(p.estado); Object.values(p.caras).forEach((e) => usados.add(e)); }
    const nombres = { ...ley.estados_pieza, ...ley.estados_cara };
    cuerpo.replaceChildren(rejilla,
      usados.size ? h("p", { class: "leyenda" }, [...usados].map((e) => h("span", { class: `muestra ${e}` }, nombres[e] || e))) : h("p", { class: "vacio" }, "Sin hallazgos anotados."));
  });
  estado.recargaOdonto = carga; // el plan lo refresca al marcar un tratamiento como hecho
  const cambiar = h("button", { type: "button", class: "secundario", onclick: () => { temporales = !temporales; cambiar.textContent = temporales ? "Ver permanentes" : "Ver temporales"; carga(); } }, "Ver temporales");
  carga();
  return h("div", { class: "tarjeta ancha" }, h("h2", {}, "Odontograma"), h("p", { class: "vacio" }, "Numeración FDI. Pulsa una pieza para ver su historial" + (esClinico() ? " o anotar." : ".")), cuerpo, h("div", { class: "acciones" }, cambiar));
}

function dialogoPieza(c, n, ley, r, alTerminar) {
  const historial = r.historial.filter((x) => x.pieza === n);
  const selCara = h("select", { name: "cara" }, h("option", { value: "" }, "Pieza entera"), Object.keys(ley.caras).map((k) => h("option", { value: k }, `${k} · ${nombreCara(n, k, ley)}`)));
  const selEstado = h("select", { name: "estado" });
  const ponEstados = () => { const lista = selCara.value ? ley.estados_cara : ley.estados_pieza; selEstado.replaceChildren(...Object.entries(lista).map(([k, v]) => h("option", { value: k }, v))); };
  selCara.addEventListener("change", ponEstados); ponEstados();
  const form = h("form", {}, h("div", { class: "fila" }, h("label", {}, "Cara", selCara), h("label", {}, "Estado", selEstado)),
    h("label", {}, "Nota", h("input", { name: "nota", maxlength: 300 })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"), h("button", { type: "submit" }, "Anotar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { pieza: n, cara: selCara.value, estado: selEstado.value };
    if (valor(form, "nota")) datos.nota = valor(form, "nota");
    await api("POST", `/api/clientes/${c.id}/odontograma`, datos);
    cierraDialogo(); avisa(`Pieza ${n} anotada.`); alTerminar();
  }));
  const nombres = { ...ley.estados_pieza, ...ley.estados_cara };
  abreDialogo(h("h2", {}, `Pieza ${n}`),
    historial.length ? h("table", {}, h("tbody", {}, historial.map((x) => h("tr", {}, h("td", {}, x.momento.slice(0, 10)), h("td", {}, x.cara ? nombreCara(n, x.cara, ley) : "pieza"), h("td", {}, nombres[x.estado] || x.estado), h("td", {}, x.persona), h("td", {}, x.nota || ""))))) : h("p", { class: "vacio" }, "Sin anotaciones en esta pieza."),
    esClinico() ? form : h("div", { class: "acciones" }, h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}
function nombreCara(n, k, ley) {
  if (k === "O" && n % 10 <= 3) return "incisal";
  if (k === "L" && [1, 2, 5, 6].includes(Math.floor(n / 10))) return "palatina";
  return ley.caras[k];
}

const ESTADOS_PLAN = { borrador: "Borrador", presupuestado: "Presupuestado", aceptado: "Aceptado", rechazado: "Rechazado", terminado: "Terminado" };
const ESTADOS_LINEA = { propuesta: "Propuesta", aceptada: "Pendiente", no_aceptada: "No aceptada", hecha: "Hecha" };

function bloquePlanes(c) {
  const lista = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/planes`);
    lista.replaceChildren(r.planes.length ? h("table", {}, h("tbody", {}, r.planes.map((p) => h("tr", {},
      h("td", {}, h("button", { type: "button", class: "secundario", onclick: intenta(async () => dialogoPlan(await api("GET", `/api/planes/${p.id}`), carga)) }, p.titulo)),
      h("td", {}, h("span", { class: `etiqueta plan-${p.estado}` }, ESTADOS_PLAN[p.estado])),
      h("td", {}, p.presupuesto_numero || ""),
      h("td", {}, p.total_cent !== null ? euros(p.total_cent) : ""),
      h("td", {}, p.pendiente_cent ? `pendiente ${euros(p.pendiente_cent)}` : ""))))) : h("p", { class: "vacio" }, "Sin planes de tratamiento."));
  });
  carga();
  return h("div", { class: "tarjeta" }, h("h2", {}, "Plan de tratamiento"), lista,
    esClinico() ? h("div", { class: "acciones" }, h("button", { type: "button", onclick: intenta(async () => {
      const titulo = prompt("Título del plan:", "Plan de tratamiento");
      if (!titulo) return;
      dialogoPlan(await api("POST", `/api/clientes/${c.id}/planes`, { titulo }), carga);
    }) }, "Nuevo plan")) : null);
}

function dialogoPlan(p, alCambiar) {
  const cat = estado.cat;
  const recarga = (nuevo) => { alCambiar(); if (estado.recargaOdonto) estado.recargaOdonto(); dialogoPlan(nuevo, alCambiar); };
  const marcadas = new Set(p.lineas.map((l) => l.id));
  const filas = [];
  for (const fase of p.fases) {
    filas.push(h("tr", {}, h("th", { colspan: 4 }, `Fase ${fase}`)));
    for (const l of p.lineas.filter((x) => x.fase === fase)) {
      const accion = [];
      if (p.estado === "borrador" && esClinico()) accion.push(h("button", { type: "button", class: "peligro", onclick: intenta(async () => recarga(await api("DELETE", `/api/planes/lineas/${l.id}`))) }, "Quitar"));
      if (p.estado === "presupuestado") accion.push(h("input", { type: "checkbox", checked: true, "aria-label": "Acepta esta línea", onchange: (ev) => { if (ev.target.checked) marcadas.add(l.id); else marcadas.delete(l.id); } }));
      if (l.estado === "aceptada" && esClinico()) accion.push(h("button", { type: "button", onclick: () => dialogoHecha(p, l, recarga) }, "Hecho"));
      filas.push(h("tr", {}, h("td", {}, l.descripcion, l.exento_iva ? "" : h("span", { class: "etiqueta" }, "con IVA")),
        h("td", {}, euros(l.precio_cent)),
        h("td", {}, p.estado === "borrador" ? "" : h("span", { class: `etiqueta linea-${l.estado}` }, ESTADOS_LINEA[l.estado]), l.hecha_en ? ` ${l.hecha_en.slice(0, 10)}` : ""),
        h("td", { class: "no-imprimir" }, accion)));
    }
  }
  const s = p.sumas_cent;
  const sumas = h("p", {}, `Total ${euros(s.total)} (exento de IVA ${euros(s.exento_iva)}, con IVA ${euros(s.con_iva)})`,
    p.estado !== "borrador" && p.estado !== "presupuestado" ? ` · aceptado ${euros(s.aceptado)} · hecho ${euros(s.hecho)} · pendiente ${euros(s.pendiente)}` : "");
  const acciones = [];
  let formLinea = null;
  if (p.estado === "borrador" && esClinico()) {
    formLinea = h("form", { class: "no-imprimir" },
      h("div", { class: "fila" },
        h("label", {}, "Servicio", h("select", { name: "servicio_id" }, cat.servicios.map((x) => h("option", { value: x.id }, `${x.nombre} · ${euros(x.precio_cent)}${x.exento_iva ? "" : " · con IVA"}`)))),
        h("label", {}, "Fase", h("input", { name: "fase", type: "number", min: 1, max: 20, value: p.fases.length ? Math.max(...p.fases) : 1 }))),
      h("div", { class: "fila" },
        h("label", {}, "Pieza (FDI)", h("input", { name: "pieza", type: "number", min: 11, max: 85, placeholder: "opcional" })),
        h("label", {}, "Cara", h("select", { name: "cara" }, ["", "O", "M", "D", "V", "L"].map((k) => h("option", { value: k }, k || "—")))),
        h("label", {}, "Precio (€)", h("input", { name: "precio", inputmode: "decimal", placeholder: "el del servicio" }))),
      h("div", { class: "acciones" }, h("button", { type: "submit", class: "secundario" }, "Añadir línea")));
    formLinea.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const datos = { servicio_id: Number(valor(formLinea, "servicio_id")), fase: Number(valor(formLinea, "fase") || 1), cara: valor(formLinea, "cara") };
      if (valor(formLinea, "pieza")) datos.pieza = Number(valor(formLinea, "pieza"));
      if (valor(formLinea, "precio")) { datos.precio_cent = aCent(valor(formLinea, "precio")); if (Number.isNaN(datos.precio_cent)) throw new Error("Precio no válido."); }
      recarga(await api("POST", `/api/planes/${p.id}/lineas`, datos));
    }));
  }
  if (p.estado === "borrador" && p.lineas.length) acciones.push(h("button", { type: "button", onclick: intenta(async () => {
    if (!confirm("Al presentar el presupuesto ya no se pueden cambiar las líneas. ¿Seguir?")) return;
    recarga(await api("POST", `/api/planes/${p.id}/presentar`, {}));
  }) }, "Presentar presupuesto"));
  if (p.estado === "presupuestado") {
    acciones.push(h("button", { type: "button", class: "peligro", onclick: intenta(async () => { if (confirm("¿El cliente rechaza el presupuesto?")) recarga(await api("POST", `/api/planes/${p.id}/decidir`, { rechazar: true })); }) }, "Rechazado"));
    acciones.push(h("button", { type: "button", onclick: intenta(async () => {
      if (!marcadas.size) throw new Error("Marca lo que acepta o pulsa «Rechazado».");
      recarga(await api("POST", `/api/planes/${p.id}/decidir`, { aceptadas: [...marcadas] }));
    }) }, "Acepta lo marcado"));
  }
  if (p.estado !== "borrador") acciones.push(h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir"));
  acciones.push(h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"));
  abreDialogo(h("h2", {}, p.titulo),
    h("p", {}, h("span", { class: `etiqueta plan-${p.estado}` }, ESTADOS_PLAN[p.estado]),
      p.presupuesto_numero ? ` Presupuesto ${p.presupuesto_numero} del ${p.presupuestado_en}, válido hasta el ${p.valido_hasta}` : ""),
    p.lineas.length ? h("table", {}, h("tbody", {}, filas)) : h("p", { class: "vacio" }, "Añade los tratamientos por fases."),
    sumas, p.estado !== "borrador" ? h("p", { class: "vacio" }, p.aviso) : null,
    cat.perfil.nota_iva ? h("p", { class: "vacio no-imprimir" }, cat.perfil.nota_iva) : null,
    formLinea, h("div", { class: "acciones no-imprimir" }, acciones));
}

function dialogoHecha(p, l, recarga) {
  const sel = h("select", {}, h("option", { value: "" }, "No anotar"));
  leyenda().then((ley) => { const lista = l.cara ? ley.estados_cara : ley.estados_pieza; sel.append(...Object.entries(lista).map(([k, v]) => h("option", { value: k }, v))); }).catch((e) => avisa(e.message, true));
  abreDialogo(h("h2", {}, `Hecho: ${l.descripcion}`),
    l.pieza ? h("label", {}, `Anotar en el odontograma (pieza ${l.pieza}${l.cara ? ", cara " + l.cara : ""})`, sel) : h("p", { class: "vacio" }, "Sin pieza: no se anota en el odontograma."),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => dialogoPlan(p, () => {}) }, "Volver"),
      h("button", { type: "button", onclick: intenta(async () => {
        const datos = {};
        if (l.pieza && sel.value) datos.estado_odontograma = sel.value;
        recarga(await api("POST", `/api/planes/lineas/${l.id}/hecha`, datos));
        avisa("Tratamiento marcado como hecho.");
      }) }, "Marcar hecho")));
}

// ---------- gestión: stock, comisiones y avisos (C3) ----------
async function pintaGestion() {
  const bloques = [];
  if (tieneModulo("comisiones")) bloques.push(await bloqueComisiones());
  if (tieneModulo("stock")) bloques.push(await bloqueStock());
  if (tieneModulo("avisos") && esGestion()) bloques.push(await bloqueAvisos());
  pinta(bloques.length ? bloques : h("p", { class: "vacio" }, "Nada que gestionar en este sector."));
}

async function bloqueComisiones() {
  const desde = h("input", { type: "date", value: hoyISO().slice(0, 8) + "01" });
  const hasta = h("input", { type: "date", value: hoyISO() });
  const tabla = h("div");
  const carga = intenta(async () => {
    const r = await api("GET", `/api/comisiones?desde=${desde.value}&hasta=${hasta.value}`);
    tabla.replaceChildren(r.comisiones.length ? h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Persona"), h("th", { class: "num" }, "Servicios"), h("th", { class: "num" }, "Comisión"), h("th", { class: "num" }, "Producto"), h("th", { class: "num" }, "Comisión"), h("th", { class: "num" }, "Total"))),
      h("tbody", {}, r.comisiones.map((x) => h("tr", {}, h("td", {}, x.persona), h("td", { class: "num" }, euros(x.base_servicios_cent)), h("td", { class: "num" }, euros(x.comision_servicios_cent)), h("td", { class: "num" }, euros(x.base_productos_cent)), h("td", { class: "num" }, euros(x.comision_productos_cent)), h("td", { class: "num" }, euros(x.total_cent))))))
      : h("p", { class: "vacio" }, "Sin ventas en esas fechas."));
  });
  desde.addEventListener("change", carga); hasta.addEventListener("change", carga);
  await carga();
  return h("div", { class: "tarjeta" }, h("h2", {}, estado.yo.rol === "admin" ? "Comisiones" : "Mis comisiones"),
    h("div", { class: "fila" }, h("label", {}, "Desde", desde), h("label", {}, "Hasta", hasta)), tabla);
}

async function bloqueStock() {
  const r = await api("GET", "/api/stock");
  const fila = (p) => {
    const cantidad = h("input", { type: "number", min: 0, max: 100000, placeholder: "unidades" });
    return h("tr", {}, h("td", {}, p.nombre), h("td", { class: "num" }, String(p.stock)), h("td", { class: "num" }, String(p.stock_minimo)),
      h("td", {}, p.bajo ? h("span", { class: "etiqueta aviso-stock" }, "bajo mínimo") : ""),
      esGestion() ? h("td", {}, h("div", { class: "fila" }, cantidad,
        h("button", { type: "button", onclick: intenta(async () => { await api("POST", `/api/stock/${p.id}/entrada`, { cantidad: Number(cantidad.value) }); avisa("Entrada guardada."); muestra("gestion"); }) }, "Entrada"),
        h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
          const nota = prompt("Motivo del ajuste (rotura, recuento…):"); if (!nota) return;
          await api("POST", `/api/stock/${p.id}/ajuste`, { contado: Number(cantidad.value), nota }); avisa("Stock ajustado al recuento."); muestra("gestion");
        }) }, "Ajustar a recuento"))) : null);
  };
  return h("div", { class: "tarjeta" }, h("h2", {}, "Stock"),
    r.bajo_minimo.length ? h("p", { class: "alerta" }, "Pedir: " + r.bajo_minimo.map((p) => `${p.nombre} (faltan ${p.faltan || 1})`).join(", ")) : null,
    h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Producto"), h("th", { class: "num" }, "Stock"), h("th", { class: "num" }, "Mínimo"), h("th", {}, ""), esGestion() ? h("th", {}, "Entrada o recuento") : null)),
      h("tbody", {}, r.productos.map(fila))));
}

const NOMBRES_AVISO = { recordatorio: "Recordatorio la víspera", cumpleanos: "Cumpleaños", sin_venir: "Clientes sin venir", resena: "Petición de reseña" };

async function bloqueAvisos() {
  const conf = await api("GET", "/api/avisos/config");
  const dia = hoyISO();
  const lista = h("div");
  const pon = (avisos) => lista.replaceChildren(avisos.length ? h("table", {}, h("tbody", {}, avisos.map((a) => h("tr", {},
    h("td", {}, NOMBRES_AVISO[a.tipo]), h("td", {}, `${a.cliente} · ${a.destino}`), h("td", {}, a.texto),
    h("td", {}, a.estado === "preparado" ? h("div", { class: "fila" },
      h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await navigator.clipboard.writeText(a.texto); avisa("Texto copiado."); }) }, "Copiar"),
      h("button", { type: "button", onclick: intenta(async () => { await api("POST", `/api/avisos/${a.id}/estado`, { estado: "hecho_a_mano" }); muestra("gestion"); }) }, "Hecho"),
      h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await api("POST", `/api/avisos/${a.id}/estado`, { estado: "descartado" }); muestra("gestion"); }) }, "Descartar"))
      : a.estado === "hecho_a_mano" ? "hecho" : "descartado"))))) : h("p", { class: "vacio" }, "No hay avisos preparados para hoy."));
  pon((await api("GET", `/api/avisos?dia=${dia}`)).avisos);
  const interruptores = conf.tipos.map((t) => h("label", { class: "casilla" },
    h("input", { type: "checkbox", checked: t.activo, disabled: estado.yo.rol !== "admin", onchange: intenta(async (ev) => { await api("PATCH", `/api/avisos/config/${t.tipo}`, { activo: ev.target.checked }); avisa("Guardado."); }) }),
    NOMBRES_AVISO[t.tipo] + (t.dias ? ` (${t.dias} días)` : "")));
  return h("div", { class: "tarjeta" }, h("h2", {}, "Avisos de hoy"), h("p", { class: "alerta" }, conf.aviso + " Se mandan a mano desde el teléfono o el correo del centro."),
    h("div", { class: "fila" }, interruptores), lista,
    h("div", { class: "acciones" }, h("button", { type: "button", onclick: intenta(async () => { const r = await api("POST", `/api/avisos/generar?dia=${dia}`); avisa(`${r.nuevos} avisos nuevos.`); pon(r.avisos); }) }, "Preparar los avisos de hoy")));
}

// ---------- puesta en marcha ----------
document.addEventListener("DOMContentLoaded", () => {
  for (const b of document.querySelectorAll("#pestanas button")) b.addEventListener("click", () => muestra(b.dataset.vista));
  document.getElementById("salir").addEventListener("click", () => salirSesion(true));
  inicio().catch((e) => { principal().replaceChildren(h("p", { class: "error" }, "No se ha podido arrancar: " + e.message)); });
});

// ---------- utilidades de la versión pulida ----------
function colorPersona(id) {
  const lista = (estado.cat ? estado.cat.personas : []).filter((p) => p.tiene_agenda).map((p) => p.id);
  const i = Math.max(0, lista.indexOf(id));
  return `--c:${COLORES[i % COLORES.length]}`;
}
function fechaCorta(iso) {
  const d = new Date(iso.slice(0, 10) + "T12:00");
  const dia = d.toLocaleDateString("es-ES", { weekday: "short", day: "numeric", month: "short" });
  return iso.length > 10 ? `${dia}, ${iso.slice(11, 16)}` : dia;
}
function enlaceWhatsApp(telefono, texto) {
  let n = String(telefono).replace(/[^0-9+]/g, "");
  if (n.startsWith("+")) n = n.slice(1); else if (n.length === 9) n = "34" + n;
  return `https://wa.me/${n}?text=${encodeURIComponent(texto)}`;
}
function refrescaVista() { muestra(estado.vista === "clientes" ? "agenda" : estado.vista); }
function saludo() { const h0 = new Date().getHours(); return h0 < 14 ? "Buenos días" : h0 < 21 ? "Buenas tardes" : "Buenas noches"; }
function cobrarCita(c) {
  estado.caja = [{ tipo: "servicio", ref_id: c.servicio_id, cantidad: 1, cita_id: c.id, descripcion: `${c.servicio} · cita de las ${c.inicio.slice(11, 16)}`, precio_cent: c.precio_cent }];
  estado.clienteCaja = { id: c.cliente_id, nombre: c.cliente };
  muestra("caja");
}

// ---------- Hoy ----------
async function pintaHoy() {
  const r = await api("GET", "/api/hoy");
  const ahora = new Date(); ahora.setMinutes(ahora.getMinutes() - ahora.getTimezoneOffset());
  const ya = ahora.toISOString().slice(0, 16);
  const estadoCita = (c) => c.estado === "hecha" ? ["Atendida", "ok"] : c.estado === "no_vino" ? ["No vino", "mal"]
    : c.llego_en ? ["En el centro", "en"] : c.fin < ya ? ["Sin marcar", "aviso"] : ["Pendiente", ""];
  const kpi = (titulo, cifra, detalle, accion) => h("button", { type: "button", class: "kpi", onclick: accion || null, disabled: !accion },
    h("span", { class: "tenue" }, titulo), h("strong", {}, cifra), h("span", { class: "detalle" }, detalle));
  const filas = r.citas.map((c) => {
    const [txt, cls] = estadoCita(c);
    return h("div", { class: `fila-hoy${c.estado === "hecha" || c.estado === "no_vino" ? " pasada" : ""}`, style: colorPersona(c.persona_id) },
      h("span", { class: "hora" }, c.inicio.slice(11, 16)),
      h("button", { type: "button", class: "quien", onclick: () => abreFicha(c.cliente_id) }, h("strong", {}, c.cliente), h("span", { class: "tenue" }, `${c.servicio} · ${c.persona}`), c.avisos ? h("span", { class: "aviso-mini" }, c.avisos) : null),
      h("span", { class: `pastilla ${cls}` }, txt),
      h("div", { class: "acciones-fila" },
        c.estado === "pendiente" && !c.llego_en ? h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => { await api("POST", `/api/citas/${c.id}/llegada`); avisa(`${c.cliente} ya está en el centro.`); pintaHoy(); }) }, "Ha llegado") : null,
        !c.cobrada && c.estado !== "no_vino" && (c.llego_en || c.estado === "hecha") ? h("button", { type: "button", class: "pequeno", onclick: () => cobrarCita(c) }, "Cobrar") : null,
        c.cobrada ? h("span", { class: "tenue pequeno" }, "Cobrada") : null));
  });
  const avisos = [];
  for (const c of r.cumpleanos) avisos.push(h("div", { class: "aviso-hoy" }, h("span", { class: "punto morado" }), h("div", {}, h("strong", {}, `Cumpleaños de ${c.nombre}`), c.telefono ? h("a", { href: enlaceWhatsApp(c.telefono, `¡Feliz cumpleaños, ${c.nombre.split(" ")[0]}! Te deseamos un día estupendo. Un abrazo de ${estado.cat.centro.nombre}.`), target: "_blank", rel: "noopener" }, "Felicitar por WhatsApp") : null)));
  for (const p of r.stock_bajo) avisos.push(h("div", { class: "aviso-hoy" }, h("span", { class: "punto ambar" }), h("div", {}, h("strong", {}, `Stock bajo: ${p.nombre}`), h("span", { class: "tenue" }, `Quedan ${p.stock} (mínimo ${p.stock_minimo})`))));
  for (const c of r.sin_cobrar) avisos.push(h("div", { class: "aviso-hoy" }, h("span", { class: "punto rojo" }), h("div", {}, h("strong", {}, `Sin cobrar: ${c.cliente}`), h("button", { type: "button", class: "enlace", onclick: () => cobrarCita(c) }, `Cobrar ${euros(c.precio_cent)}`))));
  const pendientes = r.citas.filter((c) => c.estado === "pendiente" && !c.llego_en && c.inicio >= ya).length;
  pinta(
    h("div", { class: "cabecera-vista" },
      h("div", {}, h("h1", {}, `${saludo()}, ${estado.yo.nombre.split(" ")[0]}`), h("p", { class: "tenue" }, fechaLarga(r.dia))),
      h("div", { class: "acciones-cabecera" },
        h("button", { type: "button", class: "secundario", onclick: () => { estado.caja = []; estado.clienteCaja = null; muestra("caja"); } }, "Venta rápida"),
        h("button", { type: "button", onclick: () => dialogoCita({ inicio: `${hoyISO()}T${ya.slice(11, 13)}:00` }) }, "Nueva cita"))),
    h("div", { class: "kpis" },
      kpi("Citas de hoy", String(r.total_citas), `${r.atendidas} atendidas · ${pendientes} por venir`, () => { estado.dia = r.dia; muestra("agenda"); }),
      kpi("Cobrado hoy", euros(r.caja.total_cent), `${r.caja.tickets} tickets`, () => muestra("caja")),
      kpi("Por cobrar", String(r.sin_cobrar.length), r.sin_cobrar.length ? euros(r.sin_cobrar.reduce((s, c) => s + c.precio_cent, 0)) : "Todo al día"),
      kpi("Próximos 7 días", String(r.citas_proximos_7_dias), "citas reservadas", () => { estado.dia = sumarDias(r.dia, 1); muestra("agenda"); })),
    h("div", { class: "hoy" },
      h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Agenda de hoy"), h("button", { type: "button", class: "enlace", onclick: () => { estado.dia = r.dia; muestra("agenda"); } }, "Ver agenda completa")),
        filas.length ? h("div", { class: "lista-hoy" }, filas) : h("div", { class: "vacio-grande" }, h("strong", {}, "Hoy no hay citas"), h("span", {}, "Cuando des la primera, aparecerá aquí."), h("button", { type: "button", onclick: () => dialogoCita({ inicio: `${hoyISO()}T10:00` }) }, "Dar una cita"))),
      h("aside", {},
        h("section", { class: "tarjeta" }, h("h2", {}, "Ahora en el centro"),
          r.en_centro.length ? r.en_centro.map((c) => h("div", { class: "en-centro", style: colorPersona(c.persona_id) }, h("strong", {}, c.cliente), h("span", { class: "tenue" }, `${c.servicio} · ${c.persona} · llegó a las ${c.llego_en.slice(11, 16)}`))) : h("p", { class: "tenue" }, "Nadie esperando ahora mismo.")),
        h("section", { class: "tarjeta" }, h("h2", {}, "Avisos"), avisos.length ? avisos : h("p", { class: "tenue" }, "Todo en orden. No hay nada pendiente.")))));
}

// ---------- buscador global y atajos ----------
function preparaBuscador() {
  if (document.getElementById("buscador")) return;
  const caja = h("div", { class: "buscador" });
  const resultados = h("div", { class: "resultados-globales", hidden: true });
  const campo = h("input", { id: "buscador", type: "search", placeholder: "Buscar cliente", "aria-label": "Buscar cliente (atajo /)", autocomplete: "off" });
  let elegido = 0; let lista = [];
  const pintaLista = () => {
    resultados.hidden = !lista.length && !campo.value.trim();
    resultados.replaceChildren(...(lista.length ? lista.map((c, i) => h("button", { type: "button", class: i === elegido ? "elegido" : "", onmousedown: (ev) => { ev.preventDefault(); abre(c); } },
      h("strong", {}, `${c.nombre} ${c.apellidos || ""}`), c.telefono ? h("span", { class: "tenue" }, c.telefono) : null))
      : [h("div", { class: "tenue sin" }, "Sin resultados"), h("button", { type: "button", onmousedown: (ev) => { ev.preventDefault(); campo.blur(); pintaFicha(null); } }, h("strong", {}, "+ Crear cliente nuevo"))]));
  };
  const abre = (c) => { campo.value = ""; lista = []; resultados.hidden = true; campo.blur(); abreFicha(c.id); };
  campo.addEventListener("input", intenta(async () => {
    const q = campo.value.trim();
    if (!q) { lista = []; resultados.hidden = true; return; }
    const r = await api("GET", "/api/clientes?q=" + encodeURIComponent(q));
    lista = r.clientes.slice(0, 7); elegido = 0; pintaLista();
  }));
  campo.addEventListener("keydown", (ev) => {
    if (ev.key === "ArrowDown") { elegido = Math.min(elegido + 1, lista.length - 1); pintaLista(); ev.preventDefault(); }
    else if (ev.key === "ArrowUp") { elegido = Math.max(elegido - 1, 0); pintaLista(); ev.preventDefault(); }
    else if (ev.key === "Enter" && lista[elegido]) { abre(lista[elegido]); ev.preventDefault(); }
    else if (ev.key === "Escape") { campo.value = ""; lista = []; resultados.hidden = true; campo.blur(); }
  });
  campo.addEventListener("blur", () => setTimeout(() => { resultados.hidden = true; }, 120));
  caja.append(campo, resultados);
  const nav = document.getElementById("pestanas");
  nav.parentNode.insertBefore(caja, nav);
  document.addEventListener("keydown", (ev) => {
    if (!estado.token || ev.metaKey || ev.ctrlKey || ev.altKey) return;
    const t = ev.target;
    if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable)) return;
    if (document.getElementById("dialogo").open) return;
    if (ev.key === "/") { ev.preventDefault(); campo.focus(); }
    else if (ev.key === "n" || ev.key === "N") { ev.preventDefault(); dialogoCita({ inicio: `${estado.vista === "agenda" ? estado.dia : hoyISO()}T10:00` }); }
    else if (ev.key === "c" || ev.key === "C") { ev.preventDefault(); muestra("caja"); }
    else if (ev.key === "h" || ev.key === "H") { ev.preventDefault(); muestra("hoy"); }
    else if (ev.key === "a" || ev.key === "A") { ev.preventDefault(); muestra("agenda"); }
  });
}
