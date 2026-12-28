/* Página de reservas de los socios (Fit, FT2): entra con su código de socio y su PIN, ve las clases de los próximos
   14 días con las plazas libres y reserva, se apunta a la lista de espera o anula lo suyo. Nunca ve a otros socios.
   Sin librerías; todo el texto con textContent. */
"use strict";

const est = { token: null, datos: null, dia: null };
const DIAS = ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"];

function h(tag, attrs, ...hijos) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  for (const x of hijos.flat(Infinity)) if (x !== null && x !== undefined && x !== false) el.append(x instanceof Node ? x : document.createTextNode(String(x)));
  return el;
}
function pinta(...n) { document.getElementById("principal").replaceChildren(...n.flat().filter(Boolean)); }
function avisa(texto, error = false) {
  const el = document.getElementById("aviso");
  el.textContent = texto; el.className = error ? "error" : ""; el.hidden = false;
  clearTimeout(avisa.t); avisa.t = setTimeout(() => { el.hidden = true; }, error ? 6000 : 4000);
}
function diaLargo(iso) { const d = new Date(iso.slice(0, 10) + "T12:00"); return `${DIAS[d.getDay()]} ${d.getDate()}/${d.getMonth() + 1}`; }
function hoyISO() { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 10); }

async function api(metodo, ruta, cuerpo) {
  const cab = { "Content-Type": "application/json" };
  if (est.token) cab.Authorization = "Bearer " + est.token;
  let r;
  try { r = await fetch(ruta, { method: metodo, headers: cab, body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo) }); }
  catch { throw new Error("No hay conexión. Comprueba que estás en la wifi del centro."); }
  let datos = null;
  try { datos = await r.json(); } catch { datos = null; }
  if (r.status === 401 && est.token) { sale(); throw new Error((datos && datos.detalle) || "Vuelve a entrar."); }
  if (!r.ok) throw new Error((datos && typeof datos.detalle === "string" && datos.detalle) || "No se ha podido hacer. Vuelve a probar.");
  return datos;
}
function ocupado(fn) {
  return async (ev) => {
    const b = ev && ev.currentTarget instanceof HTMLButtonElement ? ev.currentTarget : (ev && ev.submitter) || null;
    if (b && b.disabled) return;
    if (b) { b.disabled = true; b.classList.add("ocupado"); }
    try { await fn(ev); } catch (e) { avisa(e.message, true); } finally { if (b) { b.disabled = false; b.classList.remove("ocupado"); } }
  };
}

function sale() {
  if (est.token) fetch("/api/socio/sesion", { method: "DELETE", headers: { Authorization: "Bearer " + est.token } }).catch(() => {});
  est.token = null; est.datos = null;
  try { sessionStorage.removeItem("socio_token"); } catch { /* nada */ }
  pintaEntrar();
}

function pintaEntrar() {
  const form = h("form", { class: "entrar-socio", autocomplete: "off" },
    h("label", {}, "Código de socio", h("input", { name: "codigo", inputmode: "numeric", maxlength: 12, required: true, autocomplete: "username" })),
    h("label", {}, "PIN", h("input", { name: "pin", type: "password", inputmode: "numeric", maxlength: 8, required: true, autocomplete: "current-password" })),
    h("button", { type: "submit", class: "grande" }, "Entrar"));
  form.addEventListener("submit", ocupado(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", "/api/socio/sesion", { codigo: form.elements.codigo.value.trim(), pin: form.elements.pin.value.trim() });
    est.token = r.token;
    try { sessionStorage.setItem("socio_token", r.token); } catch { /* nada */ }
    await carga();
  }));
  pinta(h("div", { class: "centrado tarjeta" }, h("h1", {}, "Reservar clases"),
    h("p", { class: "tenue" }, "Entra con el código de socio y el PIN que te dieron en recepción."), form));
}

async function carga() {
  est.datos = await api("GET", "/api/socio/clases");
  document.title = `Reservar clases · ${est.datos.centro}`;
  if (/inventad|\bdemo\b/i.test(est.datos.centro)) document.querySelector("footer.pie").textContent = "Página de reservas del centro. Datos de demostración inventados.";
  pintaClases();
}

function estadoClase(c) {
  if (c.anulada) return h("span", { class: "pastilla mal" }, "Anulada");
  if (c.cierre) return h("span", { class: "pastilla mal" }, `Cerrado: ${c.cierre}`);
  if (c.mia && c.mia.estado === "reservada") return h("span", { class: "pastilla ok" }, "✓ Tienes plaza");
  if (c.mia) return h("span", { class: "pastilla aviso" }, `En lista de espera · n.º ${c.mia.posicion}`);
  if (c.libres === 0) return h("span", { class: "pastilla gris" }, "Llena");
  return h("span", { class: `pastilla ${c.libres <= 2 ? "aviso" : "conf"}` }, c.libres === 1 ? "Queda 1 plaza" : `Quedan ${c.libres} plazas`);
}

function botonClase(c) {
  if (c.anulada) return null;
  if (c.mia && c.mia.estado === "espera" && c.libres > 0 && !c.cierre) {
    // G1: plaza libre a última hora (la lista ya no sube sola): quien está en la lista la puede coger.
    return h("div", { class: "botones-socio" },
      h("button", { type: "button", onclick: ocupado(async () => {
        await api("POST", "/api/socio/reservas", { clase_id: c.id });
        avisa(`Tienes plaza: ${c.tipo}, ${diaLargo(c.inicio)} a las ${c.inicio.slice(11, 16)}.`); await carga();
      }) }, "Coger la plaza"),
      h("button", { type: "button", class: "secundario", onclick: () => confirmaAnular(c) }, "Salir de la lista"));
  }
  if (c.mia) return h("button", { type: "button", class: "secundario", onclick: () => confirmaAnular(c) }, c.mia.estado === "reservada" ? "Anular" : "Salir de la lista");
  const lleno = c.libres === 0;
  return h("button", { type: "button", class: lleno ? "secundario" : null, onclick: ocupado(async () => {
    const r = await api("POST", "/api/socio/reservas", { clase_id: c.id });
    avisa(r.estado === "reservada" ? `Reservado: ${c.tipo}, ${diaLargo(c.inicio)} a las ${c.inicio.slice(11, 16)}.` : `Estás en la lista de espera (n.º ${r.posicion}). Si se libera una plaza, pasa a ser tuya sola hasta una hora antes de la clase; después, la coge quien llegue primero.`);
    await carga();
  }) }, lleno ? "Lista de espera" : "Reservar");
}

function confirmaAnular(c) {
  const d = document.getElementById("dialogo");
  const reservada = c.mia.estado === "reservada";
  document.getElementById("dialogo-cuerpo").replaceChildren(
    h("h2", {}, reservada ? "¿Anular la reserva?" : "¿Salir de la lista de espera?"),
    h("p", {}, `${c.tipo}, ${diaLargo(c.inicio)} a las ${c.inicio.slice(11, 16)}.`),
    reservada ? h("p", { class: "tenue" }, c.lista_sube_sola ? "Tu plaza pasa al primero de la lista de espera." : "Tu plaza queda libre para otro socio.") : null,
    reservada && c.anular_es_tarde ? h("p", { class: "aviso-tarde" }, "Falta menos de una hora: el centro verá que has anulado a última hora.") : null,
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => d.close() }, "Volver"),
      h("button", { type: "button", class: "peligro", onclick: ocupado(async () => {
        await api("POST", `/api/socio/reservas/${c.mia.reserva_id}/anular`);
        d.close(); avisa(reservada ? "Reserva anulada." : "Has salido de la lista de espera."); await carga();
      }) }, reservada ? "Anular la reserva" : "Salir de la lista")));
  if (!d.open) d.showModal();
}

function filaClase(c, conDia = false) {
  return h("li", { class: `clase-socio${c.anulada ? " anulada" : ""}${c.mia ? " mia" : ""}` },
    h("div", { class: "hora-socio" }, h("strong", {}, c.inicio.slice(11, 16)), h("span", { class: "tenue pequeno" }, c.fin.slice(11, 16))),
    h("div", { class: "datos-socio" }, h("strong", {}, c.tipo),
      h("span", { class: "tenue pequeno" }, `${conDia ? diaLargo(c.inicio) + " · " : ""}${c.sala} · ${c.monitor}`),
      estadoClase(c)),
    botonClase(c));
}

function pintaClases() {
  const d = est.datos;
  const dias = [...new Set(d.clases.map((c) => c.inicio.slice(0, 10)))];
  if (!dias.includes(est.dia)) est.dia = dias[0] || hoyISO();
  const mias = d.clases.filter((c) => c.mia);
  const barra = h("div", { class: "dias-socio", role: "tablist" }, dias.map((x) => h("button", {
    type: "button", role: "tab", class: x === est.dia ? "activo" : "secundario", "aria-selected": String(x === est.dia),
    onclick: () => { est.dia = x; pintaClases(); } }, x === hoyISO() ? "Hoy" : diaLargo(x))));
  const delDia = d.clases.filter((c) => c.inicio.startsWith(est.dia));
  pinta(
    h("header", { class: "cab-socio" }, h("div", {}, h("strong", {}, d.centro), h("span", { class: "tenue pequeno" }, `Hola, ${d.socio}`)),
      h("button", { type: "button", class: "secundario pequeno", onclick: sale }, "Salir")),
    h("section", { class: "tarjeta" }, h("h2", {}, "Mis reservas"),
      mias.length ? h("ul", { class: "lista-socio" }, mias.map((c) => filaClase(c, true)))
        : h("p", { class: "tenue" }, "No tienes clases reservadas. Elige una abajo.")),
    h("section", { class: "tarjeta" }, h("h2", {}, "Clases"), h("p", { class: "tenue pequeno" }, `Puedes reservar con ${d.dias} días de antelación y anular hasta que empiece la clase (a menos de una hora, el centro lo ve como anulación de última hora).`),
      dias.length ? barra : null,
      delDia.length ? h("ul", { class: "lista-socio" }, delDia.map((c) => filaClase(c)))
        : h("p", { class: "tenue" }, "No hay clases en los próximos días.")));
}

(async function inicio() {
  try { est.token = sessionStorage.getItem("socio_token"); } catch { est.token = null; }
  if (est.token) { try { await carga(); return; } catch { est.token = null; } }
  pintaEntrar();
})();
